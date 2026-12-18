import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { SoundContext } from './soundContextValue'
import { playClickSound, playErrorSound, playSuccessSound, playToggleSound } from './soundEngine'

const STORAGE_KEY = 'finsight.soundEnabled'

function readInitialSound(): boolean {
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

export function SoundProvider({ children }: { children: ReactNode }) {
  const [soundEnabled, setSoundEnabledState] = useState<boolean>(readInitialSound)

  const setSoundEnabled = useCallback((enabled: boolean) => {
    setSoundEnabledState(enabled)
    try {
      window.localStorage.setItem(STORAGE_KEY, String(enabled))
    } catch {
      // Ignore storage errors in private tabs
    }
  }, [])

  const toggleSound = useCallback(() => {
    const next = !soundEnabled
    setSoundEnabled(next)
    if (next) playToggleSound(true)
  }, [setSoundEnabled, soundEnabled])

  const playClick = useCallback(() => {
    if (soundEnabled) playClickSound()
  }, [soundEnabled])

  const playToggle = useCallback(
    (enabled: boolean) => {
      if (soundEnabled) playToggleSound(enabled)
    },
    [soundEnabled],
  )

  const playSuccess = useCallback(() => {
    if (soundEnabled) playSuccessSound()
  }, [soundEnabled])

  const playError = useCallback(() => {
    if (soundEnabled) playErrorSound()
  }, [soundEnabled])

  const value = useMemo(
    () => ({
      soundEnabled,
      setSoundEnabled,
      toggleSound,
      playClick,
      playToggle,
      playSuccess,
      playError,
    }),
    [playClick, playError, playSuccess, playToggle, setSoundEnabled, soundEnabled, toggleSound],
  )

  return <SoundContext.Provider value={value}>{children}</SoundContext.Provider>
}
