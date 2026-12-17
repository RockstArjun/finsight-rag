# Module 3 — Controlled Agent Runtime

**Status:** Implemented and locally verified on `codex/module-3-controlled-agent-runtime`.  
**Spec Kit:** [feature spec](../../specs/004-controlled-agent-runtime/spec.md) · [plan](../../specs/004-controlled-agent-runtime/plan.md) · [data model](../../specs/004-controlled-agent-runtime/data-model.md) · [research](../../specs/004-controlled-agent-runtime/research.md) · [quickstart](../../specs/004-controlled-agent-runtime/quickstart.md) · [tasks](../../specs/004-controlled-agent-runtime/tasks.md)

## What this module builds

The Agent Runtime tab runs two bounded workflows: financial research and comparison of filing evidence across explicitly supplied tickers. Each run exposes its status trace, supporting evidence, deterministic calculations, and final answer.

### Runtime flow

1. The API validates workflow, query, scopes, calculators, step count, and deadline.
2. The run store assigns an ID and honors an `Idempotency-Key`; replaying the same key and request returns the existing run, while reusing a key for different input is rejected.
3. The runtime retrieves evidence through a server-owned allowlist. Comparison runs retrieve each company scope separately and preserve each scope on the evidence.
4. Explicit growth and margin calculations run as deterministic Python tools. The model does not execute expressions or choose arbitrary tools.
5. If evidence exists, the configured Module 2 provider synthesizes a response from retrieved evidence and calculation results. The response includes a deterministic source list. If evidence is empty, the run abstains without calling a model.
6. The UI polls the run endpoint, displays the trace and result, and permits cancellation while work is queued, retrieving, or synthesizing.
7. When `AGENT_RUN_DATABASE_URL` (or `DOCKER_AGENT_RUN_DATABASE_URL` in Compose) is set, `AgentRunStore` writes every run state change through `PostgresRunRepository` to the `agent_runs` PostgreSQL table (`src/finsight/runtime/postgres_store.py`). On startup, any non-terminal runs left behind by a crashed API process are marked `failed` (`INTERRUPTED_ERROR`), and completed/terminal runs are released from process memory while remaining readable from PostgreSQL.

## API

- `POST /api/v1/agents/runs` — create a run; requires `Idempotency-Key`. Returns HTTP `503` without leaking the DSN if PostgreSQL is configured but unreachable (`RunStorageError` in `src/finsight/runtime/errors.py`).
- `GET /api/v1/agents/runs/{run_id}` — inspect status, trace, evidence, calculations, answer, and safe error.
- `POST /api/v1/agents/runs/{run_id}/cancel` — request cancellation.
- `GET /api/v1/health` — includes `agent_run_store` (`"memory"`, `"postgres"`, or `"unavailable: <ExceptionType>"`).

`AgentRuntimePage` in `web/src/features/agent-runtime/` is the user-facing workbench. The orchestration, allowlist, and `AgentRunStore` live in `src/finsight/runtime/engine.py`; PostgreSQL persistence is in `src/finsight/runtime/postgres_store.py`; API request/response validation is in `src/finsight/api/schemas.py`.

## Safety and current limits

- The tool allowlist is server-controlled: `retrieve_evidence`, `calculate_growth_rate`, and `calculate_margin`.
- Only retrieval and arithmetic are available. This is intentionally read-only, so there is no approval screen for a fictional trade or external side effect. A future consequential tool must have a separate authorization and human-approval design before it is exposed.
- A run allows up to four scopes, eight evidence passages per scope, twelve maximum steps, and a deadline no longer than five minutes. UI defaults are five passages, eight steps, and two minutes.
- When `AGENT_RUN_DATABASE_URL` is unset, run records stay process-local in memory and are lost on restart. When configured, runs and idempotency keys persist in PostgreSQL (`agent_runs`), and unreachable storage fails closed (`503`). There is still no user or tenant isolation; do not expose this API to untrusted users as a hosted service.
- Cancellation applies across `queued`, `running`, `retrieving`, and `synthesizing` states: synchronous synthesis runs in a daemon helper thread polled for cancellation and deadlines every 0.1s, discarding late output if interrupted (though the underlying synchronous provider HTTP call may finish in the background until its provider timeout expires).
- A failure in any retrieval scope fails the run; partial retrieval results are not synthesized as if the comparison were complete.
- Citations are derived from retrieved evidence metadata. This does not replace a future answer-grounding verifier.

## How to learn from the code

- Read `RunRequest.validate` and `AgentRunStore.create` to see input limits and idempotency.
- Read `AgentRuntime.execute` to follow the state transitions in order.
- Read `_invoke_tool` to see how server authorization is checked before execution.
- Read `start_agent_run` in the API services to see background execution and safe failure conversion.
- Open the Agent Runtime tab and submit a research run, then a comparison. Compare scope-specific evidence and the trace phases.
- Try an invalid comparison with fewer than two tickers, repeat an idempotency key with a changed body in the API, or use empty evidence in unit tests to inspect safe outcomes.

## Verification

Run the focused backend tests with:

```bash
PYTHONPATH=src pytest -q tests/unit/test_agent_runtime.py tests/unit/test_agent_run_store.py tests/unit/test_postgres_store.py tests/unit/test_agent_services.py tests/unit/test_agent_api.py tests/unit/test_financial_tools.py
```

Latest local verification:

- Backend: **171 passed, 10 skipped**, **82.17% total coverage** against the 75% gate (`engine.py` **98%**, `errors.py` **100%**, `postgres_store.py` **99%**); `ruff check` passed.
- Opt-in PostgreSQL integration (`tests/integration/test_agent_run_postgres.py` against local PostgreSQL 18.3, isolated in `agent_runs_test` table inside `finsight`): **2 passed**.
- Frontend: **19 passed** (7 files); **81.63% lines**, **78.94% statements**, **73.13% branches**, and **64.51% functions**, meeting configured thresholds (75%, 75%, 65%, 60%). The Agent Runtime page is **89.36%** line-covered. Formatting, typecheck, lint, and production build passed.
- Previously recorded (2026-12-16) Docker Compose live checks: API, UI, and Qdrant health checks passed, and live research and comparison runs completed with local Ollama. A research run answered a question about Apple's FY2024 share repurchase authorization from one AAPL filing passage and cited its evidence ID; a second run calculated 10% growth and abstained from a revenue claim when its retrieved passage did not support that question; a live comparison run independently retrieved AAPL and MSFT passages and preserved both scope labels. These runs verify orchestration and citation flow; the abstention example shows that successful execution does not guarantee retrieval relevance.
- A real Ollama request first exposed the provider's 60-second default timeout and then a thinking-model response with no user-visible answer. The agent path now honors the bounded run deadline, and Ollama non-streaming calls disable reasoning mode. The later live research and comparison runs returned visible answers.
- One existing multiprocessing lock test was timing-sensitive under load; its process/event waits were extended to 60 seconds. The isolated test and complete suite pass.

Run all local checks from the repository root with `make test-coverage`; frontend verification commands are listed in the root README.
