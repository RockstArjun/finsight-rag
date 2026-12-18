import { useState, type ReactNode } from 'react'
import { LearnModeContext } from './learnContextValue'

const STORAGE_KEY = 'finsight.learnMode'

function readInitialLearnMode(): boolean {
  if (typeof window === 'undefined') return true
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY)
    if (saved === 'false') return false
    if (saved === 'true') return true
  } catch {
    return true
  }
  return true
}

export function LearnModeProvider({ children }: { children: ReactNode }) {
  const [learnMode, setLearnModeState] = useState<boolean>(readInitialLearnMode)

  const setLearnMode = (enabled: boolean) => {
    setLearnModeState(enabled)
    try {
      window.localStorage.setItem(STORAGE_KEY, String(enabled))
    } catch {
      // Ignore storage failures in sandboxed browsers
    }
  }

  const toggleLearnMode = () => setLearnMode(!learnMode)

  return (
    <LearnModeContext.Provider value={{ learnMode, setLearnMode, toggleLearnMode }}>
      {children}
    </LearnModeContext.Provider>
  )
}
