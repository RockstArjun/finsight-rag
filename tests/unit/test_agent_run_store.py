"""Durable run-store behavior, exercised with an in-memory fake repository."""

import copy
import threading
import time

import pytest
from fastapi.testclient import TestClient

from finsight.api import main, services
from finsight.runtime.engine import (
    INTERRUPTED_ERROR,
    AgentRun,
    AgentRunStore,
    AgentRuntime,
    RunRequest,
)
from finsight.runtime.errors import RunStorageError


class FakeRepository:
    """Mimics PostgresRunRepository: stores independent copies, like a database would."""

    def __init__(self):
        self.rows: dict[str, dict] = {}
        self.saves = 0
        self.fail_saves = False

    @staticmethod
    def _copy(run: AgentRun) -> AgentRun:
        return AgentRun(
            run_id=run.run_id,
            org_id=run.org_id,
            user_id=run.user_id,
            request=RunRequest.from_dict(copy.deepcopy(run.request.to_dict())),
            status=run.status,
            trace=copy.deepcopy(run.trace),
            evidence=copy.deepcopy(run.evidence),
            calculations=copy.deepcopy(run.calculations),
            answer=run.answer,
            error=run.error,
            created_at=run.created_at,
            updated_at=run.updated_at,
        )

    def insert(self, run, idempotency_key, fingerprint):
        if any(
            row["key"] == idempotency_key and row["run"].org_id == run.org_id
            for row in self.rows.values()
        ):
            return False
        self.rows[run.run_id] = {"key": idempotency_key, "fp": fingerprint, "run": self._copy(run)}
        return True

    def save(self, run):
        if self.fail_saves:
            raise RunStorageError("down")
        self.saves += 1
        self.rows[run.run_id]["run"] = self._copy(run)

    def load(self, run_id, org_id=None):
        row = self.rows.get(run_id)
        if not row:
            return None
        if org_id is not None and row["run"].org_id != org_id:
            return None
        return self._copy(row["run"])

    def find_by_idempotency_key(self, idempotency_key, org_id="__local__"):
        for row in self.rows.values():
            if row["key"] == idempotency_key and row["run"].org_id == org_id:
                return self._copy(row["run"]), row["fp"]
        return None

    def purge_expired(self, org_id, older_than_epoch):
        to_delete = [
            rid
            for rid, row in self.rows.items()
            if row["run"].org_id == org_id
            and row["run"].status in {"completed", "failed", "cancelled"}
            and row["run"].updated_at < older_than_epoch
        ]
        for rid in to_delete:
            del self.rows[rid]
        return len(to_delete)

    def mark_interrupted(self, error):
        changed = 0
        for row in self.rows.values():
            run = row["run"]
            if run.status not in {"completed", "failed", "cancelled"}:
                run.status, run.error = "failed", error
                run.trace.append({"sequence": len(run.trace) + 1, "phase": "interrupted",
                                  "detail": "API restarted before the run finished."})
                changed += 1
        return changed


def search(query, mode, top_k, filters):
    return {"results": [{"chunk_id": "ev-1", "text": "Revenue was 100.", "metadata": {"ticker": "ACME"}}]}


def synthesize(*_args):
    return "Revenue was 100 [ID ev-1]."


def test_every_state_change_is_written_through_and_survives_restart():
    repo = FakeRepository()
    store = AgentRunStore(repo)
    assert store.backend == "postgres"
    run, created = store.create(RunRequest("research", "What is revenue?"), "durable-1")
    assert created and repo.rows[run.run_id]["run"].status == "queued"

    AgentRuntime(search, synthesize).execute(run)
    store.release(run.run_id)

    stored = repo.rows[run.run_id]["run"]
    assert stored.status == "completed"
    assert [step["phase"] for step in stored.trace] == ["started", "retrieving", "synthesizing", "completed"]
    assert repo.saves >= 4

    restarted = AgentRunStore(repo)  # simulates a new API process
    reloaded = restarted.get(run.run_id)
    assert reloaded is not None and reloaded.snapshot()["answer"] == run.answer
    assert reloaded.snapshot()["evidence"] == run.evidence


def test_idempotency_keys_survive_restart_and_detect_conflicts():
    repo = FakeRepository()
    request = RunRequest("research", "What is revenue?", scopes=({"ticker": "ACME"},))
    first, _ = AgentRunStore(repo).create(request, "idem-1")

    restarted = AgentRunStore(repo)
    # Requests rebuilt from JSON (lists, not tuples) still match the stored fingerprint.
    rebuilt = RunRequest.from_dict(request.to_dict())
    duplicate, created = restarted.create(rebuilt, "idem-1")
    assert not created and duplicate.run_id == first.run_id
    with pytest.raises(ValueError, match="different request"):
        restarted.create(RunRequest("research", "Something else?"), "idem-1")


def test_runs_left_running_by_a_dead_process_are_marked_interrupted():
    repo = FakeRepository()
    store = AgentRunStore(repo)
    run, _ = store.create(RunRequest("research", "What is revenue?"), "crash-1")
    run.transition("running")  # process "dies" here

    reloaded = AgentRunStore(repo).get(run.run_id)
    assert reloaded.status == "failed"
    assert reloaded.error == INTERRUPTED_ERROR
    assert reloaded.trace[-1]["phase"] == "interrupted"


