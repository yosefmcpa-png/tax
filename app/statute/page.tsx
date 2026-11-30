'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'

// ============================================================
// /statute — ספריית החקיקה: שליפת סעיף/תת-סעיף וחיפוש מילולי
// אותה ספרייה שהסוכן והמאמת משתמשים בה.
// ============================================================

interface Law { key: string; title: string; sections: number; revision: string | null }
interface Hit { law: string; lawTitle: string; section: string; title: string; text: string; excerptOf?: string; ambiguous?: string[]; revision: string | null; disclaimer: string }
interface Result { law: string; lawTitle: string; section: string; title: string; snippet: string }

const EXAMPLES: Array<[string, string, string]> = [
  ['ordinance', '62א(א1)', 'חברה עתירת יגיעה אישית'],
  ['ordinance', '81ב', 'תוספת 2% רווחים כלואים'],
  ['ordinance', '121ב', 'מס יסף'],
  ['realestate', '49ב', 'פטור דירת מגורים'],
  ['realestate', '9(ג1ג)(2)', 'משפר דיור — מס רכישה'],
  ['vat', '67', 'דו"ח תקופתי מע"מ'],
]

export default function StatutePage() {
  const [laws, setLaws] = useState<Law[]>([])
  const [law, setLaw] = useState('ordinance')
  const [section, setSection] = useState('')
  const [query, setQuery] = useState('')
  const [hits, setHits] = useState<Hit[] | null>(null)
  const [results, setResults] = useState<Result[] | null>(null)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState('')
  const [copied, setCopied] = useState('')

  useEffect(() => {
    fetch('/api/statute').then(r => r.json()).then(d => setLaws(d.laws ?? [])).catch(() => setMsg('טעינת רשימת החוקים נכשלה'))
  }, [])

  async function lookup(l = law, s = section) {
    if (!s.trim()) return
    setBusy(true); setMsg(''); setResults(null)
    try {
      const r = await fetch(`/api/statute?law=${encodeURIComponent(l)}&s=${encodeURIComponent(s.trim())}`).then(r => r.json())
      setHits(r.hits ?? [])
      if (!r.hits?.length) setMsg(`סעיף ${s} לא נמצא בספרייה. אם הוא קיים בחוק — יש לאמת מול נבו/רשומות.`)
    } catch { setMsg('שגיאה בשליפה') } finally { setBusy(false) }
  }

  async function search() {
    if (!query.trim()) return
    setBusy(true); setMsg(''); setHits(null)
    try {
      const r = await fetch(`/api/statute?q=${encodeURIComponent(query.trim())}&law=${encodeURIComponent(law)}`).then(r => r.json())
      setResults(r.results ?? [])
      if (!r.results?.length) setMsg('לא נמצאו התאמות. נסה מונח קצר יותר או צורה אחרת של המילה.')
    } catch { setMsg('שגיאה בחיפוש') } finally { setBusy(false) }
  }

  function open(l: string, s: string) {
    setLaw(l); setSection(s); lookup(l, s)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  async function copyCite(h: Hit) {
    const cite = `סעיף ${h.section} ל${h.lawTitle}`
    try { await navigator.clipboard.writeText(cite); setCopied(h.section); setTimeout(() => setCopied(''), 1500) } catch { /* ignore */ }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6" dir="rtl">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-start justify-between gap-4 mb-6">
          <div>
            <h1 className="text-xl font-bold text-white">📜 ספריית החקיקה</h1>
            <p className="text-slate-400 text-sm mt-1">
              {laws.length ? `${laws.length} חוקים ותקנות · ${laws.reduce((a, l) => a + l.sections, 0).toLocaleString('he-IL')} סעיפים` : 'טוען…'}
              {' '}— אותה ספרייה שהסוכן קורא לפני כל ציטוט, ושהמאמת בודק מולה כל תשובה.
            </p>
          </div>
          <Link href="/" className="text-sm px-3 py-1.5 rounded-lg border border-slate-700 text-slate-400 hover:text-slate-200 transition shrink-0">← לצ&apos;אט</Link>
        </div>

        <div className="grid md:grid-cols-2 gap-3 mb-4">
          <form className="rounded-xl border border-slate-700/50 bg-slate-900/60 p-4 space-y-3" onSubmit={e => { e.preventDefault(); lookup() }}>
            <h2 className="text-sm font-semibold text-slate-300">שליפת סעיף</h2>
            <label className="block text-xs text-slate-500">
              חוק / תקנות
              <select value={law} onChange={e => setLaw(e.target.value)}
                className="mt-1 w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200">
                {laws.map(l => <option key={l.key} value={l.key}>{l.title}</option>)}
              </select>
            </label>
            <label className="block text-xs text-slate-500">
              סעיף (אפשר תת-סעיף, למשל 121ב(א1))
              <input value={section} onChange={e => setSection(e.target.value)} placeholder="62א(א1)" dir="rtl"
                className="mt-1 w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-teal-500" />
            </label>
            <button disabled={busy} className="w-full py-2 rounded-lg bg-teal-500/20 border border-teal-500/50 text-teal-300 text-sm font-semibold hover:bg-teal-500/30 disabled:opacity-50">הצג נוסח</button>
          </form>

          <form className="rounded-xl border border-slate-700/50 bg-slate-900/60 p-4 space-y-3" onSubmit={e => { e.preventDefault(); search() }}>
            <h2 className="text-sm font-semibold text-slate-300">חיפוש מילולי</h2>
            <label className="block text-xs text-slate-500">
              מילות חיפוש (בחוק שנבחר בטופס השליפה)
              <input value={query} onChange={e => setQuery(e.target.value)} placeholder="דירת מגורים מזכה"
                className="mt-1 w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 focus:outline-none focus:border-teal-500" />
            </label>
            <div className="flex flex-wrap gap-1.5">
              {EXAMPLES.map(([l, s, label]) => (
                <button type="button" key={l + s} onClick={() => open(l, s)}
                  className="text-xs px-2 py-1 rounded-full border border-slate-700 text-slate-400 hover:text-teal-300 hover:border-teal-500/50">
                  {s} · {label}
                </button>
              ))}
            </div>
            <button disabled={busy} className="w-full py-2 rounded-lg bg-slate-700/40 border border-slate-600 text-slate-200 text-sm font-semibold hover:bg-slate-700/70 disabled:opacity-50">חפש</button>
          </form>
        </div>

        {msg && <p className="text-sm text-amber-200 mb-4" role="status">{msg}</p>}

        {results && results.length > 0 && (
          <ul className="space-y-2 mb-6">
            {results.map(r => (
              <li key={r.law + r.section}>
                <button onClick={() => open(r.law, r.section)}
                  className="w-full text-right rounded-xl border border-slate-700/50 bg-slate-900/60 p-3 hover:border-teal-500/40 transition">
                  <span className="text-sm font-semibold text-teal-300">סעיף {r.section}</span>
                  <span className="text-sm text-slate-300"> — {r.title}</span>
                  <span className="block text-xs text-slate-500 mt-0.5">{r.lawTitle}</span>
                  <span className="block text-xs text-slate-400 mt-1 leading-5">…{r.snippet}…</span>
                </button>
              </li>
            ))}
          </ul>
        )}

        {hits && hits.map(h => (
          <article key={h.law + h.section} className="rounded-xl border border-teal-500/25 bg-slate-900/70 p-5 mb-4">
            <header className="flex flex-wrap items-start justify-between gap-3 mb-3 pb-3 border-b border-slate-700/60">
              <div>
                <h2 className="text-lg font-bold text-white">סעיף {h.section} <span className="text-slate-400 font-normal">— {h.title}</span></h2>
                <p className="text-xs text-slate-500 mt-0.5">{h.lawTitle}{h.excerptOf ? ` · קטע מתוך סעיף ${h.excerptOf}` : ''}</p>
              </div>
              <button onClick={() => copyCite(h)} className="text-xs px-3 py-1.5 rounded-lg border border-slate-600 text-slate-300 hover:border-teal-500/60">
                {copied === h.section ? '✓ הועתק' : 'העתק מראה מקום'}
              </button>
            </header>
            {h.ambiguous?.length ? (
              <p className="text-xs text-amber-200 mb-3">⚠️ הסימון {h.ambiguous.map(a => `(${a})`).join(', ')} מופיע יותר מפעם אחת בטווח — ייתכן שמוצג פרט מקונן. בדוק מול הסעיף המלא {h.excerptOf}.</p>
            ) : null}
            <div className="text-sm text-slate-200 leading-7 whitespace-pre-wrap">{h.text}</div>
            <p className="text-xs text-slate-500 mt-4 pt-3 border-t border-slate-800">מקור: ספר החוקים הפתוח ({h.revision ?? 'תאריך נוסח לא ידוע'}) — {h.disclaimer}</p>
          </article>
        ))}
      </div>
    </div>
  )
}
