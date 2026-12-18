"""FastAPI observability service wiring with Postgres/in-memory backend."""

from __future__ import annotations

import os
from threading import Lock

from dotenv import dotenv_values

from finsight.observability.models import TelemetryStoreError
from finsight.observability.postgres_store import PostgresTelemetryRepository
from finsight.observability.repository import InMemoryTelemetryRepository
from finsight.observability.service import ObservabilityService

_lock = Lock()
_service: ObservabilityService | None = None
_cache_key: str | None = None


def _observability_database_url() -> str:
    for var in ("OBSERVABILITY_DATABASE_URL", "ENTERPRISE_DATABASE_URL", "AGENT_RUN_DATABASE_URL"):
        val = os.getenv(var)
        if val is not None:
            stripped = val.strip()
            if stripped:
                return stripped
            if var == "AGENT_RUN_DATABASE_URL":
                return ""
    dotenv_map = dotenv_values(".env")
    for var in ("OBSERVABILITY_DATABASE_URL", "ENTERPRISE_DATABASE_URL", "AGENT_RUN_DATABASE_URL"):
        raw = str(dotenv_map.get(var) or "").strip()
        if raw:
            return raw
    return ""


def get_observability_service() -> ObservabilityService:
    global _service, _cache_key
    dsn = _observability_database_url()
    with _lock:
        if _service is not None and _cache_key == dsn:
            return _service
        if dsn:
            repo = PostgresTelemetryRepository(dsn)
        else:
            repo = InMemoryTelemetryRepository()
        _service = ObservabilityService(repo)
        _cache_key = dsn
        return _service


def observability_store_status() -> str:
    dsn = _observability_database_url()
    if not dsn:
        return "memory"
    try:
        svc = get_observability_service()
        if isinstance(svc.repo, PostgresTelemetryRepository):
            return "postgres" if svc.ping() else "unavailable"
        return "memory"
    except (TelemetryStoreError, OSError, RuntimeError) as exc:
        return f"unavailable: {type(exc).__name__}"


def reset_observability_service() -> None:
    global _service, _cache_key
    with _lock:
        _service = None
        _cache_key = None
