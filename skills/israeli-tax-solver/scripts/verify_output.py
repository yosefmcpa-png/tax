#!/usr/bin/env python3
"""
תעודת אימות — בדיקה אוטומטית של טיוטת תוצר לפני מסירה ללקוח.

  python verify_output.py draft.md                 # דוח אימות למסך; exit 1 אם יש דגל אדום
  python verify_output.py draft.md --certificate   # מוסיף לסוף הקובץ "נספח אימות" (רק אם אין דגלים אדומים)
  python verify_output.py draft.md --year 2025     # שנת המס של הטיוטה (ברירת מחדל: מהכותרת "שנת המס YYYY", אחרת tax_data)

בודק (אחרי נרמול: ״→", ׳→', "49ב (1)"→"49ב(1)", "49ב'(1)"→"49ב(1)", "שלוש שנים"→"3 שנים", "מסוף"→"מתום"):
 1. ציטוטי חקיקה — כל "סעיף X(...)" / "X(...)" / "תקנה X(...) לתקנות ..." נבדק מול הנוסח בספרייה:
    הסעיף קיים (❌ אדום אם לא), כל מסלול סעיפי-המשנה קיים בהיררכיה (lookup.subsection; ❌ אדום אם לא),
    והסעיף אינו "(נמחק)/(בוטל)" (❌ אדום "סעיף מבוטל"). חוק/תקנות שאינם בספרייה — ⚪ "לא נבדק" (לא מאושר).
 2. פסיקה (ע"א/ע"מ/עמ"ה/בר"מ/ו"ע/ת"א …) וחוזרים/הוראות ביצוע/החלטות מיסוי — אין מאגר לאימות:
    כל אחד מסומן 🟡 ונרשם בשמו בנספח; מה שמופיע ב-known_authorities.json (מתוך references/authorities.md) מסומן
    "מופיע במאגר המקורות של הסקיל".
 3. פרמטרים לפי השנה בהקשר: מע"מ, מס חברות, נקודת זיכוי, סף מס יסף, גבולות מדרגות, תקרות פטור (שכירות, מענק
    פרישה) ומועדי השגה/ערעור — מתוך tax_data.json והנוסח בספרייה. ערך של שנה אחרת / ערך שגוי = 🔴.
 4. טענות שגויות ידועות (lint_rules.json).
 5. סימוני "לאמת" שנותרו — נספרים ומדווחים.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
from lookup import subsection  # noqa: E402

try:
    from lookup import _next_marker  # noqa: E402
except ImportError:  # pragma: no cover
    _HEB = "אבגדהוזחטיכלמנסעפצקרשת"

    def _next_marker(m: str) -> str | None:
        if m.isdigit():
            return str(int(m) + 1)
        return _HEB[_HEB.index(m[0]) + 1] if m and m[0] in _HEB and _HEB.index(m[0]) + 1 < len(_HEB) else None

_LAW_FILES = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "sources" / "laws").glob("*.json"))}
LAWS = {k: v["sections"] for k, v in _LAW_FILES.items()}
LAW_META = {k: v["_meta"] for k, v in _LAW_FILES.items()}
_LINT = json.loads((SCRIPTS / "lint_rules.json").read_text(encoding="utf-8"))
RULES = _LINT["patterns"]
DATA = json.loads((SCRIPTS / "tax_data.json").read_text(encoding="utf-8"))
_KA_PATH = SCRIPTS / "known_authorities.json"
KNOWN_AUTH = json.loads(_KA_PATH.read_text(encoding="utf-8")) if _KA_PATH.exists() else {"items": []}

VAT = r"(?:מע\"מ|מע'מ|מס ערך מוסף)"
NUM = r"(\d{1,3}(?:,\d{3})+|\d+)"
YEAR_RE = re.compile(r"(?<![\d,./])(19[6-9]\d|20[0-4]\d)(?![\d,])")
YEAR_RANGE_RE = re.compile(r"(?<![\d,])(20[0-4]\d)\s*[–\-]\s*(20[0-4]\d)(?![\d,])")
DEFAULT_YEAR = int(DATA["_meta"]["tax_year"])
PERIOD_SPLIT = re.compile(r"(?<!\d)\.(?!\d)|\n|;|\. ")


# ───────────────────────────── נרמול ─────────────────────────────
_NUM_WORDS = [  # (מילה, ספרות) — הארוכים קודם
    ("ארבעים וחמישה", "45"), ("ארבעים וחמש", "45"), ("תשעים", "90"), ("שישים", "60"), ("ששים", "60"),
    ("שלושים", "30"), ("ארבעים", "40"), ("עשרים", "20"), ("חמישה עשר", "15"), ("ארבעה עשר", "14"),
    ("שבע", "7"), ("שש", "6"), ("חמש", "5"), ("ארבע", "4"), ("שלוש", "3"), ("שתי", "2"),
]
_UNIT = r"(?=\s+(?:שנים|שנות|ימים|יום|חודשים|ימי)\b)"


def normalize(text: str) -> str:
    t = text.replace("״", '"').replace("׳", "'").replace("־", "-")
    t = t.replace("”", '"').replace("“", '"').replace("’", "'")
    # "סעיף 49ב (1)" → "סעיף 49ב(1)";  "49ב'(1)" → "49ב(1)"
    t = re.sub(r"(\d{1,3}[א-ת]{0,3}\d?)'(?=\(|[\s,.;:]|$)", r"\1", t)
    t = re.sub(r"((?:סעיף|סעיפים|ס'|תקנה|תקנות)\s+\d{1,3}[א-ת]{0,3}\d?)\s+(?=\([א-ת0-9]{1,4}\))", r"\1", t)
    t = re.sub(r"(?<![\d,])(\d{1,3}[א-ת]{1,3}\d?)\s+(?=\([א-ת0-9]{1,4}\))", r"\1", t)
    for w, d in _NUM_WORDS:
        t = re.sub(r"(?<![א-ת])" + w + _UNIT, d, t)
    t = re.sub(r"שנתיים(?=\s+מ)", "2 שנים", t)
    t = re.sub(r"(?<![א-ת])מסוף(?=\s)", "מתום", t)
    return t


def line_of(text: str, pos: int) -> int:
    return text[:pos].count("\n") + 1


# ───────────────────────────── ציטוטי חקיקה ─────────────────────────────
# רמזים מעוגנים: מיד אחרי הציטוט ("לפקודה", "לחוק מע"מ" …). הסדר חשוב (ספציפי קודם).
ANCHORED = [
    (r"[לב]פקודה|[לב]פקודת מס הכנסה", "ordinance"),
    (r"[לב]חוק מיסוי מקרקעין|[לב]חוק המיסוי|[לב]חוק השבח|[לב]חוק מס שבח", "realestate"),
    (r"[לב]חוק מע\"מ|[לב]חוק מס ערך מוסף", "vat"),
    (r"[לב]חוק (?:ה)?ביטוח (?:ה)?לאומי|[לב]חוק (?:ה)?ב\"ל", "ni"),
    (r"[לב]חוק ביטוח בריאות(?: ממלכתי)?", "health_insurance"),
    (r"[לב]חוק (?:ה)?פיקוח על (?:שירותים פיננסיים )?\(?קופות (?:ה)?גמל|[לב]חוק קופות (?:ה)?גמל", "provident_funds_law"),
    (r"[לב]חוק החברות", "companies_law"),
    (r"[לב]חוק התכנון והבני(?:י)?ה", "planning_law"),
    (r"[לב]חוק הפרשנות", "interpretation_law"),
    (r"[לב]חוק ההתיישנות", "limitation_law"),
    (r"[לב]חוק אזור סחר ח(?:ו)?פשי", "eilat_law"),
    (r"[לב]חוק (?:ל)?עידוד תעשי(?:י)?ה עתירת ידע|[לב]חוק המלאכים|[לב]חוק האנג'לים", "angels_law"),
    (r"[לב]חוק (?:ה)?(?:ל)?עידוד(?: השקעות הון)?|[לב]חוק לעידוד השקעות", "encouragement"),
    (r"[לב]חוק (?:ה)?תיאומים|[לב]חוק מס הכנסה \(תיאומים", "inflation_adjustments"),
    (r"[לב]חוק (?:ה)?פטור|[לב]חוק מס הכנסה \(פטור ממס על הכנסה מהשכרת", "rent_exemption"),
]
# רמזים רופפים — עד 25 תווים מהציטוט (קדימה או אחורה)
LOOSE = [(p.replace("[לב]", "(?:ל|ב|)"), k) for p, k in ANCHORED] + [
    (r"מיסוי מקרקעין|מס שבח", "realestate"),
    (VAT, "vat"),
    (r"ב\"ל|ביטוח לאומי", "ni"),
    (r"שכירות למגורים\)", "rent_exemption"),
]
REG_HINTS = [
    (r"סדרי הדין בערעור|מס ערך מוסף ומס קני(?:י)?ה|מע\"מ ומס קני(?:י)?ה", "vat_appeal_regs"),
    (r"ערעורים בעני(?:י)?ני מס הכנסה|\(ערעורים", "it_appeal_regs"),
    (r"שווי (?:ה)?שימוש ברכב\)\s*\(הוראת שעה", "car_benefit_temp_regs"),
    (r"שווי (?:ה)?שימוש ברכב", "car_benefit_regs"),
    (r"ניכוי הוצאות רכב", "car_expenses_regs"),
    (r"ניכוי הוצאות מסוי?ימות", "expenses_regs"),
    (r"\(פחת\)|פחת", "depreciation_regs"),
    (r"פטור מהגשת", "filing_exemption_regs"),
    (r"שיעור ריבית|לענין סעיף 3\(י\)|לעניין סעיף 3\(י\)", "interest_3i_regs"),
    (r"ניכוי ממשכורת|משכר עבודה", "payroll_wht_regs"),
    (r"ניכוי מתשלומים בעד שירותים|בעד שירותים או נכסים", "services_wht_regs"),
    (r"ניכוי מריבית|מדיבידנד ומרווחים", "interest_dividend_wht_regs"),
    (r"ניכוי מתשלומים לתושב חוץ|לתושב חוץ\)", "foreign_resident_wht_regs"),
    (r"במכירת נייר ערך|ניכוי מתמורה", "securities_wht_regs"),
    (r"קופות גמל", "provident_rules_regs"),
    (r"מס רכישה", "purchase_tax_regs"),
    (r"שלא כדין|קרן שלא אושרה", "unlawful_payments_regs"),
    (r"^\s*(?:מס ערך מוסף|מע\"מ)(?!\s*ומס קני)", "vat_regs"),
]
UNKNOWN_LAW = re.compile(r"^[\s,)]*([לב](?:חוק|תקנות|צו|אמנ|פקוד)[^\s,.;:)]*(?:[\s-]+[^\s,.;:)]+){0,3})")

SEC_RE = re.compile(r"(?<![א-ת])[הבלמוכש]{0,2}(?:סעיף|סעיפים|ס')\s*(\d{1,3}[א-ת]{0,3}\d?)((?:\([א-ת0-9]{1,4}\))*)")
REG_RE = re.compile(r"(?<![א-ת])[הבלמוכש]{0,2}(?:תקנה|תקנות|תק')\s*(\d{1,3}[א-ת]{0,2}\d?)((?:\([א-ת0-9]{1,4}\))*)")
BARE_RE = re.compile(r"(?<![\d.,/א-ת'\"])(\d{1,3}[א-ת]{0,3}\d?)((?:\([א-ת0-9]{1,4}\)){1,4})")
DELETED_WORDS = {"נמחק", "נמחקה", "נמחקו", "בוטל", "בוטלה", "בוטלו"}


def base(k: str) -> str:
    return k.split("(")[0].split("#")[0]


def is_deleted(t: str) -> bool:
    rest = re.sub(r"^(?:\s*\([^()]{1,6}\))*", "", t.strip())
    return re.sub(r"[()\s.;,]", "", rest) in DELETED_WORDS


def _subsection_any(text: str, path: list[str], start: int = 0, end: int | None = None, depth: int = 0) -> str:
    """כמו lookup.subsection, אבל בודק כל מופע של הסימון בכל רמה (backtracking) — למקרה שהמופע הראשון
    הוא פריט בתוך הגדרה (למשל "(2)" ברשימת ההגדרות של 3(ט1)(1)). עדיין היררכי: כל סימון נחפש בתוך טווח קודמו."""
    end = len(text) if end is None else end
    if depth == len(path):
        return text[start:end].strip()
    m = path[depth]
    pat = re.compile(r"(?m)^[ \t]*(?:\([^()]+\))*\(" + re.escape(m) + r"\)")
    for hit in pat.finditer(text, start, end):
        e = end
        if depth == 0 and text[hit.start()] == "(":
            stop = re.compile(r"(?m)^\((?!" + re.escape(m) + r"\))").search(text, hit.end(), end)
        else:
            nxt = _next_marker(m)
            stop = re.compile(r"(?m)^[ \t]*\(" + re.escape(nxt) + r"\)").search(text, hit.end(), end) if nxt else None
        if stop:
            e = stop.start()
        got = _subsection_any(text, path, hit.start(), e, depth + 1)
        if got:
            return got
    return ""


def resolve(law: str, num: str, path: list[str]) -> str:
    """'ok' | 'missing' | 'nosub' | 'deleted' — הסעיף ומסלול סעיפי-המשנה המלא בנוסח."""
    secs = LAWS.get(law, {})
    keys = [k for k in secs if base(k) == num]
    if not keys:
        return "missing"
    texts = []
    for k in keys:
        kp = re.findall(r"\(([^()]+)\)", k.split("#")[0])
        if kp != path[:len(kp)]:
            continue
        rem = path[len(kp):]
        txt = secs[k]["text"]
        if not rem:
            texts.append(txt)
            continue
        p2 = ([kp[-1]] if kp else []) + rem
        sub = subsection(txt, p2) or _subsection_any(txt, p2)
        if sub:
            texts.append(sub)
    if not texts:
        return "nosub"
    if all(is_deleted(t) for t in texts if t.strip()) and any(t.strip() for t in texts):
        return "deleted"
    return "ok"


def _anchored_law(ctx: str, table) -> tuple[str | None, str | None]:
    """(law, unknown_name): law — אם מיד אחרי הציטוט שם חוק מוכר; unknown_name — אם שם חוק/תקנות שאינם בספרייה."""
    m = UNKNOWN_LAW.match(ctx)
    if not m:
        return None, None
    s = ctx[m.start(1):]
    if s.startswith(("לתקנות", "בתקנות")):
        name = s[len("לתקנות"):]
        for pat, law in REG_HINTS:
            if re.search(pat, name[:70]):
                return law, None
        return None, m.group(1)
    for pat, law in table:
        if re.match(pat, s):
            return law, None
    if re.match(r"[לב]חוק(?=[\s,.;:)]|$)", s):  # "לחוק" סתמי — אין רמז
        return None, None
    return None, m.group(1)


def _loose_law(ctx: str, from_end: bool) -> str | None:
    best = None
    for pat, law in LOOSE:
        for m in re.finditer(pat, ctx):
            pos = (len(ctx) - m.end()) if from_end else m.start()
            if best is None or pos < best[0]:
                best = (pos, law)
    return best[1] if best and best[0] <= 25 else None


def _para_law(text: str, start: int) -> str | None:
    """החוק האחרון שהוזכר במפורש באותה שורה/פסקה לפני הציטוט (למשל "חוק לעידוד תעשייה עתירת ידע … (2(ד))")."""
    ls = text.rfind("\n", 0, start) + 1
    back = text[ls:start]
    best = None
    for pat, law in LOOSE:
        for m in re.finditer(pat, back):
            cand = (m.start(), m.end() - m.start(), law)
            if best is None or cand[:2] > best[:2]:
                best = cand
    return best[2] if best else None


def _doc_law(text: str) -> str | None:
    cnt: dict[str, int] = {}
    for m in re.finditer(r"(?:סעיף|סעיפים|ס')\s*\d{1,3}[א-ת]{0,3}\d?(?:\([^)]{1,4}\))*\s*", text):
        law, _ = _anchored_law(text[m.end():m.end() + 60], ANCHORED)
        if law and not law.endswith("_regs"):
            cnt[law] = cnt.get(law, 0) + 1
    return max(cnt, key=cnt.get) if cnt else None


def _reg_law_back(text: str, start: int) -> str | None:
    ls = text.rfind("\n", 0, start) + 1
    back = text[max(ls, start - 400): start]
    m = None
    for m in re.finditer(r"תקנות\s+([^\n]{0,80})", back):
        pass
    if m:
        for pat, law in REG_HINTS:
            if re.search(pat, m.group(1)[:70]):
                return law
    return None


def check_citations(text: str, occ: list | None = None) -> list[dict]:
    """occ — אם ניתנה רשימה, נוסף אליה כל מופע (כולל כפילויות) של ציטוט שנמצא תקין: pos/end/laws/num/path/cite
    (משמש את בדיקת הטענות המספריות)."""
    out, seen, spans = [], {}, []
    dlaw = _doc_law(text)
    matches = [(m, "sec") for m in SEC_RE.finditer(text)] + [(m, "reg") for m in REG_RE.finditer(text)]
    for m, _ in matches:
        spans.append((m.start(), m.end()))
    for m in BARE_RE.finditer(text):
        if any(a <= m.start() < b for a, b in spans):
            continue
        if re.search(r"(?:תקנה|תקנות|תק')\s*$", text[max(0, m.start() - 8):m.start()]):
            continue
        matches.append((m, "bare"))
    matches.sort(key=lambda x: x[0].start())
    for m, kind in matches:
        num, subs = m.group(1), m.group(2) or ""
        path = re.findall(r"\(([^)]+)\)", subs)
        after = text[m.end(): m.end() + 80]
        before = text[max(0, m.start() - 40): m.start()]
        a_clause = re.split(r"[,;\n|)]", after, maxsplit=1)[0]
        b_clause = re.split(r"[,;\n|(]", before)[-1]
        law, unknown = _anchored_law(after, ANCHORED)
        explicit = law is not None
        if kind == "reg":
            if not law and not unknown:  # רשימה: "תקנות 3(1) ו-4(1) לתקנות X"
                fm = re.match(r"[^;\n]{0,40}?[לב]תקנות\s+([^;\n]{0,150})", after)
                if fm:
                    law = next((lw for pat, lw in REG_HINTS if re.search(pat, fm.group(1)[:150])), None)
                    unknown = None if law else "לתקנות " + " ".join(fm.group(1).split()[:3])
            if not law and not unknown:
                law = _reg_law_back(text, m.start())
                explicit = law is not None
            if law and not law.endswith("_regs"):
                law, unknown = None, unknown or "?"
        elif law and law.endswith("_regs") and kind == "bare":
            pass
        loose = None
        if not law and not unknown and kind != "reg":
            loose = _loose_law(a_clause, False) or _loose_law(b_clause, True)
        cite = f"{'תקנה ' if kind == 'reg' else ''}{num}{subs}"
        key = (cite, law, unknown)
        if key in seen:
            if occ is not None and seen[key] is not None:
                occ.append({**seen[key], "pos": m.start(), "end": m.end()})
            continue
        seen[key] = None
        line = line_of(text, m.start())
        if unknown or (kind == "reg" and not law):
            out.append({"cite": cite, "law": unknown or "תקנות לא מזוהות", "line": line, "red": False, "checked": False,
                        "status": "⚪ חוק/תקנות שאינם בספריית הנוסחים — לא נבדק"})
            continue
        defaults = ["ordinance", "realestate", "vat", "ni"]
        if law:
            candidates = [law]
        else:
            pre = [x for x in (loose, _para_law(text, m.start()), dlaw) if x]
            candidates = list(dict.fromkeys(pre + defaults))
        res = [(c, resolve(c, num, path)) for c in candidates]
        ok = [c for c, r in res if r == "ok"]
        if ok:
            note = f" (ללא ציון חוק — קיים ב-{', '.join(ok)}; ציין חוק)" if not law and len(ok) > 1 else ""
            out.append({"cite": cite, "law": ok[0], "line": line, "red": False, "checked": True, "status": "✅" + note})
            seen[key] = {"laws": ok, "num": num, "path": path, "cite": cite}
            if occ is not None:
                occ.append({**seen[key], "pos": m.start(), "end": m.end()})
            continue
        existing = [(c, r) for c, r in res if r != "missing"]
        if kind == "bare" and not explicit and not existing:
            continue  # מספר רגיל, לא ציטוט
        prio = {"deleted": 0, "nosub": 1}
        existing.sort(key=lambda x: prio[x[1]] if x[1] == "deleted" and re.search(r"נמחק|בוטל|מבוטל", text[m.end(): m.end() + 30]) else 2)
        c, r = existing[0] if existing else (candidates[0], "missing")
        if r == "deleted" and re.search(r"נמחק|בוטל|מבוטל", text[m.end(): m.end() + 30]):
            out.append({"cite": cite, "law": c, "line": line, "red": False, "checked": True, "status": "✅ (מצוין בטקסט כמבוטל)"})
            continue
        if r == "deleted":
            st, red = "❌ סעיף מבוטל — בנוסח: (נמחק)/(בוטל)", True
        elif r == "nosub":
            st, red = f"❌ סעיף-קטן {subs} לא קיים בסעיף {num} (נבדק מסלול מלא)", True
            if kind == "bare" and not explicit:
                st, red = f"⚠️ סעיף-קטן {subs} לא נמצא ב-{num} — ציין חוק ובדוק", False
        else:
            st, red = f"❌ לא קיים {'בתקנות' if kind == 'reg' else 'בחוק'} ({c})", True
        out.append({"cite": cite, "law": c if (law or existing) else "?", "line": line, "red": red, "checked": True, "status": st})
    return out


# ───────────────────────────── פסיקה וחוזרים ─────────────────────────────
CASE_ABBR = r"ע\"א|ע\"מ|עמ\"ה|בר\"מ|בר\"ם|ו\"ע|ת\"א|רע\"א|דנ\"א|ד\"נ|בג\"ץ|עת\"מ|ע\"ש|ע\"ע|ע\"פ|ה\"פ|ת\"צ|עמ\"נ"
CASE_PREFIX = r"(?<![א-ת\"])([בולשכה]{0,2})(" + CASE_ABBR + ")"
CASE_RE = re.compile(CASE_PREFIX + r"\s*(?:\([^)]{1,15}\)\s*)?(\d{1,6}(?:[-/]\d{1,2})?[-/]\d{2,4})")
CIRC_RE = re.compile(r"(?<![א-ת])(?:[ובלשמכה]{0,2})(חוזר|הוראת ביצוע|החלטת מיסוי)((?:\s+(?:מס הכנסה|מיסוי מקרקעין|מע\"מ|מס ערך מוסף|רשות המסים|מקצועי|מראש|בהסכם|שלא בהסכם|מס'|מספר|מס\.|מ\"ה))*)\s*(\d{1,5}/\d{2,4})")


def _circ_family(t: str) -> str:
    if "מיסוי מקרקעין" in t:
        return "realestate"
    if re.search(VAT, t):
        return "vat"
    if "מס הכנסה" in t or "מ\"ה" in t:
        return "income_tax"
    return ""


def _known(kind: str, family: str, number: str) -> dict | None:
    for it in KNOWN_AUTH.get("items", []):
        if it["kind"] == kind and it["number"] == number and (not family or not it.get("family") or it["family"] == family):
            return it
    return None


def check_authorities(text: str) -> list[dict]:
    out, seen = [], set()
    for m in CASE_RE.finditer(text):
        if m.group(1) and m.group(2) == 'ע"מ':
            continue  # "מע"מ", "בע"מ"
        ident = f"{m.group(2)} {m.group(3)}"
        if ident in seen:
            continue
        seen.add(ident)
        k = _known("case", "", m.group(3))
        tail = re.split(r"[\n,.;:()]|\s(?:וכן|ובחוזר|וחוזר|ו?ב?" + r"(?:" + CASE_ABBR + r"))", text[m.end(): m.end() + 45])[0]
        out.append({"kind": "case", "id": ident, "name": (ident + tail).strip(), "line": line_of(text, m.start()),
                    "known": k})
    for m in CIRC_RE.finditer(text):
        kind = {"חוזר": "circular", "הוראת ביצוע": "directive", "החלטת מיסוי": "ruling"}[m.group(1)]
        fam = _circ_family(m.group(2) or "")
        ident = f"{m.group(1)}{m.group(2) or ''} {m.group(3)}".strip()
        if ident in seen:
            continue
        seen.add(ident)
        k = _known(kind, fam, m.group(3))
        out.append({"kind": kind, "id": ident, "name": ident, "line": line_of(text, m.start()), "known": k})
    for a in out:
        a["red"] = False
        if a["known"]:
            a["status"] = f"🟡 מופיע במאגר המקורות של הסקיל (authorities.md, סטטוס {a['known'].get('status', '?')}) — התוכן לא אומת אוטומטית"
        else:
            a["status"] = "🟡 לא ניתן לאמת — לאמת מול נבו/רשות המסים (אינו במאגר המקורות של הסקיל)"
    return out


# ───────────────────────────── פרמטרים לפי שנה ─────────────────────────────
def _num(s: str) -> float:
    return float(s.replace(",", ""))


def _get(path: str):
    x = DATA
    for p in path.split("."):
        x = x[p]
    return x


def _year_table() -> dict[int, dict]:
    it = DATA["income_tax"]
    cur = {"brackets": [(b["up_to"], b["rate"]) for b in it["brackets_annual"]], "credit_point": it["credit_point_annual"],
           "surtax": it["surtax"]["threshold_annual"], "vat": DATA["vat"]["rate"]}
    tbl = {DEFAULT_YEAR: cur}
    for y, h in it.get("history", {}).items():
        if not y.isdigit():
            continue
        tbl[int(y)] = {"brackets": [(b["up_to"], b["rate"]) for b in h.get("brackets_annual", [])],
                       "credit_point": h.get("credit_point_annual"), "surtax": h.get("surtax_threshold"), "vat": h.get("vat")}
    return tbl


YEARS = _year_table()


def _vat_for(y: int) -> float | None:
    if y in YEARS and YEARS[y].get("vat") is not None:
        return YEARS[y]["vat"]
    if y >= int(DATA["vat"]["rate_effective_from"][:4]):
        return DATA["vat"]["rate"]
    return None


def _corp_for(y: int) -> float | None:
    p = _LINT["params"]
    if str(y) in p["corporate_tax_history"]:
        return p["corporate_tax_history"][str(y)]
    if y >= p["corporate_tax_current_from"]:
        return DATA["corporate"]["corporate_tax_rate"]
    return None


def _annotated(law: str, section: str) -> dict[int, float]:
    """ערכים לפי שנה מתוך ההערה בנוסח: ((נקוב לשנת …; בשנת 2023, 13,310 ש"ח; בשנים 2024–2027, 13,750 ש"ח))."""
    sec = LAWS.get(law, {}).get(section)
    if not sec:
        return {}
    m = re.search(r"\(\((?:נקוב|מתואם)[^)]*\)\)", sec["text"])
    if not m:
        return {}
    note = normalize(m.group(0))
    vals: dict[int, float] = {}
    for a, b, v in re.findall(r"בשנים (\d{4})\s*[–-]\s*(\d{4}),\s*([\d,]+)", note):
        for y in range(int(a), int(b) + 1):
            vals[y] = _num(v)
    for y, v in re.findall(r"בשנת (\d{4}),\s*([\d,]+)", note):
        vals[int(y)] = _num(v)
    return vals


ANNOTATED = []
for _a in _LINT["params"]["annotated"]:
    _vals = _annotated(_a["law"], _a["section"])
    try:
        _cur = float(_get(_a["data_path"]))
        _vals.setdefault(DEFAULT_YEAR, _cur)
    except (KeyError, TypeError, ValueError):
        pass
    if _vals:
        ANNOTATED.append({**_a, "values": _vals})


def _deadline_rules() -> list[dict]:
    words = dict((w, int(d)) for w, d in _NUM_WORDS)
    rules = []
    for d in _LINT["deadlines"]:
        days = d.get("days")
        if days is None:
            days = DATA["procedures"].get(d.get("data_key", ""))
        sec = LAWS.get(d["law"], {}).get(d["section"])
        if not sec or days is None:
            continue
        txt = subsection(sec["text"], d["path"]) if d["path"] else sec["text"]
        ph = d["phrase"]
        n = int(ph.split()[0]) if ph.split()[0].isdigit() else words.get(ph.split()[0])
        if ph not in txt or n != days:
            print(f"[verify_output] אזהרה: כלל מועד {d['source']} לא אומת מול הנוסח — הושבת", file=sys.stderr)
            continue
        rules.append({**d, "days": days})
    return rules


DEADLINES = _deadline_rules()
DOM_NAME = {"income_tax": "מס הכנסה", "vat": 'מע"מ', "realestate": "מיסוי מקרקעין"}


def sentence_years(s: str) -> set[int]:
    ys = {int(y) for y in YEAR_RE.findall(s)}
    for a, b in YEAR_RANGE_RE.findall(s):
        ys |= set(range(int(a), int(b) + 1))
    return ys


def doc_year(text: str) -> int:
    m = re.search(r"(?:שנת|לשנת|בשנת)\s+(?:ה)?מס\s+(20\d\d)", text)
    if m:
        return int(m.group(1))
    head = "\n".join(text.splitlines()[:3])
    ys = YEAR_RE.findall(head)
    return int(ys[0]) if ys else DEFAULT_YEAR


def _is_transition(s: str, pos: int) -> bool:
    """הערך הוא 'מ-X' (לפני השינוי) או 'במקום X'."""
    pre = s[max(0, pos - 8):pos]
    return bool(re.search(r"(?:(?<![^\s(])מ[-־]?\s?|במקום\s|לעומת\s)$", pre))


def _sentences(text: str):
    pos = 0
    for part in re.split(r"(\n|;|(?<!\d)\.(?!\d))", text):
        if part and part not in ("\n", ";", "."):
            yield pos, part
        pos += len(part)


def _fmt(v: float) -> str:
    return f"{v:,.0f}" if v >= 100 else (f"{v * 100:g}%" if v < 1 else f"{v:g}")


def check_params(text: str, year: int | None = None) -> tuple[list[dict], int]:
    dy = year or doc_year(text)
    hits, checked = [], 0

    def add(off, s, m_start, match, msg, src):
        hits.append({"line": line_of(text, off + m_start), "match": match[:60], "message": msg, "source": src, "red": True})

    for off, s in _sentences(text):
        ys = sentence_years(s) or {dy}
        yl = "/".join(str(y) for y in sorted(ys))
        # 1. מע"מ
        for m in re.finditer(VAT + r"[^\d\n%]{0,22}?(\d{1,2}(?:\.\d+)?)%|(\d{1,2}(?:\.\d+)?)%[^\d\n%]{0,10}" + VAT, s):
            v = float(m.group(1) or m.group(2)) / 100
            if not 0.10 <= v <= 0.25 or _is_transition(s, m.start(1) if m.group(1) else m.start(2)):
                continue
            exp = {y: _vat_for(y) for y in ys if _vat_for(y) is not None}
            if not exp:
                continue
            checked += 1
            if not any(abs(v - e) < 1e-9 for e in exp.values()):
                add(off, s, m.start(), m.group(0), f"שיעור מע\"מ בשנת {yl}: {', '.join(_fmt(e) for e in set(exp.values()))} (לא {_fmt(v)})",
                    f"tax_data.json vat.rate (מ-{DATA['vat']['rate_effective_from']}); history")
        # 2. מס חברות
        for m in re.finditer(r"מס (?:ה)?חברות(?![^\d\n%]{0,25}?(?:מופחת|מועדף|מוטב|טכנולוגי|אזור|פיתוח|משולב|אפקטיבי|\+))[^\d\n%]{0,15}?(\d{1,2}(?:\.\d+)?)%", s):
            v = float(m.group(1)) / 100
            if not 0.20 <= v <= 0.40 or _is_transition(s, m.start(1)):
                continue
            exp = {y: _corp_for(y) for y in ys if _corp_for(y) is not None}
            if not exp:
                continue
            checked += 1
            if not any(abs(v - e) < 1e-9 for e in exp.values()):
                add(off, s, m.start(), m.group(0), f"מס חברות בשנת {yl}: {', '.join(_fmt(e) for e in set(exp.values()))} (לא {_fmt(v)})",
                    "פקודה 126(א); tax_data.json corporate_tax_rate")
        # 3. נקודת זיכוי
        for m in re.finditer(r"נקוד(?:ת|ות) (?:ה)?זיכוי(?:[^\d\n]|(?<!\d)20[0-4]\d(?!\d)){0,25}?" + NUM + r"\s*₪", s):
            v = _num(m.group(1))
            if _is_transition(s, m.start(1)):
                continue
            ok_vals = {round(YEARS[y]["credit_point"] / k) for y in ys if y in YEARS and YEARS[y].get("credit_point") for k in (1, 12)}
            if not ok_vals:
                continue
            checked += 1
            other = {y for y, d in YEARS.items() if d.get("credit_point") and v in (d["credit_point"], round(d["credit_point"] / 12))}
            if v not in ok_vals and other:
                add(off, s, m.start(), m.group(0), f"ערך נקודת זיכוי של {'/'.join(map(str, sorted(other)))} — בשנת {yl}: "
                    f"{'/'.join(f'{x:,}' for x in sorted(ok_vals, reverse=True))} ₪", "tax_data.json credit_point_annual (33א)")
        # 3א. תוספת מס על רווחים כלואים (81ב) — 2% (מ-2025)
        for m in re.finditer(r"תוספת (?:ה)?מס על רווחים (?:שלא חולקו|כלואים|עודפים)[^\d\n%]{0,20}?(\d{1,2}(?:\.\d+)?)%", s):
            v = float(m.group(1)) / 100
            exp = DATA["corporate"]["retained_profits_tax"]["rate"]
            if dy < 2025 or max(ys) < 2025 or _is_transition(s, m.start(1)) or not 0.005 <= v <= 0.5:
                continue
            checked += 1
            if abs(v - exp) > 1e-9:
                add(off, s, m.start(), m.group(0), f"תוספת המס על רווחים שלא חולקו (81ב): {_fmt(exp)} (לא {_fmt(v)})",
                    "סעיף 81ב לפקודה; tax_data.json corporate.retained_profits_tax.rate")
        # 3ב. תקרת מחזור עוסק פטור — ערך שנת הנתונים בלבד
        for m in re.finditer(r"עוסק פטור[^\n]{0,50}?(?<![\d,])(\d{2,3},\d{3})(?![\d,])\s*₪", s):
            v = _num(m.group(1)); exp = DATA["vat"]["exempt_dealer_ceiling_annual"]
            if ys != {DATA["_meta"]["tax_year"]} or _is_transition(s, m.start(1)) or v < 50_000 or v > 400_000:
                continue
            checked += 1
            if abs(v - exp) > 0.5:
                add(off, s, m.start(), m.group(0), f"תקרת המחזור של עוסק פטור בשנת {DATA['_meta']['tax_year']}: {exp:,.0f} ₪ (לא {v:,.0f})",
                    "סעיף 1 לחוק מע\"מ (\"עוסק פטור\"); tax_data.json vat.exempt_dealer_ceiling_annual")
        # 4. סף מס יסף
        for m in re.finditer(r"(?:מס\s+(?:ה)?יסף|מס נוסף|121ב)[^\n]{0,40}?(?<![\d,])(\d{3},\d{3})(?![\d,])", s):
            v = _num(m.group(1))
            if _is_transition(s, m.start(1)):
                continue
            ok_vals = {YEARS[y]["surtax"] for y in ys if y in YEARS and YEARS[y].get("surtax")}
            if not ok_vals:
                continue
            checked += 1
            other = {y for y, d in YEARS.items() if d.get("surtax") == v}
            if v not in ok_vals and other:
                add(off, s, m.start(), m.group(0), f"סף מס יסף של {'/'.join(map(str, sorted(other)))} — בשנת {yl}: "
                    f"{'/'.join(f'{x:,}' for x in sorted(ok_vals))} ₪", "פקודה 121ב(א); tax_data.json surtax")
        # 5. גבולות מדרגות
        for m in re.finditer(r"מדרג(?:ת|ות|ה)?\s*(?:ה-?|של\s)?(\d{1,2})%[^\d\n%]{0,20}?(עד|מעל|החל מ-?)\s*" + NUM + r"\s*₪?\s*(לחודש|לשנה|חודשי|שנתי)?", s):
            r, v, unit = float(m.group(1)) / 100, _num(m.group(3)), m.group(4) or ""
            if v < 1000:
                continue
            ok_vals, all_vals = set(), {}
            for y, d in YEARS.items():
                br = d.get("brackets") or []
                for i, (up, rate) in enumerate(br):
                    if abs(rate - r) > 1e-9:
                        continue
                    bound = up if m.group(2) == "עד" else (br[i - 1][0] if i else 0)
                    if not bound:
                        continue
                    cands = {bound, round(bound / 12)}
                    if "חודש" in unit:
                        cands = {round(bound / 12)}
                    elif "שנ" in unit:
                        cands = {bound}
                    for c in cands:
                        all_vals.setdefault(c, set()).add(y)
                    if y in ys:
                        ok_vals |= cands
            if not ok_vals:
                continue
            checked += 1
            if v not in ok_vals:
                other = all_vals.get(v)
                why = f"גבול מדרגה של {'/'.join(map(str, sorted(other)))}" if other else "גבול מדרגה שגוי"
                add(off, s, m.start(), m.group(0), f"{why} — מדרגת {m.group(1)}% {m.group(2)} {'/'.join(f'{x:,}' for x in sorted(ok_vals))} ₪ בשנת {yl}",
                    "פקודה 121; tax_data.json brackets_annual/history")
        # 6. תקרות פטור עם היסטוריה בנוסח
        for a in ANNOTATED:
            if not re.search(a["context"], s) or not re.search(r"תקר|פטור", s):
                continue
            for m in re.finditer(r"תקר(?:ה|ת|תה)(?P<mid>(?:[^\d\n]|(?<!\d)20[0-4]\d(?!\d)){0,35}?)(\d{1,3}(?:,\d{3})+|\d{4,6}(?=\s*₪))", s):
                v = _num(m.group(2))
                if v < 1000 or _is_transition(s, m.start(2)) or re.search(r"מתואמת|בניכוי|פחות|עודף|(?<![א-ת])כ-?\s*$|~\s*$", m.group("mid")):
                    continue
                exp = {a["values"][y] for y in ys if y in a["values"]}
                if not exp:
                    continue
                checked += 1
                okv = {e * k for e in exp for k in a["multiples"]}
                if v not in okv:
                    other = sorted(y for y, x in a["values"].items() if x == v)
                    why = (f"ערך של {other[0]}" + (f"–{other[-1]}" if other[-1] != other[0] else "")) if other else "ערך שגוי"
                    add(off, s, m.start(), m.group(0), f"{a['name']}: {why} — בשנת {yl}: {'/'.join(f'{x:,.0f}' for x in sorted(exp))} ₪",
                        a["source"])
        # 7. מועדי השגה/ערעור
        if re.search(VAT, s):
            dom = "vat"
        elif re.search(r"מיסוי מקרקעין|מס שבח|שבח|מס רכישה|ועדת ערר|מנהל מיסוי|לערור", s):
            dom = "realestate"
        elif re.search(r"מס הכנסה|פקיד השומה|פקודה|לפקודה|סעיף 150|שומ", s):
            dom = "income_tax"
        else:
            dom = None
        if dom:
            kw = re.compile(r"ערעור|לערער|(?<![בא-ת])(?<!ועדת )ערר|לערור|(?<![ב])השגה|להשיג")
            for m in re.finditer(r"(\d{1,3})\s*(?:יום|ימים)(?![א-ת])", s):
                prev = [k for k in kw.finditer(s, 0, m.start())]
                if not prev:
                    continue
                w = prev[-1].group(0)
                kind = "ערעור" if w in ("ערעור", "לערער") else "ערר" if w in ("ערר", "לערור") else "השגה"
                if dom != "realestate" and kind == "ערר":
                    kind = "ערעור"
                rule = next((d for d in DEADLINES if d["domain"] == dom and d["kind"] == kind), None)
                if not rule:
                    continue
                v = int(m.group(1))
                checked += 1
                ok = {rule["days"]}
                if rule.get("also_ok_if") and re.search(rule["also_ok_if"], s):
                    ok |= set(rule.get("also_ok_days", []))
                if v not in ok and not re.search(r"הארכ|ארכה|יאריך", s[prev[-1].start():m.end() + 20]):
                    add(off, s, prev[-1].start(), s[prev[-1].start():m.end()],
                        f"מועד {kind} ({DOM_NAME[dom]}): {rule['days']} יום, לא {v}",
                        rule["source"] + " (נבדק מול הנוסח)")
    return hits, checked


# ───────────────────────────── lint ─────────────────────────────
def sentence_at(text: str, pos: int) -> str:
    a = max(text.rfind("\n", 0, pos), text.rfind(";", 0, pos))
    for m in re.finditer(r"(?<!\d)\.(?!\d)", text[:pos]):
        a = max(a, m.start())
    ends = [i for i in (text.find("\n", pos), text.find(";", pos)) if i != -1]
    m = re.search(r"(?<!\d)\.(?!\d)", text[pos:])
    if m:
        ends.append(pos + m.start())
    return text[a + 1: min(ends) if ends else len(text)]


def context_years(text: str, pos: int) -> set[int]:
    """שנים במשפט + השנה האחרונה שהוזכרה לפני ההתאמה באותה שורה ("מדרגות 2024: …; 31% עד 269,280")."""
    ys = sentence_years(sentence_at(text, pos))
    prefix = text[text.rfind("\n", 0, pos) + 1: pos]
    last = list(YEAR_RE.finditer(prefix))
    if last:
        ys.add(int(last[-1].group(1)))
    return ys


def check_lint(text: str) -> list[dict]:
    hits = []
    for r in RULES:
        for m in re.finditer(r["regex"].replace("{VAT}", VAT), text):
            window = text[max(0, m.start() - 50): m.end() + 50]
            if r.get("unless") and re.search(r["unless"], window):
                continue  # ההקשר מציין שנה שבה הנתון נכון / שלילה
            if _is_transition(text, m.start()):
                continue
            if r.get("year_ok") and context_years(text, m.start()) & set(r["year_ok"]):
                continue
            hits.append({"line": line_of(text, m.start()), "match": m.group(0)[:60], "message": r["message"], "source": r["source"],
                         "red": r.get("severity", "error") == "error"})
    return hits


# ───────────────────────────── טענות מספריות מול נוסח הסעיף ─────────────────────────────
# לכל יחידה (משפט / פריט רשימה / שורת טבלה) שמצטטת סעיף תקין ומכילה אחוז, סכום ב-₪, או מספר ימים/חודשים/שנים —
# בודקים אם המספר מופיע בנוסח הסעיף שצוטט (קודם סעיף-המשנה הצר ביותר, אחר כך הסעיף כולו כולל מפתחות-משנה כמו 9(7א);
# הערות עריכה ((מתואם …; בשנת 2026, 5,654 ש"ח)) הן חלק מהנוסח ונספרות).
#   ✅ נמצא · 🟡 לא נמצא (לעולם לא אדום לבדו — ערך מחושב/מתואם לגיטימי) ·
#   🔴 רק כשהסעיף המצוטט קובע מספר אחר מאותו סוג באותה תבנית לשון, והערך הנכון מאושר ב-tax_data/lint_rules
#      ("claim_facts" + "deadlines"; כל עובדה נבדקת מול הנוסח בטעינה ומושבתת אם אינה מופיעה בו).
# מספרים שמדולגים (עובדות הלקוח / חישובים) — היוריסטיקות:
#   1. פסוקית חישוב: פסוקית (בין , ; | ( ) —) שיש בה "=", "×", "÷", "→" או "x"/"*" עם ספרה משני צדדי האופרטור
#      → כל המספרים בפסוקית מדולגים ("15% × 300,000 = 45,000").
#   2. סכום ₪ שבפסוקית שלפניו (עד 30 תווים) מילת עובדה: הכנסה/מחיר/שווי/רווח/תמורה/לקוח/מכר/רכש/שכר/מחזור/עלות/
#      יתרה/הפקדה/הלוואה/דיבידנד/בסך/חיסכון/נצברים … — אלא אם צמודה למספר מילת סף (תקרה/סף/עד/מעל/העולה על/פטור/
#      קנס/לכל) שהופכת אותו לטענה על החוק; או שהמשפט פותח דוגמה ("לדוגמה", "דוגמה", "נניח", "למשל", "בהנחה").
#   3. מספר מקורב: "כ-", "כ־", "~", "בערך", "כמעט" מיד לפניו (קירוב אינו ציטוט של הוראה).
#   4. תאריכים/שנים אינם מסוג נבדק; "X שנה" כש-X הוא שנה קלנדרית (19xx/20xx) מדולג.
#   5. ערך אפס ("0 ₪", "0%") — תוצאה/פטור, לא ציטוט מספר מהנוסח.
#   6. שינוי "מ-X ל-Y" — Y מדולג (ערך מחושב אחרי פעולה).
#   7. השוואת חלופות "45,000 ₪ במקום 82,000 ₪" — שני הסכומים מדולגים (תוצאות חישוב).
#   8. שורת טבלה עם סכומים (≥1,000) בשני תאים או יותר שאין בהם ציטוט — עמודות תוצאה/חיסכון; הסכומים בתאים אלה מדולגים.
_HN_UNITS = {"אחד": 1, "אחת": 1, "שניים": 2, "שנים": 2, "שתיים": 2, "שתים": 2, "שני": 2, "שתי": 2, "שלוש": 3, "שלושה": 3,
             "שלש": 3, "שלשה": 3, "ארבע": 4, "ארבעה": 4, "חמש": 5, "חמישה": 5, "חמשה": 5, "שש": 6, "שישה": 6, "ששה": 6,
             "שבע": 7, "שבעה": 7, "שמונה": 8, "תשע": 9, "תשעה": 9, "עשר": 10, "עשרה": 10}
_HN_TENS = {"עשרים": 20, "שלושים": 30, "שלשים": 30, "ארבעים": 40, "חמישים": 50, "שישים": 60, "ששים": 60, "שבעים": 70,
            "שמונים": 80, "תשעים": 90, "מאה": 100, "מאתיים": 200}
_HN_ALL = sorted(list(_HN_UNITS) + list(_HN_TENS) + ["מאות", "אלף", "אלפים", "אלפיים"], key=len, reverse=True)
_HN_TOK = "(?:" + "|".join(_HN_ALL) + ")"
_CL_UNITS = r"(?:ה?(?:יום|ימים|ימי|חודש|חודשים|חדשים|חדש|שנה|שנים|שנות)|אחוז|אחוזים|שקל|שקלים|ש\"ח|₪)"
_HN_SEQ = re.compile(r"(?<![א-ת])(?<!\d )(?<!\d)([מלבוכשה]{0,2}?)(" + _HN_TOK + r"(?:\s+ו?" + _HN_TOK + r")*)(?=\s+" + _CL_UNITS + r"(?![א-ת]))")


def _parse_heb_num(seq: str) -> int | None:
    total, cur, prev = 0, 0, None
    for tok in seq.split():
        if tok not in _HN_UNITS and tok not in _HN_TENS and tok not in ("מאות", "אלף", "אלפים", "אלפיים") and tok.startswith("ו"):
            tok = tok[1:]
        if tok in ("עשר", "עשרה") and prev is not None and 0 < cur < 10:
            cur += 10
        elif tok in _HN_UNITS or tok in _HN_TENS:
            cur += _HN_UNITS.get(tok) or _HN_TENS[tok]
        elif tok == "מאות":
            cur = (cur or 1) * 100
        elif tok in ("אלף", "אלפים"):
            total += (cur or 1) * 1000; cur = 0
        elif tok == "אלפיים":
            total += 2000; cur = 0
        else:
            return None
        prev = tok
    v = total + cur
    return v or None


def heb_numbers(s: str) -> str:
    """'שלושים יום'→'30 יום', 'משבעה ימים'→'מ-7 ימים', 'שנתיים'→'2 שנים', 'חצי שנה'→'6 חודשים', '15 אחוז'→'15%'."""
    def rep(m):
        v = _parse_heb_num(m.group(2))
        return m.group(0) if v is None else (m.group(1) + ("-" if m.group(1) else "") + str(v))
    t = _HN_SEQ.sub(rep, s)
    t = re.sub(r"(?<![א-ת])([מלבוכש]{0,2})שנתיים(?![א-ת])", lambda m: m.group(1) + ("-" if m.group(1) else "") + "2 שנים", t)
    t = re.sub(r"(?<![א-ת])([מלבוכש]{0,2})חודשיים(?![א-ת])", lambda m: m.group(1) + ("-" if m.group(1) else "") + "2 חודשים", t)
    t = re.sub(r"(?<![א-ת])([מלבוכש]{0,2})יומיים(?![א-ת])", lambda m: m.group(1) + ("-" if m.group(1) else "") + "2 ימים", t)
    t = re.sub(r"(?<![א-ת])([מלבוכש]{0,2})חצי שנה(?![א-ת])", lambda m: m.group(1) + ("-" if m.group(1) else "") + "6 חודשים", t)
    t = re.sub(r"(?<![א-ת])(שנה|חודש|יום) (?:אחת|אחד)(?![א-ת])", r"1 \1", t)
    t = re.sub(r"(?<![א-ת])((?:ב)?תוך|[בומ]?תום|לפחות|עד|כעבור|לאחר|אחרי) (שנה|חודש)(?![א-ת])", r"\1 1 \2", t)
    t = re.sub(r"(?<=\d)\s*אחוז(?:ים)?(?![א-ת])", "%", t)
    return t


_CL_NUM = r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
_CL_PCT = re.compile(r"(?<![\d.,])" + r"(\d{1,3}(?:\.\d+)?)\s*%")
_CL_DUR = re.compile(r"(?<![\d.,/])(\d{1,4})\s*-?\s*ה?(יום|ימים|ימי|חודש|חודשים|חדשים|חדש|שנה|שנים|שנות)(?![א-ת])")
_CL_CUR = r"(?:₪|ש\"ח|ש'ח|שקלים(?:\s+חדשים)?|שקל(?![א-ת])|NIS|ש\.ח)"
_CL_MULT = r"(?:\s*(מיליון|מליון|מיליארד|אלף|K))?"
_CL_MONEY = re.compile(r"(?<![\d.,])" + _CL_NUM + _CL_MULT + r"\s*" + _CL_CUR)
_CL_MONEY2 = re.compile(r"(?:₪|NIS)\s*" + _CL_NUM + _CL_MULT + r"(?![\d.,])")
_MULT = {"מיליון": 1e6, "מליון": 1e6, "מיליארד": 1e9, "אלף": 1e3, "K": 1e3}


def extract_numbers(s: str) -> list[dict]:
    """[{kind, value, raw, pos}] — kind: pct | money | d (ימים) | m (חודשים; שנים×12)."""
    out, taken = [], []
    for rx in (_CL_MONEY, _CL_MONEY2):
        for m in rx.finditer(s):
            v = _num(m.group(1)) * _MULT.get(m.group(2) or "", 1)
            out.append({"kind": "money", "value": v, "raw": m.group(0).strip(), "pos": m.start(1)})
            taken.append((m.start(), m.end()))
    for m in _CL_PCT.finditer(s):
        out.append({"kind": "pct", "value": float(m.group(1)), "raw": m.group(0), "pos": m.start(1)})
    for m in _CL_DUR.finditer(s):
        n, u = int(m.group(1)), m.group(2)
        if u.startswith("שנ") and 1900 <= n <= 2100:
            continue
        kind, v = ("d", n) if u.startswith("י") else ("m", n) if u.startswith("ח") else ("m", n * 12)
        out.append({"kind": kind, "value": float(v), "raw": m.group(0), "pos": m.start(1)})
    return [o for o in out if o["kind"] == "money" or not any(a <= o["pos"] < b for a, b in taken)]


_STAT_CACHE: dict[int, tuple[set, set]] = {}


def statute_index(txt: str) -> tuple[set, set]:
    """(מספרים מסווגים {(kind, value)}, כל המספרים הגולמיים בטקסט) — אחרי נרמול והמרת מילות מספר."""
    key = hash(txt)
    if key not in _STAT_CACHE:
        t = heb_numbers(normalize(txt))
        typed = {(n["kind"], n["value"]) for n in extract_numbers(t)}
        plain = {_num(x) for x in re.findall(r"(?<![\d.])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)(?![\d])", t)}
        _STAT_CACHE[key] = (typed, plain)
    return _STAT_CACHE[key]


def _found(n: dict, txt: str) -> bool:
    typed, plain = statute_index(txt)
    if (n["kind"], n["value"]) in typed:
        return True
    if n["kind"] == "money":  # סכום בטבלה/בהערה בלי סימן מטבע
        return n["value"] in plain
    if n["kind"] == "pct":  # "בשיעור של 15" / טבלת שיעורים
        return False
    return False


def cited_texts(law: str, num: str, path: tuple) -> list[tuple[str, str]]:
    """[(תווית, טקסט)] מהצר לרחב: המסלול המלא, קידומות קצרות יותר, ולבסוף הסעיף כולו (כל המפתחות, למשל 9 ו-9(7א))."""
    secs = LAWS.get(law, {})
    keys = [k for k in secs if base(k) == num]
    out, seen_t = [], set()
    for depth in range(len(path), 0, -1):
        pp = list(path[:depth])
        parts = []
        for k in keys:
            kp = re.findall(r"\(([^()]+)\)", k.split("#")[0])
            if kp[:len(pp)] == pp and len(kp) >= len(pp):
                parts.append(secs[k]["text"])
                continue
            if kp != pp[:len(kp)]:
                continue
            rem = pp[len(kp):]
            p2 = ([kp[-1]] if kp else []) + rem
            sub = subsection(secs[k]["text"], p2) or _subsection_any(secs[k]["text"], p2)
            if sub:
                parts.append(sub)
        t = "\n".join(parts)
        if t and t not in seen_t:
            seen_t.add(t)
            out.append((num + "".join(f"({x})" for x in pp), t))
    whole = "\n".join(secs[k]["text"] for k in keys)
    if whole not in seen_t:
        out.append((num, whole))
    return out


def _fact_list() -> list[dict]:
    facts = []
    kw = {"השגה": r"השגה|להשיג", "ערעור": r"ערעור|לערער", "ערר": r"ערר|לערור"}
    for d in DEADLINES:
        facts.append({"law": d["law"], "section": d["section"], "path": d["path"], "kind": "d", "value": float(d["days"]),
                      "context": kw[d["kind"]], "also_ok_if": d.get("also_ok_if"), "also_ok": [float(x) for x in d.get("also_ok_days", [])],
                      "source": d["source"], "unit": "יום"})
    for f in _LINT.get("claim_facts", []):
        try:
            v = float(_get(f["data_path"])) if "data_path" in f else float(f["value"])
        except (KeyError, TypeError, ValueError):
            continue
        v = v * f.get("scale", 1)
        sec = LAWS.get(f["law"], {}).get(f["section"])
        if not sec:
            continue
        txt = subsection(sec["text"], f["path"]) if f["path"] else sec["text"]
        if not txt or (f["kind"], v) not in statute_index(txt)[0]:
            print(f"[verify_output] אזהרה: claim_fact {f['source']} ({v:g}) לא אומת מול הנוסח — הושבת", file=sys.stderr)
            continue
        facts.append({**f, "value": v, "also_ok": [float(x) for x in f.get("also_ok", [])]})
    return facts


CLAIM_FACTS = _fact_list()

_CALC_OP = re.compile(r"=|×|÷|→|−|(?<=\d)\s[+-]\s(?=\d)|(?<=[\d%])\s*[x*]\s*(?=\d)")
_CLAUSE_DELIM = re.compile(r"[;,|()]|—|–|\.\s|:\s")
_FACT_MONEY = re.compile(r"(?<![א-ת])[ובלהמש]{0,2}(?:הכנס|מחיר|שווי|רווח|תמור|לקוח|מכר|נמכר|רכש|נרכש|קנה|השקיע|השקעה|שכר|משכורת|מחזור|עלות|"
                         r"יתר|הפקד|הפקיד|הלווא|דיבידנד|חוב|קיבל|שילם|משלם|בסך|סך|עסקה|חיסכון|חוסך|נטו|ברוטו|תשלום|הוצא|פדיון|"
                         r"נכס|דירה|הפסד|מקדמ|חבות|שווה|נצבר|עודפ|משיכ|תוספת|חשבוני|גירעון|קנס של)")
# מילת סף/תקרה צמודה למספר — טענה על הוראת החוק גם כשיש מילת עובדה בסביבה ("הכנסה ... עד תקרה 13,203 ₪")
_THRESH = re.compile(r"(?<![א-ת])[ובלהמש]{0,2}(?:תקר|סף|עד|מעל|העולה על|עלה על|עולה על|יעלה על|פטור|קנס|בגובה|מוגבל|לכל)(?![א-ת]{3})")
_EXAMPLE = re.compile(r"(?<![א-ת])(?:לדוגמה|לדוגמא|דוגמה|דוגמא|נניח|למשל|בהנחה|תרחיש|לצורך המחשה)(?![א-ת])")
_APPROX = re.compile(r"(?:(?<![א-ת])כ\s*-?\s*|~\s*|בערך\s+|כמעט\s+|עד כ-?\s*)$")
UNIT_NAME = {"pct": "%", "money": "₪", "d": "יום", "m": "חודשים"}


def _fmt_claim(n: dict) -> str:
    return n["raw"]


def _units(text: str):
    """(start, end, line, cells) — שורת טבלה = יחידה אחת (התאים נבדקים לחישוב בנפרד); אחרת — משפטים."""
    pos = 0
    for ln_no, line in enumerate(text.split("\n"), 1):
        if line.lstrip().startswith("|"):
            yield pos, pos + len(line), ln_no
        else:
            st = 0
            for m in re.finditer(r"(?<!\d)\.(?!\d)|;", line):
                if m.end() - st > 1:
                    yield pos + st, pos + m.end(), ln_no
                st = m.end()
            if st < len(line):
                yield pos + st, pos + len(line), ln_no
        pos += len(line) + 1


def _fact_for(n: dict, cites: list[dict], u: str) -> dict | None:
    if len({(c["laws"][0], c["num"]) for c in cites}) != 1 or len(cites[0]["laws"]) != 1:
        return None
    c = cites[0]
    for f in CLAIM_FACTS:
        if f["law"] != c["laws"][0] or f["section"] != c["num"] or f["kind"] != n["kind"]:
            continue
        cp, fp = list(c["path"]), list(f["path"])
        if cp[:len(fp)] != fp and fp[:len(cp)] != cp:
            continue
        before = u[max(0, n["pos"] - 60): n["pos"]]
        after = u[n["pos"]: n["pos"] + 40]
        if not (re.search(f["context"], before) or re.search(f["context"], after)):
            continue
        return f
    return None


def check_claims(text: str, occ: list[dict]) -> list[dict]:
    out = []
    for us, ue, ln in _units(text):
        # ציטוט שלפניו "אמנה/באמנה/אמנת" — סעיף באמנת מס, לא בחוק שבספרייה
        # …וגם "ראו … (סעיף 4)" בלי סעיף-משנה — הפניה פנימית במסמך
        cites = [c for c in occ if us <= c["pos"] < ue and not re.search(r"אמנ[הת]?[^|\n]{0,20}$", text[max(us, c["pos"] - 30):c["pos"]])
                 and not (not c["path"] and re.search(r"(?<![א-ת])(?:ראו|ראה|להלן|לעיל)(?![א-ת])", text[max(us, c["pos"] - 30):c["pos"]]))]
        if not cites:
            continue
        # מספר סעיף חשוף בסוגריים — "(81ג)" — באותו חוק כמו ציטוט אחר ביחידה, אם קיים בו
        law0 = cites[0]["laws"][0]
        for m in re.finditer(r"(?<!פסקה )(?<!פסקת )(?<!פרט )(?<!קטן )(?<![\d)א-ת])\((\d{2,3}[א-ת]{0,2}|\d[א-ת]{1,2})\)", text[us:ue]):
            num = m.group(1)
            if num in LAWS.get(law0, {}) and not any(c["num"] == num for c in cites):
                cites.append({"laws": [law0], "num": num, "path": [], "cite": num, "pos": us + m.start(), "end": us + m.end()})
        raw_u = re.sub(r"\]\([^)\s]*\)|https?://\S+|www\.\S+", " ", text[us:ue])  # קישורים (‎%D7…) אינם מספרים
        u = heb_numbers(raw_u)
        # תאים (לשורת טבלה) — לבדיקת חישוב
        # קטעי חישוב: פסוקית (בין , ; | ( ) — ) שיש בה אופרטור (= × ÷ →) עם ספרה משני צדדיו (עד 12 תווים)
        calc_spans = []
        for m in _CALC_OP.finditer(u):
            if re.search(r"\d", u[max(0, m.start() - 12):m.start()]) and re.search(r"\d", u[m.end():m.end() + 12]):
                a = max([d.end() for d in _CLAUSE_DELIM.finditer(u, 0, m.start())] or [0])
                d2 = _CLAUSE_DELIM.search(u, m.end())
                calc_spans.append((a, d2.start() if d2 else len(u)))
        cells, p = [], 0
        for cell in u.split("|"):
            cells.append((p, p + len(cell), False))
            p += len(cell) + 1
        example = bool(_EXAMPLE.search(u))
        result_cells = set()
        if u.lstrip().startswith("|"):
            amt = [i for i, cell in enumerate(u.split("|"))
                   if re.search(r"\d{1,3}(?:,\d{3})+|\d\s*(?:₪|ש\"ח)", cell) and not re.search(r"\d\(|סעיף", cell)]
            if len(amt) >= 2:
                result_cells = set(amt)
        cite_spans = [(m.start(), m.end()) for m in re.finditer(r"(?:סעיף|סעיפים|ס'|תקנה|תקנות)?\s*\d{1,3}[א-ת]{0,3}\d?(?:\([א-ת0-9]{1,4}\))+", u)]
        for n in extract_numbers(u):
            if any(a <= n["pos"] < b for a, b in cite_spans):
                continue
            pre = u[max(0, n["pos"] - 40): n["pos"]]
            item = {"line": ln, "claim": _fmt_claim(n), "kind": n["kind"], "value": n["value"],
                    "cites": [c["cite"] for c in cites], "red": False}
            skip = None
            cell_i = next((i for i, (a, b, _) in enumerate(cells) if a <= n["pos"] <= b), -1)
            pre_c = re.sub(r"[(\s*]+$", "", pre)  # "החשבונית (7,000 ₪)" — הסוגר הפותח צמוד למספר אינו גבול פסוקית
            clause = pre_c[max([d.end() for d in _CLAUSE_DELIM.finditer(pre_c)] or [0]):][-30:]
            if any(a <= n["pos"] < b for a, b in calc_spans):
                skip = "שורת חישוב"
            elif n["value"] == 0:
                skip = "ערך אפס"
            elif re.search(r"(?<![א-ת])מ-?\s*[\d,.]+\s*(?:₪|ש\"ח|%)?\s*ל-?\s*\**$", pre):
                skip = "שינוי מ-X ל-Y"
            elif n["kind"] == "money" and (re.search(r"במקום\s*$", pre) or re.match(r"[\d,.]*\s*(?:₪|ש\"ח)?\s*במקום(?![א-ת])", u[n["pos"]:])):
                skip = "השוואת חלופות (X במקום Y)"
            elif n["kind"] == "money" and cell_i in result_cells:
                skip = "עמודת תוצאות בטבלה"
            elif _APPROX.search(pre):
                skip = "ערך מקורב"
            elif n["kind"] == "money" and (example or (_FACT_MONEY.search(clause) and not _THRESH.search(clause[-14:]))):
                skip = "נתון עובדתי/דוגמה"
            if skip:
                out.append({**item, "status": "skip", "note": skip})
                continue
            where = None
            for c in cites:
                for law in c["laws"]:
                    texts = cited_texts(law, c["num"], tuple(c["path"]))
                    for i, (label, t) in enumerate(texts):
                        if _found(n, t):
                            where = (c["cite"], label, i == 0)
                            break
                    if where:
                        break
                if where:
                    break
            if where:
                note = f"נמצא ב-{where[1]}" + ("" if where[2] else " (מחוץ לסעיף-המשנה שצוטט)")
                out.append({**item, "status": "ok", "note": note})
                continue
            f = _fact_for(n, cites, u)
            red_note = None
            if f and n["value"] != f["value"]:
                ctx = u[max(0, n["pos"] - 60): n["pos"] + 40]
                also = f["also_ok"] if f.get("also_ok_if") and re.search(f["also_ok_if"], u) else []
                ys = sentence_years(u)
                too_old = f.get("valid_from") and ys and min(ys) < f["valid_from"]
                if (n["value"] not in also and not _is_transition(u, n["pos"]) and not too_old
                        and not re.search(r"הארכ|ארכה|יאריך|מקוצר|חריג", ctx)
                        and not (f.get("unless") and re.search(f["unless"], u))):
                    red_note = (f"בנוסח {f['source']}: {f['value']:g} {f.get('unit') or UNIT_NAME[f['kind']]} — "
                                f"לא {n['value']:g} (נבדק מול הנוסח ו-tax_data/lint_rules)")
            if red_note:
                out.append({**item, "status": "red", "red": True, "note": red_note})
            else:
                out.append({**item, "status": "unmatched",
                            "note": f"המספר {n['raw']} לא מופיע בסעיף שצוטט — ייתכן ייחוס שגוי או ערך מחושב/מתואם"})
    return out


# ───────────────────────────── הרכבה ─────────────────────────────
def verify(raw: str, year: int | None = None) -> dict:
    text = normalize(raw)
    occ: list[dict] = []
    cites = check_citations(text, occ)
    lint = check_lint(text)
    params, n_params = check_params(text, year)
    # dedupe: lint + params באותה שורה ובאותו מספר
    pkeys = {(p["line"], n) for p in params for n in re.findall(r"\d[\d,]*", p["match"])}
    lint = [l for l in lint if not (l["red"] and any((l["line"], n) in pkeys for n in re.findall(r"\d[\d,]*", l["match"])))]
    auth = check_authorities(text)
    marks = len(re.findall(r"לאמת", text))
    claims = check_claims(text, occ)
    # 🔴 טענה שכבר סומנה ע"י בדיקת הפרמטרים (אותה שורה ואותו מספר) — לא נספרת פעמיים ברשימת האדומים
    pnums = {(p["line"], float(n.replace(",", ""))) for p in params for n in re.findall(r"\d[\d,]*(?:\.\d+)?", p["match"])}
    claim_red = [{"line": c["line"], "match": c["claim"], "message": c["note"], "source": "טענה מול נוסח " + ", ".join(c["cites"]), "red": True}
                 for c in claims if c["red"] and (c["line"], c["value"]) not in pnums]
    red = [c for c in cites if c["red"]] + [l for l in lint if l["red"]] + params + claim_red
    checked_claims = [c for c in claims if c["status"] != "skip"]
    return {"text": text, "year": year or doc_year(text), "cites": cites, "lint": lint, "params": params, "n_params": n_params,
            "authorities": auth, "verify_marks": marks, "red": red,
            "claims": len(checked_claims), "claims_ok": sum(c["status"] == "ok" for c in claims),
            "claims_unmatched": sum(c["status"] == "unmatched" for c in claims), "claims_red": sum(c["red"] for c in claims),
            "claims_skipped": sum(c["status"] == "skip" for c in claims), "claim_list": claims}


def report(r: dict, name: str) -> str:
    cites, lint, params, auth = r["cites"], r["lint"], r["params"], r["authorities"]
    checked = [c for c in cites if c["checked"]]
    lines = [f"# דוח אימות — {name} (שנת מס בהקשר: {r['year']})", ""]
    lines += [f"- ציטוטי חקיקה: **{len(cites)}** · נבדקו מול הנוסח: {len(checked)} · תקינים: {sum(c['status'].startswith('✅') for c in cites)} · "
              f"שגויים: {sum(c['red'] for c in cites)} · אזהרות: {sum(c['status'].startswith('⚠️') for c in cites)} · לא נבדקו: {len(cites) - len(checked)}",
              f"- פרמטרים שנבדקו לפי שנה: {r['n_params']} · שגויים/מיושנים: **{len(params)}**",
              f"- טענות שגויות/מיושנות ידועות: **{sum(l['red'] for l in lint)}** · אזהרות לבדיקה: {sum(not l['red'] for l in lint)}",
              f"- פסיקה/חוזרים/החלטות מיסוי (לא ניתנים לאימות אוטומטי): {len(auth)}",
              f"- סימוני \"לאמת\" גלויים בטקסט: {r['verify_marks']}",
              f"- טענות מספריות לצד סעיף: **{r['claims']}** · נמצאו בנוסח: {r['claims_ok']} · לא נמצאו (🟡): {r['claims_unmatched']} · "
              f"סותרות את הנוסח (🔴): {r['claims_red']} · דולגו (עובדות/חישובים): {r['claims_skipped']}", ""]
    issues = params + lint
    if issues:
        lines += ["## טענות ופרמטרים לתיקון", "| שורה | נמצא | בעיה | מקור |", "|---|---|---|---|"]
        lines += [f"| {l['line']} | {l['match']} | {'🔴 ' if l['red'] else '🟡 '}{l['message']} | {l['source']} |"
                  for l in sorted(issues, key=lambda x: x["line"])]
        lines.append("")
    bad = [c for c in cites if not c["status"].startswith("✅")]
    if bad:
        lines += ["## ציטוטי חקיקה לבדיקה", "| שורה | ציטוט | חוק | סטטוס |", "|---|---|---|---|"]
        lines += [f"| {c['line']} | {c['cite']} | {c['law']} | {'🔴 ' if c['red'] else ''}{c['status']} |" for c in bad]
        lines.append("")
    if auth:
        lines += ["## פסיקה וחוזרים — לא אומתו", "| שורה | מקור | סטטוס |", "|---|---|---|"]
        lines += [f"| {a['line']} | {a['name']} | {a['status']} |" for a in auth]
        lines.append("")
    if r["claims"]:
        lines += ["## טענות מספריות מול נוסח הסעיף",
                  f"{r['claims_ok']} מתוך {r['claims']} מספרים שצוטטו לצד סעיף נמצאו בנוסח הסעיף שצוטט "
                  "(הבדיקה מאתרת את המספר בנוסח — לא שהוא מתייחס לאותו עניין).", ""]
        flagged = [c for c in r["claim_list"] if c["status"] in ("unmatched", "red")]
        if flagged:
            lines += ["| שורה | מספר | סעיף שצוטט | סטטוס |", "|---|---|---|---|"]
            lines += [f"| {c['line']} | {c['claim']} | {', '.join(c['cites'])} | {'🔴 ' if c['red'] else '🟡 '}{c['note']} |" for c in flagged]
        lines.append("")
    verdict = "🔴 לא לשלוח — יש דגלים אדומים" if r["red"] else ("🟢 עבר את הבדיקות האוטומטיות" + (" (יש פריטים 🟡 לאימות ידני)" if auth or bad or r["claims_unmatched"] else ""))
    lines.append(f"**תוצאה: {verdict}**")
    return "\n".join(lines)


def certificate(r: dict) -> str:
    ok = [c for c in r["cites"] if c["status"].startswith("✅")]
    unchecked = [c for c in r["cites"] if not c["checked"]]
    warn = [c for c in r["cites"] if c["status"].startswith("⚠️")]
    revs = sorted({(LAW_META[c["law"]].get("source_revision") or "")[:10] for c in ok if c["law"] in LAW_META} - {""})
    cert = ["", "---", "", "## נספח אימות", "",
            f"בדיקה אוטומטית (verify_output.py) ביום {date.today().strftime('%d.%m.%Y')}. הבדיקה מכסה רק את הפריטים שלהלן; "
            "היא אינה מאמתת חישובים, עובדות, פרשנות או מסקנות.", "",
            f"- **חקיקה:** {len(ok)} הפניות נמצאו קיימות (סעיף, מסלול סעיפי-המשנה ואי-ביטול) בנוסח המשולב הבלתי רשמי "
            f"(ספר החוקים הפתוח{'; עדכני ל-' + ', '.join(revs) if revs else ''}). נבדק קיום ההוראה; התאמת מספרים לנוסח — בשורה נפרדת להלן."]
    laws_cited = sorted({c["law"] for c in ok if c["law"]})
    try:
        st = json.loads((Path(__file__).resolve().parents[1] / "sources" / "official_status.json").read_text())
        fresh = [f"{st['laws'][k]['title']}: {st['laws'][k]['status']}" for k in laws_cited if k in st["laws"]]
        if fresh:
            age = (date.today() - date.fromisoformat(st["checked_at"][:10])).days
            stale_note = f" ⚠️ הבדיקה הרשמית האחרונה לפני {age} ימים — להריץ official_watch.py לפני מסירה." if age > 7 else ""
            cert.append(f"- **עדכניות מול המקור הרשמי** (מאגר החקיקה הלאומי של הכנסת, נבדק {st['checked_at'][:10]}): " + "; ".join(fresh) + stale_note)
    except Exception:
        cert.append("- **עדכניות מול המקור הרשמי:** לא נבדקה (official_status.json חסר — הרץ official_watch.py).")
    if unchecked or warn:
        cert.append(f"- **הפניות שלא נבדקו / לבדיקה ידנית:** " + "; ".join(f"{c['cite']} ({c['law']})" for c in unchecked + warn))
    if r["authorities"]:
        cert.append("- **פסיקה וחוזרים — לא אומתו אוטומטית (לאמת מול נבו/רשות המסים):** "
                    + "; ".join(f"{a['name']} — {'מופיע במאגר המקורות של הסקיל' if a['known'] else 'לא ניתן לאמת'}" for a in r["authorities"]))
    cert += [f"- **פרמטרים:** {r['n_params']} ערכים (מע\"מ, מס חברות, נקודת זיכוי, סף מס יסף, גבולות מדרגות, תקרות פטור, מועדי השגה/ערעור) "
             f"נבדקו מול tax_data.json ({DATA['_meta']['verified_as_of']}) והנוסח בספרייה, לפי שנת המס בהקשר ({r['year']}). סכומים ואחוזים אחרים בטקסט לא נבדקו.",
             f"- **טענות מספריות מול נוסח הסעיף:** {r['claims_ok']} מתוך {r['claims']} מספרים שצוטטו לצד סעיף נמצאו בנוסח הסעיף; "
             f"{r['claims_unmatched']} לא נמצאו — לבדיקה. (נבדק שהמספר מופיע בנוסח, לא שהוא מתייחס לאותו עניין; "
             f"{r['claims_skipped']} מספרים שזוהו כנתוני הלקוח/חישובים לא נבדקו.)",
             f"- **טענות מיושנות ידועות:** לא נמצאה התאמה ל-{len(RULES)} כללי lint_rules.json (רשימה סגורה — אינה ממצה).",
             f"- **סימוני \"לאמת\":** {r['verify_marks']} — דורשים בדיקה של בעל רישיון לפני מסירה.", ""]
    return "\n".join(cert)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("draft", help='קובץ הטיוטה, או "-" לקריאה מ-stdin'); ap.add_argument("--certificate", action="store_true"); ap.add_argument("--year", type=int)
    ap.add_argument("--json", action="store_true", help="פלט JSON (לשילוב באפליקציה)")
    a = ap.parse_args()
    if a.draft == "-":
        raw = sys.stdin.read()
        p = Path("stdin")
    else:
        p = Path(a.draft); raw = p.read_text(encoding="utf-8")
    r = verify(raw, a.year)
    if a.json:
        out = {k: v for k, v in r.items() if k != "text"}
        out["ok"] = not r["red"]
        print(json.dumps(out, ensure_ascii=False, default=str))
        sys.exit(1 if r["red"] else 0)
    print(report(r, p.name))
    if a.certificate and not r["red"]:
        p.write_text(raw + certificate(r), encoding="utf-8")
        print("\nנספח האימות נוסף לקובץ.")
    sys.exit(1 if r["red"] else 0)


if __name__ == "__main__":
    main()
