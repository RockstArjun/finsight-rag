"""Shared fixed-window per-principal rate limiter (memory or Redis)."""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass
from threading import Lock
from typing import Any, Literal, Protocol

from fastapi import Depends, Request

from finsight.api.auth import get_current_principal
from finsight.enterprise.models import Principal
from finsight.jobs.queue import resolve_redis_url

_logger = logging.getLogger(__name__)

RateLimitMode = Literal["off", "memory", "redis"]
_AUTH_PRINCIPAL = Depends(get_current_principal)

_limiter_lock = Lock()
_rate_limiter: RateLimiter | None = None


class RateLimitExceededError(Exception):
    """Raised when a principal exceeds the configured per-minute rate limit."""

    def __init__(self, limit: int, retry_after_seconds: int) -> None:
        self.limit = limit
        self.retry_after_seconds = retry_after_seconds
        super().__init__(f"Rate limit exceeded. Retry after {retry_after_seconds} seconds.")


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    """Result of checking a rate-limit bucket."""

    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int


def rate_limit_backend_mode() -> RateLimitMode:
    """Read `RATE_LIMIT_BACKEND` (`memory` default, `off`, or `redis`)."""
    raw = (os.getenv("RATE_LIMIT_BACKEND") or "memory").strip().lower()
    if raw in {"off", "memory", "redis"}:
        return raw  # type: ignore[return-value]
    raise ValueError(f"Unsupported RATE_LIMIT_BACKEND '{raw}'; expected off, memory, or redis.")


def rate_limit_per_minute() -> int:
    """Read positive `RATE_LIMIT_PER_MINUTE` threshold (default 60)."""
    raw = (os.getenv("RATE_LIMIT_PER_MINUTE") or "60").strip()
    value = int(raw)
    if value < 1:
        raise ValueError("RATE_LIMIT_PER_MINUTE must be >= 1")
    return value


class RateLimiter(Protocol):
    @property
    def mode(self) -> RateLimitMode: ...

    def check(self, principal_id: str, *, now: float | None = None) -> RateLimitDecision: ...


class NoopRateLimiter:
    """Disabled limiter used when `RATE_LIMIT_BACKEND=off`."""

    @property
    def mode(self) -> RateLimitMode:
        return "off"

    def check(self, principal_id: str, *, now: float | None = None) -> RateLimitDecision:
        del principal_id, now
        limit = rate_limit_per_minute()
        return RateLimitDecision(allowed=True, limit=limit, remaining=limit, retry_after_seconds=0)


class MemoryRateLimiter:
    """Thread-safe in-process fixed-window counter."""

    def __init__(self, *, limit_fn: Any | None = None) -> None:
        self._lock = Lock()
        self._buckets: dict[tuple[str, int], int] = {}
        self._limit_fn = limit_fn or rate_limit_per_minute

    @property
    def mode(self) -> RateLimitMode:
        return "memory"

    def check(self, principal_id: str, *, now: float | None = None) -> RateLimitDecision:
        ts = time.time() if now is None else now
        window = int(ts // 60)
        retry_after = max(1, 60 - int(ts % 60))
        limit = int(self._limit_fn())
        key = (principal_id, window)
        with self._lock:
            stale = [bucket for bucket in self._buckets if bucket[1] < window]
            for bucket in stale:
                del self._buckets[bucket]
            count = self._buckets.get(key, 0) + 1
            self._buckets[key] = count
        allowed = count <= limit
        remaining = max(0, limit - count)
        return RateLimitDecision(
            allowed=allowed,
            limit=limit,
            remaining=remaining,
            retry_after_seconds=retry_after,
        )


class RedisRateLimiter:
    """Shared fixed-window limiter using `finsight:rl:{principal_id}:{window}`."""

    def __init__(
        self,
        redis_url: str | None = None,
        *,
        connection: Any | None = None,
        limit_fn: Any | None = None,
    ) -> None:
        if connection is not None:
            self._conn = connection
        else:
            import redis

            self._conn = redis.Redis.from_url(redis_url or resolve_redis_url())
        self._limit_fn = limit_fn or rate_limit_per_minute

    @property
    def mode(self) -> RateLimitMode:
        return "redis"

    def check(self, principal_id: str, *, now: float | None = None) -> RateLimitDecision:
        ts = time.time() if now is None else now
        window = int(ts // 60)
        retry_after = max(1, 60 - int(ts % 60))
        limit = int(self._limit_fn())
        key = f"finsight:rl:{principal_id}:{window}"
        count = int(self._conn.incr(key))
        if count == 1:
            self._conn.expire(key, 60)
        allowed = count <= limit
        remaining = max(0, limit - count)
        return RateLimitDecision(
            allowed=allowed,
            limit=limit,
            remaining=remaining,
            retry_after_seconds=retry_after,
        )


def get_rate_limiter() -> RateLimiter:
    """Return cached RateLimiter matching `RATE_LIMIT_BACKEND`."""
    global _rate_limiter
    desired = rate_limit_backend_mode()
    if _rate_limiter is not None and _rate_limiter.mode == desired:
        return _rate_limiter
    with _limiter_lock:
        if _rate_limiter is None or _rate_limiter.mode != desired:
            if desired == "off":
                _rate_limiter = NoopRateLimiter()
            elif desired == "redis":
                _rate_limiter = RedisRateLimiter()
            else:
                _rate_limiter = MemoryRateLimiter()
        return _rate_limiter


def reset_rate_limiter() -> None:
    """Clear cached limiter instance (intended for unit/security tests)."""
    global _rate_limiter
    with _limiter_lock:
        _rate_limiter = None


def _apply_decision(request: Request, principal_id: str) -> None:
    limiter = get_rate_limiter()
    if limiter.mode == "off":
        return
    decision = limiter.check(principal_id)
    request.state.rate_limit_headers = {
        "X-RateLimit-Limit": str(decision.limit),
        "X-RateLimit-Remaining": str(decision.remaining),
    }
    if not decision.allowed:
        raise RateLimitExceededError(decision.limit, decision.retry_after_seconds)


def enforce_rate_limit(request: Request, principal: Principal = _AUTH_PRINCIPAL) -> None:
    """FastAPI dependency enforcing shared per-minute limits by authenticated principal."""
    principal_id = f"{principal.org_id}:{principal.actor_id}"
    _apply_decision(request, principal_id)


def enforce_anon_rate_limit(request: Request) -> None:
    """FastAPI dependency enforcing per-minute limits for unauthenticated login calls."""
    host = request.client.host if request.client else "unknown"
    _apply_decision(request, f"anon:{host}")
