'use client'
import { useEffect, useState } from 'react'
import SpellCanvas from '@/components/SpellCanvas'
import type { Element, Sign } from '@/lib/spellEngine'

interface SpellPayload {
  element: Element
  signs: Sign[]
  force: number
}

export default function Page() {
  const [spell, setSpell] = useState<SpellPayload | null>(null)

  const POLL_INTERVAL_MS = 3000

  useEffect(() => {
    const poll = setInterval(async () => {
      try {
        const res = await fetch('/api/spell')
        if (!res.ok) return

        const data = await res.json()

        if (data.spell) {
          setSpell(data.spell)
        } else {
          setSpell(null)
        }
      } catch {
        // ignore errors
      }
    }, POLL_INTERVAL_MS)

    return () => clearInterval(poll)
  }, [])

  return (
    <main className="w-screen h-screen bg-[#06040a]">
      <SpellCanvas
        element={spell?.element ?? null}
        signs={spell?.signs ?? []}
        force={spell?.force ?? 0}
        active={!!spell}
      />
    </main>
  )
}
