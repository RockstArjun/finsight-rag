import { afterEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { QueryPanel } from './QueryPanel'

const defaults = {
  query: 'revenue',
  onQuery: vi.fn(),
  mode: 'hybrid' as const,
  onMode: vi.fn(),
  filters: {},
  onFilters: vi.fn(),
  topK: 8,
  onTopK: vi.fn(),
  expandContext: false,
  onExpandContext: vi.fn(),
  busy: false,
  onSearch: vi.fn(),
}

afterEach(cleanup)

describe('retrieval query controls', () => {
  it('applies filters, selects retrieval mode, and submits the query', () => {
    render(<QueryPanel {...defaults} />)
    fireEvent.change(screen.getByLabelText('Ticker'), { target: { value: 'AAPL' } })
    expect(defaults.onFilters).toHaveBeenCalledWith({ ticker: 'AAPL' })
    fireEvent.click(screen.getByRole('button', { name: /reranked/i }))
    expect(defaults.onMode).toHaveBeenCalledWith('reranked')
    fireEvent.click(screen.getByRole('button', { name: /run retrieval/i }))
    expect(defaults.onSearch).toHaveBeenCalled()
  })

  it('disables submission for empty input and while searching', () => {
    const { rerender } = render(<QueryPanel {...defaults} query="" />)
    expect(screen.getByRole('button', { name: /run retrieval/i })).toBeDisabled()
    rerender(<QueryPanel {...defaults} busy />)
    expect(screen.getByRole('button', { name: /searching/i })).toBeDisabled()
  })
})
