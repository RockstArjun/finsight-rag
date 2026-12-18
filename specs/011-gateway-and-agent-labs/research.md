# Research & Design Decisions: AI Gateway & Agent Runtime Labs

## 1. Offline Simulators + 1-Click Demo Stream vs. Synthetic Failure Backend Endpoints
- **Decision**: Implement `gatewaySim.ts` and `agentSim.ts` as deterministic client-side simulators mirroring exact Python policy rules (`ChatGateway`, `AgentRuntime`, `ALLOWED_TOOLS`, `configs/pricing.yaml`) plus an offline AAPL FY2024 demo SSE stream on `/gateway`.
- **Rationale**: Keeps production API routes minimal and fail-closed (no artificial fault-injection attack surface on the FastAPI server) while letting any learner test rate-limit failovers, double-billing timeout guards, cost math, divide-by-zero errors, and disallowed tools instantly offline.

## 2. Preserving Existing Testing Library Accessibility Contracts
- **Finding in Existing Suites**:
  - `AiGatewayPage.test.tsx` calls `screen.getByRole('status')` expecting uniquely `'Ollama is not reachable.'` when providers are unavailable.
  - `AgentRuntimePage.test.tsx` calls `screen.findByRole('alert')` expecting uniquely submission/run error notices (`'agent failed'`, `'Request rejected.'`).
- **Decision**: New interactive sandbox panels use descriptive `aria-label`s, `<p className="field-error">` / stylized verdict banners instead of extra `role="status"` or `role="alert"` landmarks when idle or validating sandbox inputs.
- **Rationale**: Guarantees 100% backwards compatibility with existing automated test suites and clean screen-reader announcements.

## 3. Coalescing Text Deltas in SSE Frame Inspector
- **Decision**: Track incoming `GatewayEvent` entries chronologically, grouping consecutive `text` delta bursts cleanly if desired OR showing up to the first N text token frames + summary badge so long streams stay responsive without thousands of DOM nodes.
- **Rationale**: Real streams can emit dozens of word chunks; bounding visible text frames or summarizing chunk deltas keeps DOM size compact at 60fps.
