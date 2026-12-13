import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import App from './App'

const fetchMock = vi.fn()
beforeEach(() => {
  fetchMock.mockReset()
  vi.stubGlobal('fetch', fetchMock)
  fetchMock.mockImplementation(async (url: string) => ({ ok: true, json: async () => url.includes('/health')
    ? { status: 'ok', qdrant: 'connected', collection: 'demo', corpus_count: 120, bm25: 'loaded', snapshot_id: 'demo:abc' }
    : { dataset_version: 'seed-v1', query_count: 13, judged_query_count: 0, evidence_judgment_count: 0, quality_metrics_available: false, message: 'Evidence metrics unavailable.' } }))
})
afterEach(cleanup)
describe('retrieval lab', () => {
  it('shows service and evaluation coverage', async () => {
    render(<App />)
    expect(await screen.findByText('Services connected')).toBeInTheDocument()
    expect(await screen.findByText('NOT YET JUDGED')).toBeInTheDocument()
    expect(screen.getByText('120')).toBeInTheDocument()
  })
  it('submits a search and renders source evidence', async () => {
    fetchMock.mockImplementation(async (url: string) => ({ ok: true, json: async () => url.includes('/health')
      ? { status: 'ok', qdrant: 'connected', collection: 'demo', corpus_count: 1, bm25: 'loaded', snapshot_id: 'demo:abc' }
      : url.includes('/evaluation') ? { dataset_version: 'seed-v1', query_count: 1, judged_query_count: 0, evidence_judgment_count: 0, quality_metrics_available: false, message: 'Not judged.' }
      : { status: 'ok', query: 'test', mode: 'hybrid', filters: {}, timings_ms: { retrieval: 12 }, results: [{ chunk_id: 'c1', text: 'Revenue grew 8% during the fiscal year.', metadata: { ticker: 'ACME', doc_type: '10-K', fiscal_year: 2024, section: 'Item 7' }, fused_score: 0.03, dense_rank: 1, sparse_rank: 2 }] } }))
    render(<App />)
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(await screen.findByText(/Revenue grew 8%/)).toBeInTheDocument()
    expect(screen.getByText('ACME')).toBeInTheDocument()
    expect(screen.getByText(/DENSE #1/)).toBeInTheDocument()
  })
  it('surfaces API failures without fake results', async () => {
    fetchMock.mockRejectedValue(new Error('Qdrant offline'))
    render(<App />)
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    await waitFor(() => expect(screen.getByText('Qdrant offline')).toBeInTheDocument())
  })
})
