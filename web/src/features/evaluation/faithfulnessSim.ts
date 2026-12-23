export type ClaimAuditStatus = 'supported' | 'numeric_mismatch' | 'invalid_citation' | 'uncited'

export type FaithfulnessEvidenceSample = {
  chunk_id: string
  label: string
  text: string
}

export type NumericMention = {
  raw: string
  kind: 'percent' | 'bps' | 'scalar'
  rawValue: number
  scaledValue: number
  explicitUnit: string | null
}

export type ClaimAuditItem = {
  sentence: string
  status: ClaimAuditStatus
  cited_ids: string[]
  unknown_ids: string[]
  numeric_mentions: string[]
  mismatched_numbers: string[]
}

export type FaithfulnessResult = {
  faithfulness_score: number
  numeric_accuracy: number
  citation_coverage: number
  supported_claim_count: number
  unsupported_claim_count: number
  numeric_mismatch_count: number
  total_claim_count: number
  abstention_detected: boolean
  valid_citation_count: number
  invalid_citation_count: number
  unknown_ids: string[]
  hallucinated_numbers: string[]
  claims: ClaimAuditItem[]
}

export type FaithfulnessPresetKey = 'grounded' | 'numeric_hallucination' | 'uncited_invalid'

export const DEFAULT_FAITHFULNESS_EVIDENCE: FaithfulnessEvidenceSample[] = [
  {
    chunk_id: 'aapl-2024-sales',
    label: 'AAPL 10-K · Item 8 Income Statement',
    text: 'Consolidated Statements of Operations (in millions): Total net sales $ 391,035; Gross margin percentage 46.2%.',
  },
  {
    chunk_id: 'aapl-2024-rd',
    label: 'AAPL 10-K · Item 7 Operating Expenses',
    text: 'Operating expenses (in millions): Research and development $ 31,370.',
  },
]

export const FAITHFULNESS_PRESETS: Record<
  FaithfulnessPresetKey,
  {
    label: string
    caption: string
    answer: string
  }
> = {
  grounded: {
    label: 'Grounded AAPL Summary',
    caption:
      'Normalizes $391.0B -> 391,035 million and matches 46.2% + $31,370M against cited filings.',
    answer:
      'Apple reported FY2024 total net sales of $391.0B with a 46.2% gross margin [ID aapl-2024-sales]. Research and development spending reached $31,370 million [ID aapl-2024-rd].',
  },
  numeric_hallucination: {
    label: 'Silent Numeric Hallucination',
    caption:
      'Looks perfectly cited on the surface, yet swaps R&D from $31,370M to $34.1B (~8.7% off).',
    answer:
      'Apple reported FY2024 net sales of $391.0B [ID aapl-2024-sales]. Research and development expense surged to $34.1B [ID aapl-2024-rd].',
  },
  uncited_invalid: {
    label: 'Uncited & Fabricated ID',
    caption:
      'Detects both uncited factual assertions and nonexistent [ID fake-999] chunk citations.',
    answer:
      'Apple FY2024 gross margin was 46.2% [ID aapl-2024-sales]. Operating cash flow reached $125B with no source tag. Capital expenditure hit $9.4B [ID fake-999].',
  },
}

const ID_MARKER_RE = /\[ID\s+([^\]\s]+)\]/gi
const YEAR_PREFIX_RE = /(?:fy|fiscal(?:\s+year)?|item|note|10-k|10-q)\s*[-–]?\s*$/i
const ABSTENTION_RE =
  /\b(?:insufficient evidence|cannot determine|unable to (?:determine|answer|verify)|does not (?:contain|state|disclose|provide)|not disclosed|no matching filing evidence|cannot provide (?:personalized )?investment advice)\b/i

const UNIT_MULTIPLIERS: Record<string, number> = {
  trillion: 1e12,
  t: 1e12,
  billion: 1e9,
  bn: 1e9,
  b: 1e9,
  million: 1e6,
  m: 1e6,
  thousand: 1e3,
  k: 1e3,
}

export function detectTextScale(text: string): number {
  const lowered = (text || '').toLowerCase()
  if (/\bin\s+billions\b/.test(lowered)) return 1e9
  if (/\bin\s+millions\b/.test(lowered)) return 1e6
  if (/\bin\s+thousands\b/.test(lowered)) return 1e3
  return 1
}