def test_insert_race_resolves_to_the_winning_record():
    repo = FakeRepository()
    request = RunRequest("research", "What is revenue?")
    other_process = AgentRunStore(repo)
    winner, _ = AgentRunStore(repo).create(request, "race")

    real_find = repo.find_by_idempotency_key
    calls = []

    def find_after_lost_insert(key, org_id="__local__"):
        calls.append(key)
        return None if len(calls) == 1 else real_find(key, org_id=org_id)  # first read misses winner

    repo.find_by_idempotency_key = find_after_lost_insert
    resolved, created = other_process.create(request, "race")
    assert not created and resolved.run_id == winner.run_id

    calls.clear()
    with pytest.raises(ValueError, match="different request"):
        other_process.create(RunRequest("research", "Other question?"), "race")


def test_storage_outage_does_not_crash_an_in_flight_run(caplog):
    repo = FakeRepository()
    store = AgentRunStore(repo)
    run, _ = store.create(RunRequest("research", "What is revenue?"), "outage")
    repo.fail_saves = True
    result = AgentRuntime(search, synthesize).execute(run)
    assert result["status"] == "completed"
    assert "persistence failed" in caplog.text
    assert "Revenue" not in caplog.text


def test_release_keeps_live_runs_and_is_noop_without_repository():
    memory = AgentRunStore()
    run, _ = memory.create(RunRequest("research", "x"), "mem")
    memory.release(run.run_id)
    assert memory.get(run.run_id) is run
    assert memory.backend == "memory"

    store = AgentRunStore(FakeRepository())
    live, _ = store.create(RunRequest("research", "x"), "live")
    store.release(live.run_id)
    assert store.get(live.run_id) is live  # not terminal, so it stays in memory


def test_cancel_applies_while_retrieving():
    store = AgentRunStore()
    run, _ = store.create(RunRequest("research", "x"), "retrieving-cancel")
    run.transition("running")
    run.transition("retrieving")
    store.cancel(run.run_id)
    assert run.cancel_event.is_set()


def test_cancel_interrupts_a_blocked_model_call_promptly():
    release = threading.Event()

    def slow_synthesize(*_args):
        release.wait(5)
        return "late answer [ID ev-1]"

    run = AgentRun("slow", RunRequest("research", "What is revenue?"))
    runtime = AgentRuntime(search, slow_synthesize)
    errors = []

    def execute():
        try:
            runtime.execute(run)
        except InterruptedError as exc:
            errors.append(exc)

    worker = threading.Thread(target=execute)
    worker.start()
    deadline = time.monotonic() + 2
    while run.status != "synthesizing" and time.monotonic() < deadline:
        time.sleep(0.01)
    started = time.monotonic()
    run.cancel_event.set()
    worker.join(2)
    release.set()
    assert not worker.is_alive()
    assert errors and time.monotonic() - started < 1.5
    assert run.answer == ""


def test_model_call_deadline_raises_timeout():
    release = threading.Event()
    runtime = AgentRuntime(search, lambda *_args: release.wait(5) and "late")
    run = AgentRun("deadline", RunRequest("research", "What is revenue?", deadline_seconds=1))
    with pytest.raises(TimeoutError):
        runtime.execute(run)
    release.set()


def test_model_call_errors_propagate_from_helper_thread():
    def broken(*_args):
        raise RuntimeError("provider failed")

    run = AgentRun("err", RunRequest("research", "What is revenue?"))
    with pytest.raises(RuntimeError, match="provider failed"):
        AgentRuntime(search, broken).execute(run)


def test_services_select_store_from_environment(monkeypatch):
    monkeypatch.setattr(services, "_agent_store", None)
    assert services._get_agent_store().backend == "memory"
    assert services.agent_run_store_status() == "memory"

    created = []

    class StubRepository(FakeRepository):
        def __init__(self, dsn):
            super().__init__()
            created.append(dsn)

        def ping(self):
            return True

    from finsight.runtime import postgres_store

    monkeypatch.setattr(services, "_agent_store", None)
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "postgresql://example/finsight")
    monkeypatch.setattr(postgres_store, "PostgresRunRepository", StubRepository)
    assert services._get_agent_store().backend == "postgres"
    assert services.agent_run_store_status() == "postgres"
    assert created == ["postgresql://example/finsight"]


def test_unreachable_database_fails_closed_with_503(monkeypatch):
    from finsight.runtime import postgres_store

    def unavailable(_dsn):
        raise RunStorageError("agent run storage is unavailable")

    monkeypatch.setattr(services, "_agent_store", None)
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "postgresql://secret-user:secret-pass@db/finsight")
    monkeypatch.setattr(postgres_store, "PostgresRunRepository", unavailable)

    assert services.agent_run_store_status() == "unavailable: RunStorageError"
    client = TestClient(main.app)
    response = client.post(
        "/api/v1/agents/runs",
        json={"workflow": "research", "query": "What is revenue?"},
        headers={"Idempotency-Key": "db-down"},
    )
    assert response.status_code == 503
    assert "secret" not in response.text
