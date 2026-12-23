import { describe, expect, it } from 'vitest'
import {
  DEFAULT_FAITHFULNESS_EVIDENCE,
  FAITHFULNESS_PRESETS,
  evaluateFaithfulness,
} from './faithfulnessSim'

describe('faithfulnessSim', () => {
  it('scores grounded AAPL summary at 100% faithfulness and numeric accuracy', () => {
    const result = evaluateFaithfulness(
      FAITHFULNESS_PRESETS.grounded.answer,
      DEFAULT_FAITHFULNESS_EVIDENCE,
    )
    expect(result.faithfulness_score).toBe(1)
    expect(result.numeric_accuracy).toBe(1)
    expect(result.numeric_mismatch_count).toBe(0)
    expect(result.hallucinated_numbers).toEqual([])
  })

  it('catches silent numeric hallucination despite valid citation marker', () => {
    const result = evaluateFaithfulness(
      FAITHFULNESS_PRESETS.numeric_hallucination.answer,
      DEFAULT_FAITHFULNESS_EVIDENCE,
    )
    expect(result.faithfulness_score).toBe(0.5)
    expect(result.numeric_mismatch_count).toBe(1)
    expect(result.hallucinated_numbers).toEqual(['$34.1B'])
    expect(result.claims[1].status).toBe('numeric_mismatch')
  })

  it('distinguishes uncited assertions, invalid chunk IDs, and honest abstentions', () => {
    const mixed = evaluateFaithfulness(
      FAITHFULNESS_PRESETS.uncited_invalid.answer,
      DEFAULT_FAITHFULNESS_EVIDENCE,
    )
    expect(mixed.claims.map((c) => c.status)).toEqual(['supported', 'uncited', 'invalid_citation'])

    const abstention = evaluateFaithfulness(
      'The supplied filings contain insufficient evidence for FY2030 revenue.',
      DEFAULT_FAITHFULNESS_EVIDENCE,
    )
    expect(abstention.abstention_detected).toBe(true)
    expect(abstention.faithfulness_score).toBe(1)
  })
})
