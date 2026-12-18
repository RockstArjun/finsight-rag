"""High-level orchestration for trace recording, dashboard aggregation, alerts, and purge."""

from __future__ import annotations

import logging
import math
import time
from collections import defaultdict
from datetime import UTC, datetime
from typing import Any

from finsight.observability.context import export_otlp_best_effort, to_otlp_payload
from finsight.observability.models import (
    ActiveAlert,
    AlertThresholds,
    TelemetrySpan,
    TelemetryStoreError,
    TelemetryTrace,
)
from finsight.observability.repository import TelemetryRepository

_logger = logging.getLogger(__name__)


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = max(0, min(len(ordered) - 1, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return float(ordered[idx])


class ObservabilityService:
    """Tenant-scoped observability service backed by TelemetryRepository."""

    def __init__(self, repo: TelemetryRepository) -> None:
        self.repo = repo

    def ping(self) -> bool:
        return self.repo.ping()

    def record_trace(self, trace: TelemetryTrace, spans: list[TelemetrySpan]) -> None:
        """Persist trace and best-effort OTLP export without failing user requests."""
        try:
            self.repo.save_trace(trace, spans)
        except (TelemetryStoreError, OSError, RuntimeError) as exc:
            _logger.warning(
                "telemetry persistence failed trace_id=%s error=%s",
                trace.trace_id,
                type(exc).__name__,
            )
        export_otlp_best_effort(trace, spans)

    def list_traces(
        self,
        org_id: str,
        *,
        limit: int = 50,
        status: str | None = None,
        operation: str | None = None,
        correlation_id: str | None = None,
    ) -> list[dict[str, Any]]:
        traces = self.repo.list_traces(
            org_id,
            limit=limit,
            status=status.strip() if status else None,
            operation=operation.strip() if operation else None,
            correlation_id=correlation_id.strip() if correlation_id else None,
        )
        return [item.to_dict() for item in traces]

    def get_trace_detail(self, org_id: str, trace_id: str) -> dict[str, Any] | None:
        found = self.repo.get_trace(org_id, trace_id)
        if found is None:
            return None
        trace, spans = found
        return {
            "trace": trace.to_dict(),
            "spans": [span.to_dict() for span in spans],
        }

    def get_trace_otlp(self, org_id: str, trace_id: str) -> dict[str, Any] | None:
        found = self.repo.get_trace(org_id, trace_id)
        if found is None:
            return None
        trace, spans = found
        return to_otlp_payload(trace, spans)

    def get_summary(
        self,
        org_id: str,
        *,
        hours: int = 24,
        latest_eval_metrics: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        bounded_hours = max(1, min(hours, 24 * 30))
        since_epoch = time.time() - (bounded_hours * 3600)
        traces = self.repo.list_traces_in_window(org_id, since_epoch=since_epoch)
        spans = self.repo.list_spans_for_traces(org_id, [t.trace_id for t in traces])
        thresholds = self.repo.get_thresholds(org_id)

        total = len(traces)
        error_count = sum(1 for t in traces if t.status == "error")
        cancelled_count = sum(1 for t in traces if t.status == "cancelled")
        fallback_count = sum(1 for t in traces if t.fallback_used)
        retry_count = sum(t.retry_count for t in traces)
        latencies = [t.duration_ms for t in traces]

        stage_buckets: dict[str, list[float]] = defaultdict(list)
        for span in spans:
            stage_buckets[span.kind].append(span.duration_ms)
        stage_avg_ms = {
            kind: round(sum(vals) / len(vals), 2) for kind, vals in sorted(stage_buckets.items())
        }

        cited_traces = [t for t in traces if t.operation in {"gateway.chat", "agent.run"}]
        avg_citation_cov_pct = (
            round(
                (sum(t.citation_coverage for t in cited_traces) / len(cited_traces)) * 100.0,
                2,
            )
            if cited_traces
            else 100.0
        )

        error_rate_pct = round((error_count / total) * 100.0, 2) if total else 0.0
        fallback_rate_pct = round((fallback_count / total) * 100.0, 2) if total else 0.0
        p50_ms = round(_percentile(latencies, 50), 2)
        p95_ms = round(_percentile(latencies, 95), 2)
        avg_ms = round(sum(latencies) / total, 2) if total else 0.0
        total_cost_usd = round(sum(t.cost_usd for t in traces), 6)

        alerts = self._evaluate_alerts(
            thresholds=thresholds,
            total=total,
            cited_count=len(cited_traces),
            p95_ms=p95_ms,
            error_rate_pct=error_rate_pct,
            fallback_rate_pct=fallback_rate_pct,
            avg_citation_cov_pct=avg_citation_cov_pct,
            total_cost_usd=total_cost_usd,
        )

        return {
            "org_id": org_id,
            "window_hours": bounded_hours,
            "total_traces": total,
            "error_count": error_count,
            "cancelled_count": cancelled_count,
            "error_rate_pct": error_rate_pct,
            "fallback_count": fallback_count,
            "fallback_rate_pct": fallback_rate_pct,
            "retry_count": retry_count,
            "p50_latency_ms": p50_ms,
            "p95_latency_ms": p95_ms,
            "avg_latency_ms": avg_ms,
            "stage_avg_ms": stage_avg_ms,
            "input_tokens": sum(t.input_tokens for t in traces),
            "output_tokens": sum(t.output_tokens for t in traces),
            "total_tokens": sum(t.total_tokens for t in traces),
            "total_cost_usd": total_cost_usd,
            "avg_citation_coverage_pct": avg_citation_cov_pct,
            "invalid_citation_count": sum(t.invalid_citation_count for t in traces),
            "latest_eval_metrics": latest_eval_metrics or {},
            "thresholds": thresholds.to_dict(),
            "alerts": [alert.to_dict() for alert in alerts],
        }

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
    ) -> dict[str, Any]:
        updated = self.repo.update_thresholds(
            org_id,
            max_p95_latency_ms=max_p95_latency_ms,
            max_error_rate_pct=max_error_rate_pct,
            max_fallback_rate_pct=max_fallback_rate_pct,
            min_citation_coverage_pct=min_citation_coverage_pct,
            max_daily_cost_usd=max_daily_cost_usd,
            retention_days=retention_days,
        )
        return updated.to_dict()

    def purge_expired(self, org_id: str, *, older_than_days: int | None = None) -> dict[str, Any]:
        days = (
            older_than_days
            if older_than_days is not None
            else self.repo.get_thresholds(org_id).retention_days
        )
        cutoff_epoch = time.time() - (days * 86_400)
        cutoff_iso = datetime.fromtimestamp(cutoff_epoch, tz=UTC).isoformat()
        purged = self.repo.purge_expired(org_id, cutoff_epoch)
        return {"purged_count": purged, "cutoff": cutoff_iso}

    @staticmethod
    def _evaluate_alerts(
        *,
        thresholds: AlertThresholds,
        total: int,
        cited_count: int,
        p95_ms: float,
        error_rate_pct: float,
        fallback_rate_pct: float,
        avg_citation_cov_pct: float,
        total_cost_usd: float,
    ) -> list[ActiveAlert]:
        if total == 0:
            return []
        alerts: list[ActiveAlert] = []
        if p95_ms > thresholds.max_p95_latency_ms:
            alerts.append(
                ActiveAlert(
                    metric="p95_latency_ms",
                    severity="warning",
                    message=(
                        f"P95 latency ({p95_ms:.1f} ms) exceeds threshold "
                        f"({thresholds.max_p95_latency_ms:.1f} ms)."
                    ),
                    observed_value=p95_ms,
                    threshold_value=thresholds.max_p95_latency_ms,
                )
            )
        if error_rate_pct > thresholds.max_error_rate_pct:
            alerts.append(
                ActiveAlert(
                    metric="error_rate_pct",
                    severity="critical",
                    message=(
                        f"Error rate ({error_rate_pct:.1f}%) exceeds threshold "
                        f"({thresholds.max_error_rate_pct:.1f}%)."
                    ),
                    observed_value=error_rate_pct,
                    threshold_value=thresholds.max_error_rate_pct,
                )
            )
        if fallback_rate_pct > thresholds.max_fallback_rate_pct:
            alerts.append(
                ActiveAlert(
                    metric="fallback_rate_pct",
                    severity="warning",
                    message=(
                        f"Fallback rate ({fallback_rate_pct:.1f}%) exceeds threshold "
                        f"({thresholds.max_fallback_rate_pct:.1f}%)."
                    ),
                    observed_value=fallback_rate_pct,
                    threshold_value=thresholds.max_fallback_rate_pct,
                )
            )
        if cited_count > 0 and avg_citation_cov_pct < thresholds.min_citation_coverage_pct:
            alerts.append(
                ActiveAlert(
                    metric="citation_coverage_pct",
                    severity="critical",
                    message=(
                        f"Citation coverage ({avg_citation_cov_pct:.1f}%) is below minimum "
                        f"({thresholds.min_citation_coverage_pct:.1f}%)."
                    ),
                    observed_value=avg_citation_cov_pct,
                    threshold_value=thresholds.min_citation_coverage_pct,
                )
            )
        if total_cost_usd > thresholds.max_daily_cost_usd:
            alerts.append(
                ActiveAlert(
                    metric="daily_cost_usd",
                    severity="warning",
                    message=(
                        f"Window spend (${total_cost_usd:.4f}) exceeds threshold "
                        f"(${thresholds.max_daily_cost_usd:.2f})."
                    ),
                    observed_value=total_cost_usd,
                    threshold_value=thresholds.max_daily_cost_usd,
                )
            )
        return alerts
