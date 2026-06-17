export interface SpellPayload {
  element: 'fire' | 'water' | 'wind' | 'earth' | 'light'
  signs: Array<'column' | 'levitation' | 'convergence'>
  quality: number      // 0-100
  stability: number    // 0-100
  force: number        // 0-100
  confidence: number   // 0-100
  spellName?: string
  diagnostics?: string[]
  timestamp?: number
}
