'use client'

import { useMemo } from 'react'
import Link from 'next/link'
import TAX from '@/skills/israeli-tax-solver/scripts/tax_data.json'

interface Deadline {
  date:     string   // MM-DD
  title:    string
  desc:     string
  category: 'income' | 'vat' | 'ni' | 'corporate' | 'property'
  urgent:   boolean
}

// כל מועד עם מקור. ✅ = נוסח החוק בספריית הסקיל; 🟡 = תקנות/נוהג שאינם בספרייה — לאמת מול לוח רשות המסים / ב"ל.
const MONTHS = ['ינואר','פברואר','מרץ','אפריל','מאי','יוני','יולי','אוגוסט','ספטמבר','אוקטובר','נובמבר','דצמבר']
const pad = (n: number) => String(n).padStart(2, '0')

const DEADLINES: Deadline[] = [
  // מס הכנסה — דוח שנתי (סעיף 132)
  { date: '04-30', title: 'דו"ח שנתי (131) — מועד סטטוטורי',     desc: '✅ פקודה 132(א): "לא יאוחר מיום 30 באפריל". רשות המסים נוהגת לפרסם הארכות — לבדוק את הודעת השנה.', category: 'income', urgent: false },
  { date: '05-31', title: 'דו"ח שנתי — הנהלת חשבונות כפולה',     desc: '✅ פקודה 132(ב)(1): מי שהדו"ח שלו מבוסס על חשבונות בשיטה הכפולה — עד 31 במאי.', category: 'income', urgent: true },

  // מקדמות 10% לפי 175(א) — 15 בכל חודש פברואר–נובמבר
  ...Array.from({ length: 10 }, (_, i) => ({
    date: `${pad(i + 2)}-15`, title: `מקדמת מס הכנסה — ${MONTHS[i + 1]}`,
    desc: '✅ פקודה 175(א): מקדמה של 10% מהמס לשנה הקובעת, ב-15 לכל חודש פברואר–נובמבר (למי שאינו משלם מקדמות לפי מחזור — 175(ב)).',
    category: 'income' as const, urgent: false,
  })),

  // מע"מ — דיווח דו-חודשי (67(א2)): 15 בחודש שאחרי תום התקופה
  ...[[1,2],[3,4],[5,6],[7,8],[9,10],[11,12]].map(([a, b]) => ({
    date: `${pad(b === 12 ? 1 : b + 1)}-15`, title: `דו"ח מע"מ ${MONTHS[a - 1]}–${MONTHS[b - 1]} (דו-חודשי)`,
    desc: '🟡 15 בחודש שלאחר תום תקופת הדיווח (תקנה 23 לתקנות מע"מ — המועד אינו בנוסח שבספרייה). דיווח דו-חודשי לעוסק שמחזורו עד 1,775,000 ₪ (67(א2) — ✅).',
    category: 'vat' as const, urgent: false,
  })),

  // ביטוח לאומי — מקדמות עצמאים
  ...Array.from({ length: 12 }, (_, i) => ({
    date: `${pad(i + 1)}-15`, title: `מקדמת ביטוח לאומי לעצמאי — ${MONTHS[i]}`,
    desc: '🟡 לפי תקנות הביטוח הלאומי (תשלום דמי ביטוח) — לא בספרייה; לבדוק בהודעת התשלום של המוסד.',
    category: 'ni' as const, urgent: false,
  })),
]

const CAT_COLORS: Record<Deadline['category'], { bg: string; text: string; border: string; label: string }> = {
  income:    { bg: 'bg-teal-500/10',   text: 'text-teal-300',   border: 'border-teal-500/30',   label: 'מס הכנסה'  },
  vat:       { bg: 'bg-purple-500/10', text: 'text-purple-300', border: 'border-purple-500/30', label: 'מע"מ'      },
  ni:        { bg: 'bg-blue-500/10',   text: 'text-blue-300',   border: 'border-blue-500/30',   label: 'ביטוח לאומי' },
  corporate: { bg: 'bg-amber-500/10',  text: 'text-amber-300',  border: 'border-amber-500/30',  label: 'מס חברות'  },
  property:  { bg: 'bg-rose-500/10',   text: 'text-rose-300',   border: 'border-rose-500/30',   label: 'מקרקעין'   },
}

