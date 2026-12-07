#!/usr/bin/env python3
"""
בונה את מבנה 300 התפקידים: 25 תחומי מס (domains.json) × 12 פונקציות מקצועיות (FUNCTIONS).
לכל תפקיד נוצר כרטיס roles/<Dxx>-<Fxx>-<slug>-<function>.md עם: משימה, היקף סעיפים, קבצים מותרים,
קריטריוני קבלה ופורמט דוח. נוצרים גם ROSTER.md (טבלת כל התפקידים) ו-status.json (מעקב ריצה).

  python agents/build_roles.py
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
ROLES = HERE / "roles"

COMMON_RULES = """## כללי ברזל (לכל תפקיד)
1. מקור ראשון הוא נוסח החוק: `cd {skill}/scripts && python3 lookup.py <law> <section>` (תומך בתת-סעיפים). לא כותבים שיעור, סכום, מועד או מספר סעיף מהזיכרון.
2. פסיקה, חוזרים והחלטות מיסוי — רק עם מקור שנקרא בפועל; אחרת "יש לאמת". לעולם לא ממציאים מספר תיק או חוזר.
3. כל טקסט שנכתב עובר `python3 scripts/verify_output.py <file>` — אין למסור עם 🔴; כל 🟡 נבדק ומוסבר.
4. אין לעקוף חסימות של אתרים (gov.il חוסם כלים אוטומטיים) — משתמשים במקורות הרשמיים הפתוחים: מאגר החקיקה הלאומי (knesset.gov.il), רשומות (fs.knesset.gov.il), btl.gov.il, api.cbs.gov.il.
5. **בעלות על קבצים:** כותבים רק לקבצים שבסעיף "פלט". שינוי בקובץ משותף (references, calc.py, tax_data.json, SKILL.md) מוגש כ**הצעה** (`proposal.diff` בפורמט unified diff + נימוק עם ציטוט) בתיקיית הפלט — האינטגרטור מחיל אותה אחרי בדיקה.
6. בסוף: `cd /home/user/tax && python3 -m pytest {skill_rel}/tests -q` חייב לעבור (אם הוספת בדיקות — הן חלק מהריצה).
"""

FUNCTIONS = [
    {"id": "F01", "slug": "statute-mapper", "name": "ממפה חקיקה",
     "mission": "לבנות מפה מלאה של הדין בתחום: כל כלל, תנאי, שיעור, תקרה, מועד וחריג — עם הסעיף ותת-הסעיף המדויקים וציטוט קצר. לסמן סעיפים שבוטלו, הוראות שעה ותאריכי תחולה, וסכומים מוקפאים/מתואמים (כולל הערות עורך בנוסח המשולב — לסמן שהן הערות).",
     "output": ["agents/out/{D}/F01-map.md"],
     "accept": ["כל סעיף שבהיקף נקרא ומופה; כל שורה במפה עם סעיף+ציטוט", "הוראות שעה, ביטולים ותאריכי תחולה מסומנים במפורש", "רשימת 'פערים': נושאים בתחום שהדין שלהם אינו בספרייה (חוק/תקנה חסרים)"]},
    {"id": "F02", "slug": "knowledge-author", "name": "כותב ידע",
     "mission": "להשוות את קובצי הידע של התחום למפת הדין (F01) ולהשלים כל מה שחסר: כללים, תנאים, מלכודות, שאלות עובדות מכריעות. ניסוח מקצועי לרו\"ח, תמציתי, עם סעיף לכל קביעה.",
     "output": ["agents/out/{D}/F02-proposal.diff", "agents/out/{D}/F02-report.md"], "needs": ["F01"],
     "accept": ["כל כלל מהותי במפה מופיע בקובצי הידע", "ההצעה עוברת verify_output בלי 🔴", "אין כפילות עם תחומים אחרים — הפניה במקום העתקה"]},
    {"id": "F03", "slug": "fact-checker", "name": "בודק עובדות",
     "mission": "לעבור טענה-טענה על קובצי הידע של התחום ולאמת כל אחת מול נוסח הסעיף: שיעור, סכום, מועד, תנאי, מספר סעיף. לסווג: ✅ נכון / ❌ שגוי (עם התיקון והציטוט) / ⚠️ לא מדויק / ❓ לא ניתן לאמת מהספרייה.",
     "output": ["agents/out/{D}/F03-factcheck.md", "agents/out/{D}/F03-proposal.diff"],
     "accept": ["100% מהטענות המספריות והסעיפים בתחום נבדקו", "כל ❌ עם ציטוט מהנוסח והצעת תיקון", "אפס תיקונים ללא מקור"]},
    {"id": "F04", "slug": "parameter-auditor", "name": "מבקר פרמטרים",
     "mission": "לאתר כל ערך ב-tax_data.json שנוגע לתחום ולוודא אותו מול נוסח הסעיף או לוח רשמי, לפי שנה (2023–2027). ערך שאין לו בדיקה ב-param_check.py — להציע שורת CHECKS חדשה.",
     "output": ["agents/out/{D}/F04-params.md", "agents/out/{D}/F04-proposal.diff"],
     "accept": ["כל ערך של התחום מקושר לסעיף/לוח", "הצעות CHECKS עוברות את param_check.py", "ערכים היסטוריים נבדקו מול הערות התיאום בנוסח"]},
    {"id": "F05", "slug": "calculator-builder", "name": "בונה מחשבונים",
     "mission": "לזהות חישובים חוזרים בתחום שאין להם פקודה ב-calc.py (או שהפקודה חלקית) ולהציע מימוש לפי נוסח החוק, כולל שאלת העובדות החסרות למשתמש במקום ניחוש.",
     "output": ["agents/out/{D}/F05-proposal.diff", "agents/out/{D}/F05-report.md"], "needs": ["F01"],
     "accept": ["כל נוסחה עם הסעיף בהערה", "בדיקות עם תוצאות שחושבו ידנית מצורפות להצעה", "אין שבירה של פקודות קיימות"]},
    {"id": "F06", "slug": "calculator-auditor", "name": "מבקר מחשבונים",
     "mission": "לכתוב בדיקות לחישובי התחום שהתוצאה הצפויה בהן חושבה ידנית מהחוק (לא דרך calc.py): מקרי קצה, גבולות מדרגה, תאריכי מעבר, שנים שונות, קלט שלילי/אפס.",
     "output": ["tests/domains/test_{slug}_calc.py", "agents/out/{D}/F06-report.md"],
     "accept": ["לפחות 10 בדיקות לתחום (אם יש לו חישובים)", "כל בדיקה עם הסעיף בהערה", "כשל = באג אמיתי מדווח בדוח עם שחזור"]},
    {"id": "F07", "slug": "exam-writer", "name": "כותב מבחן עצמאי",
     "mission": "לכתוב 15 שאלות קשות בתחום שהתשובה עליהן מוכחת מנוסח החוק בלבד — **בלי לקרוא את קובצי הידע של הסקיל** (עצמאות). לפחות 5 מלכודות (כלל ישן, סעיף שבוטל, סעיף דומה, הוראת שעה) ו-5 שאלות חישוב.",
     "output": ["tests/golden_domains/{slug}.json"],
     "forbid": ["references/", "SKILL.md", "tests/ (פרט לקובץ הפלט)", "-workspace/"],
     "accept": ["כל שאלה עם סעיפים, ציטוט ≤40 מילים שנבדק כתת-מחרוזת של הנוסח, תשובה ומלכודת", "שאלה שאינה מוכרעת מהחוק — נמחקת", "פורמט כמו tests/golden_independent.json"]},
    {"id": "F08", "slug": "skill-solver", "name": "פותר עם הסקיל",
     "mission": "לענות על מבחן התחום (tests/golden_domains/{slug}.json — רק השאלות, בלי לפתוח את המפתח לפני סיום) לפי זרימת העבודה ב-SKILL.md, ואז לבדוק מול המפתח ולרשום כל פער של הסקיל.",
     "output": ["agents/out/{D}/F08-answers.json", "agents/out/{D}/F08-gaps.md"], "needs": ["F07"],
     "accept": ["כל התשובות עברו verify_output", "כל תשובה שגויה מנותחת: מה בסקיל חסר/מטעה ובאיזה קובץ"]},
    {"id": "F09", "slug": "red-team", "name": "צוות אדום",
     "mission": "לנסות להכשיל את הסקיל בתחום: קלטי קצה למחשבונים, טיוטות שגויות שהמאמת אמור לחסום, טענות מטעות בקובצי הידע, שילוב עם תחומים סמוכים. כל ממצא עם שחזור מדויק.",
     "output": ["agents/out/{D}/F09-redteam.md"],
     "accept": ["לפחות 10 ניסיונות תקיפה מתועדים", "כל ממצא: חומרה, שחזור, צפוי (עם ציטוט), בפועל, הצעת תיקון"]},
    {"id": "F10", "slug": "amendment-tracker", "name": "עוקב תיקוני חקיקה",
     "mission": "לבדוק אילו תיקונים רשמיים מ-3 השנים האחרונות נגעו בסעיפי התחום (sources/official_status.json, sources/amendment_check.json, מאגר הכנסת), ולוודא שקובצי הידע וה-tax_data משקפים כל אחד מהם — כולל תחולה והוראות מעבר. מסמכי רשומות רשמיים: fs.knesset.gov.il.",
     "output": ["agents/out/{D}/F10-amendments.md", "agents/out/{D}/F10-proposal.diff"],
     "accept": ["כל תיקון רלוונטי עם מראה מקום ברשומות", "לכל תיקון: האם הסקיל משקף אותו (כן/לא/חלקית) + תיקון מוצע"]},
    {"id": "F11", "slug": "practitioner-editor", "name": "עורך מקצועי (רו\"ח)",
     "mission": "לבנות לתחום תוצרים מוכנים למשרד: מכתב ללקוח, רשימת מסמכים, פלייבוק החלטה, תבנית השגה/בקשה — בשפה מקצועית, עם סעיפים ועם הסתייגות, מותאם ל-letters.md / playbooks.md.",
     "output": ["agents/out/{D}/F11-proposal.diff", "agents/out/{D}/F11-report.md"], "needs": ["F01"],
     "accept": ["כל תוצר עובר verify_output", "תוצר אחד לפחות שמתאים ללקוח אמיתי ולא רק תיאורטי"]},
    {"id": "F12", "slug": "issue-spotter", "name": "מזהה סוגיות והזדמנויות",
     "mission": "להוסיף לתחום שאלות זיהוי ל-issue-matrix.md וכללי הזדמנות/חשיפה ל-opportunities.py: מה רו\"ח צריך לשאול לקוח בתחום הזה, ואיפה מסתתר חיסכון או סיכון — עם סעיף ובלי חפיפה לכללים קיימים.",
     "output": ["agents/out/{D}/F12-proposal.diff", "agents/out/{D}/F12-report.md"], "needs": ["F01"],
     "accept": ["כל כלל הזדמנות מכומת או מסומן 'דורש נתונים'", "כללים סותרים מסומנים כקבוצה בלעדית", "בדיקה לכל כלל חדש"]},
]

WAVES = [["F01"], ["F03", "F04", "F10"], ["F02"], ["F05", "F06"], ["F07"], ["F08"], ["F09"], ["F11", "F12"]]


def card(d: dict, f: dict) -> str:
    scope = "\n".join(f"- `{law}`: {', '.join(secs)}" for law, secs in d["laws"].items())
    outs = "\n".join(f"- `{o.format(D=d['id'], slug=d['slug'])}`" for o in f["output"])
    acc = "\n".join(f"- {a}" for a in f["accept"])
    forbid = ""
    if f.get("forbid"):
        forbid = "\n## אסור לקרוא (עצמאות)\n" + "\n".join(f"- `{x}`" for x in f["forbid"]) + "\n"
    needs = ""
    if f.get("needs"):
        needs = "\n## קלט מתפקידים קודמים\n" + "\n".join(f"- `agents/out/{d['id']}/{n}-*`" for n in f["needs"]) + "\n"
    return f"""# {d['id']}-{f['id']} · {f['name']} · {d['name']}

