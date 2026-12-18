import { useEffect, useState, type FormEvent } from 'react'
import { motion } from 'framer-motion'
import {
  cancelAgentRun,
  createAgentRun,
  getAgentRun,
  getGatewayCatalog,
} from '../../shared/api/client'
import type { AgentRun, AgentWorkflow, GatewayCatalog } from '../../shared/api/types'
import { LearnBanner } from '../../shared/components/LearnBanner'
import { useSound } from '../../shared/sound/useSound'
import { AGENT_GUIDED_PRESETS } from './agentSim'
import { AgentWalkthroughSandbox } from './components/AgentWalkthroughSandbox'
import { StateMachineVisualizer } from './components/StateMachineVisualizer'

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
  const [lastIdempotencyKey, setLastIdempotencyKey] = useState('')
  const [catalog, setCatalog] = useState<GatewayCatalog | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [showSandbox, setShowSandbox] = useState(true)
  const { playClick, playSuccess, playError, playToggle } = useSound()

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
    const idemKey = crypto.randomUUID()
    setLastIdempotencyKey(idemKey)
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
        idemKey,
      )
      setRun(created)
      if (created.status === 'failed') playError()
      else playSuccess()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Could not start the agent run.')
      playError()
    } finally {
      setBusy(false)
    }
  }

  async function cancel() {
    if (run) {
      playClick()
      setRun(await cancelAgentRun(run.run_id))
    }
  }

  const providers = catalog?.providers ?? []
  return (
    <div className="agent-runtime-page">
      <div className="eyebrow">
        <span className="eyebrow-line" /> AGENT RUNTIME <span>CONTROLLED WORKFLOWS</span>
      </div>
      <div className="intro">
        <div>
          <h1>
            Research with <em>guardrails.</em>
          </h1>
          <p>
            Explore bounded agent transitions and deterministic Python tools interactively, or run
            real workflows backed by PostgreSQL &amp; Redis.
          </p>
        </div>
        <div className="snapshot">
          <small>AVAILABLE AI PROVIDERS</small>
          <b>{providers.filter((provider) => provider.ready).length}</b>
        </div>
      </div>
      <LearnBanner
        conceptTag="AGENT RUNTIME LAB"
        title="How Bounded State Machines Tame Agent Reliability"
        summary="Rather than letting an LLM write arbitrary loops, FinSight steps strictly through validated states (`queued` -> `running` -> `retrieving` -> `synthesizing` -> terminal) under hard ceilings (`<= 4` company scopes, `<= 12` steps, `<= 300s`). Math runs inside pure Python calculators, zero-evidence queries abstain honestly, and Idempotency-Keys prevent duplicate execution."
        takeaways={[
          'State transitions are checked by `_ALLOWED_TRANSITIONS` — completed, cancelled, or failed runs cannot mutate again.',
          'Tool allowlisting (`ALLOWED_TOOLS`) restricts runs strictly to read-only filing search and financial calculators.',
          'Dual-company comparison queries each issuer separately so large tickers never starve smaller ones.',
        ]}
        codeRefs={[
          { label: 'engine.py', path: 'src/finsight/runtime/engine.py' },
          { label: 'financial_calculator.py', path: 'src/finsight/tools/financial_calculator.py' },
          { label: 'postgres_store.py', path: 'src/finsight/runtime/postgres_store.py' },
        ]}
      />
      <motion.section
        className="eval-playground"
        aria-label="Interactive Agent Runtime Lab"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2, ease: 'easeOut' }}
      >
        <div className="playground-header">
          <div>
            <div className="panel-label">
              <span>SANDBOX</span> STATE MACHINE WALKTHROUGH &amp; CALCULATOR TOOLS
            </div>
            <p className="corpus-sub">
              Step through 4 real agent execution patterns offline, or test FinSight’s Python math
              and tool allowlist rules directly.
            </p>
          </div>
          <button
            type="button"
            className="corpus-toggle-btn"
            aria-expanded={showSandbox}
            onClick={() => {
              const next = !showSandbox
              playToggle(next)
              setShowSandbox(next)
            }}
          >
            {showSandbox ? 'Hide agent lab' : 'Open agent lab'}
          </button>
        </div>
        {showSandbox && <AgentWalkthroughSandbox />}
      </motion.section>
      <section className="search-panel" aria-labelledby="agent-run-heading">
        <div className="panel-label" id="agent-run-heading">
          <span>01</span> CONFIGURE A BOUNDED RUN
        </div>
        <div className="guided-presets-row" role="group" aria-label="Guided workflow presets">
          <small>WORKFLOW PRESETS:</small>
          {AGENT_GUIDED_PRESETS.map((preset) => (
            <button
              key={preset.id}
              type="button"
              className="facet-pill"
              onClick={() => {
                playClick()
                setWorkflow(preset.workflow)
                setTickers(preset.tickers)
                setCalculation(preset.calculation)
                setStartValue(preset.startValue)
                setEndValue(preset.endValue)
                setQuery(preset.query)
              }}
            >
              {preset.label}
            </button>
          ))}
        </div>
        <form onSubmit={start}>
          <label>
            Workflow
            <select
              aria-label="Agent workflow"
              value={workflow}
              onChange={(event) => {
                playClick()
                setWorkflow(event.target.value as AgentWorkflow)
              }}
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
              onChange={(event) => {
                playToggle(event.target.checked)
                setCalculation(event.target.checked)
              }}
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
                {lastIdempotencyKey && (
                  <span className="snapshot-chip">Idempotency-Key: {lastIdempotencyKey}</span>
                )}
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
            <StateMachineVisualizer
              currentStatus={run.status}
              trace={run.trace}
              stepsUsed={run.trace.length}
              maxSteps={8}
            />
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
        memory when unset) with full tenant isolation per organization.
      </p>
    </div>
  )
}
