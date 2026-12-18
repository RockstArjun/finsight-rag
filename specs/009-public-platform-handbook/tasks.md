# Tasks: Spec 009 — Public Platform Handbook, Auto-Seeded Roles & Governance

## Setup & Governance
- [x] **T001** Create branch `feat/009-public-platform-handbook` and Spec Kit `009` design documents (`spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/starter-bootstrap.md`, `quickstart.md`, `tasks.md`).
- [x] **T002** Create root `AGENTS.md` codifying `feat/`/`fix/` branch naming, Conventional Commits, Spec Kit workflow, zero `Module N`/`Phase N` user-facing labels, beginner UX, Web Audio sound toggle, 60fps animation rules, Handbook upkeep, creator attribution, and security/test gates.
- [x] **T003** Amend `.specify/memory/constitution.md` to `v1.1.0`, create `CONTRIBUTING.md`, update `docs/CI_AND_PULL_REQUESTS.md`, and author `docs/LEARNING_NOTEBOOK.md`.

## Terminology Cleanup (`Module N` / `Phase N`)
- [x] **T004** Rename `docs/modules/MODULE_*.md` to `docs/guides/*.md` via `git mv`.
- [x] **T005** Remove remaining user-facing `Module 1..6` / `Phase 1..N` labels across `README.md`, `docs/`, `.env.example`, `docker-compose.yml`, `AGENT_SPECIFICATIONS.md`, `PROJECT_BLUEPRINT.md`, `scripts/hybrid_rag.py`, `src/finsight/`, and `web/src/styles.css` (preserving Qdrant/BM25 collection/snapshot names).

## Backend Idempotent Auto-Seeding
- [x] **T006** Implement `src/finsight/enterprise/bootstrap.py` (`default_starter_tenants`, `auto_seed_enabled`, `ensure_starter_accounts`, DSN seed cache).
- [x] **T007** Wire `bootstrap_enterprise_on_startup()` and `demo_accounts_seeded_status()` into `src/finsight/api/auth.py` and FastAPI `lifespan` in `src/finsight/api/main.py`.
- [x] **T008** Add `demo_accounts_seeded: bool = False` to `HealthResponse` (`src/finsight/api/schemas.py`) and `services.health()` (`src/finsight/api/services.py`).
- [x] **T009** Update `scripts/bootstrap_enterprise.py` (`--starter-defaults`) and `scripts/stack_up.sh` (seed `northstar` alongside `acme`, print `/handbook` URL).
- [x] **T010** Add `tests/unit/test_enterprise_bootstrap.py` covering all 4 roles, idempotency, tenant isolation, prod opt-out, and resilient error handling.

## Frontend Public Platform Handbook & Mermaid
- [x] **T011** Install `mermaid` in `web/` and verify `npm audit --audit-level=high` passes with 0 High/Critical CVEs.
- [x] **T012** Update `web/src/shared/api/types.ts` with `demo_accounts_seeded`.
- [x] **T013** Author `web/src/features/handbook/handbookData.ts` (10 chapters, 5 Mermaid diagrams, Project Folder Map, 4 starter role cards, 16-permission RBAC matrix, creator attribution).
- [x] **T014** Build `web/src/features/handbook/components/MermaidDiagram.tsx` (lazy import, Obsidian palette, SVG cache, Visual/Source toggle, Copy button, jsdom fallback).
- [x] **T015** Build `web/src/features/handbook/components/RoleCredentialsSection.tsx` and `ProjectMapExplorer.tsx`.
- [x] **T016** Build `web/src/features/handbook/HandbookPage.tsx` (public + workspace modes, sticky searchable TOC, progress indicator, Framer Motion transitions, sound toggle, creator card).
- [x] **T017** Wire `/handbook` & `/guide` unauthenticated routes, credential prefill handoff, and providers into `web/src/app/App.tsx`, `web/src/features/auth/LoginPage.tsx`, and `web/src/shared/components/AppShell.tsx`.
- [x] **T018** Add responsive FinSight Obsidian handbook styles to `web/src/styles.css`.
- [x] **T019** Add `web/src/features/handbook/HandbookPage.test.tsx` and expand `web/src/app/App.test.tsx`.

## Verification
- [x] **T020** Run `ruff`, `sync_theme.py --check`, `bash -n`, and `make test-coverage` (`>= 75%`).
- [x] **T021** Run `web/` Prettier check, Vitest coverage (`>= 75/75/65/60`), `tsc -b`, `oxlint`, and `vite build`.
- [x] **T022** Rebuild and verify live Docker stack (`npm run up:build`), `/api/v1/health`, all 4 starter logins, and `http://127.0.0.1:5174/handbook`.
