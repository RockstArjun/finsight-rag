/* Pure TypeScript retrieval metric engine matching src/finsight/evaluation/metrics.py 1:1. */

export type RelevanceGrade = 0 | 1 | 2 | 3

export type PlaygroundSlot = {
  id: string
  title: string
  source: string
  grade: RelevanceGrade
}

export type DcgTerm = {
  rank: number
  grade: number
  numerator: number
  discount: number
  contribution: number
}

export type PlaygroundBreakdown = {
  recallAt5: number | null
  mrr: number | null
  ndcgAt5: number | null
  foundRelevant: number
  effectiveTotalRelevant: number
  firstRelevantRank: number | null
  dcg: number
  idcg: number
  dcgTerms: DcgTerm[]
  idcgTerms: DcgTerm[]
}

export type CandidateScorePreview = {
  recallAt5: number | null
  recallAt10: number | null
  mrr: number | null
  ndcgAt10: number | null
  relevantCount: number
}

function positiveQrels(qrels: Record<string, number>): Record<string, number> {
  const relevant: Record<string, number> = {}
  for (const [evidenceId, rawGrade] of Object.entries(qrels)) {
    const grade = Math.trunc(Number(rawGrade))
    if (Number.isFinite(grade) && grade > 0) {
      relevant[evidenceId] = grade
    }
  }
  return relevant
}

function dcgGain(grade: number, rank: number): number {
  return (2 ** grade - 1) / Math.log2(rank + 1)
}

export function computeRecallAtK(
  rankedIds: string[],
  qrels: Record<string, number>,
  k: number,
): number | null {
  if (k < 1) {
    throw new Error('k must be a positive integer')
  }
  const relevant = positiveQrels(qrels)
  const totalRelevant = Object.keys(relevant).length
  if (totalRelevant === 0) return null

  const found = new Set(rankedIds.slice(0, k).filter((id) => Object.hasOwn(relevant, id)))
  return found.size / totalRelevant
}

export function computeReciprocalRank(
  rankedIds: string[],
  qrels: Record<string, number>,
): number | null {
  const relevant = positiveQrels(qrels)
  if (Object.keys(relevant).length === 0) return null

  for (let idx = 0; idx < rankedIds.length; idx += 1) {
    if (Object.hasOwn(relevant, rankedIds[idx])) {
      return 1 / (idx + 1)
    }
  }
  return 0
}

export function computeNdcgAtK(
  rankedIds: string[],
  qrels: Record<string, number>,
  k: number,
): number | null {
  if (k < 1) {
    throw new Error('k must be a positive integer')
  }
  const relevant = positiveQrels(qrels)
  const grades = Object.values(relevant)
  if (grades.length === 0) return null

  const dcg = rankedIds
    .slice(0, k)
    .reduce((total, evidenceId, idx) => total + dcgGain(relevant[evidenceId] ?? 0, idx + 1), 0)

  const idealGrades = [...grades].sort((a, b) => b - a).slice(0, k)
  const ideal = idealGrades.reduce((total, grade, idx) => total + dcgGain(grade, idx + 1), 0)
  return ideal > 0 ? dcg / ideal : 0
}

export function scoreRankedList(
  rankedIds: string[],
  qrels: Record<string, number>,
): CandidateScorePreview {
  const relevantCount = Object.keys(positiveQrels(qrels)).length
  return {
    recallAt5: computeRecallAtK(rankedIds, qrels, 5),
    recallAt10: computeRecallAtK(rankedIds, qrels, 10),
    mrr: computeReciprocalRank(rankedIds, qrels),
    ndcgAt10: computeNdcgAtK(rankedIds, qrels, 10),
    relevantCount,
  }
}

export function explainPlaygroundSlots(
  slots: PlaygroundSlot[],
  totalRelevantInCorpus: number,
  k = 5,
): PlaygroundBreakdown {
  const foundRelevant = slots.filter((slot) => slot.grade > 0).length
  const effectiveTotalRelevant = Math.max(totalRelevantInCorpus, foundRelevant)
  const qrels: Record<string, number> = {}

  for (const slot of slots) {
    if (slot.grade > 0) {
      qrels[slot.id] = slot.grade
    }
  }

  // Account for known relevant corpus passages missed outside the retrieved top-K list.
  const unretrievedCount = effectiveTotalRelevant - foundRelevant
  for (let idx = 0; idx < unretrievedCount; idx += 1) {
    qrels[`__unretrieved_corpus_${idx}`] = 3
  }

  const rankedIds = slots.map((slot) => slot.id)
  const firstPositiveIdx = slots.findIndex((slot) => slot.grade > 0)
  const firstRelevantRank = firstPositiveIdx === -1 ? null : firstPositiveIdx + 1

  const dcgTerms: DcgTerm[] = slots.slice(0, k).map((slot, idx) => {
    const rank = idx + 1
    const numerator = 2 ** slot.grade - 1
    const discount = Math.log2(rank + 1)
    return {
      rank,
      grade: slot.grade,
      numerator,
      discount,
      contribution: numerator / discount,
    }
  })

  const idealGrades = Object.values(positiveQrels(qrels))
    .sort((a, b) => b - a)
    .slice(0, k)
  const idcgTerms: DcgTerm[] = idealGrades.map((grade, idx) => {
    const rank = idx + 1
    const numerator = 2 ** grade - 1
    const discount = Math.log2(rank + 1)
    return {
      rank,
      grade,
      numerator,
      discount,
      contribution: numerator / discount,
    }
  })

  const dcg = dcgTerms.reduce((sum, term) => sum + term.contribution, 0)
  const idcg = idcgTerms.reduce((sum, term) => sum + term.contribution, 0)

  return {
    recallAt5: computeRecallAtK(rankedIds, qrels, k),
    mrr: computeReciprocalRank(rankedIds, qrels),
    ndcgAt5: computeNdcgAtK(rankedIds, qrels, k),
    foundRelevant,
    effectiveTotalRelevant,
    firstRelevantRank,
    dcg,
    idcg,
    dcgTerms,
    idcgTerms,
  }
}
