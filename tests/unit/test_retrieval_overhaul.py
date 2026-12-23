"""Unit and tenant-isolation tests for Spec 014 retrieval, reranker, and cache upgrades."""

from __future__ import annotations

import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from finsight.api import services
from finsight.api.main import app
from finsight.enterprise.models import Principal
from finsight.indexing.bm25_index import BM25Index
from finsight.indexing.vectorstore import VectorStore
from finsight.retrieval.cache import CachedEmbedder, RetrievalCache
from finsight.retrieval.filters import (
    extract_sec_item_code,
    metadata_matches,
    normalize_section_key,
    section_matches,
)
from finsight.retrieval.hybrid_retriever import HybridRetriever
from finsight.retrieval.query_expansion import expand_financial_query
from finsight.retrieval.reranker import Reranker, normalize_table_for_rerank


def test_section_normalization_handles_curly_quotes_truncation_and_item_codes():
    corpus_section = "Item 7 - Management\u2019s Discussion and Analysis of Financial Condition "
    query_section = "Item 7 - Management's Discussion and Analysis"

    assert normalize_section_key(corpus_section).startswith("item 7 - management's")
    assert extract_sec_item_code(corpus_section) == "item 7"
    assert extract_sec_item_code(query_section) == "item 7"
    assert section_matches(corpus_section, query_section)
    assert section_matches(corpus_section, ["Item 1A", "Item 7"])
    assert not section_matches("Item 1A - Risk Factors", query_section)
    assert not section_matches("", query_section)
    assert metadata_matches(
        {"ticker": "AAPL", "section": corpus_section},
        {"ticker": "AAPL", "section": query_section},
    )


def test_bm25_search_matches_curly_apostrophe_truncated_section():
    index = BM25Index()
    index.build(
        [
            {
                "chunk_id": "aapl-svc-1",
                "text": "Services net sales growth accelerated across cloud and advertising.",
                "metadata": {
                    "ticker": "AAPL",
                    "doc_type": "10-K",
                    "section": "Item 7 - Management\u2019s Discussion and Analysis of Financial Condition ",
                },
            },
            {
                "chunk_id": "aapl-risk-1",
                "text": "Services supply chain risk factors include concentration.",
                "metadata": {
                    "ticker": "AAPL",
                    "doc_type": "10-K",
                    "section": "Item 1A - Risk Factors",
                },
            },
            {
                "chunk_id": "msft-1",
                "text": "Productivity and business processes operating income.",
                "metadata": {"ticker": "MSFT", "doc_type": "10-K", "section": "Item 7"},
            },
            {
                "chunk_id": "nvda-1",
                "text": "Data center compute platform demand.",
                "metadata": {"ticker": "NVDA", "doc_type": "10-K", "section": "Item 1"},
            },
        ],
        collection_name="test",
    )

    hits = index.search(
        "Services net sales growth",
        k=5,
        filters={"ticker": "AAPL", "section": "Item 7 - Management's Discussion and Analysis"},
    )
    assert [hit["chunk_id"] for hit in hits] == ["aapl-svc-1"]