export default function DeadlinesPage() {
  const now   = new Date()
  const year  = now.getFullYear()
  const today = now.toISOString().slice(0, 10)

  const enriched = useMemo(() => {
    const days = (iso: string) => Math.ceil((new Date(iso).getTime() - now.getTime()) / (1000 * 60 * 60 * 24))
    return DEADLINES.map(d => {
      const thisYear = `${year}-${d.date}`
      const passed = days(thisYear) < 0
      // מועד שחלף השנה — המופע הבא שלו בשנה הבאה (לרשימת "קרובים"); המופע שחלף — לרשימת "עברו"
      const next = passed ? `${year + 1}-${d.date}` : thisYear
      return { ...d, fullDate: next, daysLeft: days(next), passedThisYear: passed, daysSince: -days(thisYear) }
    }).sort((a, b) => a.daysLeft - b.daysLeft)
  }, [year]) // eslint-disable-line react-hooks/exhaustive-deps

  const upcoming = enriched.slice(0, 12)
  const past     = enriched.filter(d => d.passedThisYear).sort((a, b) => a.daysSince - b.daysSince).slice(0, 4)

  const nextDeadline = upcoming[0]

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-4 md:p-6" dir="rtl">
      <div className="max-w-3xl mx-auto">

        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-xl font-bold text-white">מועדים קריטיים {year}</h1>
            <p className="text-slate-500 text-sm mt-0.5">היום: {new Date(today).toLocaleDateString('he-IL', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}</p>
          </div>
          <Link href="/demo" className="text-sm px-3 py-1.5 rounded-lg border border-slate-700 text-slate-400 hover:text-slate-200 transition">← חזרה</Link>
        </div>

        {/* Next deadline banner */}
        {nextDeadline && (
          <div className={`rounded-xl p-4 mb-6 border ${nextDeadline.daysLeft <= 7 ? 'border-rose-500/40 bg-rose-500/10' : nextDeadline.daysLeft <= 30 ? 'border-amber-500/40 bg-amber-500/10' : 'border-teal-500/30 bg-teal-500/10'}`}>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold text-slate-400 mb-1">המועד הקרוב ביותר</p>
                <p className="text-base font-bold text-white">{nextDeadline.title}</p>
                <p className="text-sm text-slate-400 mt-0.5">{nextDeadline.desc}</p>
              </div>
              <div className="text-center flex-shrink-0 pr-2">
                <div className={`text-3xl font-black ${nextDeadline.daysLeft <= 7 ? 'text-rose-400' : nextDeadline.daysLeft <= 30 ? 'text-amber-400' : 'text-teal-400'}`}>
                  {nextDeadline.daysLeft}
                </div>
                <div className="text-xs text-slate-500">ימים</div>
              </div>
            </div>
          </div>
        )}

        {/* Category filter legend */}
        <div className="flex flex-wrap gap-2 mb-5">
          {Object.entries(CAT_COLORS).filter(([cat]) => DEADLINES.some(d => d.category === cat)).map(([cat, c]) => (
            <span key={cat} className={`text-xs px-2 py-1 rounded-full border ${c.bg} ${c.text} ${c.border}`}>
              {c.label}
            </span>
          ))}
        </div>

        {/* Upcoming */}
        <h2 className="text-sm font-semibold text-slate-400 mb-3">מועדים קרובים</h2>
        <div className="space-y-2 mb-8">
          {upcoming.map((d, i) => {
            const c = CAT_COLORS[d.category]
            const urgency = d.daysLeft <= 7 ? 'border-rose-500/50' : d.daysLeft <= 30 ? 'border-amber-500/30' : 'border-slate-700/50'
            return (
              <div key={i} className={`rounded-xl border ${urgency} bg-slate-900/60 p-3 flex items-center gap-4`}>
                {/* Date */}
                <div className="flex-shrink-0 w-12 text-center">
                  <div className="text-lg font-black text-slate-300">{d.date.split('-')[1]}</div>
                  <div className="text-xs text-slate-600">{['ינו','פבר','מרץ','אפר','מאי','יוני','יולי','אוג','ספט','אוק','נוב','דצ'][parseInt(d.date.split('-')[0])-1]}</div>
                </div>
                {/* Content */}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-semibold text-slate-200">{d.title}</p>
                  <p className="text-xs text-slate-500 mt-0.5">{d.desc}</p>
                </div>
                {/* Days + badge */}
                <div className="flex-shrink-0 flex flex-col items-end gap-1">
                  <span className={`text-xs px-2 py-0.5 rounded-full border ${c.bg} ${c.text} ${c.border}`}>{c.label}</span>
                  <span className={`text-xs font-bold ${d.daysLeft <= 7 ? 'text-rose-400' : d.daysLeft <= 30 ? 'text-amber-400' : 'text-slate-500'}`}>
                    {d.daysLeft === 0 ? 'היום!' : `${d.daysLeft}י`}
                  </span>
                </div>
              </div>
            )
          })}
        </div>

        {/* Event-based deadlines — counted from service/sale, verified against statute */}
        <h2 className="text-sm font-semibold text-slate-300 mt-8 mb-3">מועדים שנספרים מאירוע (מאומתים מול נוסח החוק)</h2>
        <div className="rounded-xl border border-slate-700/50 bg-slate-900/60 divide-y divide-slate-800 mb-8">
          {[
            ['השגה על שומת מס הכנסה', `${TAX.procedures.income_tax_objection_days} יום מקבלת הודעת השומה`, 'פקודה 150(א)'],
            ['ערעור על צו (מס הכנסה)', `${TAX.procedures.income_tax_appeal_days} יום מהמצאת הצו`, 'תקנה 2 לתקנות סדר הדין בערעורים (מס הכנסה)'],
            ['השגה על שומת מע"מ', `${TAX.procedures.vat_objection_days} יום מהמצאת השומה`, 'חוק מע"מ 82(א)'],
            ['ערעור מע"מ על החלטה בהשגה', `${TAX.procedures.vat_appeal_days} יום מהמצאת ההחלטה`, 'תקנה 2(א) לתקנות מע"מ ומס קניה (סדרי הדין בערעור)'],
            ['הצהרה על מכירת זכות במקרקעין', `${TAX.procedures.real_estate_report_days} יום מיום המכירה`, 'חוק מיסוי מקרקעין 73(א)'],
            ['השגה על שומת מיסוי מקרקעין', `${TAX.procedures.real_estate_objection_days} יום מהמצאת השומה`, 'חוק מיסוי מקרקעין 87(א)'],
            ['ערר לוועדת ערר (מקרקעין)', `${TAX.procedures.real_estate_appeal_committee_days} יום מהמצאת ההחלטה בהשגה`, 'חוק מיסוי מקרקעין 88'],
            ['התיישנות שומה במס הכנסה', `${TAX.procedures.income_tax_assessment_limitation_years} שנים מתום שנת המס שבה נמסר הדוח`, 'פקודה 145(א)(2)'],
            ['התיישנות שומה במע"מ', `${TAX.procedures.vat_assessment_limitation_years} שנים`, 'חוק מע"מ 77'],
          ].map(([title, rule, src]) => (
            <div key={title} className="p-3 flex flex-col md:flex-row md:items-center gap-1 md:gap-4">
              <span className="text-sm text-slate-200 md:w-56 shrink-0">{title}</span>
              <span className="text-sm text-teal-300 font-semibold flex-1">{rule}</span>
              <span className="text-xs text-slate-500">✅ {src}</span>
            </div>
          ))}
        </div>
        <p className="text-xs text-slate-500 mb-8 leading-5">
          ✅ = נבדק מול הנוסח המשולב בספריית החקיקה; 🟡 = תקנות או נוהג שאינם בספרייה — לאמת מול לוח המועדים הרשמי.
          מועדים שנספרים מהמצאה — לפי תאריך ההמצאה בפועל. אין בכך תחליף לבדיקת בעל רישיון.
        </p>

        {/* Past */}
        {past.length > 0 && (
          <>
            <h2 className="text-sm font-semibold text-slate-600 mb-3">עברו לאחרונה</h2>
            <div className="space-y-2 opacity-50">
              {past.map((d, i) => (
                <div key={i} className="rounded-xl border border-slate-800 bg-slate-900/30 p-3 flex items-center gap-4">
                  <div className="flex-shrink-0 w-12 text-center">
                    <div className="text-lg font-black text-slate-600">{d.date.split('-')[1]}</div>
                    <div className="text-xs text-slate-700">{['ינו','פבר','מרץ','אפר','מאי','יוני','יולי','אוג','ספט','אוק','נוב','דצ'][parseInt(d.date.split('-')[0])-1]}</div>
                  </div>
                  <div className="flex-1">
                    <p className="text-sm text-slate-500">{d.title}</p>
                  </div>
                  <span className="text-xs text-slate-700">עבר</span>
                </div>
              ))}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
