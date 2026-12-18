import { motion } from 'framer-motion'
import type { Evidence, RetrievalMode, SearchResponse } from '../../../shared/api/types'

const MODE_LABELS: Record<RetrievalMode, string> = {
  dense: 'Dense (Semantic)',
  sparse: 'BM25 (Lexical)',
  hybrid: 'Hybrid (No Rerank)',
  reranked: 'Reranked (Hybrid + Cross-Encoder)',
}

const MODES: { id: RetrievalMode; label: string }[] = [
  { id: 'hybrid', label: 'Hybrid (No Rerank)' },
  { id: 'reranked', label: 'Reranked (+ Cross-Encoder)' },
  { id: 'dense', label: 'Dense (bge-m3)' },
  { id: 'sparse', label: 'BM25 (Keywords)' },
]

function formatScore(item: Evidence): string {
  if (item.rerank_score != null) return `rerank ${item.rerank_score.toFixed(3)}`
  if (item.fused_score != null) return `RRF ${item.fused_score.toFixed(3)}`
  return `score ${(item.score ?? 0).toFixed(3)}`
}

export function CompareControls({
  compareA,
  compareB,
  onChangeA,
  onChangeB,
}: {
  compareA: RetrievalMode
  compareB: RetrievalMode
  onChangeA: (mode: RetrievalMode) => void
  onChangeB: (mode: RetrievalMode) => void
}) {
  return (
    <section className="compare-controls" aria-label="Compare strategy configuration">
      <div className="compare-controls-head">
        <span className="panel-label">
          <span>02</span> STRATEGY A VS STRATEGY B (SIDE-BY-SIDE LAB)
        </span>
        <div className="compare-quick-pairs">
          <button
            type="button"
            className={`facet-pill ${compareA === 'hybrid' && compareB === 'reranked' ? 'active' : ''}`}
            onClick={() => {
              onChangeA('hybrid')
              onChangeB('reranked')
            }}
          >
            Hybrid vs Reranked
          </button>
          <button
            type="button"
            className={`facet-pill ${compareA === 'dense' && compareB === 'sparse' ? 'active' : ''}`}
            onClick={() => {
              onChangeA('dense')
              onChangeB('sparse')
            }}
          >
            Dense vs BM25
          </button>
        </div>
      </div>
      <div className="compare-select-grid">
        <label className="compare-select-box">
          <span>BASELINE (STRATEGY A)</span>
          <select
            aria-label="Strategy A"
            value={compareA}
            onChange={(event) => onChangeA(event.target.value as RetrievalMode)}
          >
            {MODES.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
        <div className="compare-vs-badge" aria-hidden="true">
          VS
        </div>
        <label className="compare-select-box">
          <span>CHALLENGER (STRATEGY B)</span>
          <select
            aria-label="Strategy B"
            value={compareB}
            onChange={(event) => onChangeB(event.target.value as RetrievalMode)}
          >
            {MODES.map((m) => (
              <option key={m.id} value={m.id}>
                {m.label}
              </option>
            ))}
          </select>
        </label>
      </div>
    </section>
  )
}

export function CompareView({
  modeA,
  modeB,
  resultA,
  resultB,
  errorA,
  errorB,
}: {
  modeA: RetrievalMode
  modeB: RetrievalMode
  resultA: SearchResponse | null
  resultB: SearchResponse | null
  errorA: string
  errorB: string
}) {
  if (!resultA && !resultB && !errorA && !errorB) {
    return (
      <div className="empty-state">
        Run a query above to compare {MODE_LABELS[modeA]} against {MODE_LABELS[modeB]} side by side.
      </div>
    )
  }

  const listA = resultA?.results ?? []
  const listB = resultB?.results ?? []
  const rankInA = new Map<string, number>()
  listA.forEach((item, idx) => rankInA.set(item.chunk_id, idx))
  const idsInB = new Set(listB.map((item) => item.chunk_id))
  const overlapCount = listB.filter((item) => rankInA.has(item.chunk_id)).length

  const msA = resultA?.timings_ms?.retrieval ?? 0
  const msB = resultB?.timings_ms?.retrieval ?? 0
  const deltaMs = msB - msA
  const topOneChanged =
    listA.length > 0 && listB.length > 0 && listA[0].chunk_id !== listB[0].chunk_id

  return (
    <div className="compare-results-wrap">
      {resultA && resultB && (
        <div className="compare-metrics-strip" role="status">
          <div className="compare-stat">
            <small>TOP-K OVERLAP</small>
            <b>
              {overlapCount} / {Math.max(listA.length, listB.length, 1)} shared
            </b>
          </div>
          <div className="compare-stat">
            <small>NEW IN STRATEGY B</small>
            <b>{listB.length - overlapCount} promoted</b>
          </div>
          <div className="compare-stat">
            <small>LATENCY DELTA (B − A)</small>
            <b>{deltaMs >= 0 ? `+${deltaMs.toFixed(1)}` : deltaMs.toFixed(1)} ms</b>
          </div>
          <div className="compare-stat">
            <small>TOP-1 RANKING</small>
            <b>{topOneChanged ? 'Changed by B' : 'Same #1 passage'}</b>
          </div>
        </div>
      )}

      <div className="compare-columns">
        <div className="compare-column" aria-label={`Strategy A results (${MODE_LABELS[modeA]})`}>
          <div className="compare-col-head">
            <div>
              <span className="eyebrow">STRATEGY A</span>
              <h3>{MODE_LABELS[modeA]}</h3>
            </div>
            {resultA && <span className="timing">{msA} ms</span>}
          </div>
          {errorA ? (
            <div className="notice error" role="alert">
              <b>Strategy A failed</b>
              <span>{errorA}</span>
            </div>
          ) : listA.length === 0 ? (
            <div className="empty-state">No evidence returned for Strategy A.</div>
          ) : (
            <div className="compare-card-list">
              {listA.map((item, idx) => {
                const keptInB = idsInB.has(item.chunk_id)
                return (
                  <motion.article
                    key={item.chunk_id}
                    className="compare-card"
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.16, delay: Math.min(idx * 0.035, 0.22) }}
                  >
                    <div className="compare-card-head">
                      <span className="rank">#{idx + 1}</span>
                      <b>{String(item.metadata.ticker ?? 'Filing')}</b>
                      <span>{String(item.metadata.doc_type ?? '')}</span>
                      <span className={`shift-badge ${keptInB ? 'same' : 'dropped'}`}>
                        {keptInB ? '✓ In B' : '✕ Dropped in B'}
                      </span>
                    </div>
                    <p>{item.text}</p>
                    <div className="compare-card-foot">
                      <code>{item.chunk_id.slice(0, 14)}</code>
                      <span className="score">{formatScore(item)}</span>
                    </div>
                  </motion.article>
                )
              })}
            </div>
          )}
        </div>

        <div className="compare-column" aria-label={`Strategy B results (${MODE_LABELS[modeB]})`}>
          <div className="compare-col-head">
            <div>
              <span className="eyebrow">STRATEGY B</span>
              <h3>{MODE_LABELS[modeB]}</h3>
            </div>
            {resultB && <span className="timing">{msB} ms</span>}
          </div>
          {errorB ? (
            <div className="notice error" role="alert">
              <b>Strategy B failed</b>
              <span>{errorB}</span>
            </div>
          ) : listB.length === 0 ? (
            <div className="empty-state">No evidence returned for Strategy B.</div>
          ) : (
            <div className="compare-card-list">
              {listB.map((item, idx) => {
                const prevIdx = rankInA.get(item.chunk_id)
                let shiftLabel = '★ NEW'
                let shiftClass = 'new'
                if (prevIdx !== undefined) {
                  const delta = prevIdx - idx
                  if (delta > 0) {
                    shiftLabel = `↑ +${delta}`
                    shiftClass = 'up'
                  } else if (delta < 0) {
                    shiftLabel = `↓ ${delta}`
                    shiftClass = 'down'
                  } else {
                    shiftLabel = `= #${idx + 1}`
                    shiftClass = 'same'
                  }
                }
                return (
                  <motion.article
                    key={item.chunk_id}
                    className="compare-card"
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.16, delay: Math.min(idx * 0.035, 0.22) }}
                  >
                    <div className="compare-card-head">
                      <span className="rank">#{idx + 1}</span>
                      <b>{String(item.metadata.ticker ?? 'Filing')}</b>
                      <span>{String(item.metadata.doc_type ?? '')}</span>
                      <motion.span
                        className={`shift-badge ${shiftClass}`}
                        initial={{ scale: 0.85 }}
                        animate={{ scale: 1 }}
                        transition={{ duration: 0.18 }}
                      >
                        {shiftLabel}
                      </motion.span>
                    </div>
                    <p>{item.text}</p>
                    <div className="compare-card-foot">
                      <code>{item.chunk_id.slice(0, 14)}</code>
                      <span className="score">{formatScore(item)}</span>
                    </div>
                  </motion.article>
                )
              })}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
