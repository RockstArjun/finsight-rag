/* Offline AI Gateway policy, pricing, SSE framing, and citation parity simulator. */

import type { Evidence, GatewayEvent } from '../../shared/api/types'

export type GatewayScenarioId =
  | 'happy_stream'
  | 'rate_limit_failover'
  | 'timeout_billing_guard'
  | 'mid_stream_disconnect'

export type SimulatedAttempt = {
  attempt: number
  providerId: string
  modelId: string
  outcome: 'success' | 'failure'
  errorCategory: string | null
  retryable: boolean
  uncertainOutcome: boolean
  durationMs: number
  note: string
}

export type GatewaySimulationResult = {
  scenarioId: GatewayScenarioId
  label: string
  outcome: 'completed' | 'failed'
  fallbackTriggered: boolean
  billingGuardTriggered: boolean
  midStreamAborted: boolean
  ruleSummary: string
  attempts: SimulatedAttempt[]
}

export type ProviderCostEstimate = {
  providerId: string
  label: string
  modelId: string
  inputPerMillion: number
  outputPerMillion: number
  inputCostUsd: number
  outputCostUsd: number
  totalCostUsd: number
  costPer1kUsd: number
  localOnly: boolean
}

export type SseCapturedFrame = {
  id: number
  type: GatewayEvent['type']
  elapsedMs: number
  summary: string
  payload: unknown
}

export type CitationCheck = {
  citedIds: string[]
  verifiedIds: string[]
  unverifiedIds: string[]
  coverage: number | null
}

export const PRICING_TABLE_VERSION = 'reference-rates-2026-12-13-v1'

export const GATEWAY_SCENARIO_LABELS: Record<GatewayScenarioId, string> = {
  happy_stream: 'Happy Grounded Stream',
  rate_limit_failover: 'Rate Limit -> Safe Fallback',
  timeout_billing_guard: 'Timeout (Double-Billing Guard)',
  mid_stream_disconnect: 'Mid-Stream Partial Abort',
}

export const PROVIDER_PRICING = [
  {
    providerId: 'ollama',
    label: 'Ollama (Local)',
    modelId: 'gemma4:12b-mlx',
    inputPerMillion: 0,
    outputPerMillion: 0,
    localOnly: true,
  },
  {
    providerId: 'openai',
    label: 'OpenAI',
    modelId: 'openai/gpt-6-luna',
    inputPerMillion: 0.1,
    outputPerMillion: 0.5,
    localOnly: false,
  },
  {
    providerId: 'gemini',
    label: 'Google Gemini',
    modelId: 'gemini/gemini-3.8-flash',
    inputPerMillion: 0.75,
    outputPerMillion: 3.75,
    localOnly: false,
  },
  {
    providerId: 'anthropic',
    label: 'Anthropic',
    modelId: 'anthropic/claude-sonnet-5',
    inputPerMillion: 2.0,
    outputPerMillion: 10.0,
    localOnly: false,
  },
] as const

export function estimateProviderCosts(
  inputTokens: number,
  outputTokens: number,
): ProviderCostEstimate[] {
  const safeIn = Math.max(0, Number.isFinite(inputTokens) ? inputTokens : 0)
  const safeOut = Math.max(0, Number.isFinite(outputTokens) ? outputTokens : 0)

  return PROVIDER_PRICING.map((entry) => {
    const inputCostUsd = (safeIn / 1_000_000) * entry.inputPerMillion
    const outputCostUsd = (safeOut / 1_000_000) * entry.outputPerMillion
    const totalCostUsd = inputCostUsd + outputCostUsd
    return {
      providerId: entry.providerId,
      label: entry.label,
      modelId: entry.modelId,
      inputPerMillion: entry.inputPerMillion,
      outputPerMillion: entry.outputPerMillion,
      inputCostUsd,
      outputCostUsd,
      totalCostUsd,
      costPer1kUsd: totalCostUsd * 1000,
      localOnly: entry.localOnly,
    }
  })
}

