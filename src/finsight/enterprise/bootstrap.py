"""Idempotent starter tenant and demo role seeding for PostgreSQL and enterprise stores."""

from __future__ import annotations

import os
from dataclasses import dataclass
from threading import Lock

from finsight.enterprise.models import Role
from finsight.enterprise.repository import EnterpriseRepository
from finsight.enterprise.security import hash_password

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_FALSY = frozenset({"0", "false", "no", "off"})

_seed_lock = Lock()
_seeded_dsns: set[str] = set()


@dataclass(frozen=True)
class StarterAccountSpec:
    """Declarative definition for one idempotent starter account."""

    role: Role
    email: str
    password: str
    description: str


@dataclass(frozen=True)
class StarterOrgSpec:
    """Declarative definition for one starter tenant and its role accounts."""

    slug: str
    name: str
    accounts: tuple[StarterAccountSpec, ...]


@dataclass(frozen=True)
class BootstrapSummary:
    """Outcome counts from one idempotent starter-account seeding pass."""

    orgs_created: int
    orgs_existing: int
    users_created: int
    users_existing: int


def _env_or_default(key: str, default: str) -> str:
    raw = os.getenv(key, "").strip()
    return raw if raw else default


def auto_seed_enabled() -> bool:
    """Return True when starter accounts should auto-seed on backend initialization."""
    explicit = os.getenv("FINSIGHT_AUTO_SEED_DEMO_USERS", "").strip().lower()
    if explicit in _TRUTHY:
        return True
    if explicit in _FALSY:
        return False
    env_name = os.getenv("FINSIGHT_ENV", "development").strip().lower()
    return env_name not in {"production", "prod"}


def default_starter_tenants() -> tuple[StarterOrgSpec, ...]:
    """Return starter tenants and accounts kept synchronized with the Platform Handbook."""
    acme_slug = _env_or_default("BOOTSTRAP_ORG_SLUG", "acme")
    acme_name = _env_or_default("BOOTSTRAP_ORG_NAME", "Acme Capital")
    return (
        StarterOrgSpec(
            slug=acme_slug,
            name=acme_name,
            accounts=(
                StarterAccountSpec(
                    role="admin",
                    email=_env_or_default("BOOTSTRAP_ADMIN_EMAIL", "admin@acme.com"),
                    password=_env_or_default("BOOTSTRAP_ADMIN_PASSWORD", "AdminPass123!"),
                    description="Full tenant admin: API keys, quotas, audit logs, alert rules, deletes",
                ),
                StarterAccountSpec(
                    role="analyst",
                    email=_env_or_default("BOOTSTRAP_ANALYST_EMAIL", "analyst@acme.com"),
                    password=_env_or_default("BOOTSTRAP_ANALYST_PASSWORD", "AnalystPass123!"),
                    description="Research analyst: retrieval, chat SSE, agent runs, private uploads, traces",
                ),
                StarterAccountSpec(
                    role="viewer",
                    email=_env_or_default("BOOTSTRAP_VIEWER_EMAIL", "viewer@acme.com"),
                    password=_env_or_default("BOOTSTRAP_VIEWER_PASSWORD", "ViewerPass123!"),
                    description="Read-only observer: retrieval search, evaluation views, provider catalog",
                ),
            ),
        ),
        StarterOrgSpec(
            slug="northstar",
            name="Northstar Research",
            accounts=(
                StarterAccountSpec(
                    role="analyst",
                    email=_env_or_default("BOOTSTRAP_PARTNER_EMAIL", "partner@northstar.com"),
                    password=_env_or_default("BOOTSTRAP_PARTNER_PASSWORD", "NorthstarPass123!"),
                    description="Second tenant analyst for live cross-tenant document & run isolation",
                ),
            ),
        ),
    )


def ensure_starter_accounts(
    repo: EnterpriseRepository,
    *,
    tenants: tuple[StarterOrgSpec, ...] | None = None,
) -> BootstrapSummary:
    """Idempotently create missing starter organizations and users without overwriting passwords."""
    specs = tenants if tenants is not None else default_starter_tenants()
    orgs_created = 0
    orgs_existing = 0
    users_created = 0
    users_existing = 0

    for org_spec in specs:
        org = repo.get_organization_by_slug(org_spec.slug)
        if org is None:
            org = repo.create_organization(slug=org_spec.slug, name=org_spec.name)
            orgs_created += 1
        else:
            orgs_existing += 1

        for account in org_spec.accounts:
            normalized_email = account.email.strip().lower()
            existing = repo.get_user_by_email(normalized_email)
            if existing is not None:
                users_existing += 1
                continue
            repo.create_user(
                org_id=org.org_id,
                email=normalized_email,
                password_hash=hash_password(account.password),
                role=account.role,
            )
            users_created += 1

    return BootstrapSummary(
        orgs_created=orgs_created,
        orgs_existing=orgs_existing,
        users_created=users_created,
        users_existing=users_existing,
    )


def ensure_starter_accounts_for_dsn(dsn: str, repo: EnterpriseRepository) -> bool:
    """Seed starter accounts once per PostgreSQL DSN in this process."""
    if not dsn or not auto_seed_enabled():
        return False
    with _seed_lock:
        if dsn in _seeded_dsns:
            return True
    ensure_starter_accounts(repo)
    with _seed_lock:
        _seeded_dsns.add(dsn)
    return True


def is_dsn_seeded(dsn: str) -> bool:
    """Return True when the given DSN completed starter seeding in this process."""
    if not dsn:
        return False
    with _seed_lock:
        return dsn in _seeded_dsns


def reset_bootstrap_cache() -> None:
    """Clear the per-DSN starter seed cache (used in tests and service resets)."""
    with _seed_lock:
        _seeded_dsns.clear()
