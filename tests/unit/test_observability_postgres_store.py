"""Mocked unit tests for PostgresTelemetryRepository SQL contracts and error handling."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Self

import psycopg
import pytest

from finsight.observability.models import TelemetrySpan, TelemetryStoreError, TelemetryTrace
from finsight.observability.postgres_store import PostgresTelemetryRepository


class _FakeCursor:
    def __init__(self, conn: _FakeConnection) -> None:
        self._conn = conn
        self.rowcount = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        return None

    def execute(self, query: str, params=None) -> None:
        self._conn.executed.append((query, params))
        if self._conn.raise_on_sql and self._conn.raise_on_sql in query:
            raise psycopg.OperationalError("simulated failure")
        if query.strip().startswith("DELETE"):
            self.rowcount = self._conn.delete_rowcount

    def fetchone(self):
        return self._conn.next_fetchone.pop(0) if self._conn.next_fetchone else None

    def fetchall(self):
        return self._conn.next_fetchall.pop(0) if self._conn.next_fetchall else []


class _FakeConnection:
    def __init__(self) -> None:
        self.executed: list[tuple[str, Any]] = []
        self.next_fetchone: list[Any] = []
        self.next_fetchall: list[Any] = []
        self.raise_on_sql: str | None = None
        self.delete_rowcount = 1
        self.closed = False

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        return None

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self)

    def close(self) -> None:
        self.closed = True


def test_postgres_telemetry_rejects_bad_prefix():
    with pytest.raises(ValueError, match="invalid table prefix"):
        PostgresTelemetryRepository("postgresql://u@localhost/db", table_prefix="bad-prefix!")


def test_postgres_telemetry_crud_thresholds_and_purge(monkeypatch):
    conn = _FakeConnection()
    monkeypatch.setattr(psycopg, "connect", lambda *a, **k: conn)
    repo = PostgresTelemetryRepository("postgresql://u@localhost/db", table_prefix="m5_test_")

    conn.next_fetchone.append((1,))
    assert repo.ping() is True
    assert any("CREATE TABLE IF NOT EXISTS m5_test_telemetry_traces" in sql for sql, _ in conn.executed)

    trace = TelemetryTrace(
        trace_id="t" * 32,
        correlation_id="corr-1",
        org_id="org-1",
        user_id="u-1",
        operation="retrieval.search",
        endpoint="/api/v1/retrieval/search",
        status="ok",
        duration_ms=14.5,
        attributes={"mode": "hybrid", "prompt": "redact-me"},
    )
    span = TelemetrySpan(
        span_id="s" * 16,
        trace_id=trace.trace_id,
        parent_span_id="root",
        org_id="org-1",
        name="retrieval.query",
        kind="retrieval",
        status="ok",
        duration_ms=12.0,
    )
    repo.save_trace(trace, [span])
    assert any(sql == "COMMIT" for sql, _ in conn.executed)

    now_dt = datetime(2026, 12, 18, tzinfo=UTC)
    trace_row = (
        trace.trace_id,
        trace.correlation_id,
        trace.org_id,
        trace.user_id,
        trace.operation,
        trace.endpoint,
        trace.status,
        None,
        14.5,
        0,
        0,
        0,
        0.0,
        0,
        False,
        0,
        0,
        0.0,
        1,
        {"mode": "hybrid"},
        now_dt,
        now_dt,
    )
    span_row = (
        span.span_id,
        span.trace_id,
        span.parent_span_id,
        span.org_id,
        span.name,
        span.kind,
        span.status,
        12.0,
        {},
        now_dt,
        now_dt,
    )
    conn.next_fetchall.append([trace_row])
    listed = repo.list_traces("org-1", status="ok", operation="retrieval.search", correlation_id="corr-1")
    assert len(listed) == 1 and listed[0].trace_id == trace.trace_id

    conn.next_fetchone.append(trace_row)
    conn.next_fetchall.append([span_row])
    detail = repo.get_trace("org-1", trace.trace_id)
    assert detail is not None and len(detail[1]) == 1

    conn.next_fetchone.append(None)
    assert repo.get_trace("org-2", trace.trace_id) is None

    conn.next_fetchall.append([trace_row])
    assert len(repo.list_traces_in_window("org-1", since_epoch=0.0)) == 1

    conn.next_fetchall.append([span_row])
    assert len(repo.list_spans_for_traces("org-1", [trace.trace_id])) == 1
    assert repo.list_spans_for_traces("org-1", []) == []

    # Default thresholds when none stored, then update
    conn.next_fetchone.append(None)
    defaults = repo.get_thresholds("org-1")
    assert defaults.max_p95_latency_ms == 5000.0

    conn.next_fetchone.append(
        ("org-1", 5000.0, 10.0, 25.0, 50.0, 50.0, 30, now_dt)
    )
    updated = repo.update_thresholds("org-1", max_p95_latency_ms=2500.0, retention_days=14)
    assert updated.max_p95_latency_ms == 2500.0
    assert updated.retention_days == 14

    conn.delete_rowcount = 3
    assert repo.purge_expired("org-1", 100.0) == 3

    # Rollback on DB failure during save_trace
    conn.executed.clear()
    conn.raise_on_sql = "INSERT INTO m5_test_telemetry_traces"
    with pytest.raises(TelemetryStoreError, match="telemetry storage is unavailable"):
        repo.save_trace(trace, [span])
    assert any(sql == "ROLLBACK" for sql, _ in conn.executed)
