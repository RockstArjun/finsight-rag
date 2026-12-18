# Runbook: Rollback FinSight

## Triggers
- `GET /api/v1/health` reports `degraded` or container fails healthchecks after deployment.
- Error rate, p95 latency, or fallback rate alerts fire in `/api/v1/observability/summary` or Jaeger (`http://127.0.0.1:16686`).

## Application Rollback Steps
1. Check out the previously known-good git tag or commit:
   ```bash
   git checkout <previous-good-ref>
   ```
2. Rebuild and recreate containers without pruning data volumes (`data/qdrant_storage/` and `huggingface-cache` remain intact):
   ```bash
   docker compose up --build -d
   ```
3. Verify service recovery:
   ```bash
   curl -fsS http://127.0.0.1:8001/api/v1/health
   ```

## Schema & Data Rollback Considerations
- Migrations in `src/finsight/migrations/sql/` are forward-only and verified by SHA-256 checksum in `schema_migrations`.
- Never edit an already-applied `.sql` migration file in place; `MigrationRunner` will raise `MigrationError` on checksum drift.
- If a bad release corrupted data, restore the pre-deploy PostgreSQL snapshot from S3 following [backup-restore.md](backup-restore.md).

## Background Queue Safety During Rollback
- In `JOB_BACKEND=redis` mode, in-flight or queued jobs in `finsight-agent` / `finsight-eval` carry serializable IDs (`run_id`, `job_id`, `correlation_id`).
- If an incompatible payload format was enqueued before rollback, pause the worker (`docker compose stop worker`), flush only the affected RQ queue if needed, and restart the previous worker build.
