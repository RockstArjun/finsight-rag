# FinSight Beginner Setup & Cross-Platform Onboarding Guide (macOS & Windows)

> **Goal of this guide:** Anyone cloning FinSight for the first time on **macOS** or **Windows** should be able to go from a fresh terminal to a running workspace—including every Learning Lab, PostgreSQL starter account, and optional SEC corpus—without hunting through code or guessing `.env` settings.

**Created & Architected by Arjun Chauhan** — [GitHub `@RockstArjun`](https://github.com/RockstArjun) · [LinkedIn `/in/rockstarjun`](https://www.linkedin.com/in/rockstarjun/) · Licensed under the [FinSight Educational & Non-Commercial Software License](../LICENSE) ([NOTICE](../NOTICE)).

---

## 1. Choose Your Setup Tier (Minimum vs. Full)

You do **not** need an OpenAI, Anthropic, or Google API key to study FinSight, and you do **not** need to install PostgreSQL, Redis, Qdrant, Jaeger, OpenTelemetry Collector, Terraform, or AWS CLI manually—Docker runs all of them cleanly for you.

| Tier | What You Unlock | Required on **macOS** | Required on **Windows** |
| :--- | :--- | :--- | :--- |
| **Tier 1 — Absolute Minimum** *(Zero keys, zero Python/DB setup)* | **Platform Handbook** (`/`), all **6 offline Learning Lab simulators**, interactive **Swagger UI** (`/docs`), **ReDoc** (`/redoc`), and **Theme Workbook** (`/docs/theme`) | **Git** + **Docker Desktop** | **Git for Windows** + **Docker Desktop (WSL 2 enabled)** |
| **Tier 2 — Full Cloud & Observability Stack** (`npm run up`) | Everything in Tier 1 **+** **Floci AWS** (S3 + Secrets Manager), **Terraform** provisioning, **RDS PostgreSQL (`:7001`)**, **Valkey Redis (`:6380`)**, **RQ Worker**, **Jaeger (`:16686`)**, **OpenTelemetry Collector**, full RBAC & 4 auto-seeded starter logins | Tier 1 + **Node.js 20+** *(Bash is built-in; allocate **8 GB+ RAM** in Docker Desktop)* | Tier 1 + **Node.js 20+** + **WSL2 Ubuntu** *(recommended)* or **Git Bash** *(allocate **8 GB+ RAM** in Docker Desktop)* |
| **Tier 3 — Optional Free Local AI** *(Zero cloud cost)* | Live **Dense**, **Hybrid (RRF)**, and **Cross-Encoder Reranked** search + live local LLM streaming chat and bounded agent runs | **Ollama** + `ollama pull bge-m3` + `gemma4:12b-mlx` *(Apple Silicon M-series)* or `qwen2.5:7b` *(Intel Mac)* | **Ollama** + `ollama pull bge-m3` + `qwen2.5:7b` *(or `gemma3:4b`)* |
| **Tier 4 — Optional Native Dev & Full SEC Corpus Ingestion** | Download & embed real SEC `10-K`/`10-Q` filings locally, build BM25 snapshots, run FastAPI/Vite natively, and execute local `pytest` / `vitest` test suites | **Python 3.11+** + **Node.js 20+** | **Python 3.11+** + **Node.js 20+** |

> **Important Note on Apple Silicon vs. Windows/Intel Ollama Models:**
> `.env.example` defaults `GENERATION_MODEL` to `gemma4:12b-mlx`, which uses Apple Silicon's MLX runtime. **Windows users and Intel Mac users MUST pull a standard GGUF model** such as `qwen2.5:7b` or `gemma3:4b` and set `GENERATION_MODEL=qwen2.5:7b` in `.env`. Without Ollama running, **BM25 (`sparse`) retrieval and all 6 offline Learning Lab simulators still work immediately!**

---

## 2. Step-by-Step Software Installation

Follow the column for your operating system. Skip Tier 3 or Tier 4 tools if you only want Tier 1 or Tier 2 first.

### Step 2.1 — Install Git, Docker Desktop & Node.js

#### macOS (Terminal)

1. Install **Homebrew** (if not installed) from <https://brew.sh>.
2. Install Git, Node.js 20+, and Docker Desktop:

```bash
brew install git node
brew install --cask docker
```

3. Open **Docker.app** from `/Applications`, finish first-run setup, and under **Settings -> Resources**, set Memory to **8 GB+** if using `npm run up`.

#### Windows 10 / 11 (PowerShell as Administrator)

1. Install **WSL 2 (Ubuntu)** if you have never enabled it:

```powershell
wsl --install
```

*(Restart Windows if prompted, then open **Ubuntu** once to finish creating your Linux username/password.)*

2. Install **Git for Windows** (includes **Git Bash**) and **Node.js LTS (20+)**:

```powershell
winget install Git.Git
winget install OpenJS.NodeJS.LTS
```

3. Download and install **Docker Desktop for Windows** from <https://www.docker.com/products/docker-desktop/>.
4. Open **Docker Desktop -> Settings -> General** and confirm **"Use the WSL 2 based engine"** is checked.
5. Under **Settings -> Resources**, allocate **8 GB+ RAM** for the full Cloud + Jaeger + Qdrant stack (4 GB is enough for Tier 1 `docker compose up -d`).

> **Which terminal should Windows users run commands in?**
> - For **Tier 1 (`docker compose up -d`)**: regular **PowerShell** works cleanly.
> - For **Tier 2 (`npm run up` / `npm run down`)**: run inside **Git Bash** (installed with Git for Windows) or **WSL2 Ubuntu**, because `package.json` invokes `bash scripts/stack_up.sh`. Plain `cmd.exe` will not execute `.sh` scripts.

---

### Step 2.2 — (Optional) Install Ollama for Free Local AI Models

#### macOS

```bash
brew install ollama
ollama serve          # keep running in its own terminal, or launch Ollama.app
ollama pull bge-m3    # 1024-dim embeddings (Dense / Hybrid / Reranked search)

# Apple Silicon (M1 / M2 / M3 / M4):
ollama pull gemma4:12b-mlx

# Intel Mac (x86_64):
ollama pull qwen2.5:7b
```

#### Windows (PowerShell)

```powershell
winget install Ollama.Ollama
ollama pull bge-m3
ollama pull qwen2.5:7b   # or: ollama pull gemma3:4b
```

*(Ollama on Windows installs as a background tray service listening on `http://localhost:11434`. Inside Docker containers, FinSight automatically talks to it via `http://host.docker.internal:11434`.)*

---

### Step 2.3 — (Optional) Install Python 3.11+ (Native Dev, SEC Ingestion & Offline Tests)

Only needed if you want to download/ingest raw SEC `10-K` filings locally or run `pytest`, `ruff`, and native `uvicorn`:

- **macOS:** `brew install python@3.11`
- **Windows:** `winget install Python.Python.3.11`

Verify what you installed before cloning:

```bash
# macOS / Git Bash / WSL2
git --version
docker info --format '{{.ServerVersion}}'
node -v
```

```powershell
# Windows PowerShell
git --version
docker info --format '{{.ServerVersion}}'
node -v
```

---

### Step 2.4 — Clone the Repository

#### macOS / WSL2 / Git Bash

```bash
git clone https://github.com/RockstArjun/finsight-rag.git
cd finsight-rag
```

#### Windows WSL2 Drive Path Tip

If you cloned into `C:\Users\<you>\finsight-rag` on Windows and open **WSL2 Ubuntu**, enter that folder quickly with:

```bash
cd /mnt/c/Users/<your-windows-username>/finsight-rag
```

---

## 3. Configure `.env` Without Guesswork

First copy the template into your local `.env` (`.env` is gitignored so your secrets stay local):

- **macOS / Git Bash / WSL2:**

```bash
cp .env.example .env
```

- **Windows PowerShell:**

```powershell
Copy-Item .env.example .env
```

Pick one of the three profiles below and update `.env` with any text editor. **Every cloud/database/Redis variable at the bottom of `.env.example` should stay blank when running `npm run up`!**

### Profile A — Zero-Key Fast Start (Recommended First Run)

Leave `.env` completely unchanged (`AUTH_ENABLED=false`, everything else blank/default).

- Opens the Platform Handbook and all **6 interactive Learning Labs** immediately with zero login prompts and zero API keys.
- Safe for local single-user exploration (`viewer`/`analyst`/`admin` permissions are granted to the built-in local dev principal).

### Profile B — Full Enterprise Auth, RBAC & Multi-Tenancy (`npm run up`)

Open `.env` and change **only 2 values**:

```env
AUTH_ENABLED=true
AUTH_JWT_SECRET=<paste-64-char-hex-secret-here>
```

Generate your random secret cleanly:

- **macOS / Git Bash / WSL2:**

```bash
openssl rand -hex 32
```

- **Windows PowerShell:**

```powershell
-join ((1..32) | ForEach-Object { '{0:x2}' -f (Get-Random -Max 256) })
```

> **Leave these BLANK when using `npm run up`:**
> `AGENT_RUN_DATABASE_URL`, `DOCKER_AGENT_RUN_DATABASE_URL`, `ENTERPRISE_DATABASE_URL`, `DOCKER_ENTERPRISE_DATABASE_URL`, `OBSERVABILITY_DATABASE_URL`, `DOCKER_OBSERVABILITY_DATABASE_URL`, `REDIS_URL`, `DOCKER_REDIS_URL`, `SECRETS_MANAGER_SECRET_ID`, `AWS_ENDPOINT_URL`, `DOCKER_AWS_ENDPOINT_URL`, `S3_ARTIFACTS_BUCKET`, `S3_BACKUPS_BUCKET`.
> Why? `scripts/stack_up.sh` launches Floci AWS, provisions RDS Postgres (`:7001`), Valkey Redis (`:6380`), S3 buckets, and Secrets Manager (`finsight/app`) via Terraform, applies SQL migrations (`finsight` database, 11 tables), and automatically seeds the 4 starter accounts!

### Profile C — Live LLM Provider (Optional, Pick One)

- **Free Local Ollama (Default):**

  ```env
  AI_DEFAULT_PROVIDER=ollama
  OLLAMA_BASE_URL=http://localhost:11434
  # Apple Silicon Mac:
  GENERATION_MODEL=gemma4:12b-mlx
  # Windows / Intel Mac (replace above line):
  # GENERATION_MODEL=qwen2.5:7b
  ```

- **OpenAI:**

  ```env
  AI_DEFAULT_PROVIDER=openai
  OPENAI_MODEL=gpt-6-luna
  OPENAI_API_KEY=sk-...
  ```

- **Anthropic Claude:**

  ```env
  AI_DEFAULT_PROVIDER=anthropic
  ANTHROPIC_MODEL=claude-sonnet-5
  ANTHROPIC_API_KEY=sk-ant-...
  ```

- **Google Gemini:**

  ```env
  AI_DEFAULT_PROVIDER=gemini
  GEMINI_MODEL=gemini-3.8-flash
  GOOGLE_API_KEY=AIza...
  ```

  *(Note: FinSight's Gemini adapter reads `GOOGLE_API_KEY`, matching `src/finsight/llm/config.py`. Optional automatic failover can be enabled with `AI_MAX_ATTEMPTS=2` and `AI_FALLBACK_PROVIDER=anthropic`.)*

---

### Complete `.env` Reference Table

| Variable | Default in `.env.example` | What to Put / When to Change |
| :--- | :--- | :--- |
| `FINSIGHT_ENV` | `development` | Keep `development` locally so startup seeds the 4 practice accounts; set `production` in real deployments to disable demo seeding |
| `FINSIGHT_AUTO_SEED_DEMO_USERS` | `true` | Keep `true` for starter logins; set `false` to skip automatic starter account creation |
| `AUTH_ENABLED` | `false` | Set `true` to enforce JWT / API key login, RBAC scopes, quotas, and tenant isolation |
| `AUTH_JWT_SECRET` | *(empty)* | **Required when `AUTH_ENABLED=true`**: paste any random 32+ char secret (never commit it) |
| `AUTH_JWT_TTL_SECONDS` | `28800` | Session length in seconds (`28800` = 8 hours) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Used by native host scripts; Docker containers automatically override this to `http://host.docker.internal:11434` |
| `GENERATION_MODEL` | `gemma4:12b-mlx` | Apple Silicon Mac default. Change to `qwen2.5:7b` or `gemma3:4b` on Windows / Intel Mac |
| `EMBEDDING_MODEL` | `bge-m3` | 1024-dim Ollama embedding model (`ollama pull bge-m3`) |
| `RERANKER_MODEL` | `BAAI/bge-reranker-v2-m3` | HuggingFace cross-encoder reranker (`reranked` mode) |
| `AI_DEFAULT_PROVIDER` | `ollama` | `ollama`, `openai`, `anthropic`, or `gemini` |
| `AI_MAX_ATTEMPTS` | `1` | Retry attempts (`1`–`5`) before failing over |
| `AI_FALLBACK_PROVIDER` | *(empty)* | Optional secondary provider (different from `AI_DEFAULT_PROVIDER`) |
| `AI_PRICING_PATH` | `configs/pricing.yaml` | YAML token pricing sheet used by AI Gateway & Lab estimator |
| `QDRANT_URL` | `http://localhost:6333` | Host Qdrant URL (Docker Compose overrides internal API link to `http://qdrant:6333`) |
| `QDRANT_COLLECTION` | `finsight_filings_module1_v2` | Matches `docker-compose.yml` (`DOCKER_QDRANT_COLLECTION` default) |
| `QDRANT_VECTOR_DIM` | `1024` | Must match `bge-m3` vector size (`1024`) |
| `BM25_INDEX_PATH` | `data/processed/bm25_index.module1-v2.json` | Host path to sparse JSON BM25 snapshot |
| `AGENT_RUN_DATABASE_URL` / `DOCKER_*` | *(empty)* | **Leave blank** for `npm run up` (Floci RDS) or in-memory local mode; set only if connecting to your own external PostgreSQL `finsight` DB |
| `ENTERPRISE_DATABASE_URL` / `DOCKER_*` | *(empty)* | **Leave blank** for `npm run up` (Floci RDS) |
| `OBSERVABILITY_DATABASE_URL` / `DOCKER_*` | *(empty)* | **Leave blank** for `npm run up` (Floci RDS) |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | *(empty)* | **Leave blank** (`npm run up` wires `http://otel-collector:4318/v1/traces`) |
| `JOB_BACKEND` / `RATE_LIMIT_BACKEND` | `inline` / `memory` | **Leave as default** (`npm run up` switches both to `redis` automatically) |
| `RATE_LIMIT_PER_MINUTE` | `60` | Fixed-window request cap per principal per minute |
| `REDIS_URL` / `DOCKER_REDIS_URL` | *(empty)* | **Leave blank** (`npm run up` injects Floci Valkey Redis) |
| `SECRETS_MANAGER_SECRET_ID` / `*AWS*` | *(empty)* | **Leave blank** (`npm run up` injects `finsight/app` from Floci) |
| `S3_ARTIFACTS_BUCKET` / `S3_BACKUPS_BUCKET` | *(empty)* | **Leave blank** unless testing custom buckets directly |
| `LOG_LEVEL`, `CORS_ORIGINS`, `VITE_PROXY_TARGET` | `INFO`, `http://localhost:5173`, `http://localhost:8000` | Used for native Vite + Uvicorn local dev; safe to leave untouched |

---

## 4. Launch, Verify & Auto-Seeded Starter Logins

### Start FinSight

- **Full Cloud + Observability + Floci + RQ Worker Stack (macOS Terminal, Windows Git Bash, or WSL2 Ubuntu):**

```bash
npm run up
```

*(First launch builds the Python API and React frontend images and runs Terraform against Floci—typically 2–5 minutes once Docker caches layers. Subsequent starts take seconds. Use `npm run up:build` whenever you pull new code or edit files.)*

- **Lightweight 3-Container Mode (`qdrant + api + web` only — zero Floci/Jaeger/Redis overhead):**

```bash
# macOS / Git Bash / WSL2:
npm run up:local

# Or from plain Windows PowerShell (no Bash or Node.js required!):
docker compose up -d
```

### Verify Health Endpoint

Wait for startup to complete, then verify the API:

- **macOS / Git Bash / WSL2:**

```bash
curl -s http://127.0.0.1:8001/api/v1/health | python3 -m json.tool
```

- **Windows PowerShell:**

```powershell
Invoke-RestMethod http://127.0.0.1:8001/api/v1/health
```

Look for `"status": "ok"` and (when `AUTH_ENABLED=true` in Full Cloud mode) `"demo_accounts_seeded": true`.

### Live URLs

| Screen / Service | URL | Auth Needed? | What You Can Do |
| :--- | :--- | :--- | :--- |
| **Platform Handbook** | <http://localhost:5174/> | **No** | Interactive textbook, Mermaid diagrams, Folder Map, starter credentials, sound toggle |
| **Retrieval Lab** | <http://localhost:5174/retrieval> | When `AUTH_ENABLED=true` | Compare Dense / Sparse BM25 / Hybrid RRF / Cross-Encoder + Strategy Compare A vs B |
| **Evaluation Learning Lab** | <http://localhost:5174/evaluation> | When `AUTH_ENABLED=true` | Offline Metric Playground (`Recall@5`, `MRR`, `nDCG@5`), grading rubric, benchmark explorer |
| **AI Gateway Lab** | <http://localhost:5174/gateway> | When `AUTH_ENABLED=true` | Grounded SSE chat, live frame timeline, failover/billing guard simulator, cost calculator |
| **Controlled Agent Lab** | <http://localhost:5174/agents> | When `AUTH_ENABLED=true` | Clickable state machine, 4 replayable runs, deterministic Python math vs LLM tester |
| **AI Observability Lab** | <http://localhost:5174/observability> | When `AUTH_ENABLED=true` | Interactive Citation Validator, PII Redaction diff, Gantt Span Waterfall, live SLA alerts |
| **Enterprise & Security Lab** | <http://localhost:5174/admin> | When `AUTH_ENABLED=true` | 16-scope RBAC tester, cross-tenant Qdrant isolation demo, SHA-256 key rotation, private docs |
| **Workspace Sign-In** | <http://localhost:5174/login> | When `AUTH_ENABLED=true` | Sign in with one of the 4 starter accounts below |
| **Swagger UI / ReDoc / Theme** | <http://localhost:8001/docs> · [/redoc](http://localhost:8001/redoc) · [/docs/theme](http://localhost:8001/docs/theme) | Try-it routes respect `AUTH_ENABLED` | Obsidian-styled OpenAPI 3.1 console, grouped API specs, live `configs/theme.json` spec |
| **Qdrant Dashboard** | <http://localhost:6333/dashboard> | No | Inspect embedded vectors and document payloads |
| **Jaeger Distributed Traces** | <http://localhost:16686> | No | View live OTLP trace waterfalls (`npm run up` / observability profile) |
| **Floci AWS Emulator** | <http://localhost:4566/_floci/health> | No | Local S3, Secrets Manager, RDS Postgres (`:7001`), Valkey Redis (`:6380`) |

### 4 Auto-Seeded Starter Accounts (When `AUTH_ENABLED=true` on `npm run up`)

| Organization | Role | Email | Password |
| :--- | :--- | :--- | :--- |
| `acme` (`Acme Capital`) | `admin` | `admin@acme.com` | `AdminPass123!` |
| `acme` (`Acme Capital`) | `analyst` | `analyst@acme.com` | `AnalystPass123!` |
| `acme` (`Acme Capital`) | `viewer` | `viewer@acme.com` | `ViewerPass123!` |
| `northstar` (`Northstar Partners`) | `admin` | `partner@northstar.com` | `PartnerPass123!` |

### Clean Shutdown & Disk Cache Reclaim

```bash
# macOS / Git Bash / WSL2:
npm run down        # destroys Floci Terraform state, stops Compose containers, prunes dangling cache
npm run down:deep   # also removes unused Docker images (keeps ./data/qdrant_storage & host Postgres)

# Plain Windows PowerShell (local mode):
docker compose --profile cloud --profile observability --profile worker down --remove-orphans
```

---

## 5. Populating Searchable Documents on a Fresh Clone

To keep the Git repository lightweight, `./data/qdrant_storage` and `data/processed/bm25_index*.json` are **gitignored**. Only the benchmark evaluation queries (`data/evaluation/queries.jsonl` and `data/golden_eval_set.jsonl`) live in Git.

- **What works right out of the box with 0 indexed SEC filings:**
  - The full **Platform Handbook** (`/`)
  - All **6 interactive offline Learning Lab simulators** (Metric Playground, Gateway Failover/Cost Simulator & Offline Demo Stream, Agent State Machine & Calculators, Citation Validator & PII Redactor, 16-Scope RBAC & Key Rotation Demos)
  - Multi-tenant Authentication, Audit Logs, Swagger UI, ReDoc, Jaeger, and Floci AWS.
- **To test live retrieval & grounded chat on real documents, pick either path below:**

### Path A — Fastest (1 Minute, Zero Python Needed): Upload Private Docs in `/admin`

1. Open <http://localhost:5174/admin> (or sign in as `analyst@acme.com` / `admin@acme.com` if `AUTH_ENABLED=true`).
2. Upload any `.txt`, `.md`, or `.pdf` financial memo or report in the **Private Documents** uploader.
3. FinSight chunks it immediately and stores tenant-tagged vectors/tokens (using BM25 even without Ollama, or both Qdrant + BM25 if Ollama `bge-m3` is running).
4. Jump to `/retrieval` (`sparse` or `hybrid`) or `/gateway` to search and chat against your document right away!

### Path B — Full SEC 10-K / 10-Q Corpus Pipeline (Python 3.11+ & Ollama `bge-m3`)

Ensure Qdrant (`:6333`) and Ollama (`bge-m3`) are running, then create a Python virtual environment and run the ingestion pipeline:

#### macOS / Linux / WSL2

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.lock
pip install -e . --no-deps
```

#### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.lock
pip install -e . --no-deps
```

*(Note: Because `requirements-api.lock` uses CPU PyTorch on Linux Docker builds, host venvs install cleanly with `pip install -r requirements.txt` or `pip install -e ".[dev]"` if `requirements.lock` contains platform-specific pins on Windows. Also if you use `scripts/download_filings.py`, update `set_identity("Your Name your-email@domain.com")` on line 5 first to satisfy SEC EDGAR's User-Agent policy, and install `edgartools` via `pip install edgartools` if downloading directly from EDGAR.)*

Then download/place `.html` or `.pdf` filings in `data/raw/` and build both indexes:

```bash
# 1. (Optional) Download public SEC 10-K & 10-Q HTML filings into data/raw/
python scripts/download_filings.py

# 2. Parse, chunk (table-safe), embed with bge-m3, and upsert into Qdrant collection
QDRANT_COLLECTION=finsight_filings_module1_v2 python scripts/ingest_filings.py --ticker AAPL --form 10-K
# Or ingest every file in data/raw/:
# QDRANT_COLLECTION=finsight_filings_module1_v2 python scripts/ingest_filings.py --all

# 3. Build aligned zero-pickle JSON BM25 snapshot
python scripts/build_bm25.py \
  --collection finsight_filings_module1_v2 \
  --output data/processed/bm25_index.module1-v2.json

# 4. Verify 1:1 Qdrant <-> BM25 ID alignment
python scripts/validate_corpus.py \
  --collection finsight_filings_module1_v2 \
  --bm25 data/processed/bm25_index.module1-v2.json
```

In Windows PowerShell, set `QDRANT_COLLECTION` on its own line before `python`:

```powershell
$env:QDRANT_COLLECTION = "finsight_filings_module1_v2"
python scripts/ingest_filings.py --ticker AAPL --form 10-K
python scripts/build_bm25.py --collection finsight_filings_module1_v2 --output data/processed/bm25_index.module1-v2.json
```

---

## 6. Native Development Mode & Running Tests Offline

Both test suites run **100% offline** (no Docker, PostgreSQL, Qdrant, Ollama, or API keys needed):

```bash
# Backend coverage + Ruff lint (macOS / WSL2 — Python venv active):
make test-coverage
ruff check src/finsight

# Windows PowerShell equivalent:
$env:PYTHONPATH = "src"
pytest -q --cov=src/finsight --cov-branch --cov-report=term-missing

# Frontend audit, formatting, Vitest coverage, typecheck, lint & production build (macOS & Windows):
cd web
npm ci
npm run format:check
npm run test:coverage
npm run typecheck
npm run lint
npm run build
```

To run the servers natively with hot-reload:

```bash
# Terminal 1 — FastAPI (:8000):
PYTHONPATH=src uvicorn finsight.api.main:app --reload --app-dir src

# Terminal 2 — React Vite (:5173):
cd web && npm run dev
```

*(On Windows PowerShell use `$env:PYTHONPATH = "src"; uvicorn finsight.api.main:app --reload --app-dir src`.)*

---

## 7. Quick Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| **`npm run up` fails with `'bash' is not recognized`** | Ran inside Windows `cmd.exe` or PowerShell without Git Bash/WSL2 | Run `npm run up` inside **Git Bash** or **WSL2 Ubuntu**, or use `docker compose up -d` directly in PowerShell |
| **`model 'gemma4:12b-mlx' not found` / MLX error** | Windows or Intel Mac cannot run Apple Silicon MLX builds | `ollama pull qwen2.5:7b` (or `gemma3:4b`) and set `GENERATION_MODEL=qwen2.5:7b` in `.env` |
| **`503 Service Unavailable` on Dense/Hybrid/Reranked retrieval** | Host Ollama (`:11434`) is off or `bge-m3` not pulled | Run `ollama serve` & `ollama pull bge-m3`—or click **"Switch to BM25 (works without Ollama)"** in the UI |
| **`401 Unauthorized` on `admin@acme.com` after rebuilding `web`** | Running bare `docker compose up -d web` triggered `depends_on: api` and recreated `finsight-api` without `SECRETS_MANAGER_SECRET_ID` | Always run `npm run up:build`, or `docker compose up -d --no-deps --build web` for UI-only rebuilds |
| **Ports `5174`, `8001`, `6333`, or `4566` already in use** | Stale FinSight containers or another local app | Run `npm run down` first, then `npm run up` |
| **Docker runs out of memory on Floci + Jaeger + Qdrant** | Default Docker Desktop VM RAM is too small (e.g. 2–4 GB) | Raise Docker Desktop **Settings -> Resources -> Memory** to **8 GB+** or use `npm run up:local` |
| **`AUTH_ENABLED=true` error: `AUTH_JWT_SECRET must be set`** | `AUTH_JWT_SECRET` left empty in `.env` | Generate a 64-char hex secret (`openssl rand -hex 32`) and paste it into `.env`, then restart `npm run up` |
