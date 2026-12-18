# Runbook: Deploy FinSight

## Pre-Deploy Checklist
1. Confirm CI `backend`, `frontend`, `supply-chain`, and `docker-build` jobs are green on the target commit.
2. Confirm PostgreSQL schema compatibility:
   ```bash
   python scripts/migrate.py status
   ```
3. Verify secrets are provisioned (AWS Secrets Manager `finsight/app`, or Floci via `make infra-up`).

## Standard Local / Single-Node Docker Compose Deploy
1. Build and start core services (`qdrant`, `api`, `web`):
   ```bash
   docker compose up --build -d
   ```
2. Optional profiles:
   - Background worker + Redis (`JOB_BACKEND=redis`, `RATE_LIMIT_BACKEND=redis`):
     ```bash
     docker compose --profile worker up --build -d
     ```
   - Live OpenTelemetry trace viewer (OTel Collector + Jaeger on `http://localhost:16686`):
     ```bash
     OTEL_EXPORTER_OTLP_ENDPOINT=http://otel-collector:4318/v1/traces \
       docker compose --profile observability up --build -d
     ```
   - Floci cloud-shaped AWS emulator (`S3`, `Secrets Manager`, `RDS`, `ElastiCache`):
     ```bash
     docker compose --profile cloud up -d floci
     make infra-up
     ```

## Database Migration Step
Always run migrations before routing traffic to a release that expects new schema columns/tables:
```bash
make migrate
```

## Post-Deploy Verification
1. Check `GET /api/v1/health`:
   ```bash
   curl -fsS http://127.0.0.1:8001/api/v1/health
   ```
   Verify `"status": "ok"`, `"qdrant": "connected"`, `"bm25": "loaded"`, `"agent_run_store": "postgres"` (when configured), and `"observability_store": "postgres"`.
2. Confirm the React workbench serves `200`:
   ```bash
   curl -fsS -I http://127.0.0.1:5174 | head -n 1
   ```
3. If `--profile worker` or `--profile cloud` is active, confirm `docker ps` shows `finsight-worker` running cleanly with no crash loops.
