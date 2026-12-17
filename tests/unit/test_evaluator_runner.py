import json
from typing import ClassVar

from finsight.evaluation.runner import run_evaluation
from scripts import run_eval


class FakeRetriever:
    def retrieve(self, query, **kwargs):
        return [{"chunk_id": "e1", "text": "revenue evidence", "metadata": {"ticker": "AAPL"}}]


class FakeIndex:
    manifest: ClassVar[dict[str, str]] = {"snapshot_id": "fixture:abc"}


def test_runner_records_mode_results_metrics_and_timing(tmp_path, monkeypatch):
    dataset = tmp_path / "queries.jsonl"
    dataset.write_text(
        json.dumps({"id": "q1", "question": "Find revenue", "qrels": {"e1": 2}, "judgment_status": "reviewed_evidence"}) + "\n"
    )
    output = tmp_path / "report.json"
    monkeypatch.setattr(run_eval, "get_stack", lambda: (FakeRetriever(), FakeIndex(), "fixture"))
    monkeypatch.setattr(
        "sys.argv",
        ["run_eval.py", "--dataset", str(dataset), "--output", str(output), "--modes", "dense"],
    )

    run_eval.main()
    report = json.loads(output.read_text())
    query = report["runs"][0]["queries"][0]
    assert report["snapshot_id"] == "fixture:abc"
    assert query["candidate_ids"] == ["e1"]
    assert query["metrics"]["recall@5"] == 1.0
    assert query["latency_ms"] >= 0
    assert report["runs"][0]["metrics"]["eligible_queries"] == 1


def test_runner_reuses_one_reranker_instance_for_all_queries(tmp_path, monkeypatch):
    dataset = tmp_path / "queries.jsonl"
    dataset.write_text(
        "\n".join(
            json.dumps({"id": f"q{i}", "question": f"question {i}", "qrels": {}}) for i in range(3)
        )
    )
    output = tmp_path / "report.json"

    class TrackingRetriever:
        def __init__(self):
            self.rerankers = []

        def retrieve(self, query, **kwargs):
            self.rerankers.append(kwargs["reranker"])
            return []

    constructed = []

    class FakeReranker:
        def __init__(self, top_k):
            constructed.append(top_k)

    retriever = TrackingRetriever()
    monkeypatch.setattr(run_eval, "get_stack", lambda: (retriever, FakeIndex(), "fixture"))
    monkeypatch.setattr(run_eval, "Reranker", FakeReranker)
    monkeypatch.setattr(
        "sys.argv",
        [
            "run_eval.py",
            "--dataset",
            str(dataset),
            "--output",
            str(output),
            "--modes",
            "reranked",
        ],
    )

    run_eval.main()

    assert constructed == [10]
    assert len(retriever.rerankers) == 3
    assert all(reranker is retriever.rerankers[0] for reranker in retriever.rerankers)


def test_shared_runner_requires_explicit_review_and_reports_progress():
    progress = []
    report = run_evaluation(
        [
            {"id": "reviewed", "question": "q", "qrels": {"e1": 2}, "judgment_status": "reviewed_evidence"},
            {"id": "draft", "question": "q", "qrels": {"e1": 3}, "judgment_status": "in_progress"},
        ],
        FakeRetriever(),
        FakeIndex(),
        "fixture",
        modes=["hybrid"],
        candidate_k=8,
        progress_callback=progress.append,
    )

    queries = report["runs"][0]["queries"]
    assert queries[0]["metrics"]["recall@5"] == 1.0
    assert queries[1]["metrics"]["recall@5"] is None
    assert progress == [1, 1]


def test_runner_default_reranker_factory_sets_top_k_not_model_name(monkeypatch):
    from finsight.evaluation import runner as runner_module
    from finsight.retrieval.reranker import Reranker

    captured = []
    real_init = Reranker.__init__

    def spy_init(self, model_name="BAAI/bge-reranker-v2-m3", top_k=5, **kwargs):
        real_init(self, model_name=model_name, top_k=top_k, **kwargs)
        captured.append((self.model_name, self.top_k))

    monkeypatch.setattr(Reranker, "__init__", spy_init)

    class TrackingRetriever:
        def retrieve(self, query, **kwargs):
            return []

    run_evaluation(
        [{"id": "q1", "question": "q", "qrels": {}, "judgment_status": "unreviewed"}],
        TrackingRetriever(),
        FakeIndex(),
        "fixture",
        modes=["reranked"],
        candidate_k=8,
    )

    assert captured == [("BAAI/bge-reranker-v2-m3", 10)]
    assert runner_module._default_reranker(5).top_k == 5
