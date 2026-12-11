"""
Cross-encoder reranker (BAAI/bge-reranker-base via sentence-transformers)
applied to the fused hybrid-retrieval candidates. Cuts top_k_retrieval (12)
down to top_k_after_rerank (5) — the set that actually goes to the LLM.
Deterministic utility node, no LLM call.
"""

from sentence_transformers import CrossEncoder

class Reranker:
    def __init__(self, model_name: str = "BAAI/bge-reranker-v2-m3", top_k: int = 5):
        self.model = CrossEncoder(model_name)
        self.top_k = top_k

    def rerank(self, query: str, candidates: list[dict]) -> list[dict]:
        if not candidates:
            return []

        pairs = [(query, c["text"]) for c in candidates]
        scores = self.model.predict(pairs)

        scored = list(zip(candidates, scores))
        scored.sort(key=lambda x: x[1], reverse=True)

        results = []
        for chunk, score in scored[: self.top_k]:
            item = dict(chunk)
            item["rerank_score"] = float(score)
            results.append(item)
        return results
