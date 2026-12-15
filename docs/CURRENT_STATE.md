# Current Repository Status

Last verified: 2026-12-15. This is a portfolio project for local research over a curated SEC filing corpus. The two implemented modules are usable locally; the product has not been hardened for public multi-user production or sensitive documents.

## Module status

| Module | Status | What is available | Remaining acceptance |
|---|---|---|---|
| 1. Advanced Retrieval | Implemented and running | Dense, BM25, hybrid, reranked retrieval, metadata filters, parent context, cross-company comparison behavior, query/evidence review, and evaluation runs in the React workbench. | Human review of seed-query evidence and analysis of judged metrics. Current seed questions have no evidence-ID qrels, so retrieval quality is unscored. |
| 2. Multi-Provider AI Gateway | Implemented and running | Ollama default, optional OpenAI/Anthropic/Gemini adapters, safe provider catalog, per-request model selection, retrieval-grounded streaming, cancellation, evidence, and usage/cost provenance in the UI. | Cloud credentials/live checks are optional. Tenant-level provider access and production rate limiting are later work. |
| 3. Controlled Agent Runtime | Planned | Existing experimental agent/graph code is outside this acceptance. | Define and implement the scoped runtime spec. |
| 4. Enterprise Backend | Planned | No tenant or organization security boundary. | Authentication, RBAC, tenant isolation, quotas, and audit design. |
| 5. AI Observability | Planned | Local request/retrieval metadata only. | Shared traces, dashboards, retention, and operational alerting. |
| 6. Production Infrastructure | Planned | Local Docker Compose only. | Deployment, queues, scaling, and production operations. |

## Verification recorded

- Python suite with branch-aware coverage: **117 passed, 8 skipped**, **75.84% total coverage** against a 75% gate. The skipped checks require opted-in services or live external providers.
- React/Vitest suite: **14 passed**. Coverage: **80.95% lines**, **77.62% statements**, **70.82% branches**, and **64% functions**; thresholds are 75%, 75%, 65%, and 60% respectively.
- Frontend TypeScript check, Oxlint, and production build pass.
- Docker Compose API, UI, and Qdrant containers are healthy. The API is connected to `finsight_filings_module1_v2` and its matching BM25 snapshot: **11,712 aligned evidence records**, snapshot `finsight_filings_module1_v2:d207f41b63af1996`.
- Live hybrid search returned traceable filing evidence. A live Ollama streamed chat returned a text answer and the `complete` event. The model did not report token usage or cost, so the UI represents both as unavailable.
- API startup reports a Qdrant client/server version compatibility warning (client 1.20.1, server 1.18.2); requests and health checks succeed. Pinning compatible versions should be handled as maintenance.

## Local entry points

- React workbench: <http://localhost:5174>
- FastAPI docs: <http://localhost:8001/docs>
- Qdrant dashboard: <http://localhost:6333/dashboard>

See the [README](../README.md) for commands and module guides for details. Current docs describe implemented code and known evidence gaps; older planning notes are historical where they conflict with this status.
