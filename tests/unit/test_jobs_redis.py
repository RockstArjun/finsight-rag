"""Unit tests for Redis + RQ job backend, worker execution, cancellation, and eval jobs."""

from __future__ import annotations

import threading
import time
from decimal import Decimal

import fakeredis
import pytest
from rq import Queue, SimpleWorker

from finsight.api import observability, services
from finsight.jobs import queue as job_queue
from finsight.jobs.queue import AGENT_QUEUE_NAME, EVAL_QUEUE_NAME, RedisJobBackend
from finsight.observability.context import reset_correlation_id, set_correlation_id
from finsight.observability.repository import InMemoryTelemetryRepository
from finsight.observability.service import ObservabilityService
from finsight.runtime.engine import AgentRun, AgentRunStore, RunRequest
from finsight.runtime.errors import RunStorageError


class _InMemoryRunRepo:
    """Thread-safe RunRepository fake mimicking PostgresRunRepository guards."""

    def __init__(self) -> None:
        self.lock = threading.RLock()
        self.runs: dict[str, tuple[str, str, AgentRun]] = {}

    def _clone(self, run: AgentRun) -> AgentRun:
        cloned = AgentRun(
            run_id=run.run_id,
            request=run.request,
            org_id=run.org_id,
            user_id=run.user_id,
            status=run.status,
            trace=list(run.trace),
            evidence=list(run.evidence),
            calculations=list(run.calculations),
            answer=run.answer,
            error=run.error,
            correlation_id=run.correlation_id,
            trace_id=run.trace_id,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )
        return cloned

    def insert(self, run: AgentRun, idempotency_key: str, fingerprint: str) -> bool:
        with self.lock:
            for existing_idem, _, existing_run in self.runs.values():
                if existing_run.org_id == run.org_id and existing_idem == idempotency_key:
                    return False
            self.runs[run.run_id] = (idempotency_key, fingerprint, self._clone(run))
            return True

    def save(self, run: AgentRun) -> None:
        with self.lock:
            entry = self.runs.get(run.run_id)
            if entry is None:
                return
            idem, fp, current = entry
            if current.status == "cancelled" and run.status != "cancelled":
                return
            self.runs[run.run_id] = (idem, fp, self._clone(run))

    def load(self, run_id: str, org_id: str | None = None) -> AgentRun | None:
        with self.lock:
            entry = self.runs.get(run_id)
            if entry is None:
                return None
            stored = entry[2]
            if org_id is not None and stored.org_id != org_id:
                return None
            return self._clone(stored)

    def find_by_idempotency_key(
        self, idempotency_key: str, org_id: str = "__local__"
    ) -> tuple[AgentRun, str] | None:
        with self.lock:
            for idem, fp, stored in self.runs.values():
                if stored.org_id == org_id and idem == idempotency_key:
                    return self._clone(stored), fp
            return None

    def mark_interrupted(self, error: str) -> int:
        del error
        return 0

    def purge_expired(self, org_id: str, older_than_epoch: float) -> int:
        del org_id, older_than_epoch
        return 0


def _fake_gateway_factory(answer: str = "Apple revenue was $391B [ID ev-1]."):
    class _FakeGateway:
        def complete(self, request, *, provider_id=None):
            del request, provider_id
            from finsight.llm.types import Attempt, ChatResponse, Cost, Usage, UsageProvenance

            return ChatResponse(
                content=answer,
                provider_id="ollama",
                model_id="test-model",
                finish_reason="stop",
                usage=Usage(10, 5, 15, UsageProvenance.REPORTED),
                cost=Cost(Decimal("0"), "USD", "v1", UsageProvenance.ESTIMATED),
                attempts=(Attempt("ollama", "test-model", "success", 5.0, None),),
            )

    return _FakeGateway()


def test_redis_job_backend_requires_postgres_run_store(monkeypatch) -> None:
    monkeypatch.setenv("JOB_BACKEND", "redis")
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "")
    with pytest.raises(RunStorageError, match="AGENT_RUN_DATABASE_URL"):
        services.start_agent_run(
            {"workflow": "research", "query": "What was Apple revenue?"},
            "idem-requires-pg",
        )


