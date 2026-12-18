# Feature Specification: Production Infrastructure (Module 6)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  
**Status**: Implemented & Verified  

## Overview

Module 6 hardens FinSight for reproducible builds, durable background execution, shared rate limiting, versioned PostgreSQL schema management, end-to-end OTLP trace visualization, measured load testing, and AWS-shaped infrastructure provisioned via Terraform against **Floci** (local AWS emulator at `http://localhost:4566`, MIT license, no cloud account required).

Scope is structured into two sequential implementation phases within this single spec:
- **Phase 6a — Platform Hardening (`M6-02`..`M6-10`)**: supply-chain lockfiles and scans, SQL migration runner, Redis + RQ worker for agent/evaluation jobs, shared Redis rate limiting, OTel Collector + Jaeger observability profile, and k6 load tests + report.
- **Phase 6b — Cloud-Shaped Infrastructure via Floci/Terraform (`M6-11`..`M6-16`)**: Terraform modules (`S3`, `Secrets Manager`, `RDS Postgres`, `ElastiCache Redis`), startup Secrets Manager loading, `cloud` Docker Compose profile, S3 backup/restore round-trip verification, operational runbooks, and Module 6 documentation/verification.
- **Stretch (`M6-17`)**: Tier B compute (`ECR` + `ECS` in Floci), explicitly non-blocking.

## Approved Architectural Decisions

1. **Compute Tier (Tier A Core, Tier B Stretch)**: Terraform provisions AWS-shaped stateful and control-plane services (`S3`, `Secrets Manager`, `RDS`, `ElastiCache`) inside Floci (`http://localhost:4566`). FinSight application containers (`api`, `worker`, `web`, `qdrant`) continue running in Docker Compose and connect to Floci-managed endpoints. `ECR` + `ECS` in Floci is an optional stretch goal (`M6-17`).
2. **Background Jobs**: Redis + **RQ** (synchronous Python worker matching existing synchronous `psycopg` repositories; do not use `arq`). `SQS` is out of scope for Module 6 and recorded as a future option in `research.md`.
3. **Infrastructure as Code**: Terraform with `hashicorp/aws ~> 6.0` and a single endpoint-override variable (`var.aws_endpoint_url`) so the same configuration can target real AWS by changing variables alone.
4. **Schema Migrations**: Small custom versioned SQL migration runner (`schema_migrations` table + numbered SQL files + advisory lock), not Alembic.
5. **Single Spec, Two Phases**: Captured in `specs/007-production-infrastructure/` and delivered as Phase 6a followed by Phase 6b.

## User Scenarios & Testing

### User Story 1 - Reproducible, Secure Builds (Priority: P1)
An engineer builds and scans FinSight containers reproducibly using pinned Python lockfiles and pinned Docker image digests, with CI catching fixable HIGH/CRITICAL vulnerabilities before merge.
- **Independent Verification**: Lockfiles compile cleanly; CI runs `docker-build` and `supply-chain` (`pip-audit` + Trivy filesystem/image scans) and fails on fixable `HIGH`/`CRITICAL` vulnerabilities.

### User Story 2 - Background Jobs Survive API Restarts (Priority: P1)
Evaluation runs and agent research/comparison runs execute out-of-process in an RQ worker backed by Redis so API process restarts do not drop queued/running work, while status polling, cancellation, idempotency, and `X-Correlation-ID` trace propagation continue working seamlessly.
- **Independent Verification**: With `JOB_BACKEND=redis`, agent/eval runs enqueue onto `finsight-agent` / `finsight-eval`, persist state in PostgreSQL, propagate `correlation_id` to Module 5 telemetry, and honor cancellation. Offline unit tests pass using `fakeredis` or fakes without a live Redis server.

### User Story 3 - Shared Per-Principal Rate Limiting (Priority: P1)
API endpoints enforce per-principal, per-minute fixed-window limits in Redis across API replicas/workers, returning HTTP `429` with `Retry-After`, `X-RateLimit-Limit`, and `X-RateLimit-Remaining` headers without altering Module 4's PostgreSQL daily organization quotas.
- **Independent Verification**: Security and unit tests confirm `429` responses, response headers, window reset behavior, and unchanged Module 4 daily quota accounting.

