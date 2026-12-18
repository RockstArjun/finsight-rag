import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import type { EvaluationRunQuery, EvaluationRunSummary } from '../../../shared/api/types'
import { useLearnMode } from '../../../shared/learn/useLearnMode'
import { useSound } from '../../../shared/sound/useSound'

type MetricKey = 'recall@5' | 'recall@10' | 'mrr' | 'ndcg@10'
type QueryStatusFilter = 'all' | 'reviewed_evidence' | 'reviewed_no_relevant'

const METRIC_META: Record<MetricKey, { label: string; badge: string; explanation: string }> = {
  'recall@5': {
    label: 'Recall@5',
    badge: 'Top-5 Coverage',
    explanation: 'Fraction of all known relevant evidence found inside the top 5 passages.',
  },
  'recall@10': {
    label: 'Recall@10',
    badge: 'Top-10 Pool Ceiling',
    explanation:
      'Fraction of known relevant evidence caught in the top 10 — key for answering multi-part financial questions.',
  },
  mrr: {
    label: 'MRR',
    badge: 'First-Hit Rank Precision',
    explanation:
      'Mean Reciprocal Rank (1 / rank of first relevant hit). Rerankers shine here by lifting exact proof to #1.',
  },
  'ndcg@10': {
    label: 'nDCG@10',
    badge: 'Graded Ordering Quality',
    explanation:
      'Rewards putting Grade-3 direct answers strictly ahead of Grade-1 context notes inside the top 10.',
  },
}

const MODE_META: Record<string, { label: string; role: string }> = {
  dense: { label: 'Dense', role: 'Semantic vector similarity (bge-m3)' },
  sparse: { label: 'Sparse · BM25', role: 'Exact keyword & ticker match (offline)' },
  hybrid: { label: 'Hybrid · RRF', role: 'Dense + BM25 rank fusion' },
  reranked: { label: 'Reranked', role: 'Hybrid pool + cross-encoder precision' },
}

const CANONICAL_MODE_ORDER = ['dense', 'sparse', 'hybrid', 'reranked']

function formatLatency(ms?: number | null): string {
  if (ms === null || ms === undefined || Number.isNaN(ms)) return '—'
  if (ms >= 1000) return `${(ms / 1000).toFixed(1)} s`
  return `${Math.round(ms)} ms`
}

function formatMetric(value?: number | null): string {
  return value === null || value === undefined ? '—' : value.toFixed(3)
}

