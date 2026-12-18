import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { AiGatewayPage } from './AiGatewayPage'

const api = vi.hoisted(() => ({ getGatewayCatalog: vi.fn(), streamResearchChat: vi.fn() }))
vi.mock('../../shared/api/client', () => api)

const catalog = {
  default_provider: 'ollama',
  fallback_provider: null,
  providers: [
    {
      provider_id: 'ollama',
      label: 'Ollama',
      configured_model: 'qwen:latest',
      models: ['qwen:latest'],
      enabled: true,
      ready: true,
      status: 'Connected · 1 chat model available.',
      credential_env: null,
    },
  ],
}
beforeEach(() => {
  api.getGatewayCatalog.mockResolvedValue(catalog)
  api.streamResearchChat.mockImplementation(async (_body, onEvent) => {
    onEvent({
      type: 'retrieval',
      snapshot_id: 'demo:1',
      mode: 'hybrid',
      evidence: [{ chunk_id: 'e1', text: 'Sales were 42.', metadata: { ticker: 'ACME' } }],
      timings_ms: { retrieval: 12 },
    })
    onEvent({ type: 'text', text: 'Sales were 42 [ID e1].' })
    onEvent({
      type: 'complete',
      provider_id: 'ollama',
      model_id: 'qwen:latest',
      usage: {
        input_tokens: null,
        output_tokens: null,
        total_tokens: null,
        provenance: 'unavailable',
      },
      cost: { amount: null, currency: null, price_table_version: null, provenance: 'unavailable' },
      attempts: [],
    })
  })
})
afterEach(cleanup)

describe('AI gateway page', () => {
  it('streams a grounded answer and shows evidence and unknown usage honestly', async () => {
    render(<AiGatewayPage />)
    fireEvent.click(await screen.findByRole('button', { name: /retrieve and answer/i }))
    expect(await screen.findByText('Sales were 42 [ID e1].')).toBeInTheDocument()
    expect(screen.getByText('Sales were 42.')).toBeInTheDocument()
    expect(screen.getByText(/TOKEN USAGE \(unavailable\)/)).toBeInTheDocument()
    expect(screen.getByText('Unavailable')).toBeInTheDocument()
  })

  it('disables a provider that is not connected and reports streaming errors', async () => {
    api.getGatewayCatalog.mockResolvedValue({
      ...catalog,
      providers: [{ ...catalog.providers[0], ready: false, status: 'Ollama is not reachable.' }],
    })
    render(<AiGatewayPage />)
    expect(await screen.findByRole('button', { name: /retrieve and answer/i })).toBeDisabled()
    expect(screen.getByRole('status')).toHaveTextContent('Ollama is not reachable.')
  })

  it('supports cancelling a running stream', async () => {
    api.streamResearchChat.mockImplementation(
      (_body, _onEvent, signal) =>
        new Promise<never>((_resolve, reject) => {
          signal.addEventListener(
            'abort',
            () => {
              const error = new Error('Aborted')
              error.name = 'AbortError'
              reject(error)
            },
            { once: true },
          )
        }),
    )
    render(<AiGatewayPage />)
    fireEvent.click(await screen.findByRole('button', { name: /retrieve and answer/i }))
    fireEvent.click(await screen.findByRole('button', { name: /stop response/i }))
    await waitFor(() =>
      expect(screen.getByRole('button', { name: /retrieve and answer/i })).toBeEnabled(),
    )
  })

  it('simulates double-billing timeout guards, compares token costs, and loads offline demo streams', async () => {
    render(<AiGatewayPage />)
    expect(await screen.findByRole('button', { name: /retrieve and answer/i })).toBeInTheDocument()

    // Switch to double-billing guard scenario inside Gateway Lab Sandbox
    fireEvent.click(screen.getByRole('button', { name: 'Timeout (Double-Billing Guard)' }))
    expect(screen.getByText(/Billing Safety Lock/)).toBeInTheDocument()
    expect(screen.getByText('timeout · 30000 ms')).toBeInTheDocument()

    // Toggle Token & Cost Estimator tab
    fireEvent.click(screen.getByRole('tab', { name: 'Token & Cost Estimator' }))
    expect(screen.getByText('$0.00000 / query')).toBeInTheDocument()
    expect(screen.getByText(/reference-rates-2026-12-13-v1/)).toBeInTheDocument()

    // Load offline demo stream without needing Ollama or cloud API keys
    fireEvent.click(screen.getByRole('button', { name: 'Load offline demo stream' }))
    expect(
      await screen.findByText(/SSE Wire Frame Timeline \(4 captured events\)/),
    ).toBeInTheDocument()
    expect(screen.getByText(/CITATION AUDIT \(2 \/ 2 verified/)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: '✓ aapl-10k-2024-c0182' }))
    expect(screen.getByText(/Services net sales reached \$96,169 million/)).toBeInTheDocument()
    expect(screen.queryByText(/Module \d|Phase \d/i)).not.toBeInTheDocument()
  })
})
