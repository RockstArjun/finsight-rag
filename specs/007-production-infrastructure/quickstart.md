# Quickstart: Production Infrastructure Profiles (Module 6)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  

> These workflows document the target Module 6 operational entry points to be wired during Phase 6a and Phase 6b implementation.

## 1. Local Default (Zero Extra Dependencies)

Existing behavior remains unchanged by default (`JOB_BACKEND=inline`, `RATE_LIMIT_BACKEND=memory` or disabled, `SECRETS_MANAGER_SECRET_ID=""`, `OTEL_EXPORTER_OTLP_ENDPOINT=""`):

```bash
docker compose up -d
# API: http://localhost:8001/api/v1/health
# UI:  http://localhost:5174
```

## 2. Observability Profile (OTel Collector + Jaeger)

Inspect Module 5 distributed traces live in Jaeger (`http://localhost:16686`):

```bash
OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318/v1/traces \
  docker compose --profile observability up -d

# Trigger requests in http://localhost:5174 or via API, then open:
# http://localhost:16686
```

## 3. Floci + Terraform Cloud-Shaped Profile (Phase 6b)

```bash
# 1. Start Floci local AWS emulator (http://localhost:4566)
floci start

# 2. Provision S3, Secrets Manager, RDS Postgres, and ElastiCache Redis
make infra-up

# 3. Inspect / export Terraform outputs for app & Compose env
terraform -chdir=infra/terraform output

# 4. Run PostgreSQL schema migrations against provisioned RDS
make migrate

# 5. Start FinSight stack + Redis worker under the cloud profile
docker compose --profile cloud up -d
```

## 4. Schema Migrations & Worker CLI

```bash
# Inspect migration status
python scripts/migrate.py status

# Apply pending migrations
make migrate

# Run dedicated RQ worker locally (when JOB_BACKEND=redis)
make worker
```

## 5. Load Testing (`k6`)

```bash
# Run k6 load tests against running FinSight API
make loadtest
```

See `docs/benchmarks/LOAD_TEST_REPORT.md` for baseline measurements and bottlenecks.
