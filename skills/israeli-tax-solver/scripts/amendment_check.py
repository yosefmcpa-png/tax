#!/usr/bin/env python3
"""
אימות ברמת הסעיף מול המסמך הרשמי ברשומות (fs.knesset.gov.il).

לכל תיקון רשמי מהשנתיים האחרונות שנמצא ברשימת התיקונים של הנוסח (official_watch.py):
  1. מוריד את קובץ ה-PDF הרשמי של החוק המתקן — "חוק - פרסום ברשומות" ממאגר הכנסת (KNS_DocumentBill),
     ומוודא שהמסמך אכן מזכיר את מספר התיקון.
  2. בחוק מתקן ישיר — מחלץ את הסעיפים שתוקנו מהערות השוליים ("תיקון סעיף X" / "הוספת סעיף X").
     חוק מתקן עקיף (חוק הסדרים וכד') — לא מחולץ: טקסט ה-PDF שלו משובש ואינו מאפשר חילוץ אמין.
  3. בודק שכל סעיף כזה קיים בספרייה ושסימון התיקונים שלו כולל את שנת החוק המתקן (למשל תשפ״ו).

תוצאה: sources/amendment_check.json — לכל סעיף שתוקן לאחרונה: החוק המתקן, מראה מקום ברשומות, קישור ל-PDF הרשמי,
והאם הנוסח שבספרייה משקף אותו. lookup.py מציג זאת ליד הסעיף.

  python amendment_check.py
רשת: fs.knesset.gov.il. דורש pdftotext (poppler).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAWS_DIR = ROOT / "sources" / "laws"
STATUS = ROOT / "sources" / "official_status.json"
OUT = ROOT / "sources" / "amendment_check.json"
UA = "TaxSolverResearch/1.0 (legal research tool)"
BIDI = re.compile("[‎‏‪-‮⁦-⁩]")
SEC = r"(\d+[א-ת]{0,3}\d*[א-ת]{0,2})"
# שם החוק הנבדק כפי שמופיע בחוק מתקן עקיף (כותרת הפרק / הערת השוליים)
LAW_NAMES = {
    "ordinance": ["פקודת מס הכנסה"],
    "realestate": ["חוק מיסוי מקרקעין"],
    "vat": ["חוק מס ערך מוסף", "חוק מע\"מ"],
    "ni": ["חוק הביטוח הלאומי"],
    "encouragement": ["חוק לעידוד השקעות הון"],
    "inflation_adjustments": ["חוק מס הכנסה (תיאומים בשל אינפלציה)"],
    "rent_exemption": ["חוק מס הכנסה (פטור ממס על הכנסה מהשכרת דירת מגורים)"],
    "angels_law": ["חוק לעידוד תעשייה עתירת ידע"],
    "health_insurance": ["חוק ביטוח בריאות ממלכתי"],
    "provident_funds_law": ["חוק הפיקוח על שירותים פיננסיים (קופות גמל)"],
    "eilat_law": ["חוק אזור סחר חופשי באילת", "חוק אזור סחר חפשי באילת"],
    "companies_law": ["חוק החברות"],
    "planning_law": ["חוק התכנון והבנייה", "חוק התכנון והבניה"],
    "interpretation_law": ["חוק הפרשנות"],
    "limitation_law": ["חוק ההתיישנות"],
}


def hebrew_year(name: str) -> str | None:
    """'התשפ"ו-2026' → 'תשפ״ו' (כפי שמסומן בנוסח המשולב)."""
    m = re.search(r"ה?(תש[א-ת]{0,2})[\"״']([א-ת])", name)
    return f"{m.group(1)}״{m.group(2)}" if m else None


def pdf_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=90) as r, tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(r.read()); f.flush()
        out = subprocess.run(["pdftotext", f.name, "-"], capture_output=True, text=True).stdout
    return BIDI.sub("", out)


NOTE = re.compile(r"(?:תיקון|הוספת|החלפת|ביטול)\s*(?:סעיף|סעיפים)\s*([0-9][0-9א-ת]*(?:\s*(?:,|ו[־-]?)\s*[0-9][0-9א-ת]*)*)")


ODATA = "https://knesset.gov.il/Odata/ParliamentInfo.svc/"


def official_pdf(bill_id: int | None) -> str | None:
    """קישור ל"חוק - פרסום ברשומות" של החוק המתקן, ממאגר הכנסת (KNS_DocumentBill)."""
    if not bill_id:
        return None
    url = f"{ODATA}KNS_DocumentBill?$filter={urllib.parse.quote(f'BillID eq {bill_id}', safe='')}&$format=json"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
            docs = json.load(r)["value"]
    except Exception:
        return None
    for d in docs:
        if "פרסום ברשומות" in (d.get("GroupTypeDesc") or "") and (d.get("FilePath") or "").endswith(".pdf"):
            return d["FilePath"]
    return None


def is_direct(name: str, key: str) -> bool:
    """חוק מתקן ישיר: "חוק לתיקון פקודת מס הכנסה (מס' 285)" / "חוק הביטוח הלאומי (תיקון מס' 265)"."""
    n = name.replace("״", '"')
    return any(n.startswith(f"חוק לתיקון {nm}") or (n.startswith(nm) and "(תיקון" in n) for nm in LAW_NAMES.get(key, []))


def resolve(token: str, secs: dict) -> str | None:
    """'121לפקודה' → '121': התחילית הארוכה ביותר שקיימת כסעיף בספרייה."""
    for i in range(len(token), 0, -1):
        cand = token[:i]
        if cand in secs or any(k.split("#")[0] == cand for k in secs):
            return cand
    return None


def sections_for(text: str, secs: dict) -> list[str]:
    """הסעיפים שתוקנו לפי הערות השוליים במסמך הרשמי ("תיקון סעיף 64א2", "הוספת סעיפים 9ג ו־9ד").
    משמש רק לחוק מתקן ישיר — בחוק עקיף חילוץ הטקסט מה-PDF אינו אמין (סדר מילים משובש), ולכן לא נעשה."""
    out: set[str] = set()
    for m in NOTE.finditer(text):
        for tok in re.findall(r"[0-9][0-9א-ת]*", m.group(1)):
            r = resolve(tok, secs)
            if r:
                out.add(r)
    return sorted(out)


def run() -> dict:
    st = json.loads(STATUS.read_text())
    since = f"{datetime.now(timezone.utc).year - 3}-{datetime.now(timezone.utc):%m-%d}"
    res = {"checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "source": "רשומות — קבצי PDF רשמיים באתר הכנסת (fs.knesset.gov.il)", "laws": {}}
    for key, r in st["laws"].items():
        if not r.get("tracked") or key not in LAW_NAMES:
            continue
        meta = json.loads((LAWS_DIR / f"{key}.json").read_text())
        secs, boxes = meta["sections"], meta["_meta"].get("amendment_boxes", [])
        rows = []
        for a in r.get("amendments", []):
            if a["published"] < since or not a.get("in_corpus"):
                continue
            url = official_pdf(a.get("bill_id")) or ""   # המסמך הרשמי "חוק - פרסום ברשומות" ממאגר הכנסת
            rec = {"name": a["name"], "published": a["published"], "issue": a.get("issue"), "page": a.get("page"),
                   "url": url, "year_tag": hebrew_year(a["name"]), "sections": [], "reflected": [], "not_reflected": []}
            if not is_direct(a["name"], key):
                rec["note"] = "חוק מתקן עקיף — נבדק ברמת רשימת התיקונים בלבד (חילוץ סעיפים מ-PDF של חוק עקיף אינו אמין)"
                rows.append(rec); continue
            if "fs.knesset.gov.il" not in url:
                rec["note"] = "המסמך הרשמי (פרסום ברשומות) לא נמצא במאגר הכנסת"
                rows.append(rec); continue
            try:
                text = pdf_text(url); time.sleep(1)
            except Exception as e:
                rec["note"] = f"הורדת המסמך הרשמי נכשלה: {e}"
                rows.append(rec); continue
            num = re.search(r"מס['׳]\s*(\d+)", a["name"])
            if num and num.group(1) not in text:   # וידוא שזה אכן המסמך של התיקון הזה
                rec["note"] = f"המסמך שנשלף אינו מזכיר את תיקון מס' {num.group(1)} — לא נבדק"
                rows.append(rec); continue
            found = sections_for(text, secs)
            rec["sections"] = found
            for s in found:
                cand = [k for k in secs if k == s or k.split("#")[0] == s]
                tag = rec["year_tag"]
                if cand and tag and any(tag in secs[k]["amendments"] for k in cand):
                    rec["reflected"].append(s)
                else:
                    rec["not_reflected"].append(s)
            rows.append(rec)
        n_sec = sum(len(x["sections"]) for x in rows)
        n_ok = sum(len(x["reflected"]) for x in rows)
        res["laws"][key] = {"title": r["title"], "amendments": rows, "sections_checked": n_sec, "sections_reflected": n_ok,
                            "status": (f"✓ {n_ok}/{n_sec} הסעיפים שתוקנו בשנתיים האחרונות מסומנים כמתוקנים בנוסח" if n_sec and n_ok == n_sec
                                       else f"⚠️ {n_sec - n_ok} מתוך {n_sec} סעיפים שתוקנו אינם מסומנים בנוסח בשנת התיקון — לבדוק מול המסמך הרשמי" if n_sec
                                       else "אין תיקון ישיר בשנתיים האחרונות — נבדק ברמת רשימת התיקונים בלבד")}
        print(f"{key:22} {res['laws'][key]['status']}", flush=True)
    OUT.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return res


def section_index() -> dict[tuple[str, str], list[dict]]:
    """(חוק, סעיף) → התיקונים הרשמיים האחרונים שנגעו בו (לשימוש lookup.py)."""
    if not OUT.exists():
        return {}
    data = json.loads(OUT.read_text())
    idx: dict[tuple[str, str], list[dict]] = {}
    for key, r in data["laws"].items():
        for a in r["amendments"]:
            for s in a["sections"]:
                idx.setdefault((key, s), []).append({**a, "ok": s in a["reflected"]})
    return idx


if __name__ == "__main__":
    r = run()
    sys.exit(1 if any(v["status"].startswith("⚠️") for v in r["laws"].values()) else 0)
