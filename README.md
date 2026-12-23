<p align="center">
  <img src="docs/assets/readme-hero.svg" alt="FinSight — Financial Research Intelligence Platform" width="100%" />
</p>

<p align="center">
  <img src="web/public/favicon.svg" alt="FinSight Icon" width="22" valign="middle" />&nbsp;&nbsp;
  <a href="#complete-feature--learning-catalog"><img src="https://img.shields.io/badge/Platform-Full--Stack%20Ready-c3ed79?style=flat-square&labelColor=161917" alt="Full-Stack Ready" /></a>
  <a href="#verified-quality--performance-scorecard"><img src="https://img.shields.io/badge/Backend%20Coverage-86.70%25-34d399?style=flat-square&labelColor=161917" alt="Backend Coverage 86.70%" /></a>
  <a href="#verified-quality--performance-scorecard"><img src="https://img.shields.io/badge/Frontend%20Coverage-84.53%25-34d399?style=flat-square&labelColor=161917" alt="Frontend Coverage 84.53%" /></a>
  <a href="#verified-quality--performance-scorecard"><img src="https://img.shields.io/badge/pip--audit%20%26%20Trivy-0%20CVEs-34d399?style=flat-square&labelColor=161917" alt="0 CVEs" /></a>
  <a href="http://localhost:8001/docs"><img src="https://img.shields.io/badge/OpenAPI-3.1%20Obsidian-c3ed79?style=flat-square&labelColor=161917" alt="OpenAPI 3.1" /></a>
  <a href="docs/THEME_WORKBOOK.md"><img src="https://img.shields.io/badge/Design%20System-FinSight%20Obsidian-fbbf24?style=flat-square&labelColor=161917" alt="FinSight Obsidian Design System" /></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-60a5fa?style=flat-square&labelColor=161917" alt="Python 3.11+" />
  <img src="https://img.shields.io/badge/React-19%20%2B%20TypeScript-60a5fa?style=flat-square&labelColor=161917" alt="React 19 + TypeScript" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Educational%20Non--Commercial-fbbf24?style=flat-square&labelColor=161917" alt="Educational Non-Commercial License" /></a>
  <a href="https://github.com/RockstArjun"><img src="https://img.shields.io/badge/GitHub-%40RockstArjun-eceee9?style=flat-square&labelColor=161917&logo=github" alt="GitHub RockstArjun" /></a>
  <a href="https://www.linkedin.com/in/rockstarjun/"><img src="https://img.shields.io/badge/LinkedIn-Arjun%20Chauhan-60a5fa?style=flat-square&labelColor=161917&logo=linkedin" alt="LinkedIn Arjun Chauhan" /></a>
</p>

<p align="center">
  <a href="docs/SETUP_GUIDE.md">Setup Guide (macOS &amp; Windows)</a> &middot;
  <a href="#system-architecture">Architecture</a> &middot;
  <a href="#complete-feature--learning-catalog">Complete Feature Catalog</a> &middot;
  <a href="docs/LEARNING_PATH.md">Learning Path &amp; Spec Kit</a> &middot;
  <a href="#finsight-obsidian-design-system">Design System</a> &middot;
  <a href="#quickstart--live-entry-points">Quickstart</a> &middot;
  <a href="#author-recognition--educational-license">Author &amp; License</a>
</p>

---

