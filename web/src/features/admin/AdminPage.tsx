import { useCallback, useEffect, useState, type FormEvent } from 'react'
import {
  createApiKey,
  deletePrivateDocument,
  getQuotas,
  listApiKeys,
  listAuditEvents,
  listPrivateDocuments,
  purgeAgentRuns,
  revokeApiKey,
  rotateApiKey,
  updateQuotas,
  uploadPrivateDocument,
} from '../../shared/api/client'
import type {
  ApiKeyRecord,
  AuditEvent,
  Principal,
  PrivateDocument,
  QuotaStatus,
  Role,
} from '../../shared/api/types'

type AdminTab = 'documents' | 'keys' | 'quotas' | 'audit'

export function AdminPage({
  authEnabled,
  principal,
}: {
  authEnabled: boolean
  principal: Principal | null
}) {
  const isAdmin = !authEnabled || principal?.role === 'admin'
  const canUploadDoc = !authEnabled || principal?.role === 'analyst' || principal?.role === 'admin'

  const [tab, setTab] = useState<AdminTab>('documents')
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const [documents, setDocuments] = useState<PrivateDocument[]>([])
  const [docTitle, setDocTitle] = useState('')
  const [docFilename, setDocFilename] = useState('')
  const [docTicker, setDocTicker] = useState('')
  const [docContent, setDocContent] = useState('')

  const [keys, setKeys] = useState<ApiKeyRecord[]>([])
  const [keyName, setKeyName] = useState('')
  const [keyRole, setKeyRole] = useState<Role>('analyst')
  const [revealedKey, setRevealedKey] = useState<string | null>(null)

  const [quotas, setQuotas] = useState<QuotaStatus | null>(null)
  const [retrievalLimit, setRetrievalLimit] = useState('500')
  const [chatLimit, setChatLimit] = useState('100')
  const [agentLimit, setAgentLimit] = useState('50')
  const [retentionDays, setRetentionDays] = useState('30')

  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([])
  const [auditActionFilter, setAuditActionFilter] = useState('')

  const loadTab = useCallback(async () => {
    try {
      if (tab === 'documents') {
        const rows = await listPrivateDocuments()
        setError(null)
        setDocuments(rows)
      } else if (tab === 'keys' && isAdmin) {
        const rows = await listApiKeys()
        setError(null)
        setKeys(rows)
      } else if (tab === 'quotas' && isAdmin) {
        const status = await getQuotas()
        setError(null)
        setQuotas(status)
        setRetrievalLimit(String(status.limits.retrieval))
        setChatLimit(String(status.limits.chat))
        setAgentLimit(String(status.limits.agent_run))
        setRetentionDays(String(status.agent_run_retention_days))
      } else if (tab === 'audit' && isAdmin) {
        const rows = await listAuditEvents(50, auditActionFilter)
        setError(null)
        setAuditEvents(rows)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load workspace governance data.')
    }
  }, [auditActionFilter, isAdmin, tab])

  useEffect(() => {
    if (!authEnabled) return
    let active = true
    async function syncTab() {
      if (!active) return
      await loadTab()
    }
    void syncTab()
    return () => {
      active = false
    }
  }, [authEnabled, loadTab])

  if (!authEnabled) {
    return (
      <section className="page-section">
        <p className="eyebrow">ENTERPRISE GOVERNANCE</p>
        <h1 className="hero-title">
          Workspace <em>governance</em>
        </h1>
        <div className="panel admin-local-notice">
          <p className="panel-label">LOCAL WORKSPACE MODE</p>
          <p>
            Authentication is disabled (`AUTH_ENABLED=false`). Searches, chats, and agent runs
            execute in the local workspace against the shared corpus.
          </p>
          <p className="muted-copy">
            To enable multi-tenant sign-in, RBAC, private documents, daily quotas, API keys, and
            audit logging, set `AUTH_ENABLED=true`, `AUTH_JWT_SECRET`, and
            `ENTERPRISE_DATABASE_URL`, then seed a tenant using `scripts/bootstrap_enterprise.py`.
          </p>
        </div>
      </section>
    )
  }

  async function handleUploadDoc(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setNotice(null)
    try {
      const created = await uploadPrivateDocument({
        title: docTitle,
        filename: docFilename || `${docTitle.toLowerCase().replace(/\s+/g, '_')}.txt`,
        content: docContent,
        ticker: docTicker.trim() || undefined,
      })
      setDocTitle('')
      setDocFilename('')
      setDocTicker('')
      setDocContent('')
      setNotice(`Indexed private document "${created.title}" (${created.chunk_count} chunks).`)
      await loadTab()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to upload private document.')
    }
  }

  async function handleDeleteDoc(documentId: string) {
    setError(null)
    setNotice(null)
    try {
      const removed = await deletePrivateDocument(documentId)
      setNotice(`Deleted document (${removed.chunks_removed} indexed chunks removed).`)
      await loadTab()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete document.')
    }
  }

  async function handleCreateKey(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setNotice(null)
    try {
      const created = await createApiKey(keyName, keyRole)
      setKeyName('')
      setRevealedKey(created.raw_key)
      await loadTab()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create API key.')
    }
  }

  async function handleRotateKey(keyId: string) {
    setError(null)
    try {
      const rotated = await rotateApiKey(keyId)
      setRevealedKey(rotated.raw_key)
      setNotice('Previous key revoked and replacement issued.')
      await loadTab()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to rotate API key.')
    }
  }

  async function handleRevokeKey(keyId: string) {
    setError(null)
    try {
      await revokeApiKey(keyId)
      setNotice('API key revoked.')
      await loadTab()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to revoke API key.')
    }
  }

  async function handleSaveQuotas(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setNotice(null)
    try {
      const updated = await updateQuotas({
        daily_retrieval_limit: Number(retrievalLimit),
        daily_chat_limit: Number(chatLimit),
        daily_agent_run_limit: Number(agentLimit),
        agent_run_retention_days: Number(retentionDays),
      })
      setQuotas(updated)
      setNotice('Organization quotas and retention policy updated.')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update quotas.')
    }
  }

  async function handlePurgeRuns() {
    setError(null)
    setNotice(null)
    try {
      const res = await purgeAgentRuns()
      setNotice(`Purged ${res.purged_count} expired agent run(s) before ${res.cutoff}.`)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to purge runs.')
    }
  }

  return (
    <section className="page-section">
      <p className="eyebrow">WORKSPACE GOVERNANCE</p>
      <div className="admin-header">
        <div>
          <h1 className="hero-title">
            Tenant <em>admin &amp; governance</em>
          </h1>
          <p className="hero-sub">
            Organization: <strong>{principal?.org_name}</strong> ({principal?.org_slug}) · Role:{' '}
            <span className="pill-badge">{principal?.role}</span>
          </p>
        </div>
      </div>

      <div className="admin-tabs" role="tablist" aria-label="Admin sections">
        <button
          role="tab"
          aria-selected={tab === 'documents'}
          className={`mode-pill ${tab === 'documents' ? 'active' : ''}`}
          onClick={() => setTab('documents')}
        >
          Private documents
        </button>
        {isAdmin && (
          <>
            <button
              role="tab"
              aria-selected={tab === 'keys'}
              className={`mode-pill ${tab === 'keys' ? 'active' : ''}`}
              onClick={() => setTab('keys')}
            >
              API keys
            </button>
            <button
              role="tab"
              aria-selected={tab === 'quotas'}
              className={`mode-pill ${tab === 'quotas' ? 'active' : ''}`}
              onClick={() => setTab('quotas')}
            >
              Quotas &amp; retention
            </button>
            <button
              role="tab"
              aria-selected={tab === 'audit'}
              className={`mode-pill ${tab === 'audit' ? 'active' : ''}`}
              onClick={() => setTab('audit')}
            >
              Audit log
            </button>
          </>
        )}
      </div>

      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {notice && (
        <div className="info-banner" role="status">
          {notice}
        </div>
      )}
      {revealedKey && (
        <div className="secret-banner" role="status">
          <div>
            <strong>Copy this API key now — it will not be shown again:</strong>
            <code className="mono-code">{revealedKey}</code>
          </div>
          <button type="button" className="secondary-button" onClick={() => setRevealedKey(null)}>
            Dismiss
          </button>
        </div>
      )}

      {tab === 'documents' && (
        <div className="admin-grid">
          {canUploadDoc && (
            <form className="panel admin-form" onSubmit={handleUploadDoc}>
              <p className="panel-label">UPLOAD PRIVATE FILING / MEMO</p>
              <div className="admin-form-row">
                <label>
                  <span>TITLE</span>
                  <input
                    required
                    value={docTitle}
                    onChange={(e) => setDocTitle(e.target.value)}
                    placeholder="Q4 Internal Margin Note"
                  />
                </label>
                <label>
                  <span>FILENAME</span>
                  <input
                    value={docFilename}
                    onChange={(e) => setDocFilename(e.target.value)}
                    placeholder="q4_margin_note.txt"
                  />
                </label>
                <label>
                  <span>TICKER (OPTIONAL)</span>
                  <input
                    value={docTicker}
                    onChange={(e) => setDocTicker(e.target.value)}
                    placeholder="ACME"
                  />
                </label>
              </div>
              <label className="admin-textarea-label">
                <span>CONTENT</span>
                <textarea
                  required
                  rows={5}
                  value={docContent}
                  onChange={(e) => setDocContent(e.target.value)}
                  placeholder="Paste private filing excerpt or analyst research memo..."
                />
              </label>
              <button type="submit" className="run-button">
                Ingest into tenant index
              </button>
            </form>
          )}

          <div className="panel">
            <p className="panel-label">TENANT DOCUMENTS ({documents.length})</p>
            {documents.length === 0 ? (
              <p className="muted-copy">No private documents uploaded for this organization yet.</p>
            ) : (
              <div className="admin-table-wrap">
                <table className="admin-table">
                  <thead>
                    <tr>
                      <th>Title</th>
                      <th>Ticker</th>
                      <th>Chunks</th>
                      <th>Status</th>
                      <th />
                    </tr>
                  </thead>
                  <tbody>
                    {documents.map((doc) => (
                      <tr key={doc.document_id}>
                        <td>
                          <div>{doc.title}</div>
                          <small className="muted-copy">{doc.filename}</small>
                        </td>
                        <td>{doc.ticker ?? '—'}</td>
                        <td>{doc.chunk_count}</td>
                        <td>{doc.status}</td>
                        <td>
                          {isAdmin && (
                            <button
                              type="button"
                              className="secondary-button"
                              onClick={() => handleDeleteDoc(doc.document_id)}
                            >
                              Delete
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'keys' && isAdmin && (
        <div className="admin-grid">
          <form className="panel admin-form" onSubmit={handleCreateKey}>
            <p className="panel-label">ISSUE API KEY</p>
            <div className="admin-form-row">
              <label>
                <span>KEY NAME</span>
                <input
                  required
                  value={keyName}
                  onChange={(e) => setKeyName(e.target.value)}
                  placeholder="ci-pipeline"
                />
              </label>
              <label>
                <span>ROLE</span>
                <select value={keyRole} onChange={(e) => setKeyRole(e.target.value as Role)}>
                  <option value="viewer">viewer</option>
                  <option value="analyst">analyst</option>
                  <option value="admin">admin</option>
                </select>
              </label>
            </div>
            <button type="submit" className="run-button">
              Generate API key
            </button>
          </form>

          <div className="panel">
            <p className="panel-label">ORGANIZATION API KEYS ({keys.length})</p>
            <div className="admin-table-wrap">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>Name</th>
                    <th>Prefix</th>
                    <th>Role</th>
                    <th>State</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {keys.map((key) => (
                    <tr key={key.key_id}>
                      <td>{key.name}</td>
                      <td>
                        <code>{key.key_prefix}</code>
                      </td>
                      <td>{key.role}</td>
                      <td>{key.revoked_at ? 'Revoked' : 'Active'}</td>
                      <td className="admin-actions-cell">
                        {!key.revoked_at && (
                          <>
                            <button
                              type="button"
                              className="secondary-button"
                              onClick={() => handleRotateKey(key.key_id)}
                            >
                              Rotate
                            </button>
                            <button
                              type="button"
                              className="secondary-button"
                              onClick={() => handleRevokeKey(key.key_id)}
                            >
                              Revoke
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {tab === 'quotas' && isAdmin && (
        <div className="admin-grid">
          {quotas && (
            <div className="panel">
              <p className="panel-label">TODAY&apos;S USAGE ({quotas.usage_date} UTC)</p>
              <div className="metric-grid">
                <div className="metric-box">
                  <span>Retrieval searches</span>
                  <strong>
                    {quotas.used.retrieval} / {quotas.limits.retrieval}
                  </strong>
                </div>
                <div className="metric-box">
                  <span>Research chat turns</span>
                  <strong>
                    {quotas.used.chat} / {quotas.limits.chat}
                  </strong>
                </div>
                <div className="metric-box">
                  <span>Agent runs</span>
                  <strong>
                    {quotas.used.agent_run} / {quotas.limits.agent_run}
                  </strong>
                </div>
              </div>
            </div>
          )}

          <form className="panel admin-form" onSubmit={handleSaveQuotas}>
            <p className="panel-label">QUOTA LIMITS &amp; RETENTION</p>
            <div className="admin-form-row">
              <label>
                <span>DAILY RETRIEVAL LIMIT</span>
                <input
                  type="number"
                  min={1}
                  value={retrievalLimit}
                  onChange={(e) => setRetrievalLimit(e.target.value)}
                />
              </label>
              <label>
                <span>DAILY CHAT LIMIT</span>
                <input
                  type="number"
                  min={1}
                  value={chatLimit}
                  onChange={(e) => setChatLimit(e.target.value)}
                />
              </label>
              <label>
                <span>DAILY AGENT RUN LIMIT</span>
                <input
                  type="number"
                  min={1}
                  value={agentLimit}
                  onChange={(e) => setAgentLimit(e.target.value)}
                />
              </label>
              <label>
                <span>RUN RETENTION (DAYS)</span>
                <input
                  type="number"
                  min={1}
                  value={retentionDays}
                  onChange={(e) => setRetentionDays(e.target.value)}
                />
              </label>
            </div>
            <div className="admin-actions-cell">
              <button type="submit" className="run-button">
                Save policy
              </button>
              <button type="button" className="secondary-button" onClick={handlePurgeRuns}>
                Purge expired runs
              </button>
            </div>
          </form>
        </div>
      )}

      {tab === 'audit' && isAdmin && (
        <div className="panel">
          <div className="admin-form-row">
            <label>
              <span>FILTER BY ACTION</span>
              <input
                value={auditActionFilter}
                onChange={(e) => setAuditActionFilter(e.target.value)}
                placeholder="api_key.create"
              />
            </label>
            <button type="button" className="secondary-button" onClick={() => void loadTab()}>
              Refresh audit log
            </button>
          </div>
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Action</th>
                  <th>Outcome</th>
                  <th>Actor</th>
                  <th>Resource</th>
                  <th>Metadata</th>
                </tr>
              </thead>
              <tbody>
                {auditEvents.map((ev) => (
                  <tr key={ev.event_id}>
                    <td>
                      <code>{ev.action}</code>
                    </td>
                    <td>{ev.outcome}</td>
                    <td>
                      {ev.actor_type}: {ev.actor_id}
                    </td>
                    <td>
                      {ev.resource_type} {ev.resource_id ? `(${ev.resource_id.slice(0, 8)})` : ''}
                    </td>
                    <td>
                      <code className="mono-code">{JSON.stringify(ev.metadata)}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  )
}
