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

### Lesson 5: Instant Evaluation Telemetry & Parity Metrics Math (Spec `010`)
- **The Problem**: Storing full chunk texts for 24 candidates × 13 queries × 4 modes made `data/evaluation/reports/latest.json` balloon to **3.7 MB**. Returning that entire JSON blob verbatim on every `/evaluation` page load slowed parsing unnecessarily, while learners still had no intuitive way to feel how Recall@K, MRR, and nDCG differ.
- **How FinSight Solves It**:
  1. `services.evaluation_report()` projects `runs[].queries[]` down to **~21 KB** (99.4% smaller!) by keeping `query_id`, `question`, `judgment_status`, `filters`, `latency_ms`, `error`, `metrics`, and `result_count` while computing `median_latency_ms` and `p95_latency_ms` per retrieval mode.
  2. [`web/src/features/evaluation/metricsMath.ts`](../web/src/features/evaluation/metricsMath.ts) mirrors [`src/finsight/evaluation/metrics.py`](../src/finsight/evaluation/metrics.py) bit-for-bit in TypeScript so the **Interactive Metric Playground** and **Live Rubric Score Preview** recalculate at 60fps completely offline.

### Lesson 6: Gateway Double-Billing Guards, SSE Frame Provenance & Bounded Agent State Machines (Spec `011`)
- **Why Naive Retries Lose Money & Streams Break UX**:
  - When a cloud LLM request times out in flight, the remote server may STILL finish and bill it (`uncertain_outcome=true`). FinSight's `ChatGateway` refuses silent retries or fallback on timed-out requests—and refuses fallback if partial tokens already reached the browser (`text_started=true`).
  - The `/gateway` **AI Gateway Learning Lab** exposes this live via [`gatewaySim.ts`](../web/src/features/ai-gateway/gatewaySim.ts), `configs/pricing.yaml` cost scaling, live SSE wire frame auditing, and clickable citation chips.
- **Why Agent Workflows Use Explicit State Machines & Tool Allowlists**:
  - Instead of an open `while True` loop, `AgentRuntime` enforces `_ALLOWED_TRANSITIONS`, `ALLOWED_TOOLS`, step budgets, and `Idempotency-Key` locks.
  - The `/agents` **Controlled Agent Learning Lab** lets beginners step through 4 scenarios (`Research + Math`, `Comparison`, `Zero-Evidence Abstention`, `Cooperative Cancel`) and test blocked tools (`run_shell` -> `PermissionError`) offline via [`agentSim.ts`](../web/src/features/agent-runtime/agentSim.ts).

### Lesson 7: Citation Auditing, PII Scrubbing, RBAC & Multi-Tenant Boundaries (Spec `012`)
- **Observability Without Leaking Secrets (`/observability`)**:
  - [`observabilitySim.ts`](../web/src/features/observability/observabilitySim.ts) mirrors `citation_validator.py` and `redaction.py` offline so learners can inject hallucinated `[ID ...]` citations (`coverage` drops immediately), compare raw secrets against `sanitize_telemetry_attributes()`, and click any span inside the Gantt waterfall chart (`SpanWaterfallChart.tsx`).
- **Fail-Closed Governance Accessible Even in Local Dev (`/admin`)**:
  - [`enterpriseSim.ts`](../web/src/features/admin/enterpriseSim.ts) powers interactive RBAC scope checks (`5/16` viewer -> `10/16` analyst -> `16/16` admin), cross-tenant chunk boundaries (`acme` vs `northstar` alongside shared public SEC filings), and SHA-256 key rotation steps right inside `/admin`.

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
| 3.7 MB `GET /api/v1/evaluation/report` JSON payload | Benchmark report files saved full chunk prose (`results[]`) across all 4 modes and 13 queries (`1,248` chunk objects) and returned it unfiltered over HTTP | Project compact per-query metrics + `result_count` + `median_latency_ms` / `p95_latency_ms` in `services.evaluation_report()`, shrinking transfer size to **~21 KB** while preserving full CLI audit files on disk. |
| Cross-platform fresh-clone friction (Windows + Intel Macs) | `.env.example` defaulted to Apple Silicon `gemma4:12b-mlx`, `stack_up.sh` assumed `make` and `.venv/bin/python`, and `./data/qdrant_storage` is gitignored | Add cross-platform `docs/SETUP_GUIDE.md` (macOS + Windows Tier 1–4 guide & 3 `.env` profiles), document Apple Silicon `-mlx` vs GGUF models, add `.venv/Scripts/python.exe` + `MSYS_NO_PATHCONV=1` Terraform fallback in `stack_up.sh`, and explain `/admin` upload vs SEC ingestion cleanly. |
| `eval_007` zero-result `Item 7` filter, `58s` CPU rerank bottleneck, and numeric hallucinations under valid citations | Truncated curly-quote `section` titles missed exact Qdrant `MatchValue`, equal `1:1` RRF diluted `dense` tables, raw Markdown pipes confused reranking, and regex citation checks didn't verify numbers | Add canonical `Item N` section normalization across Qdrant/BM25, weighted RRF (`1.45/0.55`, `k=40`) + financial query expansion, sub-10ms `FastTableAwareScorer` table normalization, tenant-scoped `RetrievalCache`, and deterministic scale-aware `evaluate_faithfulness()` + CI `eval_gate.py`. |

---

## Part 4 — Interactive Learning Lab Roadmap (One by One)

1. **Retrieval Lab (`specs/008`) — Done**: Live 5-stage clickable pipeline, 4 preset lessons, Corpus Explorer, side-by-side Strategy Compare (A vs B rank shifts), Learn Mode, Web Audio sound toggle, and BM25 offline fallback.
2. **Public Platform Handbook & Starter Seeding (`specs/009`) — Done**: Unauthenticated book UI (`/handbook`), lazy-loaded Obsidian Mermaid diagrams, Interactive Project Folder Map, 1-click Starter Role credentials auto-seeded in PostgreSQL, `AGENTS.md`, Constitution `v1.1.0`, and clean user-facing terminology.
3. **Evaluation Learning Lab (`specs/010`) — Done**: Interactive **Metric Playground** (`Recall@5`, `MRR`, `nDCG@5`), **Guided 0–3 Rubric + Live Score Preview**, **4-Mode Benchmark Visualizer & Per-Query Explorer**, and **~20 KB compacted report API** with latency telemetry.
4. **AI Gateway & Controlled Agent Learning Labs (`specs/011`) — Done**: Offline Gateway failover/double-billing policy simulator, YAML token cost estimator, SSE frame timeline, verified citation audit + Agent state machine replay (`_ALLOWED_TRANSITIONS`), Python math parity calculator, and `ALLOWED_TOOLS` policy tester.
5. **AI Observability & Enterprise Security Learning Labs (`specs/012`) — Done**: Interactive Citation Validator, PII Redaction diff, Gantt Span Waterfall chart (`/observability`) + 16-scope RBAC tester, cross-tenant Qdrant/BM25 boundary demo, SHA-256 key rotation walkthrough, and GPU quota bars (`/admin`). All 6 Interactive Learning Labs complete!
6. **AI Retrieval Overhaul, Faithfulness Eval & Tenant-Scoped Cache (`specs/014`) — Done**: Canonical SEC section normalization, weighted RRF + financial query expansion, sub-10ms `fast_table_aware` table-normalized reranker, tenant-scoped Redis/memory `RetrievalCache` (`Cache HIT` UI badge), deterministic claim & numeric scale faithfulness evaluator (`POST /api/v1/evaluation/faithfulness` + interactive **FaithfulnessSandbox** in `/evaluation`), and offline CI gate (`scripts/eval_gate.py`).
