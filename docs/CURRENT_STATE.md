# Current Repository Status

Last verified: 2026-12-16. This is a portfolio project for local research over a curated SEC filing corpus. The implemented modules are usable locally; the product has not been hardened for public multi-user production or sensitive documents.

## Module status

| Module | Status | What is available | Remaining acceptance |
|---|---|---|---|
| 1. Advanced Retrieval | Implemented and running | Dense, BM25, hybrid, reranked retrieval, metadata filters, parent context, cross-company comparison behavior, query/evidence review, and evaluation runs in the React workbench. | Human review of seed-query evidence and analysis of judged metrics. Current seed questions have no evidence-ID qrels, so retrieval quality is unscored. |
| 2. Multi-Provider AI Gateway | Implemented and running | Ollama default, optional OpenAI/Anthropic/Gemini adapters, safe provider catalog, per-request model selection, retrieval-grounded streaming, cancellation, evidence, and usage/cost provenance in the UI. | Cloud credentials/live checks are optional. Tenant-level provider access and production rate limiting are later work. |
| 3. Controlled Agent Runtime | Implemented and locally verified | Bounded research/comparison runtime, legal run-state transitions, APIs, deterministic calculator, React trace UI, run limits, idempotency, and cancellation are implemented on the current feature branch. | Durable run storage, user/tenant isolation, and async cancellation during synchronous model calls remain later work. Retrieval relevance still needs human-reviewed query/evidence judgments. |
| 4. Enterprise Backend | Planned | No tenant or organization security boundary. | Authentication, RBAC, tenant isolation, quotas, and audit design. |
| 5. AI Observability | Planned | Local request/retrieval metadata only. | Shared traces, dashboards, retention, and operational alerting. |
| 6. Production Infrastructure | Planned | Local Docker Compose only. | Deployment, queues, scaling, and production operations. |

## Verification recorded

- Python suite with branch-aware coverage: **153 passed, 8 skipped**, **78.46% total coverage** against a 75% gate. The skipped checks require opted-in services or live external providers. The Module 3 runtime engine is 98% covered.
- React/Vitest suite: **19 passed**. Coverage: **81.63% lines**, **78.94% statements**, **73.13% branches**, and **64.51% functions**; thresholds are 75%, 75%, 65%, and 60% respectively. The Agent Runtime page is 89.36% line-covered.
- Frontend TypeScript check, Oxlint, and production build pass.
- Docker Compose API, UI, and Qdrant containers are healthy. The API is connected to `finsight_filings_module1_v2` and its matching BM25 snapshot: **11,712 aligned evidence records**, snapshot `finsight_filings_module1_v2:d207f41b63af1996`.
- Live hybrid search returned traceable filing evidence. A live Ollama streamed chat returned a text answer and the `complete` event. The model did not report token usage or cost, so the UI represents both as unavailable.
- Module 3 live Docker API runs completed with local Ollama for research and comparison. A research question about Apple's FY2024 share repurchase authorization returned a cited answer from its filing passage. A second run calculated 10% growth and abstained from a revenue claim when its passage was not relevant; comparison retrieved one passage each for AAPL and MSFT with both scope labels. Execution and citations are verified; retrieval relevance still varies by query.
- API startup reports a Qdrant client/server version compatibility warning (client 1.20.1, server 1.18.2); requests and health checks succeed. Pinning compatible versions should be handled as maintenance.

## Local entry points

- React workbench: <http://localhost:5174>
- FastAPI docs: <http://localhost:8001/docs>
- Qdrant dashboard: <http://localhost:6333/dashboard>

See the [README](../README.md) for commands and module guides for details. Current docs describe implemented code and known evidence gaps; older planning notes are historical where they conflict with this status.
