'use client'

import { useState } from 'react'
import type { Verification, VerificationItem } from '@/types'

// ============================================================
// פאנל אימות — תוצאת המאמת של הסקיל לכל תשובה
// 🟢 עבר / 🔴 לא לשלוח / 🟡 לאימות ידני / ⚪ המאמת לא זמין
// הניסוח מצהיר רק על מה שנבדק בפועל.
// ============================================================

const LAW_NAMES: Record<string, string> = {
  ordinance: 'פקודה', realestate: 'מיסוי מקרקעין', vat: 'מע"מ', ni: 'ביטוח לאומי', encouragement: 'עידוד',
}

function Row({ item, tone }: { item: VerificationItem; tone: 'red' | 'amber' | 'green' }) {
  const color = tone === 'red' ? 'text-rose-300' : tone === 'amber' ? 'text-amber-200' : 'text-emerald-300'
  const label = item.cite
    ? `סעיף ${item.cite}${item.law ? ` · ${LAW_NAMES[item.law] ?? item.law}` : ''}`
    : item.name ?? item.match ?? ''
  const detail = item.message ?? item.status ?? ''
  return (
    <li className="flex flex-col gap-0.5 py-1.5 border-b border-slate-700/40 last:border-0">
      <span className={`font-semibold ${color}`}>{label}{item.line ? <span className="text-slate-500 font-normal"> · שורה {item.line}</span> : null}</span>
      {detail && <span className="text-slate-400">{detail}</span>}
      {item.source && <span className="text-slate-500">מקור: {item.source}</span>}
    </li>
  )
}

export default function VerificationPanel({ v }: { v: Verification | 'pending' }) {
  const [open, setOpen] = useState(false)

  if (v === 'pending') {
    return (
      <div className="mt-4 flex items-center gap-2 text-xs text-slate-400" role="status">
        <span className="h-2 w-2 rounded-full bg-teal-400 animate-pulse" />
        מאמת ציטוטים מול נוסח החוק…
      </div>
    )
  }

  if (!v.available) {
    return (
      <div className="mt-4 rounded-lg border border-slate-600/50 bg-slate-800/40 px-3 py-2 text-xs text-slate-400">
        ⚪ <strong className="text-slate-300">התשובה לא אומתה</strong> — המאמת האוטומטי אינו זמין בסביבה זו. יש לבדוק סעיפים ונתונים ידנית לפני שימוש.
      </div>
    )
  }

  const red = v.red ?? []
  const cites = v.cites ?? []
  const checkedCites = cites.filter(c => !c.red && c.status && !c.status.startsWith('⚪'))
  const unchecked = cites.filter(c => c.status?.startsWith('⚪'))
  const authorities = v.authorities ?? []
  const warnings = (v.lint ?? []).filter(l => !l.red)
  const amber = [...authorities, ...warnings, ...unchecked]

  const tone = red.length ? 'red' : amber.length ? 'amber' : 'green'
  const box = {
    red:   'border-rose-500/50 bg-rose-950/30',
    amber: 'border-amber-400/40 bg-amber-950/20',
    green: 'border-emerald-500/40 bg-emerald-950/20',
  }[tone]
  const headline = {
    red:   `🔴 נמצאו ${red.length} בעיות — לא להעביר ללקוח לפני תיקון`,
    amber: `🟢 עבר את הבדיקות האוטומטיות · 🟡 ${amber.length} פריטים לאימות ידני`,
    green: '🟢 עבר את הבדיקות האוטומטיות',
  }[tone]

  return (
    <div className={`mt-4 rounded-lg border ${box} text-xs`}>
      <button
        type="button"
        onClick={() => setOpen(o => !o)}
        aria-expanded={open}
        className="w-full flex items-center justify-between gap-3 px-3 py-2 text-right"
      >
        <span className="font-semibold text-slate-200">{headline}</span>
        <span className="text-slate-400 shrink-0">
          {checkedCites.length} סעיפים אומתו{v.n_params ? ` · ${v.n_params} פרמטרים` : ''} {open ? '▴' : '▾'}
        </span>
      </button>

      {open && (
        <div className="px-3 pb-3 space-y-3">
          {red.length > 0 && (
            <section>
              <h4 className="text-rose-300 font-bold mb-1">שגיאות שנמצאו</h4>
              <ul>{red.map((r, i) => <Row key={`r${i}`} item={r} tone="red" />)}</ul>
            </section>
          )}
          {amber.length > 0 && (
            <section>
              <h4 className="text-amber-200 font-bold mb-1">לאימות ידני (פסיקה, חוזרים וחוקים שאינם בספרייה)</h4>
              <ul>{amber.map((r, i) => <Row key={`a${i}`} item={r} tone="amber" />)}</ul>
            </section>
          )}
          {checkedCites.length > 0 && (
            <section>
              <h4 className="text-emerald-300 font-bold mb-1">סעיפים שנמצאו בנוסח החוק</h4>
              <p className="text-slate-300 leading-6">
                {checkedCites.map(c => `${c.cite}${c.law && c.law !== 'ordinance' ? ` (${LAW_NAMES[c.law] ?? c.law})` : ''}`).join(' · ')}
              </p>
            </section>
          )}
          <p className="text-slate-500 leading-5">
            הבדיקה מאמתת קיום סעיפים ותתי-סעיפים בנוסח המשולב (ספר החוקים הפתוח), סעיפים מבוטלים, טענות שגויות ידועות ופרמטרים לשנת {v.year ?? 'המס'}.
            היא אינה מאמתת את הניתוח עצמו, חישובים אחרים או פסיקה — ואינה תחליף לבדיקת בעל רישיון.
          </p>
        </div>
      )}
    </div>
  )
}
