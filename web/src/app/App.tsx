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
import { LoginPage, type PrefilledCredentials } from '../features/auth/LoginPage'
import { EvaluationPage } from '../features/evaluation/EvaluationPage'
import { HandbookPage } from '../features/handbook/HandbookPage'
import type { StarterAccountCard } from '../features/handbook/handbookData'
import { ObservabilityPage } from '../features/observability/ObservabilityPage'
import { RetrievalPage } from '../features/retrieval/RetrievalPage'

const VALID_PAGES = new Set<WorkbenchPage>([
  'handbook',
  'retrieval',
  'evaluation',
  'gateway',
  'agents',
  'observability',
  'admin',
])

function resolveRoute(pathname: string): { page: WorkbenchPage; showLogin: boolean } {
  const normalized = pathname.replace(/\/+$/, '') || '/'
  if (normalized === '/' || normalized === '/handbook' || normalized === '/guide') {
    return { page: 'handbook', showLogin: false }
  }
  if (normalized === '/login' || normalized === '/signin') {
    return { page: 'retrieval', showLogin: true }
  }
  const slug = normalized.slice(1) as WorkbenchPage
  if (VALID_PAGES.has(slug)) {
    return { page: slug, showLogin: false }
  }
  return { page: 'handbook', showLogin: false }
}

function pathForPage(page: WorkbenchPage): string {
  return page === 'handbook' ? '/' : `/${page}`
}

function pushPath(path: string) {
  if (typeof window === 'undefined') return
  if (window.location.pathname !== path) {
    window.history.pushState({}, '', path)
  }
}

export default function App() {
  const initial =
    typeof window !== 'undefined'
      ? resolveRoute(window.location.pathname)
      : { page: 'handbook' as WorkbenchPage, showLogin: false }

  const [page, setPage] = useState<WorkbenchPage>(initial.page)
  const [showLogin, setShowLogin] = useState<boolean>(initial.showLogin)
  const [postLoginPage, setPostLoginPage] = useState<WorkbenchPage>(
    initial.page === 'handbook' ? 'retrieval' : initial.page,
  )
  const [handbookChapter, setHandbookChapter] = useState<string>('start-here')
  const [prefilledCredentials, setPrefilledCredentials] = useState<PrefilledCredentials | null>(
    null,
  )
  const [health, setHealth] = useState<Health | null>(null)
  const [principal, setPrincipal] = useState<Principal | null>(() => getStoredPrincipal())
  const [authReady, setAuthReady] = useState(false)

  useEffect(() => {
    const handlePopState = () => {
      const next = resolveRoute(window.location.pathname)
      setPage(next.page)
      setShowLogin(next.showLogin)
      if (next.page !== 'handbook') {
        setPostLoginPage(next.page)
      }
    }
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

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
    setPrefilledCredentials(null)
    setPage('retrieval')
    setPostLoginPage('retrieval')
    setShowLogin(true)
    pushPath('/login')
  }

  function handleOpenPublicHandbook(chapterId = 'start-here') {
    setHandbookChapter(chapterId)
    setShowLogin(false)
    setPage('handbook')
    pushPath('/')
  }

  function handleEnterWorkspaceFromPublicHandbook() {
    if (authEnabled) {
      setPostLoginPage('retrieval')
      setShowLogin(true)
      pushPath('/login')
    } else {
      setPage('retrieval')
      pushPath('/retrieval')
    }
  }

  function handleTryCredentials(account: StarterAccountCard) {
    setPrefilledCredentials({
      email: account.email,
      password: account.password,
      label: `${account.orgName} · ${account.role.toUpperCase()}`,
    })
    setPostLoginPage('retrieval')
    setShowLogin(true)
    pushPath('/login')
  }

  const authEnabled = Boolean(health?.auth_enabled)

  function renderMainContent() {
    const publicHandbookActive =
      (!authReady && page === 'handbook' && !showLogin) ||
      (authReady && authEnabled && !principal && page === 'handbook' && !showLogin)

    if (publicHandbookActive) {
      return (
        <HandbookPage
          mode="public"
          health={health}
          initialChapterId={handbookChapter}
          onBackToSignIn={handleEnterWorkspaceFromPublicHandbook}
          onTryCredentials={authEnabled ? handleTryCredentials : undefined}
        />
      )
    }

    if (!authReady) {
      return (
        <div className="auth-viewport">
          <div className="auth-card">
            <p className="eyebrow">CHECKING WORKSPACE SESSION</p>
          </div>
        </div>
      )
    }

    if (authEnabled && !principal) {
      return (
        <LoginPage
          key={prefilledCredentials?.email ?? 'login-default'}
          initialCredentials={prefilledCredentials}
          onOpenHandbook={handleOpenPublicHandbook}
          onSuccess={(nextPrincipal) => {
            const target = postLoginPage === 'handbook' ? 'retrieval' : postLoginPage
            setPrefilledCredentials(null)
            setShowLogin(false)
            setPrincipal(nextPrincipal)
            setPage(target)
            pushPath(pathForPage(target))
          }}
        />
      )
    }

    const activeWorkspacePage: WorkbenchPage = showLogin ? 'retrieval' : page

    return (
      <AppShell
        page={activeWorkspacePage}
        onNavigate={(nextPage) => {
          setShowLogin(false)
          setPage(nextPage)
          pushPath(pathForPage(nextPage))
        }}
        health={health}
        principal={authEnabled ? principal : null}
        onSignOut={authEnabled ? handleSignOut : undefined}
      >
        {activeWorkspacePage === 'handbook' && <HandbookPage mode="workspace" health={health} />}
        {activeWorkspacePage === 'retrieval' && <RetrievalPage health={health} />}
        {activeWorkspacePage === 'evaluation' && <EvaluationPage />}
        {activeWorkspacePage === 'gateway' && <AiGatewayPage />}
        {activeWorkspacePage === 'agents' && <AgentRuntimePage />}
        {activeWorkspacePage === 'observability' && (
          <ObservabilityPage authEnabled={authEnabled} principal={principal} />
        )}
        {activeWorkspacePage === 'admin' && (
          <AdminPage authEnabled={authEnabled} principal={principal} />
        )}
      </AppShell>
    )
  }

  return (
    <MotionConfig reducedMotion="user">
      <SoundProvider>
        <LearnModeProvider>{renderMainContent()}</LearnModeProvider>
      </SoundProvider>
    </MotionConfig>
  )
}
