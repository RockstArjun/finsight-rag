import { motion } from 'framer-motion'
import { useState } from 'react'
import type { RetrievalMode } from '../../../shared/api/types'
import { useLearnMode } from '../../../shared/learn/useLearnMode'
import { useSound } from '../../../shared/sound/useSound'

type PipelineStage = {
  id: string
  step: string
  title: string
  subtitle: string
  activeFor: (mode: RetrievalMode, expandContext: boolean, compareMode: boolean) => boolean
  explanation: string
  detail: string
  filePath: string
}

const STAGES: PipelineStage[] = [
  {
    id: 'filters',
    step: '01',
    title: 'Query & Metadata Filter',
    subtitle: 'Entity + tenant pushdown',
    activeFor: () => true,
    explanation:
      'Strips reserved tenant fields and enforces metadata filters (ticker, 10-K/10-Q form, fiscal year, org visibility) identically on both Qdrant and BM25.',
    detail: 'visibility_matches(meta, org_id) & strip_reserved_filters(filters)',
    filePath: 'src/finsight/retrieval/filters.py',
  },
  {
    id: 'dense',
    step: '02a',
    title: 'Dense Vector Search',
    subtitle: 'bge-m3 semantic similarity',
    activeFor: (mode, _exp, cmp) => cmp || mode !== 'sparse',
    explanation:
      'Embeds the query into a 1024-dimensional dense vector using bge-m3 and retrieves cosine-nearest passages from Qdrant.',
    detail: 'Qdrant cosine top candidate_k=max(24, top_k * 3)',
    filePath: 'src/finsight/indexing/vectorstore.py',
  },
  {
    id: 'sparse',
    step: '02b',
    title: 'Sparse BM25 Search',
    subtitle: 'Exact lexical tokens',
    activeFor: (mode, _exp, cmp) => cmp || mode !== 'dense',
    explanation:
      'Scores exact keywords, GAAP labels, and ticker symbols over an aligned, zero-pickle JSON BM25Okapi index.',
    detail: 'BM25Okapi tokenized JSON snapshot (11,712 aligned chunks)',
    filePath: 'src/finsight/indexing/bm25_index.py',
  },
  {
    id: 'rrf',
    step: '03',
    title: 'Reciprocal Rank Fusion',
    subtitle: 'Rank-based blending',
    activeFor: (mode, _exp, cmp) => cmp || mode === 'hybrid' || mode === 'reranked',
    explanation:
      'Combines Dense and BM25 lists without relying on incomparable raw scores by summing inverse rank weights across both indexes.',
    detail: 'score(d) = Σ 1 / (60 + rank_i(d))',
    filePath: 'src/finsight/retrieval/hybrid_retriever.py',
  },
  {
    id: 'rerank',
    step: '04',
    title: 'Cross-Encoder Reranker',
    subtitle: 'Joint query-chunk scoring',
    activeFor: (mode, _exp, cmp) => cmp || mode === 'reranked',
    explanation:
      'Feeds (query, chunk_text) pairs jointly into BAAI/bge-reranker-v2-m3 to re-order top candidates with fine-grained precision.',
    detail: 'Skipped when mode != "reranked" to keep latency ~30-130 ms',
    filePath: 'src/finsight/retrieval/reranker.py',
  },
  {
    id: 'context',
    step: '05',
    title: 'Parent Context Expansion',
    subtitle: 'Adjacent filing chunks',
    activeFor: (_mode, expandContext) => expandContext,
    explanation:
      'Optionally fetches neighboring chunks sharing the same parent_id so footnotes, units, and surrounding table paragraphs are preserved.',
    detail: 'Expands [chunk_index - 1, chunk_index + 1] when toggled ON',
    filePath: 'src/finsight/retrieval/hybrid_retriever.py',
  },
]

const GITHUB_BASE = 'https://github.com/RockstArjun/finsight-rag/blob/main/'

export function RetrievalPipelineDiagram({
  mode,
  expandContext,
  compareMode,
}: {
  mode: RetrievalMode
  expandContext: boolean
  compareMode: boolean
}) {
  const { learnMode } = useLearnMode()
  const { playClick } = useSound()
  const [selectedId, setSelectedId] = useState<string>('rrf')

  if (!learnMode) return null

  const activeStage = STAGES.find((s) => s.id === selectedId) ?? STAGES[3]

  return (
    <motion.section
      className="pipeline-panel"
      aria-label="Interactive retrieval pipeline diagram"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
    >
      <div className="pipeline-head">
        <span className="panel-label">
          <span>FLOW</span> LIVE RETRIEVAL PIPELINE (CLICK ANY STAGE TO INSPECT)
        </span>
        <span className="pipeline-mode-note">
          {compareMode
            ? 'Compare mode runs two branches side-by-side'
            : `Highlighted stages for "${mode}"${expandContext ? ' + context expansion' : ''}`}
        </span>
      </div>
      <div className="pipeline-track" role="tablist" aria-label="Retrieval pipeline stages">
        {STAGES.map((stage) => {
          const isActive = stage.activeFor(mode, expandContext, compareMode)
          const isSelected = stage.id === activeStage.id
          return (
            <motion.button
              key={stage.id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              whileTap={{ scale: 0.98 }}
              whileHover={{ y: -2 }}
              className={`pipeline-node ${isActive ? 'active' : 'inactive'} ${isSelected ? 'selected' : ''}`}
              onClick={() => {
                playClick()
                setSelectedId(stage.id)
              }}
            >
              <div className="pipeline-node-top">
                <span className="pipeline-step">{stage.step}</span>
                <span className="pipeline-state">{isActive ? 'ACTIVE' : 'BYPASSED'}</span>
              </div>
              <b>{stage.title}</b>
              <small>{stage.subtitle}</small>
            </motion.button>
          )
        })}
      </div>
      <motion.div
        key={activeStage.id}
        className="pipeline-detail"
        role="tabpanel"
        initial={{ opacity: 0, y: 4 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.14 }}
      >
        <div>
          <b>
            Stage {activeStage.step}: {activeStage.title}
          </b>
          <p>{activeStage.explanation}</p>
        </div>
        <div className="pipeline-detail-meta">
          <code>{activeStage.detail}</code>
          <a
            href={`${GITHUB_BASE}${activeStage.filePath}`}
            target="_blank"
            rel="noreferrer"
            className="learn-code-link"
          >
            {activeStage.filePath} ↗
          </a>
        </div>
      </motion.div>
    </motion.section>
  )
}
