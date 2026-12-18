import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { SoundProvider } from '../../shared/sound/soundContext'
import { HANDBOOK_CHAPTERS } from './handbookData'
import { HandbookPage } from './HandbookPage'

vi.mock('mermaid', () => ({
  default: {
    initialize: vi.fn(),
    render: vi.fn().mockResolvedValue({
      svg: '<svg data-testid="rendered-mermaid"><text>Platform Flow</text></svg>',
    }),
  },
}))

const writeTextMock = vi.fn().mockResolvedValue(undefined)
const scrollToMock = vi.fn()

beforeEach(() => {
  Object.defineProperty(navigator, 'clipboard', {
    value: { writeText: writeTextMock },
    configurable: true,
  })
  Object.defineProperty(window, 'scrollTo', {
    value: scrollToMock,
    configurable: true,
  })
})

afterEach(() => {
  cleanup()
  writeTextMock.mockClear()
  scrollToMock.mockClear()
})

describe('HandbookPage', () => {
  it('verifies all 10 chapters have rich beginner structure and zero Module/Phase labels', () => {
    expect(HANDBOOK_CHAPTERS).toHaveLength(10)
    for (const ch of HANDBOOK_CHAPTERS) {
      expect(ch.readMinutes).toBeGreaterThanOrEqual(4)
      expect(ch.realWorldProblem.length).toBeGreaterThan(40)
      expect(ch.analogy.length).toBeGreaterThan(40)
      expect(ch.glossary.length).toBeGreaterThanOrEqual(3)
      expect(ch.steps.length).toBeGreaterThanOrEqual(4)
      expect(ch.sections.length).toBeGreaterThanOrEqual(1)
      expect(ch.workedExample.snippet.length).toBeGreaterThan(20)
      expect(ch.tryIt.actions.length).toBeGreaterThanOrEqual(2)
      expect(ch.takeaways.length).toBeGreaterThanOrEqual(2)

      const fullText = JSON.stringify(ch)
      expect(fullText).not.toMatch(/\b(?:Module|Phase)\s+[0-9]+\b/i)
    }
  })

  it('renders public handbook textbook blocks, copyable worked example, attribution, and sound toggle', () => {
    const onBack = vi.fn()
    render(
      <SoundProvider>
        <HandbookPage
          mode="public"
          health={{
            status: 'ok',
            qdrant: 'ok',
            collection: 'demo',
            bm25: 'ok',
            demo_accounts_seeded: true,
            auth_enabled: true,
          }}
          onBackToSignIn={onBack}
        />
      </SoundProvider>,
    )

    expect(screen.getByText(/Learn every layer of/i)).toBeInTheDocument()
    expect(screen.getByText('~5 min read')).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Key Terms Glossary' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'How It Works Step by Step' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Worked Example' })).toBeInTheDocument()
    expect(screen.getByRole('region', { name: 'Try It Yourself' })).toBeInTheDocument()
    expect(
      screen.getByRole('region', { name: 'Comparison and reference table' }),
    ).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Copy Example/i }))
    expect(writeTextMock).toHaveBeenCalledWith(HANDBOOK_CHAPTERS[0].workedExample.snippet)

    expect(screen.getAllByText('Arjun Chauhan').length).toBeGreaterThanOrEqual(2)
    expect(screen.getByRole('link', { name: 'LinkedIn Profile' })).toHaveAttribute(
      'href',
      'https://www.linkedin.com/in/rockstarjun/',
    )
    expect(screen.getByRole('link', { name: 'GitHub Profile' })).toHaveAttribute(
      'href',
      'https://github.com/RockstArjun',
    )

    // Ensure no internal coding-agent labels leak into rendered UI copy.
    expect(document.body.textContent ?? '').not.toMatch(/\b(?:Module|Phase)\s+[0-9]+\b/i)

    fireEvent.click(screen.getByRole('button', { name: /sound: on/i }))
    expect(screen.getByRole('button', { name: /sound: off/i })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Sign In to Workspace/i }))
    expect(onBack).toHaveBeenCalledTimes(1)
  })

  it('supports search filtering, role credential copy/prefill, RBAC filter, Project Map, and Mermaid Visual/Source toggle', async () => {
    const onTry = vi.fn()
    render(
      <SoundProvider>
        <HandbookPage
          mode="public"
          health={{
            status: 'ok',
            qdrant: 'ok',
            collection: 'demo',
            bm25: 'ok',
            demo_accounts_seeded: true,
          }}
          onTryCredentials={onTry}
        />
      </SoundProvider>,
    )

    const toc = screen.getByRole('navigation', { name: /Chapter table of contents/i })

    // Switch to Chapter 02 (Demo Accounts & RBAC Roles)
    fireEvent.click(within(toc).getByRole('button', { name: /Auto-Seeded Demo Accounts/i }))
    expect(screen.getByText(/demo_accounts_seeded = true/i)).toBeInTheDocument()
    expect(screen.getByText('admin@acme.com')).toBeInTheDocument()
    expect(screen.getByText('partner@northstar.com')).toBeInTheDocument()

    const copyButtons = screen.getAllByRole('button', { name: /^Copy$/i })
    fireEvent.click(copyButtons[0])
    expect(writeTextMock).toHaveBeenCalledWith('admin@acme.com')

    fireEvent.click(screen.getByRole('button', { name: /^Observability$/i }))
    expect(screen.getByText('observability:read')).toBeInTheDocument()

    const tryButtons = screen.getAllByRole('button', { name: /Use this role/i })
    fireEvent.click(tryButtons[0])
    expect(onTry).toHaveBeenCalledWith(expect.objectContaining({ email: 'admin@acme.com' }))

    // Switch to Chapter 03 via Next pager button and verify lazy Mermaid render + source toggle
    fireEvent.click(screen.getByRole('button', { name: /Next: 03\./i }))
    expect(await screen.findAllByTestId('rendered-mermaid')).not.toHaveLength(0)

    const sourceButtons = screen.getAllByRole('button', { name: /Mermaid source/i })
    fireEvent.click(sourceButtons[0])
    expect(
      screen.getByLabelText(/End-to-End Platform Architecture mermaid source/i),
    ).toBeInTheDocument()

    const copyMermaidButtons = screen.getAllByRole('button', { name: /Copy Mermaid/i })
    fireEvent.click(copyMermaidButtons[0])
    expect(writeTextMock).toHaveBeenCalled()

    // Switch to Chapter 04 (Interactive Project Map)
    fireEvent.click(within(toc).getByRole('button', { name: /Interactive Project Folder Map/i }))
    fireEvent.click(screen.getByRole('button', { name: /^Spec Kit$/i }))
    expect(screen.getAllByText('specs/ & .specify/').length).toBeGreaterThanOrEqual(2)

    // Step backward cleanly using Previous button
    fireEvent.click(screen.getByRole('button', { name: /← 03\./i }))
    expect(
      screen.getByRole('heading', { name: /System Architecture & Live Diagrams/i }),
    ).toBeInTheDocument()
    expect(scrollToMock).toHaveBeenCalledWith({ top: 0, behavior: 'smooth' })

    // Filter chapters by glossary/example keyword (RRF -> finds Ch 05) then clear/no-match
    const searchInput = screen.getByPlaceholderText(/Search roles, RRF/i)
    fireEvent.change(searchInput, { target: { value: 'Reciprocal Rank Fusion' } })
    expect(within(toc).getAllByRole('button').length).toBeGreaterThanOrEqual(1)

    fireEvent.change(searchInput, { target: { value: 'zzzz-no-match' } })
    expect(screen.getByText(/No chapters matched/i)).toBeInTheDocument()
  })
})
