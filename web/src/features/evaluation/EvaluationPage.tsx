import { useEffect, useRef, useState } from 'react'
import { motion } from 'framer-motion'
import {
  getEvaluation,
  getEvaluationCandidates,
  getEvaluationJob,
  getEvaluationReport,
  listEvaluationQueries,
  saveEvaluationJudgments,
  startEvaluation,
} from '../../shared/api/client'
import type {
  Evaluation,
  EvaluationJob,
  EvaluationQuery,
  EvaluationReport,
  RetrievalMode,
  SearchResponse,
} from '../../shared/api/types'
import { LearnBanner } from '../../shared/components/LearnBanner'
import { useSound } from '../../shared/sound/useSound'
import { EvidenceList } from '../retrieval/components/EvidenceList'
import { BenchmarkVisualizer } from './components/BenchmarkVisualizer'
import { FaithfulnessSandbox } from './components/FaithfulnessSandbox'
import { GradingRubricCard } from './components/GradingRubricCard'
import { MetricPlayground } from './components/MetricPlayground'

const modes: RetrievalMode[] = ['dense', 'sparse', 'hybrid', 'reranked']
const statusLabel: Record<string, string> = {
  unreviewed_source_level_seed: 'Needs review',
  in_progress: 'Draft saved',
  reviewed_evidence: 'Reviewed',
  reviewed_no_relevant: 'No relevant evidence',
}

