"""Lazy cross-encoder reranker; dense/sparse modes do not download weights."""

from __future__ import annotations

from threading import Lock

_prediction_lock = Lock()


class Reranker:
    def __init__(
        self,
        model_name: str = "BAAI/bge-reranker-v2-m3",
        top_k: int = 5,
        model=None,
        device: str = "cpu",
        max_length: int = 512,
        batch_size: int = 4,
    ):
        if top_k < 1:
            raise ValueError("top_k must be positive")
        if max_length < 1 or batch_size < 1:
            raise ValueError("max_length and batch_size must be positive")
        self.model_name = model_name
        self.top_k = top_k
        self.model = model
        self.device = device
        self.max_length = max_length
        self.batch_size = batch_size

    def _get_model(self):
        if self.model is None:
            try:
                from sentence_transformers import CrossEncoder

                self.model = CrossEncoder(
                    self.model_name, device=self.device, max_length=self.max_length
                )
            except Exception as exc:
                raise RuntimeError(
                    f"reranker model {self.model_name!r} is unavailable; install/cache the model first"
                ) from exc
        return self.model

    def rerank(self, query: str, candidates: list[dict]) -> list[dict]:
        if not candidates:
            return []
        model = self._get_model()
        pairs = [(query, candidate["text"]) for candidate in candidates]
        with _prediction_lock:
            scores = model.predict(pairs, batch_size=self.batch_size)
        scored = sorted(
            zip(candidates, scores),
            key=lambda pair: (-float(pair[1]), str(pair[0]["chunk_id"])),
        )

        results = []
        for chunk, score in scored[: self.top_k]:
            item = dict(chunk)
            item["rerank_score"] = float(score)
            item["reranker_model"] = self.model_name
            results.append(item)
        return results