export function simulateGatewayPolicy(
  scenarioId: GatewayScenarioId,
  maxAttempts: number,
  fallbackEnabled: boolean,
): GatewaySimulationResult {
  const clampedAttempts = Math.min(3, Math.max(1, Math.trunc(maxAttempts)))

  if (scenarioId === 'happy_stream') {
    return {
      scenarioId,
      label: GATEWAY_SCENARIO_LABELS[scenarioId],
      outcome: 'completed',
      fallbackTriggered: false,
      billingGuardTriggered: false,
      midStreamAborted: false,
      ruleSummary:
        'Evidence is retrieved first; primary streams tokens cleanly and settles Attempt #1.',
      attempts: [
        {
          attempt: 1,
          providerId: 'ollama',
          modelId: 'gemma4:12b-mlx',
          outcome: 'success',
          errorCategory: null,
          retryable: false,
          uncertainOutcome: false,
          durationMs: 420,
          note: 'Connected cleanly after emitting retrieved filing passages.',
        },
      ],
    }
  }

  if (scenarioId === 'rate_limit_failover') {
    const attempts: SimulatedAttempt[] = []
    for (let idx = 1; idx <= clampedAttempts; idx += 1) {
      attempts.push({
        attempt: idx,
        providerId: 'openai',
        modelId: 'gpt-6-luna',
        outcome: 'failure',
        errorCategory: 'rate_limit',
        retryable: true,
        uncertainOutcome: false,
        durationMs: 145,
        note: 'HTTP 429 before any token streamed -> safe deterministic failure (retryable=true).',
      })
    }
    if (fallbackEnabled) {
      attempts.push({
        attempt: clampedAttempts + 1,
        providerId: 'gemini',
        modelId: 'gemini-3.8-flash',
        outcome: 'success',
        errorCategory: null,
        retryable: false,
        uncertainOutcome: false,
        durationMs: 390,
        note: 'Zero tokens had leaked to the user, so ChatGateway safely failed over to fallback provider.',
      })
    }
    return {
      scenarioId,
      label: GATEWAY_SCENARIO_LABELS[scenarioId],
      outcome: fallbackEnabled ? 'completed' : 'failed',
      fallbackTriggered: fallbackEnabled,
      billingGuardTriggered: false,
      midStreamAborted: false,
      ruleSummary: fallbackEnabled
        ? `Primary exhausted ${clampedAttempts} retryable attempt(s) before first token; fallback provider completed the stream seamlessly.`
        : `Primary exhausted ${clampedAttempts} retryable attempt(s) and failed cleanly because AI_FALLBACK_PROVIDER is off.`,
      attempts,
    }
  }

  if (scenarioId === 'timeout_billing_guard') {
    return {
      scenarioId,
      label: GATEWAY_SCENARIO_LABELS[scenarioId],
      outcome: 'failed',
      fallbackTriggered: false,
      billingGuardTriggered: true,
      midStreamAborted: false,
      ruleSummary:
        'DOUBLE-BILLING GUARD: Timed-out requests set uncertain_outcome=true. Even with retries or fallback enabled, ChatGateway refuses automatic replay because the upstream provider may already have processed and billed Attempt #1.',
      attempts: [
        {
          attempt: 1,
          providerId: 'anthropic',
          modelId: 'claude-sonnet-5',
          outcome: 'failure',
          errorCategory: 'timeout',
          retryable: true,
          uncertainOutcome: true,
          durationMs: 30000,
          note: 'Deadline exceeded in flight (uncertain_outcome=true) -> silent retries & fallback blocked immediately.',
        },
      ],
    }
  }

  return {
    scenarioId,
    label: GATEWAY_SCENARIO_LABELS[scenarioId],
    outcome: 'failed',
    fallbackTriggered: false,
    billingGuardTriggered: false,
    midStreamAborted: true,
    ruleSummary:
      'STREAM COHERENCE GUARD: Once text_started=true emits tokens to the browser, ChatGateway never splices a second model onto half a sentence—it closes with an explicit stream error instead.',
    attempts: [
      {
        attempt: 1,
        providerId: 'openai',
        modelId: 'gpt-6-luna',
        outcome: 'failure',
        errorCategory: 'unavailable',
        retryable: true,
        uncertainOutcome: false,
        durationMs: 680,
        note: 'Socket dropped after 24 tokens already streamed to client; restart suppressed.',
      },
    ],
  }
}

