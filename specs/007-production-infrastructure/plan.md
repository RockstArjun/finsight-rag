# Implementation Plan: Production Infrastructure (Module 6)

**Branch**: `codex/module-6-production-infrastructure` | **Date**: 2026-12-18  
**Status**: Implemented & Verified  

## Summary

Deliver Module 6 across two structured phases inside one cohesive branch/spec:
- **Phase 6a — Platform Hardening (`M6-02`..`M6-10`)**: lock dependency trees with `uv pip compile`, pin Docker image digests, add CI `supply-chain` (`pip-audit`, Trivy) and `docker-build` jobs, introduce a versioned SQL migration runner (`0001_baseline.sql`), move agent/evaluation runs onto Redis + RQ worker behind `JOB_BACKEND=inline|redis`, add shared Redis/memory per-minute rate limiting, stand up OTel Collector + Jaeger under `--profile observability`, and produce a `k6` load-test suite and bottleneck report.
- **Phase 6b — Floci/Terraform Cloud Infrastructure (`M6-11`..`M6-16`)**: gated by the `M6-01` Floci verification spike, provision S3, Secrets Manager, RDS PostgreSQL, and ElastiCache Redis via Terraform (`hashicorp/aws ~> 6.0`, endpoint override variable for zero-rewrite portability to real AWS), wire optional startup Secrets Manager hydration (`SECRETS_MANAGER_SECRET_ID`), add the `cloud` Docker Compose profile, verify `pg_dump` -> S3 backup and restore, publish operational runbooks, and update Module 6 / repository status documentation.
- **Stretch (`M6-17`)**: `ECR` + `ECS` deployment in Floci (Tier B), gated on `M6-01` findings and non-blocking for Module 6 completion.

## Technical Constraints & Guarantees

1. **Non-breaking Local Defaults**: `JOB_BACKEND=inline`, `RATE_LIMIT_BACKEND=memory` (or disabled when unconfigured), empty `SECRETS_MANAGER_SECRET_ID`, and empty `OTEL_EXPORTER_OTLP_ENDPOINT` keep existing local development and Docker usage working with zero extra services.
2. **Process-Boundary Safety**: `JOB_BACKEND=redis` requires `AGENT_RUN_DATABASE_URL` pointing to PostgreSQL so `api` and `worker` share durable run state; startup validation rejects incompatible configuration cleanly.
3. **Offline Unit Test Isolation**: Unit and security suites must not require live Redis, PostgreSQL, or Floci (`fakeredis`, fake connections, and stubbed AWS/boto3 clients). Live integration tests opt in via env vars (`FINSIGHT_TEST_REDIS_URL`, `FINSIGHT_TEST_DATABASE_URL`).
4. **Lint & Coverage Gates**: Maintain `>= 75%` Python branch coverage and `>= 75%/65%/60%` frontend thresholds; comply strictly with CI Ruff checks (`I001`, `B008` module-level `Depends` singletons, `BLE001`, `S110`, `SIM102`, `RUF059`, `PYI034`).
5. **Single PostgreSQL Database**: Continue using the single `finsight` PostgreSQL database (no secondary DBs); integration tests isolate via table prefix/cleanup or transaction rollback.

## Proposed File & Component Layout

### Phase 6a — Platform Hardening (`M6-02`..`M6-10`)
- **Supply Chain & CI**:
  - `requirements.lock`, `requirements-api.lock` (generated via `uv pip compile`)
  - `Dockerfile`, `web/Dockerfile`, `docker-compose.yml` (pinned immutable image digests; `redis`, `worker`, `observability` profile services)
  - `.github/workflows/ci.yml` (`supply-chain` job: `pip-audit` + Trivy fs/image fail on fixable `HIGH`/`CRITICAL`; `docker-build` job)
- **Migrations (`src/finsight/migrations/`, `scripts/migrate.py`)**:
  - `src/finsight/migrations/__init__.py`
  - `src/finsight/migrations/runner.py` (PostgreSQL advisory lock, checksum tracking in `schema_migrations`, `up` and `status`)
  - `src/finsight/migrations/sql/0001_baseline.sql` (idempotent baseline DDL matching Module 3/4/5 tables)
  - `scripts/migrate.py` (`up` / `status` CLI entrypoint)
- **Background Jobs & RQ Worker (`src/finsight/jobs/`, `src/finsight/api/services.py`)**:
  - `src/finsight/jobs/__init__.py`
  - `src/finsight/jobs/queue.py` (`JobBackend` abstraction for `inline` ThreadPoolExecutor vs `redis` RQ queues `finsight-agent` / `finsight-eval`)
  - `src/finsight/jobs/tasks.py` (synchronous RQ worker entrypoints with `correlation_id` restoration for Module 5 tracing, cancellation awareness, and idempotency)
  - `src/finsight/api/services.py` (route agent & evaluation execution through `JobBackend`; enforce PostgreSQL store when `JOB_BACKEND=redis`)
- **Shared Rate Limiting (`src/finsight/api/rate_limit.py`, `src/finsight/api/routes.py`)**:
  - `src/finsight/api/rate_limit.py` (memory/redis fixed-window per-principal limiter returning HTTP `429` + `Retry-After`, `X-RateLimit-Limit`, `X-RateLimit-Remaining`; module-level FastAPI `Depends` helper)
- **Observability Stack & Load Testing**:
  - `ops/otel-collector.yaml` + Compose `observability` profile (`otel-collector` HTTP `4318` + `jaeger` UI `16686`)
  - `loadtest/k6/health.js`, `loadtest/k6/retrieval.js`, `loadtest/k6/agent_run.js`, `loadtest/k6/chat_optional.js`
  - `docs/benchmarks/LOAD_TEST_REPORT.md`

### Phase 6b — Cloud-Shaped Infrastructure via Floci/Terraform (`M6-11`..`M6-16`)
- **Terraform (`infra/terraform/`)**:
  - `versions.tf` (`hashicorp/aws ~> 6.0`), `providers.tf` (parameterized `endpoints` block via `var.aws_endpoint_url`)
  - `variables.tf`, `s3.tf`, `secrets.tf`, `rds.tf`, `elasticache.tf`, `outputs.tf`, `envs/floci.tfvars`
- **Cloud Config & Backup**:
  - `src/finsight/config/secrets.py` (optional `boto3` Secrets Manager loader populated before settings read when `SECRETS_MANAGER_SECRET_ID` is set)
  - `docker-compose.yml` (`cloud` profile referencing `floci` / Terraform output env vars)
  - `ops/backup/backup.sh`, `ops/backup/restore.sh`, `ops/backup/Dockerfile` (if containerized `pg_dump`/AWS CLI utility needed)
- **Tooling, Runbooks & Docs**:
  - `Makefile` targets: `migrate`, `worker`, `infra-up`, `infra-down`, `loadtest`, `backup`, `restore`
  - `docs/runbooks/{deploy.md,rollback.md,backup-restore.md,secret-rotation.md}`
  - `docs/modules/MODULE_6_PRODUCTION_INFRASTRUCTURE.md`, `docs/CURRENT_STATE.md` (clean up stale Module 3/5 branch notes to `merged on main`), `README.md`, `docs/EXECUTION_PLAN.md`

### Phase Tracking
- **Pre-implementation Spike**: `M6-01`
- **Phase 6a**: `M6-02` .. `M6-10`
- **Phase 6b**: `M6-11` .. `M6-16`
- **Stretch (Tier B)**: `M6-17`
