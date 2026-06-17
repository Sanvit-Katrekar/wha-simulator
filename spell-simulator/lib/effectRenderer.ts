import type { Element, Sign } from './spellEngine'

export function drawEffect(
  ctx: CanvasRenderingContext2D,
  w: number, h: number,
  t: number,
  element: Element,
  force: number,
  signs: Sign[]
) {
  ctx.clearRect(0, 0, w, h)
  const renderers = { fire: drawFire, water: drawWater, wind: drawWind, earth: drawEarth, light: drawLight }
  renderers[element](ctx, w, h, t, force, signs)
}

function drawFire(ctx: CanvasRenderingContext2D, w: number, h: number, t: number, force: number, signs: Sign[]) {
  ctx.fillStyle = '#050000'; ctx.fillRect(0, 0, w, h)
  const cx = w / 2, base = h * 0.88
  const cols = signs.includes('column')
  const conv = signs.includes('convergence')
  const lev = signs.includes('levitation')
  const liftY = lev ? h * 0.18 : 0
  const numFlames = cols ? 3 : 7
  for (let fi = 0; fi < numFlames; fi++) {
    const ox = cols ? 0 : (fi - numFlames / 2) * (w / (numFlames + 1))
    const fh = h * (0.38 + force * 0.003) * (0.8 + 0.4 * Math.sin(t * 0.7 + fi))
    const fw = w * (cols ? 0.055 : 0.085) * (conv ? 0.55 : 1)
    const grad = ctx.createLinearGradient(cx + ox, base - liftY, cx + ox, base - liftY - fh)
    grad.addColorStop(0, 'rgba(255,50,0,0.95)')
    grad.addColorStop(0.4, 'rgba(255,130,0,0.8)')
    grad.addColorStop(0.75, 'rgba(255,210,50,0.4)')
    grad.addColorStop(1, 'rgba(255,255,200,0)')
    ctx.beginPath()
    ctx.moveTo(cx + ox - fw, base - liftY)
    ctx.bezierCurveTo(cx+ox-fw*.5, base-liftY-fh*.3, cx+ox+fw*.5*Math.sin(t+fi), base-liftY-fh*.7, cx+ox, base-liftY-fh+liftY*.5)
    ctx.bezierCurveTo(cx+ox-fw*.5*Math.cos(t*.8+fi), base-liftY-fh*.7, cx+ox+fw*.5, base-liftY-fh*.3, cx+ox+fw, base-liftY)
    ctx.closePath(); ctx.fillStyle = grad; ctx.fill()
  }
  for (let e = 0; e < 25; e++) {
    const ex = cx + Math.sin(e * 137 + t * 0.4) * w * 0.38
    const ey = base - liftY - ((t * 28 + e * h * 0.065) % (h * 0.82))
    ctx.beginPath(); ctx.arc(ex, ey, 1.2 + Math.sin(t + e) * 0.8, 0, Math.PI * 2)
    ctx.fillStyle = `rgba(255,${100 + Math.floor(Math.sin(e) * 80 + 80)},0,${0.5 + 0.4 * Math.abs(Math.sin(t + e))})`
    ctx.fill()
  }
}

function drawWater(ctx: CanvasRenderingContext2D, w: number, h: number, t: number, force: number, signs: Sign[]) {
  ctx.fillStyle = '#000d1a'; ctx.fillRect(0, 0, w, h)
  const cx = w / 2, cy = h / 2
  const lev = signs.includes('levitation')
  const conv = signs.includes('convergence')
  const cols = signs.includes('column')
  const oy = lev ? -h * 0.14 : 0
  const R = w * (conv ? 0.11 : 0.19) * (0.9 + 0.1 * Math.sin(t))
  const grad = ctx.createRadialGradient(cx, cy + oy, R * 0.08, cx, cy + oy, R)
  grad.addColorStop(0, 'rgba(200,240,255,0.95)')
  grad.addColorStop(0.4, 'rgba(56,189,248,0.8)')
  grad.addColorStop(0.75, 'rgba(14,116,144,0.45)')
  grad.addColorStop(1, 'rgba(7,89,133,0)')
  ctx.beginPath(); ctx.arc(cx, cy + oy, R, 0, Math.PI * 2); ctx.fillStyle = grad; ctx.fill()
  for (let r = 1; r < 6; r++) {
    const rr = R * (0.35 + r * 0.17) + Math.sin(t * 2 + r) * R * 0.04
    ctx.beginPath(); ctx.arc(cx, cy + oy, rr, 0, Math.PI * 2)
    ctx.strokeStyle = `rgba(147,197,253,${0.45 - 0.07 * r})`; ctx.lineWidth = 1.5; ctx.stroke()
  }
if (cols) {
    const colW = w * 0.22 * (conv ? 0.5 : 1)  // wider
    const s = ctx.createLinearGradient(cx - colW, 0, cx + colW, 0)
    s.addColorStop(0,   'rgba(56,189,248,0)')
    s.addColorStop(0.3, 'rgba(56,189,248,0.18)')
    s.addColorStop(0.5, 'rgba(56,189,248,0.22)')
    s.addColorStop(0.7, 'rgba(56,189,248,0.18)')
    s.addColorStop(1,   'rgba(56,189,248,0)')
    ctx.fillStyle = s
    ctx.fillRect(cx - colW, 0, colW * 2, h)
}
  for (let p = 0; p < 18; p++) {
    const ang = p / 18 * Math.PI * 2 + t * 0.3
    const dr = R * (0.5 + 0.5 * ((p * 7) % 11) / 11) + Math.sin(t + p) * R * 0.1
    ctx.beginPath(); ctx.arc(cx + dr * Math.cos(ang), cy + oy + dr * Math.sin(ang), 1.5, 0, Math.PI * 2)
    ctx.fillStyle = `rgba(186,230,253,${0.3 + 0.4 * Math.abs(Math.sin(t * 1.5 + p))})`; ctx.fill()
  }
}

