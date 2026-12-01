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

// ── חילוץ תת-סעיף (כמו lookup.subsection) — לפי עץ הסימונים, לא לפי הזחה ─────────
const HEB = 'אבגדהוזחטיכלמנסעפצקרשת'
const ROMAN = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X']
const MARK = '\\((?:[א-ת]{1,2}\\d{0,2}[א-ת]{0,2}|\\d{1,3}[א-ת]{0,2}|[IVX]{1,4})\\)'

function succ(cur: string, m: string): boolean {
  if (m === cur) return false
  if (ROMAN.includes(cur)) return ROMAN.indexOf(m) === ROMAN.indexOf(cur) + 1 && ROMAN.includes(m)
  if (m.length === cur.length && cur.length > 1 && m.slice(0, -1) === cur.slice(0, -1) &&
      HEB.includes(cur.slice(-1)) && HEB.includes(m.slice(-1)))
    return HEB.indexOf(m.slice(-1)) === HEB.indexOf(cur.slice(-1)) + 1
  const sc = /^([א-ת]+)(\d+)$/.exec(cur), sm = /^([א-ת]+)(\d+)$/.exec(m)
  if (sc && sm && sc[1] === sm[1]) return parseInt(sm[2], 10) === parseInt(sc[2], 10) + 1
  if (m.startsWith(cur) && m.length > cur.length) return true
  const dc = /^\d+/.exec(cur)
  if (dc) {
    const dm = /^\d+(?=$|[א-ת])/.exec(m)
    return !!dm && parseInt(dm[0], 10) === parseInt(dc[0], 10) + 1
  }
  const i = HEB.indexOf(cur[0])
  return i >= 0 && i + 1 < HEB.length && m === HEB[i + 1]
}

function tree(text: string): { path: string[]; off: number }[] {
  const stack: string[] = []
  const out: { path: string[]; off: number }[] = []
  const line = new RegExp('^[ \\t]*((?:' + MARK + ')+)', 'gm')
  const indented = new RegExp('^[ \\t]+' + MARK, 'm').test(text)   // יש הזחה לרמות מקוננות → עמודה 0 = רמה עליונה
  let lm: RegExpExecArray | null
  while ((lm = line.exec(text))) {
    const col0 = !/^\s/.test(lm[0])
    const marks = [...lm[1].matchAll(new RegExp(MARK, 'g'))].map(x => x[0].slice(1, -1))
    marks.forEach((m, k) => {
      if (k === 0 && col0 && indented && stack.length) {
        stack.length = 0
      } else if (k === 0) {
        let lvl = -1
        for (let d = stack.length - 1; d >= 0; d--) if (succ(stack[d], m)) { lvl = d; break }
        if (lvl >= 0) stack.splice(lvl)
      }
      stack.push(m)
      out.push({ path: [...stack], off: lm!.index })
    })
  }
  return out
}

export function subsection(text: string, pathParts: string[]): { excerpt: string; ambiguous: string[] } {
  const nodes = tree(text)
  const want = pathParts.join('\u0000')
  const i = nodes.findIndex(n => n.path.join('\u0000') === want)
  if (i < 0) return { excerpt: '', ambiguous: [] }
  const off = nodes[i].off
  const next = nodes.slice(i + 1).find(n => n.path.length <= pathParts.length && n.off > off)
  return { excerpt: text.slice(off, next ? next.off : text.length).trim(), ambiguous: [] }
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
