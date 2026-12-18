import { describe, expect, it } from 'vitest'
import {
  computeNdcgAtK,
  computeRecallAtK,
  computeReciprocalRank,
  explainPlaygroundSlots,
  scoreRankedList,
  type PlaygroundSlot,
} from './metricsMath'

describe('metricsMath parity with Python evaluation metrics', () => {
  it('returns null when qrels have no positive grades', () => {
    expect(computeRecallAtK(['c1', 'c2'], {}, 5)).toBeNull()
    expect(computeRecallAtK(['c1', 'c2'], { c1: 0 }, 5)).toBeNull()
    expect(computeReciprocalRank(['c1', 'c2'], { c1: 0 })).toBeNull()
    expect(computeNdcgAtK(['c1', 'c2'], { c1: 0 }, 5)).toBeNull()
  })

  it('throws when k < 1', () => {
    expect(() => computeRecallAtK(['c1'], { c1: 3 }, 0)).toThrow()
    expect(() => computeNdcgAtK(['c1'], { c1: 3 }, 0)).toThrow()
  })

  it('matches the Handbook worked example [0, 3, 2]', () => {
    const ranked = ['c_noise', 'c_direct', 'c_partial']
    const qrels = { c_noise: 0, c_direct: 3, c_partial: 2 }

    expect(computeRecallAtK(ranked, qrels, 3)).toBe(1)
    expect(computeReciprocalRank(ranked, qrels)).toBe(0.5)
    expect(computeNdcgAtK(ranked, qrels, 3)).toBeCloseTo(0.665315246, 6)
  })

  it('computes full scoreRankedList preview accurately', () => {
    const preview = scoreRankedList(['a', 'b', 'c', 'd'], { d: 3, b: 1 })
    expect(preview.relevantCount).toBe(2)
    expect(preview.recallAt5).toBe(1)
    expect(preview.recallAt10).toBe(1)
    expect(preview.mrr).toBe(0.5)
    expect(preview.ndcgAt10).toBeCloseTo(0.47774855, 6)
  })

  it('returns null breakdown when zero slots or corpus chunks are relevant', () => {
    const slots: PlaygroundSlot[] = [
      { id: 's1', title: 'Noise 1', source: 'AAPL 10-K', grade: 0 },
      { id: 's2', title: 'Noise 2', source: 'AAPL 10-K', grade: 0 },
    ]
    const empty = explainPlaygroundSlots(slots, 0, 5)
    expect(empty.recallAt5).toBeNull()
    expect(empty.mrr).toBeNull()
    expect(empty.ndcgAt5).toBeNull()
    expect(empty.firstRelevantRank).toBeNull()
  })

  it('returns 0 MRR when relevant evidence falls outside retrieved list', () => {
    expect(computeReciprocalRank(['a', 'b'], { c: 3 })).toBe(0)
  })

  it('explains Buried Answer vs Perfect Rank #1 in playground breakdown', () => {
    const slots: PlaygroundSlot[] = [
      { id: 's1', title: 'Noise 1', source: 'AAPL 10-K', grade: 0 },
      { id: 's2', title: 'Noise 2', source: 'AAPL 10-K', grade: 0 },
      { id: 's3', title: 'Noise 3', source: 'AAPL 10-K', grade: 0 },
      { id: 's4', title: 'Revenue Table', source: 'AAPL 10-K', grade: 3 },
      { id: 's5', title: 'Segment Note', source: 'AAPL 10-K', grade: 2 },
    ]
    const buried = explainPlaygroundSlots(slots, 3)
    expect(buried.foundRelevant).toBe(2)
    expect(buried.effectiveTotalRelevant).toBe(3)
    expect(buried.firstRelevantRank).toBe(4)
    expect(buried.recallAt5).toBeCloseTo(2 / 3, 5)
    expect(buried.mrr).toBe(0.25)
    expect(buried.dcgTerms).toHaveLength(5)
    expect(buried.idcgTerms).toHaveLength(3)
    expect(buried.ndcgAt5).toBeCloseTo(buried.dcg / buried.idcg, 6)

    const perfect: PlaygroundSlot[] = [
      { id: 's4', title: 'Revenue Table', source: 'AAPL 10-K', grade: 3 },
      { id: 's5', title: 'Segment Note', source: 'AAPL 10-K', grade: 2 },
      { id: 's6', title: 'Background Note', source: 'AAPL 10-K', grade: 1 },
      { id: 's1', title: 'Noise 1', source: 'AAPL 10-K', grade: 0 },
      { id: 's2', title: 'Noise 2', source: 'AAPL 10-K', grade: 0 },
    ]
    const top = explainPlaygroundSlots(perfect, 3)
    expect(top.recallAt5).toBe(1)
    expect(top.mrr).toBe(1)
    expect(top.ndcgAt5).toBeCloseTo(1, 6)
  })
})
