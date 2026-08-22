"""
Combines dense (Qdrant) and sparse (BM25) retrieval results via Reciprocal
Rank Fusion (RRF), then applies metadata filters resolved by the query
analysis agent (ticker, fiscal_year range, doc_type, section).

This is a deterministic utility node in the LangGraph, not an LLM agent —
it has no reasoning step, just retrieval + fusion logic.
"""


class HybridRetriever:
    def __init__(self, vector_store, bm25_index, top_k: int = 12):
        self.vector_store = vector_store
        self.bm25_index = bm25_index
        self.top_k = top_k

    def retrieve(self, query: str, filters: dict | None = None) -> list[dict]:
        raise NotImplementedError

    def _reciprocal_rank_fusion(self, ranked_lists: list[list[dict]], k: int = 60) -> list[dict]:
        raise NotImplementedError
