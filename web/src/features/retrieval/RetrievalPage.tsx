import { useState } from 'react'
import { search } from '../../shared/api/client'
import type { Filters, Health, RetrievalMode, SearchResponse } from '../../shared/api/types'
import { LearnBanner } from '../../shared/components/LearnBanner'
import { useLearnMode } from '../../shared/learn/useLearnMode'
import { useSound } from '../../shared/sound/useSound'
import { RETRIEVAL_LESSONS, type RetrievalLesson } from './lessons'
import { CompareControls, CompareView } from './components/CompareView'
import { CorpusExplorer } from './components/CorpusExplorer'
import { EvidenceList } from './components/EvidenceList'
import { QueryPanel } from './components/QueryPanel'
import { RetrievalPipelineDiagram } from './components/RetrievalPipelineDiagram'

export function RetrievalPage({ health }: { health: Health | null }) {
  const { learnMode } = useLearnMode()
  const { playClick, playSuccess, playError } = useSound()
  const [viewMode, setViewMode] = useState<'single' | 'compare'>('single')
  const [query, setQuery] = useState('Compare Apple and Microsoft revenue in fiscal year 2024')
  const [mode, setMode] = useState<RetrievalMode>('hybrid')
  const [compareA, setCompareA] = useState<RetrievalMode>('hybrid')
  const [compareB, setCompareB] = useState<RetrievalMode>('reranked')
  const [activeLessonId, setActiveLessonId] = useState<string>('')
  const [filters, setFilters] = useState<Filters>({})
  const [data, setData] = useState<SearchResponse | null>(null)
  const [compareResultA, setCompareResultA] = useState<SearchResponse | null>(null)
  const [compareResultB, setCompareResultB] = useState<SearchResponse | null>(null)
  const [error, setError] = useState('')
  const [errorA, setErrorA] = useState('')
  const [errorB, setErrorB] = useState('')
  const [busy, setBusy] = useState(false)
  const [expandContext, setExpandContext] = useState(false)
  const [topK, setTopK] = useState(8)

  async function executeSingle(
    targetQuery: string,
    targetMode: RetrievalMode,
    targetFilters: Filters,
    targetTopK: number,
    targetExpand: boolean,
  ) {
    setBusy(true)
    setError('')
    try {
      setData(await search(targetQuery, targetMode, targetFilters, targetTopK, targetExpand))
      playSuccess()
    } catch (cause) {
      setData(null)
      setError(cause instanceof Error ? cause.message : 'Search failed.')
      playError()
    } finally {
      setBusy(false)
    }
  }

  async function executeCompare(
    targetQuery: string,
    strategyA: RetrievalMode,
    strategyB: RetrievalMode,
    targetFilters: Filters,
    targetTopK: number,
    targetExpand: boolean,
  ) {
    setBusy(true)
    setError('')
    setErrorA('')
    setErrorB('')
    try {
      const [resA, resB] = await Promise.allSettled([
        search(targetQuery, strategyA, targetFilters, targetTopK, targetExpand),
        search(targetQuery, strategyB, targetFilters, targetTopK, targetExpand),
      ])
      if (resA.status === 'fulfilled') {
        setCompareResultA(resA.value)
      } else {
        setCompareResultA(null)
        setErrorA(resA.reason instanceof Error ? resA.reason.message : 'Strategy A failed.')
      }
      if (resB.status === 'fulfilled') {
        setCompareResultB(resB.value)
      } else {
        setCompareResultB(null)
        setErrorB(resB.reason instanceof Error ? resB.reason.message : 'Strategy B failed.')
      }
      if (resA.status === 'fulfilled' && resB.status === 'fulfilled') {
        playSuccess()
      } else if (resA.status === 'rejected' || resB.status === 'rejected') {
        playError()
      }
    } finally {
      setBusy(false)
    }
  }

  function runSearch() {
    if (viewMode === 'compare') {
      return executeCompare(query, compareA, compareB, filters, topK, expandContext)
    }
    return executeSingle(query, mode, filters, topK, expandContext)
  }

  function applyLesson(lesson: RetrievalLesson) {
    playClick()
    setActiveLessonId(lesson.id)
    setViewMode(lesson.viewMode)
    setQuery(lesson.query)
    setMode(lesson.mode)
    setCompareA(lesson.compareA)
    setCompareB(lesson.compareB)
    setFilters(lesson.filters)
    setExpandContext(lesson.expandContext)
    setData(null)
    setCompareResultA(null)
    setCompareResultB(null)
  }

  const activeLesson = RETRIEVAL_LESSONS.find((item) => item.id === activeLessonId)

  return (
    <>
      <div className="eyebrow">
        <span className="eyebrow-line" /> RETRIEVAL ENGINE{' '}
        <span>HYBRID SEARCH &amp; RERANKING</span>
      </div>
      <div className="intro">
        <div>
          <h1>
            Find the evidence.
            <br />
            <em>Understand why.</em>
          </h1>
          <p>
            Explore how chunking, dense vectors, BM25 keywords, RRF fusion, and cross-encoder
            reranking work together over financial filings.
          </p>
        </div>
        <div className="snapshot">
          <small>ACTIVE CORPUS</small>
          <b>
            {health?.corpus_count?.toLocaleString() ?? '—'} <span>chunks</span>
          </b>
          <small className="snapshot-id">{health?.snapshot_id ?? 'Snapshot unavailable'}</small>
        </div>
      </div>

      <LearnBanner
        conceptTag="RETRIEVAL ENGINE"
        title="Why Hybrid Retrieval & Cross-Encoder Reranking Exist"
        summary="Vector embeddings (Dense bge-m3) find semantic concepts even when wording differs, whereas BM25 catches exact GAAP figures and tickers. Reciprocal Rank Fusion merges both fast, and optional Cross-Encoder reranking scores query-chunk pairs jointly for Top-1 precision."
        takeaways={[
          'Browse real prose and financial table chunks below before querying.',
          'Switch to Compare A vs B to watch rank-shift badges (↑ +N, ★ NEW) when enabling reranking.',
          'Click any stage in the live pipeline bar to inspect its formula and Python implementation.',
        ]}
        codeRefs={[
          { label: 'hybrid_retriever.py', path: 'src/finsight/retrieval/hybrid_retriever.py' },
          { label: 'reranker.py', path: 'src/finsight/retrieval/reranker.py' },
          { label: 'chunkers.py', path: 'src/finsight/ingestion/chunkers.py' },
        ]}
      />

      {learnMode && (
        <section className="lessons-strip" aria-label="Guided retrieval lessons">
          <div className="lessons-head">
            <span className="panel-label">
              <span>LAB</span> GUIDED LEARNING PRESETS
            </span>
            {activeLesson && <span className="lesson-takeaway">{activeLesson.takeaway}</span>}
          </div>
          <div className="lesson-pills">
            {RETRIEVAL_LESSONS.map((lesson) => (
              <button
                key={lesson.id}
                type="button"
                className={`facet-pill ${activeLessonId === lesson.id ? 'active' : ''}`}
                onClick={() => applyLesson(lesson)}
              >
                {lesson.title}
              </button>
            ))}
          </div>
        </section>
      )}

      <CorpusExplorer
        onSelectTicker={(selectedTicker) => setFilters({ ...filters, ticker: selectedTicker })}
      />

      <div className="view-mode-bar" role="group" aria-label="Retrieval experiment mode">
        <span className="panel-label">EXPERIMENT MODE</span>
        <div className="view-mode-buttons">
          <button
            type="button"
            className={`facet-pill ${viewMode === 'single' ? 'active' : ''}`}
            onClick={() => {
              playClick()
              setViewMode('single')
            }}
          >
            Single Strategy
          </button>
          <button
            type="button"
            className={`facet-pill ${viewMode === 'compare' ? 'active' : ''}`}
            onClick={() => {
              playClick()
              setViewMode('compare')
            }}
          >
            Compare A vs B (With / Without Reranking)
          </button>
        </div>
      </div>

      {viewMode === 'single' ? (
        <QueryPanel
          query={query}
          onQuery={setQuery}
          mode={mode}
          onMode={setMode}
          filters={filters}
          onFilters={setFilters}
          topK={topK}
          onTopK={setTopK}
          expandContext={expandContext}
          onExpandContext={setExpandContext}
          busy={busy}
          onSearch={runSearch}
        />
      ) : (
        <>
          <section className="search-panel" aria-labelledby="compare-query-heading">
            <div className="panel-label" id="compare-query-heading">
              <span>01</span> QUERY THE CORPUS (SIDE-BY-SIDE)
            </div>
            <form
              onSubmit={(event) => {
                event.preventDefault()
                void runSearch()
              }}
            >
              <textarea
                aria-label="Comparison query"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                rows={2}
                placeholder="Ask a question to compare two retrieval strategies…"
              />
              <div className="search-controls">
                <div className="filters">
                  <label>
                    <span>TICKER</span>
                    <input
                      aria-label="Ticker"
                      placeholder="Any"
                      value={filters.ticker ?? ''}
                      onChange={(event) =>
                        setFilters({
                          ...filters,
                          ticker: event.target.value ? event.target.value.toUpperCase() : undefined,
                        })
                      }
                    />
                  </label>
                  <label>
                    <span>FORM</span>
                    <select
                      aria-label="Form"
                      value={filters.doc_type ?? ''}
                      onChange={(event) =>
                        setFilters({ ...filters, doc_type: event.target.value || undefined })
                      }
                    >
                      <option value="">Any form</option>
                      <option>10-K</option>
                      <option>10-Q</option>
                      <option>8-K</option>
                    </select>
                  </label>
                  <label>
                    <span>FISCAL YEAR</span>
                    <input
                      aria-label="Fiscal year"
                      inputMode="numeric"
                      placeholder="Any"
                      value={filters.fiscal_year ?? ''}
                      onChange={(event) =>
                        setFilters({
                          ...filters,
                          fiscal_year: event.target.value ? Number(event.target.value) : undefined,
                        })
                      }
                    />
                  </label>
                </div>
                <div className="query-actions">
                  <label className="topk-control">
                    TOP K
                    <select
                      aria-label="Top results"
                      value={topK}
                      onChange={(event) => setTopK(Number(event.target.value))}
                    >
                      {[5, 8, 10].map((value) => (
                        <option key={value} value={value}>
                          {value}
                        </option>
                      ))}
                    </select>
                  </label>
                  <button className="run-button" type="submit" disabled={busy || !query.trim()}>
                    {busy ? 'Comparing…' : 'Compare A vs B'} <span aria-hidden="true">⇄</span>
                  </button>
                </div>
              </div>
            </form>
          </section>
          <CompareControls
            compareA={compareA}
            compareB={compareB}
            onChangeA={setCompareA}
            onChangeB={setCompareB}
          />
        </>
      )}

      <RetrievalPipelineDiagram
        mode={mode}
        expandContext={expandContext}
        compareMode={viewMode === 'compare'}
      />

      <section aria-labelledby="evidence-heading" className="evidence-section">
        <div className="evidence-head">
          <div>
            <div className="panel-label" id="evidence-heading">
              <span>03</span>{' '}
              {viewMode === 'compare' ? 'SIDE-BY-SIDE RANK COMPARISON' : 'RETRIEVED EVIDENCE'}
            </div>
            <p>
              {viewMode === 'compare'
                ? 'Inspect how Challenger (Strategy B) promotes, demotes, or surfaces new evidence compared to Baseline (Strategy A).'
                : data
                  ? `${data.results.length} passages returned · ${data.mode} retrieval`
                  : 'Run a query to inspect ranked source passages.'}
            </p>
          </div>
          {viewMode === 'single' && data?.snapshot_id && <code>{data.snapshot_id}</code>}
          {viewMode === 'single' && data?.cache_hit && (
            <span className="cache-hit-badge">Cache HIT</span>
          )}
          {viewMode === 'single' && data && (
            <span className="timing">{data.timings_ms.retrieval} ms</span>
          )}
        </div>
        {error && (
          <div className="notice error" role="alert">
            <b>Search unavailable</b>
            <span>{error}</span>
            {viewMode === 'single' && mode !== 'sparse' && (
              <div className="notice-actions">
                <button
                  type="button"
                  className="facet-pill active"
                  onClick={() => {
                    playClick()
                    setMode('sparse')
                    void executeSingle(query, 'sparse', filters, topK, expandContext)
                  }}
                >
                  Switch to BM25 (works without Ollama)
                </button>
              </div>
            )}
          </div>
        )}
        {busy && (
          <p role="status" className="loading-state">
            Searching the active filing snapshot…
          </p>
        )}
        {viewMode === 'single' && data && !busy && <EvidenceList evidence={data.results} />}
        {viewMode === 'compare' && !busy && (
          <CompareView
            modeA={compareA}
            modeB={compareB}
            resultA={compareResultA}
            resultB={compareResultB}
            errorA={errorA}
            errorB={errorB}
          />
        )}
      </section>
      <footer>
        <span>FINSIGHT RETRIEVAL LAB</span>
        <span>Evidence first · Interactive RAG</span>
      </footer>
    </>
  )
}
