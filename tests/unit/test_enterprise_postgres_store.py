"""Mocked unit tests for PostgresEnterpriseRepository SQL contracts and transactions."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any, Self

import psycopg
import pytest

from finsight.enterprise.models import AuditEvent, EnterpriseStoreError
from finsight.enterprise.postgres_store import PostgresEnterpriseRepository


class _FakeCursor:
    def __init__(self, conn: _FakeConnection) -> None:
        self._conn = conn
        self.rowcount = 0

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        return None

    def execute(self, query: str, params=None) -> None:
        self._conn.executed.append((query, params))
        if self._conn.raise_on_sql and self._conn.raise_on_sql in query:
            raise RuntimeError("simulated db error")

    def fetchone(self):
        return self._conn.next_fetchone.pop(0) if self._conn.next_fetchone else None

    def fetchall(self):
        return self._conn.next_fetchall.pop(0) if self._conn.next_fetchall else []


class _FakeConnection:
    def __init__(self) -> None:
        self.executed: list[tuple[str, Any]] = []
        self.next_fetchone: list[Any] = []
        self.next_fetchall: list[Any] = []
        self.raise_on_sql: str | None = None
        self.closed = False

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *exc) -> None:
        return None

    def cursor(self) -> _FakeCursor:
        return _FakeCursor(self)

    def close(self) -> None:
        self.closed = True

    def commit(self) -> None:
        return None

    def rollback(self) -> None:
        return None


def test_enterprise_postgres_rejects_bad_prefix():
    with pytest.raises(ValueError, match="invalid table prefix"):
        PostgresEnterpriseRepository("postgresql://u@localhost/db", table_prefix="bad-prefix!")


def test_enterprise_postgres_crud_quotas_keys_docs_and_audit(monkeypatch):
    conn = _FakeConnection()
    monkeypatch.setattr(psycopg, "connect", lambda *a, **k: conn)
    repo = PostgresEnterpriseRepository("postgresql://u@localhost/db", table_prefix="m4_test_")

    conn.next_fetchone.append((1,))
    assert repo.ping() is True
    assert any("CREATE TABLE IF NOT EXISTS m4_test_organizations" in sql for sql, _ in conn.executed)

    now_dt = datetime(2026, 12, 18, tzinfo=UTC)
    org = repo.create_organization(slug="acme", name="Acme Capital")
    assert org.slug == "acme"

    conn.next_fetchone.append(
        (org.org_id, "acme", "Acme Capital", True, 500, 100, 50, 30, now_dt, now_dt)
    )
    fetched_org = repo.get_organization(org.org_id)
    assert fetched_org is not None and fetched_org.org_id == org.org_id
    assert repo.get_organization("not-a-uuid") is None

    conn.next_fetchone.append(
        (org.org_id, "acme", "Acme Capital", True, 500, 100, 50, 30, now_dt, now_dt)
    )
    assert repo.get_organization_by_slug("ACME") is not None

    user = repo.create_user(
        org_id=org.org_id,
        email="Admin@Acme.com",
        password_hash="pbkdf2_sha256$1$x$y",
        role="admin",
    )
    assert user.email == "admin@acme.com"
    conn.next_fetchone.append(
        (user.user_id, org.org_id, user.email, user.password_hash, "admin", True, now_dt, now_dt)
    )
    assert repo.get_user(user.user_id) is not None
    assert repo.get_user("bad-uuid") is None

    conn.next_fetchone.append(
        (user.user_id, org.org_id, user.email, user.password_hash, "admin", True, now_dt, now_dt)
    )
    assert repo.get_user_by_email("admin@acme.com") is not None

    key = repo.create_api_key(
        org_id=org.org_id,
        created_by_user_id=user.user_id,
        name="ci-runner",
        key_prefix="12345678",
        key_hash="hash-1",
        role="analyst",
    )
    conn.next_fetchall.append(
        [
            (
                key.key_id,
                org.org_id,
                user.user_id,
                "ci-runner",
                "12345678",
                "hash-1",
                "analyst",
                None,
                None,
                None,
                now_dt,
            )
        ]
    )
    assert len(repo.list_api_keys(org.org_id)) == 1
    assert repo.list_api_keys("bad-uuid") == []

    conn.next_fetchone.append(
        (
            key.key_id,
            org.org_id,
            user.user_id,
            "ci-runner",
            "12345678",
            "hash-1",
            "analyst",
            None,
            None,
            None,
            now_dt,
        )
    )
    assert repo.find_api_key_by_hash("hash-1") is not None
    repo.touch_api_key("bad-uuid")
    repo.touch_api_key(key.key_id)

    conn.next_fetchone.append(
        (
            key.key_id,
            org.org_id,
            user.user_id,
            "ci-runner",
            "12345678",
            "hash-1",
            "analyst",
            None,
            now_dt,
            None,
            now_dt,
        )
    )
    revoked = repo.revoke_api_key(org.org_id, key.key_id)
    assert revoked is not None and revoked.revoked_at is not None
    assert repo.revoke_api_key("bad", key.key_id) is None

    # Quota status, update, and consume (allowed vs exceeded)
    conn.next_fetchone.append(
        (org.org_id, "acme", "Acme Capital", True, 500, 100, 50, 30, now_dt, now_dt)
    )
    conn.next_fetchall.append([("retrieval", 12), ("chat", 3)])
    q_status = repo.get_quota_status(org.org_id, usage_date="2026-12-18")
    assert q_status is not None and q_status.retrieval_used == 12

    conn.next_fetchone.append(
        (org.org_id, "acme", "Acme Capital", True, 900, 100, 50, 14, now_dt, now_dt)
    )
    updated_org = repo.update_quotas(
        org.org_id, daily_retrieval_limit=900, agent_run_retention_days=14
    )
    assert updated_org is not None and updated_org.daily_retrieval_limit == 900

    # consume_quota calls get_organization first, then UPSERT RETURNING used_count.
    conn.next_fetchone.append(
        (org.org_id, "acme", "Acme Capital", True, 900, 100, 50, 14, now_dt, now_dt)
    )
    conn.next_fetchone.append((25,))
    allowed, used, limit = repo.consume_quota(org.org_id, "retrieval", usage_date="2026-12-18")
    assert (allowed, used, limit) == (True, 25, 900)

    conn.next_fetchone.append(
        (org.org_id, "acme", "Acme Capital", True, 900, 100, 50, 14, now_dt, now_dt)
    )
    conn.next_fetchone.append(None)
    conn.next_fetchone.append((900,))
    allowed_over, used_over, limit_over = repo.consume_quota(
        org.org_id, "retrieval", usage_date="2026-12-18"
    )
    assert (allowed_over, used_over, limit_over) == (False, 900, 900)

    # Documents & audit events
    doc = repo.create_document(
        org_id=org.org_id,
        uploaded_by_user_id=user.user_id,
        title="Memo",
        filename="memo.txt",
        ticker="ACME",
        doc_type="PRIVATE_FILING",
        checksum="chk",
        chunk_count=3,
    )
    conn.next_fetchall.append(
        [
            (
                doc.document_id,
                org.org_id,
                user.user_id,
                "Memo",
                "memo.txt",
                "ACME",
                "PRIVATE_FILING",
                "chk",
                3,
                "active",
                now_dt,
                now_dt,
            )
        ]
    )
    assert len(repo.list_documents(org.org_id)) == 1
    conn.next_fetchone.append(
        (
            doc.document_id,
            org.org_id,
            user.user_id,
            "Memo",
            "memo.txt",
            "ACME",
            "PRIVATE_FILING",
            "chk",
            3,
            "active",
            now_dt,
            now_dt,
        )
    )
    assert repo.get_document(org.org_id, doc.document_id) is not None
    assert repo.get_document("bad", doc.document_id) is None

    ev = AuditEvent(
        event_id=str(uuid.uuid4()),
        org_id=org.org_id,
        actor_type="user",
        actor_id=user.user_id,
        action="api_key.create",
        resource_type="api_key",
        resource_id=key.key_id,
        outcome="allowed",
        metadata={"role": "analyst", "password": "strip-me"},
    )
    saved = repo.record_audit_event(ev)
    assert saved.metadata == {"role": "analyst"}
    conn.next_fetchall.append(
        [
            (
                ev.event_id,
                ev.org_id,
                ev.actor_type,
                ev.actor_id,
                ev.action,
                ev.resource_type,
                ev.resource_id,
                ev.outcome,
                {"role": "analyst"},
                now_dt,
            )
        ]
    )
    assert len(repo.list_audit_events(org.org_id, action="api_key.create")) == 1
    conn.next_fetchall.append([])
    assert repo.list_audit_events(org.org_id) == []


def test_rotate_and_delete_rollback_cleanly_on_error(monkeypatch):
    conn = _FakeConnection()
    monkeypatch.setattr(psycopg, "connect", lambda *a, **k: conn)
    repo = PostgresEnterpriseRepository("postgresql://u@localhost/db", table_prefix="m4_test_")

    now_dt = datetime(2026, 12, 18, tzinfo=UTC)
    org_id = str(uuid.uuid4())
    key_id = str(uuid.uuid4())
    doc_id = str(uuid.uuid4())

    conn.next_fetchone.append(
        (
            key_id,
            org_id,
            "u1",
            "ci",
            "12345678",
            "oldhash",
            "analyst",
            None,
            now_dt,
            None,
            now_dt,
        )
    )
    new_key_id = str(uuid.uuid4())
    conn.next_fetchone.append(
        (
            new_key_id,
            org_id,
            "u1",
            "ci",
            "87654321",
            "newhash",
            "analyst",
            None,
            None,
            None,
            now_dt,
        )
    )
    rotated = repo.rotate_api_key(
        org_id, key_id, created_by_user_id="u1", new_prefix="87654321", new_hash="newhash"
    )
    assert rotated is not None
    assert rotated[0].key_id == key_id
    assert rotated[1].key_prefix == "87654321"
    assert any(sql == "COMMIT" for sql, _ in conn.executed)

    conn.executed.clear()
    conn.next_fetchone.append((doc_id,))
    with pytest.raises(RuntimeError, match="vector down"):
        repo.delete_document_with_cleanup(
            org_id, doc_id, lambda: (_ for _ in ()).throw(RuntimeError("vector down"))
        )
    assert any(sql == "ROLLBACK" for sql, _ in conn.executed)


def test_connector_failure_maps_to_enterprise_store_error(monkeypatch):
    def _boom(*_a, **_k):
        raise psycopg.OperationalError("secret dsn in error")

    monkeypatch.setattr(psycopg, "connect", _boom)
    with pytest.raises(EnterpriseStoreError, match="enterprise storage is unavailable"):
        PostgresEnterpriseRepository("postgresql://u@localhost/db")
