"""Shared unit-test isolation: unit tests must not reach local services (constitution)."""

import pytest


@pytest.fixture(autouse=True)
def _no_durable_run_store(monkeypatch):
    # An empty value disables the .env fallback, so a developer's local PostgreSQL
    # configuration never leaks into unit tests.
    monkeypatch.setenv("AGENT_RUN_DATABASE_URL", "")
