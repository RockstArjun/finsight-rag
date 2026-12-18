# Implementation Plan: Public Platform Handbook, Auto-Seeded Starter Roles, Learning Notebook & Agent Rules

**Branch**: `feat/009-public-platform-handbook` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

## Summary

Deliver a zero-login-required, book-style interactive **FinSight Platform Handbook** in React with dynamically imported **Mermaid** diagrams, an interactive **Project Folder Map**, copyable/one-click **Starter Role Credentials**, **16-Permission RBAC Explorer**, Web Audio sound controls, and GPU-composited Framer Motion transitions; back it with idempotent **PostgreSQL starter account auto-seeding** during FastAPI `lifespan` and `get_enterprise_service()` initialization; codify permanent project rules (`feat/`, `fix/`, Conventional Commits, Spec Kit workflow, zero user-facing `Module N`/`Phase N` labels, beginner UX, creator credit) in `AGENTS.md`, `.specify/memory/constitution.md` (`v1.1.0`), `CONTRIBUTING.md`, and `docs/LEARNING_NOTEBOOK.md`; and finish removing remaining `Module N`/`Phase N` labels across docs and comments.

## Technical Context

- **Backend**: Python 3.11+, FastAPI `lifespan`, `EnterpriseRepository`, PBKDF2 password hashing, `HealthResponse` Pydantic schema.
- **Frontend**: React 19, TypeScript, Framer Motion (`<MotionConfig reducedMotion="user">`), dynamic `import('mermaid')`, Procedural Web Audio, Vite code-splitting.
- **Storage**: Single PostgreSQL database `finsight`; existing `finsight_filings_module1_v2` Qdrant collection and `bm25_index.module1-v2.json` preserved untouched.
- **Testing**: `pytest` + branch coverage (`>= 75%`), `ruff`, `sync_theme.py --check`, `vitest --coverage`, `tsc -b`, `oxlint`, `prettier`, `npm audit --audit-level=high`, live Docker verification.

## Constitution Check (v1.1.0)

- **Principle III (Secure Document Boundaries)**: Auto-seeding automatically disables itself when `FINSIGHT_ENV=production` unless explicitly overridden, creates accounts only when absent (preserving custom passwords), never logs raw passwords/DSNs, and seeds a second organization (`northstar`) specifically to verify cross-tenant isolation.
- **Principle V (Observable, Recoverable Workflows)**: `lifespan` startup seeding catches transient `EnterpriseStoreError`/`OSError`/`RuntimeError` and never bricks `/api/v1/health` if PostgreSQL starts slightly later; `/api/v1/health` reports `demo_accounts_seeded: bool`.
- **Additional Constraints**: Branch named `feat/009-public-platform-handbook`; all unit tests execute completely offline without Docker, Ollama, or real Postgres; zero user-facing `Module N`/`Phase N` wording added.

## Project Structure Changes

- **Governance & Learning Docs**: `AGENTS.md`, `CONTRIBUTING.md`, `.specify/memory/constitution.md` (`v1.1.0`), `docs/LEARNING_NOTEBOOK.md`, `docs/CI_AND_PULL_REQUESTS.md`, `docs/guides/*.md` (moved from `docs/modules/`), `README.md`, `.env.example`, `docker-compose.yml`.
- **Backend**: `src/finsight/enterprise/bootstrap.py`, `src/finsight/api/auth.py`, `src/finsight/api/main.py`, `src/finsight/api/schemas.py`, `src/finsight/api/services.py`, `scripts/bootstrap_enterprise.py`, `scripts/stack_up.sh`, `tests/unit/test_enterprise_bootstrap.py`.
- **Frontend**: `web/package.json` (`mermaid`), `web/src/shared/api/types.ts`, `web/src/features/handbook/{handbookData.ts,HandbookPage.tsx,HandbookPage.test.tsx,components/MermaidDiagram.tsx,components/RoleCredentialsSection.tsx,components/ProjectMapExplorer.tsx}`, `web/src/app/{App.tsx,App.test.tsx}`, `web/src/features/auth/LoginPage.tsx`, `web/src/shared/components/AppShell.tsx`, `web/src/styles.css`.
