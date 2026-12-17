# Data Model: Enterprise Backend

## PostgreSQL Schema (Single DB: `finsight`)

### `organizations`
- `org_id` `UUID PRIMARY KEY`
- `slug` `TEXT NOT NULL UNIQUE`
- `name` `TEXT NOT NULL`
- `is_active` `BOOLEAN NOT NULL DEFAULT TRUE`
- `daily_retrieval_limit` `INTEGER NOT NULL DEFAULT 500`
- `daily_chat_limit` `INTEGER NOT NULL DEFAULT 100`
- `daily_agent_run_limit` `INTEGER NOT NULL DEFAULT 50`
- `agent_run_retention_days` `INTEGER NOT NULL DEFAULT 30`
- `created_at` `TIMESTAMPTZ NOT NULL`
- `updated_at` `TIMESTAMPTZ NOT NULL`

### `users`
- `user_id` `UUID PRIMARY KEY`
- `org_id` `UUID NOT NULL REFERENCES organizations(org_id)`
- `email` `TEXT NOT NULL UNIQUE` (stored lowercase)
- `password_hash` `TEXT NOT NULL` (`pbkdf2_sha256$<iters>$<salt>$<digest>`)
- `role` `TEXT NOT NULL CHECK (role IN ('viewer', 'analyst', 'admin'))`
- `is_active` `BOOLEAN NOT NULL DEFAULT TRUE`
- `created_at` `TIMESTAMPTZ NOT NULL`
- `updated_at` `TIMESTAMPTZ NOT NULL`

### `api_keys`
- `key_id` `UUID PRIMARY KEY`
- `org_id` `UUID NOT NULL REFERENCES organizations(org_id)`
- `created_by_user_id` `UUID REFERENCES users(user_id)`
- `name` `TEXT NOT NULL`
- `key_prefix` `TEXT NOT NULL UNIQUE` (8-char identifier displayed in UI/audit)
- `key_hash` `TEXT NOT NULL UNIQUE` (hex SHA-256 of raw key)
- `role` `TEXT NOT NULL CHECK (role IN ('viewer', 'analyst', 'admin'))`
- `expires_at` `TIMESTAMPTZ`
- `revoked_at` `TIMESTAMPTZ`
- `last_used_at` `TIMESTAMPTZ`
- `created_at` `TIMESTAMPTZ NOT NULL`

### `documents`
- `document_id` `UUID PRIMARY KEY`
- `org_id` `UUID NOT NULL REFERENCES organizations(org_id)`
- `uploaded_by_user_id` `UUID REFERENCES users(user_id)`
- `title` `TEXT NOT NULL`
- `filename` `TEXT NOT NULL`
- `ticker` `TEXT`
- `doc_type` `TEXT NOT NULL DEFAULT 'PRIVATE'`
- `checksum` `TEXT NOT NULL`
- `chunk_count` `INTEGER NOT NULL DEFAULT 0`
- `status` `TEXT NOT NULL CHECK (status IN ('active', 'deleting', 'deleted', 'failed'))`
- `created_at` `TIMESTAMPTZ NOT NULL`
- `updated_at` `TIMESTAMPTZ NOT NULL`
- Index: `(org_id, created_at DESC)`

### `quota_usage`
- `org_id` `UUID NOT NULL REFERENCES organizations(org_id)`
- `usage_date` `DATE NOT NULL` (UTC date)
- `metric` `TEXT NOT NULL CHECK (metric IN ('retrieval', 'chat', 'agent_run'))`
- `used_count` `INTEGER NOT NULL DEFAULT 0`
- `updated_at` `TIMESTAMPTZ NOT NULL`
- `PRIMARY KEY (org_id, usage_date, metric)`

### `audit_events`
- `event_id` `UUID PRIMARY KEY`
- `org_id` `UUID REFERENCES organizations(org_id)` (nullable only for unknown-email failed login)
- `actor_type` `TEXT NOT NULL CHECK (actor_type IN ('user', 'api_key', 'anonymous', 'system'))`
- `actor_id` `TEXT NOT NULL`
- `action` `TEXT NOT NULL` (e.g., `auth.login`, `auth.denied`, `rbac.denied`, `quota.rejected`, `key.created`, `key.rotated`, `key.revoked`, `document.uploaded`, `document.deleted`, `retrieval.search`, `gateway.chat`, `agent.run.created`, `agent.run.cancelled`, `runs.purged`)
- `resource_type` `TEXT NOT NULL`
- `resource_id` `TEXT`
- `outcome` `TEXT NOT NULL CHECK (outcome IN ('allowed', 'denied', 'failed'))`
- `metadata` `JSONB NOT NULL DEFAULT '{}'::jsonb` (strictly sanitized — no secrets/prompts/document text)
- `created_at` `TIMESTAMPTZ NOT NULL`
- Index: `(org_id, created_at DESC)`

### `agent_runs` (Updated from Module 3)
- Adds: `org_id TEXT NOT NULL DEFAULT '__local__'`, `user_id TEXT`
- Replaces global `UNIQUE(idempotency_key)` with `UNIQUE(org_id, idempotency_key)`
- Index: `(org_id, created_at DESC)`

## Qdrant & BM25 Payload Extensions

Private chunks ingested via `/api/v1/admin/documents` carry:
- `visibility`: `"private"`
- `tenant_id`: `<org_id>` (UUID string)
- `document_id`: `<document_id>` (UUID string)

Existing public SEC filing chunks lack `tenant_id` (treated as `visibility="public"`).

## RBAC Permission Matrix

| Capability / Endpoint Group | Anonymous (`AUTH_ENABLED=true`) | `viewer` | `analyst` | `admin` |
|---|---|---|---|---|
| `GET /health`, `POST /auth/login` | Allowed | Allowed | Allowed | Allowed |
| `GET /auth/me` | `401` | Allowed | Allowed | Allowed |
| `POST /retrieval/search`, `GET /admin/documents` (list org docs) | `401` | Allowed | Allowed | Allowed |
| `GET /evaluation/status`, `report`, `queries`, `candidates`, `run` (status) | `401` | Allowed | Allowed | Allowed |
| `GET /gateway/providers`, `GET /agents/runs/{id}` | `401` | Allowed | Allowed | Allowed |
| `POST /gateway/chat/stream` | `401` | `403` | Allowed | Allowed |
| `POST /agents/runs`, `POST /agents/runs/{id}/cancel` | `401` | `403` | Allowed | Allowed |
| `PUT /evaluation/queries/{id}/judgments`, `POST /evaluation/run` | `401` | `403` | Allowed | Allowed |
| `POST /admin/documents` (upload private doc) | `401` | `403` | Allowed | Allowed |
| `DELETE /admin/documents/{id}` | `401` | `403` | `403` | Allowed |
| `GET/POST /admin/keys`, `POST /admin/keys/{id}/rotate`, `revoke` | `401` | `403` | `403` | Allowed |
| `GET/PUT /admin/quotas`, `POST /admin/runs/purge`, `GET /admin/audit` | `401` | `403` | `403` | Allowed |