**תפקיד:** {f['name']} לתחום "{d['name']}".
**תיקיית הסקיל:** `{SKILL}`

## משימה
{f['mission'].replace('{slug}', d['slug'])}

## היקף התחום
סעיפי ליבה (נקודת פתיחה — להרחיב לכל סעיף קשור שעולה מהקריאה):
{scope}
קובצי ידע של התחום: {', '.join('`references/' + r + '`' for r in d['refs'])}
{needs}{forbid}
## פלט (הקבצים היחידים שמותר לכתוב)
{outs}

## קריטריוני קבלה
{acc}

{COMMON_RULES.format(skill=SKILL, skill_rel='skills/israeli-tax-solver')}
## דוח סיום (תשובה לאורקסטרטור, עד 300 מילים)
מה נעשה · מספרים (נבדק/תוקן/נמצא) · קבצים שנכתבו · ממצאים שדורשים החלטה של רו"ח · תוצאת pytest.
"""


def main() -> None:
    domains = json.loads((HERE / "domains.json").read_text())
    ROLES.mkdir(exist_ok=True)
    for old in ROLES.glob("*.md"):
        old.unlink()
    rows, status = [], {}
    for d in domains:
        for f in FUNCTIONS:
            rid = f"{d['id']}-{f['id']}"
            path = ROLES / f"{rid}-{d['slug']}-{f['slug']}.md"
            path.write_text(card(d, f), encoding="utf-8")
            wave = next(i for i, w in enumerate(WAVES, 1) if f["id"] in w)
            rows.append(f"| {rid} | {d['name']} | {f['name']} | {wave} | `roles/{path.name}` |")
            status[rid] = {"wave": wave, "card": f"roles/{path.name}", "state": "pending"}
    (HERE / "ROSTER.md").write_text(
        "# סגל 300 התפקידים — 25 תחומים × 12 פונקציות\n\n"
        "| מזהה | תחום | פונקציה | גל | כרטיס |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    sp = HERE / "status.json"
    if sp.exists():  # שמירת התקדמות קיימת
        old = json.loads(sp.read_text())
        for k, v in old.items():
            if k in status:
                status[k]["state"] = v.get("state", "pending")
    sp.write_text(json.dumps(status, ensure_ascii=False, indent=1))
    print(f"{len(rows)} תפקידים · {len(domains)} תחומים × {len(FUNCTIONS)} פונקציות · {len(WAVES)} גלים")


if __name__ == "__main__":
    main()
