"""
Combines dense (Qdrant) and sparse (BM25) retrieval results via Reciprocal
Rank Fusion (RRF), then applies metadata filters resolved by the query
analysis agent (ticker, fiscal_year range, doc_type, section).

This is a deterministic utility node in the LangGraph, not an LLM agent —
it has no reasoning step, just retrieval + fusion logic.
"""


class HybridRetriever:
    def __init__(self, vector_store, bm25_index, top_k: int = 12, rrf_k: int = 60):
        self.vector_store = vector_store
        self.bm25_index = bm25_index
        self.top_k = top_k
        self.rrf_k = rrf_k

    def retrieve(self, query: str, filters: dict | None = None) -> list[dict]:
        dense_results = self.vector_store.similarity_search(query, k=self.top_k, filters=filters)
        sparse_results = self.bm25_index.search(query, k=self.top_k, filters=filters)

        fused = self._reciprocal_rank_fusion([dense_results, sparse_results])
        return fused[: self.top_k]

    def _reciprocal_rank_fusion(self, ranked_lists: list[list[dict]]) -> list[dict]:
        scores: dict[str, float] = {}
        chunk_lookup: dict[str, dict] = {}

        for ranked_list in ranked_lists:
            for rank, item in enumerate(ranked_list):
                chunk_id = item["chunk_id"]
                scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (self.rrf_k + rank + 1)
                chunk_lookup[chunk_id] = item

        sorted_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)

        results = []
        for chunk_id in sorted_ids:
            item = dict(chunk_lookup[chunk_id])
            item["fused_score"] = scores[chunk_id]
            results.append(item)
        return results
