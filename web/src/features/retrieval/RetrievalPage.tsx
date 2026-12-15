import { useState } from 'react'
import { search } from '../../shared/api/client'
import type { Filters, Health, RetrievalMode, SearchResponse } from '../../shared/api/types'
import { EvidenceList } from './components/EvidenceList'
import { QueryPanel } from './components/QueryPanel'

export function RetrievalPage({ health }: { health: Health | null }) {
  const [query, setQuery] = useState('Compare Apple and Microsoft revenue in fiscal year 2024')
  const [mode, setMode] = useState<RetrievalMode>('hybrid')
  const [filters, setFilters] = useState<Filters>({})
  const [data, setData] = useState<SearchResponse | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [expandContext, setExpandContext] = useState(false)
  const [topK, setTopK] = useState(8)

  async function runSearch() {
    setBusy(true)
    setError('')
    try {
      setData(await search(query, mode, filters, topK, expandContext))
    } catch (cause) {
      setData(null)
      setError(cause instanceof Error ? cause.message : 'Search failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <div className="eyebrow">
        <span className="eyebrow-line" /> MODULE 01 <span>ADVANCED RETRIEVAL</span>
      </div>
      <div className="intro">
        <div>
          <h1>
            Find the evidence.
            <br />
            <em>Understand why.</em>
          </h1>
          <p>Explore how retrieval strategies surface evidence across financial filings.</p>
        </div>
        <div className="snapshot">
          <small>ACTIVE CORPUS</small>
          <b>
            {health?.corpus_count?.toLocaleString() ?? '—'} <span>chunks</span>
          </b>
          <small className="snapshot-id">{health?.snapshot_id ?? 'Snapshot unavailable'}</small>
        </div>
      </div>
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
      <section aria-labelledby="evidence-heading" className="evidence-section">
        <div className="evidence-head">
          <div>
            <div className="panel-label" id="evidence-heading">
              <span>03</span> RETRIEVED EVIDENCE
            </div>
            <p>
              {data
                ? `${data.results.length} passages returned · ${data.mode} retrieval`
                : 'Run a query to inspect ranked source passages.'}
            </p>
          </div>
          {data?.snapshot_id && <code>{data.snapshot_id}</code>}
          {data && <span className="timing">{data.timings_ms.retrieval} ms</span>}
        </div>
        {error && (
          <div className="notice error" role="alert">
            <b>Search unavailable</b>
            <span>{error}</span>
          </div>
        )}
        {busy && (
          <p role="status" className="loading-state">
            Searching the active filing snapshot…
          </p>
        )}
        {data && !busy && <EvidenceList evidence={data.results} />}
      </section>
      <footer>
        <span>FINSIGHT RETRIEVAL LAB</span>
        <span>Evidence first · Module 1</span>
      </footer>
    </>
  )
}
