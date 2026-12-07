import type { ExtractedData } from '@/types'

// ממיר את תגובת ה-JSON של פעולת "חלץ נתונים" לטבלת Markdown
// (כך שהעתקה / הדפסה / הקראה עובדות כמו בכל דוח אחר)
export function extractDataToMarkdown(raw: string): string {
  const data = parseJsonLoose(raw)
  if (!data) return raw

  const cell = (v: string) => v.replace(/\|/g, '\\|').replace(/\n/g, ' ')
  const list = (arr?: string[]) => (arr?.length ? arr.join(', ') : 'לא צוינו')
  const amounts = data.disputed_amounts?.length
    ? data.disputed_amounts
        .map(d => `${typeof d.amount === 'number' ? d.amount.toLocaleString('he-IL') : '?'} ${d.currency ?? ''}`.trim())
        .join(', ')
    : 'לא צוינו'

  const rows: Array<[string, string]> = [
    ['סוג המסמך',    data.document_type || 'לא צוין'],
    ['תאריך המסמך',  data.document_date || 'לא צוין'],
    ['תאריכי יעד',   list(data.deadlines)],
    ['צדדים מעורבים', list(data.involved_parties)],
    ['סכומים במחלוקת', amounts],
    ['סעיפי חוק',    list(data.mentioned_law_sections)],
  ]

  return `## סיכום נתונים\n\n| שדה | ערך |\n|---|---|\n${rows.map(([k, v]) => `| **${k}** | ${cell(v)} |`).join('\n')}\n`
}

function parseJsonLoose(raw: string): Partial<ExtractedData> | null {
  const fenced = raw.match(/```(?:json)?\s*([\s\S]*?)```/)
  const candidate = fenced ? fenced[1] : raw
  const start = candidate.indexOf('{')
  const end   = candidate.lastIndexOf('}')
  if (start === -1 || end <= start) return null
  try {
    const parsed = JSON.parse(candidate.slice(start, end + 1))
    return parsed && typeof parsed === 'object' ? parsed as Partial<ExtractedData> : null
  } catch {
    return null
  }
}
