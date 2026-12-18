import { useMemo } from 'react'
import type { Evidence } from '../../../shared/api/types'
import { scoreRankedList } from '../metricsMath'

const RUBRIC_ITEMS = [
  { grade: 0, label: 'Not relevant', detail: 'Off-topic or wrong period/entity', tone: 'grade-0' },
  { grade: 1, label: 'Context', detail: 'Related background only', tone: 'grade-1' },
  { grade: 2, label: 'Partial support', detail: 'Answers part of the question', tone: 'grade-2' },
  { grade: 3, label: 'Direct answer', detail: 'Exact table or prose proof', tone: 'grade-3' },
]

function formatPreview(value: number | null): string {
  return value === null ? '—' : value.toFixed(3)
}

export function GradingRubricCard({
  candidates,
  grades,
}: {
  candidates: Evidence[]
  grades: Record<string, number>
}) {
  const preview = useMemo(
    () =>
      scoreRankedList(
        candidates.map((item) => item.chunk_id),
        grades,
      ),
    [candidates, grades],
  )

  return (
    <div className="rubric-card">
      <div className="rubric-legend" aria-label="Relevance grading rubric">
        {RUBRIC_ITEMS.map((item) => (
          <div className={`rubric-pill ${item.tone}`} key={item.grade}>
            <b>{item.grade}</b>
            <div>
              <span>{item.label}</span>
              <small>{item.detail}</small>
            </div>
          </div>
        ))}
      </div>

      <div className="rubric-preview" aria-label="Live score preview from current grades">
        <div className="rubric-preview-copy">
          <small>LIVE SCORE PREVIEW ON LOADED ORDER</small>
          <span>
            {preview.relevantCount > 0
              ? `Calculated from ${preview.relevantCount} positive grade${preview.relevantCount === 1 ? '' : 's'} — drafts stay isolated until you click Complete review.`
              : 'Assign at least one grade 1–3 below to preview Recall@5, MRR, and nDCG@10 in real time.'}
          </span>
        </div>
        <div className="rubric-preview-scores">
          <div>
            <small>RECALL@5</small>
            <b data-testid="rubric-preview-recall5">{formatPreview(preview.recallAt5)}</b>
          </div>
          <div>
            <small>MRR</small>
            <b data-testid="rubric-preview-mrr">{formatPreview(preview.mrr)}</b>
          </div>
          <div>
            <small>nDCG@10</small>
            <b data-testid="rubric-preview-ndcg10">{formatPreview(preview.ndcgAt10)}</b>
          </div>
        </div>
      </div>
    </div>
  )
}
