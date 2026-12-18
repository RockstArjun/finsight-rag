# Feature Specification: Public Platform Handbook, Auto-Seeded Starter Roles, Learning Notebook & Agent Rules

**Feature Branch**: `feat/009-public-platform-handbook`  
**Created**: 2026-12-18  
**Status**: In Progress  
**Input**: Public no-login Platform Handbook (book-style documentation UI with Mermaid diagrams, interactive project folder map, copyable & one-click starter credentials per role, and creator recognition), automatic idempotent PostgreSQL starter account seeding on backend startup, `AGENTS.md` + updated Constitution (`v1.1.0`) + `CONTRIBUTING.md` + `docs/LEARNING_NOTEBOOK.md`, and complete removal of user-facing `Module N` / `Phase N` labels.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Public No-Login Platform Handbook (Priority: P1)
Visitors and beginners opening FinSight (including before logging in when `AUTH_ENABLED=true`, or directly via `/handbook` and `/guide`) can read a structured, book-style interactive **Platform Handbook** explaining every capability, architecture flow, RBAC permission, starter login credential, and codebase folder in plain English without needing credentials first.

**Why this priority**: Open-source learners who fork and launch the stack must immediately understand how the platform works, who built it, and which demo accounts to try without reading raw source code first.

**Independent Test**: Render `App` with `auth_enabled: true` and no stored token, navigate to `/handbook` (or click `"Platform Handbook (No Login Needed)"`), browse all 10 chapters, toggle Mermaid diagram visual/source modes, explore folders in the interactive Project Map, copy/apply a role credential back to Sign In, and assert zero `Module N` / `Phase N` text appears.

**Acceptance Scenarios**:
1. **Given** `auth_enabled: true` and an unauthenticated visitor on the Sign-In screen or `/handbook`, **When** they open the Platform Handbook, **Then** all 10 chapters, Mermaid diagrams, interactive Project Folder Map, RBAC permission matrix, 4 demo role cards, and creator attribution (**Arjun Chauhan**, GitHub `@RockstArjun`, LinkedIn `rockstarjun`) load smoothly without requiring authentication.
2. **Given** a visitor in the Handbook's Demo Accounts section, **When** they click `"Use this role -> Sign In"` on any starter role, **Then** they transition smoothly back to `LoginPage` with that role's email and password prefilled and ready to submit.
3. **Given** a signed-in user (or local workspace user with `AUTH_ENABLED=false`), **When** they click `"Platform Handbook"` in the sidebar, **Then** the same Handbook renders inside `AppShell` seamlessly.

---

### User Story 2 — Automatic Idempotent PostgreSQL Starter Account Seeding (Priority: P1)
When anyone clones the repository and boots the backend against PostgreSQL, the API automatically and idempotently seeds the starter organizations and role accounts (`admin@acme.com`, `analyst@acme.com`, `viewer@acme.com`, and `partner@northstar.com`) matching the Handbook 1:1, without requiring manual SQL or script execution.

**Why this priority**: Learners following the Handbook's starter credentials must be able to sign in immediately on a fresh clone without hitting confusing `Invalid email or password` errors.

**Independent Test**: Run `tests/unit/test_enterprise_bootstrap.py` against an in-memory / fake repository verifying idempotent seeding, password verification for all 4 accounts, cross-tenant document isolation between `acme` and `northstar`, `FINSIGHT_ENV=production` opt-out behavior, and startup resilience when PostgreSQL is unreachable.

**Acceptance Scenarios**:
1. **Given** a fresh PostgreSQL `finsight` database with `FINSIGHT_AUTO_SEED_DEMO_USERS` enabled (default outside `production`), **When** the FastAPI `lifespan` hook runs `bootstrap_enterprise_on_startup()` or initializes `get_enterprise_service()`, **Then** `acme` and `northstar` organizations and all 4 starter users are created once and login succeeds for every role.
2. **Given** existing starter users (potentially with customized passwords), **When** startup bootstrap runs again, **Then** existing user records and passwords remain untouched.
3. **Given** `FINSIGHT_ENV=production` without explicit `FINSIGHT_AUTO_SEED_DEMO_USERS=true`, **When** `auto_seed_enabled()` is evaluated, **Then** demo account auto-seeding is disabled automatically.

