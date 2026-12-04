'use client'

import { useEffect, useState } from 'react'
import Link from 'next/link'

// ============================================================
// /statute — ספריית החקיקה: שליפת סעיף/תת-סעיף וחיפוש מילולי
// אותה ספרייה שהסוכן והמאמת משתמשים בה.
// ============================================================

interface Law { key: string; title: string; sections: number; revision: string | null }
interface Hit { amendments?: { name: string; published: string; issue: number | null; page: number | null; url: string; reflected: boolean }[]; official?: string; law: string; lawTitle: string; section: string; title: string; text: string; excerptOf?: string; ambiguous?: string[]; revision: string | null; disclaimer: string }
interface Amendment { name: string; published: string; series: string; issue: number | null; page: number | null; in_corpus?: boolean }
interface LawStatus { title: string; tracked: boolean; status: string; stale?: boolean; official_latest_publication?: string | null; corpus_revision?: string | null; amendments?: Amendment[] }
interface Param { label: string; value: number; kind: string; law: string | null; section: string; found: boolean | null; status: string }
interface Status { official: { checked_at: string; official_source: string; laws: Record<string, LawStatus> } | null; params: { checked_at: string; tax_year: number; params: Param[] } | null }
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
  const [status, setStatus] = useState<Status | null>(null)

  useEffect(() => {
    fetch('/api/statute').then(r => r.json()).then(d => setLaws(d.laws ?? [])).catch(() => setMsg('טעינת רשימת החוקים נכשלה'))
    fetch('/api/statute?status=1').then(r => r.json()).then(setStatus).catch(() => null)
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

        {status?.official && (() => {
          const rows = Object.entries(status.official.laws).filter(([, r]) => r.tracked)
          const stale = rows.filter(([, r]) => r.stale)
          const params = status.params?.params ?? []
          const pOk = params.filter(p => p.found).length
          const pBad = params.filter(p => p.found === false)
          const pExt = params.filter(p => p.found === null).length
          return (
            <details className={`rounded-xl border mb-4 ${stale.length || pBad.length ? 'border-amber-400/40 bg-amber-950/20' : 'border-emerald-500/30 bg-emerald-950/15'}`}>
              <summary className="cursor-pointer px-4 py-3 text-sm text-slate-200">
                {stale.length || pBad.length ? '⚠️' : '✅'} <strong>עדכניות מול המקור הרשמי</strong>
                <span className="text-slate-400"> — {rows.length - stale.length}/{rows.length} חוקים כוללים את כל התיקונים הרשמיים האחרונים · {pOk} פרמטרים אומתו בנוסח החוק{pBad.length ? ` · ${pBad.length} לא נמצאו` : ''} · נבדק {status.official.checked_at.slice(0, 10)}</span>
              </summary>
              <div className="px-4 pb-4 text-xs space-y-4">
                <p className="text-slate-400">מקור רשמי: {status.official.official_source}. לכל חוק נשלפת רשימת החוקים המתקנים עם מראה המקום ברשומות, וכל תיקון נבדק מול רשימת התיקונים של הנוסח שבספרייה.</p>
                <table className="w-full text-right">
                  <thead><tr className="text-slate-500"><th className="py-1 font-medium">חוק</th><th className="font-medium">תיקון רשמי אחרון</th><th className="font-medium">מצב</th></tr></thead>
                  <tbody>
                    {rows.map(([k, r]) => (
                      <tr key={k} className="border-t border-slate-800 align-top">
                        <td className="py-1.5 text-slate-200">{r.title}</td>
                        <td className="text-slate-300">{r.amendments?.[0] ? `${r.amendments[0].name} (${r.amendments[0].series} ${r.amendments[0].issue ?? ''}, עמ' ${r.amendments[0].page ?? '?'}, ${r.amendments[0].published})` : '—'}</td>
                        <td className={r.stale ? 'text-amber-200' : 'text-emerald-300'}>{r.status}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {params.length > 0 && (
                  <div>
                    <p className="text-slate-300 font-semibold mb-1">פרמטרי שנת המס {status.params?.tax_year} — מקור לכל ערך</p>
                    <p className="text-slate-400 mb-2">{pOk} ערכים נמצאו בנוסח הסעיף שממנו נלקחו; {pExt} ממקור רשמי שאינו בספרייה (לאימות ידני).</p>
                    <ul className="grid md:grid-cols-2 gap-x-4">
                      {params.map(p => (
                        <li key={p.label} className="flex justify-between gap-2 border-t border-slate-800 py-1">
                          <span className="text-slate-300">{p.label}: <span className="text-slate-100">{p.value < 1 ? `${+(p.value * 100).toFixed(2)}%` : p.value.toLocaleString('he-IL')}</span></span>
                          <span className={p.found ? 'text-emerald-300' : p.found === false ? 'text-rose-300' : 'text-amber-200'}>{p.status}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </details>
          )
        })()}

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
            {h.amendments?.map(a => (
              <p key={a.url} className="text-xs mt-1 text-slate-300">
                {a.reflected ? '✓' : '⚠️'} תוקן ב{a.name} (ס&quot;ח {a.issue ?? '?'}, עמ&apos; {a.page ?? '?'}, {a.published}) —{' '}
                <a href={a.url} target="_blank" rel="noopener noreferrer" className="text-teal-300 underline">המסמך הרשמי ברשומות</a>
                {a.reflected ? ' · משולב בנוסח' : ' · לא מסומן בנוסח — לבדוק'}
              </p>
            ))}
            {h.official && <p className="text-xs text-slate-400 mt-1">{h.official.replace(/^_|_$/g, '')}</p>}
          </article>
        ))}
      </div>
    </div>
  )
}
