import { describe, expect, it } from 'vitest'
import { estimateProviderCosts, parseGroundedCitations, simulateGatewayPolicy } from './gatewaySim'

describe('gatewaySim offline policy & pricing parity', () => {
  it('simulates rate-limit retry + fallback when zero tokens streamed', () => {
    const withFallback = simulateGatewayPolicy('rate_limit_failover', 2, true)
    expect(withFallback.outcome).toBe('completed')
    expect(withFallback.fallbackTriggered).toBe(true)
    expect(withFallback.attempts).toHaveLength(3)
    expect(withFallback.attempts[2].providerId).toBe('gemini')

    const noFallback = simulateGatewayPolicy('rate_limit_failover', 2, false)
    expect(noFallback.outcome).toBe('failed')
    expect(noFallback.fallbackTriggered).toBe(false)
    expect(noFallback.attempts).toHaveLength(2)
  })

  it('enforces the double-billing guard on uncertain timeouts regardless of maxAttempts', () => {
    const result = simulateGatewayPolicy('timeout_billing_guard', 3, true)
    expect(result.outcome).toBe('failed')
    expect(result.billingGuardTriggered).toBe(true)
    expect(result.fallbackTriggered).toBe(false)
    expect(result.attempts).toHaveLength(1)
    expect(result.attempts[0].errorCategory).toBe('timeout')
    expect(result.attempts[0].uncertainOutcome).toBe(true)
  })

  it('blocks mid-stream stitching after tokens started streaming', () => {
    const result = simulateGatewayPolicy('mid_stream_disconnect', 3, true)
    expect(result.outcome).toBe('failed')
    expect(result.midStreamAborted).toBe(true)
    expect(result.fallbackTriggered).toBe(false)
    expect(result.attempts).toHaveLength(1)
  })

  it('computes exact provider costs matching configs/pricing.yaml', () => {
    const estimates = estimateProviderCosts(1_000_000, 1_000_000)
    const byId = Object.fromEntries(estimates.map((e) => [e.providerId, e]))

    expect(byId.ollama.totalCostUsd).toBe(0)
    expect(byId.openai.totalCostUsd).toBeCloseTo(0.6, 6)
    expect(byId.gemini.totalCostUsd).toBeCloseTo(4.5, 6)
    expect(byId.anthropic.totalCostUsd).toBeCloseTo(12.0, 6)
  })

  it('verifies grounded citation IDs against retrieved evidence', () => {
    const check = parseGroundedCitations(
      'Sales grew [ID c1] while unknown claim [ID fake_99] was unverified.',
      [{ chunk_id: 'c1', text: 'Net sales grew.', metadata: {} }],
    )
    expect(check.citedIds).toEqual(['c1', 'fake_99'])
    expect(check.verifiedIds).toEqual(['c1'])
    expect(check.unverifiedIds).toEqual(['fake_99'])
    expect(check.coverage).toBe(0.5)
  })
})
