"""Unit tests for idempotent PostgreSQL starter account seeding and startup lifecycle."""

from __future__ import annotations

from dataclasses import replace

from finsight.api import auth, services
from finsight.enterprise.bootstrap import (
    auto_seed_enabled,
    default_starter_tenants,
    ensure_starter_accounts,
    ensure_starter_accounts_for_dsn,
    is_dsn_seeded,
    reset_bootstrap_cache,
)
from finsight.enterprise.models import EnterpriseStoreError
from finsight.enterprise.repository import InMemoryEnterpriseRepository
from finsight.enterprise.security import hash_password
from finsight.enterprise.service import EnterpriseService


class _FakePostgresRepo(InMemoryEnterpriseRepository):
    """Test double that satisfies EnterpriseRepository while mimicking Postgres ctor."""

    def __init__(self, dsn: str) -> None:
        super().__init__()
        self.dsn = dsn


def test_ensure_starter_accounts_is_idempotent_and_preserves_custom_passwords() -> None:
    repo = InMemoryEnterpriseRepository()
    first = ensure_starter_accounts(repo)
    assert first.orgs_created == 2
    assert first.orgs_existing == 0
    assert first.users_created == 4
    assert first.users_existing == 0

    svc = EnterpriseService(repo, "unit-test-secret-with-more-than-32-chars")
    expected_roles = [
        ("admin@acme.com", "AdminPass123!", "acme", "admin"),
        ("analyst@acme.com", "AnalystPass123!", "acme", "analyst"),
        ("viewer@acme.com", "ViewerPass123!", "acme", "viewer"),
        ("partner@northstar.com", "NorthstarPass123!", "northstar", "analyst"),
    ]
    for email, password, org_slug, role in expected_roles:
        session = svc.login(email, password)
        assert session["principal"]["org_slug"] == org_slug
        assert session["principal"]["role"] == role

    # Customize admin password, then verify a second bootstrap pass leaves it untouched.
    admin = repo.get_user_by_email("admin@acme.com")
    assert admin is not None
    repo._users[admin.user_id] = replace(admin, password_hash=hash_password("CustomPass999!"))

    second = ensure_starter_accounts(repo)
    assert second.orgs_created == 0
    assert second.orgs_existing == 2
    assert second.users_created == 0
    assert second.users_existing == 4
    assert svc.login("admin@acme.com", "CustomPass999!")["principal"]["role"] == "admin"


def test_seeded_tenants_isolate_private_documents_by_organization() -> None:
    repo = InMemoryEnterpriseRepository()
    ensure_starter_accounts(repo)
    svc = EnterpriseService(repo, "unit-test-secret-with-more-than-32-chars")

    acme_admin = svc.authenticate_jwt(svc.login("admin@acme.com", "AdminPass123!")["access_token"])
    northstar_partner = svc.authenticate_jwt(
        svc.login("partner@northstar.com", "NorthstarPass123!")["access_token"]
    )

    doc = svc.create_document_record(
        acme_admin,
        title="Acme Internal Note",
        filename="acme_note.txt",
        ticker="AAPL",
        doc_type="PRIVATE",
        checksum="abc123",
        chunk_count=1,
    )
    assert doc["org_id"] == acme_admin.org_id
    assert len(svc.list_documents(acme_admin)) == 1
    assert svc.list_documents(northstar_partner) == []


def test_auto_seed_enabled_respects_environment_and_override(monkeypatch) -> None:
    monkeypatch.delenv("FINSIGHT_AUTO_SEED_DEMO_USERS", raising=False)
    monkeypatch.delenv("FINSIGHT_ENV", raising=False)
    assert auto_seed_enabled() is True

    monkeypatch.setenv("FINSIGHT_ENV", "production")
    assert auto_seed_enabled() is False

    monkeypatch.setenv("FINSIGHT_AUTO_SEED_DEMO_USERS", "true")
    assert auto_seed_enabled() is True

    monkeypatch.setenv("FINSIGHT_ENV", "development")
    monkeypatch.setenv("FINSIGHT_AUTO_SEED_DEMO_USERS", "false")
    assert auto_seed_enabled() is False


def test_startup_bootstrap_wires_health_and_fails_gracefully(monkeypatch) -> None:
    reset_bootstrap_cache()
    auth.reset_enterprise_service()
    monkeypatch.delenv("ENTERPRISE_DATABASE_URL", raising=False)
    monkeypatch.delenv("AGENT_RUN_DATABASE_URL", raising=False)
    assert auth.bootstrap_enterprise_on_startup() is False
    assert auth.demo_accounts_seeded_status() is False

    dsn = "postgresql://postgres:postgres@localhost:5432/finsight"
    monkeypatch.setenv("ENTERPRISE_DATABASE_URL", dsn)
    monkeypatch.setenv("FINSIGHT_ENV", "development")
    monkeypatch.delenv("FINSIGHT_AUTO_SEED_DEMO_USERS", raising=False)
    monkeypatch.setattr(auth, "PostgresEnterpriseRepository", _FakePostgresRepo)

    assert auth.bootstrap_enterprise_on_startup() is True
    assert is_dsn_seeded(dsn) is True
    assert auth.demo_accounts_seeded_status() is True

    # Calling ensure_starter_accounts_for_dsn a second time hits cache cleanly.
    repo = _FakePostgresRepo(dsn)
    assert ensure_starter_accounts_for_dsn(dsn, repo) is True

    # Transient database failure must never crash application startup.
    auth.reset_enterprise_service()

    def _broken_repo(_dsn: str) -> _FakePostgresRepo:
        raise EnterpriseStoreError("database offline")

    monkeypatch.setattr(auth, "PostgresEnterpriseRepository", _broken_repo)
    assert auth.bootstrap_enterprise_on_startup() is False
    assert auth.demo_accounts_seeded_status() is False
    assert len(default_starter_tenants()) == 2

    # Clean up global caches and verify health payload structure.
    auth.reset_enterprise_service()
    monkeypatch.delenv("ENTERPRISE_DATABASE_URL", raising=False)
    health_payload = services.health()
    assert "demo_accounts_seeded" in health_payload
    assert health_payload["demo_accounts_seeded"] is False
