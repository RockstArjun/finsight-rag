# Enterprise Security, Auth & Multi-Tenancy Guide

**Status:** Implemented and merged on `main`.  
**Spec Kit Artifacts:** [spec.md](../../specs/005-enterprise-backend/spec.md), [plan.md](../../specs/005-enterprise-backend/plan.md), [data-model.md](../../specs/005-enterprise-backend/data-model.md), [contracts/enterprise-api.md](../../specs/005-enterprise-backend/contracts/enterprise-api.md), [tasks.md](../../specs/005-enterprise-backend/tasks.md)

## 1. Architecture Summary

The Enterprise Backend layer introduces multi-tenant identity, authorization, governance, and data isolation across the FastAPI API, retrieval pipeline, agent runtime, and React workbench while keeping local development mode (`AUTH_ENABLED=false`) frictionless:

- **Domain & Security (`src/finsight/enterprise/`)**:
  - `models.py`: Typed entities (`Organization`, `User`, `ApiKey`, `PrivateDocument`, `QuotaStatus`, `AuditEvent`, `Principal`) and fail-closed errors (`EnterpriseStoreError`, `AuthenticationError`, `AuthorizationError`, `QuotaExceededError`).
  - `security.py`: PBKDF2-HMAC-SHA256 (310,000 iterations) password hashing/verification, `fs_live_<prefix>_<secret>` API key generation and SHA-256 digesting, stdlib HMAC-SHA256 JWT issue/verify (>=32-char secret requirement), `ROLE_PERMISSIONS`, and `sanitize_audit_metadata`.
  - `repository.py` & `postgres_store.py`: `EnterpriseRepository` protocol, thread-safe `InMemoryEnterpriseRepository` for offline unit/security tests, and `PostgresEnterpriseRepository` backed by the single `finsight` PostgreSQL database (`organizations`, `users`, `api_keys`, `documents`, `quota_usage`, `audit_events`).
  - `service.py`: `EnterpriseService` coordinating login, JWT/API-key authentication (including active, revoked, and expiration checks), RBAC authorization, quota enforcement, private document ownership, and audit recording.
  - `chunking.py`: Lightweight paragraph-aware chunker (`chunk_private_document`) tagging every uploaded chunk with deterministic UUIDv5 IDs and server-controlled `visibility="private"`, `tenant_id`, and `document_id` metadata.
- **API Auth & Fail-Closed Handling (`src/finsight/api/`)**:
  - `auth.py`: `get_current_principal`, `require_permission`, and `get_enterprise_service`. When `AUTH_ENABLED=true`, unconfigured secrets/DSNs or unreachable PostgreSQL return `503` (never silently falling back to memory or anonymous access).
  - `routes.py` & `main.py`: Added `/api/v1/auth/login`, `/api/v1/auth/me`, `/api/v1/admin/keys*`, `/api/v1/admin/documents*`, `/api/v1/admin/quotas`, `/api/v1/admin/runs/purge`, `/api/v1/admin/audit`, extended `/api/v1/health` with `auth_enabled` and `enterprise_store`, and mapped domain errors cleanly to `401`, `403`, `404`, `429`, and `503`.
- **Tenant Isolation (`src/finsight/retrieval/`, `indexing/`, `runtime/`)**:
  - Shared public SEC filings (`finsight_filings_module1_v2`, 11,712 chunks with empty `tenant_id`) remain readable across authenticated organizations, while tenant-uploaded documents (`visibility="private"`, `tenant_id=<org_id>`) are isolated in Qdrant (`_build_tenant_filter` with `IsEmptyCondition`), BM25 (`RLock` + `visibility_matches` + live add/remove), `expand_parent_context`, and `HybridRetriever`.
  - Client-supplied reserved filter keys (`tenant_id`, `visibility`, `document_id`, `org_id`) are stripped by `strip_reserved_filters` so callers cannot forge cross-tenant filters.
  - `AgentRunStore` and `PostgresRunRepository` idempotently migrate existing `agent_runs` tables to add `org_id` and `user_id`, enforce `(org_id, idempotency_key)` uniqueness, return `404` on cross-tenant `get`/`cancel`, and support org-scoped `purge_expired`.
- **React Workbench UI (`web/src/`)**:
  - Added `LoginPage`, `AdminPage` (Private Documents, API Keys with one-time copyable key banner, Quotas & Retention purge, and Audit Log), `authStorage.ts`, bearer token injection + `401` sign-out in `client.ts`, and workspace identity/sign-out controls in `AppShell.tsx`.

## 2. RBAC Permission Matrix

| Capability | `viewer` | `analyst` | `admin` |
| --- | :---: | :---: | :---: |
| Retrieval search, eval read, provider list, agent run read, private doc list | Yes | Yes | Yes |
| AI research chat, agent run create/cancel, eval judgments/run, private doc upload | No | Yes | Yes |
| Private doc delete, API key create/rotate/revoke, quota & retention updates, run purge, audit log | No | No | Yes |

## 3. Enabling Auth & Bootstrapping a Tenant

1. Configure `.env` (or Docker Compose environment):
   - `AUTH_ENABLED=true`
   - `AUTH_JWT_SECRET=<at-least-32-character-random-secret>`
   - `ENTERPRISE_DATABASE_URL=postgresql://postgres:postgres@localhost:5432/finsight` (or `host.docker.internal` for Compose)
2. Bootstrap the initial organization, admin/analyst/viewer users, and optional API key:
   ```bash
   PYTHONPATH=src .venv/bin/python scripts/bootstrap_enterprise.py \
     --org-slug acme --org-name "Acme Capital" \
     --admin-email admin@acme.com --admin-password "..." \
     --create-api-key ci-runner
   ```
3. Opt-in integration tests stay inside the single `finsight` PostgreSQL database using `m4_test_*` prefixed tables and `agent_runs_test`, dropping all test tables during teardown.

## 4. Verification Recorded

- **Backend unit & security suite (`tests/unit` + `tests/security`)**: **185 passed**, **84.37%** branch-aware coverage (75.0% gate; `models.py` 98%, `security.py` 94%, `chunking.py` 93%, `postgres_store.py` 87%, `repository.py` 85%, `service.py` 80%, `auth.py` 80%, `main.py` 100%, `schemas.py` 100%, `runtime/engine.py` 97%, `runtime/postgres_store.py` 99%).
- **Backend lint (`ruff check` + `--select PYI`)**: passed cleanly across `api`, `enterprise`, `evaluation`, `llm`, `runtime`, `tools`, `tests/unit`, `tests/security`, `tests/integration/test_enterprise_postgres.py`, `scripts/run_eval.py`, and `scripts/bootstrap_enterprise.py`.
- **Live PostgreSQL integration (`tests/integration/test_agent_run_postgres.py` + `tests/integration/test_enterprise_postgres.py` against local `finsight`)**: **3 passed** with zero leftover test tables (`agent_runs` only).
- **Frontend (`web/`)**: `format:check` passed; `test:coverage` **9 files / 26 tests passed** (**85.23%** lines, **82.79%** statements, **74.3%** branches, **71.35%** functions); `typecheck`, `lint` (0 errors), and `build` passed.
