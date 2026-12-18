"""Unit and tenant-isolation tests for GET /api/v1/retrieval/corpus."""

from __future__ import annotations

from types import SimpleNamespace

from fastapi.testclient import TestClient

from finsight.api import routes, services
from finsight.api.main import app
from finsight.enterprise.models import Principal
from finsight.indexing.bm25_index import BM25Index


def _build_fixture_index() -> BM25Index:
    index = BM25Index()
    index.build(
        [
            {
                "chunk_id": "pub-aapl-1",
                "text": "Apple Services revenue grew strongly in fiscal year 2024.",
                "metadata": {
                    "ticker": "AAPL",
                    "doc_type": "10-K",
                    "fiscal_year": 2024,
                    "chunk_type": "prose",
                    "section": "Item 7 MD&A",
                },
            },
            {
                "chunk_id": "pub-msft-tbl",
                "text": "| Segment | Revenue |\n| --- | --- |\n| Intelligent Cloud | 105362 |",
                "metadata": {
                    "ticker": "MSFT",
                    "doc_type": "10-K",
                    "fiscal_year": 2024,
                    "chunk_type": "table",
                    "section": "Segment Revenue",
                },
            },
            {
                "chunk_id": "priv-org-a-1",
                "text": "Confidential Org A internal valuation notes on NVDA datacenter share.",
                "metadata": {
                    "ticker": "NVDA",
                    "doc_type": "PRIVATE_MEMO",
                    "visibility": "private",
                    "tenant_id": "org-a",
                    "chunk_type": "prose",
                },
            },
        ],
        collection_name="fixture_col",
    )
    return index


def test_corpus_overview_filters_and_enforces_tenant_isolation(monkeypatch) -> None:
    index = _build_fixture_index()
    retriever = SimpleNamespace()
    monkeypatch.setattr(services, "_stack", (retriever, index, "fixture_col"))

    principal_a = Principal(
        org_id="org-a",
        org_slug="alpha",
        org_name="Alpha Capital",
        role="viewer",
        auth_type="jwt",
    )
    principal_b = Principal(
        org_id="org-b",
        org_slug="beta",
        org_name="Beta Capital",
        role="viewer",
        auth_type="jwt",
    )

    view_a = services.retrieval_corpus_overview(principal=principal_a)
    assert view_a["status"] == "ok"
    assert view_a["total_chunks"] == 3
    assert {c["chunk_id"] for c in view_a["sample_chunks"]} == {
        "pub-aapl-1",
        "pub-msft-tbl",
        "priv-org-a-1",
    }
    # Sanitized chunk metadata must never expose raw tenant_id/org_id.
    for sample in view_a["sample_chunks"]:
        assert "tenant_id" not in sample["metadata"]

    view_b = services.retrieval_corpus_overview(principal=principal_b)
    assert view_b["total_chunks"] == 2
    assert "priv-org-a-1" not in {c["chunk_id"] for c in view_b["sample_chunks"]}

    tables_only = services.retrieval_corpus_overview(
        chunk_type="table", ticker="MSFT", principal=principal_b
    )
    assert tables_only["total_chunks"] == 2
    assert len(tables_only["sample_chunks"]) == 1
    assert tables_only["sample_chunks"][0]["chunk_id"] == "pub-msft-tbl"
    assert tables_only["sample_chunks"][0]["chunk_type"] == "table"


def test_corpus_overview_returns_unavailable_without_snapshot(monkeypatch) -> None:
    monkeypatch.setattr(services, "_stack", None)
    monkeypatch.setattr(
        services,
        "get_stack",
        lambda: (_ for _ in ()).throw(RuntimeError("Qdrant offline")),
    )
    monkeypatch.setenv("BM25_INDEX_PATH", "data/processed/does-not-exist.json")

    overview = services.retrieval_corpus_overview()
    assert overview["status"] == "unavailable"
    assert overview["total_chunks"] == 0
    assert overview["sample_chunks"] == []


def test_corpus_overview_http_route_and_validation(monkeypatch) -> None:
    index = _build_fixture_index()
    monkeypatch.setattr(services, "_stack", (SimpleNamespace(), index, "fixture_col"))

    direct = routes.retrieval_corpus(chunk_type="prose", limit=5)
    assert direct.status == "ok"
    assert all(chunk.chunk_type == "prose" for chunk in direct.sample_chunks)

    with TestClient(app) as client:
        ok = client.get("/api/v1/retrieval/corpus?chunk_type=table&limit=5")
        assert ok.status_code == 200
        payload = ok.json()
        assert payload["status"] == "ok"
        assert len(payload["sample_chunks"]) == 1
        assert payload["sample_chunks"][0]["chunk_type"] == "table"

        bad = client.get("/api/v1/retrieval/corpus?chunk_type=invalid")
        assert bad.status_code == 422
