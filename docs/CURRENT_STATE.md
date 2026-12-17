# Current Repository Status

Last verified: 2026-12-18. This is a portfolio project for local research over a curated SEC filing corpus. The implemented modules are usable locally; the product has not been hardened for public multi-user production or sensitive documents.

## Module status

| Module | Status | What is available | Remaining acceptance |
|---|---|---|---|
| 1. Advanced Retrieval | Implemented and running | Dense, BM25, hybrid, reranked retrieval, metadata filters, parent context, cross-company comparison behavior, query/evidence review, and evaluation runs in the React workbench. | Human review of seed-query evidence and analysis of judged metrics. Current seed questions have no evidence-ID qrels, so retrieval quality is unscored. |
| 2. Multi-Provider AI Gateway | Implemented and running | Ollama default, optional OpenAI/Anthropic/Gemini adapters, safe provider catalog, per-request model selection, retrieval-grounded streaming, cancellation, evidence, and usage/cost provenance in the UI. | Cloud credentials/live checks are optional. Tenant-level provider access and production rate limiting are later work. |
| 3. Controlled Agent Runtime | Implemented and locally verified | Bounded research/comparison runtime, legal run-state transitions, APIs, deterministic calculator, React trace UI, run limits, idempotency, cancellation across `queued`/`running`/`retrieving`/blocked synthesis waits, and optional PostgreSQL durable run storage (`AGENT_RUN_DATABASE_URL`) are implemented on the current feature branch. | User/tenant isolation remains Module 4 work. Retrieval relevance still needs human-reviewed query/evidence judgments. |
| 4. Enterprise Backend | Planned | No tenant or organization security boundary. | Authentication, RBAC, tenant isolation, quotas, and audit design. |
| 5. AI Observability | Planned | Local request/retrieval metadata only. | Shared traces, dashboards, retention, and operational alerting. |
| 6. Production Infrastructure | Planned | Local Docker Compose only. | Deployment, queues, scaling, and production operations. |

## Verification recorded

- Python offline suite with branch-aware coverage: **171 passed, 10 skipped**, **82.17% total coverage** against a 75% gate. The skipped checks require opted-in services or live external providers. Module 3 runtime coverage: `engine.py` **98%**, `errors.py` **100%**, `postgres_store.py` **99%**. `ruff check` passed.
- Opt-in live PostgreSQL integration suite (`tests/integration/test_agent_run_postgres.py` against local Homebrew PostgreSQL 18.3, isolated in `agent_runs_test` table inside `finsight`): **2 passed**.
- React/Vitest suite: **19 passed** (7 files). Coverage: **81.63% lines**, **78.94% statements**, **73.13% branches**, and **64.51% functions**; thresholds are 75%, 75%, 65%, and 60% respectively. The Agent Runtime page is **89.36%** line-covered.
- Frontend Prettier check, TypeScript check, Oxlint, and production build pass.
- Repository hygiene and dependency alignment: `qdrant-client` is pinned to `>=1.18.0,<1.19.0` to match the Compose `qdrant/qdrant:v1.18.2` server, unused legacy LangGraph/Streamlit scaffold files were removed, and `data/qdrant_storage/` and `.DS_Store` files were untracked from git.
- Previously recorded (2026-12-16) Docker Compose live checks: API, UI, and Qdrant containers were healthy, connected to `finsight_filings_module1_v2` and its matching BM25 snapshot (**11,712 aligned evidence records**, snapshot `finsight_filings_module1_v2:d207f41b63af1996`), with live hybrid search, Ollama streamed chat, and Module 3 research/comparison runs completing against local Ollama.

## Local entry points

- React workbench: <http://localhost:5174>
- FastAPI docs: <http://localhost:8001/docs>
- Qdrant dashboard: <http://localhost:6333/dashboard>

See the [README](../README.md) for commands and module guides for details. Current docs describe implemented code and known evidence gaps; older planning notes are historical where they conflict with this status.
