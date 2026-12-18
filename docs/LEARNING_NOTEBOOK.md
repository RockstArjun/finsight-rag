# FinSight Living Learning Notebook

> **Author & Curator:** **[Arjun Chauhan](https://www.linkedin.com/in/rockstarjun/)** ([GitHub @RockstArjun](https://github.com/RockstArjun))  
> **Companion UI:** Open **`/handbook`** in the web app (`http://localhost:5174/handbook`) at any time — **no login required** — to explore interactive Mermaid diagrams, folder maps, and live copyable role accounts.

This notebook records *how FinSight actually works* in plain English, **why real engineering problems happened while building it**, and how each interactive Learning Lab builds on the previous one. Every time we add a new feature or fix a tricky bug, we add a new lesson here.

---

## Part 1 — Core Engineering Rules & Working Conventions

We keep permanent project invariants in [`AGENTS.md`](../AGENTS.md), [`.specify/memory/constitution.md`](../.specify/memory/constitution.md), and [`CONTRIBUTING.md`](../CONTRIBUTING.md) so AI agents and humans stay aligned:

1. **Branch prefixes**: `feat/<spec-or-slug>` for features, `fix/<slug>` for bug fixes.
2. **Commits**: Conventional Commits (`<type>(<scope>): <imperative summary>`).
3. **Spec-Driven Delivery**: Spec (`spec.md`) -> Research & Plan (`plan.md`, `research.md`) -> Contracts & Data Model -> Checklist (`tasks.md`) -> Code + Tests.
4. **Beginner-First Clarity**: No internal staging jargon (`Module 1..6`, `Phase 1..N`) in user-facing UI or docs; always explain the intuition first.
5. **Motion, Sound & Accessibility**: Subtle procedural Web Audio cues with Mute/Unmute on every view, GPU-only `transform`/`opacity` Framer Motion transitions wrapped in `MotionConfig reducedMotion="user"`, and mobile-friendly layouts.

---

## Part 2 — Plain-English Concept Notes (Read Any Topic Standalone)

### Lesson 1: Why Financial RAG Needs Separate Prose & Table Chunkers
- **The Problem**: Naive character splitters chop HTML `<table>` rows right down the middle, separating column headers (`FY2024 | FY2023`) from their dollar values (`$391,035M`).
- **How FinSight Solves It**: [`src/finsight/ingestion/chunkers.py`](../src/finsight/ingestion/chunkers.py) detects tables cleanly via `TableChunker` while keeping narrative text inside `tiktoken`-bounded `ProseChunker` windows, assigning deterministic SHA-256-backed chunk IDs.

### Lesson 2: Dense vs. BM25 vs. Hybrid (RRF) vs. Reranking
- **Dense (`bge-m3` vectors in Qdrant)**: Understands meaning ("margin expansion" matches "profitability improved") — *requires an embedding model running (Ollama)*.
- **Sparse (`BM25`)**: Exact keyword + financial ticker/metric matching ("AAPL 10-K Q3 2024"). Works **100% offline in milliseconds** with zero GPU/Ollama dependency!
- **Hybrid (Reciprocal Rank Fusion)**: Combines dense rank and sparse rank via:
  $$\text{RRF}(d) = \sum_{r \in \{\text{dense}, \text{sparse}\}} \frac{1}{k + \text{rank}_r(d)}$$
- **Cross-Encoder Reranking (`BAAI/bge-reranker-v2-m3`)**: Reads the query *together* with the top candidate passages (`candidate_k=24`) and re-scores exact relevance — raising our benchmark **MRR to 0.7857** (`hybrid` was `0.6768`).

### Lesson 3: Why Deterministic Calculators & Citation Validators Matter
- **Rule of Thumb**: Never let an LLM do mental math or invent citation numbers.
- **In Code**: [`src/finsight/tools/financial_calculator.py`](../src/finsight/tools/financial_calculator.py) computes growth rates and margins in Python, and [`src/finsight/observability/citation_validator.py`](../src/finsight/observability/citation_validator.py) verifies every `[chunk_id]` bracket against the actual retrieved passages after streaming finishes.

### Lesson 4: Multi-Tenancy, RBAC & Auto-Seeded Starter Roles
- Every user or `fs_live_...` API key resolves to an organization (`org_id`) and one of 3 RBAC roles (`viewer` -> `analyst` -> `admin`, 16 granular permissions).
- Private uploaded chunks are stamped with `tenant_id` in Qdrant/BM25 and filtered **server-side** — even if `northstar` searches for the exact same title as `acme`, Northstar never sees Acme's private memo.
- **Developer Onboarding Fix**: Cloning a repo shouldn't leave learners stuck on a blank Login form. FastAPI `lifespan` automatically runs `bootstrap_enterprise_on_startup()` in `development` mode to idempotently seed `acme` (`admin`, `analyst`, `viewer`) and `northstar` (`partner`) in PostgreSQL, while automatically opting out when `FINSIGHT_ENV=production`.

---

## Part 3 — Real Engineering Bugs Solved & Lessons Learned

| Issue Encountered | Root Cause | Fix & Engineering Takeaway |
|---|---|---|
| `503 Service Unavailable` on Hybrid Evaluation | Host Ollama (`127.0.0.1:11434`) was stopped, so `bge-m3` embeddings raised `ConnectionError` | Return actionable `503` guidance in `routes.py` + 1-click **"Switch to BM25 (works without Ollama)"** UI button + startup check in `stack_up.sh`. Always degrade gracefully offline. |
| Missing `tiktoken` in CI coverage | Chunkers depended on `tiktoken`, absent from lean test env | Lock every runtime dependency in `requirements.txt` / `requirements.lock` and keep `ci.yml` verifying clean-room installs. |
| Duplicate PostgreSQL DB (`finsight_test`) | Test harness pointed at a second DB, creating confusion in DBeaver | Consolidate everything into **one database (`finsight`)** with prefix isolation for integration tests. |
| Two CSS palettes drifting apart | Frontend CSS and FastAPI Swagger drifted visually | Centralize all tokens in `configs/theme.json` + automated generator `scripts/sync_theme.py` + drift unit test `test_theme_workbook.py`. |
| `AnimatePresence mode="wait"` breaking fast UI clicks/tests | Exit-before-enter delays mount timing under rapid navigation | Use crisp GPU-only entrance motion (`opacity` + `8px y` in `160ms`) wrapped in `<MotionConfig reducedMotion="user">` for zero input lag. |
| Trivy / GitHub Action tag resolution error | Pinned floating action tag broke CI | Pin supply-chain actions by full commit SHA and verify `npm audit --audit-level=high` on every JS package addition (like `mermaid`). |
| Sticky TOC scrolled off screen inside long Handbook | Ancestor `.app-shell` and `.handbook-public-shell` used `overflow-x: hidden`, which silently converts an ancestor into a scroll container and breaks CSS `position: sticky` | Replace `overflow-x: hidden` with `overflow-x: clip`, make `.handbook-toc` a bounded sticky flex column (`max-height: calc(100vh - ...)`), and scroll `.handbook-toc-list` independently so search & chapters stay pinned at the top. |
| `401 Unauthorized` on starter accounts after UI rebuild | Running bare `docker compose up -d web` triggered `depends_on: api` and recreated `finsight-api` without `SECRETS_MANAGER_SECRET_ID`, flipping Postgres from Floci RDS (`7001`) to host `:5432` | Use `npm run up:build` (or `--no-deps --build web` for UI-only rebuilds) so `finsight-api` keeps its cloud Secrets Manager / Floci RDS / Redis wiring intact. |

---

## Part 4 — Interactive Learning Lab Roadmap (One by One)

1. **Retrieval Lab (`specs/008`) — Done**: Live 5-stage clickable pipeline, 4 preset lessons, Corpus Explorer, side-by-side Strategy Compare (A vs B rank shifts), Learn Mode, Web Audio sound toggle, and BM25 offline fallback.
2. **Public Platform Handbook & Starter Seeding (`specs/009`) — Active**: Unauthenticated book UI (`/handbook`), lazy-loaded Obsidian Mermaid diagrams, Interactive Project Folder Map, 1-click Starter Role credentials auto-seeded in PostgreSQL, `AGENTS.md`, Constitution `v1.1.0`, and clean user-facing terminology.
3. **Next Up (`feat/010-evaluation-learning-lab`)**: Interactive **Evaluation Review** visualizer explaining MRR, Recall@K, nDCG@K, confusion/rank-gain breakdowns, and hands-on qrel grading.
4. **Following**: AI Gateway Stream & Fallback Visualizer -> Controlled Agent State Machine Stepper -> OpenTelemetry Trace Waterfall Lab -> RBAC & Tenant Isolation Playground.
