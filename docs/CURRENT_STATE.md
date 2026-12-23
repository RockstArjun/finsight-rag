# Current Repository Status

Last verified: 2026-12-18. This is an educational research platform over a curated SEC filing corpus plus tenant-isolated private documents. The core engineering capabilities are runnable locally via Docker Compose or native scripts.

## Platform Capability Status

| Capability Pillar | Status | What is available | Notes |
|---|---|---|---|
| **Advanced Retrieval & Evaluation** | Implemented and running | Dense, BM25, hybrid (`dense_weight=1.45` / `sparse_weight=0.55` + financial query expansion), fast table-aware & cross-encoder reranked retrieval, canonical `Item N` section-normalized filtering, tenant-scoped Redis/memory embedding & search cache (`Cache HIT`), parent context, cross-company comparison behavior, query/evidence review, Corpus Explorer, 4-mode benchmark, deterministic Claim & Numeric Faithfulness evaluator + CI gate (`scripts/eval_gate.py`), and interactive Faithfulness Sandbox in `/evaluation`. | Historical `candidate_k=24` 4-mode report (`finsight_filings_module1_v2:d207f41b63af1996`, 13 reviewed queries / 219 qrels) recorded `dense` Recall@10 `0.7267` and `reranked` MRR `0.7857`; canonical `Item 7` normalization, weighted RRF, fast table-aware reranking, and deterministic faithfulness verification are now implemented. |
| **Multi-Provider AI Gateway** | Implemented and running | Ollama default, optional OpenAI/Anthropic/Gemini adapters, safe provider catalog, per-request model selection, retrieval-grounded streaming, cancellation, evidence, and usage/cost provenance in the UI. | Cloud credentials/live checks are optional. |
| **Controlled Agent Runtime** | Implemented and merged on `main` | Bounded research/comparison runtime, legal run-state transitions, APIs, deterministic calculator, React trace UI, run limits, idempotency, cancellation across `queued`/`running`/`retrieving`/blocked synthesis waits, and optional PostgreSQL durable run storage (`AGENT_RUN_DATABASE_URL`). | Tenant isolation enforced across organizations. |
| **Enterprise Security & RBAC** | Implemented and merged on `main` | JWT + API-key auth (`AUTH_ENABLED`), 3-role RBAC (`viewer`/`analyst`/`admin`), PostgreSQL store in `finsight` DB, idempotent starter account auto-seeding, tenant-isolated private documents + shared public SEC corpus, daily org quotas (`429`), atomic key rotate/revoke, org-scoped agent runs & retention purge, sanitized audit log (`audit_events`), and React Login + Workspace Admin UI. | Includes auto-seeded `acme` and `northstar` demo organizations in dev mode. |
| **AI Observability & Tracing** | Implemented and merged on `main` | `X-Correlation-ID` propagation, OTel/OTLP-compatible `TraceRecorder`, PostgreSQL `telemetry_traces`/`telemetry_spans`/`telemetry_alert_rules` tables in `finsight`, redaction & query fingerprinting, deterministic citation validation, provider retry/fallback attribution, RBAC (`analyst`+`admin` read, `admin` manage), configurable alert thresholds & purge, OTLP Collector + Jaeger export, and React Observability dashboard. | See the [AI Observability guide](guides/AI_OBSERVABILITY.md). |
| **Production Infrastructure & Hardening** | Implemented and merged on `main` | `uv` lockfiles, multi-arch image digests, CI `pip-audit` + Trivy scans, versioned SQL migrations (`schema_migrations`), Redis + RQ worker (`JOB_BACKEND=redis`), shared per-principal rate limiting (`RATE_LIMIT_BACKEND`), `--profile observability` (OTel Collector + Jaeger), `k6` load tests & report, S3 `pg_dump`/restore automation + runbooks, Secrets Manager loader, and Terraform (`infra/terraform/`) verified end-to-end against Floci (`--profile cloud`). | Optional Tier B ECS task/service runtime evaluated and deferred in favor of clean Compose + managed stateful services. |
| **Educational Learning Workbench** | Implemented and merged on `main` | FinSight Educational Non-Commercial License, `Learn Mode` & procedural Web Audio sound toggle, Interactive Retrieval Lab (Pipeline Diagram, Presets, Corpus Explorer, Compare A vs B, 1-click BM25 fallback), and Public No-Login Platform Handbook (`/handbook`) with Mermaid diagrams & Project Folder Map. | See [Learning Notebook](LEARNING_NOTEBOOK.md) and [Learning Path](LEARNING_PATH.md). |