function drawWind(ctx: CanvasRenderingContext2D, w: number, h: number, t: number, force: number, signs: Sign[]) {
  ctx.fillStyle = '#020810'; ctx.fillRect(0, 0, w, h)
  const cx = w / 2, cy = h / 2
  const conv = signs.includes('convergence')
  const cols = signs.includes('column')
  const lev = signs.includes('levitation')
  const R = Math.min(w, h) * (conv ? 0.28 : 0.42)
  const streams = 9 + Math.round(force * 0.08)
  for (let s = 0; s < streams; s++) {
    const phase = s / streams * Math.PI * 2
    const speed = 0.7 + s * 0.06
    ctx.beginPath()
    for (let a = 0; a <= Math.PI * 2; a += 0.04) {
      const r = R * (0.65 + 0.35 * Math.sin(3 * a + t * speed + phase))
      const x = cx + r * Math.cos(a + t * 0.28 + phase) * (cols ? 0.32 : 1)
      const y = cy + r * Math.sin(a + t * 0.28 + phase) * (lev ? 0.32 : 1)
      a < 0.04 ? ctx.moveTo(x, y) : ctx.lineTo(x, y)
    }
    ctx.strokeStyle = `rgba(165,243,252,${0.06 + 0.06 * (s % 3)})`; ctx.lineWidth = 1; ctx.stroke()
  }
  for (let p = 0; p < 35; p++) {
    const ang = p / 35 * Math.PI * 2 + t * 0.45
    const r = R * (0.28 + 0.72 * ((p * 13) % 17) / 17) + Math.sin(t * 1.8 + p) * R * 0.09
    ctx.beginPath(); ctx.arc(cx + r * Math.cos(ang) * (cols ? 0.38 : 1), cy + r * Math.sin(ang) * (lev ? 0.38 : 1), 1.5, 0, Math.PI * 2)
    ctx.fillStyle = `rgba(224,242,254,${0.3 + 0.4 * Math.abs(Math.sin(t + p))})`; ctx.fill()
  }
}

