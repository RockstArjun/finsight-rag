"""Repository protocol and in-memory implementation for telemetry storage."""

from __future__ import annotations

import time
from threading import RLock
from typing import Protocol

from finsight.observability.models import AlertThresholds, TelemetrySpan, TelemetryTrace


class TelemetryRepository(Protocol):
    def ping(self) -> bool: ...

    def save_trace(self, trace: TelemetryTrace, spans: list[TelemetrySpan]) -> None: ...

    def list_traces(
        self,
        org_id: str,
        *,
        limit: int = 50,
        status: str | None = None,
        operation: str | None = None,
        correlation_id: str | None = None,
    ) -> list[TelemetryTrace]: ...

    def get_trace(
        self, org_id: str, trace_id: str
    ) -> tuple[TelemetryTrace, list[TelemetrySpan]] | None: ...

    def list_traces_in_window(
        self, org_id: str, *, since_epoch: float
    ) -> list[TelemetryTrace]: ...

    def list_spans_for_traces(
        self, org_id: str, trace_ids: list[str]
    ) -> list[TelemetrySpan]: ...

    def get_thresholds(self, org_id: str) -> AlertThresholds: ...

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
    ) -> AlertThresholds: ...

    def purge_expired(self, org_id: str, older_than_epoch: float) -> int: ...


class InMemoryTelemetryRepository:
    """Thread-safe in-memory telemetry repository for offline unit and security tests."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._traces: dict[str, TelemetryTrace] = {}
        self._spans: dict[str, list[TelemetrySpan]] = {}
        self._thresholds: dict[str, AlertThresholds] = {}

    def ping(self) -> bool:
        return True

    def save_trace(self, trace: TelemetryTrace, spans: list[TelemetrySpan]) -> None:
        with self._lock:
            self._traces[trace.trace_id] = trace
            self._spans[trace.trace_id] = list(spans)

    def list_traces(
        self,
        org_id: str,
        *,
        limit: int = 50,
        status: str | None = None,
        operation: str | None = None,
        correlation_id: str | None = None,
    ) -> list[TelemetryTrace]:
        with self._lock:
            items = [
                trace
                for trace in self._traces.values()
                if trace.org_id == org_id
                and (not status or trace.status == status)
                and (not operation or trace.operation == operation)
                and (not correlation_id or trace.correlation_id == correlation_id)
            ]
            items.sort(key=lambda item: item.started_at, reverse=True)
            return items[: max(1, min(limit, 200))]

    def get_trace(
        self, org_id: str, trace_id: str
    ) -> tuple[TelemetryTrace, list[TelemetrySpan]] | None:
        with self._lock:
            trace = self._traces.get(trace_id)
            if trace is None or trace.org_id != org_id:
                return None
            spans = sorted(self._spans.get(trace_id, []), key=lambda item: item.started_at)
            return trace, spans

    def list_traces_in_window(self, org_id: str, *, since_epoch: float) -> list[TelemetryTrace]:
        with self._lock:
            items = [
                trace
                for trace in self._traces.values()
                if trace.org_id == org_id and trace.started_at >= since_epoch
            ]
            items.sort(key=lambda item: item.started_at, reverse=True)
            return items

    def list_spans_for_traces(self, org_id: str, trace_ids: list[str]) -> list[TelemetrySpan]:
        if not trace_ids:
            return []
        wanted = set(trace_ids)
        with self._lock:
            spans: list[TelemetrySpan] = []
            for tid in wanted:
                trace = self._traces.get(tid)
                if trace is not None and trace.org_id == org_id:
                    spans.extend(self._spans.get(tid, []))
            return spans

    def get_thresholds(self, org_id: str) -> AlertThresholds:
        with self._lock:
            existing = self._thresholds.get(org_id)
            if existing is None:
                existing = AlertThresholds(org_id=org_id)
                self._thresholds[org_id] = existing
            return existing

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
        with self._lock:
            cur = self.get_thresholds(org_id)
            updated = AlertThresholds(
                org_id=org_id,
                max_p95_latency_ms=(
                    max_p95_latency_ms
                    if max_p95_latency_ms is not None
                    else cur.max_p95_latency_ms
                ),
                max_error_rate_pct=(
                    max_error_rate_pct
                    if max_error_rate_pct is not None
                    else cur.max_error_rate_pct
                ),
                max_fallback_rate_pct=(
                    max_fallback_rate_pct
                    if max_fallback_rate_pct is not None
                    else cur.max_fallback_rate_pct
                ),
                min_citation_coverage_pct=(
                    min_citation_coverage_pct
                    if min_citation_coverage_pct is not None
                    else cur.min_citation_coverage_pct
                ),
                max_daily_cost_usd=(
                    max_daily_cost_usd
                    if max_daily_cost_usd is not None
                    else cur.max_daily_cost_usd
                ),
                retention_days=(
                    retention_days if retention_days is not None else cur.retention_days
                ),
                updated_at=time.time(),
            )
            self._thresholds[org_id] = updated
            return updated

    def purge_expired(self, org_id: str, older_than_epoch: float) -> int:
        with self._lock:
            expired_ids = [
                tid
                for tid, trace in self._traces.items()
                if trace.org_id == org_id and trace.started_at < older_than_epoch
            ]
            for tid in expired_ids:
                del self._traces[tid]
                self._spans.pop(tid, None)
            return len(expired_ids)
