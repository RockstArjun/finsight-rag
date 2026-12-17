import type { Principal } from './types'

const TOKEN_KEY = 'finsight.auth.token'
const PRINCIPAL_KEY = 'finsight.auth.principal'

type Listener = () => void
const listeners = new Set<Listener>()

export function getAuthToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setAuthToken(token: string): void {
  try {
    window.localStorage.setItem(TOKEN_KEY, token)
  } catch {
    // Ignore storage quota or sandbox restrictions in headless environments.
  }
}

export function getStoredPrincipal(): Principal | null {
  try {
    const raw = window.localStorage.getItem(PRINCIPAL_KEY)
    return raw ? (JSON.parse(raw) as Principal) : null
  } catch {
    return null
  }
}

export function setStoredPrincipal(principal: Principal): void {
  try {
    window.localStorage.setItem(PRINCIPAL_KEY, JSON.stringify(principal))
  } catch {
    // Ignore storage quota or sandbox restrictions in headless environments.
  }
}

export function clearAuthSession(): void {
  try {
    window.localStorage.removeItem(TOKEN_KEY)
    window.localStorage.removeItem(PRINCIPAL_KEY)
  } catch {
    // Ignore storage failures.
  }
}

export function notifyAuthExpired(): void {
  clearAuthSession()
  listeners.forEach((listener) => listener())
}

export function onAuthExpired(listener: Listener): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}
