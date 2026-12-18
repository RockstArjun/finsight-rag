"""Offline unit tests for the versioned SQL migration runner."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Self

import pytest

from finsight.migrations.runner import MigrationError, MigrationRunner


class _FakeCursor:
    def __init__(self, state: _FakeConnection) -> None:
        self._state = state
        self._rows: list[tuple] = []

    def __enter__(self) -> Self:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        return None

    def execute(self, sql: str, params: tuple | None = None) -> None:
        self._state.executed.append((sql.strip(), params))
        normalized = " ".join(sql.split())
        if "SELECT pg_advisory_lock" in normalized:
            self._state.lock_calls += 1
            self._rows = [(True,)]
        elif "SELECT pg_advisory_unlock" in normalized:
            self._state.unlock_calls += 1
            self._rows = [(True,)]
        elif normalized.startswith("SELECT version, name, checksum, applied_at FROM"):
            self._rows = list(self._state.applied.values())
        elif normalized.startswith("INSERT INTO") and "schema_migrations" in normalized:
            assert params is not None
            ver, name, checksum = params
            self._state.applied[str(ver)] = (
                str(ver),
                str(name),
                str(checksum),
                datetime.now(UTC),
            )
            self._rows = []
        else:
            self._rows = []

    def fetchall(self) -> list[tuple]:
        return list(self._rows)


class _FakeConnection:
    def __init__(self) -> None:
        self.executed: list[tuple[str, tuple | None]] = []
        self.applied: dict[str, tuple[str, str, str, datetime]] = {}
        self.lock_calls = 0
        self.unlock_calls = 0
        self.commits = 0

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self)

    def commit(self) -> None:
        self.commits += 1

    def rollback(self) -> None:
        return None


def test_migration_runner_applies_idempotently_with_advisory_locks(tmp_path: Path) -> None:
    sql_dir = tmp_path / "sql"
    sql_dir.mkdir()
    (sql_dir / "0001_init.sql").write_text("CREATE TABLE IF NOT EXISTS {{prefix}}t1 (id INT);")
    (sql_dir / "0002_second.sql").write_text("CREATE TABLE IF NOT EXISTS {{prefix}}t2 (id INT);")
    (sql_dir / "README.txt").write_text("ignored")

    conn = _FakeConnection()
    runner = MigrationRunner(connection=conn, sql_dir=sql_dir, table_prefix="m6_")

    pending = runner.status()
    assert [(item.version, item.name, item.applied) for item in pending] == [
        ("0001", "init", False),
        ("0002", "second", False),
    ]

    applied_first = runner.up()
    assert applied_first == ["0001", "0002"]
    assert any("CREATE TABLE IF NOT EXISTS m6_t1" in sql for sql, _ in conn.executed)
    assert any("CREATE TABLE IF NOT EXISTS m6_t2" in sql for sql, _ in conn.executed)

    applied_second = runner.up()
    assert applied_second == []

    after = runner.status()
    assert all(item.applied and item.applied_at is not None for item in after)
    assert conn.lock_calls == 4
    assert conn.unlock_calls == 4


def test_migration_runner_detects_checksum_drift_and_duplicates(tmp_path: Path) -> None:
    sql_dir = tmp_path / "sql"
    sql_dir.mkdir()
    first = sql_dir / "0001_init.sql"
    first.write_text("SELECT 1;")
    conn = _FakeConnection()
    runner = MigrationRunner(connection=conn, sql_dir=sql_dir)
    assert runner.up() == ["0001"]

    first.write_text("SELECT 2;")
    with pytest.raises(MigrationError, match="Checksum mismatch"):
        runner.status()
    with pytest.raises(MigrationError, match="Checksum mismatch"):
        runner.up()

    (sql_dir / "0001_dup.sql").write_text("SELECT 3;")
    with pytest.raises(MigrationError, match="Duplicate migration version"):
        runner.status()
