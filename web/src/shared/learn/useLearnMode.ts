import { useContext } from 'react'
import { LearnModeContext, type LearnModeContextValue } from './learnContextValue'

export function useLearnMode(): LearnModeContextValue {
  return useContext(LearnModeContext)
}