export function extractNumericMentions(text: string, defaultScale = 1): NumericMention[] {
  const cleaned = (text || '').replace(ID_MARKER_RE, ' ')
  const regex =
    /(?<![A-Za-z0-9_])(\$?\s*[+-]?\d[\d,]*(?:\.\d+)?)(?:\s*(%|percent\b|bps\b|trillion\b|billion\b|million\b|thousand\b|bn\b|T\b|B\b|M\b|K\b))?/g
  const mentions: NumericMention[] = []

  for (const match of cleaned.matchAll(regex)) {
    const rawNum = match[1] ?? ''
    const unitRaw = (match[2] ?? '').trim()
    const index = match.index ?? 0
    const prefix = cleaned.slice(Math.max(0, index - 16), index)
    const hasDollar = rawNum.includes('$')
    const rawVal = Number(rawNum.replace(/\$/g, '').replace(/,/g, '').trim())
    if (!Number.isFinite(rawVal)) continue

    const unitKey = unitRaw.toLowerCase()
    const isCalendarYear =
      !hasDollar &&
      !unitKey &&
      !rawNum.includes(',') &&
      !rawNum.includes('.') &&
      rawVal >= 1980 &&
      rawVal <= 2039
    if (isCalendarYear || YEAR_PREFIX_RE.test(prefix)) continue

    const isSmallPlainInt =
      !hasDollar &&
      !unitKey &&
      !rawNum.includes(',') &&
      !rawNum.includes('.') &&
      Math.abs(rawVal) < 100
    if (isSmallPlainInt) continue

    const rawToken = match[0].trim()
    if (unitKey === '%' || unitKey === 'percent') {
      mentions.push({
        raw: rawToken,
        kind: 'percent',
        rawValue: rawVal,
        scaledValue: rawVal,
        explicitUnit: '%',
      })
    } else if (unitKey === 'bps') {
      mentions.push({
        raw: rawToken,
        kind: 'bps',
        rawValue: rawVal,
        scaledValue: rawVal,
        explicitUnit: 'bps',
      })
    } else {
      const explicitMult = UNIT_MULTIPLIERS[unitKey]
      const multiplier = explicitMult ?? defaultScale
      mentions.push({
        raw: rawToken,
        kind: 'scalar',
        rawValue: rawVal,
        scaledValue: rawVal * multiplier,
        explicitUnit: unitKey || null,
      })
    }
  }
  return mentions
}

function mentionMatchesEvidence(
  answerMention: NumericMention,
  evidenceMentions: NumericMention[],
  evidenceHasScale: boolean,
): boolean {
  for (const ev of evidenceMentions) {
    if (answerMention.kind === 'percent') {
      if (ev.kind === 'percent' && Math.abs(answerMention.rawValue - ev.rawValue) <= 0.15) {
        return true
      }
      if (
        ev.kind === 'scalar' &&
        ev.explicitUnit === null &&
        Math.abs(answerMention.rawValue - ev.rawValue) <= 0.15
      ) {
        return true
      }
      continue
    }
    if (answerMention.kind === 'bps') {
      if (ev.kind === 'bps' && Math.abs(answerMention.rawValue - ev.rawValue) <= 1.0) {
        return true
      }
      continue
    }
    if (ev.kind !== 'scalar') continue

    const relTol = Math.max(1e-9, Math.abs(ev.scaledValue)) * 0.015
    if (Math.abs(answerMention.scaledValue - ev.scaledValue) <= relTol) {
      return true
    }
    if (
      answerMention.explicitUnit === null &&
      evidenceHasScale &&
      Math.abs(answerMention.rawValue - ev.rawValue) <=
        Math.max(1e-9, Math.abs(ev.rawValue)) * 0.015
    ) {
      return true
    }
  }
  return false
}

