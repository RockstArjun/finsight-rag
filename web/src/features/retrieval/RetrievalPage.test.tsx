import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { RetrievalPage } from './RetrievalPage'

const api = vi.hoisted(() => ({
  search: vi.fn(),
  getCorpusOverview: vi.fn(),
}))
vi.mock('../../shared/api/client', () => ({
  search: api.search,
  getCorpusOverview: api.getCorpusOverview,
}))

const health = {
  status: 'ok',
  qdrant: 'connected',
  collection: 'fixture',
  corpus_count: 4,
  bm25: 'loaded',
  snapshot_id: 'fixture:1',
}
const response = {
  status: 'ok',
  query: 'revenue',
  mode: 'hybrid',
  filters: {},
  timings_ms: { retrieval: 7 },
  snapshot_id: 'fixture:1',
  results: [
    {
      chunk_id: 'e1',
      text: 'Revenue grew 8%.',
      metadata: { ticker: 'ACME', doc_type: '10-K', fiscal_year: 2025 },
      dense_rank: 1,
      fused_score: 0.03,
    },
    {
      chunk_id: 'e2',
      text: 'Services operating margin expanded.',
      metadata: { ticker: 'ACME', doc_type: '10-K', fiscal_year: 2025 },
      dense_rank: 2,
      fused_score: 0.02,
    },
  ],
}

beforeEach(() => {
  api.search.mockReset()
  api.search.mockResolvedValue(response)
  api.getCorpusOverview.mockReset()
  api.getCorpusOverview.mockResolvedValue({
    status: 'ok',
    snapshot_id: 'snap:ok',
    total_chunks: 12,
    tickers: [
      { value: 'AAPL', count: 8 },
      { value: 'MSFT', count: 4 },
    ],
    doc_types: [{ value: '10-K', count: 12 }],
    chunk_types: [
      { value: 'prose', count: 9 },
      { value: 'table', count: 3 },
    ],
    sample_chunks: [
      {
        chunk_id: 'sample-1',
        text_preview: 'Apple Services gross margin reached a record percentage.',
        token_estimate: 14,
        chunk_type: 'prose',
        metadata: { ticker: 'AAPL', doc_type: '10-K', fiscal_year: 2024, section: 'MD&A' },
      },
    ],
  })
})
afterEach(cleanup)

describe('retrieval page', () => {
  it('submits a query and renders evidence provenance', async () => {
    render(<RetrievalPage health={health} />)
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(await screen.findByText('Revenue grew 8%.')).toBeInTheDocument()
    expect(screen.getAllByText('ACME').length).toBeGreaterThanOrEqual(1)
    expect(screen.getAllByText(/fixture:1/)).toHaveLength(2)
  })

  it('shows a useful no-results state', async () => {
    api.search.mockResolvedValue({ ...response, status: 'empty', results: [] })
    render(<RetrievalPage health={health} />)
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(await screen.findByText(/no evidence matched/i)).toBeInTheDocument()
  })

  it('shows loading, offers BM25 fallback on error, and avoids internal module numbering', async () => {
    api.search.mockRejectedValueOnce(new Error('Ollama offline'))
    render(<RetrievalPage health={health} />)
    expect(screen.queryByText(/MODULE 0/i)).not.toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Ollama offline')
    expect(screen.queryByText('Revenue grew 8%.')).not.toBeInTheDocument()

    // One-click offline BM25 fallback retries with 'sparse' mode
    fireEvent.click(screen.getByRole('button', { name: /switch to bm25/i }))
    expect(await screen.findByText('Revenue grew 8%.')).toBeInTheDocument()
    expect(api.search).toHaveBeenLastCalledWith(
      expect.any(String),
      'sparse',
      expect.any(Object),
      8,
      false,
    )
  })

  it('runs Compare A vs B with rank-shift badges, pipeline inspection, and corpus explorer', async () => {
    api.search.mockResolvedValueOnce(response).mockResolvedValueOnce({
      ...response,
      mode: 'reranked',
      timings_ms: { retrieval: 42 },
      results: [
        {
          chunk_id: 'e2',
          text: 'Services operating margin expanded.',
          metadata: { ticker: 'ACME', doc_type: '10-K', fiscal_year: 2025 },
          rerank_score: 0.94,
        },
        {
          chunk_id: 'e3',
          text: 'New cross-encoder surfaced footnote.',
          metadata: { ticker: 'ACME', doc_type: '10-K', fiscal_year: 2025 },
          rerank_score: 0.81,
        },
      ],
    })

    render(<RetrievalPage health={health} />)

    // Inspect interactive pipeline stage explanation
    fireEvent.click(screen.getByRole('tab', { name: /Cross-Encoder Reranker/i }))
    expect(screen.getByText(/Stage 04: Cross-Encoder Reranker/i)).toBeInTheDocument()

    // Expand Corpus Explorer & inspect chunks
    fireEvent.click(screen.getByRole('button', { name: /browse indexed documents/i }))
    expect(
      await screen.findByText(/Apple Services gross margin reached a record percentage/i),
    ).toBeInTheDocument()

    // Apply lesson and execute Compare A vs B
    fireEvent.click(screen.getByRole('button', { name: /Reranker Lift/i }))
    fireEvent.click(screen.getByRole('button', { name: /Compare A vs B$/i }))

    expect(await screen.findByText(/New cross-encoder surfaced footnote/i)).toBeInTheDocument()
    expect(screen.getByText('↑ +1')).toBeInTheDocument()
    expect(screen.getByText('★ NEW')).toBeInTheDocument()
    expect(screen.getByText('Changed by B')).toBeInTheDocument()
  })
})
