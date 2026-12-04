#!/usr/bin/env python3
"""
בניית ספריית החקיקה (sources/laws/*.json) מנוסחי "ספר החוקים הפתוח" בוויקיטקסט.

שימוש (מחייב גישת רשת ל-he.wikisource.org):
  python build_corpus.py            # מוריד ובונה את כל החוקים ברשימה
  python build_corpus.py --from-dir /path/to/wiki   # בונה מקבצי .wiki שכבר הורדו (key.wiki)

כל קובץ פלט: {"_meta": {...}, "sections": {"62א": {"title","amendments","chapter","text"}, ...}}
מקור: ויקיטקסט — נוסח משולב בלתי רשמי, מתוחזק ע"י מתנדבים מול רשומות. לציטוט בכתב טענות — לאמת מול נבו/רשומות.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

LAWS = {
    "ordinance": "פקודת מס הכנסה",
    "realestate": "חוק מיסוי מקרקעין (שבח ורכישה)",
    "vat": "חוק מס ערך מוסף",
    "ni": "חוק הביטוח הלאומי",
    "encouragement": "חוק לעידוד השקעות הון",
    "inflation_adjustments": "חוק מס הכנסה (תיאומים בשל אינפלציה)",
    "rent_exemption": "חוק מס הכנסה (פטור ממס על הכנסה מהשכרת דירת מגורים)",
    "depreciation_regs": "תקנות מס הכנסה (פחת)",
    "expenses_regs": "תקנות מס הכנסה (ניכוי הוצאות מסויימות)",
    "car_expenses_regs": "תקנות מס הכנסה (ניכוי הוצאות רכב)",
    "car_benefit_regs": "תקנות מס הכנסה (שווי השימוש ברכב)",
    "filing_exemption_regs": "תקנות מס הכנסה (פטור מהגשת דין וחשבון)",
    "car_benefit_temp_regs": "תקנות מס הכנסה (שווי השימוש ברכב) (הוראת שעה)",
    "purchase_tax_regs": "תקנות מיסוי מקרקעין (שבח ורכישה) (מס רכישה)",
    "it_appeal_regs": "תקנות בית משפט (ערעורים בעניני מס הכנסה)",
    "interest_3i_regs": "תקנות מס הכנסה (קביעת שיעור ריבית לענין סעיף 3(י))",
    "vat_regs": "תקנות מס ערך מוסף",
    "vat_appeal_regs": "תקנות מס ערך מוסף ומס קניה (סדרי הדין בערעור)",
    "angels_law": "חוק לעידוד תעשייה עתירת ידע (הוראת שעה)",
    "provident_rules_regs": "תקנות מס הכנסה (כללים לאישור ולניהול קופות גמל)",
    "unlawful_payments_regs": "תקנות מס הכנסה (כללים בדבר חיוב במס על תשלומים לקרן שלא אושרה ותשלומים שלא כדין)",
    # ── הרחבה: חקיקה שהסקיל מסתמך עליה (ניכוי במקור, מס בריאות, ספרים, גמל, דיני עזר) ──
    "health_insurance": "חוק ביטוח בריאות ממלכתי",
    "provident_funds_law": "חוק הפיקוח על שירותים פיננסיים (קופות גמל)",
    "payroll_wht_regs": "תקנות מס הכנסה (ניכוי ממשכורת ומשכר עבודה)",
    "services_wht_regs": "תקנות מס הכנסה (ניכוי מתשלומים בעד שירותים או נכסים)",
    "interest_dividend_wht_regs": "תקנות מס הכנסה (ניכוי מריבית, מדיבידנד ומרווחים מסוימים)",
    "foreign_resident_wht_regs": "תקנות מס הכנסה (ניכוי מתשלומים לתושב חוץ)",
    "securities_wht_regs": "תקנות מס הכנסה (ניכוי מתמורה, מתשלום או מרווח הון במכירת נייר ערך, במכירת יחידה בקרן נאמנות או בעסקה עתידית)",
    "bookkeeping_regs": "הוראות מס הכנסה (ניהול פנקסי חשבונות)",
    "eilat_law": "חוק אזור סחר חפשי באילת (פטורים והנחות ממסים)",
    "companies_law": "חוק החברות",
    "planning_law": "חוק התכנון והבניה",
    "interpretation_law": "חוק הפרשנות",
    "limitation_law": "חוק ההתיישנות",
}
UA = "TaxSolverResearch/1.0 (legal research tool)"
OUT = Path(__file__).resolve().parents[1] / "sources" / "laws"


def fetch(title: str) -> tuple[str, str | None]:
    u = f"https://he.wikisource.org/w/index.php?title={urllib.parse.quote(title.replace(' ', '_'))}&action=raw"
    for a in range(5):
        out = subprocess.run(["curl", "-sS", "-m", "120", "-A", UA, u], capture_output=True, text=True).stdout
        if out and not out.startswith("<!DOCTYPE") and "too many requests" not in out:
            break
        time.sleep(8 * (a + 1))
    api = ("https://he.wikisource.org/w/api.php?action=query&prop=revisions&rvprop=timestamp&format=json&titles="
           + urllib.parse.quote(title))
    ts = None
    for a in range(5):  # ויקיטקסט מגביל קצב (429) — ניסיונות חוזרים, כדי שתאריך הנוסח לא יאבד
        try:
            r = json.loads(subprocess.run(["curl", "-sS", "-m", "30", "-A", UA, api], capture_output=True, text=True).stdout)
            ts = list(r["query"]["pages"].values())[0]["revisions"][0]["timestamp"]
            break
        except Exception:
            time.sleep(5 * (a + 1))
    return out, ts


# ── רשימת החוקים המתקנים בכותרת הדף ({{ח:תיבה|עמודים|שם|קישור לרשומות}}) ──────────
BOX = re.compile(r"\{\{ח:תיבה\|([^|{}]*)\|([^|{}]*)\|([^|{}]*)\}\}")


def amendment_boxes(wiki: str) -> list[dict]:
    """החוקים המתקנים שמנויים בראש הדף, עם מספרי העמודים ברשומות וקישור למסמך הרשמי (fs.knesset.gov.il)."""
    head = wiki[: wiki.find("{{ח:פתיח-סוף}}")] if "{{ח:פתיח-סוף}}" in wiki else wiki[:120_000]
    out = []
    for pages, name, url in BOX.findall(head):
        nums = [int(n) for n in re.findall(r"\d+", pages.split(",")[-1] if "״" in pages else pages)]
        out.append({"ref": pages.strip(), "pages": sorted(set(nums)), "name": name.strip(), "url": url.strip()})
    return out


# ── wikitext → plain text ────────────────────────────────────────────────
def _split_args(inner: str) -> list[str]:
    """Split template args on top-level '|'."""
    parts, depth, cur, i = [], 0, "", 0
    while i < len(inner):
        if inner.startswith("{{", i):
            depth += 1; cur += "{{"; i += 2; continue
        if inner.startswith("}}", i):
            depth -= 1; cur += "}}"; i += 2; continue
        if inner.startswith("[[", i):
            depth += 1; cur += "[["; i += 2; continue
        if inner.startswith("]]", i):
            depth -= 1; cur += "]]"; i += 2; continue
        if inner[i] == "|" and depth == 0:
            parts.append(cur); cur = ""; i += 1; continue
        cur += inner[i]; i += 1
    parts.append(cur)
    return parts


def _render_template(name: str, args: list[str]) -> str:
    pos = [a for a in args if "=" not in a.split("|")[0] or a.startswith("(")]
    named = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in args if "=" in a and not a.startswith("(")}
    if name in ("ח:פנימי", "ח:חיצוני"):
        return pos[1] if len(pos) > 1 and pos[1] else (pos[0] if pos else "")
    if name == "ח:הערה":
        return f"({pos[0]})" if pos else ""
    if re.fullmatch(r"ח:ת+", name):
        marks = "".join(p for p in pos if p)
        return ("\n" + "  " * (len(name) - 4) + marks + " ") if marks else ("\n" + "  " * (len(name) - 4))
    if name in ("ח:תיבה", "ח:מאגר", "ח:התחלה", "ח:סוף", "ח:מפריד", "ח:פתיח-התחלה", "ח:סוגר", "ח:חתימות"):
        return ""
    return pos[-1] if pos else ""


def render(text: str) -> str:
    # innermost-first template expansion
    pat = re.compile(r"\{\{([^{}]*)\}\}")
    for _ in range(12):
        new = pat.sub(lambda m: _render_template(_split_args(m.group(1))[0].strip(), _split_args(m.group(1))[1:]), text)
        if new == text:
            break
        text = new
    text = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", text)
    text = re.sub(r"<wbr\s*/?>", "", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("'''", "").replace("''", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


SEC = re.compile(r"^\{\{ח:סעיף\*?\|(.*)\}\}\s*$")
CHAP = re.compile(r"^\{\{ח:קטע\d?\|(.*)\}\}\s*$")


def parse(wiki: str) -> dict:
    sections, cur, chapter, buf = {}, None, "", []

    def flush():
        if cur:
            num, title, amend = cur
            key = num
            k = 2
            while key in sections:  # duplicates (e.g. schedules) get a suffix
                key = f"{num}#{k}"; k += 1
            sections[key] = {"title": render(title), "amendments": amend, "chapter": chapter,
                             "text": render("\n".join(buf))}

    for line in wiki.splitlines():
        m = SEC.match(line)
        if m:
            flush(); buf = []
            args = _split_args(m.group(1))
            named = {a.split("=", 1)[0]: a.split("=", 1)[1] for a in args if "=" in a}
            pos = [a for a in args if "=" not in a]
            num = pos[0].strip() if pos and pos[0].strip() else named.get("עוגן", "").replace("סעיף ", "").replace(".", "(") + (")" if "." in named.get("עוגן", "") else "")
            title = pos[1] if len(pos) > 1 else ""
            amend = (pos[2] if len(pos) > 2 else named.get("תיקון", "")).replace("תיקון:", "").strip()
            cur = (num or "?", title, amend)
            continue
        m = CHAP.match(line)
        if m:
            args = _split_args(m.group(1))
            chapter = render(args[-1]) if args else chapter
            continue
        buf.append(line)
    flush()
    return sections


def build(key: str, title: str, wiki: str, ts: str | None) -> Path:
    secs = parse(wiki)
    out = {"_meta": {"key": key, "title": title, "source": "he.wikisource.org — ספר החוקים הפתוח",
                     "amendment_boxes": amendment_boxes(wiki),
                     "source_url": f"https://he.wikisource.org/wiki/{urllib.parse.quote(title.replace(' ', '_'))}",
                     "source_revision": ts, "built": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                     "sections": len(secs),
                     "disclaimer": "נוסח משולב בלתי רשמי. לציטוט בכתב טענות — לאמת מול נבו/רשומות."},
           "sections": secs}
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{key}.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    return p


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--from-dir"); ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    for key, title in LAWS.items():
        if a.only and key not in a.only:
            continue
        if a.from_dir and (Path(a.from_dir) / f"{key}.wiki").exists():
            wiki, ts = (Path(a.from_dir) / f"{key}.wiki").read_text(encoding="utf-8"), None
        else:
            wiki, ts = fetch(title); time.sleep(3)
        if not wiki or wiki.startswith("<!DOCTYPE"):
            print(f"✗ {key}: לא הורד"); continue
        p = build(key, title, wiki, ts)
        print(f"✓ {key}: {json.loads(p.read_text())['_meta']['sections']} סעיפים → {p.name} ({ts})")


if __name__ == "__main__":
    main()