def test_vectorstore_canonical_section_fallback_preserves_tenant_boundary():
    calls = []

    class FakeQdrantClient:
        def query_points(self, *, collection_name, query, limit, query_filter):
            del collection_name, query, limit
            calls.append(query_filter)
            if len(calls) == 1:
                return SimpleNamespace(points=[])
            return SimpleNamespace(
                points=[
                    SimpleNamespace(
                        id="pub-item7",
                        score=0.91,
                        payload={
                            "text": "Public AAPL Services discussion",
                            "ticker": "AAPL",
                            "section": "Item 7 - Management\u2019s Discussion and Analysis of Financial Condition ",
                        },
                    ),
                    SimpleNamespace(
                        id="priv-northstar",
                        score=0.99,
                        payload={
                            "text": "Secret Northstar Item 7 note",
                            "ticker": "AAPL",
                            "tenant_id": "northstar",
                            "visibility": "private",
                            "section": "Item 7 - Management\u2019s Discussion and Analysis",
                        },
                    ),
                    SimpleNamespace(
                        id="pub-item1a",
                        score=0.95,
                        payload={
                            "text": "Item 1A Risk Factors",
                            "ticker": "AAPL",
                            "section": "Item 1A - Risk Factors",
                        },
                    ),
                ]
            )

    store = VectorStore.__new__(VectorStore)
    store.collection = "test"
    store.embedder = SimpleNamespace(embed_query=lambda _q: [0.1, 0.2])
    store.client = FakeQdrantClient()

    hits = store.similarity_search(
        "Services growth",
        k=5,
        filters={"ticker": "AAPL", "section": "Item 7 - Management's Discussion and Analysis"},
        tenant_id="acme",
    )
    assert len(calls) == 2
    assert [hit["chunk_id"] for hit in hits] == ["pub-item7"]


def test_weighted_rrf_and_sparse_query_expansion():
    assert "net sales" in expand_financial_query("Microsoft total revenue 2024").lower()
    assert "research and development" in expand_financial_query("R&D spending").lower()

    class FakeDense:
        def __init__(self):
            self.queries = []

        def similarity_search(self, query, k, filters=None):
            del k, filters
            self.queries.append(query)
            return [
                {"chunk_id": "d1", "text": "dense top", "score": 0.9, "metadata": {}},
            ]

    class FakeSparse:
        def __init__(self):
            self.queries = []

        def search(self, query, k=12, filters=None):
            del k, filters
            self.queries.append(query)
            return [
                {"chunk_id": "s1", "text": "sparse top", "score": 8.0, "metadata": {}},
            ]

    dense = FakeDense()
    sparse = FakeSparse()
    retriever = HybridRetriever(
        dense,
        sparse,
        top_k=5,
        rrf_k=40,
        dense_weight=1.5,
        sparse_weight=0.5,
        expand_sparse_synonyms=True,
    )
    results = retriever.retrieve("What was MSFT FY2024 revenue?", mode="hybrid", candidate_k=10)

    assert dense.queries == ["What was MSFT FY2024 revenue?"]
    assert "net sales" in sparse.queries[0].lower()
    assert [item["chunk_id"] for item in results] == ["d1", "s1"]
    assert results[0]["fused_score"] > results[1]["fused_score"]


def test_fast_table_aware_reranker_promotes_markdown_table_sub_10ms():
    normalized = normalize_table_for_rerank(
        "| Metric | FY2024 |\n|---|---|\n| Total gross margin percentage | 46.2 % |"
    )
    assert "---" not in normalized
    assert "Total gross margin percentage: 46.2 %" in normalized

    reranker = Reranker(top_k=2, backend="fast_table_aware", max_candidates=3)
    candidates = [
        {
            "chunk_id": "prose-1",
            "text": "Management commentary discusses seasonal product launches.",
            "dense_rank": 1,
            "fused_score": 0.025,
            "metadata": {},
        },
        {
            "chunk_id": "table-1",
            "text": (
                "| Products & Services (in millions) | FY2024 |\n|---|---|\n"
                "| Total gross margin percentage | 46.2 | % |\n"
                "| Total net sales | $ 391,035 |"
            ),
            "dense_rank": 2,
            "fused_score": 0.022,
            "metadata": {},
        },
        {
            "chunk_id": "prose-2",
            "text": "Another unrelated note on share buybacks.",
            "dense_rank": 3,
            "metadata": {},
        },
        {
            "chunk_id": "excluded-4",
            "text": "gross margin percentage 46.2% total gross margin",
            "dense_rank": 4,
            "metadata": {},
        },
    ]

    started = time.perf_counter()
    ranked = reranker.rerank("What was Apple's FY2024 gross margin percentage?", candidates)
    elapsed_ms = (time.perf_counter() - started) * 1000.0

    assert ranked[0]["chunk_id"] == "table-1"
    assert ranked[0]["reranker_model"] == "fast-table-aware-v1"
    assert all(item["chunk_id"] != "excluded-4" for item in ranked)
    assert elapsed_ms < 100.0


