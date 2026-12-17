"""High-level orchestration for authentication, RBAC, quotas, keys, docs, and audit."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Callable
from typing import Any

from finsight.enterprise.models import (
    AuditEvent,
    AuditOutcome,
    AuthenticationError,
    AuthorizationError,
    EnterpriseStoreError,
    Principal,
    PrivateDocument,
    QuotaExceededError,
    QuotaMetric,
    Role,
)
from finsight.enterprise.repository import EnterpriseRepository
from finsight.enterprise.security import (
    generate_api_key,
    has_permission,
    hash_api_key,
    issue_jwt,
    sanitize_audit_metadata,
    verify_jwt,
    verify_password,
)


class EnterpriseService:
    """Cohesive security and tenant-management boundary backed by EnterpriseRepository."""

    def __init__(
        self,
        repo: EnterpriseRepository,
        jwt_secret: str,
        *,
        jwt_ttl_seconds: int = 28_800,
    ) -> None:
        self.repo = repo
        self.jwt_secret = jwt_secret
        self.jwt_ttl_seconds = jwt_ttl_seconds

    def ping(self) -> bool:
        return self.repo.ping()

    def record_audit(
        self,
        principal: Principal | None,
        *,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        outcome: AuditOutcome = "allowed",
        metadata: dict[str, Any] | None = None,
        org_id: str | None = None,
    ) -> AuditEvent:
        resolved_org_id = org_id if org_id is not None else (principal.org_id if principal else None)
        event = AuditEvent(
            event_id=str(uuid.uuid4()),
            org_id=resolved_org_id,
            actor_type=principal.actor_type if principal else "anonymous",
            actor_id=principal.actor_id if principal else "anonymous",
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            outcome=outcome,
            metadata=sanitize_audit_metadata(metadata),
        )
        return self.repo.record_audit_event(event)

    def login(self, email: str, password: str) -> dict[str, Any]:
        normalized_email = email.strip().lower()
        user = self.repo.get_user_by_email(normalized_email)
        if user is None or not user.is_active or not verify_password(password, user.password_hash):
            if user is not None:
                self._best_effort_audit(
                    None,
                    org_id=user.org_id,
                    action="auth.login",
                    resource_type="user",
                    resource_id=user.user_id,
                    outcome="denied",
                    metadata={"reason": "invalid_credentials"},
                )
            raise AuthenticationError("Invalid email or password.")

        org = self.repo.get_organization(user.org_id)
        if org is None or not org.is_active:
            self._best_effort_audit(
                None,
                org_id=user.org_id,
                action="auth.login",
                resource_type="user",
                resource_id=user.user_id,
                outcome="denied",
                metadata={"reason": "organization_inactive"},
            )
            raise AuthenticationError("Organization is inactive or unavailable.")

        principal = Principal(
            org_id=org.org_id,
            org_slug=org.slug,
            org_name=org.name,
            role=user.role,
            auth_type="jwt",
            user_id=user.user_id,
            email=user.email,
        )
        token = issue_jwt(principal, self.jwt_secret, ttl_seconds=self.jwt_ttl_seconds)
        self.record_audit(
            principal,
            action="auth.login",
            resource_type="user",
            resource_id=user.user_id,
            outcome="allowed",
            metadata={"auth_type": "jwt"},
        )
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": self.jwt_ttl_seconds,
            "principal": principal.to_dict(),
        }

    def authenticate_jwt(self, token: str) -> Principal:
        payload = verify_jwt(token, self.jwt_secret)
        user_id = str(payload.get("sub", ""))
        org_id = str(payload.get("org_id", ""))
        user = self.repo.get_user(user_id)
        if user is None or not user.is_active or user.org_id != org_id:
            raise AuthenticationError("User session is no longer valid.")
        org = self.repo.get_organization(org_id)
        if org is None or not org.is_active:
            raise AuthenticationError("Organization is inactive or unavailable.")
        return Principal(
            org_id=org.org_id,
            org_slug=org.slug,
            org_name=org.name,
            role=user.role,
            auth_type="jwt",
            user_id=user.user_id,
            email=user.email,
        )

    def authenticate_api_key(self, raw_key: str) -> Principal:
        candidate = raw_key.strip()
        if not candidate:
            raise AuthenticationError("Missing API key.")
        key_hash = hash_api_key(candidate)
        api_key = self.repo.find_api_key_by_hash(key_hash)
        if api_key is None:
            raise AuthenticationError("Invalid API key.")
        if api_key.revoked_at is not None:
            raise AuthenticationError("API key has been revoked.")
        if api_key.expires_at is not None and api_key.expires_at <= time.time():
            raise AuthenticationError("API key has expired.")
        org = self.repo.get_organization(api_key.org_id)
        if org is None or not org.is_active:
            raise AuthenticationError("Organization is inactive or unavailable.")
        self.repo.touch_api_key(api_key.key_id)
        return Principal(
            org_id=org.org_id,
            org_slug=org.slug,
            org_name=org.name,
            role=api_key.role,
            auth_type="api_key",
            key_id=api_key.key_id,
        )

    def authorize(self, principal: Principal, permission: str) -> None:
        if has_permission(principal.role, permission):
            return
        self._best_effort_audit(
            principal,
            action="authz.denied",
            resource_type="permission",
            resource_id=permission,
            outcome="denied",
            metadata={"permission": permission, "role": principal.role},
        )
        raise AuthorizationError(f"Role '{principal.role}' lacks permission '{permission}'.")

    def consume_quota(self, principal: Principal, metric: QuotaMetric) -> tuple[int, int]:
        allowed, used, limit = self.repo.consume_quota(principal.org_id, metric)
        if not allowed:
            self._best_effort_audit(
                principal,
                action=f"quota.{metric}",
                resource_type="quota",
                resource_id=metric,
                outcome="denied",
                metadata={"used": used, "limit": limit},
            )
            raise QuotaExceededError(metric, limit)
        return used, limit

    def list_api_keys(self, principal: Principal) -> list[dict[str, Any]]:
        keys = self.repo.list_api_keys(principal.org_id)
        return [key.to_public_dict() for key in keys]

    def create_api_key(
        self,
        principal: Principal,
        *,
        name: str,
        role: Role,
        expires_in_days: int | None = None,
    ) -> dict[str, Any]:
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("API key name must not be empty.")
        raw_key, prefix, key_hash = generate_api_key()
        expires_at = (
            time.time() + (expires_in_days * 86_400) if expires_in_days is not None else None
        )
        record = self.repo.create_api_key(
            org_id=principal.org_id,
            created_by_user_id=principal.user_id,
            name=clean_name,
            key_prefix=prefix,
            key_hash=key_hash,
            role=role,
            expires_at=expires_at,
        )
        self.record_audit(
            principal,
            action="api_key.create",
            resource_type="api_key",
            resource_id=record.key_id,
            outcome="allowed",
            metadata={"name": clean_name, "role": role, "key_prefix": prefix},
        )
        return {"key": record.to_public_dict(), "raw_key": raw_key}

    def rotate_api_key(self, principal: Principal, key_id: str) -> dict[str, Any] | None:
        raw_key, prefix, key_hash = generate_api_key()
        rotated = self.repo.rotate_api_key(
            principal.org_id,
            key_id,
            created_by_user_id=principal.user_id,
            new_prefix=prefix,
            new_hash=key_hash,
        )
        if rotated is None:
            return None
        old_key, new_key = rotated
        self.record_audit(
            principal,
            action="api_key.rotate",
            resource_type="api_key",
            resource_id=new_key.key_id,
            outcome="allowed",
            metadata={"revoked_key_id": old_key.key_id, "key_prefix": prefix},
        )
        return {
            "revoked_key_id": old_key.key_id,
            "key": new_key.to_public_dict(),
            "raw_key": raw_key,
        }

    def revoke_api_key(self, principal: Principal, key_id: str) -> dict[str, Any] | None:
        revoked = self.repo.revoke_api_key(principal.org_id, key_id)
        if revoked is None:
            return None
        self.record_audit(
            principal,
            action="api_key.revoke",
            resource_type="api_key",
            resource_id=revoked.key_id,
            outcome="allowed",
            metadata={"key_prefix": revoked.key_prefix},
        )
        return {"key": revoked.to_public_dict()}

    def get_quota_status(self, principal: Principal) -> dict[str, Any]:
        status = self.repo.get_quota_status(principal.org_id)
        if status is None:
            raise EnterpriseStoreError("Organization quota record was not found.")
        return status.to_dict()

    def update_quotas(
        self,
        principal: Principal,
        *,
        daily_retrieval_limit: int | None = None,
        daily_chat_limit: int | None = None,
        daily_agent_run_limit: int | None = None,
        agent_run_retention_days: int | None = None,
    ) -> dict[str, Any]:
        updated = self.repo.update_quotas(
            principal.org_id,
            daily_retrieval_limit=daily_retrieval_limit,
            daily_chat_limit=daily_chat_limit,
            daily_agent_run_limit=daily_agent_run_limit,
            agent_run_retention_days=agent_run_retention_days,
        )
        if updated is None:
            raise EnterpriseStoreError("Organization quota record was not found.")
        self.record_audit(
            principal,
            action="quota.update",
            resource_type="organization",
            resource_id=principal.org_id,
            outcome="allowed",
            metadata={
                "daily_retrieval_limit": updated.daily_retrieval_limit,
                "daily_chat_limit": updated.daily_chat_limit,
                "daily_agent_run_limit": updated.daily_agent_run_limit,
                "agent_run_retention_days": updated.agent_run_retention_days,
            },
        )
        return self.get_quota_status(principal)

    def get_retention_days(self, principal: Principal) -> int:
        org = self.repo.get_organization(principal.org_id)
        if org is None:
            raise EnterpriseStoreError("Organization record was not found.")
        return org.agent_run_retention_days

    def list_audit_events(
        self,
        principal: Principal,
        *,
        limit: int = 50,
        action: str | None = None,
    ) -> list[dict[str, Any]]:
        bounded_limit = max(1, min(limit, 200))
        events = self.repo.list_audit_events(
            principal.org_id,
            limit=bounded_limit,
            action=action.strip() if action else None,
        )
        return [event.to_dict() for event in events]

    def list_documents(self, principal: Principal) -> list[dict[str, Any]]:
        return [doc.to_dict() for doc in self.repo.list_documents(principal.org_id)]

    def get_document(self, principal: Principal, document_id: str) -> PrivateDocument | None:
        return self.repo.get_document(principal.org_id, document_id)

    def create_document_record(
        self,
        principal: Principal,
        *,
        document_id: str | None = None,
        title: str,
        filename: str,
        ticker: str | None,
        doc_type: str,
        checksum: str,
        chunk_count: int,
    ) -> dict[str, Any]:
        doc = self.repo.create_document(
            document_id=document_id,
            org_id=principal.org_id,
            uploaded_by_user_id=principal.user_id,
            title=title,
            filename=filename,
            ticker=ticker,
            doc_type=doc_type,
            checksum=checksum,
            chunk_count=chunk_count,
        )
        self.record_audit(
            principal,
            action="document.upload",
            resource_type="document",
            resource_id=doc.document_id,
            outcome="allowed",
            metadata={"title": doc.title, "chunk_count": doc.chunk_count, "ticker": doc.ticker},
        )
        return doc.to_dict()

    def delete_document(
        self,
        principal: Principal,
        document_id: str,
        cleanup_fn: Callable[[], int],
    ) -> tuple[PrivateDocument, int] | None:
        deleted = self.repo.delete_document_with_cleanup(principal.org_id, document_id, cleanup_fn)
        if deleted is None:
            return None
        doc, chunks_removed = deleted
        self.record_audit(
            principal,
            action="document.delete",
            resource_type="document",
            resource_id=doc.document_id,
            outcome="allowed",
            metadata={"title": doc.title, "chunks_removed": chunks_removed},
        )
        return doc, chunks_removed

    def _best_effort_audit(
        self,
        principal: Principal | None,
        *,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        outcome: AuditOutcome = "denied",
        metadata: dict[str, Any] | None = None,
        org_id: str | None = None,
    ) -> None:
        try:
            self.record_audit(
                principal,
                action=action,
                resource_type=resource_type,
                resource_id=resource_id,
                outcome=outcome,
                metadata=metadata,
                org_id=org_id,
            )
        except (EnterpriseStoreError, OSError, RuntimeError) as exc:
            # Never mask the primary auth/quota error if audit writing fails.
            logging.getLogger(__name__).warning(
                "enterprise audit skipped action=%s error=%s", action, type(exc).__name__
            )
