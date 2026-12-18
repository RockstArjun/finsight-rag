# FinSight — Financial Research Intelligence Platform

FinSight is an evolving portfolio project for researching public-company filings with evidence-backed answers. The project is being developed in six staged modules, starting with retrieval quality and progressing toward provider reliability, controlled workflows, tenant security, observability, and deployment.

> **Current state:** All six planned modules (Modules 1–6) are implemented: retrieval workbench and evaluation (Module 1), local-first multi-provider AI gateway (Module 2), bounded agent runtime with PostgreSQL durable run storage (Module 3), multi-tenant enterprise authentication/RBAC/quotas/audit (Module 4), end-to-end AI observability with tracing, citation validation, and alerting (Module 5), and production infrastructure with lockfiles, security scans, SQL migrations, Redis/RQ workers, shared rate limiting, OTel/Jaeger, k6 benchmarks, S3 backups, and Floci/Terraform provisioning (Module 6). See [current state](docs/CURRENT_STATE.md) and the module-specific guides for limitations.

## Product goal

Help financial analysts find, compare, and calculate facts from company filings, while showing the evidence and calculation behind each answer. FinSight is an analyst research aid, not an investment adviser or an execution/trading system.

Initial scope: public SEC filings for a curated company set. Private-document ingestion, real-time market data, production multi-tenant hosting, and investment recommendations are out of scope until explicitly specified.

## Six modules

