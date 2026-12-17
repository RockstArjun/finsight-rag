"""PostgreSQL-backed enterprise repository for organizations, users, keys, docs, quotas, and audit."""

from __future__ import annotations

import json
import re
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime
from threading import RLock
from typing import Any

from finsight.enterprise.models import (
    ApiKey,
    AuditEvent,
    EnterpriseStoreError,
    Organization,
    PrivateDocument,
    QuotaMetric,
    QuotaStatus,
    Role,
    User,
)
from finsight.enterprise.security import sanitize_audit_metadata

_PREFIX_RE = re.compile(r"^[a-z0-9_]{0,24}$")


def _ts(epoch: float) -> datetime:
    return datetime.fromtimestamp(epoch, tz=UTC)


def _utc_today(usage_date: str | None) -> date:
    if usage_date:
        return date.fromisoformat(usage_date)
    return datetime.now(tz=UTC).date()


def _json(value: Any) -> str:
    return json.dumps(value, default=str)


def _is_uuid(value: str | None) -> bool:
    if not value:
        return False
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False


def _schema_sql(prefix: str) -> str:
    orgs = f"{prefix}organizations"
    users = f"{prefix}users"
    keys = f"{prefix}api_keys"
    docs = f"{prefix}documents"
    quotas = f"{prefix}quota_usage"
    audit = f"{prefix}audit_events"
    return f"""
CREATE TABLE IF NOT EXISTS {orgs} (
    org_id                    UUID PRIMARY KEY,
    slug                      TEXT NOT NULL UNIQUE,
    name                      TEXT NOT NULL,
    is_active                 BOOLEAN NOT NULL DEFAULT TRUE,
    daily_retrieval_limit     INTEGER NOT NULL DEFAULT 500,
    daily_chat_limit          INTEGER NOT NULL DEFAULT 100,
    daily_agent_run_limit     INTEGER NOT NULL DEFAULT 50,
    agent_run_retention_days  INTEGER NOT NULL DEFAULT 30,
    created_at                TIMESTAMPTZ NOT NULL,
    updated_at                TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS {users} (
    user_id        UUID PRIMARY KEY,
    org_id         UUID NOT NULL REFERENCES {orgs}(org_id),
    email          TEXT NOT NULL UNIQUE,
    password_hash  TEXT NOT NULL,
    role           TEXT NOT NULL CHECK (role IN ('viewer', 'analyst', 'admin')),
    is_active      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at     TIMESTAMPTZ NOT NULL,
    updated_at     TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS {keys} (
    key_id              UUID PRIMARY KEY,
    org_id              UUID NOT NULL REFERENCES {orgs}(org_id),
    created_by_user_id  UUID REFERENCES {users}(user_id),
    name                TEXT NOT NULL,
    key_prefix          TEXT NOT NULL UNIQUE,
    key_hash            TEXT NOT NULL UNIQUE,
    role                TEXT NOT NULL CHECK (role IN ('viewer', 'analyst', 'admin')),
    expires_at          TIMESTAMPTZ,
    revoked_at          TIMESTAMPTZ,
    last_used_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL
);
CREATE TABLE IF NOT EXISTS {docs} (
    document_id          UUID PRIMARY KEY,
    org_id               UUID NOT NULL REFERENCES {orgs}(org_id),
    uploaded_by_user_id  UUID REFERENCES {users}(user_id),
    title                TEXT NOT NULL,
    filename             TEXT NOT NULL,
    ticker               TEXT,
    doc_type             TEXT NOT NULL DEFAULT 'PRIVATE',
    checksum             TEXT NOT NULL,
    chunk_count          INTEGER NOT NULL DEFAULT 0,
    status               TEXT NOT NULL CHECK (status IN ('active', 'deleting', 'deleted', 'failed')),
    created_at           TIMESTAMPTZ NOT NULL,
    updated_at           TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {docs}_org_created_idx ON {docs} (org_id, created_at DESC);
CREATE TABLE IF NOT EXISTS {quotas} (
    org_id      UUID NOT NULL REFERENCES {orgs}(org_id),
    usage_date  DATE NOT NULL,
    metric      TEXT NOT NULL CHECK (metric IN ('retrieval', 'chat', 'agent_run')),
    used_count  INTEGER NOT NULL DEFAULT 0,
    updated_at  TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (org_id, usage_date, metric)
);
CREATE TABLE IF NOT EXISTS {audit} (
    event_id       UUID PRIMARY KEY,
    org_id         UUID REFERENCES {orgs}(org_id),
    actor_type     TEXT NOT NULL CHECK (actor_type IN ('user', 'api_key', 'anonymous', 'system')),
    actor_id       TEXT NOT NULL,
    action         TEXT NOT NULL,
    resource_type  TEXT NOT NULL,
    resource_id    TEXT,
    outcome        TEXT NOT NULL CHECK (outcome IN ('allowed', 'denied', 'failed')),
    metadata       JSONB NOT NULL DEFAULT '{{}}'::jsonb,
    created_at     TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS {audit}_org_created_idx ON {audit} (org_id, created_at DESC);
"""


