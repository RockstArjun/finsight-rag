import { MotionConfig } from 'framer-motion'
import { useEffect, useState } from 'react'
import { getAuthMe, getHealth } from '../shared/api/client'
import {
  clearAuthSession,
  getAuthToken,
  getStoredPrincipal,
  onAuthExpired,
  setStoredPrincipal,
} from '../shared/api/authStorage'
import type { Health, Principal } from '../shared/api/types'
import { LearnModeProvider } from '../shared/learn/learnContext'
import { SoundProvider } from '../shared/sound/soundContext'
import { AppShell, type WorkbenchPage } from '../shared/components/AppShell'
import { AdminPage } from '../features/admin/AdminPage'
import { AiGatewayPage } from '../features/ai-gateway/AiGatewayPage'
import { AgentRuntimePage } from '../features/agent-runtime/AgentRuntimePage'
import { LoginPage } from '../features/auth/LoginPage'
import { EvaluationPage } from '../features/evaluation/EvaluationPage'
import { ObservabilityPage } from '../features/observability/ObservabilityPage'
import { RetrievalPage } from '../features/retrieval/RetrievalPage'

export default function App() {
  const [page, setPage] = useState<WorkbenchPage>('retrieval')
  const [health, setHealth] = useState<Health | null>(null)
  const [principal, setPrincipal] = useState<Principal | null>(() => getStoredPrincipal())
  const [authReady, setAuthReady] = useState(false)

  useEffect(() => {
    const unsubscribe = onAuthExpired(() => {
      setPrincipal(null)
    })
    return unsubscribe
  }, [])

  useEffect(() => {
    let active = true
    getHealth()
      .then(async (nextHealth) => {
        if (!active) return
        setHealth(nextHealth)
        if (nextHealth?.auth_enabled) {
          const token = getAuthToken()
          if (!token) {
            setPrincipal(null)
            setAuthReady(true)
            return
          }
          try {
            const me = await getAuthMe()
            if (!active) return
            setStoredPrincipal(me.principal)
            setPrincipal(me.principal)
          } catch {
            clearAuthSession()
            if (active) setPrincipal(null)
          }
        }
        if (active) setAuthReady(true)
      })
      .catch(() => {
        if (active) {
          setHealth(null)
          setAuthReady(true)
        }
      })
    return () => {
      active = false
    }
  }, [])

  function handleSignOut() {
    clearAuthSession()
    setPrincipal(null)
    setPage('retrieval')
  }

  const authEnabled = Boolean(health?.auth_enabled)

  if (!authReady) {
    return (
      <MotionConfig reducedMotion="user">
        <div className="auth-viewport">
          <div className="auth-card">
            <p className="eyebrow">CHECKING WORKSPACE SESSION</p>
          </div>
        </div>
      </MotionConfig>
    )
  }

  if (authEnabled && !principal) {
    return (
      <MotionConfig reducedMotion="user">
        <SoundProvider>
          <LoginPage onSuccess={(nextPrincipal) => setPrincipal(nextPrincipal)} />
        </SoundProvider>
      </MotionConfig>
    )
  }

  return (
    <MotionConfig reducedMotion="user">
      <SoundProvider>
        <LearnModeProvider>
          <AppShell
            page={page}
            onNavigate={setPage}
            health={health}
            principal={authEnabled ? principal : null}
            onSignOut={authEnabled ? handleSignOut : undefined}
          >
            {page === 'retrieval' && <RetrievalPage health={health} />}
            {page === 'evaluation' && <EvaluationPage />}
            {page === 'gateway' && <AiGatewayPage />}
            {page === 'agents' && <AgentRuntimePage />}
            {page === 'observability' && (
              <ObservabilityPage authEnabled={authEnabled} principal={principal} />
            )}
            {page === 'admin' && <AdminPage authEnabled={authEnabled} principal={principal} />}
          </AppShell>
        </LearnModeProvider>
      </SoundProvider>
    </MotionConfig>
  )
}
