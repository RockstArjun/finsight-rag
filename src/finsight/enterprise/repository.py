"""Enterprise repository protocol and offline in-memory implementation."""

from __future__ import annotations

import hmac
import time
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from threading import RLock
from typing import Protocol

from finsight.enterprise.models import (
    ApiKey,
    AuditEvent,
    Organization,
    PrivateDocument,
    QuotaMetric,
    QuotaStatus,
    Role,
    User,
)
from finsight.enterprise.security import sanitize_audit_metadata


def _utc_date(epoch: float | None = None) -> str:
    return datetime.fromtimestamp(epoch or time.time(), tz=UTC).date().isoformat()


class EnterpriseRepository(Protocol):
    """Storage contract shared by PostgreSQL and the offline in-memory test store."""

    def create_organization(
        self,
        *,
        slug: str,
        name: str,
        daily_retrieval_limit: int = 500,
        daily_chat_limit: int = 100,
        daily_agent_run_limit: int = 50,
        agent_run_retention_days: int = 30,
    ) -> Organization: ...

    def get_organization(self, org_id: str) -> Organization | None: ...

    def get_organization_by_slug(self, slug: str) -> Organization | None: ...

    def create_user(
        self, *, org_id: str, email: str, password_hash: str, role: Role
    ) -> User: ...

    def get_user(self, user_id: str) -> User | None: ...

    def get_user_by_email(self, email: str) -> User | None: ...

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
    ) -> ApiKey: ...

    def list_api_keys(self, org_id: str) -> list[ApiKey]: ...

    def find_api_key_by_hash(self, key_hash: str) -> ApiKey | None: ...

    def touch_api_key(self, key_id: str) -> None: ...

    def revoke_api_key(self, org_id: str, key_id: str) -> ApiKey | None: ...

    def rotate_api_key(
        self,
        org_id: str,
        key_id: str,
        *,
        created_by_user_id: str | None,
        new_prefix: str,
        new_hash: str,
    ) -> tuple[ApiKey, ApiKey] | None: ...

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
    ) -> PrivateDocument: ...

    def list_documents(self, org_id: str) -> list[PrivateDocument]: ...

    def get_document(self, org_id: str, document_id: str) -> PrivateDocument | None: ...

    def delete_document_with_cleanup(
        self, org_id: str, document_id: str, cleanup_fn: Callable[[], int]
    ) -> tuple[PrivateDocument, int] | None: ...

    def get_quota_status(self, org_id: str, usage_date: str | None = None) -> QuotaStatus | None: ...

    def update_quotas(
        self,
        org_id: str,
        *,
        daily_retrieval_limit: int | None = None,
        daily_chat_limit: int | None = None,
        daily_agent_run_limit: int | None = None,
        agent_run_retention_days: int | None = None,
    ) -> Organization | None: ...

    def consume_quota(
        self, org_id: str, metric: QuotaMetric, *, usage_date: str | None = None
    ) -> tuple[bool, int, int]: ...

    def record_audit_event(self, event: AuditEvent) -> AuditEvent: ...

    def list_audit_events(
        self, org_id: str, *, limit: int = 50, action: str | None = None
    ) -> list[AuditEvent]: ...

    def ping(self) -> bool: ...


