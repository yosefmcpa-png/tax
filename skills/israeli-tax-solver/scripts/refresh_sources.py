#!/usr/bin/env python3
"""
רענון כל מקורות הנתונים של הסקיל ודיווח על שינויים — מיועד להרצה שבועית (משימה מתוזמנת) או ידנית.

  python refresh_sources.py            # מרענן: מדד (הלמ"ס), חקיקה (ויקיטקסט), אמנות (PwC); מדפיס דוח שינויים
  python refresh_sources.py --only cpi laws
  python refresh_sources.py --report changes.md

רשתות נדרשות: api.cbs.gov.il, he.wikisource.org, knesset.gov.il (מאגר החקיקה הלאומי — רשמי), taxsummaries.pwc.com.
שלבים: cpi (הלמ"ס — רשמי) · laws (נוסח משולב) · official (בדיקת כל חוק מול התיקונים הרשמיים + בנייה מחדש)
        · params (כל ערך ב-tax_data מול נוסח הסעיף) · treaties.
הסקריפט לא משנה את tax_data.json (שיעורים/תקרות) — שינוי כזה מחייב שיקול דעת ואימות, והוא מסומן בדוח לבדיקה.
"""
from __future__ import annotations

import argparse
import io
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
UA = "TaxSolverResearch/1.0 (legal research tool)"


def curl(url: str, timeout: int = 60) -> str:
    return subprocess.run(["curl", "-sS", "-m", str(timeout), "-A", UA, url], capture_output=True, text=True).stdout