export function parseGroundedCitations(answer: string, evidence: Evidence[]): CitationCheck {
  const validIds = new Set(evidence.map((item) => item.chunk_id))
  const seen = new Set<string>()
  const pattern = /\[(?:ID\s+)?([A-Za-z0-9][A-Za-z0-9_.:-]*)\]/g
  let match = pattern.exec(answer)
  while (match !== null) {
    seen.add(match[1])
    match = pattern.exec(answer)
  }

  const citedIds = Array.from(seen)
  const verifiedIds = citedIds.filter((id) => validIds.has(id))
  const unverifiedIds = citedIds.filter((id) => !validIds.has(id))
  return {
    citedIds,
    verifiedIds,
    unverifiedIds,
    coverage: citedIds.length > 0 ? verifiedIds.length / citedIds.length : null,
  }
}

export const GATEWAY_GUIDED_PROMPTS = [
  {
    id: 'aapl-sales',
    label: 'Apple FY2024 Net Sales',
    ticker: 'AAPL',
    mode: 'hybrid' as const,
    query: 'What were Apple’s total net sales in fiscal year 2024 compared to fiscal year 2023?',
  },
  {
    id: 'msft-cloud',
    label: 'Microsoft Intelligent Cloud',
    ticker: 'MSFT',
    mode: 'hybrid' as const,
    query: 'What drove Microsoft Intelligent Cloud revenue and operating income growth?',
  },
  {
    id: 'cross-liquidity',
    label: 'Compare AAPL & MSFT Margins',
    ticker: '',
    mode: 'dense' as const,
    query: 'Compare gross margin drivers across Apple and Microsoft latest 10-K filings.',
  },
]

export const OFFLINE_DEMO_QUERY =
  'What were Apple’s total net sales and gross margin in fiscal year 2024?'

export const OFFLINE_DEMO_EVENTS: GatewayEvent[] = [
  {
    type: 'retrieval',
    snapshot_id: 'finsight_filings_module1_v2:d207f41b63af1996',
    mode: 'hybrid',
    timings_ms: { retrieval: 48 },
    evidence: [
      {
        chunk_id: 'aapl-10k-2024-c0182',
        text: 'Consolidated Statements of Operations: Total net sales for fiscal year 2024 were $391,035 million compared to $383,285 million in fiscal year 2023.',
        metadata: {
          ticker: 'AAPL',
          doc_type: '10-K',
          fiscal_year: 2024,
          section: 'Item 8',
          chunk_type: 'table',
        },
        score: 0.94,
      },
      {
        chunk_id: 'aapl-10k-2024-c0189',
        text: 'Products net sales were $294,866 million and Services net sales reached $96,169 million, pushing total gross margin to $180,683 million (46.2%).',
        metadata: {
          ticker: 'AAPL',
          doc_type: '10-K',
          fiscal_year: 2024,
          section: 'Item 7',
          chunk_type: 'prose',
        },
        score: 0.89,
      },
    ],
  },
  {
    type: 'text',
    text: 'Apple reported total net sales of $391,035 million in fiscal year 2024 (up from $383,285 million in FY2023) [ID aapl-10k-2024-c0182]. ',
  },
  {
    type: 'text',
    text: 'Growth in Services ($96,169 million) lifted total gross margin to $180,683 million, or 46.2% [ID aapl-10k-2024-c0189].',
  },
  {
    type: 'complete',
    provider_id: 'openai',
    model_id: 'gpt-6-luna',
    finish_reason: 'stop',
    usage: {
      input_tokens: 1240,
      output_tokens: 142,
      total_tokens: 1382,
      provenance: 'reported',
    },
    cost: {
      amount: '0.00020',
      currency: 'USD',
      price_table_version: PRICING_TABLE_VERSION,
      provenance: 'estimated',
    },
    attempts: [
      {
        provider_id: 'openai',
        model_id: 'gpt-6-luna',
        outcome: 'success',
        duration_ms: 412,
      },
    ],
  },
]
