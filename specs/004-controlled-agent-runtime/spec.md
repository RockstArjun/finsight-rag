# Feature Specification: Controlled Agent Runtime

**Feature Branch**: `codex/module-3-controlled-agent-runtime`  
**Created**: 2026-12-16  
**Status**: Implemented locally; verification recorded in the Module 3 guide.
**Input**: Implement Module 3 as an end-to-end, bounded financial research and filing-comparison workflow with tests, coverage, and React UI.

## Goal

Provide visible, bounded agent workflows that retrieve filing evidence, optionally run deterministic calculations, and synthesize an evidence-grounded answer through the existing AI Gateway. The server owns tool permissions and execution limits. Model output cannot grant permissions or invoke arbitrary functions.

## User stories

### US1 — Financial research run (P1)

As a researcher, I can submit a question and see a trace of retrieval, synthesis, citations, limits, and completion/failure state.

**Acceptance**: Run creation validates inputs; execution uses only server-authorized retrieval and optional calculator tools; answer cites only retrieved evidence; empty evidence yields abstention; run has bounded steps, time, and model output.

### US2 — Filing comparison run (P1)

As a researcher, I can compare specified issuers and filing periods and see evidence grouped by scope before synthesis.

**Acceptance**: Each scope is retrieved independently with ticker/year filters; evidence provenance survives the merge; missing scope evidence is stated. If any retrieval call fails, the run fails safely instead of presenting a partial comparison as complete.

### US3 — Review run state and recover safely (P1)

As a user, I can inspect run states and failures, retry a failed read-only run, and see a deterministic execution trace.

**Acceptance**: State transitions are validated; duplicate idempotency keys do not start duplicate work (including across restarts when PostgreSQL storage is enabled); tool/provider failures become safe terminal or recoverable states; cancellation applies during `queued`, `running`, `retrieving`, and waiting on synchronous `synthesizing` calls, and step/deadline limits terminate boundedly.

## Boundaries and safety

- The first runtime is read-only. No trades, external messages, document writes, or other consequential actions exist, so no artificial human approval gate is added.
- Tool authorization is a server-side allowlist, independent of generated text.
- Financial arithmetic accepts explicit numeric inputs and is deterministic; no model-derived expression is evaluated.
- No multi-tenant persistence or user identity is claimed. Process-local in-memory storage is the zero-dependency default; optional PostgreSQL durability (`AGENT_RUN_DATABASE_URL`) stores single-workspace run history and idempotency keys across API restarts until Module 4 adds tenant isolation.

## Quality requirements

- Unit tests cover transitions, permission denial, limits, empty evidence, tool/provider failure, idempotency, comparison scopes, and calculator edge cases.
- API and React tests cover submit, progress, completion, errors, and UI trace rendering.
- Coverage is measured with existing backend/frontend gates; new runtime paths receive focused coverage.
