"""Opt-in integration test for PostgresEnterpriseRepository using isolated tables inside `finsight`.

Never creates a second database; uses `m4_test_` prefixed tables in `finsight` and
drops them cleanly on teardown.
"""

from __future__ import annotations

import os
import time
import uuid

import psycopg
import pytest

from finsight.enterprise.models import AuditEvent
from finsight.enterprise.postgres_store import PostgresEnterpriseRepository
from finsight.enterprise.security import generate_api_key, hash_password


def _integration_dsn() -> str:
    return os.getenv("FINSIGHT_TEST_DATABASE_URL", "").strip()


@pytest.mark.skipif(not _integration_dsn(), reason="Set FINSIGHT_TEST_DATABASE_URL to run.")
def test_live_postgres_enterprise_repository_end_to_end():
    dsn = _integration_dsn()
    prefix = f"m4_test_{uuid.uuid4().hex[:6]}_"
    tables = (
        f"{prefix}audit_events",
        f"{prefix}quota_usage",
        f"{prefix}documents",
        f"{prefix}api_keys",
        f"{prefix}users",
        f"{prefix}organizations",
    )

    try:
        repo = PostgresEnterpriseRepository(dsn, table_prefix=prefix)
        assert repo.ping() is True

        org = repo.create_organization(
            slug=f"acme-{uuid.uuid4().hex[:6]}",
            name="Acme Integration",
            daily_retrieval_limit=2,
            daily_chat_limit=5,
            daily_agent_run_limit=3,
            agent_run_retention_days=30,
        )
        user = repo.create_user(
            org_id=org.org_id,
            email=f"admin-{uuid.uuid4().hex[:6]}@acme.test",
            password_hash=hash_password("integration-pw"),
            role="admin",
        )
        assert repo.get_user_by_email(user.email) is not None

        _, prefix_1, hash_1 = generate_api_key()
        _, prefix_2, hash_2 = generate_api_key()
        key_1 = repo.create_api_key(
            org_id=org.org_id,
            created_by_user_id=user.user_id,
            name="key-1",
            key_prefix=prefix_1,
            key_hash=hash_1,
            role="analyst",
        )
        rotated = repo.rotate_api_key(
            org.org_id,
            key_1.key_id,
            created_by_user_id=user.user_id,
            new_prefix=prefix_2,
            new_hash=hash_2,
        )
        assert rotated is not None
        old_key, new_key = rotated
        assert new_key.key_id != old_key.key_id
        assert old_key.revoked_at is not None
        assert repo.find_api_key_by_hash(hash_2) is not None

        doc = repo.create_document(
            org_id=org.org_id,
            uploaded_by_user_id=user.user_id,
            title="Integration Doc",
            filename="doc.txt",
            ticker="ACME",
            doc_type="PRIVATE_FILING",
            checksum="abc123",
            chunk_count=3,
        )
        assert len(repo.list_documents(org.org_id)) == 1
        deleted = repo.delete_document_with_cleanup(org.org_id, doc.document_id, lambda: doc.chunk_count)
        assert deleted is not None and deleted[1] == 3
        assert repo.list_documents(org.org_id) == []

        assert repo.consume_quota(org.org_id, "retrieval", usage_date="2026-12-18") == (True, 1, 2)
        assert repo.consume_quota(org.org_id, "retrieval", usage_date="2026-12-18") == (True, 2, 2)
        assert repo.consume_quota(org.org_id, "retrieval", usage_date="2026-12-18") == (False, 2, 2)

        ev = repo.record_audit_event(
            AuditEvent(
                event_id=str(uuid.uuid4()),
                org_id=org.org_id,
                actor_type="user",
                actor_id=user.user_id,
                action="integration.verify",
                resource_type="organization",
                resource_id=org.org_id,
                outcome="allowed",
                metadata={"ok": True, "ts": int(time.time())},
            )
        )
        assert repo.list_audit_events(org.org_id, action="integration.verify")[0].event_id == ev.event_id
    finally:
        with psycopg.connect(dsn) as conn:
            with conn.cursor() as cur:
                for table in tables:
                    cur.execute(f"DROP TABLE IF EXISTS {table} CASCADE")
            conn.commit()
