"""Shared unit-test isolation: unit tests must not reach local services (constitution)."""

import pytest


@pytest.fixture(autouse=True)
def _no_durable_run_store(monkeypatch):
    # An empty value disables the .env fallback, so a developer's local PostgreSQL
    # configuration never leaks into unit tests.
    from finsight.api.auth import reset_enterprise_service
    from finsight.api.observability import reset_observability_service

    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "")
    monkeypatch.setenv("ENTERPRISE_DATABASE_URL", "")
    monkeypatch.setenv("OBSERVABILITY_DATABASE_URL", "")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    monkeypatch.setenv("AUTH_ENABLED", "false")
    monkeypatch.setenv("AUTH_JWT_SECRET", "")
    reset_enterprise_service()
    reset_observability_service()
    yield
    reset_enterprise_service()
    reset_observability_service()
