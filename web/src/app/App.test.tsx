import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import App from './App'
import * as client from '../shared/api/client'
import * as authStorage from '../shared/api/authStorage'

vi.mock('../shared/api/client', () => ({
  getHealth: vi.fn().mockResolvedValue({
    status: 'ok',
    qdrant: 'connected',
    collection: 'demo',
    corpus_count: 12,
    bm25: 'loaded',
    snapshot_id: 'demo:1',
  }),
  getAuthMe: vi.fn(),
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
vi.mock('../features/admin/AdminPage', () => ({
  AdminPage: () => <h1>Admin feature</h1>,
}))
vi.mock('../features/observability/ObservabilityPage', () => ({
  ObservabilityPage: () => <h1>Observability feature</h1>,
}))

afterEach(() => {
  cleanup()
  authStorage.clearAuthSession()
})

describe('workbench shell', () => {
  it('switches between module workspaces and exposes service status', async () => {
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'Retrieval feature' })).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Retrieval services connected')
    fireEvent.click(screen.getByRole('button', { name: /evaluation review/i }))
    expect(screen.getByRole('heading', { name: 'Evaluation feature' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /ai research chat/i }))
    expect(screen.getByRole('heading', { name: 'Gateway feature' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /workspace admin/i }))
    expect(screen.getByRole('heading', { name: 'Admin feature' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /observability/i }))
    expect(screen.getByRole('heading', { name: 'Observability feature' })).toBeInTheDocument()
  })

  it('requires login when auth is enabled and restores authenticated workspace on token', async () => {
    vi.mocked(client.getHealth).mockResolvedValueOnce({
      status: 'ok',
      qdrant: 'connected',
      collection: 'demo',
      corpus_count: 12,
      bm25: 'loaded',
      snapshot_id: 'demo:1',
      auth_enabled: true,
      enterprise_store: 'postgres',
    })
    render(<App />)
    expect(await screen.findByText(/Sign in to your/i)).toBeInTheDocument()
    cleanup()

    authStorage.setAuthToken('jwt-123')
    vi.mocked(client.getHealth).mockResolvedValueOnce({
      status: 'ok',
      qdrant: 'connected',
      collection: 'demo',
      corpus_count: 12,
      bm25: 'loaded',
      snapshot_id: 'demo:1',
      auth_enabled: true,
      enterprise_store: 'postgres',
    })
    vi.mocked(client.getAuthMe).mockResolvedValueOnce({
      principal: {
        org_id: 'org-1',
        org_slug: 'acme',
        org_name: 'Acme Capital',
        role: 'admin',
        auth_type: 'jwt',
        user_id: 'u-1',
        email: 'admin@acme.com',
      },
    })
    render(<App />)
    expect(await screen.findByText('Acme Capital')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /learn mode/i }))
    expect(screen.getByRole('button', { name: /learn mode: off/i })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /sound: on/i }))
    expect(screen.getByRole('button', { name: /sound: off/i })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'LinkedIn' })).toHaveAttribute(
      'href',
      'https://www.linkedin.com/in/rockstarjun/',
    )
    fireEvent.click(screen.getByRole('button', { name: /sign out/i }))
    expect(await screen.findByText(/Sign in to your/i)).toBeInTheDocument()
  })
})