# ── CPI ──────────────────────────────────────────────────────────────────
def refresh_cpi() -> list[str]:
    path = SCRIPTS / "cpi_series.json"
    old = json.loads(path.read_text(encoding="utf-8"))["monthly"] if path.exists() else {}
    raw = json.loads(curl("https://api.cbs.gov.il/index/data/price?id=120010&format=json&download=false"
                          f"&PageSize=1000&startPeriod=01-1990&endPeriod=12-{date.today().year}", 90))
    rows = raw["month"][0]["date"]
    bases = {}
    for x in rows:
        bases.setdefault(x["currBase"]["baseDesc"], []).append(x)
    factor = {}
    for b, rs in bases.items():
        r = rs[len(rs) // 2]; y, m = r["year"], r["month"] + 2
        if m > 12:
            m -= 12; y += 1
        a = json.loads(curl(f"https://api.cbs.gov.il/index/data/calculator/120010?value=100&date={m:02d}-01-{y}"
                            f"&toDate={date.today().month:02d}-01-{date.today().year}&format=json&download=false"))["answer"]
        factor[b] = a["to_index_value"] / (a["to_value"] / 100) / a["from_index_value"]
    series = {f"{x['year']}-{x['month']:02d}": round(x["currBase"]["value"] * factor[x["currBase"]["baseDesc"]], 4) for x in rows}
    # re-base so latest base == as published (factor of newest base ≈1)
    out = {"_meta": {"source": "הלמ\"ס — api.cbs.gov.il, מדד המחירים לצרכן כללי (120010), משורשר לבסיס האחרון",
                     "fetched": date.today().isoformat(),
                     "rule": "המדד הידוע ביום X: מדד חודש קודם אם X >= 15 בחודש, אחרת מדד של חודשיים לפני"},
           "monthly": dict(sorted(series.items()))}
    path.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    new_months = sorted(set(series) - set(old))
    changed = [k for k in old if k in series and abs(old[k] - series[k]) > 0.01]
    msg = [f"מדד: {len(series)} חודשים; חדשים: {', '.join(new_months) or 'אין'}"]
    if changed:
        msg.append(f"⚠️ מדד: {len(changed)} ערכים היסטוריים השתנו (שינוי בסיס/תיקון) — לבדוק: {changed[:6]}")
    return msg


# ── Laws ─────────────────────────────────────────────────────────────────
def refresh_laws() -> list[str]:
    sys.path.insert(0, str(SCRIPTS))
    import build_corpus as bc  # noqa
    import time
    msgs = []
    for key, title in bc.LAWS.items():
        p = bc.OUT / f"{key}.json"
        old = json.loads(p.read_text(encoding="utf-8"))["sections"] if p.exists() else {}
        wiki, ts = bc.fetch(title); time.sleep(3)
        if not wiki or wiki.startswith("<!DOCTYPE"):
            msgs.append(f"✗ {key}: הורדה נכשלה — הנוסח הקודם נשמר"); continue
        bc.build(key, title, wiki, ts)
        new = json.loads(p.read_text(encoding="utf-8"))["sections"]
        added = [k for k in new if k not in old]
        removed = [k for k in old if k not in new]
        changed = [k for k in new if k in old and (new[k]["text"] != old[k]["text"] or new[k]["amendments"] != old[k]["amendments"])]
        if added or removed or changed:
            msgs.append(f"**{title}** (נוסח {ts}): שונו {len(changed)} {changed[:15]}; נוספו {added[:10]}; הוסרו {removed[:10]}")
            for k in changed[:15]:
                msgs.append(f"  - {k} — {new[k]['title']} | תיקונים: {new[k]['amendments']}")
    return msgs or ["חקיקה: אין שינויים מאז הריצה הקודמת"]


# ── Treaties ─────────────────────────────────────────────────────────────
def refresh_treaties() -> list[str]:
    import pandas as pd
    from bs4 import BeautifulSoup
    html = curl("https://taxsummaries.pwc.com/israel/corporate/withholding-taxes", 60)
    if "Albania" not in html:
        return ["✗ אמנות: הורדה נכשלה — הטבלה הקודמת נשמרה"]
    t = pd.read_html(io.StringIO(html))[0]
    rows = [r for r in t.iloc[2:].values.tolist() if isinstance(r[1], str)]
    notes = []
    for ol in BeautifulSoup(html, "html.parser").find_all("ol"):
        items = [li.get_text(" ", strip=True) for li in ol.find_all("li", recursive=False)]  # תתי-פריטים שייכים להערת האב
        if len(items) > 50:
            notes = items; break
    import re
    m = re.search(r"Last reviewed\s*-\s*([0-9]{1,2} \w+ [0-9]{4})", re.sub(r"<[^>]+>", " ", html))
    p = ROOT / "sources" / "treaties_wht.json"
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"rows": []}
    new_rows = [{"recipient": r[0], "dividends": r[1], "interest": r[2], "royalties": r[3]} for r in rows]
    data = {"_meta": {**old.get("_meta", {}), "last_reviewed": m.group(1) if m else old.get("_meta", {}).get("last_reviewed"),
                      "fetched": date.today().isoformat()},
            "rows": new_rows, "notes": {str(i + 1): n for i, n in enumerate(notes)} or old.get("notes", {})}
    p.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    oldmap = {r["recipient"]: r for r in old["rows"]}
    diffs = [r["recipient"] for r in new_rows if oldmap.get(r["recipient"]) != r]
    return [f"אמנות: {len(new_rows)} שורות; עודכן במקור {data['_meta']['last_reviewed']}; שינויים: {diffs or 'אין'}"]


# ── Official check (מאגר החקיקה הלאומי) + parameters ───────────────────
def refresh_official() -> list[str]:
    """בדיקת כל חוק מול התיקונים הרשמיים; חוק שחסר בו תיקון ויש לו נוסח חדש יותר — נבנה מחדש ונבדק שוב."""
    sys.path.insert(0, str(SCRIPTS))
    import official_watch as ow  # noqa
    import build_corpus as bc  # noqa
    keys = [k for k in bc.LAWS if (bc.OUT / f"{k}.json").exists()]
    st = ow.check(keys)
    redo = [k for k, r in st["laws"].items() if r.get("tracked") and r.get("rebuild_recommended")]
    for k in redo:
        wiki, ts = bc.fetch(bc.LAWS[k])
        if wiki and not wiki.startswith("<!DOCTYPE"):
            bc.build(k, bc.LAWS[k], wiki, ts)
    if redo:
        st2 = ow.check(redo)
        st["laws"].update(st2["laws"])
    ow.STATUS.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    msgs = ["## עדכניות מול המקור הרשמי", ""] + (["נבנו מחדש: " + ", ".join(redo), ""] if redo else [])
    msgs += ow.report(st).split("\n")[2:]
    return msgs


