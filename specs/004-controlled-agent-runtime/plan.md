# Implementation Plan: Controlled Agent Runtime

**Branch**: `codex/module-3-controlled-agent-runtime` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/004-controlled-agent-runtime/spec.md`

## Summary

Implement Module 3 as a bounded, server-authorized runtime for financial research and cross-company filing comparison. Replace the unused early LangGraph scaffold with an explicit state machine (`AgentRuntime`), a server-owned tool allowlist (`retrieve_evidence`, `calculate_growth_rate`, `calculate_margin`), idempotent run creation, deterministic evidence citations, a React workbench (`AgentRuntimePage`), and optional PostgreSQL write-through persistence (`PostgresRunRepository`) that fails closed if configured and unreachable.

## Technical Context

**Language/Version**: Python 3.11+ (backend), TypeScript / React 19 (frontend)  
**Primary Dependencies**: FastAPI, Pydantic, `psycopg[binary]` (optional at runtime for PostgreSQL persistence; lazy-imported), Module 1 retrieval stack, Module 2 AI Gateway  
**Storage**: Process-local `AgentRunStore` by default; optional PostgreSQL (`agent_runs` table) enabled via `AGENT_RUN_DATABASE_URL` / `DOCKER_AGENT_RUN_DATABASE_URL`  
**Testing**: `pytest` + `pytest-cov` with offline fakes (`tests/unit/test_agent_*`, `tests/unit/test_postgres_store.py`), opt-in PostgreSQL integration test (`tests/integration/test_agent_run_postgres.py`), Vitest + Testing Library (`web/src/features/agent-runtime/`)  
**Target Platform**: Local development (`make api` / Vite) and Docker Compose (`api` + `web` + `qdrant`, reaching host Ollama and optional host PostgreSQL)  
**Constraints**: Offline unit tests; no secrets or raw filing text in logs/DB errors; fail closed on unreachable configured DB (`503`); cooperative cancellation across workflow phases and helper-thread wait interruption during synchronous synthesis

## Constitution Check

- Evidence-grounded answers: PASS — empty evidence abstains without calling a model; answers receive deterministic `[1]` citations from retrieved chunks.
- Testable behavior: PASS — deterministic unit/API/UI tests run offline without Docker, Ollama, or PostgreSQL; live PostgreSQL integration test is opt-in via `FINSIGHT_TEST_DATABASE_URL`.
- Secure boundaries: PASS — tool allowlist is server-owned; configured unreachable DB returns HTTP `503` without leaking DSN/credentials; errors are sanitized.
- Provider and storage boundaries: PASS — synthesis routes through Module 2 `ChatGateway`; persistence sits behind the `RunRepository` protocol.
- Observable, recoverable workflows: PASS — validated transitions, ordered trace events, idempotency keys, and startup `mark_interrupted` recovery for crashed runs.

## Project Structure

```text
specs/004-controlled-agent-runtime/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── tasks.md

src/finsight/
├── runtime/
│   ├── engine.py          # RunRequest, AgentRun, AgentRuntime, RunRepository, AgentRunStore
│   ├── errors.py          # RunStorageError mapped to HTTP 503
│   └── postgres_store.py  # PostgresRunRepository (agent_runs schema & write-through ops)
├── tools/
│   ├── citation_formatter.py
│   └── financial_calculator.py
└── api/
    ├── main.py            # RunStorageError -> 503 handler
    ├── routes.py          # POST/GET /agents/runs, POST /cancel, GET /health
    ├── schemas.py         # AgentRunRequest, AgentRunResponse, HealthResponse.agent_run_store
    └── services.py        # Store selection, background ThreadPoolExecutor, safe error mapping

web/src/features/agent-runtime/
├── AgentRuntimePage.tsx
└── AgentRuntimePage.test.tsx
```
