import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { AgentRuntimePage } from './AgentRuntimePage'

const api = vi.hoisted(() => ({
  createAgentRun: vi.fn(),
  getAgentRun: vi.fn(),
  cancelAgentRun: vi.fn(),
  getGatewayCatalog: vi.fn(),
}))
vi.mock('../../shared/api/client', () => api)
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
})

const completed = {
  run_id: 'run-1',
  workflow: 'research',
  query: 'Revenue?',
  status: 'completed',
  trace: [{ sequence: 1, phase: 'completed', detail: 'Done with evidence.' }],
  evidence: [{ chunk_id: 'e-1', text: 'Revenue grew.', metadata: { ticker: 'AAA' } }],
  calculations: [],
  answer: 'Revenue grew. [1] AAA',
  created_at: 1,
  updated_at: 2,
}

describe('AgentRuntimePage', () => {
  it('submits a research run and shows trace and cited evidence', async () => {
    api.getGatewayCatalog.mockResolvedValue({ providers: [{ ready: true }] })
    api.createAgentRun.mockResolvedValue(completed)
    render(<AgentRuntimePage />)
    fireEvent.change(screen.getByRole('textbox', { name: 'Research question' }), {
      target: { value: 'Revenue?' },
    })
    fireEvent.click(screen.getByRole('button', { name: /start research run/i }))
    expect(await screen.findByText(/Run run-1/)).toBeInTheDocument()
    expect(screen.getByText('Revenue grew. [1] AAA')).toBeInTheDocument()
    expect(screen.getByText('Evidence ID · e-1')).toBeInTheDocument()
    expect(api.createAgentRun).toHaveBeenCalledWith(
      expect.objectContaining({ workflow: 'research', query: 'Revenue?' }),
      expect.any(String),
    )
  })

  it('adds comparison scopes and displays run errors', async () => {
    api.getGatewayCatalog.mockResolvedValue({ providers: [] })
    api.createAgentRun.mockResolvedValue({
      ...completed,
      status: 'failed',
      answer: '',
      error: 'agent failed',
      trace: [],
    })
    render(<AgentRuntimePage />)
    fireEvent.change(screen.getByRole('combobox', { name: 'Agent workflow' }), {
      target: { value: 'comparison' },
    })
    fireEvent.click(screen.getByRole('button', { name: /start research run/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('agent failed')
    expect(api.createAgentRun).toHaveBeenCalledWith(
      expect.objectContaining({
        workflow: 'comparison',
        scopes: [{ ticker: 'AAPL' }, { ticker: 'MSFT' }],
      }),
      expect.any(String),
    )
  })

  it('submits a deterministic calculation and renders the result', async () => {
    api.getGatewayCatalog.mockResolvedValue({ providers: [] })
    api.createAgentRun.mockResolvedValue({
      ...completed,
      calculations: [
        {
          tool: 'calculate_growth_rate',
          inputs: { start_value: 100, end_value: 125 },
          result_percent: 25,
        },
      ],
    })
    render(<AgentRuntimePage />)
    fireEvent.click(
      screen.getByRole('checkbox', { name: 'Include deterministic growth calculation' }),
    )
    fireEvent.change(screen.getByRole('textbox', { name: 'Ending value' }), {
      target: { value: '125' },
    })
    fireEvent.change(screen.getByRole('textbox', { name: 'Research question' }), {
      target: { value: 'Revenue?' },
    })
    fireEvent.click(screen.getByRole('button', { name: /start research run/i }))
    expect(await screen.findByText('calculate_growth_rate: 25.00%')).toBeInTheDocument()
    expect(api.createAgentRun).toHaveBeenCalledWith(
      expect.objectContaining({
        calculations: [{ tool: 'calculate_growth_rate', start_value: 100, end_value: 125 }],
      }),
      expect.any(String),
    )
  })

  it('cancels an active run and displays its terminal trace', async () => {
    api.getGatewayCatalog.mockResolvedValue({ providers: [] })
    api.createAgentRun.mockResolvedValue({
      ...completed,
      status: 'running',
      answer: '',
      evidence: [],
      trace: [],
    })
    api.cancelAgentRun.mockResolvedValue({
      ...completed,
      status: 'cancelled',
      answer: '',
      evidence: [],
      trace: [{ sequence: 1, phase: 'cancelled', detail: 'Stopped by request.' }],
    })
    render(<AgentRuntimePage />)
    fireEvent.change(screen.getByRole('textbox', { name: 'Research question' }), {
      target: { value: 'Revenue?' },
    })
    fireEvent.click(screen.getByRole('button', { name: /start research run/i }))
    expect(await screen.findByRole('button', { name: 'Cancel run' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Cancel run' }))
    expect(await screen.findByText('Stopped by request.')).toBeInTheDocument()
    expect(api.cancelAgentRun).toHaveBeenCalledWith('run-1')
    expect(screen.queryByRole('button', { name: 'Cancel run' })).not.toBeInTheDocument()
  })

  it('shows a safe message when run creation fails', async () => {
    api.getGatewayCatalog.mockResolvedValue({ providers: [] })
    api.createAgentRun.mockRejectedValue(new Error('Request rejected.'))
    render(<AgentRuntimePage />)
    fireEvent.change(screen.getByRole('textbox', { name: 'Research question' }), {
      target: { value: 'Revenue?' },
    })
    fireEvent.click(screen.getByRole('button', { name: /start research run/i }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Request rejected.')
  })

  it('supports interactive state machine replay, calculator tools, allowlist checks, and presets', async () => {
    api.getGatewayCatalog.mockResolvedValue({ providers: [] })
    render(<AgentRuntimePage />)

    // Step forward in State Machine Replay
    expect(screen.getByText('Phase: queued')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Next step →' }))
    expect(screen.getByText('Phase: started')).toBeInTheDocument()

    // Switch scenario to Zero-Evidence Abstention and step to abstained
    fireEvent.click(screen.getByRole('button', { name: 'Zero-Evidence Abstention' }))
    fireEvent.click(screen.getByRole('button', { name: 'Next step →' }))
    fireEvent.click(screen.getByRole('button', { name: 'Next step →' }))
    expect(screen.getByText('Phase: abstained')).toBeInTheDocument()

    // Inspect a state node directly
    fireEvent.click(screen.getByRole('button', { name: /04\s*synthesizing/i }))
    expect(screen.getByText('State: synthesizing')).toBeInTheDocument()

    // Switch to Calculator & Tool Allowlist tab
    fireEvent.click(screen.getByRole('tab', { name: 'Calculator & Tool Allowlist' }))
    expect(screen.getByText('25.00%')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'run_shell' }))
    expect(screen.getByText(/BLOCKED · PermissionError/)).toBeInTheDocument()

    // Apply AAPL vs MSFT guided workflow preset in Section 01
    fireEvent.click(screen.getByRole('button', { name: 'AAPL vs MSFT Comparison' }))
    expect(screen.getByRole('combobox', { name: 'Agent workflow' })).toHaveValue('comparison')
    expect(screen.getByRole('textbox', { name: 'Company tickers' })).toHaveValue('AAPL, MSFT')
    expect(screen.queryByText(/Module \d|Phase \d/i)).not.toBeInTheDocument()
  })
})
