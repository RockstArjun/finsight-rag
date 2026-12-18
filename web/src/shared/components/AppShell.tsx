import type { ReactNode } from 'react'
import type { Health, Principal } from '../api/types'

export type WorkbenchPage =
  | 'retrieval'
  | 'evaluation'
  | 'gateway'
  | 'agents'
  | 'observability'
  | 'admin'

const navigation: { id: WorkbenchPage; label: string; icon: string }[] = [
  { id: 'retrieval', label: 'Retrieval lab', icon: '⌕' },
  { id: 'evaluation', label: 'Evaluation review', icon: '◫' },
  { id: 'gateway', label: 'AI research chat', icon: '✳' },
  { id: 'agents', label: 'Agent runtime', icon: '◇' },
  { id: 'observability', label: 'Observability', icon: '◎' },
  { id: 'admin', label: 'Workspace admin', icon: '⚙' },
]

export function AppShell({
  page,
  onNavigate,
  health,
  principal,
  onSignOut,
  children,
}: {
  page: WorkbenchPage
  onNavigate: (page: WorkbenchPage) => void
  health: Health | null
  principal?: Principal | null
  onSignOut?: () => void
  children: ReactNode
}) {
  const servicesReady = health?.status === 'ok'
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">F</span>
          <span>
            finsight<span className="brand-muted"> / lab</span>
          </span>
        </div>
        <div className="workspace-label">WORKSPACE</div>
        <nav aria-label="Workbench sections">
          {navigation.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${page === item.id ? 'active' : ''}`}
              aria-current={page === item.id ? 'page' : undefined}
              onClick={() => onNavigate(item.id)}
            >
              <span aria-hidden="true">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="avatar">
            {principal ? principal.org_slug.slice(0, 2).toUpperCase() : 'AC'}
          </div>
          <div className="sidebar-identity">
            <b>{principal ? principal.org_name : 'Local workspace'}</b>
            <small>
              {principal
                ? `${principal.role} · ${principal.email ?? principal.org_slug}`
                : 'Research environment'}
            </small>
          </div>
          {principal && onSignOut ? (
            <button type="button" className="signout-link" onClick={onSignOut}>
              Sign out
            </button>
          ) : (
            <span className="dots">···</span>
          )}
        </div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div>
            <span className="crumb">FinSight</span>
            <span className="slash">/</span>
            <span>{navigation.find((item) => item.id === page)?.label}</span>
          </div>
          <div className="top-right">
            <span className={`status-dot ${servicesReady ? '' : 'offline'}`} />
            <span role="status">
              {servicesReady ? 'Retrieval services connected' : 'Retrieval services unavailable'}
            </span>
            <span className="top-separator" />
            <span className="top-icon" aria-hidden="true">
              ⌘
            </span>
          </div>
        </header>
        <div className="content">{children}</div>
      </main>
    </div>
  )
}
