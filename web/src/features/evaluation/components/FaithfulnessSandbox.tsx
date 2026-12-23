import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useSound } from '../../../shared/sound/useSound'
import {
  DEFAULT_FAITHFULNESS_EVIDENCE,
  FAITHFULNESS_PRESETS,
  type ClaimAuditStatus,
  type FaithfulnessPresetKey,
  evaluateFaithfulness,
} from '../faithfulnessSim'

const STATUS_LABEL: Record<ClaimAuditStatus, { label: string; tone: string }> = {
  supported: { label: 'Supported', tone: 'grade-3' },
  numeric_mismatch: { label: 'Numeric mismatch', tone: 'grade-0' },
  invalid_citation: { label: 'Invalid [ID]', tone: 'grade-0' },
  uncited: { label: 'Uncited claim', tone: 'grade-1' },
}

export function FaithfulnessSandbox() {
  const [preset, setPreset] = useState<FaithfulnessPresetKey>('grounded')
  const [answerText, setAnswerText] = useState(FAITHFULNESS_PRESETS.grounded.answer)
  const [collapsed, setCollapsed] = useState(false)
  const { playClick, playToggle } = useSound()

  const audit = useMemo(
    () => evaluateFaithfulness(answerText, DEFAULT_FAITHFULNESS_EVIDENCE),
    [answerText],
  )

  const selectPreset = (key: FaithfulnessPresetKey) => {
    playClick()
    setPreset(key)
    setAnswerText(FAITHFULNESS_PRESETS[key].answer)
  }

  return (
    <motion.section
      className="evaluation-panel"
      aria-labelledby="faithfulness-heading"
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2, ease: 'easeOut' }}
    >
      <div className="playground-header">
        <div>
          <div className="panel-label" id="faithfulness-heading">
            <span>05</span> FAITHFULNESS &amp; NUMERIC FACT-CHECK SANDBOX (OFFLINE PARITY)
          </div>
          <p>
            Beyond checking if <code>[ID chunk_id]</code> exists: edit dollar figures or citations
            below to see how deterministic claim &amp; magnitude verification catches subtle LLM
            number hallucinations in real time.
          </p>
        </div>
        <button
          type="button"
          className="secondary-button"
          onClick={() => {
            const next = !collapsed
            playToggle(next)
            setCollapsed(next)
          }}
        >
          {collapsed ? 'Show fact-checker' : 'Hide fact-checker'}
        </button>
      </div>

      {!collapsed && (
        <div className="playground-body">
          <div className="playground-toolbar">
            <div className="playground-presets" role="group" aria-label="Faithfulness presets">
              {(Object.keys(FAITHFULNESS_PRESETS) as FaithfulnessPresetKey[]).map((key) => (
                <button
                  key={key}
                  type="button"
                  className={`facet-pill ${preset === key ? 'active' : ''}`}
                  onClick={() => selectPreset(key)}
                >
                  {FAITHFULNESS_PRESETS[key].label}
                </button>
              ))}
            </div>
            <p className="playground-caption">{FAITHFULNESS_PRESETS[preset].caption}</p>
          </div>

          <div className="playground-grid">
            <div className="playground-slots">
              <label className="review-notes" style={{ marginTop: 0 }}>
                <span>CANDIDATE ANSWER TO AUDIT</span>
                <textarea
                  aria-label="Candidate answer for faithfulness audit"
                  rows={4}
                  value={answerText}
                  onChange={(event) => setAnswerText(event.target.value)}
                />
              </label>

              <div className="faithfulness-evidence-box">
                <div className="panel-label">GROUND-TRUTH EVIDENCE CHUNKS</div>
                {DEFAULT_FAITHFULNESS_EVIDENCE.map((ev) => (
                  <div key={ev.chunk_id} className="faithfulness-evidence-item">
                    <code>[ID {ev.chunk_id}]</code>
                    <span>{ev.label}</span>
                    <p>{ev.text}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="playground-metrics">
              <div className="playground-metric-card">
                <span>FAITHFULNESS</span>
                <strong data-testid="faithfulness-score">
                  {(audit.faithfulness_score * 100).toFixed(0)}%
                </strong>
                <small>
                  {audit.supported_claim_count} / {audit.total_claim_count} claims verified
                </small>
              </div>
              <div className="playground-metric-card">
                <span>NUMERIC ACCURACY</span>
                <strong data-testid="faithfulness-numeric-accuracy">
                  {(audit.numeric_accuracy * 100).toFixed(0)}%
                </strong>
                <small>
                  {audit.hallucinated_numbers.length > 0
                    ? `Flagged: ${audit.hallucinated_numbers.join(', ')}`
                    : 'All magnitudes match evidence scale'}
                </small>
              </div>
              <div className="playground-metric-card">
                <span>CITATION VALIDITY</span>
                <strong data-testid="faithfulness-citation-coverage">
                  {(audit.citation_coverage * 100).toFixed(0)}%
                </strong>
                <small>
                  {audit.valid_citation_count} valid · {audit.invalid_citation_count} unknown
                </small>
              </div>

              <div className="faithfulness-claim-list">
                <div className="panel-label">SENTENCE-BY-SENTENCE CLAIM AUDIT</div>
                {audit.claims.length === 0 ? (
                  <p className="eval-note">
                    {audit.abstention_detected
                      ? 'Explicit abstention detected — safely refused without fabricating figures.'
                      : 'Enter a sentence above to inspect claim verification.'}
                  </p>
                ) : (
                  audit.claims.map((claim, idx) => {
                    const meta = STATUS_LABEL[claim.status]
                    return (
                      <div
                        key={`${idx}-${claim.status}`}
                        className={`faithfulness-claim ${meta.tone}`}
                      >
                        <div className="faithfulness-claim-head">
                          <strong>Claim #{idx + 1}</strong>
                          <span className="faithfulness-status-pill">{meta.label}</span>
                        </div>
                        <p>{claim.sentence}</p>
                        {claim.mismatched_numbers.length > 0 && (
                          <small>
                            Mismatched values: <code>{claim.mismatched_numbers.join(', ')}</code>
                          </small>
                        )}
                        {claim.unknown_ids.length > 0 && (
                          <small>
                            Unknown citation IDs: <code>{claim.unknown_ids.join(', ')}</code>
                          </small>
                        )}
                      </div>
                    )
                  })
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </motion.section>
  )
}
