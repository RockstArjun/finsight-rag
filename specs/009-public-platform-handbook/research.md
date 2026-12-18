# Research & Technical Decisions: Spec 009

## 1. Lazy-Loaded Mermaid Rendering in FinSight Obsidian Theme
- **Decision**: Install `mermaid` as a frontend dependency and load it exclusively via `await import('mermaid')` inside `MermaidDiagram.tsx`, combined with a module-level SVG cache (`Map<string, string>`).
- **Rationale**: Keeps initial page bundle tiny for zero-lag first paint on Login and Retrieval pages; Vite automatically emits an async chunk fetched only when a user opens a chapter containing diagrams. Initializing Mermaid with `theme: 'base'` and FinSight Obsidian colors (`#101211`, `#161917`, `#c3ed79`, `#6f8a46`, `#eceee9`) maintains visual harmony.
- **Fallback**: In `jsdom` (where `SVGElement.getBBox()` does not exist) or if rendering throws, cleanly display a helpful fallback note alongside the readable Mermaid source block without throwing errors or polluting test output.

## 2. Idempotent PostgreSQL Starter Account Seeding
- **Decision**: Implement `src/finsight/enterprise/bootstrap.py` invoked both from FastAPI `lifespan` (`bootstrap_enterprise_on_startup()`) and `PostgresEnterpriseRepository` initialization inside `get_enterprise_service()`, gated by `auto_seed_enabled()`.
- **Rationale**: Seeding at `lifespan` ensures starter accounts exist even before the first protected API request when a developer starts FastAPI with `AGENT_RUN_DATABASE_URL` or `ENTERPRISE_DATABASE_URL` configured; lazy seeding in `get_enterprise_service()` handles cases where env vars change dynamically or Postgres becomes reachable after initial boot. Caching seeded DSNs in-memory prevents repeated PBKDF2 hashing overhead on every request.

## 3. Unauthenticated Public Handbook Routing Without Router Overhead
- **Decision**: Use lightweight `window.location.pathname` detection (`/handbook`, `/guide`) + `history.pushState` / `popstate` listeners inside `App.tsx`, wrapping both Login and Public Handbook in `<MotionConfig reducedMotion="user"><SoundProvider><LearnModeProvider>`.
- **Rationale**: Preserves the zero-extra-router simplicity of `App.tsx` while supporting direct bookmarkable `/handbook` URLs, browser Back/Forward buttons, instant `"Platform Handbook (No Login Needed)"` navigation from `LoginPage`, and seamless `"Use this role -> Sign In"` credential handoff back to `LoginPage`.

## 4. Storage Identifier Safety During Label Cleanup
- **Decision**: Rename user-facing docs (`docs/modules/MODULE_*.md` -> `docs/guides/*.md`) and remove `Module N` / `Phase N` strings from prose, comments, UI, and env docs, while preserving immutable collection/snapshot names (`finsight_filings_module1_v2`, `bm25_index.module1-v2.json`) and historical `specs/001..008/` records.
- **Rationale**: Prevents breaking live indexed vector and BM25 data or rewriting historical Spec Kit design history.
