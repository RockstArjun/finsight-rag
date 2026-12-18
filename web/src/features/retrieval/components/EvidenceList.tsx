import { motion } from 'framer-motion'
import type { Evidence } from '../../../shared/api/types'

export function EvidenceList({
  evidence,
  highlightedChunkId,
}: {
  evidence: Evidence[]
  highlightedChunkId?: string | null
}) {
  if (!evidence.length)
    return (
      <div className="empty-state" role="status">
        No evidence matched this query and filter set. Try removing a constraint.
      </div>
    )
  return (
    <div className="evidence-list">
      {evidence.map((item, index) => {
        const metadata = item.metadata
        const highlighted = highlightedChunkId === item.chunk_id
        return (
          <motion.article
            id={`evidence-${item.chunk_id}`}
            className={`evidence-card ${highlighted ? 'highlighted' : ''}`}
            key={item.chunk_id}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.16, delay: Math.min(index * 0.03, 0.22) }}
          >
            <div className="rank">{String(index + 1).padStart(2, '0')}</div>
            <div className="evidence-body">
              <div className="evidence-meta">
                <b>{String(metadata.ticker ?? 'Unknown issuer')}</b>
                <span>{String(metadata.doc_type ?? 'Filing')}</span>
                <span>{String(metadata.fiscal_year ?? 'Year n/a')}</span>
                <span>{String(metadata.section ?? 'Section not identified')}</span>
              </div>
              <p>{item.text}</p>
              <div className="evidence-foot">
                <span>
                  Source ·{' '}
                  {String(metadata.source_file ?? metadata.accession_number ?? 'Filing record')}
                </span>
                <span className="score">
                  {item.rerank_score != null
                    ? `rerank ${item.rerank_score.toFixed(3)}`
                    : item.fused_score != null
                      ? `RRF ${item.fused_score.toFixed(3)}`
                      : `score ${(item.score ?? 0).toFixed(3)}`}
                </span>
              </div>
              {item.context_chunks?.length ? (
                <details className="context-details">
                  <summary>{item.context_chunks.length} adjacent context passage(s)</summary>
                  {item.context_chunks.map((context) => (
                    <p key={context.chunk_id}>{context.text}</p>
                  ))}
                </details>
              ) : null}
            </div>
            <div className="ranks">
              {item.dense_rank && <span>DENSE #{item.dense_rank}</span>}
              {item.sparse_rank && <span>BM25 #{item.sparse_rank}</span>}
            </div>
          </motion.article>
        )
      })}
    </div>
  )
}
