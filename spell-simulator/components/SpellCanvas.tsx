'use client'
import { useEffect, useRef } from 'react'
import { drawEffect } from '@/lib/effectRenderer'
import type { Element, Sign } from '@/lib/spellEngine'

export default function SpellCanvas({
  element, signs, force, active
}: {
  element: Element | null
  signs: Sign[]
  force: number
  active: boolean
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const frameRef = useRef<number>(0)
  const tRef = useRef(0)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')!

    const resize = () => {
      canvas.width = canvas.offsetWidth * window.devicePixelRatio
      canvas.height = canvas.offsetHeight * window.devicePixelRatio
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio)
    }
    resize()
    window.addEventListener('resize', resize)

    const animate = () => {
      const w = canvas.offsetWidth, h = canvas.offsetHeight
      if (active && element) {
        drawEffect(ctx, w, h, tRef.current, element, force, signs)
        tRef.current += 0.028
      } else {
        // idle ring
        ctx.fillStyle = '#06040a'
        ctx.fillRect(0, 0, w, h)
        const cx = w / 2, cy = h / 2
        const R = Math.min(w, h) * 0.3
        for (let i = 0; i < 60; i++) {
          const ang = i / 60 * Math.PI * 2 + tRef.current * 0.25
          const r = R * (0.85 + 0.15 * Math.sin(i * 0.5 + tRef.current))
          const colors = ['#f97316','#38bdf8','#a5f3fc','#d97706','#fde68a']
          const col = colors[i % colors.length]
          const alpha = Math.round((0.25 + 0.25 * Math.abs(Math.sin(tRef.current + i))) * 255).toString(16).padStart(2, '0')
          ctx.beginPath()
          ctx.arc(cx + r * Math.cos(ang), cy + r * Math.sin(ang), 1.5, 0, Math.PI * 2)
          ctx.fillStyle = col + alpha
          ctx.fill()
        }
        tRef.current += 0.016
      }
      frameRef.current = requestAnimationFrame(animate)
    }
    animate()
    return () => {
      cancelAnimationFrame(frameRef.current)
      window.removeEventListener('resize', resize)
    }
  }, [element, signs, force, active])

  return <canvas ref={canvasRef} style={{ width: '100%', height: '100%', display: 'block' }} />
}
