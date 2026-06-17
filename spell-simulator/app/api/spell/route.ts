import { NextRequest, NextResponse } from 'next/server'
import { SpellPayload } from './types'

declare global {
  var __currentSpell: SpellPayload | null
}

globalThis.__currentSpell ??= null

export async function POST(req: NextRequest) {
  try {
    const body = await req.json()

    // Expect ONLY classification result, not image
    if (!body.element) {
      return NextResponse.json(
        { error: 'element is required' },
        { status: 400 }
      )
    }

    globalThis.__currentSpell = body;
    console.log("Received body as:", body);
    return NextResponse.json({
      ok: true,
      spell: globalThis.__currentSpell,
    })
  } catch {
    return NextResponse.json(
      { error: 'invalid JSON' },
      { status: 400 }
    )
  }
}

export async function GET() {
  return NextResponse.json({ spell: globalThis.__currentSpell })
}