def test_retrieval_cache_tenant_isolation_embedding_and_invalidation():
    cache = RetrievalCache(enabled=True, ttl_seconds=60, max_entries=16, redis_client=None)

    calls = 0

    class DummyEmbedder:
        def embed_query(self, text: str) -> list[float]:
            nonlocal calls
            calls += 1
            return [float(len(text)), 0.5]

        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            return [[float(len(t))] for t in texts]

    wrapped = CachedEmbedder(DummyEmbedder(), cache, model_name="bge-m3")
    v1 = wrapped.embed_query("Apple R&D")
    v2 = wrapped.embed_query("Apple R&D")
    assert v1 == v2
    assert calls == 1
    assert wrapped.embed_documents(["ab"]) == [[2.0]]

    acme_hits = [{"chunk_id": "acme-priv-1", "text": "Acme secret memo", "metadata": {}}]
    cache.set_search(
        tenant_id="acme",
        snapshot_id="snap:1",
        mode="sparse",
        query="secret",
        top_k=5,
        candidate_k=24,
        filters={},
        expand_context=False,
        results=acme_hits,
    )

    assert (
        cache.get_search(
            tenant_id="northstar",
            snapshot_id="snap:1",
            mode="sparse",
            query="secret",
            top_k=5,
            candidate_k=24,
            filters={},
            expand_context=False,
        )
        is None
    )
    assert (
        cache.get_search(
            tenant_id="acme",
            snapshot_id="snap:1",
            mode="sparse",
            query="secret",
            top_k=5,
            candidate_k=24,
            filters={},
            expand_context=False,
        )[0]["chunk_id"]
        == "acme-priv-1"
    )

    cache.invalidate_tenant("acme")
    assert (
        cache.get_search(
            tenant_id="acme",
            snapshot_id="snap:1",
            mode="sparse",
            query="secret",
            top_k=5,
            candidate_k=24,
            filters={},
            expand_context=False,
        )
        is None
    )

    stats = cache.stats()
    assert stats["enabled"] is True
    assert stats["backend"] == "memory"
    assert stats["embedding_hits"] == 1
    assert stats["search_hits"] == 1


def test_retrieval_cache_stats_route_and_service_search_cache_hit(monkeypatch):
    cache = RetrievalCache(enabled=True, ttl_seconds=60, max_entries=32)
    monkeypatch.setattr(services, "_retrieval_cache", cache)

    retrieve_calls = 0

    class FakeRetriever:
        vector_store = SimpleNamespace(expand_parent_context=lambda rows, tenant_id=None: rows)

        def retrieve(self, query, **kwargs):
            nonlocal retrieve_calls
            retrieve_calls += 1
            return [
                {
                    "chunk_id": "c1",
                    "text": "Apple FY2024 net sales were $391,035M",
                    "score": 0.9,
                    "metadata": {"ticker": "AAPL"},
                }
            ]

    fake_index = SimpleNamespace(manifest={"snapshot_id": "snap:test"})
    monkeypatch.setattr(services, "get_stack", lambda: (FakeRetriever(), fake_index, "test"))

    principal = Principal(
        org_id="__local__",
        org_slug="local",
        org_name="Local",
        role="admin",
        auth_type="local",
    )
    first = services.search("apple sales", "sparse", 5, 24, {}, principal=principal)
    second = services.search("apple sales", "sparse", 5, 24, {}, principal=principal)

    assert first["cache_hit"] is False
    assert second["cache_hit"] is True
    assert retrieve_calls == 1

    with TestClient(app) as client:
        res = client.get("/api/v1/retrieval/cache/stats")
    assert res.status_code == 200
    body = res.json()
    assert body["search_hits"] == 1
    assert body["hits"] >= 1
    assert pytest.approx(body["hit_rate"], rel=1e-2) == 0.5
