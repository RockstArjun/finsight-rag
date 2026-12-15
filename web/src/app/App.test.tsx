import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import App from './App'

vi.mock('../shared/api/client', () => ({
  getHealth: vi.fn().mockResolvedValue({
    status: 'ok',
    qdrant: 'connected',
    collection: 'demo',
    corpus_count: 12,
    bm25: 'loaded',
    snapshot_id: 'demo:1',
  }),
}))
vi.mock('../features/retrieval/RetrievalPage', () => ({
  RetrievalPage: () => <h1>Retrieval feature</h1>,
}))
vi.mock('../features/evaluation/EvaluationPage', () => ({
  EvaluationPage: () => <h1>Evaluation feature</h1>,
}))
vi.mock('../features/ai-gateway/AiGatewayPage', () => ({
  AiGatewayPage: () => <h1>Gateway feature</h1>,
}))

afterEach(cleanup)

describe('workbench shell', () => {
  it('switches between module workspaces and exposes service status', async () => {
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'Retrieval feature' })).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Retrieval services connected')
    fireEvent.click(screen.getByRole('button', { name: /evaluation review/i }))
    expect(screen.getByRole('heading', { name: 'Evaluation feature' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /ai research chat/i }))
    expect(screen.getByRole('heading', { name: 'Gateway feature' })).toBeInTheDocument()
  })
})
