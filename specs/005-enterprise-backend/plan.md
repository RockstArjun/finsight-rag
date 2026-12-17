# Implementation Plan: Enterprise Backend

**Branch**: `codex/module-4-enterprise-backend` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/005-enterprise-backend/spec.md`

## Summary

Implement Module 4 as a clean enterprise security, tenancy, quota, document-ownership, and auditability layer inside the FinSight modular monolith:
1. **Authentication & Key Lifecycle**: Email/password login issuing HMAC-SHA256 JWTs (`Authorization: Bearer <token>`) and prefixed revocable/rotatable API keys (`X-API-Key: fs_live_<prefix>_<secret>`) stored strictly as salted PBKDF2-HMAC-SHA256 password hashes and SHA-256 key digests in PostgreSQL (`finsight` DB).
2. **RBAC & Fail-Closed Boundaries**: Dependency-injected FastAPI principal resolver (`Principal`) enforcing the `viewer` / `analyst` / `admin` permission matrix across every endpoint, returning `401` on invalid/missing/revoked credentials, `403` on insufficient role, `404` on cross-tenant resource lookups (no enumeration), `429` on exhausted quotas, and `503` when `AUTH_ENABLED=true` and PostgreSQL is unconfigured/unreachable.
3. **Tenant Isolation**: Shared `public` SEC corpus (`finsight_filings_module1_v2`) stays readable to all authenticated organizations, while private uploaded documents (`visibility="private"`, `tenant_id=<org_id>`) and `agent_runs` (`org_id`, `user_id`, `(org_id, idempotency_key)` uniqueness) are strictly isolated per tenant across Qdrant, BM25, citations, and PostgreSQL.
4. **Transactions, Deletion/Retention & Audit**: Atomic PostgreSQL quota increments, transactional document upload/deletion across PostgreSQL + Qdrant + BM25, per-org `agent_runs` retention purge, and an immutable sanitized `audit_events` log.
5. **Workbench Auth & Admin UI**: Sign-in gate when `AUTH_ENABLED=true`, org/role badge + sign-out in `AppShell`, and an admin-only **Workspace admin** tab for API keys, private documents, daily quota usage, retention purge, and audit logs.

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript / React 19 (frontend)  
**Primary Dependencies**: FastAPI, Pydantic, `psycopg[binary]>=3.2.0` (PostgreSQL), Python stdlib `hashlib` / `hmac` / `secrets` (zero new heavy auth/crypto dependencies), Qdrant + `rank_bm25`, `ProseChunker` / `TableChunker`, Vitest + Testing Library  
**Storage**: Single PostgreSQL database (`finsight`) for `organizations`, `users`, `api_keys`, `documents`, `quota_usage`, `audit_events`, and tenant-scoped `agent_runs`; Qdrant + atomic JSON BM25 snapshot for public + private chunks  
**Testing**: `pytest` + `pytest-cov` with offline fake repositories/indexes (`tests/security/`, `tests/unit/`), opt-in live PostgreSQL integration tests (`tests/integration/`), Vitest (`web/`)  
**Target Platform**: Local development (`make api` / Vite) and Docker Compose (`api` + `web` + `qdrant` + host PostgreSQL)  
**Constraints**:
- Unit & security tests MUST run offline without Docker, Ollama, network, or live PostgreSQL (`tests/unit/conftest.py` keeps unit tests isolated).
- When `AUTH_ENABLED=true`, missing `AUTH_JWT_SECRET` or unreachable `ENTERPRISE_DATABASE_URL` / `AGENT_RUN_DATABASE_URL` MUST fail closed (`503`), never falling back to anonymous/default orgs.
- Audit logs and error responses MUST never contain passwords, raw API keys, JWT secrets, DSNs, raw prompts, or private document text.

## Constitution Check

- **I. Evidence-Grounded Financial Answers**: PASS — private documents reuse `ProseChunker`/`TableChunker`, preserve `document_id`, `ticker`/`source_file`, and `visibility`, and flow through the same deterministic citation formatter.
- **II. Testable Retrieval Quality**: PASS — shared `public` SEC corpus behavior and benchmark evaluations remain intact; tenant scoping adds deterministic unit and security isolation tests across dense, sparse, hybrid, reranked, and parent-context expansion.
- **III. Secure Document Boundaries**: PASS (core focus) — server-derived `org_id` overrides any client-supplied `tenant_id`/`visibility` filters; Qdrant and BM25 enforce `(visibility != 'private' OR tenant_id == org_id)` fail closed; cross-tenant lookups return `404`.
- **IV. Provider and Storage Boundaries**: PASS — enterprise storage lives behind a `EnterpriseRepository` protocol with a PostgreSQL implementation (`PostgresEnterpriseRepository`) and an in-memory fake for offline unit/security tests.
- **V. Observable, Recoverable, Reviewable Workflows**: PASS — structured sanitized `audit_events`, atomic quota counters, transactional deletion/purge, and staged Spec Kit delivery.

## Project Structure

### Documentation (this feature)

```text
specs/005-enterprise-backend/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── enterprise-api.md
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
src/finsight/
├── enterprise/
│   ├── __init__.py
│   ├── models.py          # Organization, User, ApiKey, PrivateDocument, QuotaStatus, AuditEvent, Principal, Role
│   ├── security.py        # PBKDF2 password hashing, SHA-256 API key generation/digest, HS256 JWT sign/verify, RBAC matrix
│   ├── repository.py      # EnterpriseRepository protocol + InMemoryEnterpriseRepository (for unit/security tests)
│   ├── postgres_store.py  # PostgresEnterpriseRepository (tables, atomic quotas, transactional audit/purge, agent_runs org migration)
│   └── service.py         # Auth, key create/rotate/revoke, private doc upload/delete, quota check, audit recording
├── api/
│   ├── auth.py            # FastAPI dependencies: get_current_principal, require_permission, AUTH_ENABLED fail-closed logic
│   ├── main.py            # EnterpriseStoreError / Auth / Permission handlers
│   ├── routes.py          # /auth/*, /admin/* endpoints + RBAC/quota/tenant wiring on existing routes
│   ├── schemas.py         # Auth, Key, Document, Quota, Retention, Audit Pydantic schemas
│   └── services.py        # Tenant-scoped search, gateway chat, agent runs, private doc ingest/delete, eval RBAC
├── retrieval/
│   ├── filters.py         # Strip/reject client tenant_id spoofing; support tenant-visibility predicate
│   └── hybrid_retriever.py
├── indexing/
│   ├── vectorstore.py     # Tenant-aware Qdrant filter (public OR tenant_id == caller org) + delete_by_document_id
│   └── bm25_index.py      # Tenant-aware BM25 visibility filter + add/remove document chunks atomically
└── runtime/
    ├── engine.py          # AgentRun org_id/user_id fields + org-scoped idempotency
    └── postgres_store.py  # agent_runs schema migration adding org_id, user_id, (org_id, idempotency_key) index

