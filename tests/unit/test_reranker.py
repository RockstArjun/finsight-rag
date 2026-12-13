import pytest

from finsight.retrieval.reranker import Reranker


class FakeCrossEncoder:
    def predict(self, pairs, batch_size=None):
        assert batch_size == 4
        return [0.1 if "low" in text else 0.9 for _, text in pairs]


def test_reranker_is_lazy_and_orders_candidates_by_score():
    model = FakeCrossEncoder()
    reranker = Reranker(model_name="local-test-model", top_k=2, model=model)
    results = reranker.rerank(
        "query",
        [
            {"chunk_id": "a", "text": "low score", "metadata": {}},
            {"chunk_id": "b", "text": "high score", "metadata": {}},
            {"chunk_id": "c", "text": "high score too", "metadata": {}},
        ],
    )

    assert reranker.model is model
    assert [item["chunk_id"] for item in results] == ["b", "c"]
    assert all(item["reranker_model"] == "local-test-model" for item in results)


def test_reranker_empty_candidates_does_not_load_model():
    reranker = Reranker(model_name="missing-model")
    assert reranker.rerank("query", []) == []
    assert reranker.model is None


def test_reranker_model_failure_has_actionable_error(monkeypatch):
    monkeypatch.setitem(__import__("sys").modules, "sentence_transformers", None)
    reranker = Reranker(model_name="missing-model")
    with pytest.raises(RuntimeError, match="missing-model"):
        reranker.rerank("query", [{"chunk_id": "a", "text": "evidence"}])


def test_reranker_uses_bounded_cpu_configuration(monkeypatch):
    import sys
    import types

    seen = {}

    class FakeModel:
        def predict(self, pairs, batch_size):
            return [1.0] * len(pairs)

    def factory(name, **kwargs):
        seen.update(model=name, **kwargs)
        return FakeModel()

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(CrossEncoder=factory))
    reranker = Reranker()
    reranker.rerank("query", [{"chunk_id": "a", "text": "evidence"}])

    assert seen == {
        "model": "BAAI/bge-reranker-v2-m3",
        "device": "cpu",
        "max_length": 512,
    }