def refresh_sections() -> list[str]:
    """אימות ברמת הסעיף: תיקונים ישירים מהשנתיים האחרונות מול "חוק - פרסום ברשומות" (PDF רשמי)."""
    sys.path.insert(0, str(SCRIPTS))
    import amendment_check as ac  # noqa
    r = ac.run()
    msgs = ["", "## אימות ברמת הסעיף מול רשומות", ""]
    for k, v in r["laws"].items():
        msgs.append(f"- {v['title']}: {v['status']}")
        for a in v["amendments"]:
            if a.get("not_reflected"):
                msgs.append(f"  - ⚠️ {a['name']} — סעיפים {', '.join(a['not_reflected'])} לא מסומנים בנוסח; מסמך רשמי: {a['url']}")
    return msgs


def refresh_tables() -> list[str]:
    """לוחות רשמיים מאתרי הרשויות (ביטוח לאומי). כשל — הלוח הקודם נשמר ומדווח."""
    sys.path.insert(0, str(SCRIPTS))
    import official_tables as ot  # noqa
    old = json.loads((ot.OUT / "btl_employees.json").read_text())["data"] if (ot.OUT / "btl_employees.json").exists() else None
    rec = ot.refresh()
    msg = ["", "## לוחות רשמיים", "", f"ביטוח לאומי — שיעורי דמי ביטוח לשכירים: נשלף {rec['fetched_at'][:10]}"]
    if old and old != rec["data"]:
        msg.append("⚠️ **הלוח הרשמי השתנה מאז השליפה הקודמת** — param_check יסמן ערכים שיש לעדכן ב-tax_data.json.")
    return msg


def refresh_params() -> list[str]:
    sys.path.insert(0, str(SCRIPTS))
    import param_check as pc  # noqa
    r = pc.run()
    pc.OUT.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    bad = [p for p in r["params"] if p["found"] is False]
    msgs = ["", "## פרמטרי מס מול נוסח החוק", ""]
    if bad:
        msgs.append(f"⚠️ **{len(bad)} ערכים ב-tax_data.json לא נמצאו בסעיף שממנו נלקחו — ייתכן שהחוק תוקן. לעדכן אחרי קריאת הסעיף:**")
        msgs += [f"- {p['label']} = {p['value']} ({p['law']} {p['section']})" for p in bad]
    else:
        msgs.append(f"✅ כל {sum(1 for p in r['params'] if p['found'])} הערכים הנבדקים נמצאו בנוסח הסעיף.")
    return msgs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", choices=["cpi", "laws", "treaties", "official", "sections", "tables", "params"])
    ap.add_argument("--report")
    a = ap.parse_args()
    todo = a.only or ["cpi", "laws", "official", "sections", "tables", "params", "treaties"]
    lines = [f"# דוח רענון מקורות — {date.today().isoformat()}", ""]
    for name, fn in (("cpi", refresh_cpi), ("laws", refresh_laws), ("official", refresh_official),
                     ("sections", refresh_sections), ("tables", refresh_tables), ("params", refresh_params), ("treaties", refresh_treaties)):
        if name in todo:
            try:
                lines += fn()
            except Exception as e:  # keep going; report failure
                lines.append(f"✗ {name}: שגיאה — {e}")
    lines += ["", "_tax_data.json לא שונה אוטומטית. כל שינוי חקיקה שמשפיע על שיעור/תקרה/מועד — לעדכן ידנית אחרי קריאת הסעיף._"]
    text = "\n".join(lines)
    if a.report:
        Path(a.report).write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
