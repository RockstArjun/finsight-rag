"""Versioned SQL migration runner with PostgreSQL advisory locking."""

from __future__ import annotations

import hashlib
import logging
import os
import re
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

_PREFIX_RE = re.compile(r"^(?:[a-z_][a-z0-9_]{0,30})?$")
_FILE_RE = re.compile(r"^(\d{4,})_([a-z0-9_]+)\.sql$")
_DEFAULT_SQL_DIR = Path(__file__).resolve().parent / "sql"
_logger = logging.getLogger(__name__)


class MigrationError(RuntimeError):
    """Raised when schema migrations cannot be loaded, locked, or verified."""


@dataclass(frozen=True, slots=True)
class _MigrationFile:
    version: str
    name: str
    checksum: str
    sql_template: str


@dataclass(frozen=True, slots=True)
class MigrationStatus:
    """Status row returned for each discovered SQL migration."""

    version: str
    name: str
    checksum: str
    applied: bool
    applied_at: datetime | None = None


def resolve_database_url(explicit_dsn: str | None = None) -> str:
    """Resolve the single FinSight PostgreSQL DSN from explicit argument, env, or .env."""
    if explicit_dsn and explicit_dsn.strip():
        return explicit_dsn.strip()
    env_keys = (
        "ENTERPRISE_DATABASE_URL",
        "AGENT_RUN_DATABASE_URL",
        "OBSERVABILITY_DATABASE_URL",
    )
    for key in env_keys:
        val = (os.getenv(key) or "").strip()
        if val:
            return val
    try:
        from dotenv import dotenv_values

        dotenv_map = dotenv_values(".env")
        for key in env_keys:
            val = (dotenv_map.get(key) or "").strip()
            if val:
                return val
    except ImportError:
        pass
    raise MigrationError(
        "No PostgreSQL DSN configured. Pass --dsn or set ENTERPRISE_DATABASE_URL / "
        "AGENT_RUN_DATABASE_URL."
    )


class MigrationRunner:
    """Applies numbered SQL migrations under a PostgreSQL advisory lock."""

    def __init__(
        self,
        dsn: str | None = None,
        *,
        connection: Any | None = None,
        sql_dir: Path | None = None,
        table_prefix: str = "",
        connect_timeout: int = 5,
    ) -> None:
        if not _PREFIX_RE.fullmatch(table_prefix):
            raise ValueError("invalid table prefix")
        if dsn is None and connection is None:
            raise ValueError("dsn or connection is required")
        self._dsn = dsn
        self._external_conn = connection
        self._sql_dir = sql_dir or _DEFAULT_SQL_DIR
        self._prefix = table_prefix
        self._table = f"{table_prefix}schema_migrations"
        self._lock_key = f"{table_prefix}finsight_schema_migrations"
        self._connect_timeout = connect_timeout

    def _discover_files(self) -> list[_MigrationFile]:
        if not self._sql_dir.exists():
            raise MigrationError(f"Migration directory not found: {self._sql_dir}")
        discovered: list[_MigrationFile] = []
        seen_versions: set[str] = set()
        for path in sorted(self._sql_dir.glob("*.sql")):
            match = _FILE_RE.fullmatch(path.name)
            if not match:
                continue
            version, name = match.group(1), match.group(2)
            if version in seen_versions:
                raise MigrationError(f"Duplicate migration version: {version}")
            seen_versions.add(version)
            raw = path.read_bytes()
            checksum = hashlib.sha256(raw).hexdigest()
            discovered.append(
                _MigrationFile(
                    version=version,
                    name=name,
                    checksum=checksum,
                    sql_template=raw.decode("utf-8"),
                )
            )
        return discovered

    @contextmanager
    def _open_connection(self):
        if self._external_conn is not None:
            yield self._external_conn
            return
        try:
            import psycopg
        except ImportError as exc:
            raise MigrationError("psycopg is required to run database migrations") from exc
        assert self._dsn is not None
        conn = psycopg.connect(self._dsn, connect_timeout=self._connect_timeout)
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def _locked_cursor(self):
        with self._open_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_lock(hashtext(%s))", (self._lock_key,))
                try:
                    cur.execute(
                        f"""
                        CREATE TABLE IF NOT EXISTS {self._table} (
                            version    TEXT PRIMARY KEY,
                            name       TEXT NOT NULL,
                            checksum   TEXT NOT NULL,
                            applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                        )
                        """
                    )
                    conn.commit()
                    yield conn, cur
                finally:
                    try:
                        conn.rollback()
                    except Exception as exc:  # noqa: BLE001 - best-effort cleanup before unlocking.
                        _logger.debug("migration rollback skipped err=%s", type(exc).__name__)
                    try:
                        cur.execute("SELECT pg_advisory_unlock(hashtext(%s))", (self._lock_key,))
                        conn.commit()
                    except Exception as exc:  # noqa: BLE001 - connection may already be closed.
                        _logger.debug("migration unlock skipped err=%s", type(exc).__name__)

    def _fetch_applied(self, cur: Any) -> dict[str, tuple[str, str, datetime | None]]:
        cur.execute(f"SELECT version, name, checksum, applied_at FROM {self._table}")
        return {
            str(version): (str(name), str(checksum), applied_at)
            for version, name, checksum, applied_at in cur.fetchall()
        }

    def status(self) -> list[MigrationStatus]:
        """Return ordered migration statuses and validate applied checksums."""
        files = self._discover_files()
        with self._locked_cursor() as (_, cur):
            applied = self._fetch_applied(cur)
        statuses: list[MigrationStatus] = []
        for item in files:
            record = applied.get(item.version)
            if record is None:
                statuses.append(
                    MigrationStatus(
                        version=item.version,
                        name=item.name,
                        checksum=item.checksum,
                        applied=False,
                        applied_at=None,
                    )
                )
                continue
            _, recorded_checksum, applied_at = record
            if recorded_checksum != item.checksum:
                raise MigrationError(
                    f"Checksum mismatch for applied migration {item.version}_{item.name}"
                )
            statuses.append(
                MigrationStatus(
                    version=item.version,
                    name=item.name,
                    checksum=item.checksum,
                    applied=True,
                    applied_at=applied_at,
                )
            )
        return statuses

    def up(self) -> list[str]:
        """Apply any pending SQL migrations in version order and return applied versions."""
        files = self._discover_files()
        newly_applied: list[str] = []
        with self._locked_cursor() as (conn, cur):
            applied = self._fetch_applied(cur)
            for item in files:
                existing = applied.get(item.version)
                if existing is not None:
                    if existing[1] != item.checksum:
                        raise MigrationError(
                            f"Checksum mismatch for applied migration {item.version}_{item.name}"
                        )
                    continue
                rendered_sql = item.sql_template.replace("{{prefix}}", self._prefix)
                cur.execute(rendered_sql)
                cur.execute(
                    f"""
                    INSERT INTO {self._table} (version, name, checksum)
                    VALUES (%s, %s, %s)
                    """,
                    (item.version, item.name, item.checksum),
                )
                conn.commit()
                newly_applied.append(item.version)
        return newly_applied
