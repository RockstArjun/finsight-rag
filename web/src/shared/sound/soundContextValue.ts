import { createContext } from 'react'

export type SoundContextValue = {
  soundEnabled: boolean
  setSoundEnabled: (enabled: boolean) => void
  toggleSound: () => void
  playClick: () => void
  playToggle: (enabled: boolean) => void
  playSuccess: () => void
  playError: () => void
}

export const defaultSoundValue: SoundContextValue = {
  soundEnabled: true,
  setSoundEnabled: () => {},
  toggleSound: () => {},
  playClick: () => {},
  playToggle: () => {},
  playSuccess: () => {},
  playError: () => {},
}

export const SoundContext = createContext<SoundContextValue>(defaultSoundValue)
