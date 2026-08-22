"""
Cross-encoder reranker (BAAI/bge-reranker-base via sentence-transformers)
applied to the fused hybrid-retrieval candidates. Cuts top_k_retrieval (12)
down to top_k_after_rerank (5) — the set that actually goes to the LLM.
Deterministic utility node, no LLM call.
"""


class Reranker:
    def __init__(self, model_name: str, top_k: int = 5):
        self.model_name = model_name
        self.top_k = top_k

    def rerank(self, query: str, candidates: list[dict]) -> list[dict]:
        raise NotImplementedError