## Verification recorded

- Python offline suite with branch-aware coverage: **223+ passed, 13 skipped** (opt-in live/external provider tests), **85.97% total coverage** against a 75% gate. Infrastructure & portal coverage includes `rate_limit.py` **96%**, `openapi.py` **94%**, `theme.py` **83%**, `jobs/queue.py` **81%**, `migrations/runner.py` **73%**, `jobs/tasks.py` **71%**, `config/secrets.py` **69%**. CI `ruff check` passed with **0** errors; `pip-audit` (`--no-deps`) and Trivy `image`/`fs` (`HIGH,CRITICAL`, `--ignore-unfixed`) reported **0** fixable vulnerabilities.
- Opt-in live PostgreSQL integration suites (`test_agent_run_postgres.py`, `test_enterprise_postgres.py`, `test_observability_postgres.py`, `test_migrations_postgres.py` inside the single `finsight` DB): **5 passed**.
- React/Vitest suite passes formatting, coverage gates (`>= 75/75/65/60`), TypeScript checks, Oxlint (`0` warnings / `0` errors), and production Vite build.
- Load testing (`k6 v0.57.0` on Apple M2, 8 cores, 16 GiB RAM): `health.js` **547.56 req/s** (`p95=25.15 ms`, `0%` failed); `retrieval.js` **15.96 req/s** (`p95=167.63 ms`, `0%` failed); `agent_run.js` **4/4** completed (`med=38.32 s`, `p95=46.05 s`). See [LOAD_TEST_REPORT.md](benchmarks/LOAD_TEST_REPORT.md).
- S3 backup/restore (`pg_dump` -> Floci S3 `488,140` bytes, SHA-256 verified -> isolated PG 16 container) and Floci Tier A Terraform (`S3`, `Secrets Manager`, `RDS Postgres`, `ElastiCache Redis`) + worker + OTLP Jaeger checks passed. See [Production Infrastructure guide](guides/PRODUCTION_INFRASTRUCTURE.md) and [Runbooks](runbooks/deploy.md).
- Judged 4-mode retrieval benchmark completed on `finsight_filings_module1_v2:d207f41b63af1996` (`candidate_k=24`, **13 reviewed queries** — 11 `reviewed_evidence`, 2 `reviewed_no_relevant`, **219 passage judgments** using AI-assisted, passage-verified qrels; **0 errors** across all 4 modes):
  - `dense`: Recall@5 **0.4096**, Recall@10 **0.7267**, MRR **0.7273**, NDCG@10 **0.4391** (111.2 ms median)
  - `sparse` (BM25): Recall@5 **0.3264**, Recall@10 **0.4337**, MRR **0.5530**, NDCG@10 **0.2289** (31.1 ms median)
  - `hybrid`: Recall@5 **0.3429**, Recall@10 **0.5063**, MRR **0.6768**, NDCG@10 **0.3050** (128.1 ms median)
  - `reranked`: Recall@5 **0.3377**, Recall@10 **0.5238**, MRR **0.7857**, NDCG@10 **0.3338** (57,983.5 ms median CPU)
  - Error analysis and provenance details are in [Advanced Retrieval Section 14](guides/ADVANCED_RETRIEVAL.md#14-judged-retrieval-benchmark-and-error-analysis--2026-12-18).
- Live Docker Compose stack (`npm run up:build`): API, UI, and Qdrant containers healthy, connected to `finsight_filings_module1_v2` and its matching BM25 snapshot (**11,712 aligned evidence records**, snapshot `finsight_filings_module1_v2:d207f41b63af1996`), with live hybrid/sparse search, Ollama streamed chat, and research/comparison runs.

## Local entry points

- Public Platform Handbook (Default Landing, No Login Required): <http://localhost:5174/> (alias `/handbook`)
- Retrieval Lab: <http://localhost:5174/retrieval>
- Workspace Sign-In: <http://localhost:5174/login>
- Swagger UI: <http://localhost:8001/docs>
- ReDoc API reference: <http://localhost:8001/redoc>
- Theme Workbook: <http://localhost:8001/docs/theme>
- Qdrant dashboard: <http://localhost:6333/dashboard>

See the [README](../README.md) for commands and [docs/guides/](guides/) for deep-dive implementation walkthroughs. Current docs describe implemented code and known evidence gaps; older planning notes are historical where they conflict with this status.
