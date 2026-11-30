import fs from 'node:fs'
import path from 'node:path'

// ============================================================
// ספריית החקיקה של הסקיל — שליפת סעיף / תת-סעיף / חיפוש
// מקור הנתונים: skills/israeli-tax-solver/sources/laws/*.json
// (נוסח משולב בלתי רשמי מספר החוקים הפתוח — ראו _meta.disclaimer)
// מימוש זהה ל-scripts/lookup.py, כדי שהסוכן והסקיל יקראו אותו טקסט.
// ============================================================

export const SKILL_DIR = path.join(process.cwd(), 'skills', 'israeli-tax-solver')
const LAWS_DIR = path.join(SKILL_DIR, 'sources', 'laws')

interface SectionRec { title: string; amendments: string; chapter: string; text: string }
interface LawFile {
  _meta: { key: string; title: string; source: string; source_url?: string; source_revision?: string; disclaimer: string }
  sections: Record<string, SectionRec>
}

export interface LawInfo { key: string; title: string; sections: number; revision: string | null }
export interface SectionAmendment { name: string; published: string; issue: number | null; page: number | null; url: string; reflected: boolean }
export interface SectionHit {
  official?: string
  amendments?: SectionAmendment[]
  law: string
  lawTitle: string
  section: string
  title: string
  text: string
  excerptOf?: string
  ambiguous?: string[]
  revision: string | null
  disclaimer: string
}

const cache = new Map<string, LawFile>()

// ── עדכניות מול המקור הרשמי (official_watch.py ← מאגר החקיקה הלאומי של הכנסת) ──
export interface OfficialAmendment { name: string; published: string; series: string; issue: number | null; page: number | null; kind: string; in_corpus?: boolean; corpus_ref?: string | null }
export interface OfficialLawStatus {
  title: string; tracked: boolean; status: string; stale?: boolean
  knesset_id?: number; official_latest_publication?: string | null
  corpus_revision?: string | null; amendments?: OfficialAmendment[]; possibly_missing?: OfficialAmendment[]
}
export interface OfficialStatus { checked_at: string; official_source: string; laws: Record<string, OfficialLawStatus> }

export function officialStatus(): OfficialStatus | null {
  const f = path.join(SKILL_DIR, 'sources', 'official_status.json')
  if (!fs.existsSync(f)) return null
  try { return JSON.parse(fs.readFileSync(f, 'utf8')) as OfficialStatus } catch { return null }
}

export function paramProvenance(): unknown | null {
  const f = path.join(SKILL_DIR, 'sources', 'param_provenance.json')
  if (!fs.existsSync(f)) return null
  try { return JSON.parse(fs.readFileSync(f, 'utf8')) } catch { return null }
}

function sectionAmendments(law: string, section: string): SectionAmendment[] {
  const f = path.join(SKILL_DIR, 'sources', 'amendment_check.json')
  if (!fs.existsSync(f)) return []
  try {
    const data = JSON.parse(fs.readFileSync(f, 'utf8')) as { laws: Record<string, { amendments: Array<{ name: string; published: string; issue: number | null; page: number | null; url: string; sections: string[]; reflected: string[] }> }> }
    const base = section.split('(')[0].split('#')[0]
    return (data.laws[law]?.amendments ?? [])
      .filter(a => a.sections.includes(base))
      .map(a => ({ name: a.name, published: a.published, issue: a.issue, page: a.page, url: a.url, reflected: a.reflected.includes(base) }))
  } catch { return [] }
}

function officialLine(law: string): string {
  const st = officialStatus()
  const r = st?.laws[law]
  if (!st || !r) return '_עדכניות מול המקור הרשמי: לא נבדקה._'
  return `_עדכניות מול מאגר החקיקה הלאומי (נבדק ${st.checked_at.slice(0, 10)}): ${r.status}_`
}

