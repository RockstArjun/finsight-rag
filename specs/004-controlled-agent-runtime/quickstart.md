# Quickstart: Controlled Agent Runtime

## In-memory mode (zero external DB)

Leave `AGENT_RUN_DATABASE_URL` unset (or empty). Run the API and frontend normally; runs live in process memory for the lifetime of the API process.

## Durable PostgreSQL mode

1. Ensure PostgreSQL is running locally and create a database (for example `createdb finsight`).
2. Set `AGENT_RUN_DATABASE_URL=postgresql://<user>@localhost:5432/finsight` in `.env` (for Docker Compose API reaching host Postgres on macOS, set `DOCKER_AGENT_RUN_DATABASE_URL=postgresql://<user>@host.docker.internal:5432/finsight`).
3. Start the API (`uvicorn finsight.api.main:app --reload --app-dir src` or `docker compose up --build -d`).
4. Verify `/api/v1/health` reports `"agent_run_store": "postgres"`.

## Running tests

```bash
# Offline unit suite (never connects to PostgreSQL)
PYTHONPATH=src pytest -q tests/unit/test_agent_runtime.py tests/unit/test_agent_run_store.py tests/unit/test_postgres_store.py tests/unit/test_agent_services.py tests/unit/test_agent_api.py tests/unit/test_financial_tools.py

# Opt-in live PostgreSQL integration suite (isolated in an agent_runs_test table)
FINSIGHT_TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finsight PYTHONPATH=src pytest -q tests/integration/test_agent_run_postgres.py
```
