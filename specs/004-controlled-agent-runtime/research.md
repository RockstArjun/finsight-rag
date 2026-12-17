# Research: Controlled Agent Runtime

## Decisions

### Bounded runtime vs. open-ended agent graph

Replaced the unused early LangGraph multi-agent scaffold (`src/finsight/agents/`, `src/finsight/graph/`) with an explicit, deterministic workflow engine (`src/finsight/runtime/engine.py`).

**Rationale**: An analyst research/comparison workbench needs predictable execution bounds (step count, deadline, scope isolation, and fail-closed tool authorization) and clear provenance rather than open-ended LLM routing loops.

### Write-through PostgreSQL store with in-memory default

Keep `AgentRunStore` working purely in memory when `AGENT_RUN_DATABASE_URL` is unset so unit tests and zero-config local runs need no database. When `AGENT_RUN_DATABASE_URL` is set, attach `PostgresRunRepository` (`psycopg` lazy-imported), create `agent_runs` idempotently, mark any prior non-terminal runs as `failed` (`INTERRUPTED_ERROR`) on startup, and release terminal runs from memory. If a configured database is unreachable, fail closed (`RunStorageError` -> HTTP `503`) rather than silently dropping durability.

**Rationale**: Analysts expect run history and idempotency keys to survive API restarts when PostgreSQL is configured, while silent fallback to memory would mask misconfiguration.

### Mid-call synthesis cancellation

`AgentRuntime` runs synchronous `synthesize(...)` inside a daemon helper thread and polls `run.cancel_event` and `deadline` every `0.1s` so `/cancel` and timeouts take effect promptly even if a provider SDK blocks.

**Rationale**: Python cannot safely interrupt an arbitrary blocking HTTP call inside a synchronous provider client; abandoning the wait on cancel/timeout unblocks the run state immediately and discards any late provider output.

### Qdrant client/server version alignment

Pinned `qdrant-client>=1.18.0,<1.19.0` in `requirements.txt` and `requirements-api.txt` to align with `qdrant/qdrant:v1.18.2` in `docker-compose.yml`, eliminating the startup compatibility warning.

## Risks and Mitigations

- **Storage outage mid-run**: `AgentRunStore._persist` logs the exception class (never query/answer/DSN) and lets the in-memory run finish rather than crashing an active run.
- **Abandoned synthesis thread**: On cancellation during synthesis, the underlying synchronous HTTP request may still run until its own provider timeout expires, though its result is discarded and the run enters `cancelled`.
- **Single-workspace scope**: `agent_runs` has no `tenant_id` or user column yet; multi-tenant isolation remains scoped to Module 4.