class InMemoryEnterpriseRepository:
    """Thread-safe offline repository mirroring PostgreSQL transactional/isolation rules."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._orgs: dict[str, Organization] = {}
        self._users: dict[str, User] = {}
        self._keys: dict[str, ApiKey] = {}
        self._documents: dict[str, PrivateDocument] = {}
        self._quota_usage: dict[tuple[str, str, QuotaMetric], int] = {}
        self._audit: list[AuditEvent] = []

    def ping(self) -> bool:
        return True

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
        normalized_slug = slug.strip().lower()
        with self._lock:
            if any(org.slug == normalized_slug for org in self._orgs.values()):
                raise ValueError(f"Organization slug already exists: {normalized_slug}")
            org = Organization(
                org_id=str(uuid.uuid4()),
                slug=normalized_slug,
                name=name.strip(),
                daily_retrieval_limit=daily_retrieval_limit,
                daily_chat_limit=daily_chat_limit,
                daily_agent_run_limit=daily_agent_run_limit,
                agent_run_retention_days=agent_run_retention_days,
            )
            self._orgs[org.org_id] = org
            return org

    def get_organization(self, org_id: str) -> Organization | None:
        with self._lock:
            return self._orgs.get(org_id)

    def get_organization_by_slug(self, slug: str) -> Organization | None:
        normalized = slug.strip().lower()
        with self._lock:
            return next((org for org in self._orgs.values() if org.slug == normalized), None)

    def create_user(
        self, *, org_id: str, email: str, password_hash: str, role: Role
    ) -> User:
        normalized = email.strip().lower()
        with self._lock:
            if org_id not in self._orgs:
                raise ValueError("Organization does not exist.")
            if any(user.email == normalized for user in self._users.values()):
                raise ValueError(f"User email already exists: {normalized}")
            user = User(
                user_id=str(uuid.uuid4()),
                org_id=org_id,
                email=normalized,
                password_hash=password_hash,
                role=role,
            )
            self._users[user.user_id] = user
            return user

    def get_user(self, user_id: str) -> User | None:
        with self._lock:
            return self._users.get(user_id)

    def get_user_by_email(self, email: str) -> User | None:
        normalized = email.strip().lower()
        with self._lock:
            return next((user for user in self._users.values() if user.email == normalized), None)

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
        with self._lock:
            if org_id not in self._orgs:
                raise ValueError("Organization does not exist.")
            key = ApiKey(
                key_id=str(uuid.uuid4()),
                org_id=org_id,
                created_by_user_id=created_by_user_id,
                name=name.strip(),
                key_prefix=key_prefix,
                key_hash=key_hash,
                role=role,
                expires_at=expires_at,
            )
            self._keys[key.key_id] = key
            return key

    def list_api_keys(self, org_id: str) -> list[ApiKey]:
        with self._lock:
            return sorted(
                (key for key in self._keys.values() if key.org_id == org_id),
                key=lambda k: k.created_at,
                reverse=True,
            )

    def find_api_key_by_hash(self, key_hash: str) -> ApiKey | None:
        with self._lock:
            for key in self._keys.values():
                if hmac.compare_digest(key.key_hash, key_hash):
                    return key
            return None

    def touch_api_key(self, key_id: str) -> None:
        with self._lock:
            key = self._keys.get(key_id)
            if key is not None:
                self._keys[key_id] = ApiKey(
                    **{**key.__dict__, "last_used_at": time.time()}
                )

    def revoke_api_key(self, org_id: str, key_id: str) -> ApiKey | None:
        with self._lock:
            key = self._keys.get(key_id)
            if key is None or key.org_id != org_id:
                return None
            if key.revoked_at is None:
                key = ApiKey(**{**key.__dict__, "revoked_at": time.time()})
                self._keys[key_id] = key
            return key

    def rotate_api_key(
        self,
        org_id: str,
        key_id: str,
        *,
        created_by_user_id: str | None,
        new_prefix: str,
        new_hash: str,
    ) -> tuple[ApiKey, ApiKey] | None:
        with self._lock:
            old_key = self._keys.get(key_id)
            if old_key is None or old_key.org_id != org_id:
                return None
            now = time.time()
            revoked = ApiKey(**{**old_key.__dict__, "revoked_at": old_key.revoked_at or now})
            self._keys[key_id] = revoked
            replacement = ApiKey(
                key_id=str(uuid.uuid4()),
                org_id=org_id,
                created_by_user_id=created_by_user_id,
                name=old_key.name,
                key_prefix=new_prefix,
                key_hash=new_hash,
                role=old_key.role,
                expires_at=old_key.expires_at,
                created_at=now,
            )
            self._keys[replacement.key_id] = replacement
            return revoked, replacement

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
        with self._lock:
            doc = PrivateDocument(
                document_id=document_id or str(uuid.uuid4()),
                org_id=org_id,
                uploaded_by_user_id=uploaded_by_user_id,
                title=title.strip(),
                filename=filename.strip(),
                ticker=ticker.strip().upper() if ticker else None,
                doc_type=doc_type.strip().upper(),
                checksum=checksum,
                chunk_count=chunk_count,
                status="active",
            )
            self._documents[doc.document_id] = doc
            return doc

    def list_documents(self, org_id: str) -> list[PrivateDocument]:
        with self._lock:
            return sorted(
                (
                    doc
                    for doc in self._documents.values()
                    if doc.org_id == org_id and doc.status != "deleted"
                ),
                key=lambda d: d.created_at,
                reverse=True,
            )

    def get_document(self, org_id: str, document_id: str) -> PrivateDocument | None:
        with self._lock:
            doc = self._documents.get(document_id)
            if doc is None or doc.org_id != org_id or doc.status == "deleted":
                return None
            return doc

    def delete_document_with_cleanup(
        self, org_id: str, document_id: str, cleanup_fn: Callable[[], int]
    ) -> tuple[PrivateDocument, int] | None:
        with self._lock:
            doc = self._documents.get(document_id)
            if doc is None or doc.org_id != org_id or doc.status == "deleted":
                return None
            removed = cleanup_fn()
            deleted = PrivateDocument(
                **{**doc.__dict__, "status": "deleted", "updated_at": time.time()}
            )
            self._documents[document_id] = deleted
            return deleted, removed

    def get_quota_status(self, org_id: str, usage_date: str | None = None) -> QuotaStatus | None:
        day = usage_date or _utc_date()
        with self._lock:
            org = self._orgs.get(org_id)
            if org is None:
                return None
            return QuotaStatus(
                org_id=org_id,
                usage_date=day,
                daily_retrieval_limit=org.daily_retrieval_limit,
                daily_chat_limit=org.daily_chat_limit,
                daily_agent_run_limit=org.daily_agent_run_limit,
                agent_run_retention_days=org.agent_run_retention_days,
                retrieval_used=self._quota_usage.get((org_id, day, "retrieval"), 0),
                chat_used=self._quota_usage.get((org_id, day, "chat"), 0),
                agent_run_used=self._quota_usage.get((org_id, day, "agent_run"), 0),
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
        with self._lock:
            org = self._orgs.get(org_id)
            if org is None:
                return None
            updated = Organization(
                org_id=org.org_id,
                slug=org.slug,
                name=org.name,
                is_active=org.is_active,
                daily_retrieval_limit=(
                    daily_retrieval_limit
                    if daily_retrieval_limit is not None
                    else org.daily_retrieval_limit
                ),
                daily_chat_limit=(
                    daily_chat_limit if daily_chat_limit is not None else org.daily_chat_limit
                ),
                daily_agent_run_limit=(
                    daily_agent_run_limit
                    if daily_agent_run_limit is not None
                    else org.daily_agent_run_limit
                ),
                agent_run_retention_days=(
                    agent_run_retention_days
                    if agent_run_retention_days is not None
                    else org.agent_run_retention_days
                ),
                created_at=org.created_at,
                updated_at=time.time(),
            )
            self._orgs[org_id] = updated
            return updated

    def consume_quota(
        self, org_id: str, metric: QuotaMetric, *, usage_date: str | None = None
    ) -> tuple[bool, int, int]:
        day = usage_date or _utc_date()
        with self._lock:
            org = self._orgs.get(org_id)
            if org is None:
                return False, 0, 0
            limit = {
                "retrieval": org.daily_retrieval_limit,
                "chat": org.daily_chat_limit,
                "agent_run": org.daily_agent_run_limit,
            }[metric]
            used = self._quota_usage.get((org_id, day, metric), 0)
            if used >= limit:
                return False, used, limit
            used += 1
            self._quota_usage[(org_id, day, metric)] = used
            return True, used, limit

    def record_audit_event(self, event: AuditEvent) -> AuditEvent:
        sanitized = AuditEvent(
            event_id=event.event_id,
            org_id=event.org_id,
            actor_type=event.actor_type,
            actor_id=event.actor_id,
            action=event.action,
            resource_type=event.resource_type,
            resource_id=event.resource_id,
            outcome=event.outcome,
            metadata=sanitize_audit_metadata(event.metadata),
            created_at=event.created_at,
        )
        with self._lock:
            self._audit.append(sanitized)
            return sanitized

    def list_audit_events(
        self, org_id: str, *, limit: int = 50, action: str | None = None
    ) -> list[AuditEvent]:
        with self._lock:
            items = [
                event
                for event in reversed(self._audit)
                if event.org_id == org_id and (action is None or event.action == action)
            ]
            return items[:limit]
