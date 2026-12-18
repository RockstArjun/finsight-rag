import { useEffect, useState, type FormEvent } from 'react'
import { motion } from 'framer-motion'
import {
  getObservabilitySummary,
  getObservabilityTrace,
  getObservabilityTraceOtlp,
  listObservabilityTraces,
  purgeTelemetry,
  updateAlertThresholds,
} from '../../shared/api/client'
import type {
  ObservabilitySummary,
  Principal,
  TelemetryTrace,
  TraceDetail,
} from '../../shared/api/types'
import { LearnBanner } from '../../shared/components/LearnBanner'
import { useSound } from '../../shared/sound/useSound'
import { ObservabilityLabSandbox } from './components/ObservabilityLabSandbox'
import { SpanWaterfallChart } from './components/SpanWaterfallChart'

export function ObservabilityPage({
  authEnabled,
  principal,
}: {
  authEnabled: boolean
  principal: Principal | null
}) {
  const canRead = !authEnabled || principal?.role === 'analyst' || principal?.role === 'admin'
  const isAdmin = !authEnabled || principal?.role === 'admin'

  const [hours, setHours] = useState(24)
  const [statusFilter, setStatusFilter] = useState('')
  const [opFilter, setOpFilter] = useState('')
  const [corrFilter, setCorrFilter] = useState('')
  const [summary, setSummary] = useState<ObservabilitySummary | null>(null)
  const [traces, setTraces] = useState<TelemetryTrace[]>([])
  const [selectedDetail, setSelectedDetail] = useState<TraceDetail | null>(null)
  const [otlpJson, setOtlpJson] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const [refreshTick, setRefreshTick] = useState(0)

  const [maxP95, setMaxP95] = useState('5000')
  const [maxErrorRate, setMaxErrorRate] = useState('10')
  const [maxFallbackRate, setMaxFallbackRate] = useState('25')
  const [minCitationCov, setMinCitationCov] = useState('50')
  const [maxDailyCost, setMaxDailyCost] = useState('50')
  const [retentionDays, setRetentionDays] = useState('30')
  const [showLab, setShowLab] = useState(true)
  const { playClick, playSuccess, playError, playToggle } = useSound()

  useEffect(() => {
    if (!canRead) return
    let cancelled = false
    async function load() {
      try {
        const [nextSummary, nextTraces] = await Promise.all([
          getObservabilitySummary(hours),
          listObservabilityTraces({
            limit: 50,
            status: statusFilter || undefined,
            operation: opFilter || undefined,
            correlation_id: corrFilter.trim() || undefined,
          }),
        ])
        if (cancelled) return
        setError(null)
        setSummary(nextSummary)
        setTraces(nextTraces)
        setMaxP95(String(nextSummary.thresholds.max_p95_latency_ms))
        setMaxErrorRate(String(nextSummary.thresholds.max_error_rate_pct))
        setMaxFallbackRate(String(nextSummary.thresholds.max_fallback_rate_pct))
        setMinCitationCov(String(nextSummary.thresholds.min_citation_coverage_pct))
        setMaxDailyCost(String(nextSummary.thresholds.max_daily_cost_usd))
        setRetentionDays(String(nextSummary.thresholds.retention_days))
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : 'Unable to load observability data.')
        }
      }
    }
    void load()
    return () => {
      cancelled = true
    }
  }, [canRead, corrFilter, hours, opFilter, refreshTick, statusFilter])

  if (!canRead) {
    return (
      <section className="page-section">
        <p className="eyebrow">AI OBSERVABILITY &amp; TRACING</p>
        <h1 className="hero-title">
          Trace &amp; telemetry <em>access restricted</em>
        </h1>
        <div className="panel">
          <p className="muted-copy">
            Observability traces and alert telemetry require the <code>analyst</code> or{' '}
            <code>admin</code> role.
          </p>
        </div>
      </section>
    )
  }

  async function handleInspectTrace(traceId: string) {
    playClick()
    setError(null)
    setOtlpJson(null)
    try {
      const detail = await getObservabilityTrace(traceId)
      setSelectedDetail(detail)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load trace spans.')
      playError()
    }
  }

  async function handleLoadOtlp(traceId: string) {
    playClick()
    setError(null)
    try {
      const otlp = await getObservabilityTraceOtlp(traceId)
      setOtlpJson(JSON.stringify(otlp, null, 2))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to export OTLP payload.')
      playError()
    }
  }

  async function handleSaveThresholds(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setNotice(null)
    try {
      await updateAlertThresholds({
        max_p95_latency_ms: Number(maxP95),
        max_error_rate_pct: Number(maxErrorRate),
        max_fallback_rate_pct: Number(maxFallbackRate),
        min_citation_coverage_pct: Number(minCitationCov),
        max_daily_cost_usd: Number(maxDailyCost),
        retention_days: Number(retentionDays),
      })
      setNotice('Alert thresholds and retention policy updated.')
      playSuccess()
      setRefreshTick((t) => t + 1)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save alert thresholds.')
      playError()
    }
  }

  async function handlePurge() {
    setError(null)
    setNotice(null)
    try {
      const res = await purgeTelemetry()
      setNotice(`Purged ${res.purged_count} expired trace(s) before ${res.cutoff}.`)
      setSelectedDetail(null)
      setOtlpJson(null)
      playSuccess()
      setRefreshTick((t) => t + 1)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to purge telemetry.')
      playError()
    }
  }

  const maxStageMs = Math.max(1, ...Object.values(summary?.stage_avg_ms ?? {}))

  return (
    <section className="page-section">
      <p className="eyebrow">AI OBSERVABILITY &amp; TRACING</p>
      <div className="admin-header">
        <div>
          <h1 className="hero-title">
            End-to-end <em>traces &amp; health</em>
          </h1>
          <p className="hero-sub">
            Correlate HTTP requests through retrieval, reranking, workflow steps, provider retries,
            and citation validation without logging secrets or raw prompts.
          </p>
        </div>
        <div className="obs-controls">
          <select
            aria-label="Window hours"
            value={hours}
            onChange={(e) => setHours(Number(e.target.value))}
          >
            <option value={1}>Last 1 hour</option>
            <option value={24}>Last 24 hours</option>
            <option value={168}>Last 7 days</option>
          </select>
          <button
            type="button"
            className="secondary-button"
            onClick={() => setRefreshTick((t) => t + 1)}
          >
            Refresh telemetry
          </button>
        </div>
      </div>

      {error && (
        <div className="error-banner" role="alert">
          {error}
        </div>
      )}
      {notice && (
        <div className="info-banner" role="status">
          {notice}
        </div>
      )}

      <LearnBanner
        conceptTag="OBSERVABILITY LAB"
        title="How OpenTelemetry Spans, Redaction & Citation Validation Protect Quality"
        summary="Production AI tracing records exact timing breakdown across retrieval, reranking, LLM providers, and citation validation (`citation_validator.py`), while `sanitize_telemetry_attributes` drops secrets, tokens, DSNs, and raw user prompts before persisting to PostgreSQL or exporting OTLP JSON to Jaeger."
        takeaways={[
          'Query text is never stored in trace tables—only a non-reversible 12-char SHA-256 fingerprint + character count.',
          'Every `[ID chunk_id]` citation inside an AI response is verified against actually retrieved passages (`citation_coverage`).',
          'SLA alerts trigger deterministically when p95 latency, error rate, fallback rate, cost, or missing citations cross org thresholds.',
        ]}
        codeRefs={[
          { label: 'context.py', path: 'src/finsight/observability/context.py' },
          {
            label: 'citation_validator.py',
            path: 'src/finsight/observability/citation_validator.py',
          },
          { label: 'redaction.py', path: 'src/finsight/observability/redaction.py' },
        ]}
      />

      <motion.section
        className="eval-playground"
        aria-label="Interactive AI Observability Lab"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2, ease: 'easeOut' }}
      >
        <div className="playground-header">
          <div>
            <div className="panel-label">
              <span>SANDBOX</span> CITATION VALIDATOR, PII REDACTION &amp; WATERFALL
            </div>
            <p className="corpus-sub">
              Test `[ID ...]` citation validation rules, inspect redacted secret keys, or explore
              multi-span OTel Gantt traces offline.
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
            {showLab ? 'Hide observability lab' : 'Open observability lab'}
          </button>
        </div>
        {showLab && <ObservabilityLabSandbox />}
      </motion.section>

      {summary && summary.alerts.length > 0 && (
        <div className="alert-stack" role="region" aria-label="Active alerts">
          {summary.alerts.map((alert) => (
            <div key={alert.metric} className={`alert-banner ${alert.severity}`}>
              <strong>{alert.severity.toUpperCase()}</strong> · {alert.message}
            </div>
          ))}
        </div>
      )}

      {summary && (
        <>
          <div className="metric-grid">
            <div className="metric-box">
              <span>Total traces</span>
              <strong>{summary.total_traces}</strong>
              <small className="muted-copy">Errors: {summary.error_rate_pct}%</small>
            </div>
            <div className="metric-box">
              <span>Latency p50 / p95</span>
              <strong>
                {summary.p50_latency_ms} / {summary.p95_latency_ms} ms
              </strong>
              <small className="muted-copy">Avg: {summary.avg_latency_ms} ms</small>
            </div>
            <div className="metric-box">
              <span>Retries / Fallback</span>
              <strong>
                {summary.retry_count} / {summary.fallback_rate_pct}%
              </strong>
              <small className="muted-copy">Fallbacks: {summary.fallback_count}</small>
            </div>
            <div className="metric-box">
              <span>Tokens / Est. cost</span>
              <strong>
                {summary.total_tokens.toLocaleString()} / ${summary.total_cost_usd.toFixed(4)}
              </strong>
              <small className="muted-copy">
                Citation cov: {summary.avg_citation_coverage_pct}% (invalid:{' '}
                {summary.invalid_citation_count})
              </small>
            </div>
          </div>

          <div className="panel">
            <p className="panel-label">STAGE LATENCY BREAKDOWN (AVG MS)</p>
            {Object.keys(summary.stage_avg_ms).length === 0 ? (
              <p className="muted-copy">No stage spans recorded inside this window yet.</p>
            ) : (
              <div className="stage-bars">
                {Object.entries(summary.stage_avg_ms).map(([stage, ms]) => (
                  <div key={stage} className="stage-row">
                    <span className="stage-name">{stage}</span>
                    <div className="stage-track">
                      <motion.div
                        className="stage-fill"
                        initial={{ scaleX: 0 }}
                        animate={{ scaleX: Math.min(1, Math.max(0.03, ms / maxStageMs)) }}
                        transition={{ duration: 0.24, ease: 'easeOut' }}
                        style={{ transformOrigin: 'left center', width: '100%' }}
                      />
                    </div>
                    <span className="stage-ms">{ms.toFixed(1)} ms</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}

      <div className="panel">
        <p className="panel-label">TRACE EXPLORER ({traces.length})</p>
        <div className="admin-form-row obs-filter-row">
          <label>
            <span>STATUS</span>
            <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
              <option value="">All</option>
              <option value="ok">ok</option>
              <option value="error">error</option>
              <option value="cancelled">cancelled</option>
            </select>
          </label>
          <label>
            <span>OPERATION</span>
            <select value={opFilter} onChange={(e) => setOpFilter(e.target.value)}>
              <option value="">All</option>
              <option value="retrieval.search">retrieval.search</option>
              <option value="gateway.chat">gateway.chat</option>
              <option value="agent.run">agent.run</option>
            </select>
          </label>
          <label>
            <span>CORRELATION ID</span>
            <input
              value={corrFilter}
              onChange={(e) => setCorrFilter(e.target.value)}
              placeholder="Filter by X-Correlation-ID"
            />
          </label>
        </div>

        {traces.length === 0 ? (
          <p className="muted-copy">
            No traces recorded yet. Run a search, chat, or agent workflow.
          </p>
        ) : (
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Operation</th>
                  <th>Status</th>
                  <th>Duration</th>
                  <th>Tokens</th>
                  <th>Cost</th>
                  <th>Citations</th>
                  <th>Correlation ID</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {traces.map((trace) => (
                  <tr key={trace.trace_id}>
                    <td>
                      <code>{trace.operation}</code>
                      {trace.fallback_used && <span className="pill-badge">fallback</span>}
                    </td>
                    <td>{trace.status}</td>
                    <td>{trace.duration_ms.toFixed(1)} ms</td>
                    <td>{trace.total_tokens}</td>
                    <td>${trace.cost_usd.toFixed(4)}</td>
                    <td>
                      {trace.citation_count} valid / {trace.invalid_citation_count} invalid
                    </td>
                    <td>
                      <code>{trace.correlation_id.slice(0, 12)}</code>
                    </td>
                    <td>
                      <button
                        type="button"
                        className="secondary-button"
                        onClick={() => void handleInspectTrace(trace.trace_id)}
                      >
                        Inspect spans
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {selectedDetail && (
        <div className="panel" aria-label="Trace waterfall">
          <div className="admin-actions-cell">
            <p className="panel-label">
              SPAN WATERFALL · TRACE <code>{selectedDetail.trace.trace_id.slice(0, 16)}</code>
            </p>
            <button
              type="button"
              className="secondary-button"
              onClick={() => void handleLoadOtlp(selectedDetail.trace.trace_id)}
            >
              View OTLP JSON
            </button>
          </div>
          <SpanWaterfallChart
            spans={selectedDetail.spans}
            totalDurationMs={selectedDetail.trace.duration_ms}
          />
          <div className="admin-table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Span</th>
                  <th>Kind</th>
                  <th>Status</th>
                  <th>Duration</th>
                  <th>Attributes</th>
                </tr>
              </thead>
              <tbody>
                {selectedDetail.spans.map((span) => (
                  <tr key={span.span_id}>
                    <td>
                      <code>{span.name}</code>
                    </td>
                    <td>{span.kind}</td>
                    <td>{span.status}</td>
                    <td>{span.duration_ms.toFixed(1)} ms</td>
                    <td>
                      <code className="mono-code">{JSON.stringify(span.attributes)}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {otlpJson && <pre className="otlp-json">{otlpJson}</pre>}
        </div>
      )}

      {isAdmin && (
        <form className="panel admin-form" onSubmit={handleSaveThresholds}>
          <p className="panel-label">ALERT THRESHOLDS &amp; RETENTION</p>
          <div className="admin-form-row">
            <label>
              <span>MAX P95 LATENCY (MS)</span>
              <input
                type="number"
                min={1}
                step="any"
                value={maxP95}
                onChange={(e) => setMaxP95(e.target.value)}
              />
            </label>
            <label>
              <span>MAX ERROR RATE (%)</span>
              <input
                type="number"
                min={0}
                max={100}
                step="any"
                value={maxErrorRate}
                onChange={(e) => setMaxErrorRate(e.target.value)}
              />
            </label>
            <label>
              <span>MAX FALLBACK RATE (%)</span>
              <input
                type="number"
                min={0}
                max={100}
                step="any"
                value={maxFallbackRate}
                onChange={(e) => setMaxFallbackRate(e.target.value)}
              />
            </label>
            <label>
              <span>MIN CITATION COV (%)</span>
              <input
                type="number"
                min={0}
                max={100}
                step="any"
                value={minCitationCov}
                onChange={(e) => setMinCitationCov(e.target.value)}
              />
            </label>
            <label>
              <span>MAX DAILY COST (USD)</span>
              <input
                type="number"
                min={0}
                step="any"
                value={maxDailyCost}
                onChange={(e) => setMaxDailyCost(e.target.value)}
              />
            </label>
            <label>
              <span>RETENTION (DAYS)</span>
              <input
                type="number"
                min={1}
                value={retentionDays}
                onChange={(e) => setRetentionDays(e.target.value)}
              />
            </label>
          </div>
          <div className="admin-actions-cell">
            <button type="submit" className="run-button">
              Save thresholds
            </button>
            <button type="button" className="secondary-button" onClick={() => void handlePurge()}>
              Purge expired telemetry
            </button>
          </div>
        </form>
      )}
    </section>
  )
}
