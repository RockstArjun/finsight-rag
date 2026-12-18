# Data Model & State Contracts: Production Infrastructure (Module 6)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  

## 1. PostgreSQL Schema Migration Tracking

Table managed by `src/finsight/migrations/runner.py` inside the single `finsight` database:

| Column | Type | Constraints | Notes |
|---|---|---|---|
| `version` | `TEXT` | `PRIMARY KEY` | Numeric version prefix (e.g., `"0001"`) |
| `name` | `TEXT` | `NOT NULL` | Filename slug (e.g., `"baseline"`) |
| `checksum` | `TEXT` | `NOT NULL` | SHA-256 hex digest of SQL file contents; verifies applied files were not mutated |
| `applied_at` | `TIMESTAMPTZ` | `NOT NULL DEFAULT NOW()` | UTC application timestamp |

- Concurrent `up` runs acquire a session/transaction PostgreSQL advisory lock before inspecting or mutating `schema_migrations`.
- `0001_baseline.sql` declares idempotent DDL (`CREATE TABLE IF NOT EXISTS`) matching all existing tables:
  - Module 3: `agent_runs`
  - Module 4: `organizations`, `users`, `api_keys`, `documents`, `quota_usage`, `audit_events`
  - Module 5: `telemetry_traces`, `telemetry_spans`, `telemetry_alert_rules`

## 2. Redis Data Structures

### 2.1 Rate Limiting Keys
- **Key pattern**: `finsight:rl:{principal_id}:{window}`
  - `principal_id`: authenticated user/key/org subject (`{org_id}:{actor_id}`) or client fallback identifier when auth is disabled.
  - `window`: integer UTC minute bucket (`int(time.time() // 60)`).
- **Value**: integer request counter incremented atomically (`INCR`).
- **TTL**: `60` seconds set on window initialization (`EXPIRE`), ensuring bounded key retention.

### 2.2 Background Job Queues (`RQ`)
- **Queue names**:
  - `finsight-agent`: bounded research and comparison `AgentRun` executions.
  - `finsight-eval`: retrieval evaluation runs.
- **Job payload fields**:
  - `run_id` (`str`): Primary key in `agent_runs` (or evaluation job ID).
  - `org_id` (`str`): Tenant organization ID (`"default"` in local unauthenticated mode).
  - `user_id` (`str`): Initiating actor ID.
  - `correlation_id` (`str`): Propagated HTTP `X-Correlation-ID` so worker execution binds spans and trace outcomes to the originating request inside Module 5 telemetry.
  - Plus serializable request parameters needed to run the task cleanly in the worker process (without passing raw secrets or non-serializable objects).

## 3. Secrets Manager Secret JSON (`finsight/app`)

Stored as a JSON string inside AWS Secrets Manager (`finsight/app`) provisioned by Terraform:

```json
{
  "AUTH_JWT_SECRET": "<generated-or-configured-jwt-signing-secret>",
  "ENTERPRISE_DATABASE_URL": "postgresql://...",
  "AGENT_RUN_DATABASE_URL": "postgresql://...",
  "OBSERVABILITY_DATABASE_URL": "postgresql://...",
  "REDIS_URL": "redis://..."
}
```

- Loaded optionally on startup by `src/finsight/config/secrets.py` when `SECRETS_MANAGER_SECRET_ID` is non-empty.
- Populates only environment variables that are **not already set** in `os.environ`, allowing explicit local overrides without mutating code.

## 4. Terraform Outputs Consumed by Application Environment

Terraform outputs written by `infra/terraform/outputs.tf` map to FinSight runtime environment variables:

| Terraform Output | Application Env Var / Target |
|---|---|
| `aws_endpoint_url` | `AWS_ENDPOINT_URL` |
| `secrets_manager_secret_id` | `SECRETS_MANAGER_SECRET_ID` |
| `rds_endpoint` / `database_url` | `AGENT_RUN_DATABASE_URL`, `ENTERPRISE_DATABASE_URL`, `OBSERVABILITY_DATABASE_URL` |
| `elasticache_redis_url` | `REDIS_URL` |
| `artifacts_bucket_name` | `S3_ARTIFACTS_BUCKET` |
| `backups_bucket_name` | `S3_BACKUPS_BUCKET` |