export function EvaluationPage() {
  const [queries, setQueries] = useState<EvaluationQuery[]>([])
  const [selectedId, setSelectedId] = useState('')
  const [coverage, setCoverage] = useState<Evaluation | null>(null)
  const [report, setReport] = useState<EvaluationReport | null>(null)
  const [job, setJob] = useState<EvaluationJob | null>(null)
  const [candidateResult, setCandidateResult] = useState<{
    queryId: string
    mode: RetrievalMode
    response: SearchResponse
  } | null>(null)
  const [candidateMode, setCandidateMode] = useState<RetrievalMode>('hybrid')
  const [reviewByQuery, setReviewByQuery] = useState<
    Record<string, { grades: Record<string, number>; notes: string }>
  >({})
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [showPlayground, setShowPlayground] = useState(true)
  const reviewSectionRef = useRef<HTMLElement | null>(null)
  const { playClick, playSuccess, playError, playToggle } = useSound()
  const selected = queries.find((item) => item.id === selectedId) ?? null
  const grades = selected ? (reviewByQuery[selected.id]?.grades ?? selected.judgments ?? {}) : {}
  const notes = selected ? (reviewByQuery[selected.id]?.notes ?? selected.notes ?? '') : ''
  const candidates =
    candidateResult?.queryId === selectedId && candidateResult.mode === candidateMode
      ? candidateResult.response
      : null
  const running = job?.status === 'queued' || job?.status === 'running'
  const allCandidatesLabeled =
    !!candidates && candidates.results.every((item) => Object.hasOwn(grades, item.chunk_id))

  useEffect(() => {
    let active = true
    Promise.all([
      listEvaluationQueries(),
      getEvaluation(),
      getEvaluationReport(),
      getEvaluationJob(),
    ])
      .then(([items, nextCoverage, nextReport, nextJob]) => {
        if (!active) return
        setQueries(items)
        setSelectedId(items[0]?.id ?? '')
        setCoverage(nextCoverage)
        setReport(nextReport)
        setJob(nextJob)
      })
      .catch((cause) => {
        if (active)
          setError(cause instanceof Error ? cause.message : 'Evaluation data could not be loaded.')
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    const item = queries.find((query) => query.id === selectedId)
    if (!item) return
    let active = true
    getEvaluationCandidates(item.id, candidateMode)
      .then((response) => {
        if (active) {
          setError('')
          setCandidateResult({ queryId: item.id, mode: candidateMode, response })
        }
      })
      .catch((cause) => {
        if (active) {
          setError(cause instanceof Error ? cause.message : 'Candidate retrieval failed.')
          playError()
        }
      })
    return () => {
      active = false
    }
  }, [queries, selectedId, candidateMode, playError])

  useEffect(() => {
    if (!running) return
    let active = true
    let timer: ReturnType<typeof setTimeout>
    const poll = async () => {
      try {
        const updated = await getEvaluationJob()
        if (!active) return
        setJob(updated)
        if (updated.status === 'complete') {
          const [nextCoverage, nextReport] = await Promise.all([
            getEvaluation(),
            getEvaluationReport(),
          ])
          if (active) {
            setCoverage(nextCoverage)
            setReport(nextReport)
          }
        } else if (updated.status === 'failed') setError(updated.error ?? 'Evaluation failed.')
        else timer = setTimeout(poll, 1500)
      } catch (cause) {
        if (active)
          setError(
            cause instanceof Error ? cause.message : 'Evaluation status could not be loaded.',
          )
      }
    }
    timer = setTimeout(poll, 1000)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [running])

  async function saveReview(complete: boolean) {
    if (!selected) return
    setBusy(true)
    setError('')
    try {
      const result = await saveEvaluationJudgments(selected.id, grades, complete, notes)
      setQueries((items) =>
        items.map((item) =>
          item.id === selected.id
            ? {
                ...item,
                judgment_status: result.judgment_status,
                qrel_count: result.qrel_count,
                draft_qrel_count: result.draft_qrel_count,
                judged_evidence_count: complete
                  ? Object.keys(grades).length
                  : item.judged_evidence_count,
                draft_judgment_count: Object.keys(grades).length,
                judgments: { ...grades },
              }
            : item,
        ),
      )
      setCoverage(await getEvaluation())
      playSuccess()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Review could not be saved.')
      playError()
    } finally {
      setBusy(false)
    }
  }

  async function runBenchmark() {
    setBusy(true)
    setError('')
    try {
      const nextJob = await startEvaluation(modes, 24)
      setJob(nextJob)
      playSuccess()
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Evaluation could not be started.')
      playError()
    } finally {
      setBusy(false)
    }
  }

  function handleInspectQuery(queryId: string) {
    setSelectedId(queryId)
    if (typeof reviewSectionRef.current?.scrollIntoView === 'function') {
      reviewSectionRef.current.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  return (
    <>
      <div className="eyebrow">
        <span className="eyebrow-line" /> BENCHMARKS <span>EVIDENCE EVALUATION</span>
      </div>
      <div className="intro">
        <div>
          <h1>
            Review the evidence.
            <br />
            <em>Measure retrieval.</em>
          </h1>
          <p>
            Experiment with ranking metrics interactively, grade real SEC passage candidates from
            0–3, and compare retrieval strategies side by side.
          </p>
        </div>
        <div className="snapshot">
          <small>REVIEW COVERAGE</small>
          <b>
            {coverage?.judged_query_count ?? 0}
            <span> / {coverage?.query_count ?? 0} queries</span>
          </b>
          <small className="snapshot-id">
            {coverage?.evidence_judgment_count ?? 0} evidence judgments
          </small>
        </div>
      </div>
      <LearnBanner
        conceptTag="EVALUATION LAB"
        title="How Retrieval Quality Is Measured Without Guessing"
        summary="Every RAG system makes tradeoffs between catching every clue (Recall), putting the best clue #1 (MRR), grading partial vs exact answers (nDCG), and speed (Latency). Draft reviews stay quarantined until finalized so unverified work never distorts published benchmarks."
        takeaways={[
          'Recall@K answers: what share of all known relevant passages in the corpus appeared in the top K results?',
          'MRR rewards placing the very first relevant passage near Rank #1 — cross-encoder reranking boosts MRR dramatically.',
          'nDCG@10 uses graded 0–3 judgments so a direct answer (3) beats faint context (1) at the top of the list.',
        ]}
        codeRefs={[
          { label: 'metrics.py', path: 'src/finsight/evaluation/metrics.py' },
          { label: 'review.py', path: 'src/finsight/evaluation/review.py' },
          { label: 'runner.py', path: 'src/finsight/evaluation/runner.py' },
        ]}
      />
      <motion.section
        className="eval-playground"
        aria-label="Interactive Metrics Playground"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2, ease: 'easeOut' }}
      >
        <div className="playground-header">
          <div>
            <div className="panel-label">
              <span>SANDBOX</span> INTERACTIVE METRIC PLAYGROUND
            </div>
            <p className="corpus-sub">
              Reorder passages (↑/↓) or toggle 0–3 grades to see Recall@5, MRR, and nDCG@5
              recalculate live using our exact Python evaluation formulas.
            </p>
          </div>
          <button
            type="button"
            className="corpus-toggle-btn"
            aria-expanded={showPlayground}
            onClick={() => {
              const next = !showPlayground
              playToggle(next)
              setShowPlayground(next)
            }}
          >
            {showPlayground ? 'Hide playground' : 'Open playground'}
          </button>
        </div>
        {showPlayground && <MetricPlayground />}
      </motion.section>
      {error && (
        <div role="alert" className="notice error">
          <b>Evaluation action failed</b>
          <span>{error}</span>
          {candidateMode !== 'sparse' && (
            <div className="notice-actions">
              <button
                type="button"
                className="facet-pill active"
                onClick={() => {
                  playClick()
                  setError('')
                  setCandidateMode('sparse')
                }}
              >
                Switch to BM25 (works without Ollama)
              </button>
            </div>
          )}
        </div>
      )}
      <section
        className="evaluation-workspace"
        ref={reviewSectionRef}
        aria-label="Human relevance review workspace"
      >
        <aside className="review-queue" aria-label="Evaluation query list">
          <div className="panel-label">
            <span>01</span> REVIEW QUERIES
          </div>
          <div className="review-query-list">
            {queries.map((query) => (
              <button
                type="button"
                key={query.id}
                className={`review-query ${selectedId === query.id ? 'selected' : ''}`}
                onClick={() => {
                  playClick()
                  setSelectedId(query.id)
                }}
              >
                <b>{query.question}</b>
                <span>{query.category.replaceAll('_', ' ')}</span>
                <small>{statusLabel[query.judgment_status] ?? query.judgment_status}</small>
              </button>
            ))}
          </div>
        </aside>
        <section className="review-detail" aria-label="Review query evidence">
          {!selected ? (
            <p>Loading evaluation questions…</p>
          ) : (
            <>
              <div className="review-detail-heading">
                <div>
                  <div className="panel-label">
                    <span>02</span> EVIDENCE TO JUDGE
                  </div>
                  <h2>{selected.question}</h2>
                  <p>
                    Expected filters:{' '}
                    {Object.entries(selected.filters ?? {})
                      .map(
                        ([key, value]) =>
                          `${key}: ${Array.isArray(value) ? value.join(', ') : value}`,
                      )
                      .join(' · ') || 'none'}
                  </p>
                </div>
                <label className="topk-control">
                  CANDIDATE MODE
                  <select
                    aria-label="Candidate retrieval mode"
                    value={candidateMode}
                    onChange={(event) => {
                      playClick()
                      setCandidateMode(event.target.value as RetrievalMode)
                    }}
                  >
                    {modes.map((mode) => (
                      <option key={mode} value={mode}>
                        {mode}
                      </option>
                    ))}
                  </select>
                </label>
              </div>
              {candidates && <EvidenceList evidence={candidates.results} />}
              {!candidates && (
                <p className="loading-state" role="status">
                  Loading candidate evidence…
                </p>
              )}
              {candidates ? (
                <div className="judgment-list">
                  <div className="panel-label">
                    <span>03</span> HUMAN RELEVANCE LABELS
                  </div>
                  <GradingRubricCard candidates={candidates.results} grades={grades} />
                  {candidates.results.map((item) => (
                    <label className="judgment-row" key={item.chunk_id}>
                      <span>
                        <b>{String(item.metadata.ticker ?? 'Filing evidence')}</b>
                        <small>{item.chunk_id}</small>
                      </span>
                      <select
                        aria-label={`Relevance for ${item.chunk_id}`}
                        value={grades[item.chunk_id] ?? ''}
                        onChange={(event) => {
                          playClick()
                          const raw = event.target.value
                          setReviewByQuery((current) => {
                            const nextGrades = {
                              ...(current[selected.id]?.grades ?? selected.judgments ?? {}),
                            }
                            if (raw === '') {
                              delete nextGrades[item.chunk_id]
                            } else {
                              nextGrades[item.chunk_id] = Number(raw)
                            }
                            return {
                              ...current,
                              [selected.id]: {
                                grades: nextGrades,
                                notes: current[selected.id]?.notes ?? selected.notes ?? '',
                              },
                            }
                          })
                        }}
                      >
                        <option value="">Not reviewed</option>
                        <option value="0">0 · Not relevant</option>
                        <option value="1">1 · Context</option>
                        <option value="2">2 · Partial support</option>
                        <option value="3">3 · Direct support</option>
                      </select>
                    </label>
                  ))}
                  <label className="review-notes">
                    Review notes
                    <textarea
                      rows={2}
                      maxLength={2000}
                      value={notes}
                      onChange={(event) =>
                        setReviewByQuery((current) => ({
                          ...current,
                          [selected.id]: {
                            grades: current[selected.id]?.grades ?? selected.judgments ?? {},
                            notes: event.target.value,
                          },
                        }))
                      }
                      placeholder="Optional notes on why this evidence is relevant…"
                    />
                  </label>
                  <div className="review-actions">
                    <button
                      type="button"
                      onClick={() => saveReview(false)}
                      disabled={busy}
                      className="secondary-button"
                    >
                      Save draft
                    </button>
                    <button
                      type="button"
                      onClick={() => saveReview(true)}
                      disabled={busy || !allCandidatesLabeled}
                      className="run-button"
                    >
                      Complete review
                    </button>
                    <span>
                      {Object.keys(grades).length} / {candidates.results.length} candidates labeled
                    </span>
                  </div>
                </div>
              ) : null}
            </>
          )}
        </section>
      </section>
      <motion.section
        className="evaluation-panel benchmark-panel"
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.22, ease: 'easeOut' }}
      >
        <div className="eval-title">
          <div>
            <div className="panel-label">
              <span>04</span> RETRIEVAL BENCHMARK
            </div>
            <p>
              Runs dense, BM25, hybrid, and reranked retrieval on the same snapshot and reviewed
              query set.
            </p>
            {report?.snapshot_id && (
              <span className="snapshot-chip">Snapshot: {report.snapshot_id}</span>
            )}
          </div>
          <button
            type="button"
            className="run-button"
            onClick={runBenchmark}
            disabled={busy || running}
          >
            {running ? 'Evaluation running…' : 'Run all modes'}
          </button>
        </div>
        {job && job.status !== 'idle' && (
          <div className="job-status" role="status">
            <b>
              {job.status === 'complete'
                ? 'Run complete'
                : job.status === 'failed'
                  ? 'Run failed'
                  : 'Run in progress'}
            </b>
            <span>
              {job.progress.completed} / {job.progress.total || '…'} query-mode runs
            </span>
            {job.snapshot_id && <code>{job.snapshot_id}</code>}
          </div>
        )}
        {report?.runs?.length ? (
          <BenchmarkVisualizer
            runs={report.runs}
            activeQueryId={selectedId}
            onSelectQuery={handleInspectQuery}
          />
        ) : (
          <div className="eval-note">{coverage?.message ?? 'No benchmark has been run.'}</div>
        )}
      </motion.section>
      <FaithfulnessSandbox />
      <footer>
        <span>FINSIGHT EVALUATION</span>
        <span>Only completed human judgments enter relevance metrics</span>
      </footer>
    </>
  )
}