export function BenchmarkVisualizer({
  runs,
  activeQueryId,
  onSelectQuery,
}: {
  runs: EvaluationRunSummary[]
  activeQueryId?: string
  onSelectQuery?: (queryId: string) => void
}) {
  const [selectedMetric, setSelectedMetric] = useState<MetricKey>('mrr')
  const [statusFilter, setStatusFilter] = useState<QueryStatusFilter>('all')
  const { learnMode } = useLearnMode()
  const { playClick } = useSound()

  const orderedRuns = useMemo(() => {
    return [...runs].sort((a, b) => {
      const idxA = CANONICAL_MODE_ORDER.indexOf(a.mode)
      const idxB = CANONICAL_MODE_ORDER.indexOf(b.mode)
      return (idxA === -1 ? 99 : idxA) - (idxB === -1 ? 99 : idxB)
    })
  }, [runs])

  const maxScore = useMemo(() => {
    let best = 0
    for (const run of orderedRuns) {
      const val = run.metrics?.[selectedMetric]
      if (typeof val === 'number' && val > best) {
        best = val
      }
    }
    return best
  }, [orderedRuns, selectedMetric])

  const bestModes = useMemo(() => {
    if (maxScore <= 0) return new Set<string>()
    return new Set(
      orderedRuns
        .filter((run) => {
          const val = run.metrics?.[selectedMetric]
          return typeof val === 'number' && Math.abs(val - maxScore) < 1e-6
        })
        .map((run) => run.mode),
    )
  }, [orderedRuns, selectedMetric, maxScore])

  const perQueryRows = useMemo(() => {
    const queryOrder: string[] = []
    const byQuery: Record<
      string,
      {
        queryId: string
        question: string
        status: string
        byMode: Record<string, EvaluationRunQuery>
      }
    > = {}

    for (const run of orderedRuns) {
      for (const query of run.queries ?? []) {
        if (!byQuery[query.query_id]) {
          queryOrder.push(query.query_id)
          byQuery[query.query_id] = {
            queryId: query.query_id,
            question: query.question,
            status: query.judgment_status,
            byMode: {},
          }
        }
        byQuery[query.query_id].byMode[run.mode] = query
      }
    }

    return queryOrder
      .map((id) => byQuery[id])
      .filter((row) => (statusFilter === 'all' ? true : row.status === statusFilter))
  }, [orderedRuns, statusFilter])

  const hasPerQueryData = useMemo(
    () => orderedRuns.some((run) => (run.queries?.length ?? 0) > 0),
    [orderedRuns],
  )

  return (
    <div className="bench-viz">
      <div className="bench-metric-switcher">
        <div className="facet-pills" role="group" aria-label="Select benchmark comparison metric">
          {(Object.keys(METRIC_META) as MetricKey[]).map((key) => (
            <button
              key={key}
              type="button"
              className={`facet-pill ${selectedMetric === key ? 'active' : ''}`}
              aria-pressed={selectedMetric === key}
              onClick={() => {
                playClick()
                setSelectedMetric(key)
              }}
            >
              {METRIC_META[key].label}
            </button>
          ))}
        </div>
        <p className="bench-metric-desc">
          <b>{METRIC_META[selectedMetric].badge}:</b> {METRIC_META[selectedMetric].explanation}
        </p>
      </div>

      <div className="bench-bar-chart" aria-label="4-mode metric comparison bars">
        {orderedRuns.map((run) => {
          const score = run.metrics?.[selectedMetric] ?? null
          const isWinner = bestModes.has(run.mode)
          const ratio = score !== null ? Math.min(1, Math.max(0, score)) : 0
          const modeInfo = MODE_META[run.mode] ?? { label: run.mode, role: 'Retrieval strategy' }

          return (
            <div className={`bench-bar-row ${isWinner ? 'winner' : ''}`} key={run.mode}>
              <div className="bench-bar-label">
                <div className="bench-mode-head">
                  <strong>{modeInfo.label}</strong>
                  {isWinner && <span className="bench-winner-badge">#1 Best</span>}
                </div>
                <small>{modeInfo.role}</small>
              </div>

              <div className="bench-bar-track" aria-hidden="true">
                <motion.div
                  className={`bench-bar-fill ${isWinner ? 'winner' : ''}`}
                  initial={false}
                  animate={{ scaleX: ratio }}
                  transition={{ duration: 0.28, ease: 'easeOut' }}
                />
              </div>

              <div className="bench-bar-stats">
                <b className="bench-score-value">{formatMetric(score)}</b>
                {run.median_latency_ms !== undefined && run.median_latency_ms !== null && (
                  <span className="bench-latency-pill" title="Median per-query latency">
                    {formatLatency(run.median_latency_ms)} med
                  </span>
                )}
              </div>
            </div>
          )
        })}
      </div>

      {learnMode && (
        <div className="bench-learn-callout">
          <b>Why no single strategy wins every column:</b>{' '}
          {selectedMetric === 'mrr'
            ? 'Cross-encoder reranking reads the full query and passage together, frequently pushing exact answers from rank 3–8 up to Rank #1—at the tradeoff of heavier CPU compute time.'
            : selectedMetric === 'recall@10' || selectedMetric === 'recall@5'
              ? 'Reranking can only re-order the candidate pool handed to it, so widening top-10 candidate coverage depends first on strong Dense/Hybrid retrieval.'
              : 'nDCG@10 blends both: catching high-grade evidence early while penalizing irrelevant top slots.'}
        </div>
      )}

      {hasPerQueryData && (
        <div className="bench-query-explorer">
          <div className="bench-query-head">
            <div>
              <div className="panel-label">
                <span>SLICE INSPECTOR</span> PER-QUERY SCORES ACROSS MODES
              </div>
              <p className="corpus-sub">
                Spot which queries fail in one strategy and jump straight back into Human Review to
                verify evidence.
              </p>
            </div>
            <div
              className="facet-pills"
              role="group"
              aria-label="Filter benchmark queries by review status"
            >
              {(
                [
                  { id: 'all', label: 'All queries' },
                  { id: 'reviewed_evidence', label: 'Reviewed evidence' },
                  { id: 'reviewed_no_relevant', label: 'No relevant' },
                ] as { id: QueryStatusFilter; label: string }[]
              ).map((filterOption) => (
                <button
                  key={filterOption.id}
                  type="button"
                  className={`facet-pill ${statusFilter === filterOption.id ? 'active' : ''}`}
                  aria-pressed={statusFilter === filterOption.id}
                  onClick={() => {
                    playClick()
                    setStatusFilter(filterOption.id)
                  }}
                >
                  {filterOption.label}
                </button>
              ))}
            </div>
          </div>

          <div className="bench-query-table-wrap">
            <table className="bench-query-table">
              <thead>
                <tr>
                  <th>Query</th>
                  {orderedRuns.map((run) => (
                    <th key={run.mode}>{MODE_META[run.mode]?.label ?? run.mode}</th>
                  ))}
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                {perQueryRows.map((row) => {
                  const rowScores = orderedRuns
                    .map((run) => row.byMode[run.mode]?.metrics?.[selectedMetric])
                    .filter((val): val is number => typeof val === 'number')
                  const rowBest = rowScores.length > 0 ? Math.max(...rowScores) : -1
                  const isActive = activeQueryId === row.queryId

                  return (
                    <tr className={isActive ? 'active-row' : ''} key={row.queryId}>
                      <td>
                        <div className="bench-query-cell">
                          <code>{row.queryId}</code>
                          <span>{row.question}</span>
                        </div>
                      </td>
                      {orderedRuns.map((run) => {
                        const qRun = row.byMode[run.mode]
                        const val = qRun?.metrics?.[selectedMetric] ?? null
                        const isRowWinner =
                          typeof val === 'number' && rowBest > 0 && Math.abs(val - rowBest) < 1e-6

                        return (
                          <td className={isRowWinner ? 'best-cell' : ''} key={run.mode}>
                            <div className="bench-cell-metric">
                              <b>{formatMetric(val)}</b>
                              {qRun?.latency_ms !== undefined && qRun.latency_ms !== null && (
                                <small>{formatLatency(qRun.latency_ms)}</small>
                              )}
                            </div>
                          </td>
                        )
                      })}
                      <td>
                        {onSelectQuery && (
                          <button
                            type="button"
                            className="secondary-button bench-inspect-btn"
                            onClick={() => {
                              playClick()
                              onSelectQuery(row.queryId)
                            }}
                          >
                            Inspect & grade ↑
                          </button>
                        )}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="benchmark-runs">
        {orderedRuns.map((run) => (
          <section className="benchmark-run" key={run.mode}>
            <div className="benchmark-run-top">
              <h3>{run.mode}</h3>
              {run.median_latency_ms !== undefined && run.median_latency_ms !== null && (
                <span className="bench-latency-pill">
                  {formatLatency(run.median_latency_ms)} med · p95{' '}
                  {formatLatency(run.p95_latency_ms)}
                </span>
              )}
            </div>
            <div className="metric-grid">
              {(['recall@5', 'recall@10', 'mrr', 'ndcg@10'] as MetricKey[]).map((metric) => (
                <div className="metric" key={metric}>
                  <small>{metric.toUpperCase()}</small>
                  <b>{formatMetric(run.metrics?.[metric] ?? null)}</b>
                </div>
              ))}
            </div>
            <small className="eligible-count">
              {run.metrics?.eligible_queries ?? 0} judged queries in metric denominator
              {typeof run.error_count === 'number' && run.error_count > 0
                ? ` · ${run.error_count} query errors`
                : ''}
            </small>
          </section>
        ))}
      </div>
    </div>
  )
}
