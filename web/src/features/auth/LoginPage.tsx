import { motion } from 'framer-motion'
import { useState, type FormEvent } from 'react'
import { login } from '../../shared/api/client'
import { setAuthToken, setStoredPrincipal } from '../../shared/api/authStorage'
import type { Principal } from '../../shared/api/types'
import { useSound } from '../../shared/sound/useSound'

export type PrefilledCredentials = {
  email: string
  password: string
  label?: string
}

export function LoginPage({
  onSuccess,
  initialCredentials = null,
  onOpenHandbook,
}: {
  onSuccess: (principal: Principal) => void
  initialCredentials?: PrefilledCredentials | null
  onOpenHandbook?: (chapterId?: string) => void
}) {
  const [email, setEmail] = useState(initialCredentials?.email ?? '')
  const [password, setPassword] = useState(initialCredentials?.password ?? '')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { soundEnabled, toggleSound, playClick, playSuccess, playError } = useSound()

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    if (!email.trim() || !password) {
      setError('Enter your email address and password.')
      playError()
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const response = await login(email.trim(), password)
      setAuthToken(response.access_token)
      setStoredPrincipal(response.principal)
      playSuccess()
      onSuccess(response.principal)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to sign in.')
      playError()
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-viewport">
      <div className="auth-topbar">
        <div className="auth-topbar-brand">
          <span className="brand-mark">F</span>
          <span>
            finsight<span className="brand-muted"> / enterprise</span>
          </span>
        </div>
        <div className="auth-topbar-actions">
          {onOpenHandbook && (
            <button
              type="button"
              className="secondary-btn handbook-open-pill"
              onClick={() => {
                playClick()
                onOpenHandbook('start-here')
              }}
            >
              <span aria-hidden="true">📖</span> Platform Handbook (No Login Needed)
            </button>
          )}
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
        </div>
      </div>

      <motion.div
        className="auth-card"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22 }}
      >
        <p className="eyebrow">ENTERPRISE WORKSPACE · AUTHENTICATION</p>
        <h1 className="auth-title">
          Sign in to your <em>research tenant.</em>
        </h1>
        <p className="auth-copy">
          Tenant credentials scope private filings, agent runs, quotas, and audit trails to your
          organization.
        </p>

        {initialCredentials?.label && (
          <div className="prefill-notice">
            Prefilled starter role: <strong>{initialCredentials.label}</strong>
          </div>
        )}

        <form className="auth-form" onSubmit={handleSubmit}>
          <label className="auth-field">
            <span>WORK EMAIL</span>
            <input
              type="email"
              autoComplete="email"
              placeholder="admin@acme.com"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
          <label className="auth-field">
            <span>PASSWORD</span>
            <input
              type="password"
              autoComplete="current-password"
              placeholder="••••••••••••"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>
          {error && (
            <div className="error-banner" role="alert">
              {error}
            </div>
          )}
          <button type="submit" className="run-button auth-submit" disabled={submitting}>
            {submitting ? 'Signing in…' : 'Sign in to workspace'}
          </button>
        </form>

        {onOpenHandbook && (
          <div className="auth-handbook-callout">
            <span>First time exploring FinSight?</span>
            <button
              type="button"
              className="inline-link-btn"
              onClick={() => {
                playClick()
                onOpenHandbook('demo-accounts-rbac')
              }}
            >
              Inspect auto-seeded demo roles &amp; architecture book →
            </button>
          </div>
        )}
      </motion.div>
    </div>
  )
}
