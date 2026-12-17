import { useEffect, useState, type FormEvent } from 'react'
import {
  cancelAgentRun,
  createAgentRun,
  getAgentRun,
  getGatewayCatalog,
} from '../../shared/api/client'
import type { AgentRun, AgentWorkflow, GatewayCatalog } from '../../shared/api/types'

const terminal = new Set(['completed', 'failed', 'cancelled'])

export function AgentRuntimePage() {
  const [workflow, setWorkflow] = useState<AgentWorkflow>('research')
  const [query, setQuery] = useState(
    'Summarize the company’s latest reported revenue and cite the filing evidence.',
  )
  const [tickers, setTickers] = useState('AAPL, MSFT')
  const [calculation, setCalculation] = useState(false)
  const [startValue, setStartValue] = useState('100')
  const [endValue, setEndValue] = useState('110')
  const [run, setRun] = useState<AgentRun | null>(null)
  const [catalog, setCatalog] = useState<GatewayCatalog | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    getGatewayCatalog()
      .then(setCatalog)
      .catch(() => setCatalog(null))
  }, [])

  const activeRunId = run?.run_id
  const activeRunStatus = run?.status
  useEffect(() => {
    if (!activeRunId || !activeRunStatus || terminal.has(activeRunStatus)) return
    const timer = window.setInterval(() => {
      getAgentRun(activeRunId)
        .then(setRun)
        .catch((cause) => setError(String(cause)))
    }, 1000)
    return () => window.clearInterval(timer)
  }, [activeRunId, activeRunStatus])

  async function start(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const scopes =
        workflow === 'comparison'
          ? tickers
              .split(',')
              .map((ticker) => ticker.trim())
              .filter(Boolean)
              .map((ticker) => ({ ticker }))
          : []
      const calculations = calculation
        ? [
            {
              tool: 'calculate_growth_rate',
              start_value: Number(startValue),
              end_value: Number(endValue),
            },
          ]
        : []
      const created = await createAgentRun(
        { workflow, query, scopes, calculations, max_steps: 8, deadline_seconds: 120, top_k: 5 },
        crypto.randomUUID(),
      )
      setRun(created)
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not start the agent run.')
    } finally {
      setBusy(false)
    }
  }

  async function cancel() {
    if (run) setRun(await cancelAgentRun(run.run_id))
  }

  const providers = catalog?.providers ?? []
  return (
    <div className="agent-runtime-page">
      <div className="eyebrow">
        <span className="eyebrow-line" /> MODULE 03 <span>CONTROLLED AGENT RUNTIME</span>
      </div>
      <div className="intro">
        <div>
          <h1>
            Research with <em>guardrails.</em>
          </h1>
          <p>See each approved tool call, evidence source, calculation, and workflow state.</p>
        </div>
        <div className="snapshot">
          <small>AVAILABLE AI PROVIDERS</small>
          <b>{providers.filter((provider) => provider.ready).length}</b>
        </div>
      </div>
      <section className="search-panel" aria-labelledby="agent-run-heading">
        <div className="panel-label" id="agent-run-heading">
          <span>01</span> CONFIGURE A BOUNDED RUN
        </div>
        <form onSubmit={start}>
          <label>
            Workflow
            <select
              aria-label="Agent workflow"
              value={workflow}
              onChange={(event) => setWorkflow(event.target.value as AgentWorkflow)}
            >
              <option value="research">Financial research</option>
              <option value="comparison">Filing comparison</option>
            </select>
          </label>
          <label className="agent-calculation-toggle">
            <input
              aria-label="Include deterministic growth calculation"
              type="checkbox"
              checked={calculation}
              onChange={(event) => setCalculation(event.target.checked)}
            />
            Include a deterministic growth calculation
          </label>
          {calculation && (
            <div className="agent-calculation-inputs">
              <label>
                Starting value
                <input
                  aria-label="Starting value"
                  inputMode="decimal"
                  value={startValue}
                  onChange={(event) => setStartValue(event.target.value)}
                />
              </label>
              <label>
                Ending value
                <input
                  aria-label="Ending value"
                  inputMode="decimal"
                  value={endValue}
                  onChange={(event) => setEndValue(event.target.value)}
                />
              </label>
            </div>
          )}
          {workflow === 'comparison' && (
            <label>
              Company tickers
              <input
                aria-label="Company tickers"
                value={tickers}
                onChange={(event) => setTickers(event.target.value)}
                placeholder="AAPL, MSFT"
              />
            </label>
          )}
          <label>
            Research question
            <textarea
              aria-label="Research question"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              rows={3}
              required
              maxLength={2000}
            />
          </label>
          <p className="helper-text">
            Read-only tools: filing retrieval and deterministic financial calculations. Maximum 8
            workflow steps, 5 passages per scope, and 120 seconds.
          </p>
          <button
            className="run-button"
            disabled={busy || (!!run && !terminal.has(run.status))}
            type="submit"
          >
            {busy ? 'Starting…' : 'Start research run'} ↗
          </button>
        </form>
      </section>
      {error && (
        <div role="alert" className="notice error">
          {error}
        </div>
      )}
      {run && (
        <>
          <section className="results-section" aria-labelledby="agent-state-heading">
            <div className="section-heading">
              <div>
                <div className="panel-label" id="agent-state-heading">
                  <span>02</span> EXECUTION TRACE
                </div>
                <p>
                  Run {run.run_id} · <b>{run.status}</b>
                </p>
              </div>
              {!terminal.has(run.status) && (
                <button className="secondary-button" onClick={cancel}>
                  Cancel run
                </button>
              )}
            </div>
            {run.error && (
              <div role="alert" className="notice error">
                {run.error}
              </div>
            )}
            <ol className="agent-trace">
              {run.trace.map((step) => (
                <li key={step.sequence}>
                  <b>{step.phase}</b>
                  <span>{step.detail}</span>
                </li>
              ))}
            </ol>
          </section>
          {run.calculations.length > 0 && (
            <section className="evidence-section">
              <div className="panel-label">
                <span>03</span> DETERMINISTIC CALCULATIONS
              </div>
              {run.calculations.map((item, index) => (
                <p key={index}>
                  {item.tool}: {item.result_percent.toFixed(2)}%
                </p>
              ))}
            </section>
          )}
          {run.answer && (
            <section className="search-panel">
              <div className="panel-label">
                <span>04</span> GROUNDED RESPONSE
              </div>
              <p className="agent-answer">{run.answer}</p>
            </section>
          )}
          {run.evidence.length > 0 && (
            <section className="results-section">
              <div className="panel-label">
                <span>05</span> EVIDENCE ({run.evidence.length})
              </div>
              {run.evidence.map((item) => (
                <article
                  className="evidence-card"
                  key={`${item.chunk_id}-${JSON.stringify(item.metadata)}`}
                >
                  <div className="evidence-body">
                    <div className="evidence-meta">
                      <b>{String(item.metadata.ticker ?? item.scope?.ticker ?? 'Filing')}</b>
                      <span>{String(item.metadata.doc_type ?? '')}</span>
                      <span>{String(item.metadata.fiscal_year ?? '')}</span>
                    </div>
                    <p>{item.text}</p>
                    <small>Evidence ID · {item.chunk_id}</small>
                  </div>
                </article>
              ))}
            </section>
          )}
        </>
      )}
      <p className="helper-text">
        Runs persist in PostgreSQL when AGENT_RUN_DATABASE_URL is configured (or stay in process
        memory when unset). User and tenant isolation remain planned for Module 4.
      </p>
    </div>
  )
}