### User Story 4 - Versioned PostgreSQL Schema Migrations (Priority: P1)
Database schema changes move from ad-hoc inline `CREATE TABLE` calls to an idempotent, advisory-locked SQL migration runner tracking applied versions in `schema_migrations`, with `up` and `status` commands usable cleanly against fresh RDS or existing local PostgreSQL instances.
- **Independent Verification**: Unit tests (fake connection) and opt-in live PostgreSQL tests confirm checksum verification, advisory lock usage, `status` reporting, and idempotent application of `0001_baseline.sql` matching all existing Module 3/4/5 tables.

### User Story 5 - Cloud-Like Infrastructure on Floci via Terraform (Priority: P1)
An engineer runs Terraform against Floci (`http://localhost:4566`) to provision S3 buckets (artifacts and backups), Secrets Manager (`finsight/app`), RDS PostgreSQL (`finsight` DB), and ElastiCache Redis, and starts FinSight containers configured from Secrets Manager + Terraform outputs.
- **Independent Verification**: `terraform apply -var-file=envs/floci.tfvars` succeeds against Floci, app startup loads unset env vars from `SECRETS_MANAGER_SECRET_ID` when configured, and Compose health checks pass under the `cloud` profile (or documented fallback if Floci container networking requires it).

### User Story 6 - End-to-End Trace Visualization (Priority: P1)
Enabling Compose's `observability` profile starts an OpenTelemetry Collector (`OTLP` HTTP `4318`) wired to Jaeger so traces exported via Module 5's `OTEL_EXPORTER_OTLP_ENDPOINT` can be inspected visually.
- **Independent Verification**: Sending retrieval/chat/agent requests with `observability` profile running results in searchable correlated spans inside Jaeger UI.

### User Story 7 - Measured Load Testing & Bottleneck Report (Priority: P1)
Reproducible `k6` load-test scripts exercise health, retrieval search, agent runs, and optional Ollama chat streaming, producing a documented report with `p50`/`p95`/`p99` latencies, failure rates, machine profile, and identified bottlenecks.
- **Independent Verification**: `loadtest/k6/*.js` execute cleanly against a running stack and `docs/benchmarks/LOAD_TEST_REPORT.md` records measured percentiles and hardware/deployment profile.

### User Story 8 - Operational Runbooks & Backup/Restore Verification (Priority: P1)
Clear runbooks cover deployment, rollback, PostgreSQL `pg_dump` backups to S3 + restore verification, and secret rotation, with the backup/restore round-trip actually exercised.
- **Independent Verification**: Running backup and restore against a test database produces matching row counts before backup and after restore.

### User Story 9 - Floci ECR & ECS Compute (Priority: P3 - Stretch Goal)
Optionally push FinSight images to Floci ECR and run `api`, `worker`, and `web` as ECS services (`M6-17`) without blocking Tier A completion.

## Requirements

