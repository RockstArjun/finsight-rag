"""Unit tests for core AI observability primitives, OTLP export, and alert evaluation."""

from __future__ import annotations

import json
import urllib.error

from finsight.observability import (
    InMemoryTelemetryRepository,
    ObservabilityService,
    TraceRecorder,
    query_fingerprint,
    sanitize_telemetry_attributes,
    to_otlp_payload,
    validate_citations,
)
from finsight.observability.context import export_otlp_best_effort


def test_redaction_and_query_fingerprint():
    fp = query_fingerprint("Compare Apple and Microsoft revenue")
    assert fp["query_chars"] == len("Compare Apple and Microsoft revenue")
    assert len(fp["query_sha256_prefix"]) == 12

    cleaned = sanitize_telemetry_attributes(
        {
            "mode": "hybrid",
            "prompt": "raw user prompt",
            "query": "sensitive query",
            "api_key": "fs_live_123_secret",
            "database_url": "postgresql://postgres:postgres@localhost/finsight",
            "nested": {"access_token": "jwt", "count": 4},
            "notes": "x" * 300,
        }
    )
    assert cleaned["mode"] == "hybrid"
    assert cleaned["nested"] == {"count": 4}
    assert len(cleaned["notes"]) == 256
    for secret_key in ("prompt", "query", "api_key", "database_url"):
        assert secret_key not in cleaned
    assert sanitize_telemetry_attributes(None) == {}


def test_citation_validator_coverage_and_unknown_ids():
    evidence = [{"chunk_id": "c-1"}, {"chunk_id": "c-2"}]

    perfect = validate_citations("Revenue rose [ID c-1] and margin grew [ID c-2].", evidence)
    assert perfect["valid_citation_count"] == 2
    assert perfect["invalid_citation_count"] == 0
    assert perfect["citation_coverage"] == 1.0

    mixed = validate_citations("Revenue rose [ID c-1] per [ID invented-9].", evidence)
    assert mixed["valid_citation_count"] == 1
    assert mixed["invalid_citation_count"] == 1
    assert mixed["unknown_ids"] == ["invented-9"]
    assert mixed["citation_coverage"] == 0.5

    uncited = validate_citations("Revenue grew steadily.", evidence)
    assert uncited["valid_citation_count"] == 0
    assert uncited["citation_coverage"] == 0.0

    abstained = validate_citations("No supporting evidence.", [])
    assert abstained["citation_coverage"] == 1.0


