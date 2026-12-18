"""Opt-in integration test for PostgresTelemetryRepository inside the single `finsight` DB."""

from __future__ import annotations

import os
import time
import uuid

import psycopg
import pytest

from finsight.observability import (
    ObservabilityService,
    PostgresTelemetryRepository,
    TraceRecorder,
    validate_citations,
)


def _integration_dsn() -> str:
    return os.getenv("FINSIGHT_TEST_DATABASE_URL", "").strip()


@pytest.mark.skipif(not _integration_dsn(), reason="Set FINSIGHT_TEST_DATABASE_URL to run.")
def test_live_postgres_telemetry_end_to_end():
    dsn = _integration_dsn()
    prefix = f"m5_test_{uuid.uuid4().hex[:6]}_"
    tables = (
        f"{prefix}telemetry_spans",
        f"{prefix}telemetry_traces",
        f"{prefix}telemetry_alert_rules",
    )

    try:
        repo = PostgresTelemetryRepository(dsn, table_prefix=prefix)
        assert repo.ping() is True
        svc = ObservabilityService(repo)

        org_id = str(uuid.uuid4())
        svc.update_thresholds(org_id, max_p95_latency_ms=100.0, retention_days=7)

        rec = TraceRecorder(
            operation="gateway.chat",
            endpoint="/api/v1/gateway/chat/stream",
            org_id=org_id,
            correlation_id="corr-live-pg",
        )
        rec.add_span(name="retrieval.query", kind="retrieval", duration_ms=18.5)
        rec.add_span(name="provider.attempt.ollama", kind="provider", duration_ms=145.0)
        rec.set_usage(input_tokens=80, output_tokens=20, cost_usd=0.002, retry_count=1, fallback_used=True)
        rec.set_citations(validate_citations("Grounded [ID c-1]", [{"chunk_id": "c-1"}]))
        trace, spans = rec.finish()
        svc.record_trace(trace, spans)

        detail = svc.get_trace_detail(org_id, trace.trace_id)
        assert detail is not None
        assert len(detail["spans"]) == 2
        assert svc.get_trace_detail("other-org", trace.trace_id) is None

        summary = svc.get_summary(org_id, hours=24)
        assert summary["total_traces"] == 1
        assert summary["fallback_count"] == 1
        assert summary["total_tokens"] == 100

        otlp = svc.get_trace_otlp(org_id, trace.trace_id)
        assert otlp is not None and "resourceSpans" in otlp

        time.sleep(0.01)
        assert svc.purge_expired(org_id, older_than_days=0)["purged_count"] == 1
    finally:
        with psycopg.connect(dsn) as conn:
            with conn.cursor() as cur:
                for table in tables:
                    cur.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
            conn.commit()