- **INF-001 (Supply Chain & Image Pinning)**: Generate pinned Python lockfiles (`requirements.lock`, `requirements-api.lock`) via `uv pip compile`, pin all Docker base/service images in `Dockerfile`, `web/Dockerfile`, and `docker-compose.yml` to immutable digests, and add CI `supply-chain` (`pip-audit`, Trivy fs/image failing on fixable `HIGH`/`CRITICAL` CVEs) and `docker-build` jobs.
- **INF-002 (Job Backend Abstraction & RQ Worker)**: Introduce `JOB_BACKEND` (`inline` default | `redis`) in `src/finsight/jobs/`. Default `inline` preserves existing `ThreadPoolExecutor` behavior with zero Redis dependency. When `JOB_BACKEND=redis`, agent runs and evaluation jobs enqueue to RQ queues (`finsight-agent`, `finsight-eval`) processed by a dedicated `worker` service, preserve cancellation and idempotency semantics, and propagate `correlation_id` into Module 5 telemetry.
- **INF-003 (Durable Store Requirement for Redis Jobs)**: When `JOB_BACKEND=redis`, agent-run storage MUST use PostgreSQL (`AGENT_RUN_DATABASE_URL`) rather than process-local memory, failing fast on misconfiguration because API and worker run in separate OS processes.
- **INF-004 (Shared Rate Limiting)**: Implement `RATE_LIMIT_BACKEND` (`memory` or `off` default | `redis`) via `src/finsight/api/rate_limit.py` using module-level FastAPI `Depends` singletons (`B008`-compliant). Keys follow `finsight:rl:{principal_id}:{window}` with 60s TTL; exceeded limits return HTTP `429` with `Retry-After`, `X-RateLimit-Limit`, and `X-RateLimit-Remaining` headers. Existing Module 4 daily PostgreSQL quotas remain intact.
- **INF-005 (Versioned SQL Migrations)**: Implement `src/finsight/migrations/runner.py`, `src/finsight/migrations/sql/0001_baseline.sql`, and `scripts/migrate.py` supporting `up` and `status`, protected by a PostgreSQL advisory lock and recorded in `schema_migrations(version, name, checksum, applied_at)`. `0001_baseline.sql` must be idempotent (`CREATE TABLE IF NOT EXISTS` / `CREATE INDEX IF NOT EXISTS`) covering all existing Module 3/4/5 tables.
- **INF-006 (Observability Collector Profile)**: Add Compose profile `observability` running `otel-collector` (OTLP HTTP `4318`) + `jaeger` configured via `ops/otel-collector.yaml`, receiving spans exported when `OTEL_EXPORTER_OTLP_ENDPOINT` is set.
- **INF-007 (Load Testing)**: Add `k6` scripts under `loadtest/k6/` covering `health`, `retrieval search`, `agent run`, and optional `chat` (requiring Ollama), plus `make loadtest` and `docs/benchmarks/LOAD_TEST_REPORT.md`.
- **INF-008 (Terraform Cloud Infrastructure & Floci Spike)**: Validate Floci capabilities first in `M6-01`. Provision S3 (artifacts + backups buckets), Secrets Manager (`finsight/app`), RDS PostgreSQL (`finsight` DB), and ElastiCache Redis via `infra/terraform/` (`hashicorp/aws ~> 6.0`) using `var.aws_endpoint_url` so switching between Floci and AWS requires variable changes only.
- **INF-009 (Secrets Manager Integration)**: Add `src/finsight/config/secrets.py` (optional `boto3` dependency). When `SECRETS_MANAGER_SECRET_ID` is set, read JSON (`AUTH_JWT_SECRET`, `ENTERPRISE_DATABASE_URL`, `AGENT_RUN_DATABASE_URL`, `OBSERVABILITY_DATABASE_URL`, `REDIS_URL`) using `AWS_ENDPOINT_URL` and populate only unset environment variables prior to settings initialization. Offline local defaults require no AWS SDK calls or network access.
- **INF-010 (Backups & Runbooks)**: Provide `ops/backup/` (`pg_dump` -> S3 upload + restore helper), Makefile targets (`migrate`, `worker`, `infra-up`, `infra-down`, `loadtest`, `backup`, `restore`), and runbooks in `docs/runbooks/` (`deploy.md`, `rollback.md`, `backup-restore.md`, `secret-rotation.md`).
- **INF-011 (Testing, Quality & Security Hygiene)**: Offline unit and security tests must pass without live Redis, PostgreSQL, or Floci (using `fakeredis` / stubs); live tests opt in via env vars (`FINSIGHT_TEST_REDIS_URL`, `FINSIGHT_TEST_DATABASE_URL`). Backend branch coverage remains `>= 75%`, CI Ruff rules remain clean, and zero secrets are committed.

## Success Criteria

- `uv pip compile` lockfiles and pinned Docker digests are checked in, and CI `supply-chain` + `docker-build` workflows validate cleanly.
- `scripts/migrate.py status` and `up` run cleanly against both a fresh database and an already-initialized `finsight` database with zero table drift.
- Enqueueing an agent run with `JOB_BACKEND=redis` completes via the `worker` process, preserves `correlation_id` in Module 5 telemetry, and honors cancellation.
- Hitting the per-minute request threshold triggers HTTP `429` with `Retry-After`, `X-RateLimit-Limit`, and `X-RateLimit-Remaining` headers across `memory` and `redis` backends.
- Sending requests under `--profile observability` renders full API -> retrieval/agent traces in Jaeger UI.
- `k6` load tests run and `docs/benchmarks/LOAD_TEST_REPORT.md` documents `p50`/`p95`/`p99` latency, error rate, environment profile, and bottlenecks.
- `make infra-up` applies Terraform against Floci without manual resource creation, `api`/`worker`/`web` pass health checks under the `cloud` profile (or documented fallback), and a backup-to-S3 + restore round-trip matches table row counts 1:1.
