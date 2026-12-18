# Feature Specification: AI Gateway & Controlled Agent Runtime Learning Labs

**Feature Branch**: `feat/011-gateway-and-agent-labs`  
**Created**: 2026-12-19  
**Status**: In Progress  
**Input**: Transform both `/gateway` (**AI Gateway & Grounded Chat**) and `/agents` (**Controlled Agent Runtime**) into interactive, beginner-friendly Learning Labs featuring offline policy/cost/state-machine simulators, live SSE frame & agent trace visualizers, guided presets/prompts, 1-click offline demo inspection, and deterministic financial calculators + tool allowlist testers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — AI Gateway Failover, Double-Billing Guard & Cost Estimator (`P1`)
Learners visiting **AI research chat** (`/gateway`) can test how `ChatGateway` (`src/finsight/llm/gateway.py`) handles happy streaming, retryable `rate_limit` failover, `uncertain_outcome` timeouts (double-billing guard that blocks silent retries/fallback), and mid-stream disconnects—while comparing real USD costs across Ollama (local `$0`), OpenAI (`gpt-6-luna`), Google Gemini (`gemini-3.8-flash`), and Anthropic (`claude-sonnet-5`) using rates from `configs/pricing.yaml` completely offline.

**Why this priority**: Production AI gateways differ from naive SDK wrappers primarily through error categorization, retry safety, cost transparency (`UsageProvenance`), and grounded SSE framing. Seeing an `uncertain_outcome` timeout intentionally block retries makes billing safety intuitive.

**Independent Test**: Render `AiGatewayPage` offline, switch between scenarios in **Failover & Retry Simulator**, confirm `Timeout (Double-Billing Guard)` stops after 1 attempt with billing-guard notice while `Rate Limit -> Safe Fallback` fails over cleanly, and verify **Token & Cost Estimator** renders Ollama `$0.00000` alongside cloud provider estimates.

---

### User Story 2 — Live SSE Stream Frame Inspector & Grounded Citations (`P2`)
Learners and reviewers on `/gateway` can stream real answers OR click `"Load offline demo stream"` (or guided financial prompts) to observe every incoming SSE frame (`retrieval` → `text` → `complete`) with elapsed timings, wire-format preview, and interactive citation chips (`✓ chunk_id`) that highlight the corresponding SEC evidence card in Section `03`.

**Why this priority**: Beginners often view streaming as magic. Showing the discrete `retrieval` evidence frame arriving *before* the first `text` delta—and validating inline `[ID chunk_id]` citations—teaches grounded RAG architecture visually.

**Independent Test**: Click `"Load offline demo stream"` when Ollama/cloud providers are unavailable, and verify SSE frame rows render, the grounded answer displays with `[ID ...]`, verified citation chips appear, and clicking a citation highlights the matching passage card.

---

### User Story 3 — Controlled Agent State Machine Visualizer & Step-by-Step Replay (`P1`)
Learners visiting **Agent runtime** (`/agents`) can step interactively (`Prev step` / `Next step` / `Reset`) through 4 realistic agent workflows (`Research + Deterministic Math`, `AAPL vs MSFT Interleaved Comparison`, `Zero-Evidence Abstention`, and `Budget Limit & Cooperative Cancel`) on a live clickable state diagram mirroring `_ALLOWED_TRANSITIONS` (`queued` → `running` → `retrieving` → `synthesizing` → `completed`, plus `cancelled`/`failed`), seeing legal next transitions, `Idempotency-Key` protection, and step-budget progress bars without needing an active LLM.

**Why this priority**: Unconstrained agents loop endlessly, drop company scopes, or repeat side-effects on retries. Visualizing strict state transitions alongside hard ceilings (`≤4` scopes, `≤8` chunks/scope, `≤12` steps, `≤300s`) shows exactly how FinSight keeps research bounded and durable.

**Independent Test**: Render `AgentRuntimePage` offline, step through `State Machine Replay` (`Next step` advances `queued` -> `running` -> `retrieving`), inspect a state node for legal outgoing transitions, switch to `Zero-Evidence Abstention`, and verify live runs update `<StateMachineVisualizer />` automatically.

---

### User Story 4 — Deterministic Financial Calculator & Tool Allowlist Playground (`P2`)
Learners on `/agents` can test FinSight's pure-Python arithmetic tools (`calculate_growth_rate` and `calculate_margin`) directly and probe **Tool Allowlist Policy** (`retrieve_evidence`, `calculate_growth_rate`, `calculate_margin` vs unauthorized tools like `run_shell` or `drop_table`), observing deterministic percentage math and explicit `PermissionError` policy enforcement alongside one-click Guided Workflow Presets for real runs.

**Why this priority**: Demonstrating *why* LLMs never do arithmetic in their heads—and *why* `ALLOWED_TOOLS` rejects arbitrary tool calls before execution—bridges prompt engineering and safe backend systems engineering.

**Independent Test**: Switch to `Calculator & Tool Allowlist` tab in `AgentRuntimePage`, calculate growth rate (`100 -> 125 = +25.00%`) and margin (`45 / 100 = 45.00%`), test `run_shell` (`BLOCKED`), and apply a Guided Workflow Preset to prefill Section `01`.

## Requirements *(mandatory)*

- **FR-001**: Pure offline logic modules (`gatewaySim.ts`, `agentSim.ts`) MUST match `src/finsight/llm/gateway.py`, `src/finsight/llm/types.py`, `configs/pricing.yaml`, `src/finsight/runtime/engine.py`, and `src/finsight/tools/financial_calculator.py` rules accurately.
- **FR-002**: Existing unit tests and accessibility selectors in `AiGatewayPage.test.tsx` and `AgentRuntimePage.test.tsx` MUST remain 100% preserved (including unique `role="status"` / `role="alert"` semantics during error assertions).
- **FR-003**: Both pages MUST use FinSight Obsidian theme tokens, wrap animations inside `MotionConfig`, animate only GPU-composited properties (`scaleX`, `opacity`, `y`), expose Web Audio feedback synced with the global toggle, and adapt across `1280px+`, `<= 960px`, and `<= 640px` without horizontal overflow.
- **FR-004**: User-facing strings and comments MUST NOT contain internal staging labels (`Module N` / `Phase N`).
- **FR-005**: Synchronize Platform Handbook Chapters 07–08, `PROJECT_MAP` in `handbookData.ts`, `README.md`, and `docs/LEARNING_NOTEBOOK.md`.

## Success Criteria *(mandatory)*

- **SC-001**: Both `/gateway` and `/agents` pass offline unit/coverage tests (`vitest --coverage >= 75/75/65/60`), `tsc -b`, `oxlint` (`0` warnings/errors), Prettier, and `vite build`.
- **SC-002**: All backend tests & linters stay green (`ruff`, `sync_theme.py --check`, `pytest --cov-branch >= 75%`).
- **SC-003**: Live Docker web container rebuilt cleanly (`docker compose up -d --no-deps --build web`) serves `/gateway`, `/agents`, and `/handbook` (`200 OK`) while keeping Floci RDS + Redis healthy.
