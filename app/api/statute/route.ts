import { NextRequest, NextResponse } from 'next/server'
import { checkRateLimit } from '@/lib/db/sqlite'
import { listLaws, lookupSection, searchStatute, officialStatus, paramProvenance } from '@/lib/tax/statute'

// GET /api/statute                    → רשימת החוקים בספרייה
// GET /api/statute?law=ordinance&s=62א → נוסח סעיף / תת-סעיף
// GET /api/statute?status=1          → עדכניות מול המקור הרשמי + מקור לכל פרמטר
// GET /api/statute?q=דירת מגורים&law=realestate → חיפוש
export const runtime = 'nodejs'

export async function GET(req: NextRequest) {
  const ip = req.headers.get('x-forwarded-for') ?? 'local'
  if (!checkRateLimit(`statute:${ip}`, 120, 60_000)) {
    return NextResponse.json({ error: 'Rate limit — נסה בעוד דקה' }, { status: 429 })
  }
  const sp = req.nextUrl.searchParams
  const law = sp.get('law') ?? undefined
  const s = sp.get('s')?.trim()
  const q = sp.get('q')?.trim()
  if (sp.get('status')) return NextResponse.json({ official: officialStatus(), params: paramProvenance() })
  if (law && s) return NextResponse.json({ hits: lookupSection(law, s.slice(0, 40)) })
  if (q) return NextResponse.json({ results: searchStatute(q.slice(0, 200), law, 25) })
  return NextResponse.json({ laws: listLaws() })
}
