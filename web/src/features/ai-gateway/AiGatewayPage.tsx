import { useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import { getGatewayCatalog, streamResearchChat } from '../../shared/api/client'
import type { Evidence, GatewayCatalog, GatewayEvent, RetrievalMode } from '../../shared/api/types'
import { LearnBanner } from '../../shared/components/LearnBanner'
import { useSound } from '../../shared/sound/useSound'
import { EvidenceList } from '../retrieval/components/EvidenceList'
import { GatewayLabSandbox } from './components/GatewayLabSandbox'
import { GroundedAnswerView } from './components/GroundedAnswerView'
import { SseStreamTimeline } from './components/SseStreamTimeline'
import {
  GATEWAY_GUIDED_PROMPTS,
  OFFLINE_DEMO_EVENTS,
  OFFLINE_DEMO_QUERY,
  type SseCapturedFrame,
} from './gatewaySim'

const retrievalModes: RetrievalMode[] = ['hybrid', 'dense', 'sparse', 'reranked']

function summarizeFrame(event: GatewayEvent): string {
  if (event.type === 'retrieval') {
    return `${event.evidence.length} ${event.mode} passages retrieved (${Math.round(event.timings_ms.retrieval ?? 0)} ms)`
  }
  if (event.type === 'text') {
    return `Text delta emitted (${event.text.length} chars)`
  }
  if (event.type === 'complete') {
    return `${event.provider_id}/${event.model_id} finished · ${event.usage.total_tokens ?? 'unknown'} tokens`
  }
  return `${event.category}: ${event.message}`
}

export function AiGatewayPage() {
  const [catalog, setCatalog] = useState<GatewayCatalog | null>(null)
  const [providerId, setProviderId] = useState('')
  const [modelId, setModelId] = useState('')
  const [query, setQuery] = useState('What were Apple’s total net sales in fiscal year 2024?')
  const [ticker, setTicker] = useState('')
  const [mode, setMode] = useState<RetrievalMode>('hybrid')
  const [answer, setAnswer] = useState('')
  const [evidence, setEvidence] = useState<Evidence[]>([])
  const [metadata, setMetadata] = useState<Extract<GatewayEvent, { type: 'complete' }> | null>(null)
  const [retrievalMs, setRetrievalMs] = useState<number | null>(null)
  const [streaming, setStreaming] = useState(false)
  const [error, setError] = useState('')
  const [showLab, setShowLab] = useState(true)
  const [frames, setFrames] = useState<SseCapturedFrame[]>([])
  const [highlightedChunkId, setHighlightedChunkId] = useState<string | null>(null)
  const controllerRef = useRef<AbortController | null>(null)
  const streamStartRef = useRef<number>(0)
  const { playClick, playSuccess, playError, playToggle } = useSound()
  const selectedProvider =
    catalog?.providers.find((provider) => provider.provider_id === providerId) ?? null

  useEffect(() => {
    let active = true
    getGatewayCatalog()
      .then((next) => {
        if (!active) return
        setCatalog(next)
        const initial =
          next.providers.find(
            (provider) => provider.provider_id === next.default_provider && provider.ready,
          ) ??
          next.providers.find((provider) => provider.ready) ??
          next.providers[0]
        if (initial) {
          setProviderId(initial.provider_id)
          setModelId(initial.configured_model || initial.models[0] || '')
        }
      })
      .catch((cause) => {
        if (active)
          setError(
            cause instanceof Error ? cause.message : 'Provider settings could not be loaded.',
          )
      })
    return () => {
      active = false
      controllerRef.current?.abort()
    }
  }, [])

  function handleEvent(event: GatewayEvent) {
    const elapsedMs = streamStartRef.current
      ? Math.max(0, Math.round(performance.now() - streamStartRef.current))
      : 0
    const summary = summarizeFrame(event)
    setFrames((current) => [
      ...current,
      {
        id: current.length + 1,
        type: event.type,
        elapsedMs,
        summary,
        payload: event,
      },
    ])

    if (event.type === 'retrieval') {
      setEvidence(event.evidence)
      setRetrievalMs(event.timings_ms.retrieval ?? null)
    } else if (event.type === 'text') setAnswer((current) => current + event.text)
    else if (event.type === 'complete') {
      setMetadata(event)
      playSuccess()
    } else if (event.type === 'error') {
      setError(`${event.category}: ${event.message}`)
      playError()
    }
  }

  function resetStreamState() {
    setError('')
    setAnswer('')
    setEvidence([])
    setMetadata(null)
    setRetrievalMs(null)
    setFrames([])
    setHighlightedChunkId(null)
    streamStartRef.current = performance.now()
  }

  async function submit() {
    if (!selectedProvider?.ready || !query.trim() || !modelId) return
    const controller = new AbortController()
    controllerRef.current = controller
    setStreaming(true)
    resetStreamState()
    try {
      await streamResearchChat(
        {
          query,
          provider_id: providerId,
          model_id: modelId,
          mode,
          filters: ticker.trim() ? { ticker: ticker.trim().toUpperCase() } : {},
          top_k: 6,
          max_output_tokens: 800,
        },
        handleEvent,
        controller.signal,
      )
    } catch (cause) {
      if (!controller.signal.aborted) {
        setError(cause instanceof Error ? cause.message : 'Research chat failed.')
        playError()
      }
    } finally {
      if (controllerRef.current === controller) controllerRef.current = null
      setStreaming(false)
    }
  }

  function loadOfflineDemo() {
    playClick()
    setQuery(OFFLINE_DEMO_QUERY)
    setTicker('AAPL')
    setMode('hybrid')
    resetStreamState()
    for (const demoEvent of OFFLINE_DEMO_EVENTS) {
      handleEvent(demoEvent)
    }
  }

  function handleSelectChunk(chunkId: string) {
    setHighlightedChunkId(chunkId)
    const target = document.getElementById(`evidence-${chunkId}`)
    if (typeof target?.scrollIntoView === 'function') {
      target.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }

  function chooseProvider(value: string) {
    playClick()
    setProviderId(value)
    const provider = catalog?.providers.find((item) => item.provider_id === value)
    setModelId(provider?.configured_model || provider?.models[0] || '')
  }

  return (
    <>
      <div className="eyebrow">
        <span className="eyebrow-line" /> AI GATEWAY <span>MULTI-PROVIDER STREAMING</span>
      </div>
      <div className="intro">
        <div>
          <h1>
            Ask with evidence.
            <br />
            <em>Trace every answer.</em>
          </h1>
          <p>
            Experiment with failover and double-billing guards, estimate model costs, or stream
            grounded answers with verified citations.
          </p>
        </div>
        <div className="snapshot">
          <small>PROVIDER BOUNDARY</small>
          <b>{selectedProvider?.label ?? 'Loading…'}</b>
          <small className="snapshot-id">Credentials stay in the API environment</small>
        </div>
      </div>
      <LearnBanner
        conceptTag="AI GATEWAY LAB"
        title="How Multi-Provider Streaming Prevents Lock-In & Double-Billing"
        summary="FinSight routes Ollama, OpenAI, Anthropic, and Gemini behind one ChatGateway interface. Filing passages stream in an initial `retrieval` SSE frame before tokens begin, `uncertain_outcome` timeouts block blind retries so users aren’t double-billed, and missing provider usage is reported honestly."
        takeaways={[
          'Pre-token deterministic errors (`rate_limit`) safely retry up to `AI_MAX_ATTEMPTS` before switching to `AI_FALLBACK_PROVIDER`.',
          'In-flight timeouts set `uncertain_outcome=true` and refuse silent retries; mid-stream drops never stitch two models together.',
          'Every `[ID chunk_id]` inline citation is cross-checked against retrieved chunks rather than trusted blindly.',
        ]}
        codeRefs={[
          { label: 'gateway.py', path: 'src/finsight/llm/gateway.py' },
          { label: 'types.py', path: 'src/finsight/llm/types.py' },
          { label: 'pricing.yaml', path: 'configs/pricing.yaml' },
        ]}
      />
      <motion.section
        className="eval-playground"
        aria-label="Interactive AI Gateway Lab"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2, ease: 'easeOut' }}
      >
        <div className="playground-header">
          <div>
            <div className="panel-label">
              <span>SANDBOX</span> FAILOVER POLICY &amp; TOKEN COST LAB
            </div>
            <p className="corpus-sub">
              Simulate rate-limit failovers and double-billing timeout guards, or estimate query
              costs across configured models offline.
            </p>
          </div>
          <button
            type="button"
            className="corpus-toggle-btn"
            aria-expanded={showLab}
            onClick={() => {
              const next = !showLab
              playToggle(next)
              setShowLab(next)
            }}
          >
            {showLab ? 'Hide gateway lab' : 'Open gateway lab'}
          </button>
        </div>
        {showLab && <GatewayLabSandbox />}
      </motion.section>
      {error && (
        <div className="notice error" role="alert">
          <b>Research request status</b>
          <span>{error}</span>
        </div>
      )}
      <section className="search-panel gateway-settings" aria-label="AI gateway settings">
        <div className="panel-label">
          <span>01</span> PROVIDER AND RETRIEVAL SETTINGS
        </div>
        <div className="gateway-controls">
          <label>
            PROVIDER
            <select
              aria-label="AI provider"
              value={providerId}
              onChange={(event) => chooseProvider(event.target.value)}
            >
              {(catalog?.providers ?? []).map((provider) => (
                <option key={provider.provider_id} value={provider.provider_id}>
                  {provider.label}
                  {provider.ready ? '' : ' · unavailable'}
                </option>
              ))}
            </select>
          </label>
          <label>
            MODEL
            <select
              aria-label="AI model"
              value={modelId}
              onChange={(event) => {
                playClick()
                setModelId(event.target.value)
              }}
              disabled={!selectedProvider?.models.length}
            >
              {(selectedProvider?.models ?? []).map((model) => (
                <option key={model} value={model}>
                  {model}
                </option>
              ))}
            </select>
          </label>
          <label>
            RETRIEVAL
            <select
              aria-label="Chat retrieval mode"
              value={mode}
              onChange={(event) => {
                playClick()
                setMode(event.target.value as RetrievalMode)
              }}
            >
              {retrievalModes.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>
          <label>
            TICKER FILTER
            <input
              aria-label="Chat ticker filter"
              value={ticker}
              maxLength={12}
              placeholder="Any issuer"
              onChange={(event) => setTicker(event.target.value.toUpperCase())}
            />
          </label>
        </div>
        {selectedProvider && (
          <p
            className={`provider-status ${selectedProvider.ready ? 'ready' : 'offline'}`}
            role="status"
          >
            {selectedProvider.status}
          </p>
        )}
        {!catalog?.providers.length && (
          <p className="loading-state" role="status">
            Loading configured AI providers…
          </p>
        )}
        <div className="guided-presets-row" role="group" aria-label="Guided financial prompts">
          <small>GUIDED PROMPTS:</small>
          {GATEWAY_GUIDED_PROMPTS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              className="facet-pill"
              onClick={() => {
                playClick()
                setQuery(preset.query)
                setTicker(preset.ticker)
                setMode(preset.mode)
              }}
            >
              {preset.label}
            </button>
          ))}
        </div>
        <label className="chat-query-label" htmlFor="research-query">
          YOUR RESEARCH QUESTION
        </label>
        <textarea
          id="research-query"
          rows={3}
          value={query}
          onChange={(event) => setQuery(event.target.value)}
          placeholder="Ask a question grounded in company filings…"
        />
        <div className="gateway-submit-row">
          <span>Generation includes retrieved evidence and exact source IDs.</span>
          <div className="gateway-submit-actions">
            <button
              type="button"
              className="secondary-button"
              disabled={streaming}
              onClick={loadOfflineDemo}
            >
              Load offline demo stream
            </button>
            {streaming ? (
              <button
                type="button"
                className="secondary-button"
                onClick={() => controllerRef.current?.abort()}
              >
                Stop response
              </button>
            ) : (
              <button
                type="button"
                className="run-button"
                disabled={!selectedProvider?.ready || !query.trim() || !modelId}
                onClick={submit}
              >
                Retrieve and answer <span aria-hidden="true">↗</span>
              </button>
            )}
          </div>
        </div>
      </section>
      {(answer || streaming || metadata) && (
        <section className="answer-panel" aria-label="Research answer">
          <div className="panel-label">
            <span>02</span> STREAMED RESPONSE
          </div>
          {answer ? (
            <GroundedAnswerView
              answer={answer}
              evidence={evidence}
              highlightedChunkId={highlightedChunkId}
              onSelectChunk={handleSelectChunk}
            />
          ) : (
            <p className="loading-state" role="status">
              Retrieving evidence and connecting to the selected model…
            </p>
          )}
          {streaming && (
            <span className="stream-indicator" role="status">
              Generating response…
            </span>
          )}
          <SseStreamTimeline frames={frames} />
          {metadata && (
            <div className="usage-panel">
              <div>
                <small>PROVIDER / MODEL</small>
                <b>
                  {metadata.provider_id} · {metadata.model_id}
                </b>
              </div>
              <div>
                <small>TOKEN USAGE ({metadata.usage.provenance})</small>
                <b>
                  {metadata.usage.input_tokens ?? '—'} in · {metadata.usage.output_tokens ?? '—'}{' '}
                  out · {metadata.usage.total_tokens ?? '—'} total
                </b>
              </div>
              <div>
                <small>COST ({metadata.cost.provenance})</small>
                <b>
                  {metadata.cost.amount == null
                    ? 'Unavailable'
                    : `${metadata.cost.currency ?? ''} ${metadata.cost.amount}`}
                </b>
                <small>
                  {metadata.cost.price_table_version ?? 'No configured rate for this model'}
                </small>
              </div>
              {retrievalMs != null && (
                <div>
                  <small>RETRIEVAL</small>
                  <b>{retrievalMs.toFixed(0)} ms</b>
                </div>
              )}
            </div>
          )}
          {!!metadata?.attempts.length && (
            <details className="attempt-details">
              <summary>{metadata.attempts.length} provider attempt(s)</summary>
              {metadata.attempts.map((attempt, index) => (
                <p key={`${attempt.provider_id}-${index}`}>
                  {attempt.provider_id}/{attempt.model_id} · {attempt.outcome} ·{' '}
                  {attempt.duration_ms.toFixed(0)} ms
                </p>
              ))}
            </details>
          )}
        </section>
      )}
      {!!evidence.length && (
        <section className="cited-evidence">
          <div className="evidence-head">
            <div>
              <div className="panel-label">
                <span>03</span> SOURCE EVIDENCE
              </div>
              <p>These are the passages supplied to the model as context.</p>
            </div>
          </div>
          <EvidenceList evidence={evidence} highlightedChunkId={highlightedChunkId} />
        </section>
      )}
      <footer>
        <span>FINSIGHT AI GATEWAY</span>
        <span>Usage and cost remain explicitly unknown when providers do not report them</span>
      </footer>
    </>
  )
}
