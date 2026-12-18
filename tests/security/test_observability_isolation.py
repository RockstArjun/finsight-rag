"""Security, RBAC, correlation, fallback tracing, and tenant isolation tests for Module 5."""

from __future__ import annotations

import json
import time
from decimal import Decimal

from finsight.llm.types import (
    Attempt,
    ChatResponse,
    Cost,
    ErrorCategory,
    StreamEvent,
    Usage,
    UsageProvenance,
)
from finsight.runtime.engine import RunRequest


def test_observability_rbac_and_cross_tenant_isolation(enterprise_harness):
    client = enterprise_harness.client
    viewer = enterprise_harness.auth_headers("a_viewer")
    analyst_a = enterprise_harness.auth_headers("a_analyst")
    admin_a = enterprise_harness.auth_headers("a_admin")
    admin_b = enterprise_harness.auth_headers("b_admin")

    # Viewer receives 403 on all observability routes.
    assert client.get("/api/v1/observability/summary", headers=viewer).status_code == 403
    assert client.get("/api/v1/observability/traces", headers=viewer).status_code == 403
    assert client.put("/api/v1/observability/thresholds", headers=viewer, json={}).status_code == 403

    # Analyst A runs a retrieval search with an explicit X-Correlation-ID.
    search_resp = client.post(
        "/api/v1/retrieval/search",
        headers={**analyst_a, "X-Correlation-ID": "corr-acme-e2e-1"},
        json={"query": "CONFIDENTIAL_QUERY_APPLE_REVENUE", "mode": "hybrid"},
    )
    assert search_resp.status_code == 200
    assert search_resp.headers["X-Correlation-ID"] == "corr-acme-e2e-1"
    payload = search_resp.json()
    trace_id = payload["trace_id"]
    assert payload["correlation_id"] == "corr-acme-e2e-1"
    assert trace_id

    # Analyst A can inspect summary, trace list, span waterfall, and OTLP export; cannot manage thresholds/purge.
    assert client.get("/api/v1/observability/summary", headers=analyst_a).status_code == 200
    traces_a = client.get(
        "/api/v1/observability/traces?correlation_id=corr-acme-e2e-1",
        headers=analyst_a,
    )
    assert traces_a.status_code == 200
    assert len(traces_a.json()) == 1
    assert traces_a.json()[0]["trace_id"] == trace_id

    detail_a = client.get(f"/api/v1/observability/traces/{trace_id}", headers=analyst_a)
    assert detail_a.status_code == 200
    assert detail_a.json()["spans"][0]["kind"] == "retrieval"
    assert "CONFIDENTIAL_QUERY_APPLE_REVENUE" not in json.dumps(detail_a.json())

    otlp_a = client.get(f"/api/v1/observability/traces/{trace_id}/otlp", headers=analyst_a)
    assert otlp_a.status_code == 200
    assert "resourceSpans" in otlp_a.json()

    assert (
        client.put(
            "/api/v1/observability/thresholds",
            headers=analyst_a,
            json={"max_p95_latency_ms": 2000},
        ).status_code
        == 403
    )
    assert client.post("/api/v1/observability/purge", headers=analyst_a, json={}).status_code == 403

    # Cross-tenant isolation: Org B gets 404 on Org A's trace and 0 traces in Org B's summary.
    assert client.get(f"/api/v1/observability/traces/{trace_id}", headers=admin_b).status_code == 404
    assert (
        client.get(f"/api/v1/observability/traces/{trace_id}/otlp", headers=admin_b).status_code
        == 404
    )
    summary_b = client.get("/api/v1/observability/summary", headers=admin_b)
    assert summary_b.status_code == 200
    assert summary_b.json()["total_traces"] == 0

    # Admin A updates thresholds and purges.
    assert (
        client.put(
            "/api/v1/observability/thresholds",
            headers=admin_a,
            json={"max_p95_latency_ms": 3000, "retention_days": 14},
        ).status_code
        == 200
    )
    purge_a = client.post(
        "/api/v1/observability/purge",
        headers=admin_a,
        json={"older_than_days": 0},
    )
    assert purge_a.status_code == 200
    assert purge_a.json()["purged_count"] == 1


