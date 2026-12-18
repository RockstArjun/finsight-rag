"""PostgreSQL persistence for Module 5 AI observability traces, spans, and alert rules."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from threading import RLock
from typing import Any

from finsight.observability.models import (
    AlertThresholds,
    TelemetrySpan,
    TelemetryStoreError,
    TelemetryTrace,
)
from finsight.observability.redaction import sanitize_telemetry_attributes

_PREFIX_RE = re.compile(r"^[a-zA-Z0-9_]*$")


def _ts(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, tz=UTC)


def _decode_json(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        return json.loads(value)
    return {}


def _schema_sql(prefix: str) -> str:
    traces = f"{prefix}telemetry_traces"
    spans = f"{prefix}telemetry_spans"
    rules = f"{prefix}telemetry_alert_rules"
    return f"""
CREATE TABLE IF NOT EXISTS {traces} (
    trace_id               TEXT PRIMARY KEY,
    correlation_id         TEXT NOT NULL,
    org_id                 TEXT NOT NULL,
    user_id                TEXT,
    operation              TEXT NOT NULL,
    endpoint               TEXT NOT NULL,
    status                 TEXT NOT NULL CHECK (status IN ('ok', 'error', 'cancelled')),
    error_category         TEXT,
    duration_ms            DOUBLE PRECISION NOT NULL,
    input_tokens           INTEGER NOT NULL DEFAULT 0,
    output_tokens          INTEGER NOT NULL DEFAULT 0,
    total_tokens           INTEGER NOT NULL DEFAULT 0,
    cost_usd               DOUBLE PRECISION NOT NULL DEFAULT 0,
    retry_count            INTEGER NOT NULL DEFAULT 0,
    fallback_used          BOOLEAN NOT NULL DEFAULT FALSE,
    citation_count         INTEGER NOT NULL DEFAULT 0,
    invalid_citation_count INTEGER NOT NULL DEFAULT 0,
    citation_coverage      DOUBLE PRECISION NOT NULL DEFAULT 0,
    evidence_count         INTEGER NOT NULL DEFAULT 0,
    attributes             JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    started_at             TIMESTAMPTZ NOT NULL,
    ended_at               TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {traces}_org_started_idx ON {traces} (org_id, started_at DESC);
CREATE INDEX IF NOT EXISTS {traces}_org_corr_idx ON {traces} (org_id, correlation_id);

CREATE TABLE IF NOT EXISTS {spans} (
    span_id         TEXT PRIMARY KEY,
    trace_id        TEXT NOT NULL REFERENCES {traces}(trace_id) ON DELETE CASCADE,
    parent_span_id  TEXT,
    org_id          TEXT NOT NULL,
    name            TEXT NOT NULL,
    kind            TEXT NOT NULL,
    status          TEXT NOT NULL CHECK (status IN ('ok', 'error', 'cancelled')),
    duration_ms     DOUBLE PRECISION NOT NULL,
    attributes      JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    started_at      TIMESTAMPTZ NOT NULL,
    ended_at        TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {spans}_trace_idx ON {spans} (trace_id, started_at ASC);

CREATE TABLE IF NOT EXISTS {rules} (
    org_id                    TEXT PRIMARY KEY,
    max_p95_latency_ms        DOUBLE PRECISION NOT NULL DEFAULT 5000.0,
    max_error_rate_pct        DOUBLE PRECISION NOT NULL DEFAULT 10.0,
    max_fallback_rate_pct     DOUBLE PRECISION NOT NULL DEFAULT 25.0,
    min_citation_coverage_pct DOUBLE PRECISION NOT NULL DEFAULT 50.0,
    max_daily_cost_usd        DOUBLE PRECISION NOT NULL DEFAULT 50.0,
    retention_days            INTEGER NOT NULL DEFAULT 30,
    updated_at                TIMESTAMPTZ NOT NULL
);
"""


class PostgresTelemetryRepository:
    """Durable PostgreSQL telemetry store inside the single `finsight` database."""

    def __init__(self, dsn: str, *, connect_timeout: int = 5, table_prefix: str = "") -> None:
        if not _PREFIX_RE.fullmatch(table_prefix):
            raise ValueError("invalid table prefix")
        try:
            import psycopg
        except ImportError as exc:
            raise TelemetryStoreError("psycopg is required for telemetry storage") from exc

        self._psycopg = psycopg
        self._dsn = dsn
        self._connect_timeout = connect_timeout
        self._prefix = table_prefix
        self._traces = f"{table_prefix}telemetry_traces"
        self._spans = f"{table_prefix}telemetry_spans"
        self._rules = f"{table_prefix}telemetry_alert_rules"
        self._lock = RLock()
        self._conn = None
        with self._cursor() as cur:
            cur.execute(_schema_sql(table_prefix))

    def _connection(self):
        if self._conn is None or self._conn.closed:
            self._conn = self._psycopg.connect(
                self._dsn,
                autocommit=True,
                connect_timeout=self._connect_timeout,
                application_name="finsight-observability",
            )
        return self._conn

    @contextmanager
    def _cursor(self) -> Iterator[Any]:
        with self._lock:
            try:
                with self._connection().cursor() as cur:
                    yield cur
            except self._psycopg.OperationalError as exc:
                if self._conn is not None:
                    self._conn.close()
                self._conn = None
                raise TelemetryStoreError("telemetry storage is unavailable") from exc
            except self._psycopg.Error as exc:
                raise TelemetryStoreError("telemetry storage operation failed") from exc

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    def ping(self) -> bool:
        with self._cursor() as cur:
            cur.execute("SELECT 1")
            return cur.fetchone() == (1,)

    def save_trace(self, trace: TelemetryTrace, spans: list[TelemetrySpan]) -> None:
        sanitized_trace_attrs = json.dumps(sanitize_telemetry_attributes(trace.attributes))
        with self._cursor() as cur:
            cur.execute("BEGIN")
            try:
                cur.execute(
                    f"""
                    INSERT INTO {self._traces} (
                        trace_id, correlation_id, org_id, user_id, operation, endpoint,
                        status, error_category, duration_ms, input_tokens, output_tokens,
                        total_tokens, cost_usd, retry_count, fallback_used, citation_count,
                        invalid_citation_count, citation_coverage, evidence_count,
                        attributes, started_at, ended_at
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s,
                        %s::jsonb, %s, %s
                    )
                    ON CONFLICT (trace_id) DO UPDATE SET
                        status = EXCLUDED.status,
                        error_category = EXCLUDED.error_category,
                        duration_ms = EXCLUDED.duration_ms,
                        input_tokens = EXCLUDED.input_tokens,
                        output_tokens = EXCLUDED.output_tokens,
                        total_tokens = EXCLUDED.total_tokens,
                        cost_usd = EXCLUDED.cost_usd,
                        retry_count = EXCLUDED.retry_count,
                        fallback_used = EXCLUDED.fallback_used,
                        citation_count = EXCLUDED.citation_count,
                        invalid_citation_count = EXCLUDED.invalid_citation_count,
                        citation_coverage = EXCLUDED.citation_coverage,
                        evidence_count = EXCLUDED.evidence_count,
                        attributes = EXCLUDED.attributes,
                        ended_at = EXCLUDED.ended_at
                    """,
                    (
                        trace.trace_id,
                        trace.correlation_id,
                        trace.org_id,
                        trace.user_id,
                        trace.operation,
                        trace.endpoint,
                        trace.status,
                        trace.error_category,
                        trace.duration_ms,
                        trace.input_tokens,
                        trace.output_tokens,
                        trace.total_tokens,
                        trace.cost_usd,
                        trace.retry_count,
                        trace.fallback_used,
                        trace.citation_count,
                        trace.invalid_citation_count,
                        trace.citation_coverage,
                        trace.evidence_count,
                        sanitized_trace_attrs,
                        _ts(trace.started_at),
                        _ts(trace.ended_at),
                    ),
                )
                for span in spans:
                    cur.execute(
                        f"""
                        INSERT INTO {self._spans} (
                            span_id, trace_id, parent_span_id, org_id, name, kind,
                            status, duration_ms, attributes, started_at, ended_at
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s, %s)
                        ON CONFLICT (span_id) DO NOTHING
                        """,
                        (
                            span.span_id,
                            span.trace_id,
                            span.parent_span_id,
                            trace.org_id,
                            span.name,
                            span.kind,
                            span.status,
                            span.duration_ms,
                            json.dumps(sanitize_telemetry_attributes(span.attributes)),
                            _ts(span.started_at),
                            _ts(span.ended_at),
                        ),
                    )
                cur.execute("COMMIT")
            except BaseException:
                cur.execute("ROLLBACK")
                raise

    def list_traces(
        self,
        org_id: str,
        *,
        limit: int = 50,
        status: str | None = None,
        operation: str | None = None,
        correlation_id: str | None = None,
    ) -> list[TelemetryTrace]:
        bounded = max(1, min(limit, 200))
        clauses = ["org_id = %s"]
        params: list[Any] = [org_id]
        if status:
            clauses.append("status = %s")
            params.append(status)
        if operation:
            clauses.append("operation = %s")
            params.append(operation)
        if correlation_id:
            clauses.append("correlation_id = %s")
            params.append(correlation_id)
        where_sql = " AND ".join(clauses)
        params.append(bounded)
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT trace_id, correlation_id, org_id, user_id, operation, endpoint,
                       status, error_category, duration_ms, input_tokens, output_tokens,
                       total_tokens, cost_usd, retry_count, fallback_used, citation_count,
                       invalid_citation_count, citation_coverage, evidence_count,
                       attributes, started_at, ended_at
                  FROM {self._traces}
                 WHERE {where_sql}
                 ORDER BY started_at DESC
                 LIMIT %s
                """,
                tuple(params),
            )
            rows = cur.fetchall()
        return [self._row_to_trace(row) for row in rows]

    def get_trace(
        self, org_id: str, trace_id: str
    ) -> tuple[TelemetryTrace, list[TelemetrySpan]] | None:
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT trace_id, correlation_id, org_id, user_id, operation, endpoint,
                       status, error_category, duration_ms, input_tokens, output_tokens,
                       total_tokens, cost_usd, retry_count, fallback_used, citation_count,
                       invalid_citation_count, citation_coverage, evidence_count,
                       attributes, started_at, ended_at
                  FROM {self._traces}
                 WHERE org_id = %s AND trace_id = %s
                """,
                (org_id, trace_id),
            )
            row = cur.fetchone()
            if not row:
                return None
            cur.execute(
                f"""
                SELECT span_id, trace_id, parent_span_id, org_id, name, kind,
                       status, duration_ms, attributes, started_at, ended_at
                  FROM {self._spans}
                 WHERE org_id = %s AND trace_id = %s
                 ORDER BY started_at ASC
                """,
                (org_id, trace_id),
            )
            span_rows = cur.fetchall()
        return self._row_to_trace(row), [self._row_to_span(srow) for srow in span_rows]

    def list_traces_in_window(self, org_id: str, *, since_epoch: float) -> list[TelemetryTrace]:
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT trace_id, correlation_id, org_id, user_id, operation, endpoint,
                       status, error_category, duration_ms, input_tokens, output_tokens,
                       total_tokens, cost_usd, retry_count, fallback_used, citation_count,
                       invalid_citation_count, citation_coverage, evidence_count,
                       attributes, started_at, ended_at
                  FROM {self._traces}
                 WHERE org_id = %s AND started_at >= %s
                 ORDER BY started_at DESC
                """,
                (org_id, _ts(since_epoch)),
            )
            rows = cur.fetchall()
        return [self._row_to_trace(row) for row in rows]

    def list_spans_for_traces(self, org_id: str, trace_ids: list[str]) -> list[TelemetrySpan]:
        if not trace_ids:
            return []
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT span_id, trace_id, parent_span_id, org_id, name, kind,
                       status, duration_ms, attributes, started_at, ended_at
                  FROM {self._spans}
                 WHERE org_id = %s AND trace_id = ANY(%s)
                 ORDER BY started_at ASC
                """,
                (org_id, trace_ids),
            )
            rows = cur.fetchall()
        return [self._row_to_span(row) for row in rows]

    def get_thresholds(self, org_id: str) -> AlertThresholds:
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT org_id, max_p95_latency_ms, max_error_rate_pct, max_fallback_rate_pct,
                       min_citation_coverage_pct, max_daily_cost_usd, retention_days, updated_at
                  FROM {self._rules}
                 WHERE org_id = %s
                """,
                (org_id,),
            )
            row = cur.fetchone()
        if not row:
            return AlertThresholds(org_id=org_id)
        return self._row_to_thresholds(row)

    def update_thresholds(
        self,
        org_id: str,
        *,
        max_p95_latency_ms: float | None = None,
        max_error_rate_pct: float | None = None,
        max_fallback_rate_pct: float | None = None,
        min_citation_coverage_pct: float | None = None,
        max_daily_cost_usd: float | None = None,
        retention_days: int | None = None,
    ) -> AlertThresholds:
        cur_val = self.get_thresholds(org_id)
        merged = AlertThresholds(
            org_id=org_id,
            max_p95_latency_ms=(
                max_p95_latency_ms
                if max_p95_latency_ms is not None
                else cur_val.max_p95_latency_ms
            ),
            max_error_rate_pct=(
                max_error_rate_pct
                if max_error_rate_pct is not None
                else cur_val.max_error_rate_pct
            ),
            max_fallback_rate_pct=(
                max_fallback_rate_pct
                if max_fallback_rate_pct is not None
                else cur_val.max_fallback_rate_pct
            ),
            min_citation_coverage_pct=(
                min_citation_coverage_pct
                if min_citation_coverage_pct is not None
                else cur_val.min_citation_coverage_pct
            ),
            max_daily_cost_usd=(
                max_daily_cost_usd
                if max_daily_cost_usd is not None
                else cur_val.max_daily_cost_usd
            ),
            retention_days=(
                retention_days if retention_days is not None else cur_val.retention_days
            ),
            updated_at=time.time(),
        )
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._rules} (
                    org_id, max_p95_latency_ms, max_error_rate_pct, max_fallback_rate_pct,
                    min_citation_coverage_pct, max_daily_cost_usd, retention_days, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (org_id) DO UPDATE SET
                    max_p95_latency_ms = EXCLUDED.max_p95_latency_ms,
                    max_error_rate_pct = EXCLUDED.max_error_rate_pct,
                    max_fallback_rate_pct = EXCLUDED.max_fallback_rate_pct,
                    min_citation_coverage_pct = EXCLUDED.min_citation_coverage_pct,
                    max_daily_cost_usd = EXCLUDED.max_daily_cost_usd,
                    retention_days = EXCLUDED.retention_days,
                    updated_at = EXCLUDED.updated_at
                """,
                (
                    merged.org_id,
                    merged.max_p95_latency_ms,
                    merged.max_error_rate_pct,
                    merged.max_fallback_rate_pct,
                    merged.min_citation_coverage_pct,
                    merged.max_daily_cost_usd,
                    merged.retention_days,
                    _ts(merged.updated_at),
                ),
            )
        return merged

    def purge_expired(self, org_id: str, older_than_epoch: float) -> int:
        with self._cursor() as cur:
            cur.execute(
                f"DELETE FROM {self._traces} WHERE org_id = %s AND started_at < %s",
                (org_id, _ts(older_than_epoch)),
            )
            return int(cur.rowcount or 0)

    @staticmethod
    def _row_to_trace(row: tuple) -> TelemetryTrace:
        (
            trace_id,
            correlation_id,
            org_id,
            user_id,
            operation,
            endpoint,
            status,
            error_category,
            duration_ms,
            input_tokens,
            output_tokens,
            total_tokens,
            cost_usd,
            retry_count,
            fallback_used,
            citation_count,
            invalid_citation_count,
            citation_coverage,
            evidence_count,
            attributes,
            started_at,
            ended_at,
        ) = row
        return TelemetryTrace(
            trace_id=trace_id,
            correlation_id=correlation_id,
            org_id=org_id,
            user_id=user_id,
            operation=operation,
            endpoint=endpoint,
            status=status,
            error_category=error_category,
            duration_ms=float(duration_ms),
            input_tokens=int(input_tokens),
            output_tokens=int(output_tokens),
            total_tokens=int(total_tokens),
            cost_usd=float(cost_usd),
            retry_count=int(retry_count),
            fallback_used=bool(fallback_used),
            citation_count=int(citation_count),
            invalid_citation_count=int(invalid_citation_count),
            citation_coverage=float(citation_coverage),
            evidence_count=int(evidence_count),
            attributes=_decode_json(attributes),
            started_at=started_at.timestamp(),
            ended_at=ended_at.timestamp(),
        )

    @staticmethod
    def _row_to_span(row: tuple) -> TelemetrySpan:
        (
            span_id,
            trace_id,
            parent_span_id,
            org_id,
            name,
            kind,
            status,
            duration_ms,
            attributes,
            started_at,
            ended_at,
        ) = row
        return TelemetrySpan(
            span_id=span_id,
            trace_id=trace_id,
            parent_span_id=parent_span_id,
            org_id=org_id,
            name=name,
            kind=kind,
            status=status,
            duration_ms=float(duration_ms),
            attributes=_decode_json(attributes),
            started_at=started_at.timestamp(),
            ended_at=ended_at.timestamp(),
        )

    @staticmethod
    def _row_to_thresholds(row: tuple) -> AlertThresholds:
        (
            org_id,
            max_p95_latency_ms,
            max_error_rate_pct,
            max_fallback_rate_pct,
            min_citation_coverage_pct,
            max_daily_cost_usd,
            retention_days,
            updated_at,
        ) = row
        return AlertThresholds(
            org_id=org_id,
            max_p95_latency_ms=float(max_p95_latency_ms),
            max_error_rate_pct=float(max_error_rate_pct),
            max_fallback_rate_pct=float(max_fallback_rate_pct),
            min_citation_coverage_pct=float(min_citation_coverage_pct),
            max_daily_cost_usd=float(max_daily_cost_usd),
            retention_days=int(retention_days),
            updated_at=updated_at.timestamp(),
        )
