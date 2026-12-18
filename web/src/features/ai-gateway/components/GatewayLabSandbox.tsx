import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useSound } from '../../../shared/sound/useSound'
import {
  PRICING_TABLE_VERSION,
  estimateProviderCosts,
  simulateGatewayPolicy,
  type GatewayScenarioId,
} from '../gatewaySim'

type SandboxTab = 'failover' | 'pricing'

const SCENARIO_ORDER: { id: GatewayScenarioId; label: string }[] = [
  { id: 'happy_stream', label: 'Happy Grounded Stream' },
  { id: 'rate_limit_failover', label: 'Rate Limit -> Safe Fallback' },
  { id: 'timeout_billing_guard', label: 'Timeout (Double-Billing Guard)' },
  { id: 'mid_stream_disconnect', label: 'Mid-Stream Partial Abort' },
]

export function GatewayLabSandbox() {
  const [tab, setTab] = useState<SandboxTab>('failover')
  const [scenarioId, setScenarioId] = useState<GatewayScenarioId>('rate_limit_failover')
  const [maxAttempts, setMaxAttempts] = useState(2)
  const [fallbackEnabled, setFallbackEnabled] = useState(true)
  const [inputTokens, setInputTokens] = useState(4000)
  const [outputTokens, setOutputTokens] = useState(500)
  const { playClick, playToggle } = useSound()

  const sim = useMemo(
    () => simulateGatewayPolicy(scenarioId, maxAttempts, fallbackEnabled),
    [scenarioId, maxAttempts, fallbackEnabled],
  )
  const costs = useMemo(
    () => estimateProviderCosts(inputTokens, outputTokens),
    [inputTokens, outputTokens],
  )
  const maxTotalCost = useMemo(
    () => Math.max(...costs.map((c) => c.totalCostUsd), 0.00001),
    [costs],
  )

  return (
    <motion.div
      className="lab-sandbox-body"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: 'easeOut' }}
    >
      <div className="lab-tab-row" role="tablist" aria-label="AI Gateway simulator modes">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'failover'}
          className={`facet-pill ${tab === 'failover' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('failover')
          }}
        >
          Failover &amp; Retry Simulator
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'pricing'}
          className={`facet-pill ${tab === 'pricing' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('pricing')
          }}
        >
          Token &amp; Cost Estimator
        </button>
      </div>

      {tab === 'failover' ? (
        <div className="gateway-sim-panel">
          <div className="playground-toolbar">
            <div className="playground-presets" role="group" aria-label="Gateway policy scenarios">
              {SCENARIO_ORDER.map((item) => (
                <button
                  key={item.id}
                  type="button"
                  className={`facet-pill ${scenarioId === item.id ? 'active' : ''}`}
                  aria-pressed={scenarioId === item.id}
                  onClick={() => {
                    playClick()
                    setScenarioId(item.id)
                  }}
                >
                  {item.label}
                </button>
              ))}
            </div>

            <div className="sim-knobs">
              <div className="corpus-relevant-stepper">
                <span>AI_MAX_ATTEMPTS:</span>
                <div className="stepper-controls">
                  <button
                    type="button"
                    aria-label="Decrease max attempts"
                    disabled={maxAttempts <= 1}
                    onClick={() => {
                      playClick()
                      setMaxAttempts((v) => Math.max(1, v - 1))
                    }}
                  >
                    −
                  </button>
                  <strong>{maxAttempts}</strong>
                  <button
                    type="button"
                    aria-label="Increase max attempts"
                    disabled={maxAttempts >= 3}
                    onClick={() => {
                      playClick()
                      setMaxAttempts((v) => Math.min(3, v + 1))
                    }}
                  >
                    +
                  </button>
                </div>
              </div>

              <button
                type="button"
                className={`facet-pill ${fallbackEnabled ? 'active' : ''}`}
                aria-pressed={fallbackEnabled}
                onClick={() => {
                  const next = !fallbackEnabled
                  playToggle(next)
                  setFallbackEnabled(next)
                }}
              >
                Fallback: {fallbackEnabled ? 'ON (gemini)' : 'OFF'}
              </button>
            </div>
          </div>

          <div className="attempt-timeline" aria-label="Simulated provider attempt timeline">
            {sim.attempts.map((item) => (
              <div
                className={`attempt-card ${item.outcome}`}
                key={`${item.attempt}-${item.providerId}`}
              >
                <div className="attempt-card-head">
                  <span className="slot-rank-badge">Attempt #{item.attempt}</span>
                  <strong>
                    {item.providerId} / {item.modelId}
                  </strong>
                  <span
                    className={`attempt-outcome-pill ${item.outcome === 'success' ? 'ok' : 'err'}`}
                  >
                    {item.outcome === 'success'
                      ? `success · ${item.durationMs} ms`
                      : `${item.errorCategory ?? 'error'} · ${item.durationMs} ms`}
                  </span>
                </div>
                <p>{item.note}</p>
              </div>
            ))}
          </div>

          <div
            className={`guardrail-verdict ${
              sim.outcome === 'completed' ? 'ok' : sim.billingGuardTriggered ? 'warn' : 'err'
            }`}
          >
            <strong>
              Outcome: {sim.outcome.toUpperCase()}
              {sim.billingGuardTriggered ? ' · Billing Safety Lock' : ''}
              {sim.midStreamAborted ? ' · Stream Coherence Guard' : ''}
              {sim.fallbackTriggered ? ' · Recovered via Fallback' : ''}
            </strong>
            <span>{sim.ruleSummary}</span>
          </div>
        </div>
      ) : (
        <div className="gateway-cost-panel">
          <div className="playground-toolbar">
            <div className="cost-sliders">
              <label>
                INPUT TOKENS (CONTEXT + QUERY): <b>{inputTokens.toLocaleString()}</b>
                <input
                  type="range"
                  min={1000}
                  max={16000}
                  step={500}
                  value={inputTokens}
                  onChange={(event) => setInputTokens(Number(event.target.value))}
                />
              </label>
              <label>
                OUTPUT TOKENS (GENERATED ANSWER): <b>{outputTokens.toLocaleString()}</b>
                <input
                  type="range"
                  min={100}
                  max={2000}
                  step={100}
                  value={outputTokens}
                  onChange={(event) => setOutputTokens(Number(event.target.value))}
                />
              </label>
            </div>
            <span className="snapshot-chip">Rate sheet: {PRICING_TABLE_VERSION}</span>
          </div>

          <div className="cost-compare-grid" aria-label="Estimated provider cost comparison">
            {costs.map((entry) => {
              const barScale = entry.localOnly
                ? 0.04
                : Math.min(1, Math.max(0.06, entry.totalCostUsd / maxTotalCost))
              return (
                <div className="cost-bar-row" key={entry.providerId}>
                  <div className="cost-label">
                    <strong>{entry.label}</strong>
                    <small>
                      {entry.modelId} · ${entry.inputPerMillion.toFixed(2)} in / $
                      {entry.outputPerMillion.toFixed(2)} out per 1M
                    </small>
                  </div>
                  <div className="bench-bar-track" aria-hidden="true">
                    <motion.div
                      className={`bench-bar-fill ${entry.localOnly ? 'winner' : ''}`}
                      initial={false}
                      animate={{ scaleX: barScale }}
                      transition={{ duration: 0.24, ease: 'easeOut' }}
                    />
                  </div>
                  <div className="cost-figures">
                    <b>${entry.totalCostUsd.toFixed(5)} / query</b>
                    <small>${entry.costPer1kUsd.toFixed(2)} per 1k queries</small>
                  </div>
                </div>
              )
            })}
          </div>
          <p className="corpus-sub">
            In production, FinSight labels live usage honestly via <code>UsageProvenance</code> (
            <code>reported</code> vs <code>estimated</code> vs <code>unavailable</code>) so missing
            provider telemetry never invents fake dollars.
          </p>
        </div>
      )}
    </motion.div>
  )
}
