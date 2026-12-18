# Research & Architecture Notes: Production Infrastructure (Module 6)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  
**Status**: Draft – Awaiting Implementation Approval  

## 1. Local Cloud Emulation with Floci (`http://localhost:4566`)

**Floci** (`floci.io`) is an open-source (MIT-licensed), lightweight local AWS emulator built with Quarkus/GraalVM that speaks AWS wire protocols on `http://localhost:4566` without requiring an AWS account, login, or credentials. Unlike shallow mocks, Floci exposes control-plane APIs alongside real Docker-backed containers for stateful data services.

Services targeted for Module 6:
- **S3 (`aws_s3_bucket`)**: Core emulated object store for filing/evaluation artifacts and PostgreSQL `pg_dump` backups.
- **Secrets Manager (`aws_secretsmanager_secret` / `_version`)**: Tracks `finsight/app` secret JSON (`AUTH_JWT_SECRET`, database URLs, `REDIS_URL`).
- **RDS PostgreSQL (`aws_db_instance`)**: Provisions a real PostgreSQL container running the single `finsight` database.
- **ElastiCache Redis (`aws_elasticache_cluster`)**: Provisions a real Redis/Valkey container supporting native RESP TCP connections.
- **ECR + ECS (`aws_ecr_repository`, `aws_ecs_*`)**: Deferred to Tier B stretch (`M6-17`); must not block Tier A delivery.

### Verification Status & M6-01 Spike Requirement

> **Explicit Uncertainty**: Service coverage and behavior details above come from public documentation and web search, **not yet from local execution**. Actual Terraform provider compatibility, startup latency, and container networking with Floci are **unverified** prior to implementation.

Therefore, task **M6-01** is a dedicated Floci verification spike executed before writing the full Terraform modules (`M6-11`). Results will be recorded directly in this file.

### Primary Technical Risk & Documented Fallback

- **Risk**: Docker networking between Floci-spawned RDS/ElastiCache containers and FinSight's Docker Compose services (`api`, `worker`, `backup`) may encounter bridge/host DNS or port-mapping mismatches (e.g., Terraform outputting `localhost:<port>` vs. containers needing `host.docker.internal:<port>` or a shared Docker network).
- **Fallback Plan**: If Floci's RDS or ElastiCache container lifecycle or Compose-to-Floci container networking proves unstable during `M6-01`, Terraform will continue managing **S3** and **Secrets Manager** inside Floci while PostgreSQL and Redis run as pinned services in `docker-compose.yml` under the `cloud` profile, with Floci endpoints and findings explicitly documented.

## 2. Alternatives Considered

| Decision Area | Chosen Option | Alternatives Considered | Rationale |
|---|---|---|---|
| **Local Cloud Emulator** | **Floci** | LocalStack, Real AWS | MIT-licensed, zero account/cost, fast startup, real Postgres/Redis containers for RDS/ElastiCache learning goals; Terraform targets real AWS by changing `var.aws_endpoint_url`. |
| **Compute Placement** | **Tier A (Compose app + Floci stateful services)**, Tier B (`ECR`/`ECS`) stretch | ECS required from day 1 | Avoids blocking backend/ops hardening on Floci ECS fidelity while still practicing real Terraform for RDS/ElastiCache/S3/Secrets Manager. |
| **Job Queue & Worker** | **Redis + RQ** | `arq`, Celery, AWS SQS | Synchronous `rq` matches FinSight's synchronous `psycopg` and retrieval/runtime code without rewriting DB stores to async (`arq`) or adding heavy broker machinery (Celery). SQS (`S3 -> SQS -> worker`) remains a clean future option if ingestion scales asynchronously in cloud deployments. |
| **Rate Limiting Store** | **Redis fixed-window (`INCR` + `EXPIRE`)** | In-memory dict only, Kong/Nginx rate limit | Shares per-principal per-minute limits across multiple API workers/containers while preserving existing Module 4 Postgres daily org quotas and remaining zero-dependency (`memory`/`off`) by default. |
| **Schema Migrations** | **Small versioned SQL runner (`schema_migrations` + advisory lock)** | Alembic, inline `CREATE TABLE IF NOT EXISTS` | Minimal dependency footprint, plain reviewable SQL matching existing Postgres stores, safe concurrent startup via Postgres advisory lock, zero ORM rewrite needed. |
| **Trace Visualization** | **OTel Collector + Jaeger** | Grafana Tempo, Prometheus-only | Directly ingests Module 5's existing `OTEL_EXPORTER_OTLP_ENDPOINT` OTLP HTTP payloads and gives an immediate per-trace waterfall UI (`16686`) with minimal Compose overhead. |
| **Load Testing** | **k6** | Locust, wrk/hey | Single static binary / official container image, readable JS scenarios with thresholds and built-in `p50`/`p95`/`p99` JSON/console summaries across REST and SSE/polling flows. |
| **Lockfiles & Security Scanning** | **`uv pip compile` + `pip-audit` + Trivy** | Unpinned `requirements.txt` only | Reproducible installs, deterministic Docker image layers, and automated CVE gating in CI on both Python dependencies and built OS/app images. |

## 3. M6-01 Spike Findings Log *(Verified 2026-12-18)*

- **Floci container/runtime version tested**: `floci/floci:latest` (`sha256:a1e100040c3930a17ac3cf475a26688bd9c11b87ddfed37a3064259312338687`), AWS Local Emulator `2.7.0` (Quarkus `4.0.1`), tested with `hashicorp/terraform:1.9` (`hashicorp/aws v6.75.0`).
- **`aws_s3_bucket`**: Verified. `finsight-floci-spike` created and destroyed in `<1s` with `s3_use_path_style = true`.
- **`aws_secretsmanager_secret` & `_version`**: Verified. Secret and JSON payload created and destroyed in `<1s`.
- **`aws_db_instance` (PostgreSQL `16.4`)**: Verified on data plane. Floci spawned a real PostgreSQL `16.4` container (`floci-aws-rds-...`) and exposed a TCP proxy on `7001` on Floci's own container (`rds_endpoint = 172.17.0.2:7001`). `psql postgresql://postgres:postgres@172.17.0.2:7001/finsight -c "SELECT current_database(), version();"` succeeded (`finsight` DB, PostgreSQL 16.4).
- **`aws_elasticache_cluster` (Redis/Valkey)**: Verified on data plane. Floci spawned a real Valkey/Redis container (`floci-aws-valkey-...`) and exposed a TCP proxy on port `6379` on Floci's own container (`redis_nodes[0].address = "localhost"`, `port = 6379`). `redis-cli -h 172.17.0.2 -p 6379 PING` returned `PONG`.
- **Container networking finding**: Containers on Docker's default `bridge` network reached Floci's proxied RDS (`172.17.0.2:7001`) and ElastiCache (`172.17.0.2:6379`), while containers on `finsight-rag_default` (Compose network) could not route to the isolated `172.17.0.2` bridge IP directly. Fix for Phase 6b: run `floci` inside the Compose network (`cloud` profile, publishing `4566`, `7001`, and `6380:6379`) so `api`, `worker`, and `backup` connect via Compose service/host endpoints (`floci` / `host.docker.internal`) without IP routing mismatches.
- **`aws_ecr_repository` / `aws_ecs_cluster` probe**: Control plane succeeded (`registry:2` container spun up on `000000000000.dkr.ecr.us-east-1.localhost:4566/...`, ECS cluster ARN created). Tier B ECS task/service execution remains optional stretch (`M6-17`).
