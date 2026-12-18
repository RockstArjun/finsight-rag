# Tasks: Production Infrastructure (Module 6)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  

## Pre-Implementation Spike
- [x] **M6-01** **Floci Spike**: Start Floci locally; test minimal Terraform provisioning for `S3`, `Secrets Manager`, `RDS` (Postgres), and `ElastiCache` (Redis) plus a quick `ECR`/`ECS` probe; record verified results, container networking behavior, and any fallback needs in `specs/007-production-infrastructure/research.md`.

## Phase 6a — Platform Hardening
- [x] **M6-02** **Lockfiles & Image Digests**: Generate `requirements.lock` and `requirements-api.lock` via `uv pip compile`, update Dockerfiles/`docker-compose.yml` to pin base and service images by immutable digest, and unify Ruff configuration in `pyproject.toml`.
- [x] **M6-03** **CI Supply Chain & Container Build**: Add `supply-chain` (`pip-audit` + Trivy fs/image scans failing on fixable `HIGH`/`CRITICAL` vulnerabilities) and `docker-build` jobs to `.github/workflows/ci.yml`.
- [x] **M6-04** **Versioned SQL Migrations**: Implement `src/finsight/migrations/` (`runner.py` with advisory lock & checksums, `sql/0001_baseline.sql` matching existing Module 3/4/5 tables) + `scripts/migrate.py` (`up`/`status`) + Makefile `migrate` target + unit tests (fake connection) & opt-in live Postgres test.
- [x] **M6-05** **Job Backend Abstraction & RQ Worker**: Implement `src/finsight/jobs/{queue.py,tasks.py}` supporting `JOB_BACKEND=inline|redis` (`rq` queues `finsight-agent`, `finsight-eval`), add `redis` and `worker` services to `docker-compose.yml`, and add `worker` Makefile target.
- [x] **M6-06** **Wire Agent & Eval Services to Job Backend**: Route evaluation runs and agent runs in `src/finsight/api/services.py` through `JobBackend`, fail fast if `JOB_BACKEND=redis` without `AGENT_RUN_DATABASE_URL`, preserve cancellation/idempotency/`correlation_id` trace propagation, and add offline unit tests using `fakeredis`.
- [x] **M6-07** **Shared Rate Limiter**: Implement `src/finsight/api/rate_limit.py` (`RATE_LIMIT_BACKEND=memory|redis|off`, fixed-window keys `finsight:rl:{principal_id}:{window}` with 60s TTL, module-level FastAPI `Depends` helper), wire routes returning `429` + `Retry-After` / `X-RateLimit-Limit` / `X-RateLimit-Remaining`, and add security/unit tests preserving Module 4 daily quotas.
- [x] **M6-08** **OTel Collector & Jaeger Profile**: Add `ops/otel-collector.yaml` and Compose `observability` profile (`otel-collector` HTTP `4318` + `jaeger`); verify a Module 5 trace flows from FinSight API into Jaeger.
- [x] **M6-09** **Load Testing & Bottleneck Report**: Create `loadtest/k6/` scenarios (health, retrieval search, agent run, optional chat), add `make loadtest`, run load tests, and publish `docs/benchmarks/LOAD_TEST_REPORT.md` with `p50`/`p95`/`p99` latencies, failure rates, machine profile, and bottlenecks.
- [x] **M6-10** **Phase 6a Verification & Docs Checkpoint**: Run backend Ruff, backend `pytest` (`>=75%` branch coverage), opt-in live Postgres/Redis checks, and frontend checks before beginning Phase 6b.

## Phase 6b — Cloud-Shaped Infrastructure via Floci & Terraform
- [x] **M6-11** **Terraform Modules for Floci/AWS**: Create `infra/terraform/` (`versions.tf`, `providers.tf` with `var.aws_endpoint_url`, `variables.tf`, `s3.tf`, `secrets.tf`, `rds.tf`, `elasticache.tf`, `outputs.tf`, `envs/floci.tfvars`) plus `make infra-up` / `make infra-down`.
- [x] **M6-12** **Secrets Manager Startup Loader**: Implement `src/finsight/config/secrets.py` (optional `boto3`; populates unset env vars when `SECRETS_MANAGER_SECRET_ID` is configured) and unit tests using a stubbed client (no AWS required offline).
- [x] **M6-13** **`cloud` Compose Profile**: Add `cloud` profile to `docker-compose.yml` wired to Terraform outputs (`SECRETS_MANAGER_SECRET_ID`, `AWS_ENDPOINT_URL`, RDS/ElastiCache endpoints or documented M6-01 fallback) and verify API, worker, and UI health checks pass.
- [x] **M6-14** **Backup & Restore to S3**: Implement `ops/backup/` (`pg_dump` -> S3 upload and restore workflow) + Makefile `backup` / `restore` targets and exercise an actual backup + restore round-trip verifying matching table row counts.
- [x] **M6-15** **Operational Runbooks**: Write `docs/runbooks/deploy.md`, `rollback.md`, `backup-restore.md`, and `secret-rotation.md`.
- [x] **M6-16** **Module 6 Guide, Status Cleanup & Final Verification**: Write `docs/modules/MODULE_6_PRODUCTION_INFRASTRUCTURE.md`, update `docs/CURRENT_STATE.md` (including fixing stale Module 3 & Module 5 wording from "feature branch" to "merged on `main`"), `README.md`, and `docs/EXECUTION_PLAN.md`; run full backend/frontend/DB/Redis suites and final Docker build verification.

## Stretch Goal (Non-Blocking)
- [ ] **M6-17** **(Stretch — Tier B — Evaluated, Deferred)**: Control-plane ECR (`registry:2`) + ECS cluster creation verified in `M6-01`; Tier B compute deferred intentionally as non-blocking while Tier A Compose + Floci stateful services serve all requirements.
