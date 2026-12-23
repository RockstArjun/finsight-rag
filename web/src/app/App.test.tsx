import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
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
  login: vi.fn(),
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
vi.mock('../features/handbook/HandbookPage', () => ({
  HandbookPage: ({
    mode,
    onBackToSignIn,
    onTryCredentials,
  }: {
    mode?: string
    onBackToSignIn?: () => void
    onTryCredentials?: (acct: {
      email: string
      password: string
      orgName: string
      role: string
    }) => void
  }) => (
    <div>
      <h1>Handbook {mode}</h1>
      {onBackToSignIn && (
        <button type="button" onClick={onBackToSignIn}>
          Sign In to Workspace
        </button>
      )}
      {onTryCredentials && (
        <button
          type="button"
          onClick={() =>
            onTryCredentials({
              email: 'admin@acme.com',
              password: 'AdminPass123!',
              orgName: 'Acme Capital',
              role: 'admin',
            })
          }
        >
          Try Starter Role
        </button>
      )}
    </div>
  ),
}))

afterEach(() => {
  cleanup()
  authStorage.clearAuthSession()
  window.history.replaceState({}, '', '/')
})

describe('workbench shell', () => {
  it('opens Platform Handbook first by default at / and routes /retrieval separately', async () => {
    render(<App />)
    // Default '/' opens Platform Handbook in workspace mode once health resolves without auth
    expect(await screen.findByRole('heading', { name: 'Handbook workspace' })).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Retrieval services connected')

    const nav = screen.getByRole('navigation', { name: /Workbench sections/i })
    const buttons = within(nav).getAllByRole('button')
    expect(buttons[0]).toHaveTextContent(/Platform Handbook/i)
    expect(buttons[1]).toHaveTextContent(/Retrieval lab/i)

    fireEvent.click(buttons[1])
    expect(screen.getByRole('heading', { name: 'Retrieval feature' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/retrieval')

    fireEvent.click(screen.getByRole('button', { name: /evaluation review/i }))
    expect(screen.getByRole('heading', { name: 'Evaluation feature' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /ai research chat/i }))
    expect(screen.getByRole('heading', { name: 'Gateway feature' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /workspace admin/i }))
    expect(screen.getByRole('heading', { name: 'Admin feature' })).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /observability/i }))
    expect(screen.getByRole('heading', { name: 'Observability feature' })).toBeInTheDocument()
    fireEvent.click(buttons[0])
    expect(screen.getByRole('heading', { name: 'Handbook workspace' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/')
  })

  it('opens direct /retrieval path immediately when auth is disabled', async () => {
    window.history.replaceState({}, '', '/retrieval')
    render(<App />)
    expect(await screen.findByRole('heading', { name: 'Retrieval feature' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/retrieval')
  })

  it('opens public Handbook on / when auth is enabled, supports Sign In / /login / /retrieval gating, and prefill flow', async () => {
    vi.mocked(client.getHealth).mockResolvedValueOnce({
      status: 'ok',
      qdrant: 'connected',
      collection: 'demo',
      corpus_count: 12,
      bm25: 'loaded',
      snapshot_id: 'demo:1',
      auth_enabled: true,
      enterprise_store: 'postgres',
      demo_accounts_seeded: true,
    })
    render(<App />)
    // Public '/' opens Handbook immediately without requiring login
    expect(await screen.findByRole('heading', { name: 'Handbook public' })).toBeInTheDocument()

    // Clicking "Try Starter Role" hands off credentials directly to /login
    fireEvent.click(await screen.findByRole('button', { name: /Try Starter Role/i }))
    expect(await screen.findByText(/Prefilled starter role:/i)).toBeInTheDocument()
    expect(window.location.pathname).toBe('/login')
    expect(screen.getByPlaceholderText('admin@acme.com')).toHaveValue('admin@acme.com')

    // Returning from LoginPage via "Platform Handbook (No Login Needed)" goes back to '/'
    fireEvent.click(screen.getByRole('button', { name: /Platform Handbook \(No Login Needed\)/i }))
    expect(await screen.findByRole('heading', { name: 'Handbook public' })).toBeInTheDocument()
    expect(window.location.pathname).toBe('/')

    // Clicking "Sign In to Workspace" takes visitor to /login
    fireEvent.click(screen.getByRole('button', { name: /Sign In to Workspace/i }))
    expect(await screen.findByText(/Sign in to your/i)).toBeInTheDocument()
    expect(window.location.pathname).toBe('/login')
    cleanup()

    // Visiting protected /retrieval while logged out gates at LoginPage
    window.history.replaceState({}, '', '/retrieval')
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

    // Restore authenticated session on '/' -> opens Handbook first, with sidebar toggles & Sign out -> /login
    window.history.replaceState({}, '', '/')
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
    expect(screen.getByRole('heading', { name: 'Handbook workspace' })).toBeInTheDocument()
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
    expect(window.location.pathname).toBe('/login')
  })
})