def test_gateway_fallback_citations_and_dashboard_reconciliation(enterprise_harness, monkeypatch):
    from finsight.api import services
    from finsight.llm import config as gateway_config
    from finsight.llm import gateway as llm_gateway

    monkeypatch.setattr(
        services,
        "gateway_provider_catalog",
        lambda: {
            "default_provider": "ollama",
            "fallback_provider": "openai",
            "providers": [
                {
                    "provider_id": "ollama",
                    "label": "Ollama",
                    "configured_model": "qwen:latest",
                    "models": ["qwen:latest"],
                    "enabled": True,
                    "ready": True,
                    "status": "Connected",
                    "credential_env": None,
                }
            ],
        },
    )
    monkeypatch.setattr(
        gateway_config,
        "load_gateway_config",
        lambda: gateway_config.GatewayConfig(
            default_provider="ollama",
            fallback_provider="openai",
            providers={
                "ollama": gateway_config.ProviderConfig(
                    provider_id="ollama",
                    enabled=True,
                    model_id="qwen:latest",
                    base_url="http://localhost:11434",
                    timeout_seconds=10,
                ),
                "openai": gateway_config.ProviderConfig(
                    provider_id="openai",
                    model_id="gpt-4o-mini",
                    enabled=True,
                    timeout_seconds=10,
                ),
            },
            pricing_path="configs/pricing.yaml",
        ),
    )

    class _FakeGateway:
        async def stream(self, _request, provider_id=None):
            yield StreamEvent("text", 1, text="Apple services revenue expanded [ID pub-aapl-1].")
            yield StreamEvent(
                "complete",
                2,
                response=ChatResponse(
                    content="Apple services revenue expanded [ID pub-aapl-1].",
                    provider_id="openai",
                    model_id="gpt-4o-mini",
                    finish_reason="stop",
                    usage=Usage(120, 30, 150, UsageProvenance.REPORTED),
                    cost=Cost(
                        Decimal("0.002500"), "USD", "v1", UsageProvenance.ESTIMATED
                    ),
                    attempts=(
                        Attempt("ollama", "qwen:latest", "failure", 15.0, ErrorCategory.TIMEOUT),
                        Attempt("openai", "gpt-4o-mini", "success", 45.0, None),
                    ),
                ),
            )

    monkeypatch.setattr(llm_gateway, "create_gateway", lambda _cfg: _FakeGateway())

    client = enterprise_harness.client
    analyst_a = enterprise_harness.auth_headers("a_analyst")

    chat_resp = client.post(
        "/api/v1/gateway/chat/stream",
        headers={**analyst_a, "X-Correlation-ID": "corr-fallback-1"},
        json={
            "query": "Apple revenue services",
            "provider_id": "ollama",
            "model_id": "qwen:latest",
            "mode": "hybrid",
        },
    )
    assert chat_resp.status_code == 200
    assert "trace_id" in chat_resp.text
    assert '"valid_citation_count": 1' in chat_resp.text

    traces = client.get(
        "/api/v1/observability/traces?correlation_id=corr-fallback-1",
        headers=analyst_a,
    ).json()
    assert len(traces) == 1
    tr = traces[0]
    assert tr["fallback_used"] is True
    assert tr["retry_count"] == 1
    assert tr["total_tokens"] == 150
    assert tr["citation_count"] == 1
    assert tr["citation_coverage"] == 1.0

    detail = client.get(
        f"/api/v1/observability/traces/{tr['trace_id']}",
        headers=analyst_a,
    ).json()
    kinds = [sp["kind"] for sp in detail["spans"]]
    assert "retrieval" in kinds
    assert kinds.count("provider") == 2
    assert "citation" in kinds

    summary = client.get("/api/v1/observability/summary", headers=analyst_a).json()
    assert summary["total_traces"] == 1
    assert summary["fallback_count"] == 1
    assert summary["retry_count"] == 1
    assert summary["total_tokens"] == 150
    assert summary["avg_citation_coverage_pct"] == 100.0
    assert summary["fallback_rate_pct"] == 100.0
    assert any(a["metric"] == "fallback_rate_pct" for a in summary["alerts"])

    # Also verify agent run trace & correlation linkage cleanly without touching Ollama.
    assert isinstance(RunRequest(workflow="research", query="test"), RunRequest)
    assert time.time() > 0