---

### User Story 3 — Persistent Agent Rules & Living Learning Notebook (Priority: P2)
Future coding sessions and human contributors have permanent written rules in `AGENTS.md`, `.specify/memory/constitution.md` (`v1.1.0`), `CONTRIBUTING.md`, `docs/CI_AND_PULL_REQUESTS.md`, and `docs/LEARNING_NOTEBOOK.md` codifying branch prefixes (`feat/`, `fix/`), Conventional Commits, Spec Kit usage, beginner-first UX standards, Web Audio mute/unmute, 60fps animations, and creator attribution.

**Why this priority**: Ensures consistency across every subsequent feature increment (`feat/010-...` onward) for both AI coding agents and open-source contributors.

**Independent Test**: Inspect `AGENTS.md`, `CONTRIBUTING.md`, `.specify/memory/constitution.md`, and `docs/LEARNING_NOTEBOOK.md` to confirm all conventions, security invariants, and learning roadmaps are present and accurate.

---

### User Story 4 — Complete User-Facing Terminology Cleanup (Priority: P2)
All remaining user-facing `Module 1..6` and `Phase 1..N` labels across `README.md`, `docs/guides/` (moved from `docs/modules/`), `.env.example`, `docker-compose.yml`, code docstrings, and CSS comments are replaced with descriptive engineering discipline names, while keeping persisted Qdrant/BM25 storage names intact.

**Why this priority**: `Module N` and `Phase N` were internal coding-agent staging names; user-facing documentation and UI should read like an authentic educational AI engineering platform.

**Independent Test**: Verify via `git grep` that zero unintended `Module N` or `Phase N` labels remain outside historical `specs/` records and persisted storage identifiers (`finsight_filings_module1_v2`, `bm25_index.module1-v2.json`).

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001**: `GET /api/v1/health` MUST expose `demo_accounts_seeded: bool` without ever exposing passwords, tokens, or DSNs.
- **FR-002**: `bootstrap_enterprise_on_startup()` MUST seed starter tenants idempotently on FastAPI startup when PostgreSQL is configured and auto-seeding is enabled, never failing app boot on transient DB unavailability.
- **FR-003**: Frontend MUST allow unauthenticated access to `/handbook` and `/guide` (and from a prominent LoginPage button) even when `auth_enabled: true`.
- **FR-004**: Public Handbook MUST render 10 beginner-friendly chapters, 5 lazy-loaded FinSight Obsidian Mermaid diagrams (with Visual/Source toggle and Copy), an interactive Project Map explorer, 4 copyable/clickable demo role cards, a filterable 16-permission RBAC matrix, sound toggle, GPU-smooth Framer Motion transitions, and creator attribution.
- **FR-005**: Coding rules (`feat/`, `fix/`, Conventional Commits, Spec Kit, no `Module N`/`Phase N`, single `finsight` DB, security & test gates) MUST be codified in `AGENTS.md`, `CONTRIBUTING.md`, and Constitution `v1.1.0`.

## Success Criteria *(mandatory)*
- **SC-001**: Backend Ruff passes (`0` errors) and `make test-coverage` passes with branch coverage `>= 75%`.
- **SC-002**: `mermaid` install passes `npm audit --audit-level=high` with `0` high/critical vulnerabilities and produces a lazy-loaded async chunk in `vite build`.
- **SC-003**: Frontend Prettier, Vitest coverage (`>= 75/75/65/60`), `tsc -b`, `oxlint` (`0` warnings/errors), and `vite build` all pass.
- **SC-004**: Live Docker stack serves `/handbook` (`200 OK`), reports `demo_accounts_seeded: true` in `/api/v1/health` when Postgres is wired, and authenticates all 4 starter accounts.
