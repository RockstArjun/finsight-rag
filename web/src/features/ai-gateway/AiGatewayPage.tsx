import { useEffect, useRef, useState } from 'react'
import { getGatewayCatalog, streamResearchChat } from '../../shared/api/client'
import type { Evidence, GatewayCatalog, GatewayEvent, RetrievalMode } from '../../shared/api/types'
import { EvidenceList } from '../retrieval/components/EvidenceList'

const retrievalModes: RetrievalMode[] = ['hybrid', 'dense', 'sparse', 'reranked']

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
  const controllerRef = useRef<AbortController | null>(null)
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
    if (event.type === 'retrieval') {
      setEvidence(event.evidence)
      setRetrievalMs(event.timings_ms.retrieval ?? null)
    } else if (event.type === 'text') setAnswer((current) => current + event.text)
    else if (event.type === 'complete') setMetadata(event)
    else if (event.type === 'error') setError(`${event.category}: ${event.message}`)
  }

  async function submit() {
    if (!selectedProvider?.ready || !query.trim() || !modelId) return
    const controller = new AbortController()
    controllerRef.current = controller
    setStreaming(true)
    setError('')
    setAnswer('')
    setEvidence([])
    setMetadata(null)
    setRetrievalMs(null)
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
      if (!controller.signal.aborted)
        setError(cause instanceof Error ? cause.message : 'Research chat failed.')
    } finally {
      if (controllerRef.current === controller) controllerRef.current = null
      setStreaming(false)
    }
  }

  function chooseProvider(value: string) {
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
            Choose a configured model, retrieve filing passages, and stream an answer with its
            source trail.
          </p>
        </div>
        <div className="snapshot">
          <small>PROVIDER BOUNDARY</small>
          <b>{selectedProvider?.label ?? 'Loading…'}</b>
          <small className="snapshot-id">Credentials stay in the API environment</small>
        </div>
      </div>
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
              onChange={(event) => setModelId(event.target.value)}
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
              onChange={(event) => setMode(event.target.value as RetrievalMode)}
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
      </section>
      {(answer || streaming || metadata) && (
        <section className="answer-panel" aria-label="Research answer">
          <div className="panel-label">
            <span>02</span> STREAMED RESPONSE
          </div>
          {answer ? (
            <div className="answer-text" aria-live="polite">
              {answer}
            </div>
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
          <EvidenceList evidence={evidence} />
        </section>
      )}
      <footer>
        <span>FINSIGHT AI GATEWAY</span>
        <span>Usage and cost remain explicitly unknown when providers do not report them</span>
      </footer>
    </>
  )
}