class PostgresEnterpriseRepository:
    """PostgreSQL store for enterprise identity, tenancy, quotas, documents, and audit."""

    def __init__(self, dsn: str, *, connect_timeout: int = 5, table_prefix: str = "") -> None:
        if not _PREFIX_RE.fullmatch(table_prefix):
            raise ValueError("invalid table prefix")
        try:
            import psycopg
        except ImportError as exc:
            raise EnterpriseStoreError("psycopg is required for enterprise storage") from exc

        self._psycopg = psycopg
        self._dsn = dsn
        self._connect_timeout = connect_timeout
        self._prefix = table_prefix
        self._orgs = f"{table_prefix}organizations"
        self._users = f"{table_prefix}users"
        self._keys = f"{table_prefix}api_keys"
        self._docs = f"{table_prefix}documents"
        self._quotas = f"{table_prefix}quota_usage"
        self._audit = f"{table_prefix}audit_events"
        self._lock = RLock()
        self._conn = None
        with self._cursor() as cur:
            cur.execute(_schema_sql(table_prefix))

    def _connection(self):
        if self._conn is None or self._conn.closed:
            self._conn = self._psycopg.connect(
                self._dsn,
                autocommit=True,
                connect_timeout=self._connect_timeout,
                application_name="finsight-enterprise",
            )
        return self._conn

    @contextmanager
    def _cursor(self) -> Iterator[Any]:
        with self._lock:
            try:
                with self._connection().cursor() as cur:
                    yield cur
            except self._psycopg.OperationalError as exc:
                if self._conn is not None:
                    self._conn.close()
                self._conn = None
                raise EnterpriseStoreError("enterprise storage is unavailable") from exc
            except self._psycopg.Error as exc:
                raise EnterpriseStoreError("enterprise storage operation failed") from exc

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    def ping(self) -> bool:
        with self._cursor() as cur:
            cur.execute("SELECT 1")
            return cur.fetchone() == (1,)

    def create_organization(
        self,
        *,
        slug: str,
        name: str,
        daily_retrieval_limit: int = 500,
        daily_chat_limit: int = 100,
        daily_agent_run_limit: int = 50,
        agent_run_retention_days: int = 30,
    ) -> Organization:
        org_id = str(uuid.uuid4())
        now = time.time()
        ts = _ts(now)
        normalized_slug = slug.strip().lower()
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._orgs} (
                    org_id, slug, name, is_active, daily_retrieval_limit, daily_chat_limit,
                    daily_agent_run_limit, agent_run_retention_days, created_at, updated_at
                ) VALUES (%s, %s, %s, TRUE, %s, %s, %s, %s, %s, %s)
                """,
                (
                    org_id,
                    normalized_slug,
                    name.strip(),
                    daily_retrieval_limit,
                    daily_chat_limit,
                    daily_agent_run_limit,
                    agent_run_retention_days,
                    ts,
                    ts,
                ),
            )
        return Organization(
            org_id=org_id,
            slug=normalized_slug,
            name=name.strip(),
            is_active=True,
            daily_retrieval_limit=daily_retrieval_limit,
            daily_chat_limit=daily_chat_limit,
            daily_agent_run_limit=daily_agent_run_limit,
            agent_run_retention_days=agent_run_retention_days,
            created_at=now,
            updated_at=now,
        )

    def get_organization(self, org_id: str) -> Organization | None:
        if not _is_uuid(org_id):
            return None
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT org_id, slug, name, is_active, daily_retrieval_limit, daily_chat_limit,
                       daily_agent_run_limit, agent_run_retention_days, created_at, updated_at
                  FROM {self._orgs} WHERE org_id = %s
                """,
                (org_id,),
            )
            row = cur.fetchone()
        return self._row_to_org(row) if row else None

    def get_organization_by_slug(self, slug: str) -> Organization | None:
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT org_id, slug, name, is_active, daily_retrieval_limit, daily_chat_limit,
                       daily_agent_run_limit, agent_run_retention_days, created_at, updated_at
                  FROM {self._orgs} WHERE slug = %s
                """,
                (slug.strip().lower(),),
            )
            row = cur.fetchone()
        return self._row_to_org(row) if row else None

    def create_user(
        self, *, org_id: str, email: str, password_hash: str, role: Role
    ) -> User:
        user_id = str(uuid.uuid4())
        now = time.time()
        ts = _ts(now)
        normalized_email = email.strip().lower()
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._users} (
                    user_id, org_id, email, password_hash, role, is_active, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, TRUE, %s, %s)
                """,
                (user_id, org_id, normalized_email, password_hash, role, ts, ts),
            )
        return User(
            user_id=user_id,
            org_id=org_id,
            email=normalized_email,
            password_hash=password_hash,
            role=role,
            is_active=True,
            created_at=now,
            updated_at=now,
        )

    def get_user(self, user_id: str) -> User | None:
        if not _is_uuid(user_id):
            return None
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT user_id, org_id, email, password_hash, role, is_active, created_at, updated_at
                  FROM {self._users} WHERE user_id = %s
                """,
                (user_id,),
            )
            row = cur.fetchone()
        return self._row_to_user(row) if row else None

    def get_user_by_email(self, email: str) -> User | None:
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT user_id, org_id, email, password_hash, role, is_active, created_at, updated_at
                  FROM {self._users} WHERE email = %s
                """,
                (email.strip().lower(),),
            )
            row = cur.fetchone()
        return self._row_to_user(row) if row else None

    def create_api_key(
        self,
        *,
        org_id: str,
        created_by_user_id: str | None,
        name: str,
        key_prefix: str,
        key_hash: str,
        role: Role,
        expires_at: float | None = None,
    ) -> ApiKey:
        key_id = str(uuid.uuid4())
        now = time.time()
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._keys} (
                    key_id, org_id, created_by_user_id, name, key_prefix, key_hash,
                    role, expires_at, revoked_at, last_used_at, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NULL, NULL, %s)
                """,
                (
                    key_id,
                    org_id,
                    created_by_user_id,
                    name.strip(),
                    key_prefix,
                    key_hash,
                    role,
                    _ts(expires_at) if expires_at else None,
                    _ts(now),
                ),
            )
        return ApiKey(
            key_id=key_id,
            org_id=org_id,
            created_by_user_id=created_by_user_id,
            name=name.strip(),
            key_prefix=key_prefix,
            key_hash=key_hash,
            role=role,
            expires_at=expires_at,
            created_at=now,
        )

    def list_api_keys(self, org_id: str) -> list[ApiKey]:
        if not _is_uuid(org_id):
            return []
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT key_id, org_id, created_by_user_id, name, key_prefix, key_hash,
                       role, expires_at, revoked_at, last_used_at, created_at
                  FROM {self._keys}
                 WHERE org_id = %s
                 ORDER BY created_at DESC
                """,
                (org_id,),
            )
            rows = cur.fetchall()
        return [self._row_to_key(row) for row in rows]

    def find_api_key_by_hash(self, key_hash: str) -> ApiKey | None:
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT key_id, org_id, created_by_user_id, name, key_prefix, key_hash,
                       role, expires_at, revoked_at, last_used_at, created_at
                  FROM {self._keys}
                 WHERE key_hash = %s
                """,
                (key_hash,),
            )
            row = cur.fetchone()
        return self._row_to_key(row) if row else None

    def touch_api_key(self, key_id: str) -> None:
        if not _is_uuid(key_id):
            return
        with self._cursor() as cur:
            cur.execute(
                f"UPDATE {self._keys} SET last_used_at = %s WHERE key_id = %s",
                (_ts(time.time()), key_id),
            )

    def revoke_api_key(self, org_id: str, key_id: str) -> ApiKey | None:
        if not (_is_uuid(org_id) and _is_uuid(key_id)):
            return None
        now = _ts(time.time())
        with self._cursor() as cur:
            cur.execute(
                f"""
                UPDATE {self._keys}
                   SET revoked_at = COALESCE(revoked_at, %s)
                 WHERE org_id = %s AND key_id = %s
                RETURNING key_id, org_id, created_by_user_id, name, key_prefix, key_hash,
                          role, expires_at, revoked_at, last_used_at, created_at
                """,
                (now, org_id, key_id),
            )
            row = cur.fetchone()
        return self._row_to_key(row) if row else None

    def rotate_api_key(
        self,
        org_id: str,
        key_id: str,
        *,
        created_by_user_id: str | None,
        new_prefix: str,
        new_hash: str,
    ) -> tuple[ApiKey, ApiKey] | None:
        if not (_is_uuid(org_id) and _is_uuid(key_id)):
            return None
        now = time.time()
        ts = _ts(now)
        new_id = str(uuid.uuid4())
        with self._cursor() as cur:
            cur.execute("BEGIN")
            try:
                cur.execute(
                    f"""
                    UPDATE {self._keys}
                       SET revoked_at = COALESCE(revoked_at, %s)
                     WHERE org_id = %s AND key_id = %s
                    RETURNING key_id, org_id, created_by_user_id, name, key_prefix, key_hash,
                              role, expires_at, revoked_at, last_used_at, created_at
                    """,
                    (ts, org_id, key_id),
                )
                old_row = cur.fetchone()
                if not old_row:
                    cur.execute("ROLLBACK")
                    return None
                old_key = self._row_to_key(old_row)
                cur.execute(
                    f"""
                    INSERT INTO {self._keys} (
                        key_id, org_id, created_by_user_id, name, key_prefix, key_hash,
                        role, expires_at, revoked_at, last_used_at, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NULL, NULL, %s)
                    RETURNING key_id, org_id, created_by_user_id, name, key_prefix, key_hash,
                              role, expires_at, revoked_at, last_used_at, created_at
                    """,
                    (
                        new_id,
                        org_id,
                        created_by_user_id,
                        old_key.name,
                        new_prefix,
                        new_hash,
                        old_key.role,
                        _ts(old_key.expires_at) if old_key.expires_at else None,
                        ts,
                    ),
                )
                new_row = cur.fetchone()
                cur.execute("COMMIT")
            except BaseException:
                cur.execute("ROLLBACK")
                raise
        return old_key, self._row_to_key(new_row)

    def create_document(
        self,
        *,
        document_id: str | None = None,
        org_id: str,
        uploaded_by_user_id: str | None,
        title: str,
        filename: str,
        ticker: str | None,
        doc_type: str,
        checksum: str,
        chunk_count: int,
    ) -> PrivateDocument:
        doc_id = document_id or str(uuid.uuid4())
        now = time.time()
        ts = _ts(now)
        norm_ticker = ticker.strip().upper() if ticker else None
        norm_doc_type = doc_type.strip().upper()
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._docs} (
                    document_id, org_id, uploaded_by_user_id, title, filename, ticker,
                    doc_type, checksum, chunk_count, status, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'active', %s, %s)
                """,
                (
                    doc_id,
                    org_id,
                    uploaded_by_user_id,
                    title.strip(),
                    filename.strip(),
                    norm_ticker,
                    norm_doc_type,
                    checksum,
                    chunk_count,
                    ts,
                    ts,
                ),
            )
        return PrivateDocument(
            document_id=doc_id,
            org_id=org_id,
            uploaded_by_user_id=uploaded_by_user_id,
            title=title.strip(),
            filename=filename.strip(),
            ticker=norm_ticker,
            doc_type=norm_doc_type,
            checksum=checksum,
            chunk_count=chunk_count,
            status="active",
            created_at=now,
            updated_at=now,
        )

    def list_documents(self, org_id: str) -> list[PrivateDocument]:
        if not _is_uuid(org_id):
            return []
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT document_id, org_id, uploaded_by_user_id, title, filename, ticker,
                       doc_type, checksum, chunk_count, status, created_at, updated_at
                  FROM {self._docs}
                 WHERE org_id = %s AND status != 'deleted'
                 ORDER BY created_at DESC
                """,
                (org_id,),
            )
            rows = cur.fetchall()
        return [self._row_to_doc(row) for row in rows]

    def get_document(self, org_id: str, document_id: str) -> PrivateDocument | None:
        if not (_is_uuid(org_id) and _is_uuid(document_id)):
            return None
        with self._cursor() as cur:
            cur.execute(
                f"""
                SELECT document_id, org_id, uploaded_by_user_id, title, filename, ticker,
                       doc_type, checksum, chunk_count, status, created_at, updated_at
                  FROM {self._docs}
                 WHERE org_id = %s AND document_id = %s AND status != 'deleted'
                """,
                (org_id, document_id),
            )
            row = cur.fetchone()
        return self._row_to_doc(row) if row else None

    def delete_document_with_cleanup(
        self, org_id: str, document_id: str, cleanup_fn: Callable[[], int]
    ) -> tuple[PrivateDocument, int] | None:
        if not (_is_uuid(org_id) and _is_uuid(document_id)):
            return None
        now = _ts(time.time())
        with self._cursor() as cur:
            cur.execute("BEGIN")
            try:
                cur.execute(
                    f"""
                    UPDATE {self._docs}
                       SET status = 'deleting', updated_at = %s
                     WHERE org_id = %s AND document_id = %s AND status != 'deleted'
                    RETURNING document_id
                    """,
                    (now, org_id, document_id),
                )
                if not cur.fetchone():
                    cur.execute("ROLLBACK")
                    return None
                removed = cleanup_fn()
                cur.execute(
                    f"""
                    UPDATE {self._docs}
                       SET status = 'deleted', updated_at = %s
                     WHERE org_id = %s AND document_id = %s
                    RETURNING document_id, org_id, uploaded_by_user_id, title, filename, ticker,
                              doc_type, checksum, chunk_count, status, created_at, updated_at
                    """,
                    (_ts(time.time()), org_id, document_id),
                )
                row = cur.fetchone()
                cur.execute("COMMIT")
            except BaseException:
                cur.execute("ROLLBACK")
                raise
        return self._row_to_doc(row), removed

    def get_quota_status(self, org_id: str, usage_date: str | None = None) -> QuotaStatus | None:
        org = self.get_organization(org_id)
        if org is None:
            return None
        day = _utc_today(usage_date)
        with self._cursor() as cur:
            cur.execute(
                f"SELECT metric, used_count FROM {self._quotas} WHERE org_id = %s AND usage_date = %s",
                (org_id, day),
            )
            rows = cur.fetchall()
        counts = {metric: int(count) for metric, count in rows}
        return QuotaStatus(
            org_id=org_id,
            usage_date=day.isoformat(),
            daily_retrieval_limit=org.daily_retrieval_limit,
            daily_chat_limit=org.daily_chat_limit,
            daily_agent_run_limit=org.daily_agent_run_limit,
            agent_run_retention_days=org.agent_run_retention_days,
            retrieval_used=counts.get("retrieval", 0),
            chat_used=counts.get("chat", 0),
            agent_run_used=counts.get("agent_run", 0),
        )

    def update_quotas(
        self,
        org_id: str,
        *,
        daily_retrieval_limit: int | None = None,
        daily_chat_limit: int | None = None,
        daily_agent_run_limit: int | None = None,
        agent_run_retention_days: int | None = None,
    ) -> Organization | None:
        if not _is_uuid(org_id):
            return None
        with self._cursor() as cur:
            cur.execute(
                f"""
                UPDATE {self._orgs}
                   SET daily_retrieval_limit = COALESCE(%s, daily_retrieval_limit),
                       daily_chat_limit = COALESCE(%s, daily_chat_limit),
                       daily_agent_run_limit = COALESCE(%s, daily_agent_run_limit),
                       agent_run_retention_days = COALESCE(%s, agent_run_retention_days),
                       updated_at = %s
                 WHERE org_id = %s
                RETURNING org_id, slug, name, is_active, daily_retrieval_limit, daily_chat_limit,
                          daily_agent_run_limit, agent_run_retention_days, created_at, updated_at
                """,
                (
                    daily_retrieval_limit,
                    daily_chat_limit,
                    daily_agent_run_limit,
                    agent_run_retention_days,
                    _ts(time.time()),
                    org_id,
                ),
            )
            row = cur.fetchone()
        return self._row_to_org(row) if row else None

    def consume_quota(
        self, org_id: str, metric: QuotaMetric, *, usage_date: str | None = None
    ) -> tuple[bool, int, int]:
        org = self.get_organization(org_id)
        if org is None:
            return False, 0, 0
        limit = {
            "retrieval": org.daily_retrieval_limit,
            "chat": org.daily_chat_limit,
            "agent_run": org.daily_agent_run_limit,
        }[metric]
        if limit <= 0:
            return False, 0, limit
        day = _utc_today(usage_date)
        now = _ts(time.time())
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._quotas} (org_id, usage_date, metric, used_count, updated_at)
                VALUES (%s, %s, %s, 1, %s)
                ON CONFLICT (org_id, usage_date, metric) DO UPDATE
                    SET used_count = {self._quotas}.used_count + 1,
                        updated_at = EXCLUDED.updated_at
                  WHERE {self._quotas}.used_count < %s
                RETURNING used_count
                """,
                (org_id, day, metric, now, limit),
            )
            row = cur.fetchone()
            if row:
                return True, int(row[0]), limit
            cur.execute(
                f"""
                SELECT used_count FROM {self._quotas}
                 WHERE org_id = %s AND usage_date = %s AND metric = %s
                """,
                (org_id, day, metric),
            )
            existing = cur.fetchone()
        return False, int(existing[0]) if existing else limit, limit

    def record_audit_event(self, event: AuditEvent) -> AuditEvent:
        sanitized_meta = sanitize_audit_metadata(event.metadata)
        org_value = event.org_id if _is_uuid(event.org_id) else None
        with self._cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {self._audit} (
                    event_id, org_id, actor_type, actor_id, action, resource_type,
                    resource_id, outcome, metadata, created_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                """,
                (
                    event.event_id,
                    org_value,
                    event.actor_type,
                    event.actor_id,
                    event.action,
                    event.resource_type,
                    event.resource_id,
                    event.outcome,
                    _json(sanitized_meta),
                    _ts(event.created_at),
                ),
            )
        return AuditEvent(
            event_id=event.event_id,
            org_id=org_value,
            actor_type=event.actor_type,
            actor_id=event.actor_id,
            action=event.action,
            resource_type=event.resource_type,
            resource_id=event.resource_id,
            outcome=event.outcome,
            metadata=sanitized_meta,
            created_at=event.created_at,
        )

    def list_audit_events(
        self, org_id: str, *, limit: int = 50, action: str | None = None
    ) -> list[AuditEvent]:
        if not _is_uuid(org_id):
            return []
        bounded_limit = max(1, min(limit, 200))
        with self._cursor() as cur:
            if action:
                cur.execute(
                    f"""
                    SELECT event_id, org_id, actor_type, actor_id, action, resource_type,
                           resource_id, outcome, metadata, created_at
                      FROM {self._audit}
                     WHERE org_id = %s AND action = %s
                     ORDER BY created_at DESC
                     LIMIT %s
                    """,
                    (org_id, action, bounded_limit),
                )
            else:
                cur.execute(
                    f"""
                    SELECT event_id, org_id, actor_type, actor_id, action, resource_type,
                           resource_id, outcome, metadata, created_at
                      FROM {self._audit}
                     WHERE org_id = %s
                     ORDER BY created_at DESC
                     LIMIT %s
                    """,
                    (org_id, bounded_limit),
                )
            rows = cur.fetchall()
        return [self._row_to_audit(row) for row in rows]

    @staticmethod
    def _row_to_org(row: tuple) -> Organization:
        (
            org_id,
            slug,
            name,
            is_active,
            retrieval_limit,
            chat_limit,
            agent_limit,
            retention_days,
            created,
            updated,
        ) = row
        return Organization(
            org_id=str(org_id),
            slug=slug,
            name=name,
            is_active=bool(is_active),
            daily_retrieval_limit=int(retrieval_limit),
            daily_chat_limit=int(chat_limit),
            daily_agent_run_limit=int(agent_limit),
            agent_run_retention_days=int(retention_days),
            created_at=created.timestamp(),
            updated_at=updated.timestamp(),
        )

    @staticmethod
    def _row_to_user(row: tuple) -> User:
        user_id, org_id, email, password_hash, role, is_active, created, updated = row
        return User(
            user_id=str(user_id),
            org_id=str(org_id),
            email=email,
            password_hash=password_hash,
            role=role,
            is_active=bool(is_active),
            created_at=created.timestamp(),
            updated_at=updated.timestamp(),
        )

    @staticmethod
    def _row_to_key(row: tuple) -> ApiKey:
        (
            key_id,
            org_id,
            created_by,
            name,
            key_prefix,
            key_hash,
            role,
            expires_at,
            revoked_at,
            last_used_at,
            created_at,
        ) = row
        return ApiKey(
            key_id=str(key_id),
            org_id=str(org_id),
            created_by_user_id=str(created_by) if created_by else None,
            name=name,
            key_prefix=key_prefix,
            key_hash=key_hash,
            role=role,
            expires_at=expires_at.timestamp() if expires_at else None,
            revoked_at=revoked_at.timestamp() if revoked_at else None,
            last_used_at=last_used_at.timestamp() if last_used_at else None,
            created_at=created_at.timestamp(),
        )

    @staticmethod
    def _row_to_doc(row: tuple) -> PrivateDocument:
        (
            doc_id,
            org_id,
            uploaded_by,
            title,
            filename,
            ticker,
            doc_type,
            checksum,
            chunk_count,
            status,
            created,
            updated,
        ) = row
        return PrivateDocument(
            document_id=str(doc_id),
            org_id=str(org_id),
            uploaded_by_user_id=str(uploaded_by) if uploaded_by else None,
            title=title,
            filename=filename,
            ticker=ticker,
            doc_type=doc_type,
            checksum=checksum,
            chunk_count=int(chunk_count),
            status=status,
            created_at=created.timestamp(),
            updated_at=updated.timestamp(),
        )

    @staticmethod
    def _row_to_audit(row: tuple) -> AuditEvent:
        (
            event_id,
            org_id,
            actor_type,
            actor_id,
            action,
            resource_type,
            resource_id,
            outcome,
            metadata,
            created,
        ) = row
        return AuditEvent(
            event_id=str(event_id),
            org_id=str(org_id) if org_id else None,
            actor_type=actor_type,
            actor_id=actor_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            metadata=dict(metadata or {}),
            created_at=created.timestamp(),
        )
