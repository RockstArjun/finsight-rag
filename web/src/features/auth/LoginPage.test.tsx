import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { LoginPage } from './LoginPage'
import * as client from '../../shared/api/client'
import * as authStorage from '../../shared/api/authStorage'

afterEach(() => {
  cleanup()
  vi.restoreAllMocks()
  authStorage.clearAuthSession()
})

describe('LoginPage', () => {
  it('validates empty fields before calling API', () => {
    const loginSpy = vi.spyOn(client, 'login')
    render(<LoginPage onSuccess={vi.fn()} />)
    fireEvent.click(screen.getByRole('button', { name: /sign in to workspace/i }))
    expect(screen.getByRole('alert')).toHaveTextContent('Enter your email address and password.')
    expect(loginSpy).not.toHaveBeenCalled()
  })

  it('stores JWT session and calls onSuccess on valid login', async () => {
    const principal = {
      org_id: 'org-1',
      org_slug: 'acme',
      org_name: 'Acme Capital',
      role: 'admin' as const,
      auth_type: 'jwt' as const,
      user_id: 'user-1',
      email: 'admin@acme.com',
    }
    vi.spyOn(client, 'login').mockResolvedValue({
      access_token: 'jwt-token-123',
      token_type: 'bearer',
      expires_in: 28800,
      principal,
    })
    const onSuccess = vi.fn()
    render(<LoginPage onSuccess={onSuccess} />)

    fireEvent.change(screen.getByPlaceholderText('admin@acme.com'), {
      target: { value: 'admin@acme.com' },
    })
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), {
      target: { value: 'correct-horse-battery' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in to workspace/i }))

    await waitFor(() => expect(onSuccess).toHaveBeenCalledWith(principal))
    expect(authStorage.getAuthToken()).toBe('jwt-token-123')
  })

  it('renders API error message on failed login', async () => {
    vi.spyOn(client, 'login').mockRejectedValue(new Error('Invalid email or password.'))
    render(<LoginPage onSuccess={vi.fn()} />)

    fireEvent.change(screen.getByPlaceholderText('admin@acme.com'), {
      target: { value: 'bad@acme.com' },
    })
    fireEvent.change(screen.getByPlaceholderText('••••••••••••'), {
      target: { value: 'wrong' },
    })
    fireEvent.click(screen.getByRole('button', { name: /sign in to workspace/i }))

    expect(await screen.findByRole('alert')).toHaveTextContent('Invalid email or password.')
  })
})
