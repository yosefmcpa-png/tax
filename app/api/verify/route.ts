import { NextRequest, NextResponse } from 'next/server'
import { checkRateLimit } from '@/lib/db/sqlite'
import { verifyText } from '@/lib/tax/verify'

// POST /api/verify  { text, year? } → תוצאת המאמת של הסקיל (verify_output.py --json)
export const runtime = 'nodejs'

export async function POST(req: NextRequest) {
  const ip = req.headers.get('x-forwarded-for') ?? 'local'
  if (!checkRateLimit(`verify:${ip}`, 30, 60_000)) {
    return NextResponse.json({ error: 'Rate limit — נסה בעוד דקה' }, { status: 429 })
  }
  let body: { text?: string; year?: number }
  try { body = await req.json() } catch { return NextResponse.json({ error: 'JSON לא תקין' }, { status: 400 }) }
  const text = (body.text ?? '').slice(0, 100_000)
  if (!text.trim()) return NextResponse.json({ error: 'חסר טקסט' }, { status: 400 })
  const year = Number.isInteger(body.year) && body.year! > 2000 && body.year! < 2100 ? body.year : undefined
  return NextResponse.json(await verifyText(text, year))
}