function drawEarth(ctx: CanvasRenderingContext2D, w: number, h: number, t: number, force: number, signs: Sign[]) {
  ctx.fillStyle = '#040200'; ctx.fillRect(0, 0, w, h)
  const cx = w / 2, ground = h * 0.76
  const cols = signs.includes('column')
  const lev = signs.includes('levitation')
  const conv = signs.includes('convergence')
  const H = h * (lev ? 0.22 : 0.52) * (0.8 + force * 0.003)
  const W = w * (cols ? 0.12 : 0.42) * (conv ? 0.5 : 1)
  for (let c = 0; c < 6; c++) {
    const startX = cx + (c - 2.5) * W * 0.22
    ctx.beginPath(); ctx.moveTo(startX, ground)
    let px = startX, py = ground
    for (let seg = 0; seg < 9; seg++) {
      px += (-W * 0.08 + Math.sin(t * 0.4 + c * seg) * W * 0.16) * (conv ? 0.4 : 1)
      py -= H / 9 + Math.abs(Math.sin(t * 0.3 + c)) * H * 0.04
      ctx.lineTo(px, py)
    }
    ctx.strokeStyle = `rgba(217,119,6,${0.4 + 0.4 * Math.abs(Math.sin(t + c))})`; ctx.lineWidth = 1.5; ctx.stroke()
  }
  const numRocks = cols ? 3 : 5
  for (let r = 0; r < numRocks; r++) {
    const rx = cx + (r - numRocks / 2 + 0.5) * W * 0.42 + Math.sin(t * 0.4 + r) * W * 0.1
    const ry = ground - H * (r / numRocks + 0.1) - Math.abs(Math.sin(t * 0.35 + r)) * H * 0.22
    const rs = (9 + r * 4) * (conv ? 0.45 : 1)
    ctx.beginPath()
    for (let a = 0; a < 6; a++) {
      const ang = a / 6 * Math.PI * 2, rr = rs * (0.7 + 0.3 * Math.abs(Math.sin(a * 3 + r)))
      a === 0 ? ctx.moveTo(rx + rr * Math.cos(ang), ry + rr * Math.sin(ang)) : ctx.lineTo(rx + rr * Math.cos(ang), ry + rr * Math.sin(ang))
    }
    ctx.closePath()
    const g = ctx.createRadialGradient(rx, ry, 0, rx, ry, rs)
    g.addColorStop(0, '#d97706'); g.addColorStop(1, '#451a03')
    ctx.fillStyle = g; ctx.fill()
    ctx.strokeStyle = 'rgba(245,158,11,0.45)'; ctx.lineWidth = 1; ctx.stroke()
  }
  const sw = (t % 2.5) / 2.5
  ctx.beginPath(); ctx.ellipse(cx, ground, W * 2.2 * sw, h * 0.045 * sw, 0, 0, Math.PI * 2)
  ctx.strokeStyle = `rgba(217,119,6,${1 - sw})`; ctx.lineWidth = 2; ctx.stroke()
}

function drawLight(ctx: CanvasRenderingContext2D, w: number, h: number, t: number, force: number, signs: Sign[]) {
  ctx.fillStyle = '#000'; ctx.fillRect(0, 0, w, h)
  const cx = w / 2, cy = h / 2
  const conv = signs.includes('convergence')
  const cols = signs.includes('column')
  const lev = signs.includes('levitation')
  const oy = lev ? -h * 0.12 : 0
  const rays = cols ? 4 : 14
  for (let r = 0; r < rays; r++) {
    const ang = r / rays * Math.PI * 2 + t * 0.18
    const len = Math.min(w, h) * (lev ? 0.28 : 0.48) * (0.8 + force * 0.002)
    const spread = cols ? 0.018 : 0.052
    const grad = ctx.createLinearGradient(cx, cy + oy, cx + Math.cos(ang) * len, cy + oy + Math.sin(ang) * len)
    grad.addColorStop(0, 'rgba(255,253,200,0.9)'); grad.addColorStop(0.5, 'rgba(253,224,71,0.38)'); grad.addColorStop(1, 'rgba(251,191,36,0)')
    ctx.beginPath(); ctx.moveTo(cx, cy + oy)
    ctx.lineTo(cx + Math.cos(ang - spread) * len, cy + oy + Math.sin(ang - spread) * len)
    ctx.lineTo(cx + Math.cos(ang + spread) * len, cy + oy + Math.sin(ang + spread) * len)
    ctx.closePath(); ctx.fillStyle = grad; ctx.fill()
  }
  const cg = ctx.createRadialGradient(cx, cy + oy, 0, cx, cy + oy, w * (conv ? 0.09 : 0.18))
  cg.addColorStop(0, 'rgba(255,255,240,1)'); cg.addColorStop(0.5, 'rgba(253,224,71,0.6)'); cg.addColorStop(1, 'rgba(251,191,36,0)')
  ctx.beginPath(); ctx.arc(cx, cy + oy, w * (conv ? 0.09 : 0.18), 0, Math.PI * 2); ctx.fillStyle = cg; ctx.fill()
  for (let s = 0; s < 22; s++) {
    const ang = s / 22 * Math.PI * 2 + t
    const dist = w * (0.12 + 0.18 * ((s * 7) % 11) / 11)
    ctx.beginPath(); ctx.arc(cx + dist * Math.cos(ang), cy + oy + dist * Math.sin(ang), 1 + Math.abs(Math.sin(t * 2.5 + s)), 0, Math.PI * 2)
    ctx.fillStyle = `rgba(255,253,200,${0.4 + 0.45 * Math.abs(Math.sin(t * 1.8 + s))})`; ctx.fill()
  }
}
