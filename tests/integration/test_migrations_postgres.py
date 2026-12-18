"""Opt-in live PostgreSQL integration tests for Module 6 SQL migrations."""

from __future__ import annotations

import os
import uuid

import psycopg
import pytest

from finsight.migrations.runner import MigrationRunner

_DSN = os.getenv("FINSIGHT_TEST_DATABASE_URL", "").strip()
pytestmark = pytest.mark.skipif(not _DSN, reason="FINSIGHT_TEST_DATABASE_URL is not set")


def test_baseline_migration_live_postgres_and_cleanup() -> None:
    prefix = f"m6_test_{uuid.uuid4().hex[:8]}_"
    expected_tables = [
        "agent_runs",
        "organizations",
        "users",
        "api_keys",
        "documents",
        "quota_usage",
        "audit_events",
        "telemetry_traces",
        "telemetry_spans",
        "telemetry_alert_rules",
        "schema_migrations",
    ]
    try:
        runner = MigrationRunner(_DSN, table_prefix=prefix)
        applied_first = runner.up()
        assert applied_first == ["0001"]
        assert runner.up() == []

        statuses = runner.status()
        assert len(statuses) == 1
        assert statuses[0].version == "0001"
        assert statuses[0].applied is True

        with psycopg.connect(_DSN) as conn, conn.cursor() as cur:
            for name in expected_tables:
                cur.execute("SELECT to_regclass(%s)", (f"{prefix}{name}",))
                assert cur.fetchone()[0] == f"{prefix}{name}"
    finally:
        with psycopg.connect(_DSN) as conn, conn.cursor() as cur:
            for name in reversed(expected_tables):
                cur.execute(f"DROP TABLE IF EXISTS {prefix}{name} CASCADE")
            conn.commit()
