import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useSound } from '../../../shared/sound/useSound'
import {
  CITATION_PRESETS,
  CITATION_SANDBOX_EVIDENCE,
  DEMO_WATERFALL_SCENARIOS,
  SAMPLE_LEAKY_ATTRIBUTES,
  sanitizeTelemetryPreview,
  validateCitations,
} from '../observabilitySim'
import { SpanWaterfallChart } from './SpanWaterfallChart'

type ObsTab = 'citations' | 'redaction'

export function ObservabilityLabSandbox() {
  const [tab, setTab] = useState<ObsTab>('citations')
  const [presetId, setPresetId] = useState('grounded')
  const [answerText, setAnswerText] = useState(CITATION_PRESETS[0].text)
  const [demoWaterfallId, setDemoWaterfallId] = useState<string>(DEMO_WATERFALL_SCENARIOS[0].id)
  const { playClick } = useSound()

  const citationResult = useMemo(
    () =>
      validateCitations(
        answerText,
        CITATION_SANDBOX_EVIDENCE.map((item) => item.chunk_id),
      ),
    [answerText],
  )
  const redactionResult = useMemo(() => sanitizeTelemetryPreview(SAMPLE_LEAKY_ATTRIBUTES), [])
  const activeScenario =
    DEMO_WATERFALL_SCENARIOS.find((s) => s.id === demoWaterfallId) ?? DEMO_WATERFALL_SCENARIOS[0]

  return (
    <motion.div
      className="lab-sandbox-body"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: 'easeOut' }}
    >
      <div className="lab-tab-row" role="tablist" aria-label="Observability learning tabs">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'citations'}
          className={`facet-pill ${tab === 'citations' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('citations')
          }}
        >
          Citation Validator Sandbox
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'redaction'}
          className={`facet-pill ${tab === 'redaction' ? 'active' : ''}`}
          onClick={() => {
            playClick()
            setTab('redaction')
          }}
        >
          PII Redaction &amp; Waterfall
        </button>
      </div>

      {tab === 'citations' ? (
        <div className="citation-validator-box">
          <div className="playground-toolbar">
            <div className="playground-presets" role="group" aria-label="Citation audit presets">
              {CITATION_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  className={`facet-pill ${presetId === preset.id ? 'active' : ''}`}
                  aria-pressed={presetId === preset.id}
                  onClick={() => {
                    playClick()
                    setPresetId(preset.id)
                    setAnswerText(preset.text)
                  }}
                >
                  {preset.label}
                </button>
              ))}
            </div>
            <span className="snapshot-chip">
              Retrieved context pool: {citationResult.evidenceCount} chunk IDs
            </span>
          </div>

          <div className="citation-evidence-pool">
            {CITATION_SANDBOX_EVIDENCE.map((ev) => (
              <span className="citation-chip verified" key={ev.chunk_id}>
                {ev.chunk_id} · {ev.label}
              </span>
            ))}
          </div>

          <label className="chat-query-label" htmlFor="obs-citation-input">
            SAMPLE AI ANSWER TO VALIDATE (EDIT `[ID ...]` MARKERS LIVE)
          </label>
          <textarea
            id="obs-citation-input"
            aria-label="Sample AI answer to validate"
            rows={2}
            value={answerText}
            onChange={(event) => {
              setPresetId('custom')
              setAnswerText(event.target.value)
            }}
          />

          <div className="citation-audit-score">
            <div className="metric-card-top">
              <div>
                <small>CITATION_COVERAGE · PARSER OUTPUT</small>
                <strong>
                  {citationResult.validIds.length} valid / {citationResult.unknownIds.length}{' '}
                  invalid
                </strong>
              </div>
              <b data-testid="citation-cov-score">{(citationResult.coverage * 100).toFixed(1)}%</b>
            </div>
            <div className="metric-bar-track" aria-hidden="true">
              <motion.div
                className={`metric-bar-fill ${citationResult.unknownIds.length === 0 && citationResult.coverage === 1 ? 'winner' : ''}`}
                initial={false}
                animate={{ scaleX: citationResult.coverage }}
                transition={{ duration: 0.22, ease: 'easeOut' }}
              />
            </div>
            <div className="citation-chips">
              {citationResult.validIds.map((id) => (
                <span className="citation-chip verified" key={id}>
                  ✓ valid: {id}
                </span>
              ))}
              {citationResult.unknownIds.map((id) => (
                <span className="citation-chip unverified" key={id}>
                  ! unknown / hallucinated: {id}
                </span>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="redaction-and-waterfall">
          <div className="redaction-split" aria-label="Telemetry PII redaction comparison">
            <div className="redaction-pane">
              <div className="panel-label">
                <span>BEFORE</span> RAW ATTRIBUTES (WITH SECRETS / PROMPTS)
              </div>
              <pre className="redaction-pre">
                {JSON.stringify(SAMPLE_LEAKY_ATTRIBUTES, null, 2)}
              </pre>
            </div>
            <div className="redaction-pane sanitized">
              <div className="panel-label">
                <span>AFTER</span> sanitize_telemetry_attributes()
              </div>
              <pre className="redaction-pre">
                {JSON.stringify(redactionResult.cleaned, null, 2)}
              </pre>
              <div className="stripped-keys-note">
                Dropped keys ({redactionResult.strippedKeys.length}):{' '}
                <code>{redactionResult.strippedKeys.join(', ')}</code>
              </div>
            </div>
          </div>

          <div className="demo-waterfall-wrap">
            <div
              className="playground-presets"
              role="group"
              aria-label="Demo trace waterfall scenarios"
            >
              {DEMO_WATERFALL_SCENARIOS.map((sc) => (
                <button
                  key={sc.id}
                  type="button"
                  className={`facet-pill ${demoWaterfallId === sc.id ? 'active' : ''}`}
                  aria-pressed={demoWaterfallId === sc.id}
                  onClick={() => {
                    playClick()
                    setDemoWaterfallId(sc.id)
                  }}
                >
                  {sc.label}
                </button>
              ))}
            </div>
            <p className="playground-caption">{activeScenario.summary}</p>
            <SpanWaterfallChart
              spans={activeScenario.spans}
              totalDurationMs={activeScenario.totalDurationMs}
            />
          </div>
        </div>
      )}
    </motion.div>
  )
}
