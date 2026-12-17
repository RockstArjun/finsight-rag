# Tasks: Enterprise Backend

**Input**: Design documents from `/specs/005-enterprise-backend/`  
**Prerequisites**: `spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/enterprise-api.md`, `quickstart.md`

## Phase 1: Foundation & Cryptographic Primitives

- [x] **M4-01** Create `src/finsight/enterprise/models.py` defining `Role`, `Organization`, `User`, `ApiKey`, `PrivateDocument`, `QuotaStatus`, `AuditEvent`, `Principal`, and `EnterpriseStoreError`.
- [x] **M4-02** Create `src/finsight/enterprise/security.py` with PBKDF2-HMAC-SHA256 password hash/verify, `fs_live_<prefix>_<secret>` API key generator & SHA-256 digest, HS256 JWT sign/verify, RBAC permission matrix (`ROLE_PERMISSIONS`), and `sanitize_audit_metadata`.
- [x] **M4-03** Create `src/finsight/enterprise/repository.py` defining the `EnterpriseRepository` protocol and an offline thread-safe `InMemoryEnterpriseRepository` (matching atomic quota & org-scoping semantics for unit/security tests).

## Phase 2: PostgreSQL Persistence & Migration (`finsight` DB)

- [x] **M4-04** Create `src/finsight/enterprise/postgres_store.py` implementing `PostgresEnterpriseRepository` (`organizations`, `users`, `api_keys`, `documents`, `quota_usage`, `audit_events`) with `table_prefix`/`table_names` isolation support for live tests, atomic quota upsert (`WHERE used_count < limit`), transactional document delete & retention purge, and `OperationalError` -> `EnterpriseStoreError` fail-closed mapping.
- [x] **M4-05** Extend `src/finsight/runtime/engine.py` and `src/finsight/runtime/postgres_store.py` so `AgentRun` and `agent_runs` include `org_id` and `user_id`, migrate existing `agent_runs` tables idempotently, enforce `(org_id, idempotency_key)` uniqueness, enforce `org_id` filtering on `get()`/`cancel()`, and support `purge_expired(org_id, cutoff)`.

## Phase 3: Authentication, RBAC & Enterprise Service (US1, US2, US4, US5)

- [x] **M4-06** Create `src/finsight/enterprise/service.py` orchestrating login, principal resolution (JWT + API key with immediate revocation/expiry/active checks), key create/rotate/revoke, private document upload/list/delete, quota checks, retention purge, and sanitized audit recording.
- [x] **M4-07** Create `src/finsight/api/auth.py` with FastAPI dependencies (`get_current_principal`, `require_permission`, `AUTH_ENABLED` fail-closed checks, and local-mode stub principal only when `AUTH_ENABLED=false`).
- [x] **M4-08** Add Pydantic schemas in `src/finsight/api/schemas.py` and wire `/auth/login`, `/auth/me`, `/admin/keys*`, `/admin/documents*`, `/admin/quotas`, `/admin/runs/purge`, `/admin/audit`, and `/health` (`auth_enabled`, `enterprise_store`) in `src/finsight/api/routes.py` and `src/finsight/api/main.py` (`401`/`403`/`429`/`503` handlers).

## Phase 4: Multi-Tenant Retrieval, Citations & Agent Runtime Isolation (US3)

- [x] **M4-09** Update `src/finsight/retrieval/filters.py` to strip/reject client-supplied `tenant_id`/`visibility` spoofing and implement `visibility_matches(metadata, tenant_id)`.
- [x] **M4-10** Update `src/finsight/indexing/vectorstore.py` (`similarity_search`, `expand_parent_context`, `upsert_private_chunks`, `delete_by_document_id`) and `src/finsight/indexing/bm25_index.py` (tenant visibility filter in `search`, thread-safe `add_documents`/`remove_document`) so shared `public` SEC chunks remain visible while `private` chunks are strictly isolated to their owning `org_id`.
- [x] **M4-11** Wire tenant scoping, RBAC permissions, quota consumption, and audit logging across existing routes in `src/finsight/api/routes.py` and `src/finsight/api/services.py` (retrieval, evaluation, AI gateway, agent runs, private document ingestion/deletion).
- [x] **M4-12** Add `scripts/bootstrap_enterprise.py` and update `.env.example`, `docker-compose.yml`, and `tests/unit/conftest.py` (`AUTH_ENABLED=false` unit isolation).

## Phase 5: React Workbench Auth & Workspace Admin UI (US1, US5)

- [x] **M4-13** Update `web/src/shared/api/types.ts` and `web/src/shared/api/client.ts` to store session tokens, attach `Authorization: Bearer` headers, handle `401` sign-out, and expose auth + admin API client functions.
- [x] **M4-14** Create `web/src/features/auth/LoginPage.tsx` and update `web/src/app/App.tsx` and `web/src/shared/components/AppShell.tsx` to enforce login when `health.auth_enabled` is true, display active org + role, and show the **Workspace admin** tab to `admin` principals.
- [x] **M4-15** Create `web/src/features/admin/AdminPage.tsx` for managing API keys (create/rotate/revoke with one-time raw key copy), private documents (upload/delete), daily quota limits & usage, agent-run retention purge, and the sanitized audit log.

## Phase 6: Security, RBAC, Integration & UI Verification

- [x] **M4-16** Add `tests/security/test_tenant_isolation.py` proving cross-tenant denial across retrieval (dense/sparse/hybrid/reranked/parent-context), citations, private document read/delete, agent runs (create/idempotency/get/cancel), API keys, and audit logs.
- [x] **M4-17** Add `tests/security/test_rbac_matrix.py` testing every protected endpoint across anonymous, `viewer`, `analyst`, and `admin` principals.
- [x] **M4-18** Add `tests/security/test_quotas_and_keys.py` and `tests/security/test_audit_redaction.py` covering concurrent quota races, immediate key revocation/rotation, transactional rollback on document deletion failure, retention purge, and zero secret/prompt leakage in audit logs.
- [x] **M4-19** Add `tests/unit/test_enterprise_security.py`, `tests/unit/test_enterprise_postgres_store.py`, `tests/integration/test_enterprise_postgres.py`, and frontend tests (`LoginPage.test.tsx`, `AdminPage.test.tsx`).
- [x] **M4-20** Document Module 4 in `docs/modules/MODULE_4_ENTERPRISE_BACKEND.md`, update `docs/CURRENT_STATE.md` and `README.md`, and run all CI backend, security, PostgreSQL integration, and frontend checks.
