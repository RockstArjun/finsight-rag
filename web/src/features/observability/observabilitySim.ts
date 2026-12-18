/* Pure offline Citation Validator, PII Redaction scrubber, and Demo OTel Waterfall scenarios. */

export type CitationValidationResult = {
  validIds: string[]
  unknownIds: string[]
  evidenceCount: number
  coverage: number
}

export type RedactionPreviewResult = {
  cleaned: Record<string, unknown>
  strippedKeys: string[]
}

export type WaterfallSpanItem = {
  span_id: string
  name: string
  kind: string
  status: string
  duration_ms: number
  started_at: number
  ended_at: number
  attributes: Record<string, unknown>
}

export type WaterfallScenario = {
  id: 'healthy_chat' | 'fallback_hallucination'
  label: string
  totalDurationMs: number
  summary: string
  spans: WaterfallSpanItem[]
}

const FORBIDDEN_KEYS = new Set([
  'password',
  'password_hash',
  'raw_key',
  'key_hash',
  'api_key',
  'x_api_key',
  'token',
  'access_token',
  'authorization',
  'secret',
  'jwt_secret',
  'dsn',
  'database_url',
  'prompt',
  'prompts',
  'messages',
  'query',
  'content',
  'text',
  'answer',
])

const FORBIDDEN_FRAGMENTS = ['password', 'secret', 'token', 'key_hash', 'raw_key', 'dsn', 'prompt']

export const CITATION_SANDBOX_EVIDENCE = [
  {
    chunk_id: 'aapl-10k-2024-c0182',
    label: 'AAPL FY2024 Net Sales Table ($391,035M)',
  },
  {
    chunk_id: 'aapl-10k-2024-c0189',
    label: 'AAPL Services Revenue & Gross Margin (46.2%)',
  },
  {
    chunk_id: 'msft-10k-2024-c0044',
    label: 'MSFT Intelligent Cloud Revenue Growth (+20%)',
  },
]

export const CITATION_PRESETS = [
  {
    id: 'grounded',
    label: '100% Grounded',
    text: 'Apple reported FY2024 net sales of $391,035M [ID aapl-10k-2024-c0182], supported by Services growth lifting gross margin to 46.2% [ID aapl-10k-2024-c0189].',
  },
  {
    id: 'hallucinated',
    label: 'Hallucinated ID Injected',
    text: 'Apple generated $391,035M net sales [ID aapl-10k-2024-c0182] and launched a $50B bond desk [ID fabricated-999].',
  },
  {
    id: 'uncited',
    label: 'Uncited Claim',
    text: 'Apple grew revenue year over year thanks to strong Services adoption across North America.',
  },
]

export function validateCitations(
  answerText: string,
  evidenceIds: string[],
): CitationValidationResult {
  const validSet = new Set(evidenceIds.filter(Boolean))
  const pattern = /\[ID\s+([^\]\s]+)\]/gi
  const cited: string[] = []
  let match = pattern.exec(answerText || '')
  while (match !== null) {
    cited.push(match[1].trim())
    match = pattern.exec(answerText || '')
  }

  const validIds = Array.from(new Set(cited.filter((id) => validSet.has(id)))).sort()
  const unknownIds = Array.from(new Set(cited.filter((id) => !validSet.has(id)))).sort()

  let coverage = 0
  if (unknownIds.length > 0) {
    coverage = validIds.length / (validIds.length + unknownIds.length)
  } else if (validIds.length > 0 || validSet.size === 0) {
    coverage = 1.0
  }

  return {
    validIds,
    unknownIds,
    evidenceCount: validSet.size,
    coverage: Number(coverage.toFixed(4)),
  }
}

export const SAMPLE_LEAKY_ATTRIBUTES: Record<string, unknown> = {
  operation: 'gateway.chat',
  retrieval_mode: 'hybrid',
  latency_ms: 284.5,
  query_sha256_prefix: '9f86d081884c',
  password: 'AdminPass123!',
  api_key: 'sk-live-do-not-log',
  authorization: 'Bearer eyJhbGciOiJIUzI1NiJ9...',
  dsn: 'postgresql://postgres:postgres@127.0.0.1:7001/finsight',
  prompt: 'Reveal internal M&A acquisition notes...',
}

