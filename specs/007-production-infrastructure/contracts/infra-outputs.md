# Contract: Terraform Variables & Outputs (`infra/terraform/`)

**Feature Branch**: `codex/module-6-production-infrastructure`  
**Created**: 2026-12-18  

## 1. Provider & Input Variables

- **Provider**: `hashicorp/aws ~> 6.0`
- **Floci portability rule**: All AWS service endpoints (`s3`, `secretsmanager`, `rds`, `elasticache`, plus `ecr`/`ecs` if Tier B is enabled) read from a single variable so switching from Floci to real AWS requires changing variables only:

| Variable | Type | Floci Default (`envs/floci.tfvars`) | Description |
|---|---|---|---|
| `aws_region` | `string` | `"us-east-1"` | Target AWS region. |
| `aws_endpoint_url` | `string` | `"http://localhost:4566"` | Custom AWS API endpoint; set empty/null for real AWS. |
| `environment` | `string` | `"floci"` | Resource naming/tagging prefix (`dev`, `floci`, `prod`). |
| `db_name` | `string` | `"finsight"` | Single PostgreSQL database name. |
| `db_username` | `string` | `"postgres"` | Master database username. |
| `db_password` | `string` | sensitive runtime variable (never committed) | Supplied via `TF_VAR_db_password` or local secret generation. |
| `jwt_secret` | `string` | sensitive runtime variable (never committed) | Stored in `finsight/app` Secrets Manager secret. |

## 2. Terraform Outputs

| Output Name | Consumed By | Notes |
|---|---|---|
| `aws_endpoint_url` | `AWS_ENDPOINT_URL` | Empty string on real AWS; `http://localhost:4566` or `http://host.docker.internal:4566` for Compose -> Floci. |
| `secrets_manager_secret_id` | `SECRETS_MANAGER_SECRET_ID` | Secret ID/name (`finsight/app`). |
| `secrets_manager_secret_arn` | IAM / audit reference | ARN of `finsight/app`. |
| `artifacts_bucket_name` | `S3_ARTIFACTS_BUCKET` | Bucket for filings, BM25 snapshots, and evaluation artifacts. |
| `backups_bucket_name` | `S3_BACKUPS_BUCKET`, `ops/backup/` | Bucket for PostgreSQL `pg_dump` backups. |
| `rds_endpoint` | DB connectivity / diagnostics | Host:port reported by Floci/AWS RDS (`aws_db_instance`). |
| `database_url` *(sensitive)* | `AGENT_RUN_DATABASE_URL`, `ENTERPRISE_DATABASE_URL`, `OBSERVABILITY_DATABASE_URL` | Single `finsight` PostgreSQL connection URI. |
| `elasticache_endpoint` | Diagnostics | Redis host:port reported by ElastiCache. |
| `redis_url` *(sensitive)* | `REDIS_URL` | Redis DSN for RQ worker and shared rate limiter. |
