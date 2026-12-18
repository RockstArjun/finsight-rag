import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { AdminPage } from './AdminPage'
import * as client from '../../shared/api/client'

const adminPrincipal = {
  org_id: 'org-1',
  org_slug: 'acme',
  org_name: 'Acme Capital',
  role: 'admin' as const,
  auth_type: 'jwt' as const,
  user_id: 'u-1',
  email: 'admin@acme.com',
}

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
})

describe('AdminPage', () => {
  it('shows local mode guidance when auth is disabled', () => {
    render(<AdminPage authEnabled={false} principal={null} />)
    expect(screen.getByText(/LOCAL WORKSPACE MODE/i)).toBeInTheDocument()
  })

  it('uploads private doc, issues one-time API key, updates quotas, and views audit events', async () => {
    vi.spyOn(client, 'listPrivateDocuments').mockResolvedValue([
      {
        document_id: 'doc-1',
        org_id: 'org-1',
        title: 'Q4 Memo',
        filename: 'q4.txt',
        ticker: 'ACME',
        doc_type: 'PRIVATE_FILING',
        checksum: 'abc',
        chunk_count: 2,
        status: 'active',
        created_at: 1,
        updated_at: 1,
      },
    ])
    vi.spyOn(client, 'uploadPrivateDocument').mockResolvedValue({
      document_id: 'doc-2',
      org_id: 'org-1',
      title: 'Credit Brief',
      filename: 'credit_brief.txt',
      ticker: 'ACME',
      doc_type: 'PRIVATE_FILING',
      checksum: 'def',
      chunk_count: 1,
      status: 'active',
      created_at: 2,
      updated_at: 2,
    })
    vi.spyOn(client, 'deletePrivateDocument').mockResolvedValue({
      document_id: 'doc-1',
      status: 'deleted',
      chunks_removed: 2,
    })
    vi.spyOn(client, 'listApiKeys').mockResolvedValue([
      {
        key_id: 'k-0',
        org_id: 'org-1',
        name: 'existing-key',
        key_prefix: 'fs_live_000',
        role: 'analyst',
        created_at: 5,
      },
    ])
    vi.spyOn(client, 'createApiKey').mockResolvedValue({
      key: {
        key_id: 'k-1',
        org_id: 'org-1',
        name: 'ci-runner',
        key_prefix: 'fs_live_abc',
        role: 'analyst',
        created_at: 10,
      },
      raw_key: 'fs_live_abc_secretvalue',
    })
    vi.spyOn(client, 'rotateApiKey').mockResolvedValue({
      revoked_key_id: 'k-0',
      key: {
        key_id: 'k-2',
        org_id: 'org-1',
        name: 'existing-key (rotated)',
        key_prefix: 'fs_live_rot',
        role: 'analyst',
        created_at: 11,
      },
      raw_key: 'fs_live_rot_newsecret',
    })
    vi.spyOn(client, 'revokeApiKey').mockResolvedValue({
      key: {
        key_id: 'k-0',
        org_id: 'org-1',
        name: 'existing-key',
        key_prefix: 'fs_live_000',
        role: 'analyst',
        revoked_at: 12,
        created_at: 5,
      },
    })
    vi.spyOn(client, 'getQuotas').mockResolvedValue({
      org_id: 'org-1',
      usage_date: '2026-12-18',
      limits: { retrieval: 500, chat: 100, agent_run: 50 },
      used: { retrieval: 12, chat: 3, agent_run: 1 },
      agent_run_retention_days: 30,
    })
    vi.spyOn(client, 'updateQuotas').mockResolvedValue({
      org_id: 'org-1',
      usage_date: '2026-12-18',
      limits: { retrieval: 750, chat: 100, agent_run: 50 },
      used: { retrieval: 12, chat: 3, agent_run: 1 },
      agent_run_retention_days: 15,
    })
    vi.spyOn(client, 'purgeAgentRuns').mockResolvedValue({
      purged_count: 4,
      cutoff: '2026-11-18T00:00:00Z',
    })
    vi.spyOn(client, 'listAuditEvents').mockResolvedValue([
      {
        event_id: 'ev-1',
        org_id: 'org-1',
        actor_type: 'user',
        actor_id: 'u-1',
        action: 'api_key.create',
        resource_type: 'api_key',
        resource_id: 'k-1',
        outcome: 'allowed',
        metadata: { role: 'analyst' },
        created_at: 100,
      },
    ])

    render(<AdminPage authEnabled principal={adminPrincipal} />)

    expect(await screen.findByText('Q4 Memo')).toBeInTheDocument()
    fireEvent.change(screen.getByPlaceholderText('Q4 Internal Margin Note'), {
      target: { value: 'Credit Brief' },
    })
    fireEvent.change(screen.getByPlaceholderText(/Paste private filing excerpt/i), {
      target: { value: 'Private covenant headroom remains $140M across revolving facilities.' },
    })
    fireEvent.click(screen.getByRole('button', { name: /ingest into tenant index/i }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Indexed private document "Credit Brief"',
    )

    fireEvent.click(screen.getByRole('button', { name: 'Delete' }))
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Deleted document (2 indexed chunks removed).',
    )

    fireEvent.click(screen.getByRole('tab', { name: /api keys/i }))
    fireEvent.change(await screen.findByPlaceholderText('ci-pipeline'), {
      target: { value: 'ci-runner' },
    })
    fireEvent.click(screen.getByRole('button', { name: /generate api key/i }))
    expect(await screen.findByText('fs_live_abc_secretvalue')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Dismiss' }))
    fireEvent.click(screen.getByRole('button', { name: 'Rotate' }))
    expect(await screen.findByText('fs_live_rot_newsecret')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Revoke' }))
    expect(await screen.findByText('API key revoked.')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('tab', { name: /quotas & retention/i }))
    expect(await screen.findByText('12 / 500')).toBeInTheDocument()
    fireEvent.change(screen.getByDisplayValue('500'), { target: { value: '750' } })
    fireEvent.click(screen.getByRole('button', { name: /save policy/i }))
    expect(await screen.findByText('12 / 750')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: /purge expired runs/i }))
    expect(await screen.findByText(/Purged 4 expired agent run/i)).toBeInTheDocument()

    fireEvent.click(screen.getByRole('tab', { name: /audit log/i }))
    await waitFor(() => expect(screen.getByText('api_key.create')).toBeInTheDocument())
    fireEvent.change(screen.getByPlaceholderText('api_key.create'), {
      target: { value: 'api_key' },
    })
    fireEvent.click(screen.getByRole('button', { name: /refresh audit log/i }))
    expect(client.listAuditEvents).toHaveBeenCalledWith(50, 'api_key')
  })

  it('supports interactive RBAC scope testing, tenant isolation demo, and key rotation steps', () => {
    render(<AdminPage authEnabled={false} principal={null} />)

    // Default viewer grants 5 / 16 scopes and rejects admin:keys
    expect(screen.getByTestId('rbac-granted-count')).toHaveTextContent('5 / 16 scopes granted')
    expect(screen.getAllByText('403 FORBIDDEN')).toHaveLength(11)

    fireEvent.click(screen.getByRole('button', { name: 'Admin (Full Governance)' }))
    expect(screen.getByTestId('rbac-granted-count')).toHaveTextContent('16 / 16 scopes granted')
    expect(screen.queryByText('403 FORBIDDEN')).not.toBeInTheDocument()

    // Switch to Tenant Isolation Demo
    fireEvent.click(screen.getByRole('tab', { name: 'Tenant Isolation Demo' }))
    expect(screen.getByText(/Acme Internal Margin Note/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Northstar Research (org=northstar)' }))
    expect(screen.getByText(/tenant_id IS NULL OR tenant_id = 'northstar'/)).toBeInTheDocument()

    // Switch to Key Hashing & Rotation tab (distinct from API keys live tab)
    fireEvent.click(screen.getByRole('tab', { name: 'Key Hashing & Rotation' }))
    fireEvent.click(screen.getByRole('button', { name: /STEP 03/i }))
    expect(screen.getByText(/Single atomic DB transaction/)).toBeInTheDocument()
    expect(screen.queryByText(/Module \d|Phase \d/i)).not.toBeInTheDocument()
  })
})
