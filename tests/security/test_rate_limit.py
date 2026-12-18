"""Security and HTTP integration tests for shared rate limiting and Module 4 daily quotas."""

from __future__ import annotations

import fakeredis

from finsight.api import rate_limit, services
from finsight.api.rate_limit import RedisRateLimiter


def test_rate_limit_headers_429_health_exemption_and_principal_isolation(
    enterprise_harness, monkeypatch
) -> None:
    fake_redis = fakeredis.FakeRedis()
    limiter = RedisRateLimiter(connection=fake_redis, limit_fn=lambda: 2)
    monkeypatch.setenv("RATE_LIMIT_BACKEND", "redis")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    monkeypatch.setattr(rate_limit, "_rate_limiter", limiter)
    monkeypatch.setattr(services, "agent_run_store_status", lambda: "memory")

    client = enterprise_harness.client
    analyst_a = enterprise_harness.auth_headers("a_analyst")
    admin_b = enterprise_harness.auth_headers("b_admin")

    # /api/v1/health stays exempt even if repeated more times than the limit.
    for _ in range(4):
        health_resp = client.get("/api/v1/health")
        assert health_resp.status_code == 200
        assert "X-RateLimit-Limit" not in health_resp.headers

    # Two allowed requests emit rate-limit headers; third triggers 429 + Retry-After.
    r1 = client.get("/api/v1/auth/me", headers=analyst_a)
    r2 = client.get("/api/v1/auth/me", headers=analyst_a)
    r3 = client.get("/api/v1/auth/me", headers=analyst_a)
    assert r1.status_code == 200
    assert r1.headers["X-RateLimit-Limit"] == "2"
    assert r1.headers["X-RateLimit-Remaining"] == "1"
    assert r2.status_code == 200
    assert r2.headers["X-RateLimit-Remaining"] == "0"
    assert r3.status_code == 429
    assert int(r3.headers["Retry-After"]) >= 1
    assert r3.headers["X-RateLimit-Limit"] == "2"
    assert r3.headers["X-RateLimit-Remaining"] == "0"
    assert r3.json()["limit"] == 2

    # Separate principal in another tenant retains an independent quota bucket.
    other = client.get("/api/v1/auth/me", headers=admin_b)
    assert other.status_code == 200
    assert other.headers["X-RateLimit-Remaining"] == "1"


def test_rate_limit_preserves_module4_daily_postgres_quotas(enterprise_harness, monkeypatch) -> None:
    fake_redis = fakeredis.FakeRedis()
    limiter = RedisRateLimiter(connection=fake_redis, limit_fn=lambda: 100)
    monkeypatch.setenv("RATE_LIMIT_BACKEND", "redis")
    monkeypatch.setattr(rate_limit, "_rate_limiter", limiter)

    client = enterprise_harness.client
    admin_a = enterprise_harness.auth_headers("a_admin")
    analyst_a = enterprise_harness.auth_headers("a_analyst")

    # Set org-a daily retrieval quota to 1 while per-minute rate limit is 100.
    upd = client.put(
        "/api/v1/admin/quotas",
        headers=admin_a,
        json={"daily_retrieval_limit": 1},
    )
    assert upd.status_code == 200

    first = client.post(
        "/api/v1/retrieval/search",
        headers=analyst_a,
        json={"query": "revenue", "mode": "hybrid"},
    )
    second = client.post(
        "/api/v1/retrieval/search",
        headers=analyst_a,
        json={"query": "revenue", "mode": "hybrid"},
    )
    assert first.status_code == 200
    assert second.status_code == 429
    assert second.json()["metric"] == "retrieval"