**FinSight** is a layered, evidence-first financial research platform built by **[Arjun Chauhan](https://www.linkedin.com/in/rockstarjun/)** ([`@RockstArjun`](https://github.com/RockstArjun)) across **six core engineering pillars**—progressing from hybrid SEC filing retrieval and human-reviewed benchmarking to a multi-provider SSE AI gateway, deterministic controlled agent runtime, multi-tenant enterprise authentication/RBAC, OpenTelemetry AI observability, and hardened cloud infrastructure with Terraform + Floci.

> **Default Opening Page — Public Platform Handbook (`/`):** Opening `http://localhost:5174` lands directly on the no-login **Platform Handbook** first (with `/retrieval` for the Retrieval Lab, `/login` for tenant sign-in, and `/handbook` kept as a permanent alias). Inside it, study beginner-friendly chapters, inspect live Mermaid diagrams and the interactive Project Folder Map, and copy/try auto-seeded demo role accounts (`admin@acme.com`, `analyst@acme.com`, `viewer@acme.com`, `partner@northstar.com`)! Toggle **Learn Mode** inside the Workbench to inspect indexed chunks and compare retrieval strategies side-by-side—or follow [Learning Path & Spec Kit Guide](docs/LEARNING_PATH.md) and our living [Learning Notebook](docs/LEARNING_NOTEBOOK.md).

> **Product Scope:** FinSight helps financial analysts search, compare, calculate, and audit facts from public SEC filings (`10-K` / `10-Q`) and tenant-isolated private documents with verifiable citations. It is an analyst research workbench and engineering reference—not an investment adviser or execution/trading system. See [Current State](docs/CURRENT_STATE.md) for current verification notes and boundaries.

---

## System Architecture

```mermaid
flowchart LR
    UI["React 19 Workbench<br/>(:5174 · FinSight Obsidian)"] -->|"Nginx SSE Proxy"| API["FastAPI Monolith (:8001)<br/>Correlation ID · Auth/RBAC · Rate Limit"]

    subgraph Core["Retrieval, Gateway & Agent Runtime"]
      API --> RET["Hybrid Retriever + Reranker<br/>Qdrant (bge-m3) + BM25 JSON + bge-reranker"]
      API --> GW["Multi-Provider LLM Gateway<br/>Ollama · OpenAI · Anthropic · Gemini"]
      API --> AG["Controlled Agent Runtime<br/>Bounded Graph + Deterministic Calculators"]
      API --> PORTAL["Developer Portals<br/>/docs · /redoc · /docs/theme"]
    end

    subgraph Data["State, Async Workers & Observability"]
      API --> PG[("PostgreSQL (finsight)<br/>11 Tables + schema_migrations")]
      API --> REDIS[("Redis Queue & Rate Limit<br/>RQ Background Worker")]
      AG --> REDIS
      API --> OTEL["OTel Collector (:4318) -> Jaeger (:16686)<br/>+ TraceRecorder + SLA Alerts"]
    end

    subgraph Cloud["Cloud / Floci Provisioning (Terraform)"]
      TF["infra/terraform"] --> SM["Secrets Manager (finsight/app)"]
      TF --> S3["S3 Artifacts & Backups (pg_dump SHA-256)"]
      TF --> RDS["RDS Postgres (:7001) + ElastiCache Redis (:6380)"]
    end

    SM -.->|"Startup Secret Injection"| API
```

---

## Complete Feature & Learning Catalog

Every component below is implemented in code with typed contracts, automated tests, and dedicated module docs—organized by engineering discipline so learners and reviewers can trace how each capability works end-to-end.

### 1. Retrieval, Ingestion & Evaluation Engine

| Capability | What Was Built & What You Can Study | Key Files |
|---|---|---|
| **SEC EDGAR Loaders & Chunking** | HTML/XBRL filing loaders with separate `ProseChunker` (`tiktoken`-aware token bounds) and financial `TableChunker` so financial statement tables are never split mid-row. | [loaders.py](src/finsight/ingestion/loaders.py), [chunkers.py](src/finsight/ingestion/chunkers.py), [pipeline.py](src/finsight/ingestion/pipeline.py) |
| **Dense + Versioned BM25 Indexing** | `bge-m3` (`1024`-dim) embeddings in Qdrant (`v1.18.2`) paired with a versioned, zero-pickle JSON BM25 snapshot (`11,712` aligned chunks in `finsight_filings_module1_v2`). | [embeddings.py](src/finsight/indexing/embeddings.py), [vectorstore.py](src/finsight/indexing/vectorstore.py), [bm25_index.py](src/finsight/indexing/bm25_index.py) |
| **Corpus Alignment Verification** | Startup and CLI integrity validation ensuring Qdrant vector IDs and BM25 document IDs stay 1:1 synchronized via deterministic `snapshot_id` checksums. | [validate_corpus.py](scripts/validate_corpus.py), [build_bm25.py](scripts/build_bm25.py) |
| **4-Mode Retrieval, Canonical Sections & Tenant Cache** | Switch per query between **Dense**, **Sparse**, weighted **Hybrid** (`dense_weight=1.45`, `sparse_weight=0.55`, financial query expansion), and sub-10ms **Fast Table-Aware Reranker** (`fast_table_aware`) or `BAAI/bge-reranker-v2-m3`, backed by canonical `Item N` section normalization and a tenant-scoped Redis/memory embedding & search cache (`Cache HIT`). | [hybrid_retriever.py](src/finsight/retrieval/hybrid_retriever.py), [reranker.py](src/finsight/retrieval/reranker.py), [query_expansion.py](src/finsight/retrieval/query_expansion.py), [cache.py](src/finsight/retrieval/cache.py) |
| **Entity Extraction & Filters** | Query-driven ticker/year metadata extraction combined with strict filter pushdown (`ticker`, `form`, `fiscal_year`, `fiscal_period`, `section`, `filed_after`) and **adjacent parent-context expansion**. | [entity_extraction.py](src/finsight/retrieval/entity_extraction.py), [filters.py](src/finsight/retrieval/filters.py) |
| **Retrieval Benchmark Metrics** | Deterministic evaluation metrics (**Recall@5**, **Recall@10**, **MRR**, **NDCG@10**) across 13 curated financial benchmark queries (`219` verified passage judgments, zero draft pollution). | [metrics.py](src/finsight/evaluation/metrics.py), [runner.py](src/finsight/evaluation/runner.py), [run_eval.py](scripts/run_eval.py) |
| **Retrieval Lab, Evaluation Lab & Faithfulness Sandbox** | Interactive React **Retrieval Lab** and **Evaluation Learning Lab** featuring an offline **Metric Playground** (`Recall@5`, `MRR`, `nDCG@5`), guided `0–3` grading rubric, **4-mode Benchmark Visualizer**, **Claim & Numeric Faithfulness Sandbox** (`POST /api/v1/evaluation/faithfulness`), and offline CI gate (`eval_gate.py`). | [faithfulness.py](src/finsight/evaluation/faithfulness.py), [eval_gate.py](scripts/eval_gate.py), [EvaluationPage.tsx](web/src/features/evaluation/EvaluationPage.tsx), [FaithfulnessSandbox.tsx](web/src/features/evaluation/components/FaithfulnessSandbox.tsx) |

---

### 2. Multi-Provider AI Gateway

| Capability | What Was Built & What You Can Study | Key Files |
|---|---|---|
| **Local-First Provider Adapters** | Unified interface across **Ollama** (local default, MLX/CPU compatible), **OpenAI**, **Anthropic**, and **Google Gemini** behind replaceable provider classes. | [ollama.py](src/finsight/llm/providers/ollama.py), [openai.py](src/finsight/llm/providers/openai.py), [anthropic.py](src/finsight/llm/providers/anthropic.py), [gemini.py](src/finsight/llm/providers/gemini.py) |
| **SSE Grounded Streaming & AI Gateway Lab** | `POST /api/v1/gateway/chat/stream` retrieves ranked evidence first and emits real-time `text/event-stream` JSON frames; **AI Gateway Learning Lab** (`/gateway`) adds a live SSE wire-frame inspector, clickable `[ID ...]` citation verification, failover/billing-guard simulator, token cost estimator, and 1-click offline demo stream. | [gateway.py](src/finsight/llm/gateway.py), [routes.py](src/finsight/api/routes.py), [AiGatewayPage.tsx](web/src/features/ai-gateway/AiGatewayPage.tsx), [gatewaySim.ts](web/src/features/ai-gateway/gatewaySim.ts) |
| **Retries & Automatic Fallback** | Configurable retry budget (`AI_MAX_ATTEMPTS`) and automatic failover to `AI_FALLBACK_PROVIDER`, propagating categorized errors (`ErrorCategory`) and attempt traces. | [gateway.py](src/finsight/llm/gateway.py), [types.py](src/finsight/llm/types.py), [compat.py](src/finsight/llm/compat.py) |
| **Safe Catalog & Usage Pricing** | `GET /api/v1/gateway/providers` reports live credential readiness without ever exposing API secrets; per-model token pricing calculated from YAML specs with explicit `UsageProvenance`. | [config.py](src/finsight/llm/config.py), [pricing.py](src/finsight/llm/pricing.py), [pricing.yaml](configs/pricing.yaml) |

---

### 3. Controlled Agent Runtime

| Capability | What Was Built & What You Can Study | Key Files |
|---|---|---|
| **Bounded Financial Workflows** | Supports read-only `research` and multi-entity `comparison` runs (`POST /api/v1/agents/runs`) with strict caps on scopes (`<= 4`), top-k passages (`<= 8`), steps (`<= 12`), and wall-clock deadline. | [engine.py](src/finsight/runtime/engine.py), [schemas.py](src/finsight/api/schemas.py), [AgentRuntimePage.tsx](web/src/features/agent-runtime/AgentRuntimePage.tsx) |
| **Explicit State Machine, Cancellation & Agent Lab** | Enforces legal state transitions (`queued -> running -> retrieving -> synthesizing -> completed / failed / cancelled`) with cooperative cancellation; **Controlled Agent Learning Lab** (`/agents`) visualizes state transitions, replays 4 execution patterns offline, and tests deterministic Python calculators + `ALLOWED_TOOLS`. | [engine.py](src/finsight/runtime/engine.py), [errors.py](src/finsight/runtime/errors.py), [AgentRuntimePage.tsx](web/src/features/agent-runtime/AgentRuntimePage.tsx), [agentSim.ts](web/src/features/agent-runtime/agentSim.ts) |
| **Deterministic Tool Allowlist** | Model cannot invent or mutate tools: server policy permits only filing retrieval and audited Python arithmetic tools (`calculate_growth_rate`, `calculate_margin`, `citation_formatter`). | [financial_calculator.py](src/finsight/tools/financial_calculator.py), [citation_formatter.py](src/finsight/tools/citation_formatter.py) |
| **Idempotency & Durable Storage** | Required `Idempotency-Key` header prevents duplicate execution on client retries; runs persist across restarts in PostgreSQL (`agent_runs`) or memory when unconfigured. | [postgres_store.py](src/finsight/runtime/postgres_store.py), [services.py](src/finsight/api/services.py) |

---

### 4. Enterprise Auth, RBAC, Multi-Tenancy & Governance

| Capability | What Was Built & What You Can Study | Key Files |
|---|---|---|
| **Opt-In Multi-Tenant Auth (`AUTH_ENABLED`)** | Supports seamless unauthenticated local dev mode (`false`) or strict fail-closed enterprise mode (`true`) requiring signed credentials on every `/api/v1/*` route (except `/health` and `/auth/login`). | [auth.py](src/finsight/api/auth.py), [service.py](src/finsight/enterprise/service.py) |
| **JWT Bearer & Password Hashing** | Email/password sign-in (`POST /api/v1/auth/login`) with salted cryptographic password hashes, HMAC-SHA256 JWT issuance (`AUTH_JWT_TTL_SECONDS`), and `/auth/me` session verification. | [security.py](src/finsight/enterprise/security.py), [LoginPage.tsx](web/src/features/auth/LoginPage.tsx) |
| **Scoped API Keys Lifecycle** | Provision `fs_live_...` keys (`POST /api/v1/admin/keys`), verify via SHA-256 hash lookup (`X-API-Key`), enforce optional expiry dates, **rotate atomically** (`/rotate`), and **revoke immediately** (`/revoke`). | [security.py](src/finsight/enterprise/security.py), [postgres_store.py](src/finsight/enterprise/postgres_store.py) |
| **3-Role RBAC (`viewer` / `analyst` / `admin`) & Security Lab** | Granular permission checks enforced server-side across 16 scopes (matrix below); **Enterprise Security Lab** (`/admin`) lets learners test all 16 permissions per role, simulate `acme` vs `northstar` chunk boundaries, and trace SHA-256 key rotation interactively. | [security.py](src/finsight/enterprise/security.py), [routes.py](src/finsight/api/routes.py), [AdminPage.tsx](web/src/features/admin/AdminPage.tsx), [enterpriseSim.ts](web/src/features/admin/enterpriseSim.ts) |
| **Private Tenant Document Isolation** | Organizations upload private filings/memos indexed into Qdrant & BM25 tagged by `org_id`—returned in search/chat/agents **only** to their owning org alongside the shared public SEC corpus (`delete` removes chunks atomically). | [chunking.py](src/finsight/enterprise/chunking.py), [services.py](src/finsight/api/services.py) |
| **Daily Org Quotas & HTTP 429** | Enforces configurable UTC-daily limits (`daily_retrieval_limit`, `daily_chat_limit`, `daily_agent_run_limit`) before execution (including pre-SSE checks) and manages run retention purges. | [postgres_store.py](src/finsight/enterprise/postgres_store.py), [routes.py](src/finsight/api/routes.py) |
| **Sanitized Audit Log & CLI Bootstrap** | Records every auth, key, document, quota, and purge event in `audit_events` with automatic secret/token redaction; includes idempotent tenant bootstrapper (`bootstrap_enterprise.py`) + **Workspace Admin** React console. | [bootstrap_enterprise.py](scripts/bootstrap_enterprise.py), [AdminPage.tsx](web/src/features/admin/AdminPage.tsx) |

<details>
<summary><strong>Inspect FinSight 3-Role RBAC Permission Matrix</strong></summary>

| Role | Granted Capabilities |
|---|---|
| **`viewer`** | Retrieval search (`retrieval:read`), evaluation read (`evaluation:read`), LLM catalog read (`gateway:read`), agent run read (`agents:read`), private document listing (`documents:read`) |
| **`analyst`** | All `viewer` permissions **+** SSE AI research chat (`gateway:chat`), agent run creation & cancellation (`agents:write`), evaluation judgments & runs (`evaluation:write`), private document upload (`documents:write`), trace/SLA dashboard read (`observability:read`) |
| **`admin`** | All `analyst` permissions **+** private document deletion (`documents:delete`), API key provisioning/rotation/revocation (`admin:keys`), org quota updates (`admin:quotas`), agent run purge (`admin:runs_purge`), audit log inspection (`admin:audit`), alert threshold & telemetry purge management (`observability:manage`) |

</details>

---

### 5. AI Observability, Tracing & Citation Quality

| Capability | What Was Built & What You Can Study | Key Files |
|---|---|---|
| **Correlation ID Propagation** | HTTP middleware propagates caller `X-Correlation-ID` / `X-Request-ID` or assigns a unique ID across logs, traces, error responses, and response headers. | [main.py](src/finsight/api/main.py), [context.py](src/finsight/observability/context.py) |
| **Nested Span TraceRecorder & OTLP** | Records hierarchical spans (API, retrieval, rerank, LLM attempt, provider fallback, calculator tool, citation validation) persisted to Postgres and optionally exported best-effort over OTLP HTTP (`/v1/traces`) + downloadable per trace (`/otlp`). | [context.py](src/finsight/observability/context.py), [postgres_store.py](src/finsight/observability/postgres_store.py) |
| **Deterministic Citation Validation** | Post-generation parser (`validate_citations`) checks every `[chunk_id]` reference against actually retrieved context, computing exact citation coverage `%` and flagging hallucinated IDs. | [citation_validator.py](src/finsight/observability/citation_validator.py) |
| **PII Redaction & Query Fingerprints** | Scrubs Bearer tokens, API keys, passwords, emails, and DSNs from span attributes while computing non-reversible query fingerprints (`redaction.py`). | [redaction.py](src/finsight/observability/redaction.py), [models.py](src/finsight/observability/models.py) |
| **SLA Alerts, Gantt Waterfall & Observability Lab** | Computes P50/P95 latency, error rate, fallback rate, token spend, and citation coverage per tenant; **Observability Lab** (`/observability`) adds interactive `[ID ...]` Citation Validation, PII Redaction diffing, and visual Gantt Span Waterfall inspection. | [service.py](src/finsight/observability/service.py), [ObservabilityPage.tsx](web/src/features/observability/ObservabilityPage.tsx), [observabilitySim.ts](web/src/features/observability/observabilitySim.ts) |

---

### 6. Production Infrastructure, Cloud IaC & DevSecOps

| Capability | What Was Built & What You Can Study | Key Files |
|---|---|---|
| **Supply-Chain & Image Hardening** | Universal `uv` lockfiles (`requirements.lock`, `requirements-api.lock` using CPU-only PyTorch with zero CUDA bloat), non-root UID `10001` slim images, SHA-256 digest-pinned base images, `pip uninstall -y pip`, `pip-audit`, and Trivy CI gates (`0` fixable CVEs). | [Dockerfile](Dockerfile), [web/Dockerfile](web/Dockerfile), [.github/workflows/ci.yml](.github/workflows/ci.yml), [pyproject.toml](pyproject.toml) |
| **Versioned SQL Migrations** | Forward-only `schema_migrations` tracker with SHA-256 checksum verification (`scripts/migrate.py` / `make migrate`), initializing all 11 baseline tables cleanly in a single PostgreSQL database (`finsight`). | [runner.py](src/finsight/migrations/runner.py), [0001_baseline.sql](src/finsight/migrations/sql/0001_baseline.sql), [migrate.py](scripts/migrate.py) |
| **Redis + RQ Async Worker Pool** | Offloads document ingestion and agent runs (`JOB_BACKEND=redis`) to a dedicated worker container (`finsight-worker`), with automatic inline thread-pool fallback when `JOB_BACKEND=inline`. | [queue.py](src/finsight/jobs/queue.py), [tasks.py](src/finsight/jobs/tasks.py), [worker.py](src/finsight/jobs/worker.py) |
| **Shared Rate Limiting (`429`)** | Per-principal (`finsight:rl:{org}:{actor}:{window}`) and anonymous login fixed-window limiter supporting `off`, `memory`, or `redis`, emitting standard `X-RateLimit-Limit`, `X-RateLimit-Remaining`, and `Retry-After` headers. | [rate_limit.py](src/finsight/api/rate_limit.py) |
| **Telemetry Collector + Jaeger** | `--profile observability` wires OpenTelemetry Collector (`4318`) forwarding OTLP spans directly into Jaeger all-in-one UI (`16686`). | [otel-collector.yaml](ops/otel-collector.yaml), [docker-compose.yml](docker-compose.yml) |
| **AWS / Floci Terraform IaC & Secrets** | Modular Terraform (`infra/terraform/`) provisioning S3 artifacts/backups buckets, Secrets Manager (`finsight/app`), RDS Postgres, and ElastiCache Redis—loaded on API startup via `load_startup_secrets()` and verified live on Floci (`--profile cloud`). | [secrets.py](src/finsight/config/secrets.py), [infra/terraform/rds.tf](infra/terraform/rds.tf), [infra/terraform/secrets.tf](infra/terraform/secrets.tf), [floci.tfvars](infra/terraform/envs/floci.tfvars) |
| **S3 Backups, k6 Benchmarks & Runbooks** | Encrypted/compressed `pg_dump` -> S3 upload with SHA-256 verification and PG 16/18 normalized restore (`ops/backup/`); `k6` load suite (`health`, `retrieval`, `agent_run`, `chat`); and 4 production runbooks (`deploy`, `rollback`, `backup-restore`, `secret-rotation`). | [s3_backup.py](ops/backup/s3_backup.py), [loadtest/k6/retrieval.js](loadtest/k6/retrieval.js), [LOAD_TEST_REPORT.md](docs/benchmarks/LOAD_TEST_REPORT.md), [deploy.md](docs/runbooks/deploy.md) |
| **Resilient One-Command Lifecycle** | `npm run up` / `up:local` / `up:build` / `down` / `down:deep` automate Docker startup, stale container cleanup, `.env` resolution, Floci Terraform provisioning, SQL migrations, idempotent auth bootstrap, and cache reclamation with multi-stage fallbacks. | [stack_up.sh](scripts/stack_up.sh), [stack_down.sh](scripts/stack_down.sh), [package.json](package.json) |

---

### 7. Developer Portals & Shared Design System

| Capability | What Was Built & What You Can Study | Key Files |
|---|---|---|
| **Enterprise Swagger UI (`/docs`)** | Custom FinSight Obsidian theme matching the React UI, persistent **Authorize** dialog for `BearerAuth` (JWT) + `ApiKeyAuth` (`X-API-Key`), hidden duplicate auth headers, realistic financial examples, standard error schemas, and request snippets. | [openapi.py](src/finsight/api/openapi.py), [schemas.py](src/finsight/api/schemas.py) |
| **3-Column ReDoc (`/redoc`)** | Branded three-panel API reference grouping all 9 domain tags into `Platform & Access`, `Intelligence & Retrieval`, and `Governance & Telemetry` via `x-tagGroups`. | [openapi.py](src/finsight/api/openapi.py), [auth.py](src/finsight/api/auth.py) |
| **Interactive Theme Workbook (`/docs/theme`)** | Live rendered design-system specification displaying every color swatch, typography specimen, HTTP method pill, and CSS custom property served directly from `configs/theme.json`. | [theme.py](src/finsight/api/theme.py), [theme.json](configs/theme.json) |

---

## FinSight Obsidian Design System

A single canonical token file ([theme.json](configs/theme.json)) drives **both** the React Workbench and the backend Swagger UI / ReDoc / Theme Workbook / README visuals, guarded by automated drift tests ([test_theme_workbook.py](tests/unit/test_theme_workbook.py)).

<p align="center">
  <img src="docs/assets/theme-strip.svg" alt="FinSight Obsidian Color Palette" width="100%" />
</p>

- **Typography Stack:** `Manrope` (geometric display headings) &middot; `DM Sans` (`14px` body & dense analytical controls) &middot; `DM Mono` (financial telemetry, tickers, HTTP verbs, and JSON payloads).
- **Sync Workflow:** Edit [theme.json](configs/theme.json) and run `npm run theme:sync` (backed by [sync_theme.py](scripts/sync_theme.py)) to regenerate [tokens.css](web/src/theme/tokens.css), [favicon.svg](web/public/favicon.svg), [readme-hero.svg](docs/assets/readme-hero.svg), and [theme-strip.svg](docs/assets/theme-strip.svg). See the full [Theme Workbook guide](docs/THEME_WORKBOOK.md).

---

## Quickstart & Live Entry Points

> **New to FinSight? Read the full [Step-by-Step Setup Guide (macOS & Windows)](docs/SETUP_GUIDE.md)** for exact minimum-vs-full installs, copy-paste `.env` profiles, Windows PowerShell/WSL2/Git Bash notes, and fresh-clone corpus population.
>
> - **Minimum tools (Handbook + all 6 offline Learning Labs, zero API keys):** **Git** + **Docker Desktop** (enable WSL 2 on Windows) -> `docker compose up -d`.
> - **Full Cloud + RBAC + Observability stack:** Add **Node.js 20+** and run `npm run up` in macOS Terminal, **WSL2 Ubuntu**, or **Git Bash** (no manual Postgres, Redis, Qdrant, Jaeger, or Terraform needed).
> - **Optional Local AI (Ollama):** Pull `bge-m3` + `gemma4:12b-mlx` on **Apple Silicon Macs**, or pull `qwen2.5:7b` / `gemma3:4b` and set `GENERATION_MODEL=qwen2.5:7b` in `.env` on **Windows & Intel Macs**.
> - **`.env` Profiles:** Copy `.env.example` to `.env`. Leave everything blank for Zero-Key mode (`AUTH_ENABLED=false`), OR set only `AUTH_ENABLED=true` + `AUTH_JWT_SECRET` (leave cloud DB/Redis/AWS variables blank so `npm run up` auto-wires Floci RDS & seeds starter accounts).
> - **Searchable Docs on Fresh Clones:** Vector/BM25 data folders are gitignored to keep cloning fast—all 6 simulators work immediately, and you can either upload a `.txt`/`.md`/`.pdf` in `/admin` (1 minute) or ingest SEC filings via `scripts/download_filings.py`, `scripts/ingest_filings.py`, and `scripts/build_bm25.py`.

### Option A — Full Cloud/Observability Stack via One Command (Recommended)

Requires Docker Desktop (with Ollama running on the host if using local LLM/embedding inference). On Windows, run `npm run up` inside **Git Bash** or **WSL2 Ubuntu** (or run `docker compose up -d` in PowerShell after `Copy-Item .env.example .env` for local 3-container mode).

```bash
# 1. Configure your .env (copy from .env.example; set AUTH_ENABLED=true & AUTH_JWT_SECRET to enable enterprise login)
cp .env.example .env

# 2. Bring up Floci (AWS S3/Secrets/RDS/ElastiCache) + Terraform + Migrations + Auth Bootstrap + RQ Worker + Jaeger + OTel + Qdrant + API + Web
npm run up

# Rebuild API, Worker & Web images after local edits and start
npm run up:build

# Lightweight 3-container mode (Qdrant + API + Web only)
npm run up:local

# Clean teardown + reclaim Docker build cache & dangling images
npm run down
# Deep teardown (also removes unused images; preserves ./data/qdrant_storage & host Postgres)
npm run down:deep
```

### Option B — Native Backend & Frontend Development

```bash
# Apply SQL migrations to local PostgreSQL (single `finsight` database)
PYTHONPATH=src .venv/bin/python scripts/migrate.py up

# Terminal 1: FastAPI backend (:8000)
PYTHONPATH=src .venv/bin/uvicorn finsight.api.main:app --reload --app-dir src

# Terminal 2: React Vite frontend (:5173)
cd web && npm install && npm run dev

# Terminal 3 (optional): RQ background worker when JOB_BACKEND=redis
PYTHONPATH=src .venv/bin/python -m finsight.jobs.worker
```

<details>
<summary><strong>Corpus Preparation, Seed Tenant Bootstrap & Backup Commands</strong></summary>

```bash
# Prepare sparse BM25 index & validate Qdrant alignment
python scripts/build_bm25.py --collection finsight_filings_module1_v2 --output data/processed/bm25_index.module1-v2.json
python scripts/validate_corpus.py --collection finsight_filings_module1_v2 --bm25 data/processed/bm25_index.module1-v2.json

# Run 4-mode retrieval benchmark (dense, sparse, hybrid, reranked)
python scripts/run_eval.py --dataset data/evaluation/queries.jsonl --output data/evaluation/reports/latest.json

# Seed initial organization & RBAC users in PostgreSQL
PYTHONPATH=src .venv/bin/python scripts/bootstrap_enterprise.py \
  --org-slug acme --org-name "Acme Capital" \
  --admin-email admin@acme.com --admin-password "..." \
  --create-api-key ci-runner

# Synchronize FinSight Obsidian theme assets across backend, frontend & README
npm run theme:sync
```

</details>

### Live Service Entry Points (`npm run up`)

| Service | URL | Notes |
|---|---|---|
| **Platform Handbook (Default Landing)** | <http://localhost:5174/> | Beginner book UI (no login needed; `/handbook` alias) |
| **Retrieval Lab Workbench** | <http://localhost:5174/retrieval> | Dedicated route for 4-mode search, Compare A vs B & Corpus Explorer (`5173` for native Vite) |
| **Workspace Sign-In** | <http://localhost:5174/login> | Tenant JWT login (`admin@acme.com`, `analyst@acme.com`, `viewer@acme.com`, `partner@northstar.com`) |
| **Swagger UI** | <http://localhost:8001/docs> | FinSight Obsidian OpenAPI 3.1 console (`BearerAuth` + `ApiKeyAuth`) |
| **ReDoc API Reference** | <http://localhost:8001/redoc> | 3-column dark specification grouped by domain |
| **Theme Workbook (Live)** | <http://localhost:8001/docs/theme> | Interactive palette, typography, badge & CSS token inspector |
| **Qdrant Dashboard** | <http://localhost:6333/dashboard> | Vector collection browser (`11,712` indexed chunks) |
| **Jaeger Distributed Traces** | <http://localhost:16686> | Live OTLP span inspection fed by OTel Collector (`4318`) |
| **Floci AWS Emulator** | <http://localhost:4566/_floci/health> | Local S3, Secrets Manager, RDS Postgres (`:7001`), Valkey Redis (`:6380`) |

---

## Verified Quality & Performance Scorecard

| Verification Suite | Scope | Latest Verified Result |
|---|---|---|
| **Backend Unit & Security (`pytest`)** | All unit + RBAC/tenant/rate-limit security suites | **240 passed, 13 skipped** &middot; **86.70%** branch-aware coverage (gate: `75.0%`) |
| **Live PostgreSQL Integration** | `agent_runs`, `enterprise`, `observability`, `migrations` | **5 passed** against single `finsight` DB (`11` tables, clean teardown) |
| **Frontend (`web/`)** | Prettier, Vitest coverage, `tsc -b`, Oxlint, Vite build | **17 files / 64 tests passed** &middot; **84.53% lines**, **82.61% stmts**, `0` lint/TS errors |
| **Security & Supply Chain** | `ruff check`, `pip-audit --no-deps`, Trivy FS & Docker images | **0** Ruff errors &middot; **0** Python CVEs &middot; **0** fixable `HIGH`/`CRITICAL` container CVEs |
| **k6 Load Benchmarks** | `k6 v0.57.0` on Apple M2 (`16 GiB`) | `health`: **547.56 req/s** (`p95=25.15 ms`, `0%` err) &middot; `retrieval`: **15.96 req/s** (`p95=167.63 ms`, `0%` err) &middot; `agent_run`: **4/4** passed |
| **4-Mode Retrieval Benchmark** | `13` reviewed queries, `219` passage qrels (`0` errors) | `dense` Recall@10 **0.7267** &middot; `reranked` MRR **0.7857** &middot; `hybrid` MRR **0.6768** |

```bash
# Run full backend & frontend verification locally
make test-coverage
cd web && npm ci && npm run format:check && npm run test:coverage && npm run typecheck && npm run lint && npm run build
```

---

## Documentation & Learning Map

| Category | Document | Focus |
|---|---|---|
| **Overview & Learning** | [Setup Guide (macOS &amp; Windows)](docs/SETUP_GUIDE.md) &middot; [Learning Path &amp; Spec Kit](docs/LEARNING_PATH.md) &middot; [Learning Notebook](docs/LEARNING_NOTEBOOK.md) &middot; [Current State](docs/CURRENT_STATE.md) &middot; [Architecture Roadmap](docs/EXECUTION_PLAN.md) &middot; [Architecture](docs/ARCHITECTURE.md) | Step-by-step macOS/Windows installation, `.env` profiles, study order, beginner lessons, and architecture |
| **Capability Deep Dives** | [Advanced Retrieval](docs/guides/ADVANCED_RETRIEVAL.md) &middot; [AI Gateway](docs/guides/MULTI_PROVIDER_GATEWAY.md) &middot; [Controlled Agents](docs/guides/CONTROLLED_AGENT_RUNTIME.md) &middot; [Enterprise Security](docs/guides/ENTERPRISE_BACKEND.md) &middot; [AI Observability](docs/guides/AI_OBSERVABILITY.md) &middot; [Prod Infrastructure](docs/guides/PRODUCTION_INFRASTRUCTURE.md) | Implementation walkthroughs, tradeoffs, and verification per pillar |
| **Spec Kit Specifications** | [004 Agents](specs/004-controlled-agent-runtime/spec.md) &middot; [005 Enterprise](specs/005-enterprise-backend/spec.md) &middot; [006 Observability](specs/006-ai-observability/spec.md) &middot; [007 Prod Infra](specs/007-production-infrastructure/spec.md) &middot; [008 Retrieval Lab](specs/008-educational-retrieval-lab/spec.md) &middot; [009 Platform Handbook](specs/009-public-platform-handbook/spec.md) &middot; [010 Evaluation Lab](specs/010-evaluation-learning-lab/spec.md) &middot; [011 Gateway &amp; Agent Labs](specs/011-gateway-and-agent-labs/spec.md) &middot; [012 Observability &amp; Security Labs](specs/012-observability-and-enterprise-labs/spec.md) &middot; [014 Retrieval Overhaul &amp; Faithfulness](specs/014-retrieval-overhaul-and-faithfulness/spec.md) | Formal feature specs, contracts, data models, and quickstarts |
| **Governance, Ops & ADRs** | [Agent Rules](AGENTS.md) &middot; [Contributing](CONTRIBUTING.md) &middot; [Theme Workbook](docs/THEME_WORKBOOK.md) &middot; [Load Test Report](docs/benchmarks/LOAD_TEST_REPORT.md) &middot; [CI &amp; PR Rules](docs/CI_AND_PULL_REQUESTS.md) &middot; [ADRs](docs/adr/README.md) | Coding rules, design system, k6 benchmarks, branch policies, and ADRs |
| **Production Runbooks** | [Deploy](docs/runbooks/deploy.md) &middot; [Rollback](docs/runbooks/rollback.md) &middot; [Backup & Restore](docs/runbooks/backup-restore.md) &middot; [Secret Rotation](docs/runbooks/secret-rotation.md) | Operational procedures for Compose, migrations, and S3 recovery |

---

## Guiding Principles

- **Evidence before confident answers** — abstain or flag missing support rather than hallucinating metrics.
- **Deterministic code for arithmetic, RBAC, and citations** — financial ratios, permissions, and `[chunk_id]` checks never rely on prompt heuristics.
- **Evaluate every layer on versioned, reviewed data** — retrieval quality, latency/cost SLAs, and load thresholds are measured continuously.
- **Treat filings and LLM output as untrusted input** — sanitize, validate, and isolate tenant boundaries by default.
- **Replaceable interfaces without premature microservices** — adapters keep Qdrant, PostgreSQL, Redis, LLM providers, and AWS/Floci swappable behind clean contracts.

---

## Author Recognition & Educational License

**Created & Architected by Arjun Chauhan**

- **GitHub:** <https://github.com/RockstArjun>
- **LinkedIn:** <https://www.linkedin.com/in/rockstarjun/>
- **Notice File:** [NOTICE](NOTICE)

### License Summary (Educational & Non-Commercial Only)

This project is open-sourced under the **[FinSight Educational & Non-Commercial Software License](LICENSE)** strictly for learning, academic instruction, portfolio demonstration, and spec-driven AI engineering study:

- **Permitted:** Forking, cloning, studying, running locally, modifying, and teaching in non-commercial settings with intact attribution (`LICENSE` + `NOTICE` + links to Arjun Chauhan's GitHub & LinkedIn).
- **Restricted:** Commercial deployment, SaaS hosting, paid consulting deliverables, or resale require prior written permission from **Arjun Chauhan**.
