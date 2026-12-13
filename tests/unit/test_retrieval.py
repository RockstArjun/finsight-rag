import pytest

from finsight.retrieval.hybrid_retriever import HybridRetriever


def hit(chunk_id, score, ticker="AAPL"):
    return {"chunk_id": chunk_id, "text": chunk_id, "score": score, "metadata": {"ticker": ticker}}


class Vector:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def similarity_search(self, query, k, filters=None):
        self.calls.append((query, k, filters))
        return self.results[:k]


class Sparse:
    def __init__(self, results):
        self.results = results
        self.calls = []

    def search(self, query, k=12, filters=None):
        self.calls.append((query, k, filters))
        return self.results[:k]


def test_hybrid_fusion_combines_component_ranks_and_deduplicates():
    shared = hit("shared", 0.4)
    vector = Vector([shared, hit("dense-only", 0.3)])
    sparse = Sparse([hit("shared", 7.0), hit("sparse-only", 6.0)])
    retriever = HybridRetriever(vector, sparse, top_k=3, rrf_k=60)

    results = retriever.retrieve("sales", filters={"ticker": "AAPL"}, mode="hybrid", candidate_k=20)

    assert [item["chunk_id"] for item in results] == ["shared", "dense-only", "sparse-only"]
    assert results[0]["dense_rank"] == 1
    assert results[0]["sparse_rank"] == 1
    assert results[0]["fused_score"] == pytest.approx(2 / 61)
    assert vector.calls == [("sales", 20, {"ticker": "AAPL"})]
    assert sparse.calls == [("sales", 20, {"ticker": "AAPL"})]


def test_dense_and_sparse_modes_do_not_call_the_other_retriever():
    vector = Vector([hit("v", 0.8)])
    sparse = Sparse([hit("s", 2.0)])
    retriever = HybridRetriever(vector, sparse)

    assert retriever.retrieve("q", mode="dense")[0]["chunk_id"] == "v"
    assert retriever.retrieve("q", mode="sparse")[0]["chunk_id"] == "s"
    assert len(vector.calls) == 1
    assert len(sparse.calls) == 1


def test_reranked_mode_requires_reranker_and_preserves_rerank_score():
    vector = Vector([hit("v", 0.8)])
    sparse = Sparse([hit("v", 2.0)])
    retriever = HybridRetriever(vector, sparse)

    class Reranker:
        def rerank(self, query, candidates):
            item = dict(candidates[0])
            item["rerank_score"] = 0.91
            return [item]

    with pytest.raises(ValueError, match="reranker"):
        retriever.retrieve("q", mode="reranked")
    assert retriever.retrieve("q", mode="reranked", reranker=Reranker())[0]["rerank_score"] == 0.91


def test_comparison_decomposition_interleaves_results_for_each_issuer():
    class ScopedVector:
        def similarity_search(self, query, k, filters=None):
            ticker = filters["ticker"]
            if ticker == "AAPL":
                return [hit("a1", 0.99, "AAPL"), hit("a2", 0.98, "AAPL")][:k]
            return [hit("m1", 0.10, "MSFT"), hit("m2", 0.09, "MSFT")][:k]

    retriever = HybridRetriever(ScopedVector(), Sparse([]), top_k=4)

    results = retriever.retrieve(
        "Compare AAPL and MSFT revenue in fiscal year 2024", mode="dense", candidate_k=4
    )

    assert [item["chunk_id"] for item in results] == ["a1", "m1", "a2", "m2"]
    assert [item["metadata"]["ticker"] for item in results] == ["AAPL", "MSFT", "AAPL", "MSFT"]
    assert results[0]["matched_filters"]["ticker"] == "AAPL"
    assert results[1]["matched_filters"]["ticker"] == "MSFT"
