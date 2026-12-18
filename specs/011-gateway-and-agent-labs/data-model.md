# Data Model: Spec 011 Simulators & Lab State

## 1. AI Gateway Simulator (`web/src/features/ai-gateway/gatewaySim.ts`)

### `GatewayScenarioId`
`'happy_stream' | 'rate_limit_failover' | 'timeout_billing_guard' | 'mid_stream_disconnect'`

### `SimulatedAttempt`
| Field | Type | Description |
|---|---|---|
| `attempt` | `number` | 1-indexed attempt number |
| `providerId` | `string` | `ollama`, `openai`, `anthropic`, or `gemini` |
| `modelId` | `string` | Configured model slug |
| `outcome` | `'success' \| 'failure'` | Attempt status |
| `errorCategory` | `string \| null` | Normalized `ErrorCategory` (`rate_limit`, `timeout`, `unavailable`, etc.) |
| `retryable` | `boolean` | Matches `ProviderError.retryable` |
| `uncertainOutcome` | `boolean` | True when provider may still bill mid-flight timeout |
| `durationMs` | `number` | Simulated attempt duration |
| `note` | `string` | Beginner-friendly explanation of what happened |

### `ProviderCostEstimate`
- `providerId`, `label`, `modelId`, `inputPerMillion`, `outputPerMillion`
- `inputCostUsd`, `outputCostUsd`, `totalCostUsd`, `costPer1kUsd`, `localOnly`

### `SseCapturedFrame`
- `id: number`, `type: GatewayEvent['type']`, `elapsedMs: number`, `summary: string`, `payload: unknown`

### `CitationCheck`
- `citedIds: string[]`, `verifiedIds: string[]`, `unverifiedIds: string[]`, `coverage: number | null`

---

## 2. Controlled Agent Simulator (`web/src/features/agent-runtime/agentSim.ts`)

### `AgentStateName`
`'queued' | 'running' | 'retrieving' | 'synthesizing' | 'completed' | 'cancelled' | 'failed'`

### `AgentScenarioStep`
- `sequence: number`
- `status: AgentStateName`
- `phase: string`
- `detail: string`
- `stepBudgetUsed: number`
- `maxSteps: number`
- `toolUsed: string | null`
- `evidenceCount: number`
- `calculationResult?: { tool: string; formula: string; resultPercent: number }`
- `idempotencyNote: string`

### `CalculatorOutcome`
`{ ok: true; value: number; formula: string } | { ok: false; error: string }`

### `ToolPolicyDecision`
`{ tool: string; allowed: boolean; category: string; reason: string }`
