#!/usr/bin/env python3
"""בונה 25 סקילי תחום מתוך agents/domains.json + מבחני הזהב.

כל סקיל תחום הוא שכבה דקה: הוא לא משכפל ידע. הוא מצביע על קובצי הידע, הסעיפים
והפקודות של הסקיל הראשי (israeli-tax-solver), ומוסיף את מלכודות התחום מתוך מבחן הזהב.
הפלט: <out>/tax-<slug>/SKILL.md  (ברירת מחדל: .claude/skills)
הסקיל הראשי צריך להיות אח של הסקילים האלה (בתוסף: skills/israeli-tax-solver;
בסביבת העבודה: קישור סימבולי .claude/skills/israeli-tax-solver).
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills" / "israeli-tax-solver"
MAIN = "israeli-tax-solver"

# פקודות calc.py לכל תחום (מאומתות מול ה-CLI בזמן הריצה)
CALC = {
    "individuals": ["income-tax", "annual", "credit-points", "surtax", "donation", "rent", "spouse-helper", "cpi"],
    "employment": ["income-tax", "car", "car-value", "irregular-salary", "options102", "study-fund", "wht-card", "ni", "annual"],
    "self-employed": ["income-tax", "annual", "pension", "study-fund", "expenses", "advances", "ni"],
    "pension": ["pension", "withdrawal-3t1", "study-fund", "annual"],
    "retirement": ["severance", "retirement-grant", "fixation", "withdrawal-3t1", "cpi"],
    "capital-markets": ["capital-gain", "securities-sale", "loan-3i", "cpi", "surtax", "options102"],
    "digital-assets": ["crypto-gain", "capital-gain", "cpi"],
    "controlling-shareholders": ["salary-vs-dividend", "optimize", "loan-3i", "dividend-rate", "surtax"],
    "retained-profits": ["retained", "retained-assets", "retained-exempt", "dividend-rate"],
    "companies": ["restructure", "dividend-rate", "salary-vs-dividend", "pc-62a", "cpi"],
    "transparent-entities": ["transparent-sale", "dividend-rate", "restructure"],
    "trusts": ["trust-income", "surtax"],
    "residency-olim": ["residency-days", "olim", "exit-tax"],
    "foreign-entities": ["foreign-entities", "ftc", "exit-tax"],
    "treaties-ftc": ["ftc", "ftc-individual", "wht-payment", "exit-tax"],
    "withholding": ["wht-card", "wht-payment"],
    "vat-core": ["vat-amount", "vat-report", "vat-input"],
    "vat-special": ["vat-special", "vat-amount", "vat-input"],
    "real-estate-tax": ["shevach", "purchase-tax", "purchase-tax-special", "cpi"],
    "real-estate-exemptions": ["re-exemption", "shevach", "family-transfer"],
    "national-insurance": ["ni", "ni-nonworker"],
    "procedures": ["deadlines", "procedures-timeline", "re-objection", "penalties"],
    "penalties-refunds": ["penalties", "deadlines", "cpi"],
    "incentives": ["angels", "income-tax"],
    "family-wealth": ["family-transfer", "re-exemption", "shevach", "trust-income"],
}

# מילות הפעלה (טריגרים) לתיאור הסקיל
KEYWORDS = {
    "individuals": "מדרגות מס, נקודות זיכוי, מס יסף, תרומות 46, שכירות למגורים, החזר מס",
    "employment": "שכיר, שכר, שווי רכב, 102, RSU, מענקים, קרן השתלמות, תלוש, ניכוי במקור משכר",
    "self-employed": "עוסק, עצמאי, הוצאות מוכרות, מקדמות, פנסיה לעצמאי, ביטוח לאומי לעצמאי",
    "pension": "פנסיה, קופת גמל, קצבה, משיכה מקופה, 3ט(ג)",
    "retirement": "פיצויים, מענק פרישה, קיבוע זכויות, 161, פריסה",
    "capital-markets": "רווח הון, ני\"ע, אג\"ח, קרנות, ריבית, ניכוי הפסדים",
    "digital-assets": "קריפטו, נכסים דיגיטליים, ביטקוין, NFT, מס על מטבעות",
    "controlling-shareholders": "בעל שליטה, בעל מניות מהותי, משיכות, הלוואת בעלים, 3(ט), 3(י), דיבידנד",
    "retained-profits": "רווחים לא מחולקים, 81ב, 81ג, תוספת 2%, חברה סגורה",
    "companies": "חברה, הפסדים, שינוי מבנה, 103, 104, מס חברות, דיבידנד",
    "transparent-entities": "חברה משפחתית, חברה שקופה, שותפות, 64א, 64א1",
    "trusts": "נאמנות, 75ב, 75ג, מוטב, מפקיד",
    "residency-olim": "תושבות, עולה חדש, תושב חוזר, 14 ימים, 183 ימים, 97",
    "foreign-entities": "חברה זרה, CFC, חברה נשלטת זרה, חברת משלח יד",
    "treaties-ftc": "אמנת מס, זיכוי מס זר, כפל מס, ניכוי במקור לחו\"ל",
    "withholding": "ניכוי במקור, אישור ניכוי, מס במקור, תושב חוץ",
    "vat-core": "מע\"מ, עסקה, תשומות, עוסק פטור, דוח מע\"מ",
    "vat-special": "מע\"מ מיוחד, מלכ\"ר, מוסד כספי, יבוא, יצוא, אילת",
    "real-estate-tax": "מס שבח, מס רכישה, היטל השבחה, דירה, מקרקעין",
    "real-estate-exemptions": "פטור ממס שבח, דירה יחידה, 49ב, ירושה, מתנה בין קרובים",
    "national-insurance": "ביטוח לאומי, דמי ביטוח, דמי בריאות, קצבאות",
    "procedures": "שומה, השגה, ערעור, 145, 152, התיישנות, ועדת ערר",
    "penalties-refunds": "קנסות, ריבית, גילוי מרצון, 191, החזרי מס, קנס פיגורים",
    "incentives": "עידוד השקעות, חוק המלאכים, אילת, אזור עדיפות, הטבות מס",
    "family-wealth": "ירושה, מתנות, העברה למשפחה, תכנון עושר משפחתי",
}


def calc_commands():
    out = subprocess.run([sys.executable, str(SKILL / "scripts" / "calc.py"), "--help"],
                         capture_output=True, text=True).stdout
    m = re.search(r"\{([a-z0-9,\-]+)\}", out)
    return set(m.group(1).split(",")) if m else set()


def traps(slug):
    p = SKILL / "tests" / "golden_domains" / f"{slug}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    qs = d if isinstance(d, list) else d.get("questions", [])
    out = []
    for q in qs:
        t = (q.get("trap") or "").strip()
        if t:
            out.append((q.get("id", ""), t))
    return out


def laws_block(laws):
    rows = []
    for law, secs in laws.items():
        rows.append(f"- `{law}`: " + ", ".join(secs))
    return "\n".join(rows)


def build(dom, valid, out_dir):
    slug, name = dom["slug"], dom["name"]
    cmds = CALC.get(slug, [])
    bad = [c for c in cmds if c not in valid]
    if bad:
        raise SystemExit(f"{slug}: פקודות calc לא קיימות: {bad}")
    refs = dom.get("refs", [])
    first_law = next(iter(dom["laws"]), "ordinance")
    first_sec = dom["laws"][first_law][0] if dom["laws"].get(first_law) else ""
    desc = (f"סקיל תחום: {name}. הפעל לכל שאלה, חישוב, חוות דעת או השגה בנושא: "
            f"{KEYWORDS.get(slug, name)}. שכבה ממוקדת מעל {MAIN}.")
    lines = [
        "---",
        f"name: tax-{slug}",
        f"description: {desc}",
        "---",
        "",
        f"# {name}",
        "",
        f"סקיל תחום ממוקד. כל הנתיבים כאן יחסיים לתיקיית הסקיל הזה. הידע, הנוסח והמחשבונים נמצאים בסקיל הראשי `{MAIN}` (תיקייה אחות: `../{MAIN}/`). "
        "הסקיל הזה אומר מה לקרוא, מה לשלוף, מה להריץ ומה ללמוד מהמלכודות. אם השאלה חוצה כמה תחומים, "
        f"הפעל גם את סקילי התחום האחרים או את `{MAIN}` לסריקת הסוגיות.",
        "",
        "## 1. קרא קודם",
    ]
    for r in refs:
        lines.append(f"- `../{MAIN}/references/{r}`")
    lines += [f"- `../{MAIN}/references/issue-matrix.md` (סריקת סוגיות רוחב)",
              f"- `../{MAIN}/references/authorities.md` (חוזרים ופסיקה: מצטטים לפי הסטטוס שם)", "",
              "## 2. שלוף נוסח לפני שאתה כותב סעיף",
              "סעיפי הליבה של התחום:", laws_block(dom["laws"]), "",
              "```bash",
              f"python3 ../{MAIN}/scripts/lookup.py {first_law} {first_sec}",
              f"python3 ../{MAIN}/scripts/lookup.py --search \"<מילות מפתח>\" --law {first_law}",
              "```",
              "סעיף שאינו בספרייה: כותבים \"יש לאמת מול נבו/רשומות\". לא מצטטים מהזיכרון.", ""]
    if cmds:
        lines += ["## 3. חשב רק עם הכלי", "פקודות `calc.py` הרלוונטיות (פרמטרים: `-h`):", ""]
        lines += [f"- `python3 ../{MAIN}/scripts/calc.py {c} -h`" for c in cmds]
        lines += ["", "תמיד מציינים את שנת המס. לעולם לא מחשבים שנה פתוחה בנתוני 2026.", ""]
    t = traps(slug)
    if t:
        lines += ["## 4. מלכודות נפוצות בתחום",
                  "אלו טעויות שמבחן הזהב של התחום (15 שאלות שנבדקו מול נוסח החוק) מצא שקל לעשות. אסור להגיע למסקנה בדרך אחת מהן:", ""]
        lines += [f"- {txt}" for _, txt in t]
        lines.append("")
    lines += [
        "## 5. תוצר ואימות",
        f"- מבנה התוצר: `../{MAIN}/references/deliverables.md`. מכתבים: `../{MAIN}/references/letters.md`.",
        "- כל מסקנה עם רמת ודאות 🟢/🟡/🔴, והטיעון הנגדי של פקיד השומה.",
        "- לפני מסירה: כתוב את הטיוטה לקובץ והרץ "
        f"`python3 ../{MAIN}/scripts/verify_output.py <קובץ>`. 🔴 אסור למסור. תקן והרץ שוב.",
        "- עובדה מכרעת שחסרה: שואלים או מסמנים הנחה. לא מנחשים בשקט.",
        "",
        f"## בדיקת רגרסיה\n`{MAIN}/tests/golden_domains/{slug}.json` הוא מבחן התחום (15 שאלות). שינוי בידע של התחום מחייב להריץ אותו.",
        "",
        "> ⚠️ כלי מחקר ועזר לרו\"ח בלבד. אינו תחליף לשיקול דעת מקצועי.",
        "",
    ]
    d = out_dir / f"tax-{slug}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text("\n".join(lines), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / ".claude" / "skills"))
    a = ap.parse_args()
    out_dir = Path(a.out)
    doms = json.loads((SKILL / "agents" / "domains.json").read_text(encoding="utf-8"))
    valid = calc_commands()
    if not valid:
        raise SystemExit("לא הצלחתי לקרוא את רשימת פקודות calc.py")
    for dom in doms:
        build(dom, valid, out_dir)
    print(f"נבנו {len(doms)} סקילי תחום ב-{out_dir}")


if __name__ == "__main__":
    main()
