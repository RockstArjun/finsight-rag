import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useSound } from '../../../shared/sound/useSound'
import { explainPlaygroundSlots, type PlaygroundSlot, type RelevanceGrade } from '../metricsMath'

type PresetKey = 'perfect' | 'buried' | 'rescued'

const GRADE_META: Record<RelevanceGrade, { label: string; short: string; toneClass: string }> = {
  0: { label: 'Not relevant', short: 'Noise', toneClass: 'grade-0' },
  1: { label: 'Background context', short: 'Context', toneClass: 'grade-1' },
  2: { label: 'Partial support', short: 'Partial', toneClass: 'grade-2' },
  3: { label: 'Directly answers', short: 'Direct', toneClass: 'grade-3' },
}

const PRESETS: Record<
  PresetKey,
  {
    label: string
    caption: string
    totalRelevant: number
    slots: PlaygroundSlot[]
  }
> = {
  perfect: {
    label: 'Perfect Rank #1',
    caption: 'Strongest evidence lands first — Recall@5 = 1.000, MRR = 1.000, nDCG@5 = 1.000.',
    totalRelevant: 3,
    slots: [
      {
        id: 'slot_a',
        title: 'Consolidated Net Sales Table',
        source: 'AAPL 10-K · Item 8',
        grade: 3,
      },
      {
        id: 'slot_b',
        title: 'Services vs Products Revenue Breakdown',
        source: 'AAPL 10-K · Note 2',
        grade: 2,
      },
      { id: 'slot_c', title: 'Macro Currency Commentary', source: 'AAPL 10-K · Item 7', grade: 1 },
      {
        id: 'slot_d',
        title: 'Share Repurchase Authorization Boilerplate',
        source: 'AAPL 10-Q',
        grade: 0,
      },
      {
        id: 'slot_e',
        title: 'Trademark Litigation Summary',
        source: 'AAPL 10-K · Item 3',
        grade: 0,
      },
    ],
  },
  buried: {
    label: 'Buried Answer (#4)',
    caption: 'Relevant passages sit below noise at #4/#5 — coverage survives, MRR drops to 0.250.',
    totalRelevant: 3,
    slots: [
      {
        id: 'slot_d',
        title: 'Share Repurchase Authorization Boilerplate',
        source: 'AAPL 10-Q',
        grade: 0,
      },
      {
        id: 'slot_e',
        title: 'Trademark Litigation Summary',
        source: 'AAPL 10-K · Item 3',
        grade: 0,
      },
      {
        id: 'slot_f',
        title: 'Forward-Looking Safe Harbor Disclosure',
        source: 'AAPL 10-K',
        grade: 0,
      },
      {
        id: 'slot_a',
        title: 'Consolidated Net Sales Table',
        source: 'AAPL 10-K · Item 8',
        grade: 3,
      },
      {
        id: 'slot_b',
        title: 'Services vs Products Revenue Breakdown',
        source: 'AAPL 10-K · Note 2',
        grade: 2,
      },
    ],
  },
  rescued: {
    label: 'Reranker Rescue',
    caption:
      'Cross-encoder lifts the Grade-3 chunk from #4 to #1 while one corpus fact remains outside Top 5.',
    totalRelevant: 3,
    slots: [
      {
        id: 'slot_a',
        title: 'Consolidated Net Sales Table',
        source: 'AAPL 10-K · Item 8',
        grade: 3,
      },
      {
        id: 'slot_d',
        title: 'Share Repurchase Authorization Boilerplate',
        source: 'AAPL 10-Q',
        grade: 0,
      },
      {
        id: 'slot_b',
        title: 'Services vs Products Revenue Breakdown',
        source: 'AAPL 10-K · Note 2',
        grade: 2,
      },
      {
        id: 'slot_e',
        title: 'Trademark Litigation Summary',
        source: 'AAPL 10-K · Item 3',
        grade: 0,
      },
      {
        id: 'slot_f',
        title: 'Forward-Looking Safe Harbor Disclosure',
        source: 'AAPL 10-K',
        grade: 0,
      },
    ],
  },
}

const GRADE_CHOICES: RelevanceGrade[] = [0, 1, 2, 3]

