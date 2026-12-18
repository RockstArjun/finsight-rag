"""Correlation-ID context propagation, thread-safe TraceRecorder, and OTLP JSON export."""

from __future__ import annotations

import contextvars
import json
import logging
import os
import time
import urllib.error
import urllib.request
import uuid
from contextlib import contextmanager
from threading import Lock
from typing import Any, Self

from finsight.observability.models import SpanKind, TelemetrySpan, TelemetryTrace, TraceStatus
from finsight.observability.redaction import sanitize_telemetry_attributes

_logger = logging.getLogger(__name__)
_correlation_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "finsight_correlation_id", default=None
)
_active_recorder_var: contextvars.ContextVar[TraceRecorder | None] = contextvars.ContextVar(
    "finsight_trace_recorder", default=None
)


def new_trace_id() -> str:
    return uuid.uuid4().hex


def new_span_id() -> str:
    return uuid.uuid4().hex[:16]


def new_correlation_id() -> str:
    return str(uuid.uuid4())


def current_correlation_id() -> str:
    existing = _correlation_id_var.get()
    return existing or new_correlation_id()


def set_correlation_id(value: str | None) -> contextvars.Token[str | None]:
    return _correlation_id_var.set(value)


def reset_correlation_id(token: contextvars.Token[str | None]) -> None:
    _correlation_id_var.reset(token)


def current_recorder() -> TraceRecorder | None:
    return _active_recorder_var.get()


class TraceRecorder:
    """Thread-safe trace & child-span accumulator compatible with OTel/OTLP spans."""

    def __init__(
        self,
        *,
        operation: str,
        endpoint: str,
        org_id: str,
        user_id: str | None = None,
        correlation_id: str | None = None,
        trace_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ) -> None:
        self.trace_id = trace_id or new_trace_id()
        self.root_span_id = new_span_id()
        self.correlation_id = correlation_id or current_correlation_id()
        self.org_id = org_id
        self.user_id = user_id
        self.operation = operation
        self.endpoint = endpoint
        self._started_wall = time.time()
        self._started_mono = time.perf_counter()
        self._lock = Lock()
        self._spans: list[TelemetrySpan] = []
        self._attributes = sanitize_telemetry_attributes(attributes)
        self._status: TraceStatus = "ok"
        self._error_category: str | None = None
        self._input_tokens = 0
        self._output_tokens = 0
        self._total_tokens = 0
        self._cost_usd = 0.0
        self._retry_count = 0
        self._fallback_used = False
        self._citation_count = 0
        self._invalid_citation_count = 0
        self._citation_coverage = 0.0
        self._evidence_count = 0
        self._recorder_token: contextvars.Token[TraceRecorder | None] | None = None

    def __enter__(self) -> Self:
        self._recorder_token = _active_recorder_var.set(self)
        return self

    def __exit__(self, exc_type, exc, _tb) -> None:
        if exc is not None:
            self.set_error(type(exc).__name__)
        if self._recorder_token is not None:
            _active_recorder_var.reset(self._recorder_token)
            self._recorder_token = None

    @contextmanager
    def span(
        self,
        name: str,
        kind: SpanKind,
        *,
        parent_span_id: str | None = None,
        attributes: dict[str, Any] | None = None,
    ):
        span_id = new_span_id()
        started_wall = time.time()
        started_mono = time.perf_counter()
        attrs = sanitize_telemetry_attributes(attributes)
        status: TraceStatus = "ok"
        try:
            yield attrs
        except InterruptedError:
            status = "cancelled"
            raise
        except BaseException as exc:
            status = "error"
            attrs["error_type"] = type(exc).__name__
            raise
        finally:
            ended_wall = time.time()
            duration_ms = max(0.0, (time.perf_counter() - started_mono) * 1000.0)
            self.add_span(
                name=name,
                kind=kind,
                duration_ms=duration_ms,
                status=status,
                parent_span_id=parent_span_id or self.root_span_id,
                span_id=span_id,
                attributes=attrs,
                started_at=started_wall,
                ended_at=ended_wall,
            )

    def add_span(
        self,
        *,
        name: str,
        kind: SpanKind,
        duration_ms: float,
        status: TraceStatus = "ok",
        parent_span_id: str | None = None,
        span_id: str | None = None,
        attributes: dict[str, Any] | None = None,
        started_at: float | None = None,
        ended_at: float | None = None,
    ) -> TelemetrySpan:
        now = time.time()
        record = TelemetrySpan(
            span_id=span_id or new_span_id(),
            trace_id=self.trace_id,
            parent_span_id=parent_span_id if parent_span_id is not None else self.root_span_id,
            org_id=self.org_id,
            name=name,
            kind=kind,
            status=status,
            duration_ms=max(0.0, float(duration_ms)),
            attributes=sanitize_telemetry_attributes(attributes),
            started_at=started_at if started_at is not None else max(0.0, now - duration_ms / 1000),
            ended_at=ended_at if ended_at is not None else now,
        )
        with self._lock:
            self._spans.append(record)
        return record

    def set_error(self, category: str, *, cancelled: bool = False) -> None:
        with self._lock:
            self._status = "cancelled" if cancelled else "error"
            self._error_category = category[:120]

    def set_usage(
        self,
        *,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        total_tokens: int | None = None,
        cost_usd: float | None = None,
        retry_count: int = 0,
        fallback_used: bool = False,
    ) -> None:
        with self._lock:
            if input_tokens is not None:
                self._input_tokens += max(0, int(input_tokens))
            if output_tokens is not None:
                self._output_tokens += max(0, int(output_tokens))
            if total_tokens is not None:
                self._total_tokens += max(0, int(total_tokens))
            elif input_tokens is not None or output_tokens is not None:
                self._total_tokens += max(0, int(input_tokens or 0) + int(output_tokens or 0))
            if cost_usd is not None:
                self._cost_usd += max(0.0, float(cost_usd))
            self._retry_count += max(0, int(retry_count))
            self._fallback_used = self._fallback_used or bool(fallback_used)

    def set_citations(self, validation: dict[str, Any]) -> None:
        with self._lock:
            self._citation_count = int(validation.get("valid_citation_count", 0))
            self._invalid_citation_count = int(validation.get("invalid_citation_count", 0))
            self._citation_coverage = float(validation.get("citation_coverage", 0.0))
            self._evidence_count = max(
                self._evidence_count, int(validation.get("evidence_count", 0))
            )

    def set_evidence_count(self, count: int) -> None:
        with self._lock:
            self._evidence_count = max(self._evidence_count, int(count))

    def finish(self, *, status: TraceStatus | None = None) -> tuple[TelemetryTrace, list[TelemetrySpan]]:
        with self._lock:
            ended_wall = time.time()
            duration_ms = max(0.0, (time.perf_counter() - self._started_mono) * 1000.0)
            resolved_status = status or self._status
            trace = TelemetryTrace(
                trace_id=self.trace_id,
                correlation_id=self.correlation_id,
                org_id=self.org_id,
                user_id=self.user_id,
                operation=self.operation,
                endpoint=self.endpoint,
                status=resolved_status,
                error_category=self._error_category,
                duration_ms=duration_ms,
                input_tokens=self._input_tokens,
                output_tokens=self._output_tokens,
                total_tokens=self._total_tokens,
                cost_usd=self._cost_usd,
                retry_count=self._retry_count,
                fallback_used=self._fallback_used,
                citation_count=self._citation_count,
                invalid_citation_count=self._invalid_citation_count,
                citation_coverage=self._citation_coverage,
                evidence_count=self._evidence_count,
                attributes=dict(self._attributes),
                started_at=self._started_wall,
                ended_at=ended_wall,
            )
            return trace, list(self._spans)