def test_agent_run_worker_executes_detaches_and_preserves_correlation(monkeypatch) -> None:
    fake_redis = fakeredis.FakeRedis()
    backend = RedisJobBackend(connection=fake_redis)
    repo = _InMemoryRunRepo()
    store = AgentRunStore(repo, mark_interrupted_on_init=False)
    obs_service = ObservabilityService(InMemoryTelemetryRepository())

    monkeypatch.setenv("JOB_BACKEND", "redis")
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "postgresql://stub:stub@localhost:5432/finsight")
    monkeypatch.setattr(job_queue, "_job_backend", backend)
    monkeypatch.setattr(services, "_get_agent_store", lambda: store)
    monkeypatch.setattr(observability, "get_observability_service", lambda: obs_service)
    monkeypatch.setattr(services, "get_observability_service", lambda: obs_service)
    monkeypatch.setattr(
        services,
        "search",
        lambda *a, **kw: {
            "results": [
                {
                    "chunk_id": "ev-1",
                    "text": "Apple fiscal 2024 net sales were $391B.",
                    "metadata": {"ticker": "AAPL"},
                }
            ]
        },
    )
    monkeypatch.setattr(
        services,
        "gateway_provider_catalog",
        lambda: {"providers": [{"provider_id": "ollama", "ready": True, "models": ["qwen2.5"]}]},
    )
    monkeypatch.setattr("finsight.llm.gateway.create_gateway", lambda cfg: _fake_gateway_factory())

    token = set_correlation_id("corr-redis-worker-1")
    try:
        created = services.start_agent_run(
            {
                "workflow": "research",
                "query": "Summarize Apple revenue",
                "provider_id": "ollama",
                "model_id": "qwen2.5",
            },
            "idem-worker-1",
        )
        # Re-submitting with the same idempotency key does not enqueue a duplicate job.
        duplicate = services.start_agent_run(
            {
                "workflow": "research",
                "query": "Summarize Apple revenue",
                "provider_id": "ollama",
                "model_id": "qwen2.5",
            },
            "idem-worker-1",
        )
    finally:
        reset_correlation_id(token)

    assert created["run_id"] == duplicate["run_id"]
    assert created["status"] == "queued"
    assert created["run_id"] not in store._runs
    assert len(Queue(AGENT_QUEUE_NAME, connection=fake_redis).jobs) == 1

    worker = SimpleWorker([AGENT_QUEUE_NAME, EVAL_QUEUE_NAME], connection=fake_redis)
    worker.work(burst=True)

    finished = services.get_agent_run(created["run_id"])
    assert finished is not None
    assert finished["status"] == "completed"
    assert "[ID ev-1]" in finished["answer"]
    traces = obs_service.list_traces("__local__", correlation_id="corr-redis-worker-1")
    assert len(traces) == 1
    assert traces[0]["trace_id"] == finished["trace_id"]


def test_agent_run_cancel_before_and_during_worker(monkeypatch) -> None:
    fake_redis = fakeredis.FakeRedis()
    backend = RedisJobBackend(connection=fake_redis)
    repo = _InMemoryRunRepo()
    store = AgentRunStore(repo, mark_interrupted_on_init=False)

    monkeypatch.setenv("JOB_BACKEND", "redis")
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "postgresql://stub:stub@localhost:5432/finsight")
    monkeypatch.setattr(job_queue, "_job_backend", backend)
    monkeypatch.setattr(services, "_get_agent_store", lambda: store)

    # 1. Cancel before worker starts.
    queued = services.start_agent_run(
        {"workflow": "research", "query": "Cancel while queued"},
        "idem-cancel-queued",
    )
    cancelled = services.cancel_agent_run(queued["run_id"])
    assert cancelled is not None
    assert cancelled["status"] == "cancelled"
    assert backend.is_cancelled(queued["run_id"]) is True

    worker = SimpleWorker([AGENT_QUEUE_NAME], connection=fake_redis)
    worker.work(burst=True)
    assert services.get_agent_run(queued["run_id"])["status"] == "cancelled"

    # 2. Mid-run cancel: repository save guard prevents worker completion overwrite.
    req = RunRequest(workflow="research", query="Mid-run cancel")
    run_mid = AgentRun(run_id="11111111-1111-1111-1111-111111111111", request=req)
    repo.insert(run_mid, "idem-mid", req.fingerprint())
    cancelled_mid = services.cancel_agent_run(run_mid.run_id)
    assert cancelled_mid is not None and cancelled_mid["status"] == "cancelled"

    run_mid.status = "completed"
    repo.save(run_mid)
    loaded = repo.load(run_mid.run_id)
    assert loaded is not None and loaded.status == "cancelled"


def test_evaluation_job_runs_in_redis_worker_and_rejects_overlap(monkeypatch, tmp_path) -> None:
    fake_redis = fakeredis.FakeRedis()
    backend = RedisJobBackend(connection=fake_redis)
    dataset = tmp_path / "queries.jsonl"
    dataset.write_text('{"id":"q1","query":"test"}\n')
    report = tmp_path / "latest.json"

    monkeypatch.setenv("JOB_BACKEND", "redis")
    monkeypatch.setenv("EVAL_DATASET_PATH", str(dataset))
    monkeypatch.setenv("EVAL_REPORT_PATH", str(report))
    monkeypatch.setattr(job_queue, "_job_backend", backend)
    monkeypatch.setattr(services, "get_stack", lambda: (object(), type("Idx", (), {"manifest": {"snapshot_id": "snap:1"}})(), "col"))
    monkeypatch.setattr(services, "get_reranker", lambda top_k: None)
    monkeypatch.setattr("finsight.evaluation.dataset.load_dataset", lambda _p: [{"id": "q1"}])
    monkeypatch.setattr(
        "finsight.evaluation.runner.run_evaluation",
        lambda *a, progress_callback=None, **kw: (progress_callback(1) if progress_callback else None),
    )

    started = services.start_evaluation(["hybrid"], 12)
    assert started["status"] == "queued"
    with pytest.raises(RuntimeError, match="already in progress"):
        services.start_evaluation(["dense"], 12)

    assert len(Queue(EVAL_QUEUE_NAME, connection=fake_redis).jobs) == 1
    worker = SimpleWorker([EVAL_QUEUE_NAME], connection=fake_redis)
    worker.work(burst=True)

    done = services.evaluation_job_status()
    assert done["status"] == "complete"
    assert done["snapshot_id"] == "snap:1"
    assert done["progress"] == {"completed": 1, "total": 1}
    assert time.time() > 0
