# FinSight Learning Path — From Scratch to Production with Spec Kit

> **Built & Open-Sourced for Learning by [Arjun Chauhan](https://www.linkedin.com/in/rockstarjun/)** ([GitHub @RockstArjun](https://github.com/RockstArjun))  
> **License:** Strictly **Educational & Non-Commercial Use** — see [LICENSE](../LICENSE) and [NOTICE](../NOTICE).

FinSight was engineered using an AI-assisted, **spec-driven development methodology** ([GitHub Spec Kit](https://github.com/github/spec-kit)) so beginners and practicing AI Engineers can see *both* **how a production RAG system is structured** and **how to direct AI coding agents cleanly without losing engineering rigor**.

---

## 1. How FinSight Was Vibe-Coded to Production (The Spec Kit Workflow)

Most "vibe-coded" apps break down after 500 lines because prompts jump straight to code with no architecture, contracts, or verification gates. FinSight avoids that trap by enforcing a strict pipeline anchored in [.specify/memory/constitution.md](../.specify/memory/constitution.md):

```text
Constitution (.specify/memory/constitution.md)  <- Unbreakable rules (citations, tests, isolation)
   │
   ▼
1. /speckit-specify   -> specs/00N-feature/spec.md         (WHAT users need + testable P1..Pn stories)
2. /speckit-clarify   -> resolves ambiguities before code   (max 3 targeted decisions)
3. /speckit-plan      -> plan.md, research.md, data-model, contracts/ (HOW + constitution check)
4. /speckit-tasks     -> tasks.md                          (dependency-ordered file checklist)
5. /speckit-implement -> production code + unit/security tests
6. Automated Gates    -> ruff + pytest (>=75% branch cov) + pip-audit + Trivy + Vitest + tsc + Docker
```

### Real Spec Kit Evolution Inside This Repository

Inspect any folder under `specs/` to trace how every single module evolved from plain English to production:

| Spec Folder | Capability Pillar | What to Study Inside |
|---|---|---|
| `specs/001-deterministic-filing-chunks/` | Corpus Foundation | Deterministic chunk IDs, prose vs table splitters, ticker/year metadata |
| `specs/002-advanced-retrieval-workbench/` | Retrieval Workbench | Hybrid RRF fusion, reranking, evaluation dataset, React lab UI |
| `specs/003-multi-provider-ai-gateway/` | Multi-Provider AI Gateway | Adapter pattern across Ollama/OpenAI/Anthropic/Gemini + SSE framing |
| `specs/004-controlled-agent-runtime/` | Controlled Agent Runtime | State machines, tool allowlists, `Idempotency-Key`, Postgres run persistence |
| `specs/005-enterprise-backend/` | Enterprise Security & RBAC | JWT + SHA-256 API keys, 3-role RBAC matrix, tenant isolation, quotas |
| `specs/006-ai-observability/` | AI Observability | `X-Correlation-ID`, OTLP spans, PII redaction, citation validation |
| `specs/007-production-infrastructure/` | Production Infrastructure | `uv` lockfiles, SQL migrations, Redis/RQ workers, rate limiting, Terraform + Floci |
| `specs/008-educational-retrieval-lab/` | Interactive Retrieval Lab | Educational license, learning guide, Corpus Explorer, A/B Compare & Pipeline Diagram |
| `specs/009-public-platform-handbook/` | Public Platform Handbook | No-login Handbook UI, Mermaid diagrams, starter Postgres seeding, `AGENTS.md` |

---

## 2. Folder Structure Guide (Read in This Order)

If you just forked this repo, walk the codebase in **6 layered passes**—matching how you build a real system from the bottom up:

### Layer 1 — Contracts, Settings & Design Tokens
- [`.specify/memory/constitution.md`](../.specify/memory/constitution.md) — Core invariants (fail closed, deterministic citations, offline unit tests).
- [`configs/theme.json`](../configs/theme.json) & [`configs/pricing.yaml`](../configs/pricing.yaml) — Shared design palette and model token pricing specs.
- [`src/finsight/api/schemas.py`](../src/finsight/api/schemas.py) — Every Pydantic v2 request/response contract and field validation rule.

### Layer 2 — Data Ingestion, Chunking & Dual Indexing
- [`src/finsight/ingestion/`](../src/finsight/ingestion) — SEC filing loaders, `ProseChunker`, `TableChunker` (`tiktoken`-bounded).
- [`src/finsight/indexing/`](../src/finsight/indexing) — Qdrant dense vector store (`bge-m3`), versioned safe JSON `BM25Index`, and corpus alignment check.
- [`src/finsight/retrieval/`](../src/finsight/retrieval) — Metadata filters, entity extraction, RRF `hybrid_retriever.py`, and cross-encoder `reranker.py`.
- [`src/finsight/evaluation/`](../src/finsight/evaluation) — Recall@K / MRR / NDCG metrics and human qrel review persistence.

### Layer 3 — LLM Gateway & Controlled Agents
- [`src/finsight/llm/`](../src/finsight/llm) — Provider adapters (`ollama`, `openai`, `anthropic`, `gemini`), retry/fallback gateway, SSE streaming, pricing.
- [`src/finsight/tools/`](../src/finsight/tools) — Deterministic financial math (`calculate_growth_rate`, `calculate_margin`) so LLMs never hallucinate arithmetic.
- [`src/finsight/runtime/`](../src/finsight/runtime) — Bounded agent loop (`engine.py`) and durable Postgres run repository (`postgres_store.py`).

### Layer 4 — Multi-Tenant Security & AI Observability
- [`src/finsight/enterprise/`](../src/finsight/enterprise) — Passwords, JWTs, API keys, 16-permission RBAC matrix, org quotas, private document chunking, audit log.
- [`src/finsight/observability/`](../src/finsight/observability) — Trace/span context, regex PII redaction, citation validation, alert threshold evaluation.

### Layer 5 — Production Scale & Cloud IaC
- [`src/finsight/migrations/`](../src/finsight/migrations) — Forward-only checksummed SQL migrations (`0001_baseline.sql`).
- [`src/finsight/jobs/`](../src/finsight/jobs) — Redis + RQ background worker queue (`inline` fallback when offline).
- [`src/finsight/api/rate_limit.py`](../src/finsight/api/rate_limit.py) — Shared fixed-window per-principal / anonymous IP limiter (`429` + headers).
- [`src/finsight/config/secrets.py`](../src/finsight/config/secrets.py) — AWS / Floci Secrets Manager bootstrap loader.
- [`infra/terraform/`](../infra/terraform), [`ops/`](../ops), [`loadtest/k6/`](../loadtest/k6), [`docs/runbooks/`](../docs/runbooks) — Cloud IaC, OTel Collector, S3 backups, k6 stress suites, and runbooks.

### Layer 6 — Self-Explanatory React Workbench & Developer Portals
- [`web/src/features/retrieval/`](../web/src/features/retrieval) — Visual Pipeline Stepper, Guided Lesson presets, A/B Strategy Compare with Rank Shifts, and Corpus Explorer.
- [`src/finsight/api/openapi.py`](../src/finsight/api/openapi.py) & [`src/finsight/api/theme.py`](../src/finsight/api/theme.py) — Branded Swagger UI (`/docs`), ReDoc (`/redoc`), and live Theme Workbook (`/docs/theme`).

---

## 3. Creator & Educational Licensing Note

- **Created by:** Arjun Chauhan — [GitHub @RockstArjun](https://github.com/RockstArjun) · [LinkedIn /in/rockstarjun](https://www.linkedin.com/in/rockstarjun/)
- **Usage Terms:** Free to fork, run locally, teach, and learn from under the [Educational & Non-Commercial Software License](../LICENSE). If you want a standardized external non-commercial license later (e.g., [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0)), you remain free as the copyright owner to adopt or relicense future releases.
