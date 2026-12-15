import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { RetrievalPage } from './RetrievalPage'

const api = vi.hoisted(() => ({ search: vi.fn() }))
vi.mock('../../shared/api/client', () => ({ search: api.search }))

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
  ],
}

beforeEach(() => api.search.mockResolvedValue(response))
afterEach(cleanup)

describe('retrieval page', () => {
  it('submits a query and renders evidence provenance', async () => {
    render(<RetrievalPage health={health} />)
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(await screen.findByText('Revenue grew 8%.')).toBeInTheDocument()
    expect(screen.getByText('ACME')).toBeInTheDocument()
    expect(screen.getAllByText(/fixture:1/)).toHaveLength(2)
  })

  it('shows a useful no-results state', async () => {
    api.search.mockResolvedValue({ ...response, status: 'empty', results: [] })
    render(<RetrievalPage health={health} />)
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(await screen.findByText(/no evidence matched/i)).toBeInTheDocument()
  })

  it('shows loading and service errors without fabricated evidence', async () => {
    api.search.mockRejectedValueOnce(new Error('Ollama offline'))
    render(<RetrievalPage health={health} />)
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Ollama offline')
    expect(screen.queryByText('Revenue grew 8%.')).not.toBeInTheDocument()
  })
})
