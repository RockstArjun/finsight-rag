"""Shared unit-test isolation: unit tests must not reach local services (constitution)."""

import pytest


@pytest.fixture(autouse=True)
def _no_durable_run_store(monkeypatch):
    # An empty value disables the .env fallback, so a developer's local PostgreSQL
    # configuration never leaks into unit tests.
    from finsight.api.auth import reset_enterprise_service
    from finsight.api.observability import reset_observability_service
    from finsight.api.rate_limit import reset_rate_limiter
    from finsight.jobs.queue import reset_job_backend

    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "")
    monkeypatch.setenv("ENTERPRISE_DATABASE_URL", "")
    monkeypatch.setenv("OBSERVABILITY_DATABASE_URL", "")
    monkeypatch.setenv("OTEL_EXPORTER_OTLP_ENDPOINT", "")
    monkeypatch.setenv("SECRETS_MANAGER_SECRET_ID", "")
    monkeypatch.setenv("JOB_BACKEND", "inline")
    monkeypatch.setenv("RATE_LIMIT_BACKEND", "off")
    monkeypatch.setenv("AUTH_ENABLED", "false")
    monkeypatch.setenv("AUTH_JWT_SECRET", "")
    reset_enterprise_service()
    reset_observability_service()
    reset_job_backend()
    reset_rate_limiter()
    yield
    reset_enterprise_service()
    reset_observability_service()
    reset_job_backend()
    reset_rate_limiter()
