import { describe, expect, it } from 'vitest'
import {
  AGENT_SCENARIOS,
  ALLOWED_TRANSITIONS,
  checkToolPolicy,
  computeGrowthRate,
  computeMargin,
} from './agentSim'

describe('agentSim offline policy & calculator parity', () => {
  it('computes deterministic growth rate and blocks division by zero', () => {
    const ok = computeGrowthRate(100, 125)
    expect(ok.ok).toBe(true)
    if (ok.ok) expect(ok.value).toBeCloseTo(25, 5)

    const zero = computeGrowthRate(0, 125)
    expect(zero.ok).toBe(false)
    if (!zero.ok) expect(zero.error).toMatch(/denominator must not be zero/i)
  })

  it('computes deterministic margin and blocks division by zero', () => {
    const ok = computeMargin(180683, 391035)
    expect(ok.ok).toBe(true)
    if (ok.ok) expect(ok.value).toBeCloseTo(46.20635, 3)

    const zero = computeMargin(100, 0)
    expect(zero.ok).toBe(false)
  })

  it('enforces ALLOWED_TOOLS policy cleanly', () => {
    expect(checkToolPolicy('retrieve_evidence').allowed).toBe(true)
    expect(checkToolPolicy('calculate_growth_rate').allowed).toBe(true)
    expect(checkToolPolicy('calculate_margin').allowed).toBe(true)

    const blocked = checkToolPolicy('run_shell')
    expect(blocked.allowed).toBe(false)
    expect(blocked.category).toMatch(/PermissionError/)
  })

  it('ensures terminal states have zero outgoing transitions and scenario steps are legal', () => {
    expect(ALLOWED_TRANSITIONS.completed).toEqual([])
    expect(ALLOWED_TRANSITIONS.failed).toEqual([])
    expect(ALLOWED_TRANSITIONS.cancelled).toEqual([])

    for (const scenario of Object.values(AGENT_SCENARIOS)) {
      expect(scenario.steps.length).toBeGreaterThanOrEqual(3)
    }
  })
})
