# API Contracts: Enterprise Backend

All endpoints live under `/api/v1`. When `AUTH_ENABLED=true`, every endpoint except `GET /api/v1/health` and `POST /api/v1/auth/login` requires either:
- `Authorization: Bearer <jwt>`
- `X-API-Key: fs_live_<prefix>_<secret>`

## Authentication Endpoints

### `POST /api/v1/auth/login`
- **Request**: `{ "email": "analyst@acme.com", "password": "..." }`
- **Response `200`**:
  ```json
  {
    "access_token": "<jwt>",
    "token_type": "bearer",
    "expires_in": 28800,
    "principal": {
      "user_id": "uuid",
      "org_id": "uuid",
      "org_slug": "acme",
      "org_name": "Acme Capital",
      "role": "analyst",
      "email": "analyst@acme.com",
      "auth_type": "jwt"
    }
  }
  ```
- **Errors**: `401` on invalid credentials or inactive user/org; `503` if auth store is unavailable.

### `GET /api/v1/auth/me`
- **Permission**: Any authenticated principal.
- **Response `200`**: `{ "principal": { ... } }`

## API Key Management (`admin` only)

- `GET /api/v1/admin/keys` -> list keys for `principal.org_id` (returns `key_id`, `name`, `key_prefix`, `role`, `expires_at`, `revoked_at`, `last_used_at`, `created_at` — **never `key_hash` or raw key**).
- `POST /api/v1/admin/keys` -> `{ "name": "ci-pipeline", "role": "analyst", "expires_in_days": 90 }` -> **`201`**: `{ "key": { ... }, "raw_key": "fs_live_..." }` (shown once).
- `POST /api/v1/admin/keys/{key_id}/rotate` -> revokes old key and creates replacement atomically -> **`200`**: `{ "revoked_key_id": "uuid", "key": { ... }, "raw_key": "fs_live_..." }`. (`404` if key is not in caller's org).
- `POST /api/v1/admin/keys/{key_id}/revoke` -> immediate revocation -> **`200`**: `{ "key": { ... } }` (`404` if not in caller's org).

## Private Document Ownership (`viewer` list, `analyst+` upload, `admin` delete)

- `GET /api/v1/admin/documents` -> lists private documents owned by `principal.org_id`.
- `POST /api/v1/admin/documents` -> `{ "title": "Q4 Memo", "filename": "q4_memo.txt", "content": "...", "ticker": "ACME" }` (validated non-empty, bounded size) -> chunks, embeds, indexes into Qdrant & BM25 with `visibility="private"`, `tenant_id=principal.org_id`, `document_id`, and stores ownership record -> **`201`**.
- `DELETE /api/v1/admin/documents/{document_id}` -> transactionally deletes Qdrant points + BM25 chunks + DB record for `principal.org_id` -> **`200`**: `{ "document_id": "uuid", "status": "deleted", "chunks_removed": 4 }` (`404` if not owned by caller's org).

## Quotas & Retention (`admin` only)

- `GET /api/v1/admin/quotas` -> returns org daily limits (`daily_retrieval_limit`, `daily_chat_limit`, `daily_agent_run_limit`, `agent_run_retention_days`) and today's UTC usage counts (`retrieval`, `chat`, `agent_run`).
- `PUT /api/v1/admin/quotas` -> updates limits / `agent_run_retention_days` for `principal.org_id` -> **`200`**.
- `POST /api/v1/admin/runs/purge` -> `{ "older_than_days": 30 }` (optional override; defaults to org's `agent_run_retention_days`) -> deletes expired terminal `agent_runs` strictly for `principal.org_id` -> **`200`**: `{ "purged_count": 12, "cutoff": "..." }`.

## Audit Log (`admin` only)

- `GET /api/v1/admin/audit?limit=50&action=...` -> returns sanitized audit events for `principal.org_id` sorted newest-first.

## Updated Existing Endpoints

- `GET /api/v1/health`: includes `"auth_enabled": true|false` and `"enterprise_store": "postgres"|"memory"|"disabled"|"unavailable: ..."`.
- `POST /api/v1/retrieval/search`: requires `viewer+`; consumes `retrieval` quota; forces server-side tenant scope `(public OR tenant_id == principal.org_id)`.
- `POST /api/v1/gateway/chat/stream`: requires `analyst+`; consumes `chat` quota; forces tenant-scoped retrieval.
- `POST /api/v1/agents/runs`: requires `analyst+`; consumes `agent_run` quota (only when `created=True`); stamps `org_id`/`user_id`; retrieval & citations stay tenant-scoped.
- `GET /api/v1/agents/runs/{run_id}` (`viewer+`) & `POST /api/v1/agents/runs/{run_id}/cancel` (`analyst+`): filtered by `org_id`; returns `404` for runs owned by other organizations.
