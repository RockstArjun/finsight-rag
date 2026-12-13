# FinSight — Financial Research Intelligence Platform

FinSight is an evolving portfolio project for researching public-company filings with evidence-backed answers. The project is being developed in six staged modules, starting with retrieval quality and progressing toward provider reliability, controlled workflows, tenant security, observability, and deployment.

> **Current state:** Module 1 provides the retrieval workbench and evaluation workflow. Module 2 adds a local-first chat gateway with optional cloud adapters. This remains a portfolio project, not a production-ready financial research service; see [current state](docs/CURRENT_STATE.md) and the module-specific status documents for limitations.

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
- [Current implementation assessment](docs/CURRENT_STATE.md)
- [Industry landscape](docs/INDUSTRY_LANDSCAPE.md)
- [Portfolio and public showcase plan](docs/PORTFOLIO_SHOWCASE_PLAN.md)
- [Target architecture and repository structure](docs/ARCHITECTURE.md)
- [Architecture decision records](docs/adr/README.md)
- [Project blueprint](PROJECT_BLUEPRINT.md)
- [Agent workflow specification](AGENT_SPECIFICATIONS.md) (design intent; see current-state notes for implementation status)

## Repository structure

The current tree is documented separately from the proposed target tree in [Architecture](docs/ARCHITECTURE.md). The target is a modular monolith with a separate worker process when asynchronous ingestion is justified; it is not a commitment to microservices or Kubernetes.

## Development

Environment setup and run commands are being reconciled with the actual code as part of Module 1. The commands in older project notes may describe unfinished paths. Do not treat the application as production-ready or use real sensitive customer documents yet.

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

The included seed questions have expected-source hints, not reviewed evidence-ID judgments. The evaluation UI therefore reports judgment coverage and leaves Recall/MRR/NDCG unavailable until qrels are added. See [Module 1 status and limitations](docs/modules/MODULE_1_ADVANCED_RETRIEVAL.md).

## AI Gateway (Module 2)

Existing generation scripts use the shared chat gateway. Ollama remains the default; cloud providers are opt-in and require their own API key and provider SDK extra. To use a cloud provider, install its extra (for example `pip install -e '.[openai]'`), set `AI_DEFAULT_PROVIDER`, the provider model variable, and the matching API key environment variable. See [Module 2 setup, design, tests, and limits](docs/modules/MODULE_2_MULTI_PROVIDER_GATEWAY.md). The unit suite uses fake clients and does not send prompts to cloud services.