def _otlp_attr(key: str, value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    return {"key": key, "value": {"stringValue": str(value)}}


def to_otlp_payload(trace: TelemetryTrace, spans: list[TelemetrySpan]) -> dict[str, Any]:
    """Serialize a trace and its spans into W3C/OTLP JSON format."""
    effective_spans = list(spans)
    if not effective_spans:
        effective_spans.append(
            TelemetrySpan(
                span_id=trace.trace_id[:16],
                trace_id=trace.trace_id,
                parent_span_id=None,
                org_id=trace.org_id,
                name=trace.operation,
                kind="workflow",
                status=trace.status,
                duration_ms=trace.duration_ms,
                attributes=dict(trace.attributes),
                started_at=trace.started_at,
                ended_at=trace.ended_at,
            )
        )

    otlp_spans = []
    for span in effective_spans:
        span_payload: dict[str, Any] = {
            "traceId": span.trace_id,
            "spanId": span.span_id,
            "name": span.name,
            "kind": 1,
            "startTimeUnixNano": str(int(span.started_at * 1_000_000_000)),
            "endTimeUnixNano": str(int(span.ended_at * 1_000_000_000)),
            "attributes": [
                _otlp_attr("finsight.span_kind", span.kind),
                *(_otlp_attr(k, v) for k, v in span.attributes.items()),
            ],
            "status": {"code": 2 if span.status == "error" else 1},
        }
        if span.parent_span_id:
            span_payload["parentSpanId"] = span.parent_span_id
        otlp_spans.append(span_payload)
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        _otlp_attr("service.name", "finsight-api"),
                        _otlp_attr("finsight.org_id", trace.org_id),
                        _otlp_attr("finsight.correlation_id", trace.correlation_id),
                    ]
                },
                "scopeSpans": [
                    {
                        "scope": {"name": "finsight.observability", "version": "1.0.0"},
                        "spans": otlp_spans,
                    }
                ],
            }
        ]
    }


def export_otlp_best_effort(trace: TelemetryTrace, spans: list[TelemetrySpan]) -> bool:
    """Optionally push OTLP JSON when `OTEL_EXPORTER_OTLP_ENDPOINT` is configured."""
    endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
    if not endpoint:
        return False
    url = endpoint if endpoint.endswith("/v1/traces") else f"{endpoint.rstrip('/')}/v1/traces"
    body = json.dumps(to_otlp_payload(trace, spans)).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=2):
            return True
    except (OSError, urllib.error.URLError, ValueError) as exc:
        _logger.warning("otlp export skipped error=%s", type(exc).__name__)
        return False
