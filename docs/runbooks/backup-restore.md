# Runbook: Backup & Restore (PostgreSQL -> S3)

FinSight stores persistent runtime, enterprise, observability, and migration state in the single `finsight` PostgreSQL database. Backups use plain SQL dumps (`pg_dump --no-owner --no-privileges --clean --if-exists`) uploaded to S3 with SHA-256 checksum metadata (`ops/backup/s3_backup.py`).

## 1. Create Backup & Upload to S3
For local Floci (`AWS_ENDPOINT_URL=http://127.0.0.1:4566`):
```bash
export AWS_ENDPOINT_URL=http://127.0.0.1:4566
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export S3_BACKUPS_BUCKET=finsight-floci-backups

python ops/backup/s3_backup.py backup --dsn postgresql://postgres:postgres@localhost:5432/finsight
# Or via Makefile:
make backup
```
For real AWS S3, omit `AWS_ENDPOINT_URL` and configure standard IAM credentials and `S3_BACKUPS_BUCKET`.

## 2. Restore Latest (or Specific) S3 Snapshot
```bash
# Latest snapshot under postgres/
python ops/backup/s3_backup.py restore --dsn <TARGET_POSTGRES_DSN>

# Specific object key
python ops/backup/s3_backup.py restore --dsn <TARGET_POSTGRES_DSN> --key postgres/finsight-YYYYMMDDTHHMMSSZ.sql
```
- **Integrity Check**: `download_and_restore()` verifies the SHA-256 digest of the downloaded payload against `Metadata["sha256"]` prior to invoking `psql -v ON_ERROR_STOP=1`.
- **Cross-Version Normalization**: `_normalize_sql_for_restore()` strips PostgreSQL 17/18-only `SET transaction_timeout =`, `\restrict `, and `\unrestrict ` directives after checksum verification so dumps taken with newer macOS Homebrew `pg_dump` (18.3) restore cleanly into PostgreSQL 16 RDS instances without mutating the stored S3 object.

## 3. Verified Round-Trip Evidence (2026-12-18)
- **Backup source**: `postgresql://postgres:postgres@localhost:5432/finsight` (`pg_dump` 18.3)
- **S3 object**: `s3://finsight-floci-backups/postgres/finsight-20261218T115534Z.sql` (`488,140` bytes, `sha256=afff3ccdb86fdbc2c99bebb5a451563fd9b902ef2d8dd6bdf94b3fd574e3fb37`)
- **Restore target**: Isolated temporary `postgres:16-alpine` container (`finsight-restore-verify` on `127.0.0.1:5439`)
- **Verified 1:1 Table Row Counts**:
  - `agent_runs`: `5` -> `5`
  - `api_keys`: `1` -> `1`
  - `audit_events`: `421` -> `421`
  - `documents`: `0` -> `0`
  - `organizations`: `2` -> `2`
  - `quota_usage`: `3` -> `3`
  - `schema_migrations`: `1` -> `1`
  - `telemetry_alert_rules`: `0` -> `0`
  - `telemetry_spans`: `417` -> `417`
  - `telemetry_traces`: `411` -> `411`
  - `users`: `4` -> `4`
