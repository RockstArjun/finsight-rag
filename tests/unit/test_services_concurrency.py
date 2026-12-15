import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock

import pytest

from finsight.api import services


def test_get_stack_initializes_only_once_under_concurrent_requests(monkeypatch):
    monkeypatch.setattr(services, "_stack", None)
    calls = []
    guard = Lock()
    expected = (object(), object(), "fixture")

    def build():
        with guard:
            calls.append(1)
        time.sleep(0.03)
        return expected

    monkeypatch.setattr(services, "_build_stack", build)
    with ThreadPoolExecutor(max_workers=12) as pool:
        stacks = list(pool.map(lambda _: services.get_stack(), range(48)))

    assert calls == [1]
    assert all(stack is expected for stack in stacks)


def test_reranker_model_initializes_once_without_sharing_request_top_k(monkeypatch):
    from finsight.retrieval import reranker as reranker_module

    monkeypatch.setattr(services, "_reranker_model", None)
    model = object()
    constructed = []

    class FakeReranker:
        def __init__(self, top_k=5, model=None, **kwargs):
            self.top_k = top_k
            self.model = model
            constructed.append(self)

        def _get_model(self):
            time.sleep(0.02)
            return model

    monkeypatch.setattr(reranker_module, "Reranker", FakeReranker)
    with ThreadPoolExecutor(max_workers=8) as pool:
        rerankers = list(pool.map(services.get_reranker, [1, 2, 3, 4, 5, 6, 7, 8]))

    assert services._reranker_model is model
    assert len(constructed) == 9  # one lazy model owner, then one request wrapper per caller
    assert [item.top_k for item in rerankers] == list(range(1, 9))
    assert all(item.model is model for item in rerankers)


def test_evaluation_job_rejects_overlapping_runs(monkeypatch):
    class DeferredExecutor:
        def __init__(self):
            self.submitted = []

        def submit(self, function, *args):
            self.submitted.append((function, args))

    executor = DeferredExecutor()
    monkeypatch.setattr(services, "_evaluation_job", {"job_id": None, "status": "idle", "progress": {}})
    monkeypatch.setattr(services, "_evaluation_lock", Lock())
    monkeypatch.setattr(services, "_evaluation_executor", executor)

    first = services.start_evaluation(["hybrid"], 24)
    assert first["status"] == "queued"
    assert len(executor.submitted) == 1
    with pytest.raises(RuntimeError, match="already in progress"):
        services.start_evaluation(["dense"], 24)
