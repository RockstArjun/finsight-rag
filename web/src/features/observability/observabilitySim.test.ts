import { describe, expect, it } from 'vitest'
import {
  CITATION_SANDBOX_EVIDENCE,
  DEMO_WATERFALL_SCENARIOS,
  SAMPLE_LEAKY_ATTRIBUTES,
  sanitizeTelemetryPreview,
  validateCitations,
} from './observabilitySim'

describe('observabilitySim citation & redaction parity', () => {
  const evidenceIds = CITATION_SANDBOX_EVIDENCE.map((e) => e.chunk_id)

  it('matches citation_validator.py coverage rules exactly', () => {
    const valid = validateCitations('Net sales rose [ID aapl-10k-2024-c0182].', evidenceIds)
    expect(valid.validIds).toEqual(['aapl-10k-2024-c0182'])
    expect(valid.unknownIds).toEqual([])
    expect(valid.coverage).toBe(1)

    const partial = validateCitations(
      'Net sales rose [ID aapl-10k-2024-c0182] and bogus [ID fake-001].',
      evidenceIds,
    )
    expect(partial.validIds).toEqual(['aapl-10k-2024-c0182'])
    expect(partial.unknownIds).toEqual(['fake-001'])
    expect(partial.coverage).toBe(0.5)

    const uncited = validateCitations('Net sales grew nicely.', evidenceIds)
    expect(uncited.coverage).toBe(0)

    const noEvidence = validateCitations('Insufficient evidence.', [])
    expect(noEvidence.coverage).toBe(1)
  })

  it('strips passwords, API keys, DSNs, auth tokens, and prompts cleanly', () => {
    const { cleaned, strippedKeys } = sanitizeTelemetryPreview(SAMPLE_LEAKY_ATTRIBUTES)
    expect(strippedKeys).toEqual(
      expect.arrayContaining(['password', 'api_key', 'authorization', 'dsn', 'prompt']),
    )
    expect(cleaned).toEqual({
      operation: 'gateway.chat',
      retrieval_mode: 'hybrid',
      latency_ms: 284.5,
      query_sha256_prefix: '9f86d081884c',
    })
  })

  it('provides ordered demo waterfall scenarios', () => {
    expect(DEMO_WATERFALL_SCENARIOS).toHaveLength(2)
    expect(DEMO_WATERFALL_SCENARIOS[1].spans.some((s) => s.status === 'error')).toBe(true)
  })
})
