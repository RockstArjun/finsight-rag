"""Typed domain models and errors for AI Observability & Tracing."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Literal

TraceStatus = Literal["ok", "error", "cancelled"]
SpanKind = Literal["request", "retrieval", "rerank", "workflow", "provider", "citation", "tool"]


class TelemetryStoreError(RuntimeError):
    """Telemetry persistence is unconfigured, unreachable, or rejected a query."""


@dataclass(frozen=True)
class TelemetrySpan:
    span_id: str
    trace_id: str
    parent_span_id: str | None
    org_id: str
    name: str
    kind: SpanKind
    status: TraceStatus
    duration_ms: float
    attributes: dict[str, Any] = field(default_factory=dict)
    started_at: float = field(default_factory=time.time)
    ended_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "span_id": self.span_id,
            "trace_id": self.trace_id,
            "parent_span_id": self.parent_span_id,
            "org_id": self.org_id,
            "name": self.name,
            "kind": self.kind,
            "status": self.status,
            "duration_ms": round(self.duration_ms, 2),
            "attributes": dict(self.attributes),
            "started_at": self.started_at,
            "ended_at": self.ended_at,
        }


@dataclass(frozen=True)
class TelemetryTrace:
    trace_id: str
    correlation_id: str
    org_id: str
    user_id: str | None
    operation: str
    endpoint: str
    status: TraceStatus
    error_category: str | None = None
    duration_ms: float = 0.0
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    retry_count: int = 0
    fallback_used: bool = False
    citation_count: int = 0
    invalid_citation_count: int = 0
    citation_coverage: float = 0.0
    evidence_count: int = 0
    attributes: dict[str, Any] = field(default_factory=dict)
    started_at: float = field(default_factory=time.time)
    ended_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "correlation_id": self.correlation_id,
            "org_id": self.org_id,
            "user_id": self.user_id,
            "operation": self.operation,
            "endpoint": self.endpoint,
            "status": self.status,
            "error_category": self.error_category,
            "duration_ms": round(self.duration_ms, 2),
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_tokens": self.total_tokens,
            "cost_usd": round(self.cost_usd, 6),
            "retry_count": self.retry_count,
            "fallback_used": self.fallback_used,
            "citation_count": self.citation_count,
            "invalid_citation_count": self.invalid_citation_count,
            "citation_coverage": round(self.citation_coverage, 4),
            "evidence_count": self.evidence_count,
            "attributes": dict(self.attributes),
            "started_at": self.started_at,
            "ended_at": self.ended_at,
        }


@dataclass(frozen=True)
class AlertThresholds:
    org_id: str
    max_p95_latency_ms: float = 5000.0
    max_error_rate_pct: float = 10.0
    max_fallback_rate_pct: float = 25.0
    min_citation_coverage_pct: float = 50.0
    max_daily_cost_usd: float = 50.0
    retention_days: int = 30
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "max_p95_latency_ms": self.max_p95_latency_ms,
            "max_error_rate_pct": self.max_error_rate_pct,
            "max_fallback_rate_pct": self.max_fallback_rate_pct,
            "min_citation_coverage_pct": self.min_citation_coverage_pct,
            "max_daily_cost_usd": self.max_daily_cost_usd,
            "retention_days": self.retention_days,
            "updated_at": self.updated_at,
        }


@dataclass(frozen=True)
class ActiveAlert:
    metric: str
    severity: Literal["warning", "critical"]
    message: str
    observed_value: float
    threshold_value: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "severity": self.severity,
            "message": self.message,
            "observed_value": round(self.observed_value, 4),
            "threshold_value": round(self.threshold_value, 4),
        }
