import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup } from '@testing-library/react'
import { clearAuthSession, getAuthToken, setAuthToken } from './authStorage'
import {
  createApiKey,
  deletePrivateDocument,
  getAuthMe,
  getHealth,
  getObservabilitySummary,
  getObservabilityTrace,
  getObservabilityTraceOtlp,
  getQuotas,
  listApiKeys,
  listAuditEvents,
  listObservabilityTraces,
  listPrivateDocuments,
  login,
  purgeAgentRuns,
  purgeTelemetry,
  revokeApiKey,
  rotateApiKey,
  search,
  streamResearchChat,
  updateAlertThresholds,
  updateQuotas,
  uploadPrivateDocument,
} from './client'

afterEach(() => {
  cleanup()
  clearAuthSession()
  vi.unstubAllGlobals()
})

describe('typed API client', () => {
  it('surfaces safe API messages and serializes typed search settings', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: false,
        status: 503,
        json: async () => ({ detail: { message: 'Qdrant unavailable' } }),
      })
      .mockResolvedValueOnce({ ok: true, json: async () => ({ status: 'ok', results: [] }) })
    vi.stubGlobal('fetch', fetchMock)
    await expect(getHealth()).rejects.toThrow('Qdrant unavailable')
    await search('revenue', 'hybrid', { ticker: 'AAPL' }, 5, true)
    expect(fetchMock.mock.calls[1][0]).toBe('/api/v1/retrieval/search')
    expect(JSON.parse(fetchMock.mock.calls[1][1].body)).toMatchObject({
      mode: 'hybrid',
      top_k: 5,
      expand_context: true,
      filters: { ticker: 'AAPL' },
    })
  })

  it('parses split server-sent event frames into typed gateway events', async () => {
    const encoder = new TextEncoder()
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        controller.enqueue(encoder.encode('data: {"type":"text","text":"first"}\n\n'))
        controller.enqueue(encoder.encode('data: {"type":"text","text":" second"}\n\n'))
        controller.close()
      },
    })
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(body, { status: 200 })))
    const events: string[] = []
    await streamResearchChat(
      {
        query: 'revenue',
        provider_id: 'ollama',
        model_id: 'qwen',
        mode: 'hybrid',
        filters: {},
        top_k: 6,
        max_output_tokens: 800,
      },
      (event) => {
        if (event.type === 'text') events.push(event.text)
      },
    )
    expect(events.join('')).toBe('first second')
  })

  it('propagates abort signals to the stream transport', async () => {
    const controller = new AbortController()
    const fetchMock = vi.fn().mockResolvedValue({ ok: false, status: 499, body: null })
    vi.stubGlobal('fetch', fetchMock)
    await expect(
      streamResearchChat(
        {
          query: 'revenue',
          provider_id: 'ollama',
          model_id: 'qwen',
          mode: 'hybrid',
          filters: {},
          top_k: 6,
          max_output_tokens: 800,
        },
        () => {},
        controller.signal,
      ),
    ).rejects.toThrow('Research chat failed')
    expect(fetchMock.mock.calls[0][1].signal).toBe(controller.signal)
  })

  it('attaches bearer token, exposes enterprise endpoints, and clears session on 401', async () => {
    setAuthToken('jwt-abc')
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => ({}) })
    vi.stubGlobal('fetch', fetchMock)

    await login('a@b.com', 'pw')
    await getAuthMe()
    await listApiKeys()
    await createApiKey('ci', 'analyst', 30)
    await rotateApiKey('k1')
    await revokeApiKey('k1')
    await listPrivateDocuments()
    await uploadPrivateDocument({ title: 'T', filename: 'f.txt', content: 'long enough text here' })
    await deletePrivateDocument('d1')
    await getQuotas()
    await updateQuotas({ daily_retrieval_limit: 99 })
    await purgeAgentRuns(7)
    await listAuditEvents(25, 'api_key.create')
    await getObservabilitySummary(24)
    await listObservabilityTraces({ limit: 10, status: 'ok', operation: 'agent.run' })
    await getObservabilityTrace('trace-1')
    await getObservabilityTraceOtlp('trace-1')
    await updateAlertThresholds({ max_p95_latency_ms: 4000 })
    await purgeTelemetry(30)

    expect(fetchMock.mock.calls[1][1].headers.Authorization).toBe('Bearer jwt-abc')
    expect(fetchMock.mock.calls[8][0]).toBe('/api/v1/admin/documents/d1')
    expect(fetchMock.mock.calls[8][1].method).toBe('DELETE')

    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue({
        ok: false,
        status: 401,
        json: async () => ({ detail: 'Invalid token' }),
      }),
    )
    await expect(getAuthMe()).rejects.toThrow('Invalid token')
    expect(getAuthToken()).toBeNull()
  })
})
