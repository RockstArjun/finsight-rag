"""Opt-in local-service smoke tests for Qdrant and Ollama."""

import os
from concurrent.futures import ThreadPoolExecutor

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("FINSIGHT_RUN_INTEGRATION") != "1",
    reason="set FINSIGHT_RUN_INTEGRATION=1 after Qdrant, Ollama, embeddings, and the aligned BM25 JSON snapshot are ready",
)


@pytest.mark.parametrize("mode", ["dense", "sparse", "hybrid"])
def test_live_retrieval_modes_return_traceable_results(mode):
    from finsight.api.services import search

    result = search(
        "Apple annual revenue", mode, top_k=3, candidate_k=12, filters={"ticker": "AAPL"}
    )
    assert result["snapshot_id"]
    assert result["status"] in {"ok", "empty"}
    assert len(result["results"]) <= 3
    for evidence in result["results"]:
        assert evidence["chunk_id"]
        assert evidence["metadata"]


def test_live_concurrent_search_requests_keep_response_contracts_isolated():
    from finsight.api.services import search

    queries = [
        ("Apple annual revenue", "dense"),
        ("Microsoft cloud revenue", "sparse"),
        ("Nvidia operating cash flow", "hybrid"),
        ("Apple research and development expense", "hybrid"),
    ]

    def run(item):
        query, mode = item
        return search(query, mode, top_k=3, candidate_k=12, filters={"ticker": "AAPL"})

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run, queries))

    for (query, mode), result in zip(queries, results):
        assert result["query"] == query
        assert result["mode"] == mode
        assert result["snapshot_id"]
        assert result["status"] in {"ok", "empty"}
        assert len(result["results"]) <= 3


def test_live_cross_issuer_fiscal_year_comparison_returns_both_issuers():
    from finsight.api.services import search

    result = search(
        "Compare Apple and Microsoft revenue in fiscal year 2024",
        "hybrid",
        top_k=20,
        candidate_k=50,
        filters={},
    )

    assert result["status"] == "ok"
    issuers = {item["metadata"].get("ticker") for item in result["results"]}
    assert {"AAPL", "MSFT"}.issubset(issuers)
    assert all(str(item["metadata"].get("fiscal_year")) == "2024" for item in result["results"])


def test_live_table_lookup_returns_structured_table_evidence():
    from finsight.api.services import search

    result = search(
        "Apple total net sales statement of operations",
        "hybrid",
        top_k=12,
        candidate_k=50,
        filters={"ticker": "AAPL", "doc_type": "10-K", "fiscal_year": 2024},
    )

    assert result["status"] == "ok"
    assert any(item["metadata"].get("chunk_type") == "table" for item in result["results"])


@pytest.mark.skipif(
    os.getenv("FINSIGHT_RUN_RERANKER_INTEGRATION") != "1",
    reason="set FINSIGHT_RUN_RERANKER_INTEGRATION=1 when the cross-encoder model is cached",
)
def test_live_reranked_search_returns_reranker_provenance():
    from finsight.api.services import search

    result = search(
        "Apple annual revenue",
        "reranked",
        top_k=3,
        candidate_k=12,
        filters={"ticker": "AAPL"},
    )

    assert result["status"] == "ok"
    assert result["mode"] == "reranked"
    assert result["results"]
    assert all(item["reranker_model"] == "BAAI/bge-reranker-v2-m3" for item in result["results"])
    assert all(item.get("rerank_score") is not None for item in result["results"])
