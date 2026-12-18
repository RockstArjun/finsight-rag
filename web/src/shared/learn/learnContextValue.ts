import { createContext } from 'react'

export type LearnModeContextValue = {
  learnMode: boolean
  setLearnMode: (enabled: boolean) => void
  toggleLearnMode: () => void
}

const defaultValue: LearnModeContextValue = {
  learnMode: true,
  setLearnMode: () => {},
  toggleLearnMode: () => {},
}

export const LearnModeContext = createContext<LearnModeContextValue>(defaultValue)