export function evaluateFaithfulness(
  answerText: string,
  evidence: { chunk_id: string; text: string }[],
): FaithfulnessResult {
  const evidenceById = new Map<string, string>()
  for (const item of evidence) {
    if (item.chunk_id) evidenceById.set(item.chunk_id, item.text || '')
  }

  const allCited = Array.from((answerText || '').matchAll(ID_MARKER_RE), (m) => m[1].trim())
  const validIds = Array.from(new Set(allCited.filter((cid) => evidenceById.has(cid))))
  const unknownIds = Array.from(new Set(allCited.filter((cid) => !evidenceById.has(cid)))).sort()
  const evidenceCount = evidenceById.size
  let citationCoverage = 0
  if (unknownIds.length > 0) {
    citationCoverage = validIds.length / (validIds.length + unknownIds.length)
  } else if (validIds.length > 0 || evidenceCount === 0) {
    citationCoverage = 1
  }

  const abstentionDetected = ABSTENTION_RE.test(answerText || '')
  const evNumsById = new Map<string, { nums: NumericMention[]; hasScale: boolean }>()
  for (const [cid, text] of evidenceById.entries()) {
    const scale = detectTextScale(text)
    evNumsById.set(cid, {
      nums: extractNumericMentions(text, scale),
      hasScale: scale > 1,
    })
  }

  const sentences = (answerText || '')
    .trim()
    .split(/(?<=[.!?])\s+|\n+/)
    .map((s) => s.trim())
    .filter((s) => s.length > 3)

  const claims: ClaimAuditItem[] = []
  const hallucinatedNumbers: string[] = []
  let totalNumChecks = 0
  let matchedNumChecks = 0

  for (const sentence of sentences) {
    const citedUnique = Array.from(
      new Set(Array.from(sentence.matchAll(ID_MARKER_RE), (m) => m[1].trim())),
    )
    const validInSent = citedUnique.filter((cid) => evidenceById.has(cid))
    const unknownInSent = citedUnique.filter((cid) => !evidenceById.has(cid))
    const sentNums = extractNumericMentions(sentence, 1)

    if (citedUnique.length === 0 && ABSTENTION_RE.test(sentence)) {
      continue
    }

    const mismatched: string[] = []
    let status: ClaimAuditStatus = 'supported'

    if (citedUnique.length === 0) {
      status = 'uncited'
      for (const item of sentNums) {
        totalNumChecks += 1
        mismatched.push(item.raw)
        hallucinatedNumbers.push(item.raw)
      }
    } else if (unknownInSent.length > 0) {
      status = 'invalid_citation'
      for (const item of sentNums) {
        totalNumChecks += 1
        mismatched.push(item.raw)
        hallucinatedNumbers.push(item.raw)
      }
    } else {
      const combinedEvNums: NumericMention[] = []
      let anyScaled = false
      for (const cid of validInSent) {
        const entry = evNumsById.get(cid)
        if (entry) {
          combinedEvNums.push(...entry.nums)
          anyScaled = anyScaled || entry.hasScale
        }
      }
      for (const item of sentNums) {
        totalNumChecks += 1
        if (mentionMatchesEvidence(item, combinedEvNums, anyScaled)) {
          matchedNumChecks += 1
        } else {
          mismatched.push(item.raw)
          hallucinatedNumbers.push(item.raw)
        }
      }
      status = mismatched.length > 0 ? 'numeric_mismatch' : 'supported'
    }

    claims.push({
      sentence,
      status,
      cited_ids: validInSent,
      unknown_ids: unknownInSent,
      numeric_mentions: sentNums.map((item) => item.raw),
      mismatched_numbers: mismatched,
    })
  }

  const totalClaims = claims.length
  const supportedClaims = claims.filter((c) => c.status === 'supported').length
  const numericMismatchCount = claims.filter((c) => c.status === 'numeric_mismatch').length
  const unsupportedClaims = totalClaims - supportedClaims
  const faithfulnessScore =
    totalClaims === 0
      ? abstentionDetected
        ? 1
        : 0
      : Number((supportedClaims / totalClaims).toFixed(4))
  const numericAccuracy =
    totalNumChecks > 0 ? Number((matchedNumChecks / totalNumChecks).toFixed(4)) : 1

  return {
    faithfulness_score: faithfulnessScore,
    numeric_accuracy: numericAccuracy,
    citation_coverage: Number(citationCoverage.toFixed(4)),
    supported_claim_count: supportedClaims,
    unsupported_claim_count: unsupportedClaims,
    numeric_mismatch_count: numericMismatchCount,
    total_claim_count: totalClaims,
    abstention_detected: abstentionDetected,
    valid_citation_count: validIds.length,
    invalid_citation_count: unknownIds.length,
    unknown_ids: unknownIds,
    hallucinated_numbers: hallucinatedNumbers,
    claims,
  }
}
