import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup } from '@testing-library/react'
import { getHealth, search, streamResearchChat } from './client'

afterEach(() => {
  cleanup()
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
})
