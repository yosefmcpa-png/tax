#!/usr/bin/env python3
"""
מעקב רשמי אחר תיקוני חקיקה — מאגר החקיקה הלאומי של הכנסת (Knesset OData, מקור רשמי).

לכל חוק בספריית החקיקה של הסקיל:
  1. מאתר את רשומת החוק במאגר החקיקה הלאומי (KNS_IsraelLaw).
  2. שולף את רשימת החוקים המתקנים (KNS_LawBinding → KNS_Bill) עם מראה המקום הרשמי ברשומות:
     ספר החוקים (מספר חוברת), עמוד ותאריך פרסום.
  3. משווה לתאריך העדכון האחרון של הנוסח המשולב (ויקיטקסט) שממנו נבנתה הספרייה.
  4. מסמן חוק "⚠️ ייתכן שאינו מעודכן" כשפורסם תיקון רשמי אחרי העדכון האחרון של הנוסח.

תקנות אינן במאגר הכנסת (חקיקת משנה) — מסומנות "אין מעקב רשמי ממוחשב".

  python official_watch.py                 # עדכון sources/official_status.json + דוח למסך
  python official_watch.py --report out.md # גם דוח Markdown
  python official_watch.py --offline       # הדפסת המצב השמור בלבד

רשתות: knesset.gov.il (רשמי), he.wikisource.org (תאריכי עדכון הנוסח).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAWS_DIR = ROOT / "sources" / "laws"
STATUS = ROOT / "sources" / "official_status.json"
ODATA = "https://knesset.gov.il/Odata/ParliamentInfo.svc/"
WIKI_API = "https://he.wikisource.org/w/api.php"
UA = "TaxSolverResearch/1.0 (legal research tool)"
MAX_AMENDMENTS = 40

sys.path.insert(0, str(Path(__file__).parent))
from build_corpus import LAWS  # noqa: E402  key -> כותרת הדף בוויקיטקסט


def _get(url: str, timeout: int = 60, tries: int = 4) -> dict:
    last: Exception | None = None
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.load(r)
        except Exception as e:  # רשת/הגבלת קצב — ניסיון חוזר
            last = e
            time.sleep(4 * (a + 1))
    raise RuntimeError(f"{url[:120]}… — {last}")


def odata(path: str) -> list[dict]:
    sep = "&" if "?" in path else "?"
    return _get(f"{ODATA}{path}{sep}$format=json").get("value", [])


def q(s: str) -> str:
    return urllib.parse.quote(s, safe="")


# ── שלב 1: איתור החוק במאגר הרשמי ─────────────────────────────────────────
# כתיב שונה בין ויקיטקסט (כתיב חסר) למאגר הכנסת (כתיב מלא)
KNESSET_TITLES = {
    "חוק אזור סחר חפשי באילת (פטורים והנחות ממסים)": "חוק אזור סחר חופשי באילת (פטורים והנחות ממסים)",
    "חוק התכנון והבניה": "חוק התכנון והבנייה",
}


def find_law(title: str) -> dict | None:
    """רשומת KNS_IsraelLaw שתואמת את כותרת החוק (ללא שנת החקיקה). מעדיף את הגרסה בעלת הפרסום העדכני."""
    if title.startswith("תקנות") or title.startswith("הוראות"):
        return None  # חקיקת משנה — לא במאגר הכנסת
    title = KNESSET_TITLES.get(title, title)
    base = title.replace("'", "''")
    rows = odata(f"KNS_IsraelLaw?$filter={q(f'startswith(Name,{chr(39)}{base}{chr(39)})')}"
                 "&$select=IsraelLawID,Name,PublicationDate,LatestPublicationDate&$top=20")
    good = [r for r in rows if r["Name"] == title or r["Name"].startswith(title + ",") or r["Name"].startswith(title + " [")]
    if not good:
        return None
    return max(good, key=lambda r: r.get("LatestPublicationDate") or "")


# ── שלב 2: התיקונים הרשמיים ─────────────────────────────────────────────
def amendments(israel_law_id: int) -> list[dict]:
    binds = odata(f"KNS_LawBinding?$filter={q(f'IsraelLawID eq {israel_law_id}')}"
                  f"&$orderby={q('LastUpdatedDate desc')}&$top=200")
    seen: dict[int, dict] = {}
    bind_pages: dict[int, set[int]] = {}
    for b in binds:  # העמודים שבהם החוק המתקן משנה את החוק הזה (לא רק עמוד הפתיחה של החוק המתקן)
        if b.get("PageNumber"):
            bind_pages.setdefault(b["LawID"], set()).add(int(b["PageNumber"]))
    kinds = {}
    for b in binds:
        kinds.setdefault(b["LawID"], b.get("BindingTypeDesc") or "")   # מתקן ישיר / מתקן עקיף
    ids = list(kinds)
    for i in range(0, len(ids), 20):  # שליפה מרוכזת — 20 חוקים מתקנים לבקשה
        flt = " or ".join(f"BillID eq {x}" for x in ids[i:i + 20])
        for r in odata(f"KNS_Bill?$filter={q(flt)}"
                       "&$select=BillID,Name,PublicationDate,PublicationSeriesDesc,MagazineNumber,PageNumber"):
            if not r.get("PublicationDate"):
                continue
            lid = r["BillID"]
            seen[lid] = {
                "bill_id": lid,
                "name": r["Name"],
                "published": r["PublicationDate"][:10],
                "series": r.get("PublicationSeriesDesc") or "ספר החוקים",
                "issue": r.get("MagazineNumber"),
                "page": r.get("PageNumber"),
                "kind": kinds.get(lid, ""),
                "pages": sorted(bind_pages.get(lid, set()) | ({int(r["PageNumber"])} if r.get("PageNumber") else set())),
            }
    # התיקונים האחרונים לפי תאריך הפרסום הרשמי ברשומות
    return sorted(seen.values(), key=lambda a: a["published"], reverse=True)[:MAX_AMENDMENTS]


# ── שלב 3: תאריך העדכון האחרון של הנוסח המשולב ────────────────────────────
def wiki_revision(title: str) -> str | None:
    url = f"{WIKI_API}?action=query&prop=revisions&rvprop=timestamp&format=json&titles={q(title)}"
    try:
        pages = _get(url, tries=5)["query"]["pages"]
        return list(pages.values())[0]["revisions"][0]["timestamp"]
    except Exception:
        return None


def _norm(t: str) -> str:
    t = t.replace("׳", "'").replace("״", '"').replace("–", "-").replace("־", "-")
    t = re.sub(r",\s*ה?תש[^,]*$", "", t)          # השמטת ", התשפ"ו-2026"
    return re.sub(r"\s+", " ", t).strip()


def in_corpus(a: dict, boxes: list[dict]) -> dict | None:
    """האם התיקון הרשמי מנוי ברשימת החוקים המתקנים של הנוסח: התאמת עמוד ברשומות + שם (או מספר תיקון)."""
    pages = set(a.get("pages") or ([a["page"]] if a.get("page") else []))
    num = re.search(r"מס'\s*(\d+)", _norm(a["name"]))
    name = _norm(a["name"])
    for b in boxes:
        bn = _norm(b["name"])
        same_page = bool(pages & set(b["pages"]))
        # תיקון ישיר ממוספר: "תיקון מס' 285" + אותו עמוד
        if num and same_page and re.search(rf"מס'\s*{num.group(1)}\b", bn):
            return b
        # שם החוק המתקן זהה (כולל שנות התקציב שבשם) — עם עמוד תואם, או שם ארוך ומובחן
        if bn and (bn == name or (len(bn) >= 25 and (name.startswith(bn) or bn.startswith(name)))):
            if same_page or len(bn) >= 40:
                return b
        # אותו עמוד + תחילית שם משותפת ארוכה (וריאציות ניסוח: "לשנת 2025" / "לשנת התקציב 2025")
        if same_page and len(os.path.commonprefix([bn, name])) >= 30:
            return b
    return None


def citation(a: dict) -> str:
    parts = [a["series"]]
    if a.get("issue"):
        parts.append(str(a["issue"]))
    if a.get("page"):
        parts.append(f"עמ' {a['page']}")
    return f"{a['name']} ({' '.join(parts)}, פורסם {datetime.fromisoformat(a['published']).strftime('%d.%m.%Y')})"


def check(keys: list[str]) -> dict:
    out = {"checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "official_source": "מאגר החקיקה הלאומי — הכנסת (knesset.gov.il OData)", "laws": {}}
    for key in keys:
        title = LAWS[key]
        meta = json.loads((LAWS_DIR / f"{key}.json").read_text())["_meta"] if (LAWS_DIR / f"{key}.json").exists() else {}
        rev = wiki_revision(title) or meta.get("source_revision")
        time.sleep(2)  # נימוס כלפי ויקיטקסט
        rec: dict = {"title": title, "corpus_revision": meta.get("source_revision"), "corpus_built": meta.get("built")}
        law = None
        try:
            law = find_law(title)
        except RuntimeError as e:
            rec["error"] = str(e)
        if law is None:
            rec["tracked"] = False
            rec["status"] = "אין מעקב רשמי ממוחשב (חקיקת משנה / לא נמצא במאגר הכנסת) — מעקב לפי עדכוני הנוסח בלבד"
        else:
            am = amendments(law["IsraelLawID"])
            latest = am[0]["published"] if am else (law.get("LatestPublicationDate") or "")[:10]
            boxes = meta.get("amendment_boxes") or []
            corpus_rev = (meta.get("source_revision") or "")[:10]
            live_rev = (rev or "")[:10]
            am = [a for a in am if "משפיע" not in a.get("kind", "")]   # "משפיע" — אינו משנה את נוסח החוק
            for a in am:
                hit = in_corpus(a, boxes) if boxes else None
                a["in_corpus"] = bool(hit)
                a["corpus_ref"] = hit["ref"] if hit else None
            recent_from = f"{datetime.now(timezone.utc).year - 2}-{datetime.now(timezone.utc):%m-%d}"
            unlisted = [a for a in am if not a["in_corpus"]]
            missing = [a for a in unlisted if a["published"] >= recent_from]     # תיקון מהשנתיים האחרונות — מסמן "לא מעודכן"
            old_unlisted = [a for a in unlisted if a["published"] < recent_from]  # ישן ולא מנוי (בד"כ הוראת שעה שפקעה) — לידיעה
            rebuild = bool(live_rev and corpus_rev and live_rev > corpus_rev)
            if not boxes:
                status = "⚠️ לספרייה אין רשימת תיקונים לבדיקה — יש לבנות מחדש (build_corpus.py)"
            elif missing:
                status = (f"⚠️ {len(missing)} מתוך {len(am)} התיקונים הרשמיים האחרונים אינם מנויים בנוסח שבספרייה"
                          + (" — יש עדכון חדש בוויקיטקסט, לבנות מחדש" if rebuild else " — ייתכן שהנוסח טרם עודכן"))
            else:
                status = f"✓ התיקונים הרשמיים האחרונים מנויים בנוסח שבספרייה (תיקון אחרון ברשומות: {latest})"
                if old_unlisted:
                    status += f" · {len(old_unlisted)} תיקונים ישנים יותר אינם מנויים (לידיעה)"
            rec.update({
                "tracked": True, "knesset_id": law["IsraelLawID"], "knesset_name": law["Name"],
                "official_latest_publication": latest or None,
                "corpus_revision": corpus_rev or None, "live_revision": live_rev or None,
                "amendments": am, "possibly_missing": missing, "old_unlisted": old_unlisted,
                "rebuild_recommended": rebuild or not boxes,
                "stale": bool(missing) or not boxes,
                "status": status,
            })
        out["laws"][key] = rec
        try:  # פלט מקוצץ (למשל | head) לא יפיל את הריצה לפני שמירת המצב
            print(f"{key:24} {rec['status']}", flush=True)
        except BrokenPipeError:
            pass
    return out


def report(st: dict) -> str:
    lines = ["# מצב עדכניות ספריית החקיקה מול המקור הרשמי", "",
             f"נבדק: {st['checked_at']} · מקור רשמי: {st['official_source']}", "",
             "| חוק | עדכון הנוסח | תיקון רשמי אחרון | מצב |", "|---|---|---|---|"]
    for key, r in st["laws"].items():
        lines.append(f"| {r['title']} | {(r.get('corpus_revision') or '?')[:10]} | {r.get('official_latest_publication') or '—'} | {r['status']} |")
    for key, r in st["laws"].items():
        if r.get("possibly_missing"):
            lines += ["", f"## {r['title']} — תיקונים שייתכן שאינם בנוסח", ""]
            lines += [f"- {citation(a)}" for a in r["possibly_missing"]]
    lines += ["", "_הבדיקה משווה תאריכים: תיקון שפורסם לפני עדכון הנוסח ככל הנראה שולב בו, אך הדבר לא אומת סעיף-סעיף. "
              "לציטוט בכתב טענות — לאמת מול רשומות/נבו._"]
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="מפתחות חוקים לבדיקה (ברירת מחדל: כל הספרייה)")
    ap.add_argument("--report", help="כתיבת דוח Markdown לקובץ")
    ap.add_argument("--offline", action="store_true", help="הצגת המצב השמור בלי גישה לרשת")
    a = ap.parse_args()
    if a.offline:
        st = json.loads(STATUS.read_text())
    else:
        keys = a.only or [k for k in LAWS if (LAWS_DIR / f"{k}.json").exists()]
        st = check(keys)
        if a.only and STATUS.exists():  # עדכון חלקי — שמירת השאר
            prev = json.loads(STATUS.read_text()); prev["laws"].update(st["laws"]); prev["checked_at"] = st["checked_at"]; st = prev
        STATUS.write_text(json.dumps(st, ensure_ascii=False, indent=1))
    md = report(st)
    try:
        sys.stdout.flush()
    except BrokenPipeError:
        pass
    if a.report:
        Path(a.report).write_text(md, encoding="utf-8")
    print("\n" + md)
    sys.exit(1 if any(r.get("stale") for r in st["laws"].values()) else 0)


if __name__ == "__main__":
    main()
