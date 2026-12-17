# Research: Enterprise Backend

## Decisions

### 1. Zero-extra-dependency cryptography (`hashlib`, `hmac`, `secrets`)

- **Password hashing**: `hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)` with a 16-byte random salt (`pbkdf2_sha256$310000$<salt_b64>$<digest_b64>`), verified via `hmac.compare_digest`.
- **Session tokens**: Compact HMAC-SHA256 JWT (`header.payload.signature`) using stdlib `hmac` + `json` + `base64.urlsafe_b64encode` with `sub`, `org_id`, `role`, `email`, `iat`, `exp`, `jti`, and `AUTH_JWT_SECRET` (minimum 32 chars when `AUTH_ENABLED=true`).
- **API keys**: Format `fs_live_<8-hex-prefix>_<32-urlsafe-chars>`. Only `key_prefix` (for lookup/UI display) and `sha256(raw_key)` (for constant-time comparison) are persisted; raw keys are returned strictly once on creation or rotation.

**Rationale**: Keeps Docker images slim and CI deterministic without C-extension build issues (`bcrypt`/`argon2`/`cryptography`), while using standard NIST-aligned PBKDF2/SHA-256 primitives.

### 2. Shared public SEC corpus + isolated private tenant documents

- Existing 11,712 SEC filing chunks in `finsight_filings_module1_v2` and `bm25_index.module1-v2.json` do not have a `tenant_id` payload field.
- **Public-visibility rule**: In Qdrant and BM25, a chunk is visible to `caller_org_id` if and only if:
  - `(visibility is absent or visibility == "public") AND tenant_id is absent`, **OR**
  - `(visibility == "private" AND tenant_id == caller_org_id)`.
- **Anti-spoofing**: `build_filters` / retrieval entrypoints ignore or strip any client-supplied `tenant_id`, `visibility`, or `document_id` override keys before injecting the server-derived `caller_org_id`.
- **Parent-context expansion**: `expand_parent_context` filters sibling chunks by the exact same tenant visibility predicate so adjacent chunks can never cross tenant boundaries.

**Rationale**: Preserves the validated 11,712-chunk SEC corpus immediately with zero re-ingestion while guaranteeing strict tenant isolation for every private upload.

### 3. Single PostgreSQL database (`finsight`) & idempotent schema migration

- All enterprise tables (`organizations`, `users`, `api_keys`, `documents`, `quota_usage`, `audit_events`) live in the existing `finsight` PostgreSQL database alongside `agent_runs`.
- `PostgresRunRepository` runs an idempotent `ALTER TABLE` migration to add `org_id TEXT` and `user_id TEXT` to `agent_runs` and replace the global `UNIQUE(idempotency_key)` constraint with `UNIQUE(org_id, idempotency_key)` (using `'__local__'` when `AUTH_ENABLED=false`).
- Opt-in live integration tests follow the Module 3 single-DB convention by passing isolated `*_test` table names inside `finsight` and dropping them in teardown.

### 4. Atomic quota enforcement & transactional deletion/retention

- **Quotas**: Single-statement PostgreSQL upsert inside the database transaction:
  ```sql
  INSERT INTO quota_usage (org_id, usage_date, metric, used_count, updated_at)
  VALUES (%s, %s, %s, 1, %s)
  ON CONFLICT (org_id, usage_date, metric) DO UPDATE
    SET used_count = quota_usage.used_count + 1, updated_at = EXCLUDED.updated_at
  WHERE quota_usage.used_count < %s
  RETURNING used_count;
  ```
  If zero rows return, the quota is already at limit and the request fails with HTTP `429` (`audit_events` logs `quota.rejected`). Concurrent threads/requests cannot overshoot the limit.
- **Document deletion**: Inside a single DB transaction, mark the `documents` row `status='deleting'`, remove matching chunks from Qdrant (`delete_by_document_id`) and BM25 (`remove_document`), then delete/finalize the `documents` row and insert the `audit_events` row. If index deletion raises, the DB transaction rolls back (restoring `status='active'` or `'failed'`) so metadata and vectors never silently diverge.
- **Run retention purge**: Deletes terminal `agent_runs` (`status IN ('completed', 'failed', 'cancelled')`) for `org_id` older than `cutoff`, inside the same transaction as the `runs.purged` audit record.

### 5. Non-enumeration & fail-closed configuration

- Cross-tenant resource lookups (`GET /agents/runs/{id}`, `POST /agents/runs/{id}/cancel`, `DELETE /admin/documents/{id}`, `POST /admin/keys/{id}/revoke`, `POST /admin/keys/{id}/rotate`) filter by `WHERE ... AND org_id = %s` and return HTTP `404` when absent — preventing attackers from probing whether an ID belongs to another tenant.
- `AUTH_ENABLED` defaults to `"false"` for local single-developer convenience and offline backward-compatible unit tests, and `"true"` enables strict fail-closed enforcement across all `/api/v1/*` routes (except `/api/v1/health` and `/api/v1/auth/login`). When `AUTH_ENABLED=true`, missing `AUTH_JWT_SECRET` or unreachable PostgreSQL returns `503`, never falling back to a default org.

## Alternatives Considered

- **Separate PostgreSQL schemas or databases per tenant**: Rejected because connection pooling, migrations, and cross-table audit/quota queries are simpler and safer with explicit `org_id` foreign keys and mandatory repository scoping.
- **Third-party auth SaaS (Auth0/Clerk) or Python `python-jose`/`passlib`**: Rejected because `passlib` is unmaintained on Python 3.12+ and external auth violates offline-first local deployment.
