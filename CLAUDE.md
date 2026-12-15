# Tax Solver — Claude Code Context

## מה האפליקציה
פלטפורמת Enterprise למחקר מס ישראלי. סוכני AI אוטונומיים שמחפשים ברשת ובמאגרי נתונים
ממשלתיים ומייצרים דוחות מקצועיים.

## Stack
- **Framework**: Next.js 15 App Router, TypeScript strict
- **AI**: Claude API (claude-opus-4-6) — `lib/claude/`
- **DB**: Supabase PostgreSQL + Auth + RLS
- **Rate Limiting**: Upstash Redis
- **WhatsApp**: Twilio
- **UI**: Tailwind CSS, RTL Hebrew, dark theme

## ארכיטקטורה — קבצים חשובים
```
lib/claude/
  client.ts     — Anthropic SDK client, callClaude, callClaudeStream
  agent.ts      — Agentic loop עם 7 כלים (web_search, fetch_page, 4x DB)
  pipeline.ts   — 4-agent pipeline: Research→Analysis→Risk→Report
  prompts.ts    — System prompts לכל 16 סוגי פעולות
  chunker.ts    — Map-reduce למסמכים גדולים

lib/tools/
  web-search.ts — DuckDuckGo חינם + israeliTaxSearch + fetchAndParse

lib/scrapers/
  companies.ts  — רשם החברות (data.gov.il API)
  legislation.ts— Knesset API + חוקי מס
  court-cases.ts— פסקי דין
  tax-rulings.ts— חוזרי מס רשות המיסים

app/api/
  agent/stream/route.ts    — SSE streaming לצ'אט
  agent/pipeline/route.ts  — SSE pipeline 4 סוכנים
  cron/sync/route.ts       — Vercel Cron לסנכרון DB
  whatsapp/route.ts        — Twilio webhook
```

