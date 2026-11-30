#!/usr/bin/env python3
"""
מנוע חישובי מס ישראלי — Israeli Tax Solver
==========================================
חישובים דטרמיניסטיים על בסיס scripts/tax_data.json (נתונים מתוארכים).
כל פקודה מדפיסה טבלת Markdown בעברית + JSON (עם --json).

שימוש:
  python calc.py income-tax --income 300000 --credit-points 2.25 [--capital-income 0] [--monthly]
  python calc.py ni --income 25000 --type employee|self-employed [--annual]
  python calc.py purchase-tax --price 2500000 --type single|additional [--date DD.MM.YYYY]  (ללא --date — היום, ומודפס הכלל)
  python calc.py shevach --sale-price 3000000 --purchase-price 1200000 --purchase-date 2005-03-01 \
                         --sale-date 2026-06-01 [--deductions 0] [--inflation-amount 0] \
                         [--linear-exempt] [--pre2001-rate 0.47]
  python calc.py salary-vs-dividend --profit 600000 [--credit-points 2.25] [--other-income 0]
  python calc.py severance --grant 400000 --years 12 --last-salary 22000
  python calc.py capital-gain --gain 200000 [--significant] [--other-income 0]

תאריכים: YYYY-MM-DD או DD.MM.YYYY (כל פורמט אחר — שגיאה).
שנים (--year): income-tax/annual/capital-gain/rent/salary-vs-dividend/optimize — 2023–2027 (מדרגות);
severance — 2023–2027; fixation — לפי שנת הקיבוע (שיעורים 2012+; תקרה 2012, 2023–2027, אחרת --ceiling);
pension — 2024–2027; ni/car/retained — נתוני 2026 בלבד (אזהרה בשנה אחרת); purchase-tax — לפי --date
(סכומי 16.1.2022–15.1.2028 לדירה יחידה; 2025–2027 לדירה נוספת).

אין להשתמש בתוצאה ללא בדיקת תוקף הנתונים (ראו _meta.verified_as_of).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

DATA = json.loads((Path(__file__).parent / "tax_data.json").read_text(encoding="utf-8"))
IT = DATA["income_tax"]
_CPI_PATH = Path(__file__).parent / "cpi_series.json"
CPI = json.loads(_CPI_PATH.read_text(encoding="utf-8"))["monthly"] if _CPI_PATH.exists() else {}


def known_cpi(d: date) -> tuple[str, float]:
    """המדד הידוע ביום d: המדד מתפרסם ב-15 לחודש עבור החודש הקודם.
    d >= 15 → מדד החודש הקודם; אחרת → מדד של חודשיים קודם."""
    back = 1 if d.day >= 15 else 2
    y, m = d.year, d.month - back
    while m <= 0:
        m += 12; y -= 1
    key = f"{y}-{m:02d}"
    if key not in CPI:
        raise SystemExit(f"אין מדד לחודש {key} ב-cpi_series.json (טווח: {min(CPI)}..{max(CPI)}) — עדכן את הסדרה")
    return key, CPI[key]
NI = DATA["national_insurance"]
RE = DATA["real_estate"]


# ── helpers ──────────────────────────────────────────────────────────────
DATA_YEAR = DATA["_meta"]["tax_year"]


def parse_date(s) -> date:
    """תאריך בפורמט ISO (YYYY-MM-DD) או ישראלי (DD.MM.YYYY / DD/MM/YYYY). כל פורמט אחר — שגיאה."""
    if isinstance(s, date):
        return s
    t = str(s).strip()
    try:
        if "-" in t:
            return date.fromisoformat(t)
        for sep in (".", "/"):
            if sep in t:
                dd, mm, yy = t.split(sep)
                if len(yy) != 4:
                    break
                return date(int(yy), int(mm), int(dd))
    except ValueError:
        pass
    raise SystemExit(f"תאריך לא תקין: '{s}' — יש להזין YYYY-MM-DD או DD.MM.YYYY")


def _num_type(lo=None, hi=None, strict_lo=False):
    def conv(x):
        try:
            v = float(x)
        except ValueError:
            raise argparse.ArgumentTypeError(f"מספר לא תקין: {x}")
        if lo is not None and (v < lo or (strict_lo and v == lo)):
            raise argparse.ArgumentTypeError(f"הערך {x} חייב להיות {'גדול מ' if strict_lo else 'לפחות '}{lo}")
        if hi is not None and v > hi:
            raise argparse.ArgumentTypeError(f"הערך {x} חייב להיות לכל היותר {hi}")
        return v
    return conv


NONNEG = _num_type(0)              # סכומים, נקודות זיכוי, שנים
POS = _num_type(0, strict_lo=True)  # צעד/מחיר חיובי
RATE = _num_type(0, 1)              # שיעור כשבר 0–1
SIGNED = _num_type()                # מותר שלילי (רווח/הפסד)


def only_data_year_warning(year: int | None, what: str = "") -> str:
    """אזהרה כשמבוקשת/משתמעת שנה שאין לה נתונים ב-tax_data.json (H12)."""
    if year is None or int(year) == DATA_YEAR:
        return ""
    return (f"⚠️ נתוני {DATA_YEAR} בלבד — {what or 'הפרמטרים'} לשנת {year} אינם ב-tax_data.json; "
            f"החישוב לפי נתוני {DATA_YEAR} ויש לאמת מול לוח העזר של שנת {year}.")


def ils(x: float) -> str:
    return f"{x:,.0f} ₪"


def pct(x: float) -> str:
    return f"{x * 100:.2f}%".replace(".00%", "%")


def bracketed(amount: float, brackets: list[dict]) -> tuple[float, list[dict]]:
    """Progressive tax over [{'up_to': n|None, 'rate': r}, ...]."""
    tax, prev, rows = 0.0, 0.0, []
    for b in brackets:
        top = b["up_to"] if b["up_to"] is not None else float("inf")
        if amount <= prev:
            break
        slice_ = min(amount, top) - prev
        t = slice_ * b["rate"]
        rows.append({"from": prev, "to": min(amount, top), "rate": b["rate"], "amount": slice_, "tax": t})
        tax += t
        prev = top
    return tax, rows


def surtax(total_taxable: float, capital_part: float, threshold: float | None = None,
           additional_capital: bool = True) -> dict:
    """מס יסף (סעיף 121ב):
    (א)  3% על חלק ההכנסה החייבת הכוללת העולה על הסף.
    (א1) 2% נוספים על חלק ההכנסה החייבת **ממקורות הוניים** העולה על אותו סף — כלומר רק כשההכנסה ההונית
         לבדה עולה על הסף (לא 'קומה עליונה' של ההכנסה הכוללת). מאומת מנוסח הסעיף."""
    s = IT["surtax"]
    thr = threshold if threshold is not None else s["threshold_annual"]
    above = max(0.0, total_taxable - thr)
    capital_above = max(0.0, capital_part - thr)
    general = above * s["rate_general"]
    extra = capital_above * s["rate_additional_capital"] if additional_capital else 0.0
    return {"threshold": thr, "above": above, "capital_above": capital_above,
            "general": general, "capital_extra": extra, "total": general + extra}


def table(rows: list[tuple[str, str]], title: str) -> str:
    out = [f"### {title}", "", "| פריט | סכום |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in rows]
    return "\n".join(out)


def nonlabor_brackets(brackets: list[dict]) -> list[dict]:
    """לוח 121(א) להכנסה שאינה מיגיעה אישית: 31% מהשקל הראשון ועד גבול מדרגת ה-31%, ואחריו 35%/47%.
    נבנה מלוח המדרגות של השנה: כל מדרגה בשיעור נמוך מ-31% מועלית ל-31%."""
    return [{"up_to": b["up_to"], "rate": max(b["rate"], 0.31)} for b in brackets]


def stacked_tax(base: float, extra: float, brackets: list[dict]) -> float:
    """מס על 'extra' כשהוא נערם מעל 'base' בלוח נתון."""
    if extra <= 0:
        return 0.0
    return bracketed(base + extra, brackets)[0] - bracketed(base, brackets)[0]


def nonlabor_tax_fn(labor: float, x: float, brackets: list[dict], age60: bool = False) -> float:
    """מס על הכנסה שאינה מיגיעה אישית x, הנערמת מעל הכנסת יגיעה אישית labor (121(א)).
    בן 60 ומעלה — השיעורים המופחתים של 121(ב)(1) חלים גם עליה."""
    return stacked_tax(labor, x, brackets if age60 else nonlabor_brackets(brackets))


def footer() -> str:
    m = DATA["_meta"]
    return (f"\n_tax_data.json — שנת בסיס {m['tax_year']} (שנים אחרות רק היכן שצוין בטבלה), אומת לאחרונה {m['verified_as_of']}. "
            f"יש לאמת מול לוחות העזר הרשמיים לפני שימוש בחוות דעת._")


# ── income tax ───────────────────────────────────────────────────────────
def year_params(year: int | None) -> dict:
    """Brackets / credit point / surtax threshold for a tax year (default: current data year)."""
    if year is None or year == DATA["_meta"]["tax_year"]:
        return {"brackets": IT["brackets_annual"], "cp": IT["credit_point_annual"],
                "surtax": IT["surtax"]["threshold_annual"], "year": DATA["_meta"]["tax_year"]}
    h = IT.get("history", {}).get(str(year))
    if not h:
        raise SystemExit(f"אין נתונים לשנת {year} ב-tax_data.json — יש לאתר את לוח העזר לשנה זו")
    return {"brackets": h["brackets_annual"], "cp": h["credit_point_annual"],
            "surtax": h["surtax_threshold"], "year": year}


def income_tax_calc(income: float, credit_points: float, capital_income: float = 0.0,
                    year: int | None = None) -> dict:
    yp = year_params(year)
    gross, rows = bracketed(income, yp["brackets"])
    credits = credit_points * yp["cp"]
    after_credits = max(0.0, gross - credits)
    st = surtax(income + capital_income, capital_income, yp["surtax"],
                additional_capital=yp["year"] >= 2025)
    total = after_credits + st["total"]
    marginal = rows[-1]["rate"] if rows else 0.0
    return {"income": income, "gross_tax": gross, "credits": credits, "tax_after_credits": after_credits,
            "surtax": st, "total_tax": total, "effective_rate": total / income if income else 0.0,
            "marginal_rate": marginal, "brackets": rows, "year": yp["year"], "credit_point_annual": yp["cp"]}


def cmd_income_tax(a) -> dict:
    income = a.income * (12 if a.monthly else 1)
    r = income_tax_calc(income, a.credit_points, a.capital_income, a.year)
    lines = [f"| {ils(b['from'])} – {ils(b['to'])} | {pct(b['rate'])} | {ils(b['amount'])} | {ils(b['tax'])} |"
             for b in r["brackets"]]
    md = [f"### פירוט מדרגות (שנתי) — שנת מס {r['year']}", "", "| טווח | שיעור | סכום במדרגה | מס |", "|---|---|---|---|", *lines, ""]
    md.append(table([
        ("הכנסה חייבת שנתית (יגיעה אישית)", ils(income)),
        ("מס לפי מדרגות", ils(r["gross_tax"])),
        (f"זיכוי {a.credit_points} נקודות × {ils(r['credit_point_annual'])}", f"({ils(r['credits'])})"),
        ("מס לאחר זיכויים", ils(r["tax_after_credits"])),
        ("מס יסף 3% (מעל " + ils(r['surtax']['threshold']) + ")", ils(r["surtax"]["general"])),
        ("מס יסף נוסף 2% על הכנסה הונית", ils(r["surtax"]["capital_extra"])),
        ("**סה\"כ מס הכנסה (לא כולל מס על ההכנסה ההונית עצמה)**", f"**{ils(r['total_tax'])}**"),
        ("שיעור מס אפקטיבי", pct(r["effective_rate"])),
        ("שיעור מס שולי", pct(r["marginal_rate"])),
        ("נטו חודשי משוער (לפני ב\"ל ובריאות)", ils((income - r["tax_after_credits"]) / 12)),
    ], "סיכום מס הכנסה"))
    md.append("\n_הערה: זיכויים נוספים (תרומות 35% לפי סעיף 46, ביטוח חיים/פנסיה סעיף 45א, ילדים, אזור פיתוח, תואר) אינם כלולים — הוסף נקודות/זיכויים לפי הצורך._")
    return {"result": r, "markdown": "\n".join(md)}


# ── national insurance ───────────────────────────────────────────────────
def ni_calc(monthly: float, kind: str) -> dict:
    low, cap = NI["reduced_threshold_monthly"], NI["max_insurable_monthly"]
    base = min(monthly, cap)
    reduced = min(base, low)
    full = max(0.0, base - low)
    key = {"employee": "employee", "controlling": "controlling_shareholder"}.get(kind, "self_employed")
    r = NI[key]["employee"] if kind == "controlling" else NI[key]
    ni = reduced * r["reduced"]["ni"] + full * r["full"]["ni"]
    health = reduced * r["reduced"]["health"] + full * r["full"]["health"]
    out = {"monthly_income": monthly, "insurable": base, "ni": ni, "health": health, "total": ni + health}
    if kind in ("employee", "controlling"):
        er = NI["controlling_shareholder"]["employer"] if kind == "controlling" else NI["employer"]
        out["employer"] = reduced * er["reduced"] + full * er["full"]
    else:
        out["deductible_52pct_of_ni"] = ni * 0.52
    return out


def cmd_ni(a) -> dict:
    monthly = a.income / 12 if a.annual else a.income
    r = ni_calc(monthly, a.type)
    rows = [
        ("הכנסה חודשית", ils(monthly)),
        ("הכנסה מבוטחת (עד התקרה " + ils(NI["max_insurable_monthly"]) + ")", ils(r["insurable"])),
        ("דמי ביטוח לאומי", ils(r["ni"])),
        ("דמי ביטוח בריאות", ils(r["health"])),
        ("**סה\"כ חודשי**", f"**{ils(r['total'])}**"),
        ("סה\"כ שנתי", ils(r["total"] * 12)),
    ]
    if a.type in ("employee", "controlling"):
        rows.append(("חלק מעסיק (חודשי)", ils(r["employer"])))
    else:
        rows.append(("ניכוי מותר לפי סעיף 47א (52% מב\"ל, חודשי)", ils(r["deductible_52pct_of_ni"])))
    label = {"employee": "שכיר", "controlling": "בעל שליטה בחברת מעטים"}.get(a.type, "עצמאי")
    md = table(rows, f"ביטוח לאומי ובריאות — {label}")
    w = only_data_year_warning(getattr(a, "year", None), "שיעורי ותקרות ביטוח לאומי")
    if w:
        md += "\n\n**" + w + "**"
    return {"result": r, "markdown": md}


# ── purchase tax ─────────────────────────────────────────────────────────
def purchase_period_year(d: date) -> int:
    """שנת הסכומים לפי 9(ג1ג)(3): כל שנה מ-16 בינואר ועד 15 בינואר בשנה העוקבת."""
    return d.year if (d.month, d.day) >= (1, 16) else d.year - 1


def purchase_tax_rule(kind: str, d: date, assume_extended: bool = False) -> dict:
    """בחירת הלוח לפי סוג הדירה ויום המכירה (H1/H2). מחזיר key/brackets/rule/warnings."""
    temp_until = parse_date(RE.get("purchase_tax_additional_apartment_temp_until", "2026-12-31"))
    temp_from = parse_date(RE.get("purchase_tax_additional_temp_from", "2021-11-28"))
    fr = RE.get("purchase_tax_frozen_years", {"from": 2025, "to": 2027})
    py = purchase_period_year(d)
    warns = []
    if kind == "single":
        hist = RE.get("purchase_tax_single_apartment_history", {})
        if fr["from"] <= py <= fr["to"]:
            br, rule = RE["purchase_tax_single_apartment"], "9(ג1ג)(3) — סכומים נקובים 2025–2027"
        elif str(py) in hist:
            br, rule = hist[str(py)], f"9(ג1ג)(3) — סכומים מתואמים ל-{py} (16.1.{py}–15.1.{py + 1})"
        else:
            br, rule = RE["purchase_tax_single_apartment"], "9(ג1ג)(3) — סכומי 2025–2027"
            warns.append(f"⚠️ **נתוני 2025–2027 בלבד** (וטבלת 2022–2024) — לתקופת הסכומים {py} אין נתונים; יש לאמת מול הודעת המנהל (9(ג3)).")
        return {"key": "single", "brackets": br, "rule": rule, "warnings": warns}
    # דירה נוספת
    if not (fr["from"] <= py <= fr["to"]):
        warns.append(f"⚠️ **נתוני 2025–2027 בלבד** — הסכומים לתקופה {py} אינם ב-tax_data.json (9(ג2)); יש לאמת.")
    ext_until = date(temp_until.year + 2, 12, 31)       # 9(ג1ו)(2): הארכה אחת לשנתיים
    if d < temp_from:
        warns.append("⚠️ מכירה לפני 28.11.2021 — לפני תיקון 98; הלוח אינו חל — יש לבדוק את הדין שחל אז.")
    if d <= temp_until:
        rule = f"הוראת השעה 9(ג1ו)(1) — 8% עד 6,055,070 ו-10% מעליו (בתוקף עד {temp_until.strftime('%d.%m.%Y')})"
        return {"key": "purchase_tax_additional_apartment", "brackets": RE["purchase_tax_additional_apartment"],
                "rule": rule, "warnings": warns}
    if assume_extended and d <= ext_until:
        warns.append(f"⚠️ הונח צו הארכה לפי 9(ג1ו)(2) (עד {ext_until.strftime('%d.%m.%Y')}). התקופה כבר הוארכה פעם אחת "
                     "(ק\"ת תשפ\"ה 626) — ספק אם ניתן להאריך שוב; לבדוק ברשומות.")
        return {"key": "purchase_tax_additional_apartment", "brackets": RE["purchase_tax_additional_apartment"],
                "rule": "הוראת השעה 9(ג1ו)(1) — בהנחת הארכה", "warnings": warns}
    warns.append(f"⚠️ מכירה אחרי תום הוראת השעה ({temp_until.strftime('%d.%m.%Y')}) — חושב לפי הסקאלה הקבועה 9(ג1ג)(1). "
                 "אם הוצא צו הארכה — הרץ שוב עם --assume-extended.")
    return {"key": "purchase_tax_additional_apartment_permanent", "brackets": RE["purchase_tax_additional_apartment_permanent"],
            "rule": "הסקאלה הקבועה 9(ג1ג)(1) — 5%/6%/7%/8%/10%", "warnings": warns}


def cmd_purchase_tax(a) -> dict:
    explicit = bool(getattr(a, "date", None))
    d = parse_date(a.date) if explicit else date.today()
    r = purchase_tax_rule(a.type, d, getattr(a, "assume_extended", False))
    tax, rows = bracketed(a.price, r["brackets"])
    lines = [f"| {ils(b['from'])} – {ils(b['to'])} | {pct(b['rate'])} | {ils(b['tax'])} |" for b in rows]
    label = "דירה יחידה" if a.type == "single" else "דירה נוספת"
    temp_until = parse_date(RE.get("purchase_tax_additional_apartment_temp_until", "2026-12-31"))
    date_line = (f"**יום המכירה: {d.strftime('%d.%m.%Y')}"
                 + ("" if explicit else " (לא הוזן --date — הונח היום)") + f" · הכלל שהוחל: {r['rule']}**")
    md = [f"### מס רכישה — {label}", "", date_line, "", "| טווח שווי | שיעור | מס |", "|---|---|---|", *lines, "",
          f"**סה\"כ מס רכישה: {ils(tax)}** (שיעור אפקטיבי {pct(tax / a.price if a.price else 0)})",
          "", f"_{RE['purchase_tax_note']}_"]
    if a.type == "additional":
        from datetime import timedelta
        md.append(f"\n**הוראת השעה 9(ג1ו) פוקעת ב-{temp_until.strftime('%d.%m.%Y')}; מכירה מיום "
                  f"{(temp_until + timedelta(days=1)).strftime('%d.%m.%Y')} ואילך — הסקאלה הקבועה 9(ג1ג)(1), אלא אם הוצא צו הארכה."
                  + (" יש להזין --date ביום חתימת החוזה." if not explicit else "") + "**")
    md += [f"\n**{w}**" for w in r["warnings"]]
    if a.type == "single":
        alt_rule = purchase_tax_rule("additional", d, getattr(a, "assume_extended", False))
        alt, _ = bracketed(a.price, alt_rule["brackets"])
        md.append(f"\nלהשוואה — אילו סווגה כדירה נוספת ({alt_rule['rule']}): {ils(alt)} (פער {ils(alt - tax)}).")
    return {"result": {"tax": tax, "brackets": rows, "rule": r["rule"], "date": d.isoformat(),
                       "date_assumed": not explicit}, "markdown": "\n".join(md)}


# ── shevach (capital gains on real estate), linear ──────────────────────
D2001 = date(2001, 11, 7)
D2012 = date(2012, 1, 1)
D2014 = date(2014, 1, 1)


def _days(a: date, b: date) -> int:
    return max(0, (b - a).days)


def cmd_shevach(a) -> dict:
    p, s = parse_date(a.purchase_date), parse_date(a.sale_date)
    if s <= p:
        raise SystemExit("תאריך מכירה חייב להיות אחרי תאריך רכישה")
    nominal = a.sale_price - a.purchase_price - a.deductions
    cpi_note = ""
    if a.cpi_purchase and a.cpi_sale:
        a.inflation_amount = a.purchase_price * (a.cpi_sale / a.cpi_purchase - 1)
        cpi_note = f"מדד ידני: {a.cpi_purchase} → {a.cpi_sale}"
    elif not a.no_auto_cpi and not a.inflation_amount and CPI:
        kp, ip = known_cpi(p); ks, is_ = known_cpi(s)
        a.inflation_amount = a.purchase_price * (is_ / ip - 1)
        cpi_note = f"מדד ידוע ביום הרכישה ({kp}) {ip:.2f} → ביום המכירה ({ks}) {is_:.2f}; שיעור עליית מדד {pct(is_ / ip - 1)} (סדרת הלמ\"ס המשורשרת)"
    # M1: הסכום האינפלציוני אינו יכול להפוך שבח להפסד ריאלי גדול מהנומינלי. כשהשבח קטן מהסכום האינפלציוני —
    # כל השבח אינפלציוני (הגדרות "סכום אינפלציוני"/"שבח ריאלי" בסעיף 47); הפסד נשאר הפסד נומינלי.
    infl_full = a.inflation_amount
    a.inflation_amount = min(max(0.0, infl_full), max(0.0, nominal))
    real = max(0.0, nominal - a.inflation_amount)
    loss = -nominal if nominal < 0 else 0.0
    total_days = _days(p, s)
    periods = []

    if a.linear_exempt:
        exempt_days = _days(p, min(s, D2014))
        taxed_days = total_days - exempt_days
        periods.append(("עד 1.1.2014 — פטור (סעיף 48א(ב2))", exempt_days, 0.0))
        # within the taxed portion, apply regular period rates (all after 2014 → 25%)
        periods.append(("מ-1.1.2014 ועד המכירה", taxed_days, 0.25))
    else:
        periods.append(("עד 7.11.2001 (שיעור שולי — הנחה)", _days(p, min(s, D2001)), a.pre2001_rate))
        periods.append(("7.11.2001 – 31.12.2011", _days(max(p, D2001), min(s, D2012)), 0.20))
        periods.append(("מ-1.1.2012 ועד המכירה", _days(max(p, D2012), s), 0.25))

    rows, tax = [], 0.0
    for label, days, rate in periods:
        if days <= 0:
            continue
        share = real * days / total_days
        t = max(0.0, share) * rate
        tax += t
        rows.append({"period": label, "days": days, "gain": share, "rate": rate, "tax": t})

    md = ["### חישוב מס שבח — חישוב לינארי" + (" מוטב (דירת מגורים)" if a.linear_exempt else ""), "",
          "| פריט | סכום |", "|---|---|",
          f"| שווי מכירה | {ils(a.sale_price)} |", f"| שווי רכישה | {ils(a.purchase_price)} |",
          f"| ניכויים והוצאות (סעיף 39) | {ils(a.deductions)} |", f"| שבח נומינלי | {ils(nominal)} |",
          f"| סכום אינפלציוני (על מחיר הרכישה) | {ils(a.inflation_amount)}"
          + (f" (מוגבל לשבח הנומינלי; מחושב {ils(infl_full)})" if infl_full > a.inflation_amount + 0.5 else "") + " |",
          f"| **שבח ריאלי** | **{ils(real)}** |",
          *([f"| **הפסד (נומינלי) לקיזוז** | **{ils(loss)}** |"] if loss else []), "",
          *([f"_{cpi_note}_", ""] if cpi_note else []),
          "| תקופה | ימים | שבח מיוחס | שיעור | מס |", "|---|---|---|---|---|"]
    md += [f"| {r['period']} | {r['days']:,} | {ils(r['gain'])} | {pct(r['rate'])} | {ils(r['tax'])} |" for r in rows]
    md += ["", f"**מס שבח משוער: {ils(tax)}**"]
    notes = ["הסכום האינפלציוני חושב על מחיר הרכישה בלבד; ניכויים (סעיף 39) מתואמים בנפרד לפי מועד הוצאתם — בחישוב סופי יש להצמיד כל הוצאה מיום הוצאתה (ראו פקודת cpi).",
             "סכום אינפלציוני שנצבר עד 31.12.1993 חייב ב-10% — לא כלול בחישוב.",
             "מס יסף: שבח מעל הסף השנתי חייב ב-3%+2% (הכנסה הונית) — לבדוק לפי סך הכנסות השנה."]
    if not a.linear_exempt:
        notes.insert(0, f"החלק שעד 7.11.2001 חויב לפי הנחת שיעור {pct(a.pre2001_rate)} — בפועל לפי מדרגות המס של המוכר בשנת המכירה.")
    else:
        notes.insert(0, RE["linear_exempt_note"])
    md += ["", "**הערות:**", *[f"- {n}" for n in notes]]
    if loss:
        md += ["- **הפסד:** אין מס שבח; ההפסד הוא ההפסד הנומינלי (אין 'הפסד ריאלי' בשל אינפלציה) — קיזוז הפסדים — ראו 48ב לחוק מיסוי מקרקעין וסעיף 92 לפקודה (לאמת)."]
    return {"result": {"nominal": nominal, "inflation_amount": a.inflation_amount, "real": real, "loss": loss,
                       "tax": tax, "periods": rows}, "markdown": "\n".join(md)}


# ── salary vs dividend (controlling shareholder) ─────────────────────────
def salary_net_from_cost(cost: float, credit_points: float, other_income: float, year: int | None = None) -> dict:
    """Find gross salary G such that G + employer NI = cost (annual)."""
    lo, hi = 0.0, cost
    for _ in range(80):
        g = (lo + hi) / 2
        emp = ni_calc(g / 12, "controlling")["employer"] * 12
        if g + emp > cost:
            hi = g
        else:
            lo = g
    g = lo
    emp = ni_calc(g / 12, "controlling")["employer"] * 12
    ni_emp = ni_calc(g / 12, "controlling")["total"] * 12
    it_total = income_tax_calc(g + other_income, credit_points, year=year)["total_tax"]
    it_other = income_tax_calc(other_income, credit_points, year=year)["total_tax"] if other_income else 0.0
    it = it_total - it_other
    net = g - it - ni_emp
    return {"gross": g, "employer_ni": emp, "income_tax": it, "employee_ni": ni_emp, "net": net}


def cmd_salary_vs_dividend(a) -> dict:
    P = a.profit
    year = getattr(a, "year", None)
    yp = year_params(year)
    sal = salary_net_from_cost(P, a.credit_points, a.other_income, year)

    corp = P * DATA["corporate"]["corporate_tax_rate"]
    div = P - corp
    div_tax = div * IT["passive_income_rates"]["dividend_significant_shareholder"]
    st_all = surtax(a.other_income + div, div, yp["surtax"], yp["year"] >= 2025)
    st_other = surtax(a.other_income, 0.0, yp["surtax"], yp["year"] >= 2025)["total"]
    st = dict(st_all, total=st_all["total"] - st_other)   # רק התוספת בשל הדיבידנד
    div_net = div - div_tax - st["total"]

    # mixed: salary up to top of 35% bracket cost, rest dividend — a common optimum candidate
    md = ["### השוואה: משיכת רווח כמשכורת מול דיבידנד (בעל מניות מהותי)", "",
          f"רווח לפני מס בחברה הזמין למשיכה: **{ils(P)}**; הכנסה אחרת של בעל המניות: {ils(a.other_income)}", "",
          "| רכיב | משכורת | דיבידנד |", "|---|---|---|",
          f"| עלות לחברה / רווח | {ils(P)} | {ils(P)} |",
          f"| ב\"ל מעסיק / מס חברות 23% | {ils(sal['employer_ni'])} | {ils(corp)} |",
          f"| ברוטו לבעל המניות | {ils(sal['gross'])} | {ils(div)} |",
          f"| מס הכנסה / מס דיבידנד 30% | {ils(sal['income_tax'])} | {ils(div_tax)} |",
          f"| ב\"ל + בריאות עובד | {ils(sal['employee_ni'])} | — (לבדוק חבות ב\"ל על דיבידנד) |",
          f"| מס יסף | (כלול במס הכנסה) | {ils(st['total'])} |",
          f"| **נטו לכיס** | **{ils(sal['net'])}** | **{ils(div_net)}** |",
          f"| נטל מס כולל | {pct(1 - sal['net'] / P)} | {pct(1 - div_net / P)} |", "",
          "**שיקולים שאינם בחישוב:** זכויות סוציאליות וצבירה פנסיונית במשכורת (הפקדות מוטבות), "
          "תקרת ב\"ל (משכורת מעל התקרה פטורה מב\"ל — מוזיל את המשכורת בשכבות העליונות), "
          "מס על רווחים כלואים / סעיף 62א (חברת שירותים אישיים), מבחן 'משכורת סבירה' ושווי שימוש ברכב, "
          "דחיית מס כשהרווח נשאר בחברה, וחבות ביטוח לאומי על דיבידנד לבעל שליטה בחברת מעטים — לבדוק."]
    w = only_data_year_warning(year, "ביטוח לאומי (שכיר/מעסיק)")
    if w:
        md += ["", f"**{w}**"]
    return {"result": {"salary": sal, "dividend": {"corp_tax": corp, "gross": div, "div_tax": div_tax,
                                                   "surtax": st, "net": div_net}},
            "markdown": "\n".join(md)}


# ── severance ────────────────────────────────────────────────────────────
def severance_cap(year: int | None) -> tuple[float, str]:
    """תקרת הפטור לשנת עבודה — 9(7א)(א)(2), לפי שנה."""
    y = DATA_YEAR if year is None else int(year)
    by = IT.get("severance_exemption_by_year", {})
    if str(y) in by:
        return float(by[str(y)]), ""
    return float(IT["severance_exemption_per_year"]), only_data_year_warning(y, "תקרת הפטור לשנת עבודה (9(7א)(א)(2))")


def cmd_severance(a) -> dict:
    import math
    cap, warn = severance_cap(getattr(a, "year", None))
    per_year = min(cap, a.last_salary)  # 9(7א)(א)(1)-(2): משכורת חודש לכל שנה, עד התקרה
    exempt = min(a.grant, per_year * a.years)
    taxable = a.grant - exempt
    # M4: 8(ג)(3) — פריסה (לפי בקשה) בחלקים שנתיים שווים בשנות העבודה, "בלא יותר משש שנות המס המסתיימות בשנה
    # שבה נתקבלו" — כלומר אחורה, כולל שנת הקבלה. פריסה לשנים הבאות — רק בהיתר המנהל (שיקול דעת).
    back_years = min(6, max(1, math.ceil(a.years))) if a.years > 0 else 0
    md = table([
        ("מענק פרישה ברוטו", ils(a.grant)),
        (f"פטור לשנת עבודה (הנמוך ממשכורת חודש אחת ל-{ils(cap)} — 9(7א)(א))", ils(per_year)),
        (f"פטור × {a.years:g} שנים", ils(exempt)),
        ("**חלק חייב במס**", f"**{ils(taxable)}**"),
        ("פריסה אחורה לפי 8(ג)(3) — שנות מס (שנות העבודה, עד 6 המסתיימות בשנת הקבלה)", str(back_years)),
        ("פריסה קדימה", "רק בהיתר המנהל (8(ג)(3) סיפא) — שיקול דעת, לא זכות"),
    ], "פטור ממס על מענק פרישה — סעיף 9(7א)")
    if warn:
        md += "\n\n**" + warn + "**"
    md += ("\n\n_מעבר לכך — שיקול דעת המנהל לפטור עודף (9(7א)(א)(1)) בהתחשב בוותק, שכר ונסיבות. שיקולים: ניצול הפטור מקטין את 'סל הפטור' לקצבה (נוסחת השוויון בקיבוע זכויות, טופס 161ד); "
           "רצף קצבה/רצף פיצויים (טופס 161א) כחלופה. כלל 'שנה קדימה לכל 4 שנות עבודה' הוא מינהלי — אינו בנוסח החוק._")
    return {"result": {"exempt": exempt, "taxable": taxable, "spread_years_back": back_years,
                       "spread_forward": "discretionary", "cap_per_year": cap}, "markdown": md}


# ── capital gain (securities) ────────────────────────────────────────────
def cmd_capital_gain(a) -> dict:
    if a.unlinked_bond:   # 91(ב)(3)(א): אג"ח/מילווה/הלוואה לא צמודים — 15% (20% בעל מניות מהותי), כל הרווח ריאלי
        rate = 0.20 if a.significant else 0.15
    else:
        rate = IT["passive_income_rates"]["capital_gain_real_significant_shareholder" if a.significant
                                          else "capital_gain_real_regular"]
    yp = year_params(getattr(a, "year", None))
    gain = max(0.0, a.gain)          # M2: הפסד — אין מס; ההפסד לקיזוז לפי סעיף 92
    loss = max(0.0, -a.gain)
    base = gain * rate
    st = surtax(a.other_income + gain, gain, yp["surtax"], additional_capital=yp["year"] >= 2025)
    total = base + st["total"]
    md = table([
        ("רווח הון ריאלי" if not loss else "**הפסד הון (לקיזוז — סעיף 92)**", ils(gain) if not loss else f"**{ils(loss)}**"),
        (f"מס בשיעור {pct(rate)}", ils(base)),
        ("מס יסף 3%", ils(st["general"])),
        ("מס יסף נוסף 2% (הכנסה הונית)", ils(st["capital_extra"])),
        ("**סה\"כ מס**", f"**{ils(total)}**"),
        ("שיעור אפקטיבי", pct(total / gain if gain else 0)),
    ], f"שנת מס {yp['year']} — " + "מס רווח הון — ניירות ערך / נכס הוני" + (" (אג\"ח לא צמודה — 91(ב)(3), כל הרווח נומינלי = ריאלי)" if a.unlinked_bond else ""))
    md += "\n\n_קיזוז הפסדים (סעיף 92): הפסד הון מקוזז כנגד רווח הון; הפסד מני\"ע גם כנגד דיבידנד/ריבית מאותם ני\"ע (בשיעור שאינו עולה על שיעור המס החל)._"
    return {"result": {"tax": base, "surtax": st, "total": total, "loss": loss}, "markdown": md}


# ── CPI linkage ─────────────────────────────────────────────────────────
def cmd_cpi(a) -> dict:
    f, t = parse_date(a.from_date), parse_date(a.to_date)
    kf, i_f = known_cpi(f); kt, i_t = known_cpi(t)
    ratio = i_t / i_f
    md = table([
        ("סכום מקורי", ils(a.amount)),
        (f"מדד ידוע ב-{f.strftime('%d.%m.%Y')} (מדד {kf})", f"{i_f:.4f}"),
        (f"מדד ידוע ב-{t.strftime('%d.%m.%Y')} (מדד {kt})", f"{i_t:.4f}"),
        ("שיעור עליית המדד", pct(ratio - 1)),
        ("**סכום מוצמד**", f"**{ils(a.amount * ratio)}**"),
        ("הפרשי הצמדה", ils(a.amount * (ratio - 1))),
    ], "הצמדה למדד המחירים לצרכן")
    return {"result": {"from_index": kf, "to_index": kt, "ratio": ratio, "linked": a.amount * ratio}, "markdown": md}



# ── קיבוע זכויות (161ד) ─────────────────────────────────────────────────
def fixation_rate(year: int) -> float:
    """שיעור הפטור לפי 9א(ב),(ג)(1)(א) ו-9א(ז)(1)–(6)."""
    for r in DATA["retirement"]["exempt_rate_by_year_ranges"]:
        if year >= r["from"] and (r["to"] is None or year <= r["to"]):
            return r["rate"]
    raise SystemExit(f"אין שיעור פטור לשנת {year} — 9א(ז) מתחיל ב-2012 (לפני כן — הדין הקודם)")


def fixation_ceiling(year: int, override: float | None = None) -> float:
    if override:
        return override
    c = DATA["retirement"]["qualifying_pension_ceiling_by_year"].get(str(year))
    if c is None:
        raise SystemExit(f"תקרת הקצבה המזכה לשנת {year} אינה בנוסח שבספרייה (ידועות: 2012, 2023–2027) — "
                         "הזן --ceiling מלוח העזר של רשות המסים")
    return float(c)


def cmd_fixation(a) -> dict:
    R = DATA["retirement"]
    fix_date = parse_date(a.fixation_date)
    yr = int(a.year) if getattr(a, "year", None) else fix_date.year      # H4: ברירת מחדל — שנת הקיבוע
    y = str(yr)
    rate = fixation_rate(yr)
    ceiling = fixation_ceiling(yr, getattr(a, "ceiling", None))
    basket = ceiling * rate * R["basket_multiplier"]
    elig = parse_date(a.eligibility_date) if a.eligibility_date else fix_date
    lookback = date(elig.year - R["grant_lookback_years"], elig.month, min(elig.day, 28))
    # 9א(ג)(1)(ב): מקדם = 35% × תקרה × 180 ÷ (הסכום הפטור המרבי לשנת עבודה 9(7א)(א)(2) × 32)
    sev_cap = getattr(a, "severance_cap", None) or IT.get("severance_exemption_by_year", {}).get(y)
    factor = (0.35 * ceiling * R["basket_multiplier"] / (float(sev_cap) * R["grant_lookback_years"])) if sev_cap else None
    # H5: הצמדה מיום קבלת המענק עד 1 בינואר בשנה שבה חל גיל הזכאות
    idx_to = date(elig.year, 1, 1)
    rows, reduction = [], 0.0
    for g in a.grant or []:
        gd, amt = g.rsplit(":", 1)
        gd = parse_date(gd); amt = float(amt)
        if amt < 0:
            raise SystemExit("סכום מענק שלילי")
        if gd < lookback:
            rows.append((gd, amt, 1.0, 0.0, "מחוץ ל-32 שנה — לא מקטין"))
            continue
        if factor is None:
            raise SystemExit(f"אין תקרת פטור למענק (9(7א)(א)(2)) לשנת {yr} — הזן --severance-cap לחישוב המקדם")
        ratio = (known_cpi(idx_to)[1] / known_cpi(gd)[1]) if (CPI and gd < idx_to) else 1.0
        red = amt * ratio * factor
        reduction += red
        rows.append((gd, amt, ratio, red, "מקטין"))
    commuted = a.prior_commutation or 0.0
    remaining = max(0.0, basket - reduction - commuted)
    cap_req = min(a.capital_exemption or 0.0, remaining)
    left_for_pension = remaining - cap_req
    monthly_exempt = min(left_for_pension / R["basket_multiplier"], ceiling * rate)
    pension = a.monthly_pension or 0.0
    monthly_exempt_used = min(monthly_exempt, pension) if pension else monthly_exempt
    md = ["### קיבוע זכויות — טופס 161ד", "", "| פריט | סכום |", "|---|---|",
          f"| תקרת קצבה מזכה חודשית ({y}) | {ils(ceiling)} |",
          f"| שיעור פטור לשנת {y} (9א(ז)) | {pct(rate)} |",
          f"| **סל פטור מלא** (תקרה × שיעור × 180) | **{ils(basket)}** |"]
    if rows:
        md += ["", f"_הצמדה עד 1.1.{elig.year} (שנת גיל הזכאות — 9א(ג)(1)(ב)); מקדם {factor:.4f}_" if factor else "", "",
               f"| תאריך מענק | סכום | מקדם הצמדה | הפחתה (×מקדם) | הערה |", "|---|---|---|---|---|"]
        md += [f"| {r[0].strftime('%d.%m.%Y')} | {ils(r[1])} | {r[2]:.4f} | {ils(r[3])} | {r[4]} |" for r in rows]
    md += ["", "| פריט | סכום |", "|---|---|",
           f"| הפחתה בגין מענקים פטורים | ({ils(reduction)}) |",
           f"| הפחתה בגין היוונים פטורים קודמים | ({ils(commuted)}) |",
           f"| **יתרת סל פטור** | **{ils(remaining)}** |",
           f"| מבוקש לפטור הוני (היוון / מענק עתידי) | {ils(cap_req)} |",
           f"| נותר לפטור על קצבה | {ils(left_for_pension)} |",
           f"| **פטור חודשי על הקצבה** (÷180, עד {ils(ceiling * rate)}) | **{ils(monthly_exempt)}** |"]
    if pension:
        md.append(f"| קצבה חודשית ברוטו | {ils(pension)} |")
        md.append(f"| חלק חייב מהקצבה | {ils(max(0.0, pension - monthly_exempt_used))} |")
    md += ["", "**הערות:**",
           f"- {R['note']}",
           "- ניצול פטור הוני מקטין את הפטור החודשי לכל החיים — בדוק נקודת איזון לפי תוחלת חיים ושיעור המס השולי הצפוי.",
           "- 'השבת מענקים' (החזרת מענק פטור לחיוב במס) עשויה להגדיל את הסל — כדאית כשהמענק היה קטן ושיעור המס בפרישה נמוך.",
           "- היוון מותנה בקצבה מזערית — בדוק מול תקנות קופות הגמל."]
    return {"result": {"year": yr, "rate": rate, "ceiling": ceiling, "factor": factor, "basket": basket,
                       "reduction": reduction, "remaining": remaining,
                       "capital": cap_req, "monthly_exempt": monthly_exempt}, "markdown": "\n".join(md)}


# ── אופטימיזציה: משכורת מיטבית לבעל שליטה ──────────────────────────────
def optimize_point(P: float, m: float, credit_points: float, other_income: float = 0.0,
                   year: int | None = None) -> tuple[float, float, float] | None:
    """נטו לבעל שליטה במשכורת חודשית m, כשכל היתרה מחולקת כדיבידנד באותה שנה. None אם העלות עולה על הרווח."""
    corp_rate = DATA["corporate"]["corporate_tax_rate"]
    div_rate = IT["passive_income_rates"]["dividend_significant_shareholder"]
    yp = year_params(year)
    emp = ni_calc(m, "controlling")["employer"]   # בעל שליטה — שיעורי טור 2 (ב"ל)
    annual_cost = (m + emp) * 12
    if annual_cost > P:
        return None
    g = m * 12
    it = income_tax_calc(g + other_income, credit_points, year=year)["total_tax"] - (
        income_tax_calc(other_income, credit_points, year=year)["total_tax"] if other_income else 0.0)
    ni_e = ni_calc(m, "controlling")["total"] * 12
    sal_net = g - it - ni_e
    profit_left = P - annual_cost
    div = profit_left * (1 - corp_rate)
    st = surtax(other_income + g + div, div, yp["surtax"], yp["year"] >= 2025)
    st_sal_only = surtax(other_income + g, 0.0, yp["surtax"], yp["year"] >= 2025)["total"]
    div_net = div - div * div_rate - (st["total"] - st_sal_only)
    return sal_net, div_net, sal_net + div_net


def cmd_optimize(a) -> dict:
    P = a.profit
    step = a.step
    if not step or step <= 0:
        raise SystemExit("--step חייב להיות חיובי")
    year = getattr(a, "year", None)
    best, rows = None, []
    m = 0.0
    while True:
        pt = optimize_point(P, m, a.credit_points, a.other_income, year)
        if pt is None:
            break
        sal_net, div_net, total = pt
        rows.append((m, sal_net, div_net, total))
        if best is None or total > best[3]:
            best = (m, sal_net, div_net, total)
        m += step
    if best is None:
        raise SystemExit("הרווח קטן מעלות משכורת אפסית — אין נקודה לחישוב")
    sample = [r for r in rows if r[0] % (step * max(1, int(5000 / step))) == 0] or rows
    md = [f"### משכורת חודשית מיטבית לבעל שליטה — רווח לפני משכורת {ils(P)}", "",
          "| משכורת חודשית | נטו משכורת (שנתי) | נטו דיבידנד (שנתי) | **סה\"כ נטו** | נטל מס |", "|---|---|---|---|---|"]
    md += [f"| {ils(r[0])} | {ils(r[1])} | {ils(r[2])} | {ils(r[3])} | {pct(1 - r[3] / P)} |" for r in sample]
    md += ["", f"**נקודה מיטבית: משכורת {ils(best[0])} לחודש → נטו כולל {ils(best[3])} (נטל {pct(1 - best[3] / P)})**",
           "", "_ההנחות: כל היתרה מחולקת כדיבידנד באותה שנה; ללא הפקדות פנסיוניות (שמשפרות את חלופת המשכורת), "
           "ללא ייחוס לפי 62א/62א(א1) וללא מס על רווחים שלא חולקו — יש לבחון בנפרד._"]
    w = only_data_year_warning(year, "ביטוח לאומי (שכיר/מעסיק)")
    if w:
        md += ["", f"**{w}**"]
    return {"result": {"best_monthly_salary": best[0], "best_total_net": best[3]}, "markdown": "\n".join(md)}


# ── מועדים ──────────────────────────────────────────────────────────────
DEADLINE_RULES = {
    "income-assessment": [("השגה לפקיד השומה (סעיף 150)", 30)],
    "income-order":      [("ערעור לבית המשפט המחוזי (סעיף 153)", 30)],
    "realestate-assessment": [("השגה למנהל מיסוי מקרקעין (סעיף 87)", 30)],
    "realestate-objection-decision": [("ערר לוועדת ערר (סעיף 88)", 30)],
    "vat-assessment":    [("השגה למנהל מע\"מ (סעיף 82)", 30)],
    "vat-objection-decision": [("ערעור לבית המשפט המחוזי (סעיף 83; תקנה 2(א) לתקנות מע\"מ ומס קניה (סדרי הדין בערעור) — 60 יום)",
                                DATA["procedures"].get("vat_appeal_days", 60))],
    "realestate-sale":   [("הצהרה למיסוי מקרקעין (סעיפים 73-74)", 30), ("תשלום מס (ככלל — לאמת לסוג העסקה)", 60)],
}
HEB_DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]


def cmd_deadlines(a) -> dict:
    from datetime import timedelta
    served = parse_date(a.served)
    dated = parse_date(a.document_date) if a.document_date else None
    md = [f"### מועדים — {a.type}", "", "| פעולה | ממועד ההמצאה בפועל | שמרני (ממועד המסמך) |", "|---|---|---|"]
    out = []
    for label, days in DEADLINE_RULES[a.type]:
        d1 = served + timedelta(days=days)
        out.append({"action": label, "days": days, "deadline": d1.isoformat(),
                    "conservative": (dated + timedelta(days=days)).isoformat() if dated else None})
        d2 = dated + timedelta(days=days) if dated else None
        f = lambda d: f"{d.strftime('%d.%m.%Y')} (יום {HEB_DAYS[d.weekday()]})" if d else "—"
        md.append(f"| {label} | {f(d1)} | {f(d2)} |")
    md += ["", "**המלצה:** הגש עד המועד השמרני. שמור מעטפה, אישור מסירה ותדפיס מעקב דואר רשום — "
           "חזקת המסירה בדואר רשום עלולה להקדים את יום ההמצאה. מועד שחל בשבת/חג — לבדוק את כללי הארכה לפי חוק הפרשנות; "
           "אל תסתמך על כך בלי צורך."]
    return {"result": {"deadlines": out}, "markdown": "\n".join(md)}


# ── דוח שנתי (חישוב מס כולל ליחיד) ─────────────────────────────────────
def cmd_annual(a) -> dict:
    j = json.loads(Path(a.input).read_text(encoding="utf-8"))
    for k, v in j.items():   # L1: סכומים שליליים אינם קבילים (הפסדים — לקזז לפני ההזנה)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0:
            raise SystemExit(f"שדה '{k}' שלילי ({v}) — הזן סכומים חיוביים בלבד")
    year = getattr(a, "year", None) or j.get("year")
    year_note = "" if year else f"⚠️ **לא צוינה שנת מס (\"year\") — חושב לפי נתוני {DATA_YEAR}.**"
    age60 = bool(j.get("age60", False))
    labor = j.get("salary", 0) + j.get("business_income", 0)
    labor -= j.get("deductions", 0)  # ניכויים (קרן השתלמות עצמאי, 52% ב"ל, אובדן כושר...)
    rent_regular = j.get("rent_regular", 0)
    other_nonlabor = j.get("other_non_labor", 0) + rent_regular
    cp = j.get("credit_points", 2.25)
    yp = year_params(year)
    # H11: יגיעה אישית לפי 121(ב)(1); הכנסה שאינה מיגיעה אישית נערמת מעליה לפי 121(א) —
    # 31% מהשקל הראשון ועד גבול מדרגת ה-31%, ואחריו 35%/47% (בן 60+ — השיעורים המופחתים)
    labor_tax, _ = bracketed(labor, yp["brackets"])
    nonlabor_tax = nonlabor_tax_fn(labor, other_nonlabor, yp["brackets"], age60)
    credits = cp * yp["cp"] + 0.35 * j.get("donations", 0) + j.get("other_credits", 0)
    ordinary = max(0.0, labor_tax + nonlabor_tax - credits)
    passive = {
        "דיבידנד (מהותי)": (j.get("dividend_significant", 0), 0.30),
        "דיבידנד": (j.get("dividend", 0), 0.25),
        "רווח הון ריאלי": (j.get("capital_gain", 0), 0.25),
        "רווח הון — בעל מהותי": (j.get("capital_gain_significant", 0), 0.30),
        "ריבית": (j.get("interest", 0), j.get("interest_rate", 0.15)),
        "שכירות — מסלול 10%": (j.get("rent_10pct", 0), 0.10),
    }
    passive_tax = sum(v * r for v, r in passive.values())
    capital_total = sum(v for k, (v, r) in passive.items()) + rent_regular
    total_income = labor + other_nonlabor + sum(v for v, r in passive.values())
    st = surtax(total_income, capital_total, yp["surtax"], additional_capital=yp["year"] >= 2025)
    total_tax = ordinary + passive_tax + st["total"]
    paid = j.get("withheld", 0) + j.get("advances", 0)
    balance = total_tax - paid
    rows = [("הכנסה מיגיעה אישית (אחרי ניכויים)", ils(labor)), ("הכנסה שאינה מיגיעה אישית", ils(other_nonlabor)),
            ("מס לפי מדרגות", ils(labor_tax + nonlabor_tax)), ("זיכויים (נקודות + תרומות + אחרים)", f"({ils(credits)})"),
            ("מס על הכנסה רגילה", ils(ordinary))]
    rows += [(f"{k} — {pct(r)}", ils(v * r)) for k, (v, r) in passive.items() if v]
    rows += [("מס יסף", ils(st["total"])), ("**סה\"כ חבות מס**", f"**{ils(total_tax)}**"),
             ("ניכוי במקור + מקדמות", f"({ils(paid)})"),
             ("**יתרה לתשלום**" if balance > 0 else "**החזר צפוי**", f"**{ils(abs(balance))}**")]
    md = table(rows, f"חישוב מס שנתי — שנת {yp['year']}")
    if year_note:
        md = year_note + "\n\n" + md
    md += ("\n\n_מודל מפושט של דוח 1301: אינו כולל קיזוז הפסדים, זיכוי מס זר, פריסות, הכנסת בן/בת זוג "
           "וחישוב נפרד/מאוחד, ותקרות לזיכויים (תרומות, ביטוח). התאם לפי הצורך._")
    return {"result": {"total_tax": total_tax, "balance": balance}, "markdown": md}



# ── שכירות למגורים — שלושה מסלולים ──────────────────────────────────────
def rent_ceiling(year: int | None) -> tuple[float, str]:
    RE_ = DATA["real_estate"]
    y = DATA_YEAR if year is None else int(year)
    by = RE_.get("rent_residential_exemption_ceiling_by_year", {})
    if str(y) in by:
        return float(by[str(y)]), ""
    return float(RE_["rent_residential_exemption_ceiling_monthly"]["value"]), only_data_year_warning(y, "תקרת הפטור לשכירות")


def cmd_rent(a) -> dict:
    year = getattr(a, "year", None)
    yp = year_params(year)
    ceil, warn = rent_ceiling(yp["year"])
    m = a.monthly_rent
    if m <= ceil:
        exempt_m = m
    elif m <= 2 * ceil:
        exempt_m = ceil - (m - ceil)          # התקרה המתואמת (סעיף 2(ג))
    else:
        exempt_m = 0.0
    annual = m * 12
    taxable_exempt_track = (m - exempt_m) * 12
    other = a.other_income
    credits = a.credit_points * yp["cp"]
    age60 = getattr(a, "age60", False)
    br = yp["brackets"]
    # H6: השוואה אחרי נקודות זיכוי. מס בסיס = מס על ההכנסה האחרת (יגיעה אישית) אחרי זיכויים;
    # כל מסלול = המס הכולל במסלול פחות מס הבסיס. במסלול 10% — אין זיכוי כנגד מס השכירות (122(ג)).
    base_gross = bracketed(other, br)[0]
    base_tax = max(0.0, base_gross - credits)

    def track_cost(rent_taxable: float) -> float:
        # H11: הכנסה שאינה מיגיעה אישית — לוח 121(א) מעל ההכנסה האחרת (אלא אם 60+)
        t = nonlabor_tax_fn(other, rent_taxable, br, age60)
        return max(0.0, base_gross + t - credits) - base_tax
    t_exempt = track_cost(taxable_exempt_track)
    t_10 = annual * 0.10
    net_regular = max(0.0, annual - a.expenses - a.depreciation)
    t_regular = track_cost(net_regular)
    best = min((t_exempt, "פטור"), (t_10, "10% (סעיף 122)"), (t_regular, "רגיל (מדרגות)"))
    md = table([
        ("שכר דירה חודשי (כולל בן/בת זוג וילדים עד 18)", ils(m)),
        (f"תקרת פטור חודשית ({yp['year']})", ils(ceil)),
        ("פטור חודשי בפועל (תקרה מתואמת)", ils(exempt_m)),
        (f"נקודות זיכוי ({a.credit_points:g}) — מקוזזות במסלולי הפטור והרגיל בלבד", ils(credits)),
        ("**מס נוסף — מסלול פטור**", f"**{ils(t_exempt)}**"),
        ("**מס — מסלול 10%** (ללא הוצאות, פחת וזיכויים; תשלום עד 30 יום מתום השנה)", f"**{ils(t_10)}**"),
        (f"**מס נוסף — מסלול רגיל** (הכנסה נטו {ils(net_regular)})", f"**{ils(t_regular)}**"),
        ("המסלול הזול", f"**{best[1]}** — {ils(best[0])}"),
    ], f"שכירות למגורים — השוואת מסלולים (שנתי, {yp['year']})")
    md += ("\n\n_מסלול 10%: אין ניכוי הוצאות, פחת, קיזוז או זיכוי (122(ג)); בהפסד/מכירה — הפחת שלא נדרש נוכה בשבח כאילו נדרש. "
           "מסלול רגיל/פטור: הכנסה שאינה מיגיעה אישית — לוח 121(א): 31% מהשקל הראשון עד גבול מדרגת ה-31%, ואחריו 35%/47% "
           "(בן 60+ — השיעורים המופחתים 121(ב)(1)). הסכומים הם המס הנוסף מעבר למס על ההכנסה האחרת. מס יסף — בכל המסלולים מעל הסף._")
    if warn:
        md += "\n\n**" + warn + "**"
    return {"result": {"exempt": t_exempt, "ten": t_10, "regular": t_regular, "best": best[1], "year": yp["year"]},
            "markdown": md}


# ── שווי שימוש ברכב ─────────────────────────────────────────────────────
def cmd_car(a) -> dict:
    cb = DATA["car_benefit"]
    price = min(a.price, cb["price_cap_2026"])
    red = cb["monthly_reduction_2026"].get(a.type, 0)
    monthly = max(0.0, round(price * cb["rate"] / 10) * 10 - red)
    tax_m = monthly * a.marginal_rate
    md = table([
        ("מחיר מחירון (מתואם)", ils(a.price)),
        ("מחיר לחישוב (עד תקרה)", ils(price)),
        (f"שיעור שווי שימוש", pct(cb["rate"])),
        (f"הפחתה לרכב {a.type}", ils(red)),
        ("**שווי שימוש חודשי**", f"**{ils(monthly)}**"),
        (f"מס חודשי (שולי {pct(a.marginal_rate)})", ils(tax_m)),
        ("שווי שנתי / מס שנתי", f"{ils(monthly * 12)} / {ils(tax_m * 12)}"),
    ], "שווי שימוש ברכב צמוד")
    md += "\n\n_" + cb["note"] + " בנוסף — ב\"ל ובריאות על השווי (עד התקרה)._"
    w = only_data_year_warning(getattr(a, "year", None), "תקרת המחיר וההפחתות לרכב ירוק")
    if w:
        md += "\n\n**" + w + "**"
    return {"result": {"monthly_value": monthly, "monthly_tax": tax_m}, "markdown": md}


# ── פנסיה לעצמאי — ניכוי וזיכוי ─────────────────────────────────────────
def cmd_pension(a) -> dict:
    P = DATA["pension"]
    base = min(a.income, P["self_employed_qualifying_income_cap_annual"])
    ded = min(a.deposit, base * P["self_deduction_rate"])
    rest = a.deposit - ded
    credit_base = min(rest, base * P["self_credit_rate"])
    credit = credit_base * P["credit_pct"]
    year = getattr(a, "year", None)
    t_before = income_tax_calc(a.income, a.credit_points, year=year)["tax_after_credits"]
    t_after = max(0.0, income_tax_calc(a.income - ded, a.credit_points, year=year)["tax_after_credits"] - credit)
    optimal = base * (P["self_deduction_rate"] + P["self_credit_rate"])
    md = table([
        ("הכנסה חייבת (לפני ניכוי)", ils(a.income)),
        ("הכנסה מזכה (עד תקרה)", ils(base)),
        ("הפקדה שנתית", ils(a.deposit)),
        ("ניכוי לפי סעיף 47 (עד 11%)", ils(ded)),
        ("זיכוי לפי 45א (35% על עד 5.5%)", ils(credit)),
        ("מס לפני ההפקדה", ils(t_before)),
        ("מס אחרי", ils(t_after)),
        ("**חיסכון מס**", f"**{ils(t_before - t_after)}**"),
        ("הפקדה המנצלת את מלוא ההטבה (16.5% מההכנסה המזכה)", ils(optimal)),
    ], "הפקדה לפנסיה — עצמאי")
    md += "\n\n_" + P["note"] + "_"
    if year is not None and not (2024 <= int(year) <= 2027):
        md += (f"\n\n**⚠️ נתוני 2024–2027 בלבד — תקרות ההכנסה המזכה (47(א)(1)) לשנת {year} אינן ב-tax_data.json "
               "(2023: 112,800 לפי הנוסח); החישוב לפי תקרות 2024–2027.**")
    return {"result": {"saving": t_before - t_after, "optimal_deposit": optimal}, "markdown": md}


# ── תוספת מס על רווחים שלא חולקו (81ב–81ג) ──────────────────────────────
def retained_calc(accumulated, expenses=0.0, avg_expenses=0.0, net_assets=0.0, companies=1, waivers=0,
                  dividends=0.0, taxed_dividends=None, losses=0.0, exempt_profits=0.0, prev_excess=None):
    """81א–81ג: תוספת 2% על רווחים עודפים.
    accumulated = רווחים נצברים (77(א), בניכוי סכומים שיוחסו לבעל מניות) בתום השנה הקודמת;
    exempt_profits = רווחים נצברים פטורים (81א) — מופחתים לחישוב 'רווחים נצברים חייבים'.
    prev_excess = הרווחים העודפים בתום השנה הקודמת (לפטור 81ב(ב)(2)); ברירת מחדל — העודפים המחושבים."""
    rp = DATA["corporate"]["retained_profits_tax"]
    taxed_dividends = dividends if taxed_dividends is None else taxed_dividends
    taxable_acc = max(0.0, accumulated - exempt_profits)
    share = rp["base_threshold"] / max(1, companies - waivers)
    floors = {"750K (חלק החברה)": share, "הוצאות (השנה/ממוצע 3 שנים)": max(expenses, avg_expenses),
              "עלות נכסים נטו (81ג(א)(3))": net_assets}
    floor_name, floor = max(floors.items(), key=lambda kv: kv[1])
    excess = max(0.0, taxable_acc - floor)
    pe = excess if prev_excess is None else prev_excess
    pe_assumed = prev_excess is None
    reasons = []
    if losses > 0.10 * accumulated and accumulated > 0:
        reasons.append("81ב(ב)(1): הפסדי השנה > 10% מהרווחים הנצברים")
    if pe > 0 and taxed_dividends > 0.5 * pe:
        reasons.append("81ב(ב)(2): דיבידנד ששולם עליו מס > 50% מהרווחים העודפים")
    if accumulated > 0 and taxed_dividends >= 0.06 * accumulated:
        reasons.append("81ב(ב)(3): דיבידנד ששולם עליו מס ≥ 6% מהרווחים הנצברים")
    tax = 0.0 if reasons else max(0.0, excess - dividends) * rp["rate"]
    # הדיבידנד המינימלי שמאפס את התוספת: הנמוך מ-6% מהנצברים, מעט מעל 50% מהעודפים, או העודפים עצמם
    options = {"6% מהרווחים הנצברים (81ב(ב)(3))": 0.06 * accumulated,
               "מעל 50% מהרווחים העודפים (81ב(ב)(2))": 0.5 * pe + 1 if pe > 0 else float("inf"),
               "ניכוי מלא של העודפים מבסיס התוספת": excess}
    min_name, min_div = min(options.items(), key=lambda kv: kv[1])
    if excess == 0:
        min_name, min_div = "אין רווחים עודפים", 0.0
    return {"taxable_accumulated": taxable_acc, "floors": floors, "floor": floor, "floor_name": floor_name,
            "excess": excess, "tax": tax, "exempt": reasons, "min_dividend": min_div, "min_dividend_rule": min_name,
            "prev_excess": pe, "prev_excess_assumed": pe_assumed}


def cmd_retained(a) -> dict:
    r = retained_calc(a.accumulated, a.expenses, a.avg_expenses or 0.0, a.net_assets, a.companies, a.waivers,
                      a.dividends, a.taxed_dividends, a.losses, a.exempt_profits, a.prev_excess)
    rows = [("רווחים נצברים (תום השנה הקודמת)", ils(a.accumulated)),
            ("בניכוי רווחים נצברים פטורים (81א)", f"({ils(a.exempt_profits)})"),
            ("**רווחים נצברים חייבים**", f"**{ils(r['taxable_accumulated'])}**")]
    rows += [(f"רצפה — {k}" + (" ⬅ הגבוהה" if k == r["floor_name"] else ""), ils(v)) for k, v in r["floors"].items()]
    rows += [("**רווחים עודפים**", f"**{ils(r['excess'])}**"),
             ("דיבידנד שחולק בשנה", ils(a.dividends)),
             ("**תוספת מס 2%**", f"**{ils(r['tax'])}**" + (" — פטור" if r["exempt"] else "")),
             ("**הדיבידנד המינימלי שמאפס את התוספת**", f"**{ils(r['min_dividend'])}** ({r['min_dividend_rule']})")]
    md = table(rows, "תוספת מס על רווחי חברת מעטים שלא חולקו — 81א–81ו")
    if r["exempt"]:
        md += "\n\n**פטור:** " + "; ".join(r["exempt"])
    if r["prev_excess_assumed"]:
        md += ("\n\n**⚠️ הנחה: לא הוזן --prev-excess — מבחן 81ב(ב)(2) ('מעל 50% מהרווחים העודפים בתום שנת המס הקודמת') "
               f"חושב כאילו העודפים בתום השנה הקודמת שווים לעודפי השנה ({ils(r['excess'])}). הזן את הנתון בפועל לפני הסתמכות.**")
    w = only_data_year_warning(getattr(a, "year", None), "סכום 750 אלף ושיעור 2% (81ב–81ג)")
    if w:
        md += "\n\n**" + w + "**"
    md += ("\n\n_רצפת הנכסים והוצאות נמדדות **בתום שנת המס הנוכחית**; הרווחים הנצברים — **בתום השנה הקודמת** (81ג(א)). "
           "הגדרות: `lookup.py ordinance 81א` / `81ג`. התוספת אינה מותרת בניכוי (81ד) ואין עליה מקדמות (81ו(ב))._")
    return {"result": r, "markdown": md}


# ── מס יציאה (100א) ─────────────────────────────────────────────────────
def cmd_exit(a) -> dict:
    acq, dep, sale = (parse_date(x) for x in (a.purchase_date, a.departure_date, a.sale_date))
    # M3: 100א חל רק על נכס שנרכש לפני הניתוק ונמכר אחריו
    if not (acq < dep < sale):
        raise SystemExit("נדרש: תאריך רכישה < תאריך ניתוק תושבות < תאריך מכירה. מכירה לפני הניתוק — מס רגיל, לא 100א; "
                         "נכס שנרכש אחרי הניתוק — אינו בתחולת 100א")
    raw_gain = a.sale_price - a.cost
    gain = max(0.0, raw_gain)                 # M2: הפסד — אין מס
    share_il = min(1.0, _days(acq, dep) / max(1, _days(acq, sale)))
    israeli_gain = gain * share_il
    rate = 0.30 if a.significant else 0.25
    md = table([
        ("רווח הון כולל במימוש" if raw_gain >= 0 else "**הפסד הון (אין מס יציאה)**", ils(raw_gain)),
        ("חלק התקופה עד הניתוק (לינארי)", pct(share_il)),
        ("**רווח המיוחס לישראל**", f"**{ils(israeli_gain)}**"),
        (f"מס ({pct(rate)})", ils(israeli_gain * rate)),
    ], "מס יציאה — סעיף 100א (בחירה לדחות למועד המימוש)")
    md += ("\n\n_חלופה: תשלום במועד הניתוק על שווי הנכס באותו יום. בדוק אמנה מול מדינת התושבות החדשה (זיכוי בצד הזר), "
           "סכום אינפלציוני, ואופציות 102 (ייחוס לפי vesting). `lookup.py ordinance 100א`._")
    return {"result": {"israeli_gain": israeli_gain, "tax": israeli_gain * rate, "share": share_il,
                       "loss": max(0.0, -raw_gain)}, "markdown": md}


# ── זיכוי ממס זר (סל אחד) ───────────────────────────────────────────────
def cmd_ftc(a) -> dict:
    il_tax = a.foreign_income * a.israeli_rate
    credit = min(a.foreign_tax, il_tax)
    md = table([
        ("הכנסה מחו\"ל (ברוטו, בש\"ח)", ils(a.foreign_income)),
        ("מס זר ששולם", ils(a.foreign_tax)),
        (f"מס ישראלי על ההכנסה ({pct(a.israeli_rate)})", ils(il_tax)),
        ("**זיכוי מותר**", f"**{ils(credit)}**"),
        ("**מס לתשלום בישראל**", f"**{ils(il_tax - credit)}**"),
        ("עודף מס זר (להעברה, לפי סוג ההכנסה)", ils(max(0.0, a.foreign_tax - il_tax))),
    ], "זיכוי ממס זר — סעיפים 199–210")
    md += ("\n\n_הזיכוי מחושב לפי 'סלים' (מקור/סוג הכנסה); מס זר שנוכה בניגוד לאמנה — לא יזוכה (יש לדרוש החזר במדינה הזרה). "
           "בדיבידנד מחברה זרה מוחזקת ≥25% — אפשרות זיכוי עקיף בבחירה._")
    return {"result": {"credit": credit, "net_il_tax": il_tax - credit}, "markdown": md}


# ── אופציות 102 — מסלול הוני עם נאמן ───────────────────────────────────
def cmd_options102(a) -> dict:
    n = a.shares
    proceeds = a.sale_price * n
    cost = a.exercise_price * n
    raw_gain = proceeds - cost
    gain = max(0.0, raw_gain)                 # M2: הפסד — אין מס
    work = max(0.0, (a.avg_30d_before_grant - a.exercise_price) * n) if a.public else 0.0
    # H13: 102(ב)(3) — "ובלבד שהסכום שנקבע כהכנסה לפי סעיף 2(1) או (2) כאמור, לא עלה על שווי ההטבה במועד המימוש"
    work_capped = work > gain
    work = min(work, gain)
    capital = gain - work
    marginal = a.marginal_rate
    tax = work * marginal + capital * 0.25
    md = table([
        ("תמורה", ils(proceeds)), ("מחיר מימוש", ils(cost)), ("רווח כולל", ils(gain)),
        ("רכיב עבודה (ממוצע 30 יום לפני הקצאה − מחיר מימוש)" if a.public else "רכיב עבודה (חברה פרטית — אין)", ils(work)),
        ("רכיב הוני (25%)", ils(capital)),
        (f"מס על רכיב העבודה (שולי {pct(marginal)})", ils(work * marginal)),
        ("מס על הרכיב ההוני", ils(capital * 0.25)),
        ("**סה\"כ מס**", f"**{ils(tax)}**"),
    ], "אופציות/RSU — סעיף 102, מסלול רווח הון עם נאמן")
    if work_capped:
        md += "\n\n**רכיב העבודה הוגבל לשווי ההטבה במועד המימוש (102(ב)(3) סיפא); הרכיב ההוני — 0.**"
    if raw_gain < 0:
        md += f"\n\n**הפסד {ils(-raw_gain)} — אין מס; בדוק קיזוז לפי סעיף 92.**"
    md += ("\n\n_בתנאי 24 חודשים מההקצאה בנאמן; מכירה מוקדמת — כל הרווח הכנסת עבודה. רכיב העבודה — גם ב\"ל ובריאות; "
           "מס יסף 3% על הכל ו-2% על הרכיב ההוני מעל הסף. עובד שעבר לחו\"ל — ייחוס לפי תקופות._")
    return {"result": {"work": work, "capital": capital, "tax": tax}, "markdown": md}


# ── CLI ──────────────────────────────────────────────────────────────────
def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description="Israeli tax calculations (tax_data.json)")
    ap.add_argument("--json", action="store_true", help="הדפס גם JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)

    YH = "שנת מס"

    def year_arg(p, hist: str):
        p.add_argument("--year", type=int, default=None, help=f"{YH} — {hist}")

    p = sub.add_parser("income-tax"); p.add_argument("--income", type=NONNEG, required=True)
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--capital-income", type=NONNEG, default=0.0, help="הכנסה הונית באותה שנה — נוספת מעל --income (שאינו כולל אותה); משמשת רק לחישוב מס יסף 121ב. המס על ההכנסה ההונית עצמה אינו כלול — השתמש ב-capital-gain")
    p.add_argument("--monthly", action="store_true", help="ההכנסה שהוזנה היא חודשית")
    year_arg(p, "נתמכות 2023–2027 (ברירת מחדל: 2026)")
    p.set_defaults(fn=cmd_income_tax)

    p = sub.add_parser("ni"); p.add_argument("--income", type=NONNEG, required=True)
    p.add_argument("--type", choices=["employee", "controlling", "self-employed"], default="employee",
                   help="controlling = בעל שליטה בחברת מעטים (שיעורי טור 2 בלוח ב\"ל)")
    p.add_argument("--annual", action="store_true", help="ההכנסה שהוזנה היא שנתית")
    year_arg(p, "נתוני 2026 בלבד — שנה אחרת מדפיסה אזהרה")
    p.set_defaults(fn=cmd_ni)

    p = sub.add_parser("purchase-tax"); p.add_argument("--price", type=NONNEG, required=True)
    p.add_argument("--type", choices=["single", "additional"], default="single")
    p.add_argument("--date", default=None, help="יום המכירה (חתימת החוזה) YYYY-MM-DD או DD.MM.YYYY; ברירת מחדל — היום (מודפס הכלל שהוחל)")
    p.add_argument("--assume-extended", action="store_true", help="להניח שהוראת השעה (8%%/10%%) הוארכה")
    p.set_defaults(fn=cmd_purchase_tax)

    p = sub.add_parser("shevach")
    for f in ("sale-price", "purchase-price"):
        p.add_argument(f"--{f}", type=NONNEG, required=True)
    p.add_argument("--purchase-date", required=True); p.add_argument("--sale-date", required=True)
    p.add_argument("--deductions", type=NONNEG, default=0.0)
    p.add_argument("--inflation-amount", type=NONNEG, default=0.0)
    p.add_argument("--cpi-purchase", type=POS, default=None, help="מדד המחירים לצרכן הידוע ביום הרכישה")
    p.add_argument("--cpi-sale", type=POS, default=None, help="מדד המחירים לצרכן הידוע ביום המכירה (אותו בסיס)")
    p.add_argument("--no-auto-cpi", action="store_true", help="אל תחשב סכום אינפלציוני אוטומטית מהסדרה")
    p.add_argument("--linear-exempt", action="store_true", help="חישוב לינארי מוטב לדירת מגורים")
    p.add_argument("--pre2001-rate", type=RATE, default=0.47)
    p.set_defaults(fn=cmd_shevach)

    p = sub.add_parser("salary-vs-dividend"); p.add_argument("--profit", type=NONNEG, required=True)
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--other-income", type=NONNEG, default=0.0)
    year_arg(p, "מס הכנסה 2023–2027; ב\"ל — נתוני 2026 בלבד (אזהרה)")
    p.set_defaults(fn=cmd_salary_vs_dividend)

    p = sub.add_parser("severance"); p.add_argument("--grant", type=NONNEG, required=True)
    p.add_argument("--years", type=NONNEG, required=True); p.add_argument("--last-salary", type=NONNEG, required=True)
    year_arg(p, "תקרת 9(7א)(א)(2): 2023–2027")
    p.set_defaults(fn=cmd_severance)

    p = sub.add_parser("capital-gain"); p.add_argument("--gain", type=SIGNED, required=True, help="רווח (או הפסד — שלילי)")
    p.add_argument("--significant", action="store_true")
    p.add_argument("--other-income", type=NONNEG, default=0.0, help="הכנסה חייבת אחרת באותה שנה (למס יסף)")
    p.add_argument("--unlinked-bond", action="store_true", help="אג\"ח/נע\"מ/מילווה/הלוואה לא צמודים — 91(ב)(3): 15%%/20%%")
    year_arg(p, "סף מס יסף 2023–2027")
    p.set_defaults(fn=cmd_capital_gain)

    p = sub.add_parser("cpi"); p.add_argument("--amount", type=NONNEG, required=True)
    p.add_argument("--from-date", required=True); p.add_argument("--to-date", required=True)
    p.set_defaults(fn=cmd_cpi)

    p = sub.add_parser("fixation", help="קיבוע זכויות 161ד")
    year_arg(p, "ברירת מחדל: שנת --fixation-date; שיעורים 2012–2028+ (9א(ז)); תקרה בנתונים: 2012, 2023–2027")
    p.add_argument("--fixation-date", required=True)
    p.add_argument("--eligibility-date", default=None, help="יום הזכאות (גיל פרישה) — לספירת 32 שנה ולהצמדת המענקים ל-1 בינואר של אותה שנה")
    p.add_argument("--grant", action="append", help="מענק פטור שהתקבל: YYYY-MM-DD:סכום (אפשר כמה)")
    p.add_argument("--prior-commutation", type=NONNEG, default=0.0)
    p.add_argument("--capital-exemption", type=NONNEG, default=0.0, help="סכום פטור מבוקש לשימוש הוני")
    p.add_argument("--monthly-pension", type=NONNEG, default=0.0)
    p.add_argument("--ceiling", type=POS, default=None, help="תקרת קצבה מזכה חודשית לשנה שאינה בנתונים (מלוח העזר)")
    p.add_argument("--severance-cap", type=POS, default=None, help="הסכום הפטור המרבי לשנת עבודה 9(7א)(א)(2) לשנה שאינה בנתונים")
    p.set_defaults(fn=cmd_fixation)

    p = sub.add_parser("optimize", help="משכורת חודשית מיטבית לבעל שליטה")
    p.add_argument("--profit", type=NONNEG, required=True); p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--other-income", type=NONNEG, default=0.0); p.add_argument("--step", type=POS, default=500)
    year_arg(p, "מס הכנסה 2023–2027; ב\"ל — נתוני 2026 בלבד (אזהרה)")
    p.set_defaults(fn=cmd_optimize)

    p = sub.add_parser("deadlines", help="חישוב מועדים להשגה/ערעור/דיווח")
    p.add_argument("--type", choices=list(DEADLINE_RULES), required=True)
    p.add_argument("--served", required=True, help="תאריך המצאה בפועל YYYY-MM-DD או DD.MM.YYYY")
    p.add_argument("--document-date", default=None, help="התאריך שעל המסמך (לחישוב שמרני)")
    p.set_defaults(fn=cmd_deadlines)

    p = sub.add_parser("annual", help="חישוב מס שנתי מלא מקובץ JSON")
    p.add_argument("--input", required=True)
    year_arg(p, "גובר על \"year\" בקובץ; נתמכות 2023–2027")
    p.set_defaults(fn=cmd_annual)

    p = sub.add_parser("rent", help="שכירות למגורים — השוואת 3 מסלולים")
    p.add_argument("--monthly-rent", type=NONNEG, required=True); p.add_argument("--other-income", type=NONNEG, default=0.0)
    p.add_argument("--expenses", type=NONNEG, default=0.0); p.add_argument("--depreciation", type=NONNEG, default=0.0)
    p.add_argument("--credit-points", type=NONNEG, default=0.0); p.add_argument("--age60", action="store_true")
    year_arg(p, "מדרגות ותקרת פטור 2023–2027")
    p.set_defaults(fn=cmd_rent)

    p = sub.add_parser("car", help="שווי שימוש ברכב")
    p.add_argument("--price", type=NONNEG, required=True)
    p.add_argument("--type", choices=["regular", "electric", "plugin", "hybrid"], default="regular")
    p.add_argument("--marginal-rate", type=RATE, default=0.35, help="שיעור שולי כשבר (0.35)")
    year_arg(p, "נתוני 2026 בלבד — שנה אחרת מדפיסה אזהרה")
    p.set_defaults(fn=cmd_car)

    p = sub.add_parser("pension", help="הפקדה לפנסיה — עצמאי")
    p.add_argument("--income", type=NONNEG, required=True); p.add_argument("--deposit", type=NONNEG, required=True)
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    year_arg(p, "תקרות 2024–2027; מדרגות 2023–2027")
    p.set_defaults(fn=cmd_pension)

    p = sub.add_parser("retained", help="תוספת 2%% על רווחים שלא חולקו (81ב)")
    p.add_argument("--accumulated", type=NONNEG, required=True, help="רווחים נצברים חייבים בתום השנה הקודמת")
    p.add_argument("--expenses", type=NONNEG, default=0.0); p.add_argument("--avg-expenses", type=NONNEG, default=0.0)
    p.add_argument("--net-assets", type=NONNEG, default=0.0, help="עלות נכסים בניכוי נכסים מיוחדים, הון עצמי והלוואות צד קשור")
    p.add_argument("--dividends", type=NONNEG, default=0.0, help="דיבידנד שחולק בשנת המס")
    p.add_argument("--taxed-dividends", type=NONNEG, default=None, help="דיבידנד ששולם עליו מס (ברירת מחדל = dividends)")
    p.add_argument("--losses", type=NONNEG, default=0.0); p.add_argument("--companies", type=int, default=1)
    p.add_argument("--waivers", type=int, default=0, help="חברות אחיות שוויתרו על חלקן ב-750K (81ג(א)(1))")
    p.add_argument("--exempt-profits", type=NONNEG, default=0.0, help="רווחים נצברים פטורים (81א) — מפעל מועדף/טכנולוגי/תעשייתי וכו'")
    p.add_argument("--prev-excess", type=NONNEG, default=None, help="רווחים עודפים בתום השנה הקודמת (לפטור 81ב(ב)(2)); אם לא הוזן — מודפסת הנחה")
    year_arg(p, "נתוני 2026 בלבד — שנה אחרת מדפיסה אזהרה")
    p.set_defaults(fn=cmd_retained)

    p = sub.add_parser("exit-tax", help="מס יציאה 100א — חלוקה לינארית")
    for f in ("cost", "sale-price"):
        p.add_argument(f"--{f}", type=NONNEG, required=True)
    for f in ("purchase-date", "departure-date", "sale-date"):
        p.add_argument(f"--{f}", required=True)
    p.add_argument("--significant", action="store_true")
    p.set_defaults(fn=cmd_exit)

    p = sub.add_parser("ftc", help="זיכוי ממס זר")
    p.add_argument("--foreign-income", type=NONNEG, required=True); p.add_argument("--foreign-tax", type=NONNEG, required=True)
    p.add_argument("--israeli-rate", type=RATE, required=True)
    p.set_defaults(fn=cmd_ftc)

    p = sub.add_parser("options102", help="אופציות/RSU 102 הוני")
    p.add_argument("--shares", type=NONNEG, required=True); p.add_argument("--exercise-price", type=NONNEG, default=0.0)
    p.add_argument("--sale-price", type=NONNEG, required=True); p.add_argument("--avg-30d-before-grant", type=NONNEG, default=0.0)
    p.add_argument("--public", action="store_true"); p.add_argument("--marginal-rate", type=RATE, default=0.47)
    p.set_defaults(fn=cmd_options102)

    a = ap.parse_args(argv)
    if getattr(a, "taxed_dividends", 0) is None:
        a.taxed_dividends = a.dividends
    out = a.fn(a)
    print(out["markdown"])
    print(footer())
    if a.json:
        print("\n```json\n" + json.dumps(out["result"], ensure_ascii=False, indent=2, default=str) + "\n```")


if __name__ == "__main__":
    main(sys.argv[1:])