function load(key: string): LawFile | null {
  if (!/^[a-z0-9_]+$/.test(key)) return null
  if (cache.has(key)) return cache.get(key)!
  const file = path.join(LAWS_DIR, `${key}.json`)
  if (!fs.existsSync(file)) return null
  const data = JSON.parse(fs.readFileSync(file, 'utf8')) as LawFile
  cache.set(key, data)
  return data
}

export function listLaws(): LawInfo[] {
  if (!fs.existsSync(LAWS_DIR)) return []
  return fs.readdirSync(LAWS_DIR)
    .filter(f => f.endsWith('.json'))
    .map(f => f.replace(/\.json$/, ''))
    .map(key => {
      const d = load(key)!
      return { key, title: d._meta.title, sections: Object.keys(d.sections).length, revision: d._meta.source_revision ?? null }
    })
    .sort((a, b) => a.title.localeCompare(b.title, 'he'))
}

// ── חילוץ תת-סעיף (כמו lookup.subsection) ─────────────────────
const HEB = 'אבגדהוזחטיכלמנסעפצקרשת'

function nextMarker(m: string): string | null {
  if (/^\d+$/.test(m)) return String(parseInt(m, 10) + 1)
  const i = HEB.indexOf(m[0])
  return i >= 0 && i + 1 < HEB.length ? HEB[i + 1] : null
}

const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

function findFrom(re: RegExp, text: string, start: number, end: number): RegExpExecArray | null {
  re.lastIndex = start
  const m = re.exec(text)
  return m && m.index < end ? m : null
}

export function subsection(text: string, pathParts: string[]): { excerpt: string; ambiguous: string[] } {
  let start = 0
  let end = text.length
  const ambiguous: string[] = []
  for (let depth = 0; depth < pathParts.length; depth++) {
    const m = pathParts[depth]
    const lead = depth === 0 ? '' : '[ \\t]*(?:\\([^()]+\\))*'
    const re = new RegExp('^' + lead + '\\(' + esc(m) + '\\)', 'gm')
    const hit = findFrom(re, text, start, end)
    if (!hit) return { excerpt: '', ambiguous }
    if (depth > 0) {
      let count = 0
      re.lastIndex = start
      let x: RegExpExecArray | null
      while ((x = re.exec(text)) && x.index < end) count++
      if (count > 1) ambiguous.push(m)
    }
    start = hit.index
    if (depth === 0) {
      const stop = findFrom(new RegExp('^\\((?!' + esc(m) + '\\))', 'gm'), text, start + hit[0].length, end)
      if (stop) end = stop.index
      continue
    }
    const nxt = nextMarker(m)
    if (nxt) {
      const stop = findFrom(new RegExp('^[ \\t]*\\(' + esc(nxt) + '\\)', 'gm'), text, start + hit[0].length, end)
      if (stop) end = stop.index
    }
  }
  return { excerpt: text.slice(start, end).trim(), ambiguous }
}

