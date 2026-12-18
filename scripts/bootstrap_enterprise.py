"""Idempotent CLI to bootstrap an enterprise organization, users, and optional API key."""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import dotenv_values

from finsight.enterprise.bootstrap import ensure_starter_accounts
from finsight.enterprise.postgres_store import PostgresEnterpriseRepository
from finsight.enterprise.security import generate_api_key, hash_password


def _resolve_dsn(explicit_dsn: str | None) -> str:
    if explicit_dsn and explicit_dsn.strip():
        return explicit_dsn.strip()
    env_dsn = (
        os.getenv("ENTERPRISE_DATABASE_URL", "").strip()
        or os.getenv("AGENT_RUN_DATABASE_URL", "").strip()
    )
    if env_dsn:
        return env_dsn
    dotenv_map = dotenv_values(".env")
    return (
        str(dotenv_map.get("ENTERPRISE_DATABASE_URL") or "").strip()
        or str(dotenv_map.get("AGENT_RUN_DATABASE_URL") or "").strip()
    )


def _ensure_user(
    repo: PostgresEnterpriseRepository,
    *,
    org_id: str,
    email: str,
    password: str,
    role: str,
) -> tuple[str, bool]:
    normalized = email.strip().lower()
    existing = repo.get_user_by_email(normalized)
    if existing is not None:
        return existing.user_id, False
    created = repo.create_user(
        org_id=org_id,
        email=normalized,
        password_hash=hash_password(password),
        role=role,  # type: ignore[arg-type]
    )
    return created.user_id, True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Bootstrap FinSight Enterprise PostgreSQL tenant.")
    parser.add_argument("--dsn", default=None, help="PostgreSQL DSN (defaults to env/.env)")
    parser.add_argument("--org-slug", default="acme", help="Organization slug (default: acme)")
    parser.add_argument("--org-name", default="Acme Capital", help="Organization display name")
    parser.add_argument("--admin-email", default=None, help="Admin user email")
    parser.add_argument("--admin-password", default=None, help="Admin user password")
    parser.add_argument("--analyst-email", default=None, help="Optional analyst email")
    parser.add_argument("--analyst-password", default=None, help="Optional analyst password")
    parser.add_argument("--viewer-email", default=None, help="Optional viewer email")
    parser.add_argument("--viewer-password", default=None, help="Optional viewer password")
    parser.add_argument(
        "--starter-defaults",
        action="store_true",
        help="Seed idempotent starter tenants (acme + northstar) matching the Platform Handbook",
    )
    parser.add_argument(
        "--create-api-key",
        default=None,
        help="Optional name for an initial admin API key (printed once on stdout)",
    )
    args = parser.parse_args(argv)

    if not args.starter_defaults and (not args.admin_email or not args.admin_password):
        parser.error("--admin-email and --admin-password are required unless --starter-defaults is set.")

    dsn = _resolve_dsn(args.dsn)
    if not dsn:
        print(
            "Error: set ENTERPRISE_DATABASE_URL or AGENT_RUN_DATABASE_URL, or pass --dsn.",
            file=sys.stderr,
        )
        return 1

    repo = PostgresEnterpriseRepository(dsn)
    if args.starter_defaults:
        summary = ensure_starter_accounts(repo)
        print(
            f"starter defaults seeded: orgs(created={summary.orgs_created}, existing={summary.orgs_existing}) "
            f"users(created={summary.users_created}, existing={summary.users_existing})"
        )

    if not args.admin_email or not args.admin_password:
        return 0

    org = repo.get_organization_by_slug(args.org_slug)
    org_created = False
    if org is None:
        org = repo.create_organization(slug=args.org_slug, name=args.org_name)
        org_created = True

    admin_id, admin_created = _ensure_user(
        repo,
        org_id=org.org_id,
        email=args.admin_email,
        password=args.admin_password,
        role="admin",
    )
    print(
        f"organization slug={org.slug} id={org.org_id} "
        f"({'created' if org_created else 'existing'})"
    )
    print(f"admin user id={admin_id} ({'created' if admin_created else 'existing'})")

    if args.analyst_email and args.analyst_password:
        uid, created = _ensure_user(
            repo,
            org_id=org.org_id,
            email=args.analyst_email,
            password=args.analyst_password,
            role="analyst",
        )
        print(f"analyst user id={uid} ({'created' if created else 'existing'})")

    if args.viewer_email and args.viewer_password:
        uid, created = _ensure_user(
            repo,
            org_id=org.org_id,
            email=args.viewer_email,
            password=args.viewer_password,
            role="viewer",
        )
        print(f"viewer user id={uid} ({'created' if created else 'existing'})")

    if args.create_api_key:
        raw_key, prefix, key_hash = generate_api_key()
        record = repo.create_api_key(
            org_id=org.org_id,
            created_by_user_id=admin_id,
            name=args.create_api_key,
            key_prefix=prefix,
            key_hash=key_hash,
            role="admin",
        )
        print(f"api_key id={record.key_id} prefix={prefix} raw_key={raw_key}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
