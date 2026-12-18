"""CLI entrypoint for FinSight PostgreSQL schema migrations."""

from __future__ import annotations

import argparse
import sys

from finsight.config.secrets import load_startup_secrets
from finsight.migrations.runner import MigrationRunner, resolve_database_url


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FinSight database migration CLI")
    parser.add_argument("command", choices=("status", "up"), help="Migration command")
    parser.add_argument("--dsn", default=None, help="Explicit PostgreSQL connection string")
    parser.add_argument("--prefix", default="", help="Optional table name prefix")
    args = parser.parse_args(argv)

    load_startup_secrets()
    dsn = resolve_database_url(args.dsn)
    runner = MigrationRunner(dsn, table_prefix=args.prefix)

    if args.command == "status":
        for item in runner.status():
            state = "APPLIED" if item.applied else "PENDING"
            ts = item.applied_at.isoformat() if item.applied_at else "-"
            print(f"{item.version}_{item.name}: {state} ({ts})")
        return 0

    applied = runner.up()
    if applied:
        print(f"Applied migrations: {', '.join(applied)}")
    else:
        print("Database schema is up to date.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
