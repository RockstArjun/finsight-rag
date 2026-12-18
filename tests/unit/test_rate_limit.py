"""Unit tests for memory and Redis per-principal fixed-window rate limiting."""

from __future__ import annotations

import fakeredis
import pytest

from finsight.api.rate_limit import (
    MemoryRateLimiter,
    NoopRateLimiter,
    RedisRateLimiter,
    rate_limit_backend_mode,
    rate_limit_per_minute,
    reset_rate_limiter,
)


def test_memory_rate_limiter_enforces_limit_and_window_rollover() -> None:
    limiter = MemoryRateLimiter(limit_fn=lambda: 2)
    assert limiter.mode == "memory"

    d1 = limiter.check("org1:user1", now=120.0)
    d2 = limiter.check("org1:user1", now=135.0)
    d3 = limiter.check("org1:user1", now=140.0)
    other = limiter.check("org1:user2", now=140.0)

    assert d1.allowed is True and d1.remaining == 1
    assert d2.allowed is True and d2.remaining == 0
    assert d3.allowed is False and d3.remaining == 0 and d3.retry_after_seconds == 40
    assert other.allowed is True and other.remaining == 1

    # Next 60s window resets counter cleanly.
    rolled = limiter.check("org1:user1", now=180.0)
    assert rolled.allowed is True and rolled.remaining == 1


def test_redis_rate_limiter_uses_fixed_window_key_and_ttl() -> None:
    fake_redis = fakeredis.FakeRedis()
    limiter = RedisRateLimiter(connection=fake_redis, limit_fn=lambda: 2)
    assert limiter.mode == "redis"

    d1 = limiter.check("acme:u1", now=120.0)
    d2 = limiter.check("acme:u1", now=125.0)
    d3 = limiter.check("acme:u1", now=130.0)

    assert d1.allowed is True and d1.remaining == 1
    assert d2.allowed is True and d2.remaining == 0
    assert d3.allowed is False and d3.retry_after_seconds == 50
    ttl = fake_redis.ttl("finsight:rl:acme:u1:2")
    assert 0 < ttl <= 60


def test_rate_limit_config_validation_and_noop(monkeypatch) -> None:
    reset_rate_limiter()
    noop = NoopRateLimiter()
    assert noop.mode == "off"
    assert noop.check("u").allowed is True

    monkeypatch.setenv("RATE_LIMIT_BACKEND", "invalid")
    with pytest.raises(ValueError, match="Unsupported RATE_LIMIT_BACKEND"):
        rate_limit_backend_mode()

    monkeypatch.setenv("RATE_LIMIT_BACKEND", "memory")
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "0")
    with pytest.raises(ValueError, match="RATE_LIMIT_PER_MINUTE"):
        rate_limit_per_minute()
