"""FastAPI authentication and RBAC dependencies for FinSight Enterprise."""

from __future__ import annotations

import logging
import os
from collections.abc import Callable
from threading import Lock
from typing import Any

from fastapi import Depends, Header

from finsight.enterprise.bootstrap import (
    auto_seed_enabled,
    ensure_starter_accounts_for_dsn,
    is_dsn_seeded,
    reset_bootstrap_cache,
)
from finsight.enterprise.models import (
    AuthenticationError,
    EnterpriseStoreError,
    Principal,
)
from finsight.enterprise.postgres_store import PostgresEnterpriseRepository
from finsight.enterprise.repository import InMemoryEnterpriseRepository
from finsight.enterprise.service import EnterpriseService

_logger = logging.getLogger(__name__)
_lock = Lock()
_enterprise_service: EnterpriseService | None = None
_enterprise_cache_key: tuple[str, str, int] | None = None


def auth_enabled() -> bool:
    return os.getenv("AUTH_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}


def local_dev_principal() -> Principal:
    return Principal(
        org_id="__local__",
        org_slug="local",
        org_name="Local Workspace",
        role="admin",
        auth_type="local",
        user_id="__local__",
        email="local@workspace",
    )


def _enterprise_database_url() -> str:
    explicit = os.getenv("ENTERPRISE_DATABASE_URL", "").strip()
    if explicit:
        return explicit
    return os.getenv("AGENT_RUN_DATABASE_URL", "").strip()


def _jwt_secret() -> str:
    return os.getenv("AUTH_JWT_SECRET", "").strip()


def _jwt_ttl_seconds() -> int:
    raw = os.getenv("AUTH_JWT_TTL_SECONDS", "28800").strip()
    try:
        return max(300, int(raw))
    except ValueError:
        return 28_800


def get_enterprise_service() -> EnterpriseService:
    global _enterprise_service, _enterprise_cache_key
    dsn = _enterprise_database_url()
    secret = _jwt_secret()
    ttl = _jwt_ttl_seconds()
    if auth_enabled() and not secret:
        raise EnterpriseStoreError("AUTH_JWT_SECRET must be set when AUTH_ENABLED=true.")

    effective_secret = secret or "local-dev-insecure-jwt-secret"
    cache_key = (dsn, effective_secret, ttl)
    with _lock:
        if _enterprise_service is not None and _enterprise_cache_key == cache_key:
            return _enterprise_service
        if dsn:
            repo = PostgresEnterpriseRepository(dsn)
            if auto_seed_enabled():
                try:
                    ensure_starter_accounts_for_dsn(dsn, repo)
                except (EnterpriseStoreError, OSError, RuntimeError) as exc:
                    _logger.warning(
                        "Starter account auto-seeding deferred during service init (%s).",
                        type(exc).__name__,
                    )
        else:
            if auth_enabled():
                raise EnterpriseStoreError(
                    "ENTERPRISE_DATABASE_URL (or AGENT_RUN_DATABASE_URL) must be configured "
                    "when AUTH_ENABLED=true."
                )
            repo = InMemoryEnterpriseRepository()
        _enterprise_service = EnterpriseService(repo, effective_secret, jwt_ttl_seconds=ttl)
        _enterprise_cache_key = cache_key
        return _enterprise_service


def enterprise_store_status() -> str:
    dsn = _enterprise_database_url()
    if not auth_enabled() and not dsn:
        return "disabled"
    try:
        svc = get_enterprise_service()
        if isinstance(svc.repo, PostgresEnterpriseRepository):
            return "postgres" if svc.ping() else "unavailable"
        return "memory"
    except (EnterpriseStoreError, OSError, RuntimeError) as exc:
        return f"unavailable: {exc}"


def bootstrap_enterprise_on_startup() -> bool:
    """Idempotently seed starter PostgreSQL tenants on startup without failing boot."""
    if not auto_seed_enabled():
        return False
    dsn = _enterprise_database_url()
    if not dsn:
        return False
    try:
        repo = PostgresEnterpriseRepository(dsn)
        return ensure_starter_accounts_for_dsn(dsn, repo)
    except (EnterpriseStoreError, OSError, RuntimeError) as exc:
        _logger.warning(
            "Startup starter-account auto-seed skipped cleanly (%s).",
            type(exc).__name__,
        )
        return False


def demo_accounts_seeded_status() -> bool:
    """Return True when Postgres starter accounts were seeded in this runtime."""
    dsn = _enterprise_database_url()
    return bool(dsn and auto_seed_enabled() and is_dsn_seeded(dsn))


def reset_enterprise_service() -> None:
    global _enterprise_service, _enterprise_cache_key
    with _lock:
        _enterprise_service = None
        _enterprise_cache_key = None
    reset_bootstrap_cache()


def _extract_bearer_token(authorization: str | None) -> str | None:
    if not authorization:
        return None
    parts = authorization.strip().split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthenticationError("Invalid Authorization header format.")
    token = parts[1].strip()
    if not token:
        raise AuthenticationError("Missing bearer token.")
    return token


def get_current_principal(
    authorization: str | None = Header(default=None, alias="Authorization", include_in_schema=False),
    x_api_key: str | None = Header(default=None, alias="X-API-Key", include_in_schema=False),
) -> Principal:
    if not auth_enabled() and not authorization and not x_api_key:
        return local_dev_principal()
    # Even when auth is disabled, allow explicit auth tests if configured with a repo.
    svc = get_enterprise_service()
    if x_api_key is not None and x_api_key.strip():
        return svc.authenticate_api_key(x_api_key)
    token = _extract_bearer_token(authorization)
    if token is not None:
        return svc.authenticate_jwt(token)
    raise AuthenticationError("Authentication credentials were not provided.")


_CURRENT_PRINCIPAL_DEP = Depends(get_current_principal)


def require_permission(permission: str) -> Callable[..., Principal]:
    def _dependency(principal: Principal = _CURRENT_PRINCIPAL_DEP) -> Principal:
        if not auth_enabled() and principal.auth_type == "local":
            return principal
        get_enterprise_service().authorize(principal, permission)
        return principal

    return _dependency


def resolve_route_principal(candidate: Any) -> Principal:
    """Allow direct unit-test calls to route functions while failing closed in auth mode."""
    if isinstance(candidate, Principal):
        return candidate
    if auth_enabled():
        raise AuthenticationError("Authentication credentials were not provided.")
    return local_dev_principal()
