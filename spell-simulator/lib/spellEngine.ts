export type Element = 'fire' | 'water' | 'wind' | 'earth' | 'light'
export type Sign = 'column' | 'levitation' | 'convergence'

export interface SpellState {
  element: Element
  signs: Sign[]
  quality: number
  stability: number
  force: number
  confidence: number
  spellName?: string
  diagnostics?: string[]
}

export const ELEMENTS: Record<Element, {
  label: string
  emoji: string
  color: string
  glow: string
  dim: string
  bg: string
  description: string
}> = {
  fire: {
    label: 'Fire', emoji: '🔥',
    color: '#f97316', glow: '#fbbf24', dim: '#7c2d12',
    bg: 'radial-gradient(ellipse at center, #3d0c0222 0%, transparent 70%)',
    description: 'Combustion and heat given form. Consumes and transforms.',
  },
  water: {
    label: 'Water', emoji: '💧',
    color: '#38bdf8', glow: '#93c5fd', dim: '#0c4a6e',
    bg: 'radial-gradient(ellipse at center, #0c2d4422 0%, transparent 70%)',
    description: 'Fluid and adaptive. Shapes itself to fill any void.',
  },
  wind: {
    label: 'Wind', emoji: '🌬️',
    color: '#a5f3fc', glow: '#e0f2fe', dim: '#164e63',
    bg: 'radial-gradient(ellipse at center, #0a1f2422 0%, transparent 70%)',
    description: 'Invisible force, impossible to grasp. Moves all things.',
  },
  earth: {
    label: 'Earth', emoji: '🪨',
    color: '#d97706', glow: '#fbbf24', dim: '#451a03',
    bg: 'radial-gradient(ellipse at center, #1c0e0022 0%, transparent 70%)',
    description: 'Immovable and enduring. The foundation of all things.',
  },
  light: {
    label: 'Light', emoji: '✨',
    color: '#fde68a', glow: '#fef9c3', dim: '#713f12',
    bg: 'radial-gradient(ellipse at center, #1a150022 0%, transparent 70%)',
    description: 'Radiance that pierces the dark. Truth made visible.',
  },
}

export const SIGNS: Record<Sign, { label: string; description: string }> = {
  column:      { label: 'Column',      description: 'Projects as a beam or column of force' },
  levitation:  { label: 'Levitation',  description: 'Suspends the effect, defying gravity' },
  convergence: { label: 'Convergence', description: 'Compresses to a focused, precise point' },
}

export function getSpellName(element: Element, signs: Sign[]): string {
  const names: Record<string, string> = {
    'fire':                   'Ember Sigil',
    'fire-column':            'Fire Shoot',
    'fire-levitation':        'Floating Pyre',
    'fire-convergence':       'Inferno Point',
    'fire-column-levitation': 'Rising Pillar of Flame',
    'water':                  'Water Sigil',
    'water-column':           'Water Lance',
    'water-levitation':       'Water Orb',
    'water-convergence':      'Aqua Needle',
    'wind':                   'Breeze Sigil',
    'wind-column':            'Gale Column',
    'wind-levitation':        'Windlift',
    'wind-convergence':       'Vortex Point',
    'earth':                  'Stone Sigil',
    'earth-column':           'Boulder Shot',
    'earth-levitation':       'Floating Stone',
    'earth-convergence':      'Tremor Focus',
    'light':                  'Radiance Sigil',
    'light-column':           'Light Beam',
    'light-levitation':       'Floating Luminary',
    'light-convergence':      'Sunpoint',
  }
  const key = [element, ...signs.sort()].join('-')
  return names[key] ?? `${ELEMENTS[element].label} Seal`
}
