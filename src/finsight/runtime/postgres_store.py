"""PostgreSQL-backed durable storage for agent runs.

Enable it by setting ``AGENT_RUN_DATABASE_URL`` (a libpq URL such as
``postgresql://user@localhost:5432/finsight``). The table is created on first use.

Stored data: the validated run request, status, trace, retrieved evidence, deterministic
calculations, the cited answer, and a sanitized error. Credentials and provider
internals are never written.
"""

from __future__ import annotations

import json
import re
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from threading import RLock
from typing import Any

from finsight.runtime.engine import AgentRun, RunRequest
from finsight.runtime.errors import RunStorageError

_TABLE_NAME_RE = re.compile(r"^[a-z_][a-z0-9_]{0,62}$")


def _schema_sql(table_name: str) -> str:
    return f"""
CREATE TABLE IF NOT EXISTS {table_name} (
    run_id            UUID PRIMARY KEY,
    org_id            TEXT NOT NULL DEFAULT '__local__',
    user_id           TEXT,
    idempotency_key   TEXT NOT NULL,
    request_fingerprint TEXT NOT NULL,
    workflow          TEXT NOT NULL,
    request           JSONB NOT NULL,
    status            TEXT NOT NULL,
    trace             JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence          JSONB NOT NULL DEFAULT '[]'::jsonb,
    calculations      JSONB NOT NULL DEFAULT '[]'::jsonb,
    answer            TEXT NOT NULL DEFAULT '',
    error             TEXT,
    created_at        TIMESTAMPTZ NOT NULL,
    updated_at        TIMESTAMPTZ NOT NULL,
    CONSTRAINT {table_name}_status_check CHECK (status IN (
        'queued', 'running', 'retrieving', 'synthesizing', 'completed', 'failed', 'cancelled'
    ))
);
ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS org_id TEXT NOT NULL DEFAULT '__local__';
ALTER TABLE {table_name} ADD COLUMN IF NOT EXISTS user_id TEXT;
ALTER TABLE {table_name} DROP CONSTRAINT IF EXISTS {table_name}_idempotency_key_key;
CREATE UNIQUE INDEX IF NOT EXISTS {table_name}_org_idem_idx
    ON {table_name} (org_id, idempotency_key);
CREATE INDEX IF NOT EXISTS {table_name}_org_created_idx
    ON {table_name} (org_id, created_at DESC);
CREATE INDEX IF NOT EXISTS {table_name}_status_idx ON {table_name} (status)
    WHERE status NOT IN ('completed', 'failed', 'cancelled');
CREATE INDEX IF NOT EXISTS {table_name}_created_at_idx ON {table_name} (created_at DESC);
"""


SCHEMA_SQL = _schema_sql("agent_runs")

_COLUMNS = (
    "run_id, org_id, user_id, request, status, trace, evidence, calculations, answer, error, "
    "created_at, updated_at"
)


def _ts(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, tz=UTC)


def _json(value: Any) -> str:
    return json.dumps(value, default=str)


