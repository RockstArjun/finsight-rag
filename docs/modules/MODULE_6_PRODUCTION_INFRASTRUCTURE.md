# Module 6: Production Infrastructure

Module 6 hardens FinSight for reproducible builds, security scanning, out-of-process background execution, shared per-principal rate limiting, versioned SQL migrations, live OpenTelemetry trace visualization, measured load testing, and AWS-shaped provisioning via Terraform against **Floci** (`http://localhost:4566`).

## 1. Supply Chain, Image Pinning & CI Gates
- **Pinned Python lockfiles**: `requirements.lock` and `requirements-api.lock` compiled via `uv pip compile --universal` (`requirements-api.lock` resolves `torch==2.16.0+cpu` for Linux Docker builds with zero CUDA wheel bloat).
- **Pinned Container Digests**: Multi-arch OCI digests pinned in [Dockerfile](../../Dockerfile), [web/Dockerfile](../../web/Dockerfile), and [docker-compose.yml](../../docker-compose.yml) (`qdrant`, `redis`, `jaeger`, `otel-collector`, `floci`, and `postgres:16-alpine` verification image). Runtime `api` container uninstalls `pip` after installing locked dependencies so no unused package manager SBOM metadata (`pip/_vendor/bom.cdx.json`) remains.
- **Security Scanning**: Local and CI (`supply-chain` + `docker-build` jobs in [.github/workflows/ci.yml](../../.github/workflows/ci.yml)) verify `pip-audit --no-deps --disable-pip` (**0** known CVEs on both lockfiles) and Trivy (`HIGH,CRITICAL`, `--ignore-unfixed --exit-code 1`) returning **0** vulnerabilities on filesystem and built images.

## 2. Versioned SQL Migrations (`src/finsight/migrations/`, `scripts/migrate.py`)
- `MigrationRunner` applies numbered SQL files (`0001_baseline.sql`) under a PostgreSQL advisory lock (`pg_advisory_lock(hashtext(...))`), validates SHA-256 checksums, and records applied versions in `schema_migrations`.
- `0001_baseline.sql` defines idempotent DDL covering all Module 3/4/5 tables (`agent_runs`, `organizations`, `users`, `api_keys`, `documents`, `quota_usage`, `audit_events`, `telemetry_traces`, `telemetry_spans`, `telemetry_alert_rules`) inside the single `finsight` database.
- CLI: `python scripts/migrate.py status` and `make migrate` (`up`).

## 3. Background Worker (`JOB_BACKEND=inline|redis`)
- Default `JOB_BACKEND=inline` preserves process-local `ThreadPoolExecutor` execution with zero Redis requirement.
- Setting `JOB_BACKEND=redis` routes agent runs (`finsight-agent`) and evaluation benchmarks (`finsight-eval`) through Redis + `rq` (`src/finsight/jobs/{queue.py,tasks.py,worker.py}`).
- Enforces `AGENT_RUN_DATABASE_URL` when `JOB_BACKEND=redis`, detaches queued runs from API memory (`AgentRunStore.detach`), prevents stale worker saves from overwriting cancellations (`AND status != 'cancelled'`), propagates `X-Correlation-ID` into worker spans, and supports dedicated Compose services (`--profile worker` / `--profile cloud`).

## 4. Shared Per-Principal Rate Limiting (`RATE_LIMIT_BACKEND=off|memory|redis`)
- `src/finsight/api/rate_limit.py` enforces fixed 60-second UTC windows (`finsight:rl:{principal_id}:{window}`) while keeping `/api/v1/health` exempt and Module 4 PostgreSQL daily org quotas (`quota_usage`) intact.
- Attaches `X-RateLimit-Limit` and `X-RateLimit-Remaining` headers on allowed responses and returns HTTP `429` with `Retry-After` on bursts.

## 5. OpenTelemetry Collector & Jaeger (`--profile observability`)
- `ops/otel-collector.yaml` accepts OTLP HTTP (`4318`) / gRPC (`4317`) spans from Module 5 (`OTEL_EXPORTER_OTLP_ENDPOINT`) and forwards batched traces to Jaeger (`http://localhost:16686`).
- `to_otlp_payload()` omits empty `parentSpanId` values and synthesizes a root span for spanless operations so traces ingest cleanly into OTel Collector `protojson` and appear in Jaeger UI.

## 6. Cloud-Shaped Infrastructure via Floci + Terraform & Secrets Manager
- **Terraform (`infra/terraform/`)**: `hashicorp/aws ~> 6.0` parameterized by `var.aws_endpoint_url` (`envs/floci.tfvars` targets Floci; clearing the variable targets real AWS). Provisions S3 (`artifacts`, `backups`), Secrets Manager (`finsight/app`), RDS PostgreSQL (`finsight` DB), and ElastiCache Redis.
- **Secrets Loader (`src/finsight/config/secrets.py`)**: When `SECRETS_MANAGER_SECRET_ID` is set, loads allowed runtime keys (`AUTH_JWT_SECRET`, DB URLs, `REDIS_URL`, S3 buckets) at startup without overwriting explicitly set environment variables.
- **Tier A Verified End-to-End**: `make infra-up` provisioned all 6 Terraform resources in `finsight-floci`; `scripts/migrate.py up` applied `0001_baseline` to Floci RDS (`7001`); `api` + `worker` started with `startup secrets loaded secret_id=finsight/app populated=6` and `/api/v1/health` reporting `agent_run_store="postgres"`, `job_backend="redis"`, `rate_limit_backend="redis"`.
- **Tier B Stretch Evaluation (`M6-17`)**: `M6-01` verified Floci `aws_ecr_repository` (spawning `registry:2`) and `aws_ecs_cluster` control-plane creation, while Tier B ECS compute (`api`/`worker`/`web` on ECS) remains intentionally deferred so Tier A Compose + managed stateful services stay simple and deterministic.

## 7. Load Testing & Operational Runbooks
- **k6 Load Report**: [LOAD_TEST_REPORT.md](../benchmarks/LOAD_TEST_REPORT.md) (`health.js` 547.56 req/s p95=25.15 ms; `retrieval.js` 15.96 req/s p95=167.63 ms; `agent_run.js` 4/4 runs e2e med=38.32 s; `chat_optional.js` 31.48 s warm vs 60 s cold timeout).
- **Backup & Restore**: [ops/backup/s3_backup.py](../../ops/backup/s3_backup.py) exercised a live `pg_dump` -> Floci S3 (`488,140` bytes, SHA-256 verified) -> isolated Postgres 16 container restore with exact 1:1 row-count parity across all 11 tables.
- **Runbooks**: [deploy.md](../runbooks/deploy.md), [rollback.md](../runbooks/rollback.md), [backup-restore.md](../runbooks/backup-restore.md), and [secret-rotation.md](../runbooks/secret-rotation.md).
