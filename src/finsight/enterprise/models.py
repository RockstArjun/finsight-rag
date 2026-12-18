"""Typed domain models and errors for the Enterprise Security & Tenant Governance layer."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["viewer", "analyst", "admin"]
QuotaMetric = Literal["retrieval", "chat", "agent_run"]
DocumentStatus = Literal["active", "deleting", "deleted", "failed"]
AuditOutcome = Literal["allowed", "denied", "failed"]
ActorType = Literal["user", "api_key", "anonymous", "system"]


class EnterpriseStoreError(RuntimeError):
    """Enterprise persistence is unconfigured, unreachable, or rejected a query."""


class AuthenticationError(RuntimeError):
    """Caller failed authentication (missing, invalid, expired, or revoked credential)."""


class AuthorizationError(PermissionError):
    """Authenticated caller lacks the required RBAC permission."""


class QuotaExceededError(RuntimeError):
    """Organization exhausted its daily quota for a capability."""

    def __init__(self, metric: QuotaMetric, limit: int) -> None:
        self.metric = metric
        self.limit = limit
        super().__init__(f"Daily {metric} quota ({limit}) exceeded for organization.")


@dataclass(frozen=True)
class Organization:
    org_id: str
    slug: str
    name: str
    is_active: bool = True
    daily_retrieval_limit: int = 500
    daily_chat_limit: int = 100
    daily_agent_run_limit: int = 50
    agent_run_retention_days: int = 30
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass(frozen=True)
class User:
    user_id: str
    org_id: str
    email: str
    password_hash: str
    role: Role
    is_active: bool = True
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)


@dataclass(frozen=True)
class ApiKey:
    key_id: str
    org_id: str
    created_by_user_id: str | None
    name: str
    key_prefix: str
    key_hash: str
    role: Role
    expires_at: float | None = None
    revoked_at: float | None = None
    last_used_at: float | None = None
    created_at: float = field(default_factory=time.time)

    def to_public_dict(self) -> dict[str, Any]:
        return {
            "key_id": self.key_id,
            "org_id": self.org_id,
            "name": self.name,
            "key_prefix": self.key_prefix,
            "role": self.role,
            "expires_at": self.expires_at,
            "revoked_at": self.revoked_at,
            "last_used_at": self.last_used_at,
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class PrivateDocument:
    document_id: str
    org_id: str
    uploaded_by_user_id: str | None
    title: str
    filename: str
    ticker: str | None
    doc_type: str
    checksum: str
    chunk_count: int
    status: DocumentStatus = "active"
    created_at: float = field(default_factory=time.time)
    updated_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "document_id": self.document_id,
            "org_id": self.org_id,
            "title": self.title,
            "filename": self.filename,
            "ticker": self.ticker,
            "doc_type": self.doc_type,
            "checksum": self.checksum,
            "chunk_count": self.chunk_count,
            "status": self.status,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass(frozen=True)
class QuotaStatus:
    org_id: str
    usage_date: str
    daily_retrieval_limit: int
    daily_chat_limit: int
    daily_agent_run_limit: int
    agent_run_retention_days: int
    retrieval_used: int = 0
    chat_used: int = 0
    agent_run_used: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "org_id": self.org_id,
            "usage_date": self.usage_date,
            "limits": {
                "retrieval": self.daily_retrieval_limit,
                "chat": self.daily_chat_limit,
                "agent_run": self.daily_agent_run_limit,
            },
            "used": {
                "retrieval": self.retrieval_used,
                "chat": self.chat_used,
                "agent_run": self.agent_run_used,
            },
            "agent_run_retention_days": self.agent_run_retention_days,
        }


@dataclass(frozen=True)
class AuditEvent:
    event_id: str
    org_id: str | None
    actor_type: ActorType
    actor_id: str
    action: str
    resource_type: str
    resource_id: str | None
    outcome: AuditOutcome
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return {
            "event_id": self.event_id,
            "org_id": self.org_id,
            "actor_type": self.actor_type,
            "actor_id": self.actor_id,
            "action": self.action,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "outcome": self.outcome,
            "metadata": dict(self.metadata),
            "created_at": self.created_at,
        }


@dataclass(frozen=True)
class Principal:
    org_id: str
    org_slug: str
    org_name: str
    role: Role
    auth_type: Literal["jwt", "api_key", "local"]
    user_id: str | None = None
    email: str | None = None
    key_id: str | None = None

    @property
    def actor_type(self) -> ActorType:
        if self.auth_type == "api_key":
            return "api_key"
        if self.auth_type == "jwt":
            return "user"
        return "system"

    @property
    def actor_id(self) -> str:
        return self.user_id or self.key_id or "__local__"

    def to_dict(self) -> dict[str, Any]:
        return {
            "user_id": self.user_id,
            "key_id": self.key_id,
            "org_id": self.org_id,
            "org_slug": self.org_slug,
            "org_name": self.org_name,
            "role": self.role,
            "email": self.email,
            "auth_type": self.auth_type,
        }
