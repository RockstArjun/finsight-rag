"""Offline unit tests for PostgresRunRepository using a fake psycopg module."""

from __future__ import annotations

import builtins
import json
import sys
import types
import uuid
from datetime import UTC, datetime
from typing import Self

import pytest

from finsight.runtime.engine import AgentRun, RunRequest
from finsight.runtime.errors import RunStorageError
from finsight.runtime.postgres_store import SCHEMA_SQL, PostgresRunRepository


class _FakeError(Exception):
    pass


class _FakeOperationalError(_FakeError):
    pass


class _FakeCursor:
    def __init__(self, conn: _FakeConnection) -> None:
        self._conn = conn
        self.rowcount = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args) -> None:
        return None

    def execute(self, sql: str, params=None) -> None:
        self._conn.executed.append((sql, params))
        handler = self._conn.handler
        if handler is not None:
            handler(self, sql, params)

    def fetchone(self):
        return self._conn.next_fetchone.pop(0) if self._conn.next_fetchone else None


class _FakeConnection:
    def __init__(self, handler=None) -> None:
        self.closed = False
        self.executed: list[tuple[str, object]] = []
        self.next_fetchone: list[object] = []
        self.handler = handler
        self.close_calls = 0

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self)

    def close(self) -> None:
        self.closed = True
        self.close_calls += 1


def _install_fake_psycopg(monkeypatch, handler=None):
    connections: list[_FakeConnection] = []
    connect_kwargs: list[tuple[str, dict]] = []

    def connect(dsn: str, **kwargs):
        connect_kwargs.append((dsn, kwargs))
        conn = _FakeConnection(handler=handler)
        connections.append(conn)
        return conn

    fake_module = types.ModuleType("psycopg")
    fake_module.Error = _FakeError
    fake_module.OperationalError = _FakeOperationalError
    fake_module.connect = connect
    monkeypatch.setitem(sys.modules, "psycopg", fake_module)
    return connections, connect_kwargs


def test_missing_psycopg_raises_run_storage_error(monkeypatch):
    monkeypatch.delitem(sys.modules, "psycopg", raising=False)
    real_import = builtins.__import__

    def fail_psycopg(name, *args, **kwargs):
        if name == "psycopg":
            raise ImportError("no psycopg")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fail_psycopg)
    with pytest.raises(RunStorageError, match="psycopg is required"):
        PostgresRunRepository("postgresql://localhost/finsight")


def test_init_executes_schema_and_connects_with_autocommit(monkeypatch):
    connections, connect_kwargs = _install_fake_psycopg(monkeypatch)
    repo = PostgresRunRepository("postgresql://localhost/finsight", connect_timeout=7)
    assert len(connections) == 1
    assert connect_kwargs == [
        (
            "postgresql://localhost/finsight",
            {
                "autocommit": True,
                "connect_timeout": 7,
                "application_name": "finsight-agent-runtime",
            },
        )
    ]
    assert connections[0].executed[0][0] == SCHEMA_SQL
    repo.close()


