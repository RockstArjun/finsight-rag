# FinSight Agent & Engineering Operating Rules (`AGENTS.md`)

> Every AI coding agent and human contributor working in this repository **MUST** read and follow these rules on every session. They exist so the project stays production-grade, beginner-friendly, visually refined, and consistent as it evolves.

---

## 1. Git Branch & Commit Discipline (Mandatory)

- **Branch Naming**:
  - New features: `feat/<spec-or-slug>` (for example, `feat/009-public-platform-handbook`, `feat/010-evaluation-learning-lab`).
  - Bug fixes & patches: `fix/<slug>` (for example, `fix/evaluation-ollama-fallback`, `fix/responsive-sidebar-nav`).
  - Never use generic or `codex/...` branch names going forward.
  - Always branch off a clean, pulled `main` (`git checkout main && git pull --ff-only origin main`) and clean up merged local branches cleanly after PRs merge.
- **Commit Message Format (Conventional Commits)**:
  - Format: `<type>(<scope>): <imperative summary>`
  - Allowed `<type>`: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`
  - Allowed `<scope>` examples: `handbook`, `retrieval`, `evaluation`, `gateway`, `agents`, `enterprise`, `observability`, `infra`, `theme`, `ui`, `learning`
  - Keep subject line `<= 72` characters, lowercase after colon, imperative mood ("add", "fix", "remove"), no trailing period.

---

## 2. Spec-Driven Development Workflow (GitHub Spec Kit)

- Every non-trivial feature or UI learning lab MUST follow the Spec Kit pipeline under `specs/00N-<slug>/`:
  1. `spec.md` — plain-English user stories (`P1`, `P2`, ...) and measurable acceptance scenarios
  2. `plan.md` & `research.md` — technical architecture, Constitution compliance check, tradeoffs
  3. `data-model.md` & `contracts/` — explicit schemas, invariants, and endpoint contracts
  4. `quickstart.md` & `tasks.md` — runnable verification steps and checked `[x]` implementation tasks
- Build and teach one bounded capability at a time so beginners can inspect each commit and Spec folder step-by-step.

---

## 3. User-Facing Terminology Rule (No Internal Agent Stage Labels)

- **NEVER** display or write internal coding-agent labels such as `Module 1`, `Module 2`, ..., `Module 6`, `MODULE 01..06`, or `Phase 1`, `Phase 2`, ... in:
  - React UI screens, navigation, banners, tooltips, lesson copy, or Handbook chapters
  - API OpenAPI descriptions, error responses, or docstrings surfaced in UI/docs
  - `README.md`, `docs/` guides, `.env.example`, or `docker-compose.yml` comments
- Refer to capabilities by **descriptive engineering discipline** instead (e.g., *Hybrid Retrieval*, *Evaluation & Benchmarks*, *Multi-Provider AI Gateway*, *Controlled Agent Runtime*, *Enterprise Security & RBAC*, *AI Observability*, *Production Infrastructure*).
- **Exceptions**:
  1. Immutable persisted storage names already live in Qdrant/disk (`finsight_filings_module1_v2`, `bm25_index.module1-v2.json`) — do not break live data!
  2. Historical Spec Kit design artifacts created prior to Spec `009` (`specs/001..008/`) and internal Spec Kit template structure (`speckit-tasks` formatting).

---

## 4. Beginner-First Educational UX, Motion & Sound Standards

- **Beginner Clarity First**: Explain *what* happens and *why* using plain English before showing jargon or formulas. Show both visual diagrams and code/source transparency.
- **Single-Source Theme (`configs/theme.json`)**: All UI and portal colors, radii, and typography come from FinSight Obsidian (`configs/theme.json`). Run `npm run theme:sync` after any token edit and verify with `sync_theme.py --check`.
- **Zero-Lag 60fps Animations (`framer-motion`)**:
  - Wrap root trees inside `<MotionConfig reducedMotion="user">`.
  - Animate **only GPU-composited properties** (`transform` / `y` / `x` / `scale` / `opacity`). Avoid animating layout properties (`height`, `width`, `top`) on large lists and avoid heavy full-viewport `backdrop-filter` blur overlays.
  - Lazy-load heavy visualization libraries (e.g., `await import('mermaid')`) with SVG caching so initial paint stays instant.
- **Sound Design (`SoundProvider`)**:
  - Use subtle procedural Web Audio feedback (`useSound()`) for interactions, toggles, successes, and errors—never bundling bulky audio binaries.
  - Always expose an accessible **Sound: ON / OFF** mute/unmute toggle in the active chrome (both inside the workspace topbar AND on public pages like Sign-In and Platform Handbook).
- **Responsive Design**: Every page and table/card grid MUST work cleanly across desktop (`1280px+`), tablet (`<= 960px`), and mobile (`<= 640px`) with zero horizontal page overflow.

---

## 5. Public Platform Handbook & Starter Role Consistency

- The **Platform Handbook** (`/handbook` and `/guide`) MUST remain **publicly accessible without signing in**, even when `AUTH_ENABLED=true`.
- Whenever adding or modifying any role, RBAC permission, API endpoint, folder, environment flag, or learning lab:
  - Update `web/src/features/handbook/handbookData.ts` so the interactive Handbook stays 100% truthful.
  - Update `docs/LEARNING_NOTEBOOK.md` with plain-English takeaways and real debugging lessons.
- **PostgreSQL Starter Accounts**:
  - Backend startup (`bootstrap_enterprise_on_startup()`) and lazy repository initialization MUST idempotently ensure the starter tenants and role accounts exist in PostgreSQL whenever a Postgres DSN is configured and `FINSIGHT_ENV != production` (unless overridden via `FINSIGHT_AUTO_SEED_DEMO_USERS`).
  - Keep `src/finsight/enterprise/bootstrap.py` and the Handbook's Demo Accounts section synchronized 1:1.

---

## 6. Creator Recognition & Educational Licensing

- This repository is open-sourced under the **[FinSight Educational & Non-Commercial Software License](LICENSE)** with attribution in [NOTICE](NOTICE).
- **ALWAYS preserve creator recognition** for **Arjun Chauhan**:
  - GitHub: <https://github.com/RockstArjun>
  - LinkedIn: <https://www.linkedin.com/in/rockstarjun/>
- Surface attribution clearly in `README.md`, `LICENSE`, `NOTICE`, `pyproject.toml`, OpenAPI metadata, the workspace sidebar, and the public Platform Handbook.

---

## 7. Security, Database & Automated Quality Gates

- **Single PostgreSQL Database**: Use one database named `finsight`. Never recreate a second database such as `finsight_test`; use table prefixes in integration tests if isolation is needed.
- **Fail-Closed Security**: Enforce tenant `org_id` isolation on all retrieval, chat, document, agent, and observability paths. Never log raw secrets, passwords, JWTs, API keys, or DSNs, and never commit `.env`.
- **Offline Testability**: Every unit test suite (`pytest` & `vitest`) MUST pass offline without requiring Docker, host Ollama, live Qdrant, or external LLM keys. When host Ollama is unavailable in the live app, offer clean offline fallbacks (such as BM25 `sparse` search) with clear user guidance.
- **Mandatory Checks Before Reporting Done**:
  - Backend Ruff lint (`0` errors)
  - `PYTHONPATH=src .venv/bin/python scripts/sync_theme.py --check`
  - `bash -n scripts/stack_up.sh scripts/stack_down.sh`
  - `make test-coverage` (`>= 75%` branch coverage)
  - **Frontend (`cd web`)**: `npm audit --audit-level=high` (`0` vulnerabilities), `npm run format:check`, `npm run test:coverage` (`>= 75/75/65/60`), `npm run typecheck`, `npm run lint` (`0` warnings/errors), `npm run build`.
- **Docker Compose Lifecycle Rule**: Never run bare `docker compose up -d web` while full cloud mode is running — `web` declares `depends_on: api`, which recreates `finsight-api` without `SECRETS_MANAGER_SECRET_ID` and silently switches it from Floci RDS (`7001`) / Redis (`6380`) back to local host Postgres. Always use `npm run up:build` (or `docker compose up -d --no-deps --build web` for UI-only rebuilds).
