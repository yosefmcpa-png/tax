#!/usr/bin/env python3
"""
חיפוש וציטוט מספריית החקיקה (sources/laws).

  python lookup.py --list                               # רשימת החוקים, מספר סעיפים ותאריך הנוסח
  python lookup.py ordinance 62א                        # נוסח סעיף מלא (כולל תתי-סעיפים כמו 3(א))
  python lookup.py realestate 49ב --max 4000
  python lookup.py --search "חברה עתירת יגיעה אישית"     # חיפוש בכל החוקים
  python lookup.py --search "דירת מגורים מזכה" --law realestate --top 8
  python lookup.py --search "183 ימים" "425 ימים"        # כמה מונחים — כולם חייבים להופיע

הפלט כולל מראה מקום מוכן לציטוט: "סעיף 62א(א1) לפקודת מס הכנסה [נוסח חדש]" + תאריך הנוסח במקור.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LAWS_DIR = Path(__file__).resolve().parents[1] / "sources" / "laws"
STATUS_FILE = LAWS_DIR.parent / "official_status.json"


AMEND_FILE = LAWS_DIR.parent / "amendment_check.json"


def section_amendments(key: str, section: str) -> str:
    """תיקונים רשמיים אחרונים שנגעו בסעיף (amendment_check.py ← "חוק - פרסום ברשומות" באתר הכנסת)."""
    try:
        data = json.loads(AMEND_FILE.read_text())["laws"].get(key, {})
    except Exception:
        return ""
    base = section.split("(")[0].split("#")[0]
    out = []
    for a in data.get("amendments", []):
        if base in a.get("sections", []):
            ok = "✓ משולב בנוסח" if base in a.get("reflected", []) else "⚠️ לא מסומן בנוסח — לבדוק מול המסמך הרשמי"
            out.append(f"_תוקן ב{a['name']} (ס\"ח {a.get('issue') or '?'}, עמ' {a.get('page') or '?'}, {a['published']}) — {ok}; מסמך רשמי: {a['url']}_")
    return "\n".join(out)


def official_line(key: str) -> str:
    """שורת עדכניות מול המקור הרשמי (official_watch.py ← מאגר החקיקה הלאומי של הכנסת)."""
    try:
        st = json.loads(STATUS_FILE.read_text())
        r = st["laws"].get(key)
    except Exception:
        return "_עדכניות מול המקור הרשמי: לא נבדקה (הרץ official_watch.py)._"
    if not r:
        return "_עדכניות מול המקור הרשמי: לא נבדקה (הרץ official_watch.py)._"
    return f"_עדכניות מול מאגר החקיקה הלאומי (נבדק {st['checked_at'][:10]}): {r['status']}_"
CITE = {
    "ordinance": "לפקודת מס הכנסה [נוסח חדש], התשכ\"א-1961",
    "realestate": "לחוק מיסוי מקרקעין (שבח ורכישה), התשכ\"ג-1963",
    "vat": "לחוק מס ערך מוסף, התשל\"ו-1975",
    "ni": "לחוק הביטוח הלאומי [נוסח משולב], התשנ\"ה-1995",
    "encouragement": "לחוק לעידוד השקעות הון, התשי\"ט-1959",
    "inflation_adjustments": "לחוק מס הכנסה (תיאומים בשל אינפלציה), התשמ\"ה-1985",
    "rent_exemption": "לחוק מס הכנסה (פטור ממס על הכנסה מהשכרת דירת מגורים), התש\"ן-1990",
    "depreciation_regs": "לתקנות מס הכנסה (פחת), 1941",
    "expenses_regs": "לתקנות מס הכנסה (ניכוי הוצאות מסויימות), התשל\"ב-1972",
    "car_expenses_regs": "לתקנות מס הכנסה (ניכוי הוצאות רכב), התשנ\"ה-1995",
    "car_benefit_regs": "לתקנות מס הכנסה (שווי השימוש ברכב), התשמ\"ז-1987",
    "filing_exemption_regs": "לתקנות מס הכנסה (פטור מהגשת דין וחשבון), התשמ\"ח-1988",
}


def cite(key: str) -> str:
    """מראה מקום לכותרת: CITE אם קיים; אחרת "ל" + שם החיקוק הרשמי מהמטא (בלי שנה — לא ממציאים)."""
    if key in CITE:
        return CITE[key]
    try:
        return "ל" + load(key)["_meta"]["title"]
    except Exception:
        return key


def load(key: str) -> dict:
    p = LAWS_DIR / f"{key}.json"
    if not p.exists():
        sys.exit(f"אין חוק בשם {key}. הרץ --list")
    return json.loads(p.read_text(encoding="utf-8"))


def all_keys() -> list[str]:
    return sorted(p.stem for p in LAWS_DIR.glob("*.json"))


def section_word(key: str) -> str:
    return "תקנה" if key.endswith("_regs") else "סעיף"


HEB = "אבגדהוזחטיכלמנסעפצקרשת"
AMBIG: list[str] = []   # סימונים שהופיעו יותר מפעם אחת בטווח (רמות מקוננות שטוחות בטקסט)


def _next_marker(m: str) -> str | None:
    """(ב)→(ג), (3)→(4), (א1)→(ב); None כשאין הגדרה."""
    if m.isdigit():
        return str(int(m) + 1)
    if m and m[0] in HEB and HEB.index(m[0]) + 1 < len(HEB):
        return HEB[HEB.index(m[0]) + 1]
    return None


ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]
_MARK = r"\((?:[א-ת]{1,2}\d{0,2}[א-ת]{0,2}|\d{1,3}[א-ת]{0,2}|[IVX]{1,4})\)"
_LINE = re.compile(r"(?m)^[ \t]*((?:" + _MARK + r")+)")


def _succ(cur: str, m: str) -> bool:
    """האם m הוא הסימון הבא אחרי cur באותה רמה: (א)→(ב), (3)→(4), (I)→(II), וגם סימון שהוכנס: (א)→(א1), (ב)→(בא)."""
    if m == cur:
        return False
    if cur in ROMAN:
        return m in ROMAN and ROMAN.index(m) == ROMAN.index(cur) + 1
    if len(m) == len(cur) > 1 and m[:-1] == cur[:-1] and cur[-1] in HEB and m[-1] in HEB:   # (ג1ב)→(ג1ג)
        return HEB.index(m[-1]) == HEB.index(cur[-1]) + 1
    sc, sm = re.fullmatch(r"([א-ת]+)(\d+)", cur), re.fullmatch(r"([א-ת]+)(\d+)", m)
    if sc and sm and sc.group(1) == sm.group(1):          # (ב1)→(ב2)
        return int(sm.group(2)) == int(sc.group(2)) + 1
    if m.startswith(cur) and len(m) > len(cur):          # (א)→(א1), (ב)→(בא), (7)→(7א)
        return True
    dc = re.match(r"\d+", cur)
    if dc:                                                # (7א)→(8), (3)→(4)
        dm = re.match(r"\d+$|\d+(?=[א-ת])", m)
        return bool(dm) and int(dm.group()) == int(dc.group()) + 1
    base = cur[0]
    if base in HEB and HEB.index(base) + 1 < len(HEB):    # (א1)→(ב), (ב)→(ג1)
        return m == HEB[HEB.index(base) + 1]
    return False


def _tree(text: str) -> list[tuple[tuple[str, ...], int]]:
    """רשימת צמתים (מסלול, היסט) לפי רצף הסימונים — לא לפי הזחה (בנוסח הספרייה כל הרמות באותה הזחה)."""
    stack: list[str] = []
    out = []
    indented = re.search(r"(?m)^[ \t]+" + _MARK, text) is not None   # יש הזחה לרמות מקוננות → עמודה 0 = רמה עליונה
    for lm in _LINE.finditer(text):
        col0 = not lm.group(0)[:1].isspace()
        for k, mm in enumerate(re.finditer(_MARK, lm.group(1))):
            m = mm.group()[1:-1]
            if k == 0 and col0 and indented and stack:
                stack.clear()
                stack.append(m)
            elif k == 0:
                lvl = next((d for d in range(len(stack) - 1, -1, -1) if _succ(stack[d], m)), None)
                if lvl is None:
                    stack.append(m)
                else:
                    del stack[lvl:]
                    stack.append(m)
            else:                                          # (4)(א) — סימון נוסף באותה שורה הוא תמיד ילד
                stack.append(m)
            out.append((tuple(stack), lm.start()))
    return out


def subsection(text: str, path: list[str]) -> str:
    """חילוץ תת-סעיף לפי מסלול סימונים מלא, למשל ['ב','3'] — לפי עץ הסימונים, כך ש-(ב) של פסקת משנה
    אינו מתבלבל עם (ב) של פרט-משנה מקונן."""
    AMBIG.clear()
    nodes = _tree(text)
    want = tuple(path)
    for i, (pth, off) in enumerate(nodes):
        if pth == want:
            end = next((o for q, o in nodes[i + 1:] if len(q) <= len(want) and o > off), len(text))
            return text[off:end].strip()
    return ""


def show(key: str, num: str, maxlen: int) -> None:
    d = load(key); secs = d["sections"]
    hits = [k for k in secs if k == num or k.startswith(num + "(") or k.split("#")[0] == num]
    if not hits and "(" in num:   # תת-סעיף, למשל 91(ב)(3) — מציגים את הקטע מתוך הסעיף/המפתח הארוך ביותר הקיים
        parts = re.findall(r"\(([^()]+)\)", num)
        head = num.split("(", 1)[0]
        base, path = None, []
        for i in range(len(parts), -1, -1):
            cand = head + "".join(f"({x})" for x in parts[:i])
            if cand in secs and i < len(parts):
                base, path = cand, parts[i:]
                break
        if base:
            excerpt = subsection(secs[base]["text"], path)
            if not excerpt and base != head:   # מפתח-משנה (למשל "9(7א)") — הטקסט פותח בסימון שלו
                excerpt = subsection(secs[base]["text"], [parts[len(parts) - len(path) - 1]] + path)
            if not excerpt and base != head and head in secs:
                excerpt = subsection(secs[head]["text"], parts)
            if excerpt:
                print(f"## {section_word(key)} {num} {cite(key)} — {secs[base]['title']} (קטע מתוך סעיף {base})")
                if AMBIG:
                    print(f"⚠️ הסימון {', '.join('(' + x + ')' for x in AMBIG)} מופיע יותר מפעם אחת בטווח (גם כפרט מקונן) — מוצג המופע הראשון. "
                          f"לוודא בהקשר: python scripts/lookup.py {key} {base} --max 30000")
                print(excerpt[:maxlen] + (f"\n…[נחתך — הגדל --max]" if len(excerpt) > maxlen else ""))
                m = d["_meta"]
                print(f"\n_מקור: {m['source']} ({m.get('source_revision') or 'תאריך נוסח לא ידוע'}); {m['disclaimer']}_")
                print(official_line(key))
                sa = section_amendments(key, num)
                if sa:
                    print(sa)
                return
    if not hits:
        near = [k for k in secs if k.startswith(num)][:10]
        sys.exit(f"סעיף {num} לא נמצא ב-{key}. אולי: {near}")
    for k in hits:
        s = secs[k]
        print(f"## {section_word(key)} {k} {cite(key)} — {s['title']}")
        if s["amendments"]:
            print(f"_תיקונים: {s['amendments']}_")
        if s["chapter"]:
            print(f"_פרק: {s['chapter']}_")
        txt = s["text"]
        print(txt[:maxlen] + (f"\n…[נחתך — {len(txt):,} תווים; הגדל --max]" if len(txt) > maxlen else ""))
        print()
    m = d["_meta"]
    print(f"_מקור: {m['source']} ({m.get('source_revision') or 'תאריך נוסח לא ידוע'}); {m['disclaimer']}_")
    shown: list[str] = []
    for k in hits:  # סעיף שמחולק לכמה חלקים (283, 283#2) — כל תיקון מוצג פעם אחת
        for line in section_amendments(key, k).split("\n"):
            if line and line not in shown:
                shown.append(line)
    if shown:
        print("\n".join(shown))
    print(official_line(key))


def search(terms: list[str], law: str | None, top: int) -> None:
    keys = [law] if law else all_keys()
    results = []
    for key in keys:
        d = load(key)
        for num, s in d["sections"].items():
            blob = f"{s['title']}\n{s['text']}"
            if all(t in blob for t in terms):
                score = sum(blob.count(t) for t in terms) + (5 if any(t in s["title"] for t in terms) else 0)
                results.append((score, key, num, s))
    results.sort(key=lambda r: -r[0])
    if not results:
        print("לא נמצאו התאמות. נסה מונח קצר יותר / צורה אחרת של המילה (למשל 'מזכה' במקום 'מזכות').")
        return
    print(f"נמצאו {len(results)} סעיפים; מוצגים {min(top, len(results))} המובילים:\n")
    for score, key, num, s in results[:top]:
        txt = s["text"]
        i = min((txt.find(t) for t in terms if t in txt), default=0)
        snip = txt[max(0, i - 120): i + 240].replace("\n", " ")
        print(f"- **{section_word(key)} {num} {cite(key)}** — {s['title']}\n  …{snip}…\n")
    print("להצגת סעיף מלא: python lookup.py <law> <section>")


def treaty(country: str) -> None:
    d = json.loads((LAWS_DIR.parent / "treaties_wht.json").read_text(encoding="utf-8"))
    rows = [r for r in d["rows"] if country.lower() in r["recipient"].lower()]
    if not rows:
        sys.exit(f"לא נמצאה אמנה עבור '{country}'. ייתכן שאין אמנה — ראו references/treaties.md")
    for r in rows:
        print(f"### אמנת ישראל–{r['recipient']} — ניכוי במקור מקסימלי מישראל")
        print(f"| דיבידנד | ריבית | תמלוגים |\n|---|---|---|\n| {r['dividends']} | {r['interest']} | {r['royalties']} |\n")
        for n in sorted({x for v in r.values() for x in re.findall(r"\((\d+)", str(v))}, key=int):
            for k in [x.strip() for x in n.split(",")]:
                if k in d["notes"]:
                    print(f"- הערה {k}: {d['notes'][k]}")
    m = d["_meta"]
    print(f"\n_מקור: {m['source']} ({m['url']}), עודכן במקור {m['last_reviewed']}. {m['note']}_")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("law", nargs="?"); ap.add_argument("section", nargs="?")
    ap.add_argument("--search", nargs="+"); ap.add_argument("--law", dest="law_filter")
    ap.add_argument("--top", type=int, default=10); ap.add_argument("--max", type=int, default=6000)
    ap.add_argument("--list", action="store_true"); ap.add_argument("--treaty")
    a = ap.parse_args()
    if a.list:
        for k in all_keys():
            m = load(k)["_meta"]
            print(f"- `{k}` — {m['title']}: {m['sections']} סעיפים; נוסח: {m.get('source_revision') or '?'}; נבנה {m['built']}")
        return
    if a.treaty:
        treaty(a.treaty); return
    if a.search:
        search(a.search, a.law_filter, a.top); return
    if a.law and a.section:
        show(a.law, a.section, a.max); return
    ap.print_help()


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:   # פלט שנחתך ב-| head
        sys.stderr.close()