class PostgresRunRepository:
    """Write-through repository used by ``AgentRunStore``.

    One autocommit connection guarded by a lock is sufficient for the local,
    single-process API; it reconnects if the connection is lost.
    """

    def __init__(
        self, dsn: str, *, connect_timeout: int = 5, table_name: str = "agent_runs"
    ) -> None:
        if not _TABLE_NAME_RE.fullmatch(table_name):
            raise ValueError("invalid table name")
        try:
            import psycopg  # imported lazily so the API runs without the driver
        except ImportError as exc:
            raise RunStorageError("psycopg is required for AGENT_RUN_DATABASE_URL") from exc

        self._psycopg = psycopg
        self._dsn = dsn
        self._connect_timeout = connect_timeout
        self._table = table_name
        self._lock = RLock()
        self._conn = None
        with self._cursor() as cur:
            cur.execute(_schema_sql(self._table))

    def _connection(self):
        if self._conn is None or self._conn.closed:
            self._conn = self._psycopg.connect(
                self._dsn,
                autocommit=True,
                connect_timeout=self._connect_timeout,
                application_name="finsight-agent-runtime",
            )
        return self._conn

    @contextmanager
    def _cursor(self) -> Iterator[Any]:
        with self._lock:
            try:
                with self._connection().cursor() as cur:
                    yield cur
            except self._psycopg.OperationalError as exc:
                # Drop a broken connection so the next call reconnects.
                if self._conn is not None:
                    self._conn.close()
                self._conn = None
                raise RunStorageError("agent run storage is unavailable") from exc
            except self._psycopg.Error as exc:
                raise RunStorageError("agent run storage operation failed") from exc

    def ping(self) -> bool:
        with self._cursor() as cur:
            cur.execute("SELECT 1")
            return cur.fetchone() == (1,)

    def insert(self, run: AgentRun, idempotency_key: str, fingerprint: str) -> bool:
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._table} (
                    run_id, org_id, user_id, idempotency_key, request_fingerprint, workflow,
                    request, status, trace, evidence, calculations, answer, error,
                    created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s::jsonb, %s::jsonb, %s::jsonb,
                          %s, %s, %s, %s)
                ON CONFLICT (org_id, idempotency_key) DO NOTHING
                RETURNING run_id
                """,
                (
                    run.run_id,
                    run.org_id,
                    run.user_id,
                    idempotency_key,
                    fingerprint,
                    run.request.workflow,
                    _json(run.request.to_dict()),
                    run.status,
                    _json(run.trace),
                    _json(run.evidence),
                    _json(run.calculations),
                    run.answer,
                    run.error,
                    _ts(run.created_at),
                    _ts(run.updated_at),
                ),
            )
            return cur.fetchone() is not None

    def save(self, run: AgentRun) -> None:
        guard = "" if run.status == "cancelled" else " AND status != 'cancelled'"
        with self._cursor() as cur:
            cur.execute(
                f"""
                UPDATE {self._table}
                   SET status = %s, trace = %s::jsonb, evidence = %s::jsonb,
                       calculations = %s::jsonb, answer = %s, error = %s, updated_at = %s
                 WHERE run_id = %s{guard}
                """,
                (
                    run.status,
                    _json(run.trace),
                    _json(run.evidence),
                    _json(run.calculations),
                    run.answer,
                    run.error,
                    _ts(run.updated_at),
                    run.run_id,
                ),
            )

    def load(self, run_id: str, org_id: str | None = None) -> AgentRun | None:
        try:
            uuid.UUID(run_id)
        except ValueError:
            return None  # not a UUID, so it cannot exist
        with self._cursor() as cur:
            if org_id is not None:
                cur.execute(
                    f"SELECT {_COLUMNS} FROM {self._table} WHERE run_id = %s AND org_id = %s",
                    (run_id, org_id),
                )
            else:
                cur.execute(f"SELECT {_COLUMNS} FROM {self._table} WHERE run_id = %s", (run_id,))
            row = cur.fetchone()
        return self._row_to_run(row) if row else None

    def find_by_idempotency_key(
        self, idempotency_key: str, org_id: str = "__local__"
    ) -> tuple[AgentRun, str] | None:
        with self._cursor() as cur:
            cur.execute(
                f"SELECT {_COLUMNS}, request_fingerprint FROM {self._table} "
                "WHERE org_id = %s AND idempotency_key = %s",
                (org_id, idempotency_key),
            )
            row = cur.fetchone()
        if not row:
            return None
        return self._row_to_run(row[:-1]), row[-1]

    def mark_interrupted(self, error: str) -> int:
        now = datetime.now(tz=UTC)
        with self._cursor() as cur:
            cur.execute(
                f"""
                UPDATE {self._table}
                   SET status = 'failed',
                       error = %s,
                       updated_at = %s,
                       trace = trace || jsonb_build_array(jsonb_build_object(
                           'sequence', jsonb_array_length(trace) + 1,
                           'phase', 'interrupted',
                           'detail', 'API restarted before the run finished.'))
                 WHERE status NOT IN ('completed', 'failed', 'cancelled')
                """,
                (error, now),
            )
            return cur.rowcount

    def purge_expired(self, org_id: str, older_than_epoch: float) -> int:
        cutoff = _ts(older_than_epoch)
        with self._cursor() as cur:
            cur.execute(
                f"""
                DELETE FROM {self._table}
                 WHERE org_id = %s
                   AND status IN ('completed', 'failed', 'cancelled')
                   AND updated_at < %s
                """,
                (org_id, cutoff),
            )
            return cur.rowcount

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    @staticmethod
    def _row_to_run(row: tuple) -> AgentRun:
        (
            run_id,
            org_id,
            user_id,
            request,
            status,
            trace,
            evidence,
            calculations,
            answer,
            error,
            created,
            updated,
        ) = row
        return AgentRun(
            run_id=str(run_id),
            org_id=org_id or "__local__",
            user_id=user_id,
            request=RunRequest.from_dict(request),
            status=status,
            trace=list(trace or []),
            evidence=list(evidence or []),
            calculations=list(calculations or []),
            answer=answer or "",
            error=error,
            created_at=created.timestamp(),
            updated_at=updated.timestamp(),
        )
