# Contracts: AI Gateway & Agent Runtime Learning Simulators

No backend HTTP endpoints are modified or added in Spec `011`. All live requests continue using the existing typed contracts:

- **AI Gateway**:
  - `GET /api/v1/gateway/providers` -> `GatewayCatalog`
  - `POST /api/v1/gateway/chat/stream` -> SSE frames (`retrieval`, `text`, `complete`, `error`)
- **Controlled Agent Runtime**:
  - `POST /api/v1/agents/runs` (with `Idempotency-Key` header) -> `AgentRun`
  - `GET /api/v1/agents/runs/{run_id}` -> `AgentRun`
  - `POST /api/v1/agents/runs/{run_id}/cancel` -> `AgentRun`

Client-side simulators match server policy constants verbatim:
- **Pricing Table Version**: `reference-rates-2026-12-13-v1` from `configs/pricing.yaml`.
- **Retry / Billing Safety (`src/finsight/llm/gateway.py`)**:
  - `uncertain_outcome == True` (timeout) -> terminate retries and refuse fallback immediately.
  - `textStarted == True` (mid-stream error) -> propagate terminal stream error, never stitch another provider onto partial text.
  - Pre-token `retryable == True` (`rate_limit`) -> retry up to `max_attempts`, then switch to `fallback_provider` if configured.
- **Agent State Machine (`src/finsight/runtime/engine.py`)**:
  - `_ALLOWED_TRANSITIONS`, `ALLOWED_TOOLS = {'retrieve_evidence', 'calculate_growth_rate', 'calculate_margin'}`, `MAX_SCOPES = 4`, `MAX_EVIDENCE_PER_SCOPE = 8`, `MAX_STEPS = 12`, `MAX_RUNTIME_SECONDS = 300`.
