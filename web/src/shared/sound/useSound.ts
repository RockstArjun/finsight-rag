import { useContext } from 'react'
import { SoundContext, type SoundContextValue } from './soundContextValue'

export function useSound(): SoundContextValue {
  return useContext(SoundContext)
}
