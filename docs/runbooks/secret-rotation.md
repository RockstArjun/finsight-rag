# Runbook: Secret Rotation

Secrets managed at runtime (`AUTH_JWT_SECRET`, database DSNs, `REDIS_URL`) must never be committed to git.

## 1. Rotating `AUTH_JWT_SECRET` (Secrets Manager / Floci / AWS)
1. Update `TF_VAR_jwt_secret` (or secret version in AWS/Floci Secrets Manager for `finsight/app`):
   ```bash
   export TF_VAR_jwt_secret="<new-32byte-or-longer-random-secret>"
   make infra-up
   ```
2. Restart `api` and `worker` processes so `load_startup_secrets()` loads the updated `finsight/app` secret value:
   ```bash
   docker compose up -d --force-recreate api worker
   ```
3. Note: Existing user JWTs signed with the prior secret immediately become invalid and users re-authenticate via `POST /api/v1/auth/login`. API keys remain valid because they are hashed independently in `api_keys`.

## 2. Rotating Tenant API Keys (Zero Downtime)
Admins rotate tenant API keys via atomic transaction rotation (old key is revoked inside the same transaction as issuing the replacement):
- API: `POST /api/v1/admin/keys/{key_id}/rotate`
- UI: **Workspace Admin -> API Keys -> Rotate**

## 3. Rotating Database / Redis Credentials
1. Update credentials on PostgreSQL/RDS (`TF_VAR_db_password`) or Redis, sync `finsight/app` via `make infra-up`, and recreate `api` and `worker` containers.
2. Verify `/api/v1/health` reports `agent_run_store: "postgres"`, `enterprise_store: "postgres"`, and `observability_store: "postgres"`.
