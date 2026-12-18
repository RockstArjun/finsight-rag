# Contract: Automatic Starter Account Seeding & Health Signal

## Startup & Environment Contract

- **Env Flags**:
  - `FINSIGHT_ENV`: defaults to `development`. When `production` or `prod`, auto-seeding defaults to disabled unless `FINSIGHT_AUTO_SEED_DEMO_USERS=true` is explicitly set.
  - `FINSIGHT_AUTO_SEED_DEMO_USERS`: optional boolean override (`true`/`1`/`yes`/`on` forces enable; `false`/`0`/`no`/`off` forces disable).
  - `BOOTSTRAP_ORG_SLUG`, `BOOTSTRAP_ORG_NAME`, `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD`, `BOOTSTRAP_ANALYST_EMAIL`, `BOOTSTRAP_ANALYST_PASSWORD`, `BOOTSTRAP_VIEWER_EMAIL`, `BOOTSTRAP_VIEWER_PASSWORD`, `BOOTSTRAP_PARTNER_EMAIL`, `BOOTSTRAP_PARTNER_PASSWORD`: optional overrides for starter credentials.

## Execution Triggers
1. **FastAPI `lifespan` startup**: Calls `bootstrap_enterprise_on_startup()`. If `auto_seed_enabled()` is `True` and a PostgreSQL DSN (`ENTERPRISE_DATABASE_URL` or `AGENT_RUN_DATABASE_URL`) is configured, ensures baseline enterprise tables exist and inserts missing starter organizations/users once. Failures are logged without credentials/DSNs and do not abort server startup.
2. **Lazy service creation (`get_enterprise_service`)**: Ensures starter accounts are seeded once per DSN on first enterprise service resolution if not already seeded during `lifespan`.

## Health Probe Addition (`GET /api/v1/health`)
Response includes:
```json
{
  "demo_accounts_seeded": true
}
```
Never returns passwords, hashes, JWTs, or database URLs.
