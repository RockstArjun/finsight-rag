import { motion } from 'framer-motion'
import type { ReactNode } from 'react'
import type { Health, Principal } from '../api/types'
import { useLearnMode } from '../learn/useLearnMode'
import { useSound } from '../sound/useSound'

export type WorkbenchPage =
  | 'retrieval'
  | 'evaluation'
  | 'gateway'
  | 'agents'
  | 'observability'
  | 'admin'
  | 'handbook'

const navigation: { id: WorkbenchPage; label: string; icon: string }[] = [
  { id: 'handbook', label: 'Platform Handbook', icon: '📖' },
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
  const { learnMode, toggleLearnMode } = useLearnMode()
  const { soundEnabled, toggleSound, playClick, playToggle } = useSound()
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
              onClick={() => {
                playClick()
                onNavigate(item.id)
              }}
            >
              <span aria-hidden="true">{item.icon}</span>
              {item.label}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer-wrap">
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
          <div className="creator-credit">
            <span>Educational OSS · Arjun Chauhan</span>
            <div className="creator-links">
              <a
                href="https://github.com/RockstArjun/finsight-rag"
                target="_blank"
                rel="noreferrer"
              >
                GitHub
              </a>
              <span aria-hidden="true">·</span>
              <a href="https://www.linkedin.com/in/rockstarjun/" target="_blank" rel="noreferrer">
                LinkedIn
              </a>
            </div>
          </div>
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
            <button
              type="button"
              className={`learn-toggle ${learnMode ? 'active' : ''}`}
              aria-pressed={learnMode}
              onClick={() => {
                playToggle(!learnMode)
                toggleLearnMode()
              }}
              title="Toggle plain-English architecture explainers and source links"
            >
              <span>{learnMode ? '◉' : '○'}</span> Learn Mode: {learnMode ? 'ON' : 'OFF'}
            </button>
            <button
              type="button"
              className={`sound-toggle ${soundEnabled ? 'active' : ''}`}
              aria-pressed={soundEnabled}
              onClick={toggleSound}
              title="Mute or unmute subtle interface sound cues"
            >
              <span aria-hidden="true">{soundEnabled ? '🔊' : '🔇'}</span> Sound:{' '}
              {soundEnabled ? 'ON' : 'OFF'}
            </button>
            <span className="top-separator" />
            <span className={`status-dot ${servicesReady ? '' : 'offline'}`} />
            <span role="status" className="status-text">
              {servicesReady ? 'Retrieval services connected' : 'Retrieval services unavailable'}
            </span>
          </div>
        </header>
        <motion.div
          key={page}
          className="content"
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.16, ease: 'easeOut' }}
        >
          {children}
        </motion.div>
      </main>
    </div>
  )
}
