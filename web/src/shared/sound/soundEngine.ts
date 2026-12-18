/* Procedural Web Audio sound cues — zero external audio files required. */

type AudioWindow = Window & {
  webkitAudioContext?: typeof AudioContext
}

let sharedCtx: AudioContext | null = null

function getAudioContext(): AudioContext | null {
  if (typeof window === 'undefined') return null
  const Ctor = window.AudioContext ?? (window as AudioWindow).webkitAudioContext
  if (!Ctor) return null
  try {
    if (!sharedCtx) sharedCtx = new Ctor()
    if (sharedCtx.state === 'suspended') {
      void sharedCtx.resume().catch(() => {})
    }
    return sharedCtx
  } catch {
    return null
  }
}

function playTone(
  freq: number,
  durationSec: number,
  gainPeak: number,
  type: OscillatorType = 'sine',
  delaySec = 0,
) {
  const ctx = getAudioContext()
  if (!ctx) return
  try {
    const start = ctx.currentTime + delaySec
    const osc = ctx.createOscillator()
    const gain = ctx.createGain()
    osc.type = type
    osc.frequency.setValueAtTime(freq, start)

    gain.gain.setValueAtTime(0.0001, start)
    gain.gain.exponentialRampToValueAtTime(gainPeak, start + 0.008)
    gain.gain.exponentialRampToValueAtTime(0.0001, start + durationSec)

    osc.connect(gain)
    gain.connect(ctx.destination)
    osc.start(start)
    osc.stop(start + durationSec + 0.01)
  } catch {
    // Ignore audio context blocks when autoplay policy restricts sound
  }
}

export function playClickSound() {
  playTone(540, 0.055, 0.032, 'triangle')
}

export function playToggleSound(enabled: boolean) {
  if (enabled) {
    playTone(520, 0.07, 0.035, 'sine', 0)
    playTone(760, 0.09, 0.03, 'sine', 0.05)
  } else {
    playTone(620, 0.07, 0.032, 'sine', 0)
    playTone(410, 0.09, 0.028, 'sine', 0.045)
  }
}

export function playSuccessSound() {
  playTone(587.33, 0.09, 0.032, 'sine', 0)
  playTone(880, 0.14, 0.034, 'sine', 0.07)
}

export function playErrorSound() {
  playTone(280, 0.1, 0.035, 'triangle', 0)
  playTone(210, 0.14, 0.032, 'triangle', 0.08)
}
