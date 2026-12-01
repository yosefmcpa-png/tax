#!/usr/bin/env python3
"""
בונה חבילת תוסף (plugin) ללקוח אחד — עם רישיון, שם הלקוח ומספר רישיון, וסימנים סמויים לזיהוי דליפה.

  python build_customer_package.py "כהן ושות' רו\"ח" [--months 12]

פלט: skills/dist/customers/<license-id>-tax-solver.zip + שורה ב-customers/licenses.csv
החבילה לא כוללת: agents/ (תשתית הבנייה), tests, evals, מטמונים.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import zipfile
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "israeli-tax-solver"
OUT = HERE / "customers"
EXCLUDE_TOP = {"agents", "tests", "evals", ".pytest_cache"}

LICENSE = """\
Tax Solver — רישיון שימוש
=========================
(טיוטה — יש להעביר לבדיקת עו"ד לפני שימוש מסחרי)

מורשה:        {customer}
מספר רישיון:  {lid}
בתוקף עד:     {until}   (עדכונים לגרסאות חדשות — כל עוד המנוי פעיל)

1. הרישיון מעניק למורשה זכות שימוש לא בלעדית ובלתי ניתנת להעברה, במשרד אחד, לצורך עבודתו המקצועית.
2. אסור להעתיק, להפיץ, למכור, להשכיר או להעמיד את התוכן לרשות צד שלישי, כולו או חלקו.
3. החבילה מסומנת באופן אישי למורשה. הפצה שלא כדין תזוהה לפי הסימון.
4. התוכן הוא כלי עזר לרואי חשבון ויועצי מס ואינו ייעוץ מס. נוסח החוק הוא נוסח משולב בלתי רשמי (ספר החוקים הפתוח,
   על בסיס מאגר החקיקה הלאומי); לציטוט בכתב טענות יש לאמת מול נבו או רשומות. פסיקה וחוזרים מסומנים "לאמת".
5. המורשה אחראי לבדיקת כל תוצר לפני מסירתו ללקוח. אין אחריות לתוצאות שימוש בתוכן, בכפוף לדין.
6. לשימוש נדרש חשבון Claude של המורשה, על חשבונו.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("customer")
    ap.add_argument("--months", type=int, default=12)
    a = ap.parse_args()
    today = date.today()
    until = today + timedelta(days=30 * a.months)
    lid = hashlib.sha1(f"{a.customer}|{today.isoformat()}".encode()).hexdigest()[:10].upper()
    work = OUT / f".build-{lid}" / "tax-solver"
    if work.parent.exists():
        shutil.rmtree(work.parent)
    skill_dst = work / "skills" / "israeli-tax-solver"
    skill_dst.parent.mkdir(parents=True)
    shutil.copytree(SKILL, skill_dst, ignore=lambda d, names: [n for n in names
                    if (Path(d) == SKILL and n in EXCLUDE_TOP) or n == "__pycache__"])

    # סימון גלוי + סמוי
    mark = f"\n\n<!-- licensed-to: {a.customer} | license: {lid} -->\n"
    skill_md = skill_dst / "SKILL.md"
    skill_md.write_text(skill_md.read_text() + mark)
    for i, name in enumerate(sorted(p.name for p in (skill_dst / "references").glob("*.md"))[:6]):
        p = skill_dst / "references" / name
        p.write_text(p.read_text() + f"\n<!-- ref-{lid[:4]}-{i}:{hashlib.sha1((lid + name).encode()).hexdigest()[:8]} -->\n")

    (work / ".claude-plugin").mkdir(parents=True)
    (work / ".claude-plugin" / "plugin.json").write_text(json.dumps({
        "name": "tax-solver", "version": today.strftime("%Y.%m.%d"),
        "description": "Tax Solver — פותר מס ישראלי למשרדי רו\"ח: חוות דעת, חישובי מס מדויקים, השגות וערעורים, מאמת ציטוטים מול נוסח החוק.",
        "author": {"name": "Tax Solver"}, "license": "Proprietary — see LICENSE.txt",
        "licensee": a.customer, "licenseId": lid}, ensure_ascii=False, indent=2))
    (work / "LICENSE.txt").write_text(LICENSE.format(customer=a.customer, lid=lid, until=until.isoformat()))
    (work / "README.md").write_text(f"# Tax Solver\nמורשה: {a.customer} · רישיון {lid}\n\nהתקנה: העלה את הקובץ באזור התוספים של Claude, והפעל.\n")

    OUT.mkdir(exist_ok=True)
    z = OUT / f"{lid}-tax-solver.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(work.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(work.parent))
    shutil.rmtree(work.parent)
    log = OUT / "licenses.csv"
    new = not log.exists()
    with log.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["license_id", "customer", "issued", "until", "file"])
        w.writerow([lid, a.customer, today.isoformat(), until.isoformat(), z.name])
    print(f"{z}  ({z.stat().st_size/1e6:.1f} MB)  license {lid}")


if __name__ == "__main__":
    main()