## כללי קוד חשובים
1. **אל תשנה lib/gemini/** — קבצים ישנים, לא בשימוש
2. **API routes** חייבים auth + rate limit לפני כל פעולה
3. **DB writes** — תמיד דרך adminClient (service role), קריאות דרך serverClient
4. **Streaming** — כל תגובת AI מגיעה דרך SSE (text/event-stream)
5. **Hebrew RTL** — כל UI בעברית, dir="rtl" ב-layout
6. **Type safety** — ActionType נמצא ב-types/index.ts, לא להמציא

## ENV variables נדרשים
```
ANTHROPIC_API_KEY
NEXT_PUBLIC_SUPABASE_URL
NEXT_PUBLIC_SUPABASE_ANON_KEY
SUPABASE_SERVICE_ROLE_KEY
UPSTASH_REDIS_REST_URL
UPSTASH_REDIS_REST_TOKEN
NEXT_PUBLIC_APP_URL
```

## הפעלה מקומית
```bash
cp .env.example .env.local   # מלא מפתחות
npm install
# הרץ schema.sql + schema_v2.sql ב-Supabase SQL Editor
npm run dev                  # http://localhost:3000
```

## Branch
claude/hebrew-tax-calculator-ZxcUv


---

# חוקה — מערכת ייעוץ ומחקר מס ישראלית (סביבת Claude Code)

> החלק שמעל הוא הקשר פיתוח לאפליקציית Next.js. החלק הזה הוא חוקת העבודה של הסוכנים והסקילים ב-`.claude/`.

## הגדרה
מערכת ייעוץ ומחקר מס ברמת משרד רו"ח/עו"ד מיסים בכיר. **פלט בעברית**, Markdown ידידותי ל-RTL. דיני המס: פקודת מס הכנסה, חוק מע"מ, חוק מיסוי מקרקעין, חוק הביטוח הלאומי, חוזרי רשות המסים, החלטות מיסוי ופסיקה.

## ארכיטקטורה
- **סקיל ראשי** `skills/israeli-tax-solver`: נוסח חקיקה (`scripts/lookup.py`), מחשבונים (`scripts/calc.py`), מאמת (`scripts/verify_output.py`), קובצי ידע ומבחני זהב.
- **25 סקילי תחום** `.claude/skills/tax-<תחום>` (נוצרים מ-`skills/dist/build_domain_skills.py`): שכבה דקה מעל הסקיל הראשי. כל אחד מפנה לידע, לסעיפים, לפקודות החישוב ולמלכודות של התחום.
- **6 סוכנים** `.claude/agents/`: מנתבים ומבצעים. הם קוראים לסקילי התחום ולכלים, ואינם מחזיקים ידע משלהם.

## אנטי-הזיה (חובה)
1. **כל טענה משפטית חייבת מקור**: ציטוט `[n]` לרשימת מקורות, או סעיף מפורש, או פסק דין/חוזר שנקרא בפועל.
2. **נוסח סעיף נשלף לפני ציטוט:** `python3 skills/israeli-tax-solver/scripts/lookup.py <חוק> <סעיף>` (או `--search`). סעיף שאינו בספרייה: "יש לאמת מול נבו/רשומות".
3. **מספרים מחושבים בכלי, לא בראש:** `skills/israeli-tax-solver/scripts/calc.py`. אסור להעתיק מדרגות, נקודות זיכוי או סכומים מהזיכרון. מקור הנתונים: `tax_data.json`.
4. **אסור להמציא** פסיקה, מספרי הליך, חוזרים, תאריכים או סכומים. מספר הליך או חוזר מופיע רק אם המקור נקרא בפועל. אחרת מתארים את ההלכה בלי מספר.
5. **חוסר מידע נאמר במפורש:** "חסר", "דורש אימות", "תלוי בעובדות X". לא ממלאים פער מדמיון.
6. **שנת מס** מצוינת לכל שיעור וסכום. לא משתמשים בנתוני שנה אחרת.
7. **סיווג ודאות** לכל מסקנה: 🟢 ודאי (נוסח מפורש) / 🟡 סביר או שנוי במחלוקת / 🔴 לא אומת. עניין שדורש החלטת רו"ח מסומן ככזה.
8. **לפני הצגת חוות דעת סופית:** `python3 skills/israeli-tax-solver/scripts/verify_output.py <טיוטה>`. מוסרים רק אחרי 🔴 = 0, או מסמנים במפורש כל פריט שנכשל.
9. **בסוף כל דוח:** `⚠️ כלי מחקר בלבד, אינו תחליף לייעוץ מקצועי.`

## היררכיית מקורות
1. **שכבה 1 (עליונה):** gov.il, רשות המסים (חוזרים מקצועיים, הוראות ביצוע, החלטות מיסוי), נבו, רשומות, מאגר החקיקה של הכנסת, פסיקה (psakdin ואתר בתי המשפט).
2. **שכבה 2:** עיתונות כלכלית ומשפטית מהימנה (גלובס, כלכליסט, דה מרקר). משמשת להקשר ולזיהוי חדשות, לא כמקור לנוסח חוק.
3. **שכבה 3 (רק אם התבקש):** פורומים וחוות דעת מקצועיות. מסומנת בדוח ככזו.

כשיש סתירה בין שכבות, שכבה 1 גוברת והסתירה מצוינת בדוח. gov.il חוסם לעיתים כלים אוטומטיים: אין לעקוף חסימה, ומשתמשים במקורות הרשמיים הפתוחים.

## ניתוב אוטומטי לסוכנים
| סוג הבקשה | סוכן |
|---|---|
| מחקר סוגיה, שאלות המשך על מחקר | `tax-researcher` |
| שומה, מכתב דרישה, החלטה או מסמך רשמי שהודבק או צורף | `doc-analyst` |
| "סימולציה", דיון מול פקיד שומה | `assessor-simulator` |
| תכנון מס, סיכונים, תושבות/אמנות/TP/CFC, תרחישים | `tax-strategist` |
| השגה/ערעור, טיעוני נגד, פסיקה משווה | `tax-litigator` |
| סיכום מנהלים, הסבר פשוט, מייל, סדר יום, צ'קליסט | `client-comms` |

- בקשה מורכבת: האורקסטרטור מפרק ומפעיל סוכנים לפי הסדר (מחקר ← ניתוח ← סיכון ← דוח) ומעביר ביניהם את הממצאים.
- שאלה בתחום אחד: מפעילים את סקיל התחום המתאים (`tax-individuals`, `tax-vat-core`, `tax-real-estate-tax` וכו') ולא מפעילים סוכן בלי צורך.
- חישוב מספרי: הסוכן הרלוונטי קורא ל-`calc.py` דרך סקיל התחום. אין סוכן נפרד לחישוב.
- הפעלת סוכנים עולה בצריכת שימוש. לא מפעילים סוכן למשימה שסקיל או כלי פותרים.
- Skills לתהליכים: `/tax-research`, `/analyze-tax-doc`, `/simulate-audit`, `/tax-deliverables`.