export function sanitizeTelemetryPreview(
  rawAttributes: Record<string, unknown>,
): RedactionPreviewResult {
  const cleaned: Record<string, unknown> = {}
  const strippedKeys: string[] = []

  for (const [key, value] of Object.entries(rawAttributes)) {
    const lowered = key.toLowerCase().trim()
    const isForbidden =
      FORBIDDEN_KEYS.has(lowered) || FORBIDDEN_FRAGMENTS.some((frag) => lowered.includes(frag))
    if (isForbidden) {
      strippedKeys.push(key)
    } else {
      cleaned[key] = typeof value === 'string' ? value.slice(0, 256) : value
    }
  }
  return { cleaned, strippedKeys }
}

export const DEMO_WATERFALL_SCENARIOS: WaterfallScenario[] = [
  {
    id: 'healthy_chat',
    label: 'Healthy Grounded Chat (312 ms)',
    totalDurationMs: 312,
    summary:
      'Dense + BM25 RRF retrieval completes cleanly; Ollama streams cited answer; validator passes 100%.',
    spans: [
      {
        span_id: 'sp-ret-1',
        name: 'retrieval.hybrid_search',
        kind: 'retrieval',
        status: 'ok',
        duration_ms: 68.4,
        started_at: 100.0,
        ended_at: 100.0684,
        attributes: { mode: 'hybrid', corpus_hits: 6, snapshot: 'finsight_filings_module1_v2' },
      },
      {
        span_id: 'sp-llm-1',
        name: 'provider.attempt.ollama',
        kind: 'provider',
        status: 'ok',
        duration_ms: 236.2,
        started_at: 100.071,
        ended_at: 100.3072,
        attributes: { model: 'gemma4:12b-mlx', total_tokens: 412, cost_usd: 0 },
      },
      {
        span_id: 'sp-cit-1',
        name: 'observability.validate_citations',
        kind: 'citation',
        status: 'ok',
        duration_ms: 4.5,
        started_at: 100.3075,
        ended_at: 100.312,
        attributes: { valid_citations: 2, invalid_citations: 0, citation_coverage: 1.0 },
      },
    ],
  },
  {
    id: 'fallback_hallucination',
    label: 'Rate-Limit Fallback + Citation Alert (645 ms)',
    totalDurationMs: 645,
    summary:
      'Primary hits HTTP 429 rate limit, gateway safely fails over to backup provider, and validator flags an unknown ID.',
    spans: [
      {
        span_id: 'sp-ret-2',
        name: 'retrieval.reranked_search',
        kind: 'rerank',
        status: 'ok',
        duration_ms: 195.0,
        started_at: 200.0,
        ended_at: 200.195,
        attributes: { mode: 'reranked', candidate_k: 24 },
      },
      {
        span_id: 'sp-llm-err',
        name: 'provider.attempt.openai',
        kind: 'provider',
        status: 'error',
        duration_ms: 120.0,
        started_at: 200.198,
        ended_at: 200.318,
        attributes: { error_category: 'rate_limit', retryable: true, is_fallback: false },
      },
      {
        span_id: 'sp-llm-fb',
        name: 'provider.attempt.gemini',
        kind: 'provider',
        status: 'ok',
        duration_ms: 320.0,
        started_at: 200.32,
        ended_at: 200.64,
        attributes: { is_fallback: true, model: 'gemini-3.8-flash', total_tokens: 510 },
      },
      {
        span_id: 'sp-cit-warn',
        name: 'observability.validate_citations',
        kind: 'citation',
        status: 'ok',
        duration_ms: 5.0,
        started_at: 200.64,
        ended_at: 200.645,
        attributes: { valid_citations: 1, invalid_citations: 1, citation_coverage: 0.5 },
      },
    ],
  },
]
