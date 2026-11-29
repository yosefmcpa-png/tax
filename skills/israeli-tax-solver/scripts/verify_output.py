#!/usr/bin/env python3
"""
תעודת אימות — בדיקה אוטומטית של טיוטת תוצר לפני מסירה ללקוח.

  python verify_output.py draft.md                 # דוח אימות למסך; exit 1 אם יש דגל אדום
  python verify_output.py draft.md --certificate   # מוסיף לסוף הקובץ "נספח אימות" (רק אם אין דגלים אדומים)

בודק:
 1. ציטוטי חקיקה — כל "סעיף X(...)" קיים בחוק שצוין (או בפקודה כברירת מחדל), וכל סעיף-קטן שצוין מופיע בנוסח.
 2. טענות שגויות ידועות ונתונים מיושנים (lint_rules.json) — מבוסס על נוסח החוק.
 3. פרמטרי מס (סכומים ואחוזים) — מסומן אם תואם נתון מאומת ב-tax_data.json.
 4. סימוני "לאמת" שנותרו — נספרים ומדווחים (מותר, אך חובה שיהיו גלויים).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAWS = {p.stem: json.loads(p.read_text(encoding="utf-8"))["sections"] for p in (ROOT / "sources" / "laws").glob("*.json")}
RULES = json.loads((Path(__file__).parent / "lint_rules.json").read_text(encoding="utf-8"))["patterns"]
DATA = json.loads((Path(__file__).parent / "tax_data.json").read_text(encoding="utf-8"))

LAW_HINTS = [  # (regex after the section ref, law key)
    (r"לחוק מיסוי מקרקעין|לחוק השבח|מיסוי מקרקעין", "realestate"),
    (r"לחוק מע\"מ|לחוק מס ערך מוסף|מע\"מ", "vat"),
    (r"לחוק הביטוח הלאומי|לחוק הב\"ל|ב\"ל", "ni"),
    (r"לחוק לעידוד|חוק עידוד", "encouragement"),
    (r"לחוק הפטור|שכירות למגורים\)", "rent_exemption"),
    (r"לפקודה|לפקודת מס הכנסה|פקודת מס הכנסה", "ordinance"),
]
SEC_RE = re.compile(r"(?:סעיף|סעיפים|ס')\s+(\d{1,3}[א-ת]{0,3}\d?)((?:\([א-ת0-9]{1,4}\))*)")
BARE_RE = re.compile(r"(?<![\d.,/])(\d{1,3}[א-ת]{0,3}\d?)((?:\([א-ת0-9]{1,4}\)){1,4})")


def base(k: str) -> str:
    return k.split("(")[0].split("#")[0]


def section_text(law: str, num: str) -> str | None:
    secs = LAWS.get(law, {})
    keys = [k for k in secs if base(k) == num]
    if not keys:
        return None
    return "\n".join(secs[k]["text"] for k in keys) + "\n" + "\n".join(k for k in keys)


def guess_law(context: str, from_end: bool = False) -> str | None:
    """החוק שהרמז שלו הכי קרוב לציטוט (בתחילת הטקסט שאחריו / בסוף הטקסט שלפניו)."""
    best = None
    for pat, law in LAW_HINTS:
        for m in re.finditer(pat, context):
            pos = (len(context) - m.end()) if from_end else m.start()
            if best is None or pos < best[0]:
                best = (pos, law)
    return best[1] if best and best[0] <= 25 else None


def check_citations(text: str) -> list[dict]:
    out, seen = [], set()
    for m in list(SEC_RE.finditer(text)) + list(BARE_RE.finditer(text)):
        num, subs = m.group(1), m.group(2) or ""
        if not re.search(r"[א-ת]|\(", num + subs) and not text[max(0, m.start() - 6):m.start()].strip().endswith(("סעיף", "סעיפים")):
            continue  # מספר רגיל, לא ציטוט
        ctx = text[m.end(): m.end() + 60]
        law = guess_law(ctx) or guess_law(text[max(0, m.start() - 40): m.start()], from_end=True)
        key = (num, subs, law)
        if key in seen:
            continue
        seen.add(key)
        candidates = [law] if law else ["ordinance", "realestate", "vat", "ni"]
        found = [(l, section_text(l, num)) for l in candidates if section_text(l, num)]
        if not found:
            # bare numbers like '2026(א)' are not citations; only flag explicit "סעיף"
            if m.re is SEC_RE:
                out.append({"cite": f"{num}{subs}", "law": law or "?", "status": "❌ לא קיים בחוק", "red": True})
            continue
        subs_list = re.findall(r"\(([^)]+)\)", subs)
        ok_found = [(l_, t_) for l_, t_ in found if all(f"({s})" in t_ for s in subs_list)]
        l, txt = (ok_found or found)[0]
        sub_ok = bool(ok_found) or not subs_list
        if ok_found and len(ok_found) == 1:
            found = ok_found
        status = "✅" if sub_ok else "⚠️ הסעיף קיים, סעיף-קטן לא נמצא בנוסח"
        if len(found) > 1 and not law:
            status += f" (קיים ב-{', '.join(f[0] for f in found)} — ציין חוק)"
        out.append({"cite": f"{num}{subs}", "law": l, "status": status, "red": False})
    return out


def check_lint(text: str) -> list[dict]:
    hits = []
    for r in RULES:
        for m in re.finditer(r["regex"], text):
            window = text[max(0, m.start() - 50): m.end() + 50]
            if r.get("unless") and re.search(r["unless"], window):
                continue  # ההקשר מציין שנה שבה הנתון נכון
            line = text[: m.start()].count("\n") + 1
            hits.append({"line": line, "match": m.group(0)[:60], "message": r["message"], "source": r["source"],
                         "red": r.get("severity", "error") == "error"})
    return hits


def known_values() -> set[float]:
    vals = set()

    def walk(x):
        if isinstance(x, dict):
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
        elif isinstance(x, (int, float)) and not isinstance(x, bool):
            vals.add(float(x))
    walk(DATA)
    return vals


def check_numbers(text: str) -> dict:
    vals = known_values()
    amounts = [float(a.replace(",", "")) for a in re.findall(r"(\d{1,3}(?:,\d{3})+|\d{4,})\s*₪", text)]
    pcts = [float(p) / 100 for p in re.findall(r"(\d{1,2}(?:\.\d{1,2})?)%", text)]
    param_hits = sorted({a for a in amounts if a in vals})
    pct_hits = sorted({p for p in pcts if any(abs(p - v) < 1e-9 for v in vals)})
    return {"amounts": len(amounts), "amounts_matching_data": param_hits, "pcts": len(pcts), "pcts_matching_data": pct_hits}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("draft"); ap.add_argument("--certificate", action="store_true")
    a = ap.parse_args()
    p = Path(a.draft); text = p.read_text(encoding="utf-8")
    cites = check_citations(text); lint = check_lint(text); nums = check_numbers(text)
    verify_marks = len(re.findall(r"לאמת", text))
    red = [c for c in cites if c["red"]] + [l for l in lint if l["red"]]

    lines = [f"# דוח אימות — {p.name}", ""]
    lines += [f"- ציטוטי חקיקה שנבדקו: **{len(cites)}** · תקינים: {sum(c['status'].startswith('✅') for c in cites)} · "
              f"אזהרות: {sum(c['status'].startswith('⚠️') for c in cites)} · שגויים: {sum(c['red'] for c in cites)}",
              f"- טענות שגויות/מיושנות שזוהו: **{sum(l['red'] for l in lint)}** · אזהרות לבדיקה: {sum(not l['red'] for l in lint)}",
              f"- סכומים בש\"ח: {nums['amounts']} (תואמים פרמטר מאומת: {len(nums['amounts_matching_data'])}); אחוזים: {nums['pcts']} (תואמים: {len(nums['pcts_matching_data'])})",
              f"- סימוני \"לאמת\" גלויים בטקסט: {verify_marks}", ""]
    if lint:
        lines += ["## טענות לתיקון", "| שורה | נמצא | בעיה | מקור |", "|---|---|---|---|"]
        lines += [f"| {l['line']} | {l['match']} | {'🔴 ' if l['red'] else '🟡 '}{l['message']} | {l['source']} |" for l in lint]
        lines.append("")
    bad = [c for c in cites if not c["status"].startswith("✅")]
    if bad:
        lines += ["## ציטוטים לבדיקה", "| ציטוט | חוק | סטטוס |", "|---|---|---|"]
        lines += [f"| {c['cite']} | {c['law']} | {c['status']} |" for c in bad]
        lines.append("")
    verdict = "🔴 לא לשלוח — יש דגלים אדומים" if red else "🟢 עבר אימות"
    lines.append(f"**תוצאה: {verdict}**")
    print("\n".join(lines))

    if a.certificate and not red:
        ok = [c for c in cites if c["status"].startswith("✅")]
        meta = {k: json.loads((ROOT / "sources" / "laws" / f"{k}.json").read_text(encoding="utf-8"))["_meta"].get("source_revision")
                for k in {c["law"] for c in ok}}
        cert = ["", "---", "", "## נספח אימות", "",
                f"מסמך זה עבר אימות אוטומטי ביום {date.today().strftime('%d.%m.%Y')}: "
                f"{len(ok)} הפניות לחקיקה נבדקו מול הנוסח המשולב (ספר החוקים הפתוח"
                + (f"; עדכני ל-{', '.join(sorted({v[:10] for v in meta.values() if v}))}" if any(meta.values()) else "") + "); "
                f"פרמטרי המס נבדקו מול טבלת הנתונים המאומתת ({DATA['_meta']['verified_as_of']}); "
                f"לא נמצאו טענות מיושנות ידועות. נקודות שסומנו \"לאמת\" ({verify_marks}) דורשות בדיקה של בעל רישיון.", ""]
        p.write_text(text + "\n".join(cert), encoding="utf-8")
        print("\nנספח האימות נוסף לקובץ.")
    sys.exit(1 if red else 0)


if __name__ == "__main__":
    main()
