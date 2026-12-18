# Current Repository Status

Last verified: 2026-12-18. This is a portfolio project for local research over a curated SEC filing corpus. The implemented modules are usable locally; the product has not been hardened for public multi-user production or sensitive documents.

## Module status

| Module | Status | What is available | Remaining acceptance |
|---|---|---|---|
| 1. Advanced Retrieval | Implemented and running | Dense, BM25, hybrid, reranked retrieval, metadata filters, parent context, cross-company comparison behavior, query/evidence review, and a 4-mode benchmark in the React workbench. | All 13 seed queries now carry AI-assisted, passage-verified qrels (11 `reviewed_evidence`, 2 `reviewed_no_relevant`) and a completed 4-mode report (`dense` leads Recall@10 at 0.7267; `reranked` leads MRR at 0.7857). Domain-expert human review and expanding beyond 13 seed queries (plus fixing the Item 7 exact section-filter mismatch surfaced by `eval_007`) remain follow-up improvements. |
| 2. Multi-Provider AI Gateway | Implemented and running | Ollama default, optional OpenAI/Anthropic/Gemini adapters, safe provider catalog, per-request model selection, retrieval-grounded streaming, cancellation, evidence, and usage/cost provenance in the UI. | Cloud credentials/live checks are optional. Tenant-level provider access and production rate limiting are later work. |
| 3. Controlled Agent Runtime | Implemented and locally verified | Bounded research/comparison runtime, legal run-state transitions, APIs, deterministic calculator, React trace UI, run limits, idempotency, cancellation across `queued`/`running`/`retrieving`/blocked synthesis waits, and optional PostgreSQL durable run storage (`AGENT_RUN_DATABASE_URL`) are implemented on the current feature branch. | User/tenant isolation remains Module 4 work. Retrieval relevance still needs human-reviewed query/evidence judgments. |
| 4. Enterprise Backend | Implemented and merged on `main` (`0debe22`) | JWT + API-key auth (`AUTH_ENABLED`), 3-role RBAC (`viewer`/`analyst`/`admin`), PostgreSQL store in `finsight` DB, tenant-isolated private documents + shared public SEC corpus, daily org quotas (`429`), atomic key rotate/revoke, org-scoped agent runs & retention purge, sanitized audit log (`audit_events`), `bootstrap_enterprise.py`, and React Login + Workspace Admin UI. | Live Compose rebuild when deploying `AUTH_ENABLED=true`. |
| 5. AI Observability | Implemented and verified on branch `codex/module-5-ai-observability` | `X-Correlation-ID` propagation, OTel/OTLP-compatible `TraceRecorder`, PostgreSQL `telemetry_traces`/`telemetry_spans`/`telemetry_alert_rules` tables in `finsight`, redaction & query fingerprinting, deterministic citation validation, provider retry/fallback attribution, RBAC (`analyst`+`admin` read, `admin` manage), configurable alert thresholds & purge, and React Observability dashboard. | Live OTLP collector integration when deploying Module 6 infrastructure. |
| 6. Production Infrastructure | Planned | Local Docker Compose only. | Deployment, queues, scaling, and production operations. |

## Verification recorded

- Python offline suite with branch-aware coverage: **198 passed, 12 skipped** (opt-in live/external provider tests), **86.09% total coverage** against a 75% gate. Module 5 observability coverage: `citation_validator.py` **100%**, `models.py` **100%**, `context.py` **97%**, `repository.py` **97%**, `service.py` **96%**, `redaction.py` **91%**, `postgres_store.py` **89%**. Standard CI `ruff check` and strict extended `ruff check --select F,W,B,BLE,SIM102,S110,RUF059,PYI` passed with **0** errors.
- Opt-in live PostgreSQL integration suites (`tests/integration/test_agent_run_postgres.py`, `test_enterprise_postgres.py`, `test_observability_postgres.py` against local PostgreSQL inside the single `finsight` DB using isolated test tables dropped on teardown): **4 passed**.
- React/Vitest suite: **28 passed** (10 files). Coverage: **85.2% lines**, **82.93% statements**, **73.71% branches**, and **70.92% functions**; thresholds are 75%, 75%, 65%, and 60% respectively. `ObservabilityPage.tsx` is **82.02%** line-covered.
- Frontend Prettier check, TypeScript check, Oxlint (0 errors), and production build pass.
- See [Module 4 Enterprise Backend guide](modules/MODULE_4_ENTERPRISE_BACKEND.md), [Module 5 AI Observability guide](modules/MODULE_5_AI_OBSERVABILITY.md), and [Module 5 tasks](../../specs/006-ai-observability/tasks.md).
- Repository hygiene and dependency alignment: `qdrant-client` is pinned to `>=1.18.0,<1.19.0` to match the Compose `qdrant/qdrant:v1.18.2` server, unused legacy LangGraph/Streamlit scaffold files were removed, and `data/qdrant_storage/` and `.DS_Store` files were untracked from git.
- Module 1 judged 4-mode retrieval benchmark completed on `finsight_filings_module1_v2:d207f41b63af1996` (`candidate_k=24`, **13 reviewed queries** — 11 `reviewed_evidence`, 2 `reviewed_no_relevant`, **219 passage judgments** using AI-assisted, passage-verified qrels; **0 errors** across all 4 modes):
  - `dense`: Recall@5 **0.4096**, Recall@10 **0.7267**, MRR **0.7273**, NDCG@10 **0.4391** (111.2 ms median)
  - `sparse` (BM25): Recall@5 **0.3264**, Recall@10 **0.4337**, MRR **0.5530**, NDCG@10 **0.2289** (31.1 ms median)
  - `hybrid`: Recall@5 **0.3429**, Recall@10 **0.5063**, MRR **0.6768**, NDCG@10 **0.3050** (128.1 ms median)
  - `reranked`: Recall@5 **0.3377**, Recall@10 **0.5238**, MRR **0.7857**, NDCG@10 **0.3338** (57,983.5 ms median CPU)
  - Error analysis and provenance details are in [Module 1 Section 14](modules/MODULE_1_ADVANCED_RETRIEVAL.md#14-judged-retrieval-benchmark-and-error-analysis--2026-12-18).
- Previously recorded (2026-12-16) Docker Compose live checks: API, UI, and Qdrant containers were healthy, connected to `finsight_filings_module1_v2` and its matching BM25 snapshot (**11,712 aligned evidence records**, snapshot `finsight_filings_module1_v2:d207f41b63af1996`), with live hybrid search, Ollama streamed chat, and Module 3 research/comparison runs completing against local Ollama.

## Local entry points

- React workbench: <http://localhost:5174>
- FastAPI docs: <http://localhost:8001/docs>
- Qdrant dashboard: <http://localhost:6333/dashboard>

See the [README](../README.md) for commands and module guides for details. Current docs describe implemented code and known evidence gaps; older planning notes are historical where they conflict with this status.