def test_ping_insert_save_load_find_and_mark_interrupted(monkeypatch):
    connections, _ = _install_fake_psycopg(monkeypatch)
    repo = PostgresRunRepository("postgresql://localhost/finsight")
    conn = connections[0]

    # ping()
    conn.next_fetchone.append((1,))
    assert repo.ping() is True
    conn.next_fetchone.append((0,))
    assert repo.ping() is False

    # insert(): True when returning row_id, False on conflict
    request = RunRequest(
        "comparison",
        "Compare revenue",
        scopes=({"ticker": "AAPL"}, {"ticker": "MSFT"}),
        calculations=({"tool": "calculate_growth_rate", "start_value": 10, "end_value": 12},),
    )
    run_id = str(uuid.uuid4())
    run = AgentRun(
        run_id=run_id,
        request=request,
        status="queued",
        trace=[{"sequence": 1, "phase": "started", "detail": "ok"}],
        evidence=[{"chunk_id": "c1", "text": "100"}],
        calculations=[{"tool": "calculate_growth_rate", "result_percent": 20.0}],
        answer="",
        error=None,
        created_at=1700000000.0,
        updated_at=1700000001.0,
    )
    conn.next_fetchone.append((run_id,))
    assert repo.insert(run, "key-1", request.fingerprint()) is True
    conn.next_fetchone.append(None)
    assert repo.insert(run, "key-1", request.fingerprint()) is False

    # save() serializes JSONB fields
    run.status = "completed"
    run.answer = "Done [ID c1]."
    repo.save(run)
    save_sql, save_params = conn.executed[-1]
    assert "UPDATE agent_runs" in save_sql
    assert save_params[0] == "completed"
    assert json.loads(save_params[1]) == run.trace
    assert json.loads(save_params[2]) == run.evidence
    assert json.loads(save_params[3]) == run.calculations
    assert save_params[4] == "Done [ID c1]."
    assert save_params[7] == run_id

    # load(): non-UUID short-circuits without executing SQL
    count_before = len(conn.executed)
    assert repo.load("not-a-uuid") is None
    assert len(conn.executed) == count_before

    # load(): missing row
    conn.next_fetchone.append(None)
    assert repo.load(run_id) is None

    # load(): valid row
    created_dt = datetime.fromtimestamp(1700000000.0, tz=UTC)
    updated_dt = datetime.fromtimestamp(1700000005.0, tz=UTC)
    row = (
        uuid.UUID(run_id),
        "__local__",
        None,
        request.to_dict(),
        "completed",
        run.trace,
        run.evidence,
        run.calculations,
        "Done [ID c1].",
        None,
        created_dt,
        updated_dt,
    )
    conn.next_fetchone.append(row)
    loaded = repo.load(run_id)
    assert loaded is not None
    assert loaded.run_id == run_id
    assert loaded.request == request
    assert loaded.status == "completed"
    assert loaded.answer == "Done [ID c1]."
    assert loaded.updated_at == updated_dt.timestamp()

    # find_by_idempotency_key(): absent and present
    conn.next_fetchone.append(None)
    assert repo.find_by_idempotency_key("missing") is None
    conn.next_fetchone.append(row + (request.fingerprint(),))
    found = repo.find_by_idempotency_key("key-1")
    assert found is not None
    assert found[0].run_id == run_id
    assert found[1] == request.fingerprint()

    # mark_interrupted(): returns cursor rowcount
    def set_rowcount(cur, _sql, _params):
        cur.rowcount = 3

    conn.handler = set_rowcount
    assert repo.mark_interrupted("interrupted") == 3


def test_close_reconnects_and_errors_map_to_run_storage_error(monkeypatch):
    connections, _ = _install_fake_psycopg(monkeypatch)
    repo = PostgresRunRepository("postgresql://localhost/finsight")
    assert len(connections) == 1

    # close() clears _conn; next call reconnects
    repo.close()
    assert connections[0].closed is True
    # calling close() again when _conn is None is a safe no-op
    repo.close()

    repo._connection()
    assert len(connections) == 2

    # closed connection triggers reconnect
    connections[1].closed = True
    assert repo._connection() is connections[2]
    assert len(connections) == 3

    # OperationalError closes and drops _conn, then raises RunStorageError
    def raise_operational(_cur, _sql, _params):
        raise _FakeOperationalError("lost socket")

    connections[2].handler = raise_operational
    with pytest.raises(RunStorageError, match="unavailable"):
        repo.ping()
    assert connections[2].closed is True
    assert repo._conn is None

    # Next call after OperationalError opens a fresh connection
    assert repo._connection() is connections[3]
    assert len(connections) == 4

    # Generic psycopg.Error maps to RunStorageError without closing the connection
    def raise_generic(_cur, _sql, _params):
        raise _FakeError("bad sql")

    connections[3].handler = raise_generic
    with pytest.raises(RunStorageError, match="operation failed"):
        repo.ping()
    assert connections[3].closed is False


def test_custom_table_name_and_validation(monkeypatch):
    connections, _ = _install_fake_psycopg(monkeypatch)
    with pytest.raises(ValueError, match="invalid table name"):
        PostgresRunRepository(
            "postgresql://localhost/finsight",
            table_name="agent_runs; DROP TABLE x",
        )
    assert len(connections) == 0

    repo = PostgresRunRepository("postgresql://localhost/finsight", table_name="agent_runs_test")
    conn = connections[0]
    assert "CREATE TABLE IF NOT EXISTS agent_runs_test" in conn.executed[0][0]
    assert "agent_runs_test_status_idx" in conn.executed[0][0]

    conn.next_fetchone.append(None)
    assert repo.load(str(uuid.uuid4())) is None
    assert "FROM agent_runs_test WHERE run_id" in conn.executed[-1][0]

    conn.next_fetchone.append(None)
    assert repo.find_by_idempotency_key("k") is None
    assert "WHERE org_id = %s AND idempotency_key = %s" in conn.executed[-1][0]

    repo.mark_interrupted("err")
    assert "UPDATE agent_runs_test" in conn.executed[-1][0]

    def set_purged(cur, _sql, _params):
        cur.rowcount = 2

    conn.handler = set_purged
    assert repo.purge_expired("org-1", 1700000000.0) == 2
    assert "DELETE FROM agent_runs_test" in conn.executed[-1][0]
    assert repo.load(str(uuid.uuid4()), org_id="org-1") is None
    assert "AND org_id = %s" in conn.executed[-1][0]

