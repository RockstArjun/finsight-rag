import { AnimatePresence, motion } from 'framer-motion'
import { useCallback, useState } from 'react'
import { getCorpusOverview } from '../../../shared/api/client'
import type { CorpusOverviewResponse } from '../../../shared/api/types'
import { useSound } from '../../../shared/sound/useSound'

export function CorpusExplorer({ onSelectTicker }: { onSelectTicker?: (ticker: string) => void }) {
  const { playClick, playSuccess } = useSound()
  const [open, setOpen] = useState(false)
  const [chunkType, setChunkType] = useState<'all' | 'prose' | 'table'>('all')
  const [tickerFilter, setTickerFilter] = useState<string>('')
  const [overview, setOverview] = useState<CorpusOverviewResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const loadCorpus = useCallback(
    async (nextType: 'all' | 'prose' | 'table', nextTicker: string) => {
      if (typeof getCorpusOverview !== 'function') {
        setOverview({
          status: 'unavailable',
          snapshot_id: null,
          total_chunks: 0,
          tickers: [],
          doc_types: [],
          chunk_types: [],
          sample_chunks: [],
        })
        return
      }
      setLoading(true)
      setError(null)
      try {
        const res = await getCorpusOverview({
          chunk_type: nextType === 'all' ? undefined : nextType,
          ticker: nextTicker || undefined,
          limit: 6,
        })
        setOverview(res)
        if (res.status === 'ok') playSuccess()
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to load indexed documents.')
      } finally {
        setLoading(false)
      }
    },
    [playSuccess],
  )

  function handleToggle() {
    playClick()
    const nextOpen = !open
    setOpen(nextOpen)
    if (nextOpen && !overview && !loading) {
      void loadCorpus(chunkType, tickerFilter)
    }
  }

  function handleFilterChange(nextType: 'all' | 'prose' | 'table', nextTicker: string) {
    playClick()
    setChunkType(nextType)
    setTickerFilter(nextTicker)
    void loadCorpus(nextType, nextTicker)
  }

  return (
    <section className="corpus-explorer" aria-label="Indexed document and chunk inspector">
      <div className="corpus-header">
        <div>
          <span className="panel-label">
            <span>DATA</span> CORPUS &amp; CHUNK INSPECTOR
          </span>
          <p className="corpus-sub">
            Inspect the real SEC filings and prose vs table chunks before running retrieval.
          </p>
        </div>
        <button
          type="button"
          className="corpus-toggle-btn"
          aria-expanded={open}
          onClick={handleToggle}
        >
          {open ? 'Hide indexed chunks ▲' : 'Browse indexed documents & chunks ▼'}
        </button>
      </div>

      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            className="corpus-body"
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.18 }}
          >
            {loading && !overview && (
              <p className="loading-state" role="status">
                Loading indexed filing chunks…
              </p>
            )}
            {error && (
              <div className="notice error" role="alert">
                <b>Corpus inspector unavailable</b>
                <span>{error}</span>
              </div>
            )}
            {overview && (
              <>
                <div className="corpus-facets">
                  <div className="facet-group">
                    <span className="facet-label">CHUNK TYPE</span>
                    <div className="facet-pills">
                      {(['all', 'prose', 'table'] as const).map((type) => {
                        const count =
                          type === 'all'
                            ? overview.total_chunks
                            : (overview.chunk_types.find((c) => c.value === type)?.count ?? 0)
                        return (
                          <button
                            key={type}
                            type="button"
                            className={`facet-pill ${chunkType === type ? 'active' : ''}`}
                            onClick={() => handleFilterChange(type, tickerFilter)}
                          >
                            {type === 'all' ? 'All chunks' : type === 'prose' ? 'Prose' : 'Tables'}{' '}
                            ({count.toLocaleString()})
                          </button>
                        )
                      })}
                    </div>
                  </div>

                  {overview.tickers.length > 0 && (
                    <div className="facet-group">
                      <span className="facet-label">TICKERS IN SNAPSHOT</span>
                      <div className="facet-pills">
                        <button
                          type="button"
                          className={`facet-pill ${tickerFilter === '' ? 'active' : ''}`}
                          onClick={() => handleFilterChange(chunkType, '')}
                        >
                          All tickers
                        </button>
                        {overview.tickers.slice(0, 8).map((item) => (
                          <button
                            key={item.value}
                            type="button"
                            className={`facet-pill ${tickerFilter === item.value ? 'active' : ''}`}
                            onClick={() => {
                              const next = tickerFilter === item.value ? '' : item.value
                              handleFilterChange(chunkType, next)
                              if (next && onSelectTicker) onSelectTicker(next)
                            }}
                          >
                            {item.value} ({item.count.toLocaleString()})
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                {overview.sample_chunks.length === 0 ? (
                  <div className="empty-state" role="status">
                    No indexed chunks matched the selected filter ({overview.status}).
                  </div>
                ) : (
                  <div className="chunk-sample-grid">
                    {overview.sample_chunks.map((chunk, idx) => (
                      <motion.article
                        key={chunk.chunk_id}
                        className="chunk-sample-card"
                        initial={{ opacity: 0, y: 8 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.16, delay: Math.min(idx * 0.03, 0.18) }}
                      >
                        <div className="chunk-sample-top">
                          <span className={`chunk-type-badge ${chunk.chunk_type}`}>
                            {chunk.chunk_type.toUpperCase()}
                          </span>
                          <b>{String(chunk.metadata.ticker ?? 'CORPUS')}</b>
                          <span>{String(chunk.metadata.doc_type ?? 'Filing')}</span>
                          {chunk.metadata.fiscal_year ? (
                            <span>FY{String(chunk.metadata.fiscal_year)}</span>
                          ) : null}
                          <span className="chunk-tokens">~{chunk.token_estimate} tokens</span>
                        </div>
                        <p className="chunk-preview">{chunk.text_preview}</p>
                        <div className="chunk-sample-foot">
                          <code>{chunk.chunk_id}</code>
                          <span>{String(chunk.metadata.section ?? 'Filing passage')}</span>
                        </div>
                      </motion.article>
                    ))}
                  </div>
                )}
              </>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </section>
  )
}