def test_trace_recorder_spans_otlp_payload_and_best_effort_export(monkeypatch):
    recorder = TraceRecorder(
        operation="gateway.chat",
        endpoint="/api/v1/gateway/chat/stream",
        org_id="org-1",
        user_id="user-1",
        correlation_id="corr-123",
        attributes={"mode": "hybrid", "password": "secret"},
    )
    with recorder:
        with recorder.span("retrieval.query", "retrieval", attributes={"top_k": 5}):
            pass
        recorder.add_span(
            name="provider.attempt.openai",
            kind="provider",
            duration_ms=42.5,
            status="error",
            attributes={"provider_id": "openai", "is_fallback": False},
        )
        recorder.add_span(
            name="provider.attempt.anthropic",
            kind="provider",
            duration_ms=80.0,
            status="ok",
            attributes={"provider_id": "anthropic", "is_fallback": True},
        )
        recorder.set_usage(
            input_tokens=100,
            output_tokens=50,
            cost_usd=0.015,
            retry_count=1,
            fallback_used=True,
        )
        recorder.set_citations(validate_citations("Answer [ID c-1]", [{"chunk_id": "c-1"}]))

    trace, spans = recorder.finish()
    assert trace.status == "ok"
    assert trace.total_tokens == 150
    assert trace.fallback_used is True
    assert trace.retry_count == 1
    assert "password" not in trace.attributes
    assert len(spans) == 3

    otlp = to_otlp_payload(trace, spans)
    scope_spans = otlp["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert len(scope_spans) == 3
    assert scope_spans[0]["traceId"] == trace.trace_id

    sent = {}

    class _FakeResp:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

    def _fake_urlopen(req, timeout=2):
        sent["url"] = req.full_url
        sent["body"] = json.loads(req.data.decode("utf-8"))
        sent["timeout"] = timeout
        return _FakeResp()

    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://collector:4318")
    monkeypatch.setattr("urllib.request.urlopen", _fake_urlopen)
    assert export_otlp_best_effort(trace, spans) is True
    assert sent["url"] == "http://collector:4318/v1/traces"

    def _fail_urlopen(_req, timeout=2):
        raise urllib.error.URLError("collector offline")

    monkeypatch.setattr("urllib.request.urlopen", _fail_urlopen)
    assert export_otlp_best_effort(trace, spans) is False


def test_observability_service_summary_reconciliation_and_alerts():
    repo = InMemoryTelemetryRepository()
    svc = ObservabilityService(repo)
    svc.update_thresholds(
        "org-1",
        max_p95_latency_ms=10.0,
        max_error_rate_pct=10.0,
        max_fallback_rate_pct=10.0,
        min_citation_coverage_pct=80.0,
        max_daily_cost_usd=0.01,
        retention_days=30,
    )

    rec1 = TraceRecorder(
        operation="gateway.chat",
        endpoint="/api/v1/gateway/chat/stream",
        org_id="org-1",
    )
    rec1.add_span(name="retrieval.query", kind="retrieval", duration_ms=12.0)
    rec1.add_span(name="provider.attempt", kind="provider", duration_ms=40.0)
    rec1.set_usage(input_tokens=100, output_tokens=20, cost_usd=0.02, retry_count=1, fallback_used=True)
    rec1.set_citations(validate_citations("Missing cite", [{"chunk_id": "c-1"}]))
    rec1.set_error("timeout")
    t1, s1 = rec1.finish()
    svc.record_trace(t1, s1)

    rec2 = TraceRecorder(
        operation="agent.run",
        endpoint="/api/v1/agents/runs",
        org_id="org-1",
    )
    rec2.add_span(name="retrieval.query", kind="retrieval", duration_ms=8.0)
    rec2.set_citations(validate_citations("Grounded [ID c-1]", [{"chunk_id": "c-1"}]))
    t2, s2 = rec2.finish()
    svc.record_trace(t2, s2)

    summary = svc.get_summary("org-1", hours=24, latest_eval_metrics={"mrr": 0.78})
    assert summary["total_traces"] == 2
    assert summary["error_count"] == 1
    assert summary["error_rate_pct"] == 50.0
    assert summary["fallback_count"] == 1
    assert summary["fallback_rate_pct"] == 50.0
    assert summary["retry_count"] == 1
    assert summary["total_tokens"] == 120
    assert summary["avg_citation_coverage_pct"] == 50.0
    assert summary["stage_avg_ms"]["retrieval"] == 10.0
    assert summary["latest_eval_metrics"] == {"mrr": 0.78}

    alert_metrics = {a["metric"] for a in summary["alerts"]}
    assert {"error_rate_pct", "fallback_rate_pct", "citation_coverage_pct", "daily_cost_usd"} <= alert_metrics

    purged = svc.purge_expired("org-1", older_than_days=0)
    assert purged["purged_count"] == 2
    assert svc.list_traces("org-1") == []


def test_to_otlp_payload_synthesizes_root_span_when_empty():
    recorder = TraceRecorder(operation="eval.run", endpoint="/api/v1/evaluation/run", org_id="org-1")
    with recorder:
        pass
    trace, spans = recorder.finish()
    assert spans == []
    payload = to_otlp_payload(trace, spans)
    otlp_spans = payload["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert len(otlp_spans) == 1
    assert otlp_spans[0]["name"] == "eval.run"
    assert "parentSpanId" not in otlp_spans[0]