// ── שליפת סעיף ───────────────────────────────────────────────
export function lookupSection(law: string, num: string): SectionHit[] {
  const d = load(law)
  if (!d) return []
  const secs = d.sections
  const meta = { law, lawTitle: d._meta.title, revision: d._meta.source_revision ?? null, disclaimer: d._meta.disclaimer, official: officialLine(law) }
  const clean = num.replace(/\s+/g, '').replace(/[׳']/g, '')

  const hits = Object.keys(secs).filter(k => k === clean || k.startsWith(clean + '(') || k.split('#')[0] === clean)
  if (hits.length) {
    return hits.map(k => ({ ...meta, section: k, title: secs[k].title, text: secs[k].text, amendments: sectionAmendments(law, k) }))
  }

  if (clean.includes('(')) {
    const parts = [...clean.matchAll(/\(([^()]+)\)/g)].map(m => m[1])
    const head = clean.split('(')[0]
    for (let i = parts.length; i >= 0; i--) {
      const cand = head + parts.slice(0, i).map(p => `(${p})`).join('')
      if (cand in secs && i < parts.length) {
        let r = subsection(secs[cand].text, parts.slice(i))
        if (!r.excerpt && cand !== head) r = subsection(secs[cand].text, [parts[i - 1], ...parts.slice(i)])
        if (!r.excerpt && cand !== head && head in secs) r = subsection(secs[head].text, parts)
        if (r.excerpt) {
          return [{ ...meta, section: clean, title: secs[cand].title, text: r.excerpt, excerptOf: cand, amendments: sectionAmendments(law, clean),
                    ambiguous: r.ambiguous.length ? r.ambiguous : undefined }]
        }
        break
      }
    }
  }
  return []
}

// ── חיפוש מילולי (כמו lookup.py --search) ─────────────────────
export interface SearchHit { law: string; lawTitle: string; section: string; title: string; snippet: string; score: number }

export function searchStatute(query: string, law?: string, top = 10): SearchHit[] {
  const terms = query.split(/\s+/).map(t => t.trim()).filter(t => t.length > 1)
  if (!terms.length) return []
  const keys = law ? [law] : listLaws().map(l => l.key)
  const out: SearchHit[] = []
  for (const key of keys) {
    const d = load(key)
    if (!d) continue
    for (const [sec, rec] of Object.entries(d.sections)) {
      const hay = rec.title + '\n' + rec.text
      let score = 0
      for (const t of terms) {
        const n = hay.split(t).length - 1
        if (!n) { score = 0; break }
        score += n + (rec.title.includes(t) ? 5 : 0)
      }
      if (score > 0) {
        const pos = Math.max(0, rec.text.indexOf(terms[0]) - 80)
        out.push({ law: key, lawTitle: d._meta.title, section: sec, title: rec.title,
                   snippet: rec.text.slice(pos, pos + 260).replace(/\s+/g, ' '), score })
      }
    }
  }
  return out.sort((a, b) => b.score - a.score).slice(0, top)
}

// ── זיהוי שם החוק מטקסט חופשי (לכלי הסוכן) ────────────────────
const LAW_ALIASES: Array<[RegExp, string]> = [
  [/פקוד|מס הכנסה|ordinance/i, 'ordinance'],
  [/מקרקעין|שבח|רכישה|realestate/i, 'realestate'],
  [/מע"?מ|ערך מוסף|vat/i, 'vat'],
  [/ביטוח לאומי|ב"ל|ni\b/i, 'ni'],
  [/עידוד/i, 'encouragement'],
]

export function resolveLawKey(input: string): string {
  const k = input.trim()
  if (load(k)) return k
  for (const [re, key] of LAW_ALIASES) if (re.test(k)) return key
  return 'ordinance'
}

export function formatSection(h: SectionHit, maxLen = 6000): string {
  const body = h.text.length > maxLen ? h.text.slice(0, maxLen) + `\n…[נחתך — ${h.text.length.toLocaleString()} תווים]` : h.text
  const amb = h.ambiguous?.length
    ? `\n⚠️ הסימון ${h.ambiguous.map(a => `(${a})`).join(', ')} מופיע יותר מפעם אחת בטווח — ייתכן שזה פרט מקונן; לוודא מול הסעיף המלא ${h.excerptOf}.`
    : ''
  return `## סעיף ${h.section} — ${h.lawTitle} — ${h.title}${h.excerptOf ? ` (קטע מתוך סעיף ${h.excerptOf})` : ''}${amb}\n${body}\n\n_מקור: ספר החוקים הפתוח (${h.revision ?? 'תאריך נוסח לא ידוע'}); ${h.disclaimer}_\n${(h.amendments ?? []).map(a => `_תוקן ב${a.name} (ס"ח ${a.issue ?? '?'}, עמ' ${a.page ?? '?'}, ${a.published}) — ${a.reflected ? '✓ משולב בנוסח' : '⚠️ לא מסומן בנוסח'}; מסמך רשמי: ${a.url}_`).join('\n')}${h.amendments?.length ? '\n' : ''}${h.official ?? ''}`
}
