import type { Filters, RetrievalMode } from '../../shared/api/types'

export type RetrievalLesson = {
  id: string
  title: string
  concept: string
  takeaway: string
  viewMode: 'single' | 'compare'
  mode: RetrievalMode
  compareA: RetrievalMode
  compareB: RetrievalMode
  query: string
  filters: Filters
  expandContext: boolean
}

export const RETRIEVAL_LESSONS: RetrievalLesson[] = [
  {
    id: 'rerank-lift',
    title: 'Reranker Lift (No Rerank vs Cross-Encoder)',
    concept: 'Cross-Encoder Reranking',
    takeaway:
      'Compare fast RRF Hybrid retrieval against BAAI/bge-reranker-v2-m3 to watch the cross-encoder promote exact answer passages at higher compute latency.',
    viewMode: 'compare',
    mode: 'reranked',
    compareA: 'hybrid',
    compareB: 'reranked',
    query: 'Compare Apple and Microsoft revenue in fiscal year 2024',
    filters: {},
    expandContext: false,
  },
  {
    id: 'semantic-vs-keyword',
    title: 'Dense Semantic vs BM25 Keyword',
    concept: 'Dual Index · Dense vs Lexical',
    takeaway:
      'See where Dense embeddings capture paraphrased business concepts while BM25 matches exact GAAP terminology and numbers.',
    viewMode: 'compare',
    mode: 'hybrid',
    compareA: 'dense',
    compareB: 'sparse',
    query: 'What macroeconomic headwinds or FX pressure affected services profitability?',
    filters: {},
    expandContext: false,
  },
  {
    id: 'hybrid-context',
    title: 'Hybrid RRF + Parent Context',
    concept: 'RRF Fusion & Context Window',
    takeaway:
      'Hybrid RRF combines Dense + BM25 rankings (`1 / (60 + rank)`), and context expansion attaches adjacent sibling chunks.',
    viewMode: 'single',
    mode: 'hybrid',
    compareA: 'dense',
    compareB: 'hybrid',
    query: 'How did Apple Services gross margin perform in fiscal year 2024?',
    filters: { ticker: 'AAPL', doc_type: '10-K' },
    expandContext: true,
  },
  {
    id: 'metadata-filtering',
    title: 'Metadata Pushdown (Prevent Leakage)',
    concept: 'Metadata Filter Pushdown',
    takeaway:
      'Push ticker and filing-form constraints down into both Qdrant and BM25 before fusion so another company never dilutes Top-K.',
    viewMode: 'single',
    mode: 'hybrid',
    compareA: 'hybrid',
    compareB: 'reranked',
    query: 'Cloud infrastructure capital expenditures and AI capacity investments',
    filters: { ticker: 'MSFT', doc_type: '10-K', fiscal_year: 2024 },
    expandContext: false,
  },
]