1. [Advanced Retrieval Engine](docs/EXECUTION_PLAN.md#module-1--advanced-retrieval-engine)
2. [Multi-Provider AI Gateway](docs/EXECUTION_PLAN.md#module-2--multi-provider-ai-gateway)
3. [Controlled Agent Runtime](docs/EXECUTION_PLAN.md#module-3--controlled-agent-runtime)
4. [Enterprise Backend](docs/EXECUTION_PLAN.md#module-4--enterprise-backend)
5. [AI Observability](docs/EXECUTION_PLAN.md#module-5--ai-observability)
6. [Production Infrastructure](docs/EXECUTION_PLAN.md#module-6--production-infrastructure)

Each module has a problem statement, bounded scope, learning outcomes, and evidence of completion. Modules are sequential; we will not add infrastructure or agents without a product need and a way to evaluate the result.

## Documentation

- [Business and product requirements](docs/PRODUCT_REQUIREMENTS.md)
- [Execution plan and module acceptance criteria](docs/EXECUTION_PLAN.md)
- [Module 1 detailed retrieval plan](docs/modules/MODULE_1_ADVANCED_RETRIEVAL.md)
- [Module 2 gateway plan and implementation](docs/modules/MODULE_2_MULTI_PROVIDER_GATEWAY.md)
- [Module 3 controlled agent runtime](docs/modules/MODULE_3_CONTROLLED_AGENT_RUNTIME.md)
- [Module 4 enterprise backend](docs/modules/MODULE_4_ENTERPRISE_BACKEND.md)
- [Module 5 AI observability](docs/modules/MODULE_5_AI_OBSERVABILITY.md)
- [Module 6 production infrastructure](docs/modules/MODULE_6_PRODUCTION_INFRASTRUCTURE.md)
- [Module 3 feature specification](specs/004-controlled-agent-runtime/spec.md)
- [Module 4 feature specification](specs/005-enterprise-backend/spec.md)
- [Module 5 feature specification](specs/006-ai-observability/spec.md)
- [Module 6 feature specification](specs/007-production-infrastructure/spec.md)
- [Current implementation assessment](docs/CURRENT_STATE.md)
- [CI, pull request, and branch rules guide](docs/CI_AND_PULL_REQUESTS.md)
- [Industry landscape](docs/INDUSTRY_LANDSCAPE.md)
- [Portfolio and public showcase plan](docs/PORTFOLIO_SHOWCASE_PLAN.md)
- [Target architecture and repository structure](docs/ARCHITECTURE.md)
- [Architecture decision records](docs/adr/README.md)
- [Project blueprint](PROJECT_BLUEPRINT.md)
- [Agent workflow specification](AGENT_SPECIFICATIONS.md) (design intent; see current-state notes for implementation status)

## Repository structure

The current tree is documented separately from the proposed target tree in [Architecture](docs/ARCHITECTURE.md). The target is a modular monolith with a separate worker process when asynchronous ingestion is justified; it is not a commitment to microservices or Kubernetes.

## Development

The run and verification commands below match the current code. Do not treat the application as production-ready or use real sensitive customer documents yet.

## Run the full app locally with Docker

Docker Compose runs the React frontend, FastAPI backend, and Qdrant locally. On macOS, Ollama can stay installed on the host; the API container reaches it through `host.docker.internal`. Keep Docker Desktop and Ollama running.

```bash
# One-command full stack (Floci + Terraform + Worker + OTel/Jaeger + API + Web + Qdrant, with fallbacks)
npm run up
# Tear down everything cleanly + reclaim Docker build cache / dangling images
npm run down
# Lightweight 3-container mode only (qdrant + api + web)
npm run up:local
# Deep reclaim (also removes unused images; preserves ./data/qdrant_storage & host PostgreSQL)
npm run down:deep
```

Or invoke Docker Compose directly:
```bash
# Build the frontend and API images, then start all services
docker compose up --build -d

# Check service status and follow backend startup
docker compose ps
docker compose logs -f api
```

Open the Docker workbench at <http://localhost:5174>. The API docs are at <http://localhost:8001/docs>, and Qdrant's dashboard is at <http://localhost:6333/dashboard>. The Docker frontend and API use host ports 5174 and 8001 to avoid clashing with existing native development servers on ports 5173 and 8000. The containers publish ports only on your local machine. Stop the app with `docker compose down`; Qdrant data and downloaded reranker files are kept in persistent local volumes.

The API defaults to the validated `finsight_filings_module1_v2` Qdrant collection and matching `data/processed/bm25_index.module1-v2.json` snapshot (11,712 aligned evidence records). Set `DOCKER_QDRANT_COLLECTION` only when intentionally selecting another collection, and update `BM25_INDEX_PATH` in Compose to its matching snapshot. Ensure the collection and snapshot exist locally, and that Ollama has the embedding model named by `EMBEDDING_MODEL` (default: `bge-m3`). If Ollama uses a different host address, set `DOCKER_OLLAMA_BASE_URL` in `.env`. To persist Module 3 agent runs across container restarts, set `DOCKER_AGENT_RUN_DATABASE_URL` in `.env` (for example pointing to PostgreSQL on the macOS host via `host.docker.internal`); leaving it empty keeps runs in process-local memory. The first image build and first reranker use can take several minutes. For a clean clone, prepare the corpus and matching BM25 snapshot before starting the API.

## Guiding principles

- Evidence before confident answers; abstain when sources are insufficient.
- Deterministic code for arithmetic, access control, and citation validation.
- Measure retrieval and answer quality on versioned, reviewed examples.
- Treat filing text and model output as untrusted input.
- Keep provider and storage integrations behind replaceable interfaces.
- Document tradeoffs and limitations instead of claiming production readiness.

## Retrieval Lab (Module 1)

The browser workbench is in `web/` (React + TypeScript), and the retrieval API is FastAPI under `/api/v1`.

```bash
# Terminal 1: local API
uvicorn finsight.api.main:app --reload --app-dir src

# Terminal 2: web app
cd web && npm install && npm run dev
```

Set `QDRANT_URL`, `QDRANT_COLLECTION`, and `OLLAMA_BASE_URL` in `.env` as needed. The API lazily opens Qdrant and the versioned JSON BM25 snapshot at `BM25_INDEX_PATH` (default `data/processed/bm25_index.json`). If the sparse snapshot is missing, it is built from the configured Qdrant collection; it does not load legacy pickle files. Set `VITE_PROXY_TARGET` to change the Vite `/api` proxy target. `CORS_ORIGINS` configures allowed browser origins for a deployed API.

```bash
# Build sparse corpus and validate alignment before using hybrid mode
python scripts/build_bm25.py --collection finsight_filings --output data/processed/bm25_index.json
python scripts/validate_corpus.py --collection finsight_filings --bm25 data/processed/bm25_index.json

# Retrieval-only benchmark (does not call a generator)
python scripts/run_eval.py --dataset data/evaluation/queries.jsonl --output data/evaluation/reports/latest.json

# Verification
PYTHONPATH=src pytest -q tests/unit
cd web && npm test && npm run typecheck && npm run build
```

All 13 seed queries in `data/evaluation/queries.jsonl` now have passage-verified 0–3 evidence judgments (11 `reviewed_evidence`, 2 `reviewed_no_relevant`) and a 4-mode benchmark report under `data/evaluation/reports/latest.json`. Open the **Evaluation** tab to audit or revise labels, complete reviews, and rerun dense, BM25, hybrid, and reranked benchmarks against the active snapshot. Drafts remain excluded from qrels. See [Module 1 benchmark results and error analysis](docs/modules/MODULE_1_ADVANCED_RETRIEVAL.md#14-judged-retrieval-benchmark-and-error-analysis--2026-12-18).

## AI Gateway (Module 2)

Existing generation scripts use the shared chat gateway. Ollama remains the default; cloud providers are opt-in and require their own API key and provider SDK extra. To use a cloud provider, install its extra (for example `pip install -e '.[openai]'`), set `AI_DEFAULT_PROVIDER`, the provider model variable, and the matching API key environment variable. See [Module 2 setup, design, tests, and limits](docs/modules/MODULE_2_MULTI_PROVIDER_GATEWAY.md). The unit suite uses fake clients and does not send prompts to cloud services.

Open the **AI Gateway** tab to select a configured provider/model, retrieval strategy, and optional ticker filter. The response streams from the API and displays its supporting evidence and request metadata. Configure Ollama on the host (or set the Compose Ollama URL) and pull the chat model before use. Cloud credentials are provided through the API environment; the UI does not display secret values.

### Verification and coverage

Run backend tests and branch-aware coverage from the repository root. Run the frontend unit suite, coverage, formatting, lint, type check, and production build from `web/`:

```bash
make test-coverage
cd web
npm ci
npm run format:check
npm run test:coverage
npm run typecheck
npm run lint
npm run build
```

`web` coverage thresholds are 75% lines, 75% statements, 65% branches, and 60% functions. The API and UI are also exercised together in the local Docker setup above.

## Controlled Agent Runtime (Module 3)

The Agent Runtime tab offers read-only financial research and filing comparison. It records each run's trace, retrieved evidence, deterministic calculation results, and grounded response. Server-side policy allows only filing retrieval and the named calculator tools; the model cannot add tools. Runs have limits on scopes, passages, steps, and execution time.

For durable run history and idempotency across API restarts, set `AGENT_RUN_DATABASE_URL` for native runs (or `DOCKER_AGENT_RUN_DATABASE_URL` for Docker Compose) to a PostgreSQL database URL; leaving it empty keeps runs in process-local memory. See the [Module 3 guide](docs/modules/MODULE_3_CONTROLLED_AGENT_RUNTIME.md) and Spec Kit documents ([spec](specs/004-controlled-agent-runtime/spec.md), [plan](specs/004-controlled-agent-runtime/plan.md), [data model](specs/004-controlled-agent-runtime/data-model.md), [research](specs/004-controlled-agent-runtime/research.md), [quickstart](specs/004-controlled-agent-runtime/quickstart.md)) for behavior and current limitations.

## Enterprise Backend (Module 4)

Module 4 adds optional opt-in multi-tenant authentication (`AUTH_ENABLED=true`), RBAC (`viewer`, `analyst`, `admin`), API keys, private tenant document ownership alongside the shared public SEC corpus, daily org quotas (`retrieval`, `chat`, `agent_run`), org-scoped agent runs & retention purging, sanitized audit logging, and the React Sign-in + Workspace Admin panels. All PostgreSQL tables live in the single `finsight` database (`ENTERPRISE_DATABASE_URL`, falling back to `AGENT_RUN_DATABASE_URL`).

See [Module 4 Enterprise Backend](docs/modules/MODULE_4_ENTERPRISE_BACKEND.md) and `scripts/bootstrap_enterprise.py` to seed an organization and initial credentials.

## AI Observability (Module 5)

Module 5 adds end-to-end W3C/OTLP-compatible tracing across API requests (`X-Correlation-ID`), retrieval, reranking, agent transitions, provider fallback attempts, and citation validation (`validate_citations`). Telemetry traces, spans, and per-org alert rules persist in the single `finsight` PostgreSQL database (`OBSERVABILITY_DATABASE_URL`, falling back to `ENTERPRISE_DATABASE_URL` / `AGENT_RUN_DATABASE_URL`), with optional best-effort export to `OTEL_EXPORTER_OTLP_ENDPOINT` and a tenant-scoped React **Observability** dashboard for `analyst` and `admin` roles.

See [Module 5 AI Observability](docs/modules/MODULE_5_AI_OBSERVABILITY.md) for redaction guarantees, alert thresholds, and retention details.

## Production Infrastructure (Module 6)

Module 6 adds `uv` lockfiles, pinned multi-arch image digests, CI `pip-audit` + Trivy scans, versioned PostgreSQL migrations (`make migrate`), an optional Redis + RQ background worker (`JOB_BACKEND=redis`, `--profile worker`), shared per-principal rate limiting (`RATE_LIMIT_BACKEND`), an OTel Collector + Jaeger trace viewer (`--profile observability`), `k6` load-test scripts (`make loadtest`), S3 PostgreSQL backup/restore scripts (`make backup` / `make restore`), operational runbooks under `docs/runbooks/`, and Terraform modules targeting Floci (`--profile cloud`, `make infra-up`) or AWS.

See [Module 6 Production Infrastructure](docs/modules/MODULE_6_PRODUCTION_INFRASTRUCTURE.md), [Load Test Report](docs/benchmarks/LOAD_TEST_REPORT.md), and [Module 6 Quickstart](specs/007-production-infrastructure/quickstart.md) for setup and verified benchmarks.
