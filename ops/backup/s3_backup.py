"""PostgreSQL backup and restore automation targeting S3 (Floci or AWS)."""

from __future__ import annotations

import argparse
import hashlib
import os
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


class BackupError(RuntimeError):
    """Raised when a PostgreSQL S3 backup or restore fails."""


def build_s3_client(*, client: Any | None = None):
    """Return an S3 boto3 client configured from standard AWS env vars."""
    if client is not None:
        return client
    import boto3
    from botocore.config import Config

    endpoint_url = (os.getenv("AWS_ENDPOINT_URL") or "").strip() or None
    region_name = (os.getenv("AWS_REGION") or "us-east-1").strip()
    access_key = (os.getenv("AWS_ACCESS_KEY_ID") or ("test" if endpoint_url else "")).strip()
    secret_key = (os.getenv("AWS_SECRET_ACCESS_KEY") or ("test" if endpoint_url else "")).strip()
    kwargs: dict[str, Any] = {
        "region_name": region_name,
        "config": Config(s3={"addressing_style": "path"}),
    }
    if endpoint_url:
        kwargs["endpoint_url"] = endpoint_url
    if access_key and secret_key:
        kwargs["aws_access_key_id"] = access_key
        kwargs["aws_secret_access_key"] = secret_key
    return boto3.client("s3", **kwargs)


def _resolve_dsn(explicit_dsn: str | None) -> str:
    if explicit_dsn and explicit_dsn.strip():
        return explicit_dsn.strip()
    for key in (
        "ENTERPRISE_DATABASE_URL",
        "AGENT_RUN_DATABASE_URL",
        "OBSERVABILITY_DATABASE_URL",
    ):
        val = (os.getenv(key) or "").strip()
        if val:
            return val
    try:
        from dotenv import dotenv_values

        dotenv_map = dotenv_values(".env")
        for key in (
            "ENTERPRISE_DATABASE_URL",
            "AGENT_RUN_DATABASE_URL",
            "OBSERVABILITY_DATABASE_URL",
        ):
            val = (dotenv_map.get(key) or "").strip()
            if val:
                return val
    except ImportError:
        pass
    raise BackupError("No PostgreSQL DSN provided or configured in environment.")


def _resolve_bucket(explicit_bucket: str | None) -> str:
    bucket = (explicit_bucket or os.getenv("S3_BACKUPS_BUCKET") or "finsight-floci-backups").strip()
    if not bucket:
        raise BackupError("Backup S3 bucket name must not be empty.")
    return bucket


def create_backup_and_upload(
    *,
    dsn: str,
    bucket: str,
    prefix: str = "postgres/",
    s3_client: Any | None = None,
    runner: Any = subprocess.run,
) -> dict[str, Any]:
    """Run `pg_dump` and upload the plain SQL snapshot with SHA-256 metadata to S3."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    key = f"{prefix.rstrip('/')}/finsight-{stamp}.sql"
    client = build_s3_client(client=s3_client)

    with tempfile.NamedTemporaryFile(suffix=".sql", delete=False) as tmp:
        dump_path = Path(tmp.name)

    try:
        result = runner(
            ["pg_dump", "--no-owner", "--no-privileges", "--clean", "--if-exists", dsn],
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            err = (
                result.stderr.decode("utf-8", errors="replace")
                if isinstance(result.stderr, bytes)
                else str(result.stderr)
            )
            raise BackupError(f"pg_dump failed ({result.returncode}): {err.strip()}")
        payload = result.stdout if isinstance(result.stdout, bytes) else result.stdout.encode("utf-8")
        if not payload:
            raise BackupError("pg_dump produced an empty backup payload.")
        dump_path.write_bytes(payload)
        sha256 = hashlib.sha256(payload).hexdigest()
        client.upload_file(
            str(dump_path),
            bucket,
            key,
            ExtraArgs={"Metadata": {"sha256": sha256}},
        )
        return {"bucket": bucket, "key": key, "bytes": len(payload), "sha256": sha256}
    finally:
        if dump_path.exists():
            dump_path.unlink()


def resolve_latest_key(client: Any, bucket: str, prefix: str = "postgres/") -> str:
    """Return the most recently modified backup key under `prefix`."""
    resp = client.list_objects_v2(Bucket=bucket, Prefix=prefix)
    objects = resp.get("Contents") or []
    if not objects:
        raise BackupError(f"No backup objects found in s3://{bucket}/{prefix}")
    latest = max(objects, key=lambda obj: obj.get("LastModified") or datetime.min.replace(tzinfo=UTC))
    return str(latest["Key"])


def _normalize_sql_for_restore(raw: bytes) -> bytes:
    """Strip PG 17/18-only dump directives so restores work on Postgres 16 RDS too."""
    text = raw.decode("utf-8", errors="replace")
    kept = [
        line
        for line in text.splitlines(keepends=True)
        if not line.lstrip().startswith(("SET transaction_timeout =", "\\restrict ", "\\unrestrict "))
    ]
    return "".join(kept).encode("utf-8")


def download_and_restore(
    *,
    dsn: str,
    bucket: str,
    key: str | None = None,
    prefix: str = "postgres/",
    s3_client: Any | None = None,
    runner: Any = subprocess.run,
) -> dict[str, Any]:
    """Download a backup from S3, verify SHA-256 metadata if present, and execute via `psql`."""
    client = build_s3_client(client=s3_client)
    target_key = key or resolve_latest_key(client, bucket, prefix=prefix)
    obj = client.get_object(Bucket=bucket, Key=target_key)
    raw = obj["Body"].read()
    actual_sha = hashlib.sha256(raw).hexdigest()
    expected_sha = (obj.get("Metadata") or {}).get("sha256")
    if expected_sha and expected_sha != actual_sha:
        raise BackupError(
            f"Backup checksum mismatch for s3://{bucket}/{target_key}: "
            f"expected {expected_sha}, got {actual_sha}"
        )

    restorable = _normalize_sql_for_restore(raw)
    result = runner(
        ["psql", "-v", "ON_ERROR_STOP=1", dsn],
        input=restorable,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        err = (
            result.stderr.decode("utf-8", errors="replace")
            if isinstance(result.stderr, bytes)
            else str(result.stderr)
        )
        raise BackupError(f"psql restore failed ({result.returncode}): {err.strip()}")
    return {"bucket": bucket, "key": target_key, "bytes": len(raw), "sha256": actual_sha}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FinSight PostgreSQL S3 backup/restore utility")
    parser.add_argument("action", choices=("backup", "restore"), help="Operation to execute")
    parser.add_argument("--dsn", default=None, help="Target PostgreSQL connection URI")
    parser.add_argument("--bucket", default=None, help="Target S3 bucket")
    parser.add_argument("--key", default=None, help="Specific S3 object key for restore")
    parser.add_argument("--prefix", default="postgres/", help="S3 key prefix")
    args = parser.parse_args(argv)

    dsn = _resolve_dsn(args.dsn)
    bucket = _resolve_bucket(args.bucket)
    if args.action == "backup":
        outcome = create_backup_and_upload(dsn=dsn, bucket=bucket, prefix=args.prefix)
        print(
            f"Backup uploaded: s3://{outcome['bucket']}/{outcome['key']} "
            f"({outcome['bytes']} bytes, sha256={outcome['sha256']})"
        )
        return 0

    outcome = download_and_restore(dsn=dsn, bucket=bucket, key=args.key, prefix=args.prefix)
    print(
        f"Restore complete: s3://{outcome['bucket']}/{outcome['key']} "
        f"({outcome['bytes']} bytes, sha256={outcome['sha256']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
