import type { Filters, RetrievalMode } from '../../../shared/api/types'

const modes: { id: RetrievalMode; label: string; note: string }[] = [
  { id: 'hybrid', label: 'Hybrid', note: 'Dense + BM25 fusion' },
  { id: 'dense', label: 'Dense', note: 'Semantic similarity' },
  { id: 'sparse', label: 'BM25', note: 'Keyword relevance' },
  { id: 'reranked', label: 'Reranked', note: 'Hybrid + cross encoder' },
]

export function QueryPanel({
  query,
  onQuery,
  mode,
  onMode,
  filters,
  onFilters,
  topK,
  onTopK,
  expandContext,
  onExpandContext,
  busy,
  onSearch,
}: {
  query: string
  onQuery: (value: string) => void
  mode: RetrievalMode
  onMode: (value: RetrievalMode) => void
  filters: Filters
  onFilters: (value: Filters) => void
  topK: number
  onTopK: (value: number) => void
  expandContext: boolean
  onExpandContext: (value: boolean) => void
  busy: boolean
  onSearch: () => void
}) {
  const setFilter = (key: keyof Filters, value: string) =>
    onFilters({
      ...filters,
      [key]: value ? (key === 'fiscal_year' ? Number(value) : value) : undefined,
    })

  return (
    <>
      <section className="search-panel" aria-labelledby="query-heading">
        <div className="panel-label" id="query-heading">
          <span>01</span> QUERY THE CORPUS
        </div>
        <form
          onSubmit={(event) => {
            event.preventDefault()
            onSearch()
          }}
        >
          <label className="sr-only" htmlFor="query">
            Search filings
          </label>
          <textarea
            id="query"
            value={query}
            onChange={(event) => onQuery(event.target.value)}
            rows={2}
            placeholder="Ask a question about company filings…"
          />
          <div className="search-controls">
            <div className="filters">
              <label>
                <span>TICKER</span>
                <input
                  aria-label="Ticker"
                  placeholder="Any"
                  value={filters.ticker ?? ''}
                  onChange={(event) => setFilter('ticker', event.target.value.toUpperCase())}
                />
              </label>
              <label>
                <span>FORM</span>
                <select
                  aria-label="Form"
                  value={filters.doc_type ?? ''}
                  onChange={(event) => setFilter('doc_type', event.target.value)}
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
                  onChange={(event) => setFilter('fiscal_year', event.target.value)}
                />
              </label>
              <label>
                <span>FISCAL PERIOD</span>
                <input
                  aria-label="Fiscal period"
                  placeholder="FY / Q1"
                  value={filters.fiscal_period ?? ''}
                  onChange={(event) => setFilter('fiscal_period', event.target.value.toUpperCase())}
                />
              </label>
              <label>
                <span>SECTION</span>
                <input
                  aria-label="Section"
                  placeholder="Any"
                  value={filters.section ?? ''}
                  onChange={(event) => setFilter('section', event.target.value)}
                />
              </label>
              <label>
                <span>FILED AFTER</span>
                <input
                  aria-label="Filed after"
                  type="date"
                  value={filters.filing_date?.gte ?? ''}
                  onChange={(event) =>
                    onFilters({
                      ...filters,
                      filing_date: event.target.value
                        ? { ...filters.filing_date, gte: event.target.value }
                        : undefined,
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
                  onChange={(event) => onTopK(Number(event.target.value))}
                >
                  {[5, 8, 10].map((value) => (
                    <option key={value} value={value}>
                      {value}
                    </option>
                  ))}
                </select>
              </label>
              <label className="context-toggle">
                <input
                  type="checkbox"
                  checked={expandContext}
                  onChange={(event) => onExpandContext(event.target.checked)}
                />{' '}
                Expand adjacent context
              </label>
              <button className="run-button" type="submit" disabled={busy || !query.trim()}>
                {busy ? 'Searching…' : 'Run retrieval'} <span aria-hidden="true">↗</span>
              </button>
            </div>
          </div>
        </form>
      </section>
      <section className="results-section" aria-labelledby="strategy-heading">
        <div className="section-heading">
          <div>
            <div className="panel-label" id="strategy-heading">
              <span>02</span> RETRIEVAL STRATEGY
            </div>
            <p>Compare how each approach ranks your evidence.</p>
          </div>
        </div>
        <div className="mode-grid" role="group" aria-label="Retrieval mode">
          {modes.map((item) => (
            <button
              type="button"
              key={item.id}
              onClick={() => onMode(item.id)}
              className={`mode-card ${mode === item.id ? 'selected' : ''}`}
              aria-pressed={mode === item.id}
            >
              <span className="mode-radio" aria-hidden="true" />
              <b>{item.label}</b>
              <small>{item.note}</small>
              {item.id === 'hybrid' && <span className="recommended">DEFAULT</span>}
            </button>
          ))}
        </div>
      </section>
    </>
  )
}