function formatScore(value: number | null): string {
  return value === null ? '—' : value.toFixed(3)
}

export function MetricPlayground() {
  const [presetKey, setPresetKey] = useState<PresetKey>('buried')
  const [slots, setSlots] = useState<PlaygroundSlot[]>(() => PRESETS.buried.slots)
  const [corpusRelevant, setCorpusRelevant] = useState<number>(PRESETS.buried.totalRelevant)
  const [showFormulaMath, setShowFormulaMath] = useState(false)
  const { playClick, playToggle } = useSound()

  const breakdown = useMemo(
    () => explainPlaygroundSlots(slots, corpusRelevant, 5),
    [slots, corpusRelevant],
  )

  function applyPreset(key: PresetKey) {
    playClick()
    setPresetKey(key)
    setSlots(PRESETS[key].slots.map((slot) => ({ ...slot })))
    setCorpusRelevant(PRESETS[key].totalRelevant)
  }

  function moveSlot(index: number, delta: -1 | 1) {
    const target = index + delta
    if (target < 0 || target >= slots.length) return
    playClick()
    setSlots((current) => {
      const next = [...current]
      const [moved] = next.splice(index, 1)
      next.splice(target, 0, moved)
      return next
    })
  }

  function updateGrade(index: number, grade: RelevanceGrade) {
    playClick()
    setSlots((current) => current.map((slot, idx) => (idx === index ? { ...slot, grade } : slot)))
  }

  return (
    <motion.div
      className="playground-body"
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: 'easeOut' }}
    >
      <div className="playground-toolbar">
        <div className="playground-presets" role="group" aria-label="Playground ranking scenarios">
          {(Object.keys(PRESETS) as PresetKey[]).map((key) => (
            <button
              key={key}
              type="button"
              className={`facet-pill ${presetKey === key ? 'active' : ''}`}
              aria-pressed={presetKey === key}
              onClick={() => applyPreset(key)}
            >
              {PRESETS[key].label}
            </button>
          ))}
        </div>

        <div className="corpus-relevant-stepper">
          <span>Known relevant chunks in corpus:</span>
          <div className="stepper-controls">
            <button
              type="button"
              aria-label="Decrease relevant chunks in corpus"
              disabled={corpusRelevant <= Math.max(1, breakdown.foundRelevant)}
              onClick={() => {
                playClick()
                setCorpusRelevant((value) => Math.max(1, breakdown.foundRelevant, value - 1))
              }}
            >
              −
            </button>
            <strong aria-live="polite">{breakdown.effectiveTotalRelevant}</strong>
            <button
              type="button"
              aria-label="Increase relevant chunks in corpus"
              disabled={corpusRelevant >= 8}
              onClick={() => {
                playClick()
                setCorpusRelevant((value) =>
                  Math.min(8, Math.max(value, breakdown.foundRelevant) + 1),
                )
              }}
            >
              +
            </button>
          </div>
        </div>
      </div>

      <p className="playground-caption">{PRESETS[presetKey].caption}</p>

      <div className="playground-grid">
        <div className="playground-slots" aria-label="Simulated top 5 retrieved passages">
          {slots.map((slot, index) => (
            <div className={`playground-slot ${GRADE_META[slot.grade].toneClass}`} key={slot.id}>
              <div className="slot-rank-col">
                <span className="slot-rank-badge">#{index + 1}</span>
                <div className="slot-move-buttons">
                  <button
                    type="button"
                    aria-label={`Move rank ${index + 1} up`}
                    disabled={index === 0}
                    onClick={() => moveSlot(index, -1)}
                  >
                    ↑
                  </button>
                  <button
                    type="button"
                    aria-label={`Move rank ${index + 1} down`}
                    disabled={index === slots.length - 1}
                    onClick={() => moveSlot(index, 1)}
                  >
                    ↓
                  </button>
                </div>
              </div>

              <div className="slot-info">
                <b>{slot.title}</b>
                <small>{slot.source}</small>
              </div>

              <div className="grade-pills" role="group" aria-label={`Grade for rank ${index + 1}`}>
                {GRADE_CHOICES.map((grade) => (
                  <button
                    key={grade}
                    type="button"
                    className={`grade-pill ${GRADE_META[grade].toneClass} ${slot.grade === grade ? 'selected' : ''}`}
                    aria-pressed={slot.grade === grade}
                    title={`${grade} · ${GRADE_META[grade].label}`}
                    onClick={() => updateGrade(index, grade)}
                  >
                    <span>{grade}</span>
                    <small>{GRADE_META[grade].short}</small>
                  </button>
                ))}
              </div>
            </div>
          ))}
        </div>

        <div className="playground-metrics" aria-label="Live retrieval metric scores">
          <div className="playground-metric-card">
            <div className="metric-card-top">
              <div>
                <small>RECALL@5 · COVERAGE</small>
                <strong>Did top 5 catch everything?</strong>
              </div>
              <b data-testid="playground-recall5">{formatScore(breakdown.recallAt5)}</b>
            </div>
            <div className="metric-bar-track">
              <motion.div
                className="metric-bar-fill"
                initial={false}
                animate={{ scaleX: breakdown.recallAt5 ?? 0 }}
                transition={{ duration: 0.24, ease: 'easeOut' }}
              />
            </div>
            <p className="metric-formula-line">
              {breakdown.recallAt5 === null
                ? 'Grade at least one slot > 0 to compute Recall@5.'
                : `${breakdown.foundRelevant} found in Top 5 ÷ ${breakdown.effectiveTotalRelevant} relevant in corpus = ${breakdown.recallAt5.toFixed(3)}`}
            </p>
          </div>

          <div className="playground-metric-card">
            <div className="metric-card-top">
              <div>
                <small>MRR · FIRST ANSWER SPEED</small>
                <strong>How high is the #1 hit?</strong>
              </div>
              <b data-testid="playground-mrr">{formatScore(breakdown.mrr)}</b>
            </div>
            <div className="metric-bar-track">
              <motion.div
                className="metric-bar-fill"
                initial={false}
                animate={{ scaleX: breakdown.mrr ?? 0 }}
                transition={{ duration: 0.24, ease: 'easeOut' }}
              />
            </div>
            <p className="metric-formula-line">
              {breakdown.mrr === null
                ? 'No positive grades yet.'
                : breakdown.firstRelevantRank === null
                  ? 'No relevant passage in Top 5 -> MRR = 0.000.'
                  : `First relevant passage is Rank #${breakdown.firstRelevantRank} -> 1 ÷ ${breakdown.firstRelevantRank} = ${breakdown.mrr.toFixed(3)}`}
            </p>
          </div>

          <div className="playground-metric-card">
            <div className="metric-card-top">
              <div>
                <small>nDCG@5 · GRADED RANK QUALITY</small>
                <strong>Do higher grades beat lower grades early?</strong>
              </div>
              <b data-testid="playground-ndcg5">{formatScore(breakdown.ndcgAt5)}</b>
            </div>
            <div className="metric-bar-track">
              <motion.div
                className="metric-bar-fill"
                initial={false}
                animate={{ scaleX: breakdown.ndcgAt5 ?? 0 }}
                transition={{ duration: 0.24, ease: 'easeOut' }}
              />
            </div>
            <p className="metric-formula-line">
              {breakdown.ndcgAt5 === null
                ? 'No positive grades yet.'
                : `DCG ${breakdown.dcg.toFixed(3)} ÷ Ideal DCG ${breakdown.idcg.toFixed(3)} = ${breakdown.ndcgAt5.toFixed(3)}`}
            </p>

            <button
              type="button"
              className="secondary-button formula-toggle-btn"
              onClick={() => {
                const next = !showFormulaMath
                playToggle(next)
                setShowFormulaMath(next)
              }}
            >
              {showFormulaMath ? 'Hide formula math' : 'Show formula math'}
            </button>

            {showFormulaMath && (
              <div className="formula-trace">
                <code>gain(r) = (2^grade - 1) / log2(rank + 1)</code>
                <div className="formula-terms-grid">
                  {breakdown.dcgTerms.map((term) => (
                    <span key={term.rank}>
                      #{term.rank} (g={term.grade}): {term.numerator} / {term.discount.toFixed(2)} ={' '}
                      <b>{term.contribution.toFixed(3)}</b>
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </motion.div>
  )
}
