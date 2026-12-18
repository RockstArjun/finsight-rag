import { motion } from 'framer-motion'
import { useState, type FormEvent } from 'react'
import { login } from '../../shared/api/client'
import { setAuthToken, setStoredPrincipal } from '../../shared/api/authStorage'
import type { Principal } from '../../shared/api/types'
import { useSound } from '../../shared/sound/useSound'

export function LoginPage({ onSuccess }: { onSuccess: (principal: Principal) => void }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const { playSuccess, playError } = useSound()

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
      <motion.div
        className="auth-card"
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22 }}
      >
        <div className="auth-brand">
          <span className="brand-mark">F</span>
          <span>
            finsight<span className="brand-muted"> / enterprise</span>
          </span>
        </div>
        <p className="eyebrow">ENTERPRISE WORKSPACE · AUTHENTICATION</p>
        <h1 className="auth-title">
          Sign in to your <em>research tenant.</em>
        </h1>
        <p className="auth-copy">
          Tenant credentials scope private filings, agent runs, quotas, and audit trails to your
          organization.
        </p>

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
      </motion.div>
    </div>
  )
}