scripts/
└── bootstrap_enterprise.py # Seed initial organization + admin user (and optional demo orgs) in PostgreSQL

tests/
├── security/
│   ├── test_tenant_isolation.py  # Cross-tenant denial across API, retrieval, citations, documents, agent runs, audit
│   ├── test_rbac_matrix.py       # Full endpoint x role (anon/viewer/analyst/admin) verification matrix
│   ├── test_quotas_and_keys.py   # Concurrent quota boundaries, immediate revocation & rotation, transactional delete/purge
│   └── test_audit_redaction.py   # Verifies event coverage and zero secret/prompt/document leakage
├── unit/
│   ├── test_enterprise_security.py
│   └── test_enterprise_postgres_store.py # Offline fake-psycopg tests
└── integration/
    └── test_enterprise_postgres.py       # Opt-in live PostgreSQL tests using isolated *_test tables in `finsight`

web/src/
├── shared/api/
│   ├── types.ts
│   └── client.ts          # Bearer token storage/header injection + auth/admin API helpers
├── shared/components/
│   └── AppShell.tsx       # Org/role badge, sign-out button, conditional Workspace admin nav item
└── features/
    ├── auth/
    │   ├── LoginPage.tsx
    │   └── LoginPage.test.tsx
    └── admin/
        ├── AdminPage.tsx
        └── AdminPage.test.tsx
```
