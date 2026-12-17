# Quickstart: Enterprise Backend

## Local mode with auth disabled (existing single-developer flow)

Keep `AUTH_ENABLED=false` (default when unset). Existing endpoints and unit tests operate without sign-in.

## Enterprise multi-tenant mode (`AUTH_ENABLED=true`)

1. Ensure PostgreSQL (`finsight` database) is running.
2. Configure environment variables in `.env`:
   ```bash
   AUTH_ENABLED=true
   AUTH_JWT_SECRET=<at-least-32-random-characters>
   AGENT_RUN_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finsight
   ```
   (For Docker Compose API, set `DOCKER_AUTH_ENABLED=true`, `DOCKER_AUTH_JWT_SECRET`, and `DOCKER_AGENT_RUN_DATABASE_URL=postgresql://postgres:postgres@host.docker.internal:5432/finsight`.)
3. Bootstrap an initial organization and admin user (and optional second org for multi-tenant testing):
   ```bash
   PYTHONPATH=src .venv/bin/python scripts/bootstrap_enterprise.py \
     --org-slug acme --org-name "Acme Capital" \
     --admin-email admin@acme.com --admin-password "<password>"
   ```
4. Start the API and React UI (`make api` / `cd web && npm run dev`, or `docker compose up --build -d api web`), then sign in on the React login view or call `POST /api/v1/auth/login`.

## Running security, RBAC, and integration tests

```bash
# Offline security, RBAC, quota, and audit suite (no Docker or Postgres required)
PYTHONPATH=src .venv/bin/python -m pytest -q tests/security tests/unit/test_enterprise_security.py tests/unit/test_enterprise_postgres_store.py

# Opt-in live PostgreSQL integration tests (isolated in *_test tables inside `finsight`)
FINSIGHT_TEST_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finsight \
  PYTHONPATH=src .venv/bin/python -m pytest -q tests/integration/test_enterprise_postgres.py
```
