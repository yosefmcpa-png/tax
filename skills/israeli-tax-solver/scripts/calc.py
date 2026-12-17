#!/usr/bin/env python3
"""
מנוע חישובי מס ישראלי — Israeli Tax Solver
==========================================
חישובים דטרמיניסטיים על בסיס scripts/tax_data.json (נתונים מתוארכים).
כל פקודה מדפיסה טבלת Markdown בעברית + JSON (עם --json).

שימוש:
  python calc.py income-tax --income 300000 --credit-points 2.25 [--capital-income 0] [--monthly]
  python calc.py ni --income 25000 --type employee|self-employed [--annual]
  python calc.py ni-nonworker --income 10000 [--annual] [--status regular|retirement-age|old-age-pension|old-age-pension-supplement] [--spouse-pension --income-from-work --exempt-income N --average-wage N]   (345(א), 348(א1),(ב), 351; בריאות 14(ג)(2),(ה))
  python calc.py purchase-tax --price 2500000 --type single|additional [--date DD.MM.YYYY]  (ללא --date — היום, ומודפס הכלל)
  python calc.py purchase-tax-special --kind non-residential|oleh-business|oleh-apartment|gift --price P [--date D] [--apt-type ..] [--entry-date D]   (תקנות 2, 12, 12א, 20, 21)
  python calc.py re-objection --served D [--filed D --docs-complete D --sec82 --declaration D --decision-served D]   (87, 88)
  python calc.py re-exemption --route single|inherit|inherit-public|onetime --sale-value V [--sale-date D --dwelling-since D --other-dwellings none ...]   (49א, 49ב, 49ה, 49ו, 49ז)
  python calc.py shevach --sale-price 3000000 --purchase-price 1200000 --purchase-date 2005-03-01 \
                         --sale-date 2026-06-01 [--deductions 0] [--inflation-amount 0] \
                         [--linear-exempt] [--pre2001-rate 0.47]
  python calc.py salary-vs-dividend --profit 600000 [--credit-points 2.25] [--other-income 0]
  python calc.py severance --grant 400000 --years 12 --last-salary 22000
  python calc.py retirement-grant --grant 400000 --years 12 --last-salary 22000 [--type death] [--other-income 150000] [--spread-years 6]
  python calc.py capital-gain --gain 200000 [--significant] [--other-income 0]
  python calc.py credit-points --resident --woman --parent mother --child 2020 --child 2024 [--family single-custodial --separated]
                         [--aliyah-date D] [--discharge-date D --service-months 24] [--degree first --degree-end-year 2024 --study-years 3]
  python calc.py donation --donations 20000 --taxable-income 300000 [--credit-points 2.25 | --tax T] [--carried 0] [--company]
  python calc.py ftc --mode company-indirect --dividend 100000 --holding 0.3 (--underlying-tax 20000 | --sub-profit 120000 --sub-tax 20000)
  python calc.py ftc-individual --ordinary-income 300000 --foreign-ordinary 60000 --foreign-tax 12000 [--carry-forward N --special-income N --special-rate 0.25 --special-foreign-tax N --lag-months M --non-resident --exempt]   (199–205א, 207ב)
  python calc.py vat-amount --amount 1180 --basis gross --charge-date 2026-03-01   (2, 7)
  python calc.py vat-report --turnover 400000 --period-end 2026-10-31 [--double-entry --rest-days 2026-11-22,...]   (1, 67, 67א, 69א(ז))
  python calc.py vat-input --invoice-date 2026-02-10 --net-amount 8000 --claim-date 2026-09-01 [--allocation-number | --no-allocation-number] [--taxable-use | --no-taxable-use]   (38, 41, 47א)
  python calc.py surtax --taxable-income 1000000 --capital-income 800000 [--year Y]   (121ב)
  python calc.py institution-credit --paid 60000 --taxable-income 200000   (44)
  python calc.py spouse-helper --hours-per-week 30 --months 9 --calc joint   (39)
  python calc.py advances --base-tax 80000 [--expected-tax 120000 --days-late 10]   (175/180)
  python calc.py expenses --refreshments 1000 --gift 300 --mobile 2000 [--landline 5000 --home-main-business] [--car-expenses 40000 --usage-value 12000]
  python calc.py pension --income 300000 --deposit 38412 [--insured-income 0 --employer-deposits 0 --disability-deducted]
  python calc.py study-fund --mode employer|self-employed|withdrawal ...   (3(ה), 17(5א), 9(16א)/(16ב))
  python calc.py withdrawal-3t1 --amount 400000 --credit-balance 100000 --profits yes --distributable-profits 200000   (3(ט1))
  python calc.py loan-3i --principal 1000000 --days 365 --interest-accrued 10000   (3(י) + תקנות שיעור ריבית 2–3)
  python calc.py penalties --mode interest --kind unpaid-tax --amount 100000 --tax-year 2024 --paid-date 2026-06-30   (159א(א), 187(א)(1); גם --mode late-filing / deficit-fine)
  python calc.py pc-62a --total-income 1000000 --service-income 800000 --months 24 --employees 2 [--activity-income .. --activity-taxable ..]   (62א)
  python calc.py residency-days --days-year 190 [--days-prev1 .. --days-prev2 ..]   (1 "תושב ישראל")
  python calc.py olim --status oleh --arrival-date 2026-03-15 [--purchase-date .. --sale-date .. --real-gain ..]   (14, 97(ב), 350א)
  python calc.py wht-payment --kind services|foreign|foreign-dividend --amount 100000 [--books-ok|--no-books-ok --recipient individual --significant-12m]   (164, 170, 191א; תקנות 2)
  python calc.py family-transfer --asset real-estate|other --mode gift|inherit --relation child --date 2026-06-01 --value 3000000 [--donor-cost .. --donor-acq-date .. --apt-type single --no-consideration ..]   (97(א)(5), 88; 62, 4, 4א, 26, 29, 37, 46, 49ו; תקנות מס רכישה 1, 20, 21)
  (shevach: --by-months — חלוקה לינארית לפי חודשים במקום ימים)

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
import math
import sys
from datetime import date, timedelta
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
        if v != v or v in (float("inf"), float("-inf")):
            raise argparse.ArgumentTypeError(f"מספר לא תקין (nan/inf): {x}")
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


def capped_stacked_tax(base: float, extra: float, brackets: list[dict], cap: float) -> float:
    """מס על 'extra' כשלב הגבוה ביותר מעל 'base', כשכל שכבה בשיעור שלא יעלה על cap (91(ב)(1), 125ב, 125ג)."""
    if extra <= 0:
        return 0.0
    _, rows = bracketed(base + extra, brackets)
    return sum(max(0.0, min(r["to"], base + extra) - max(r["from"], base)) * min(r["rate"], cap)
               for r in rows if r["to"] > base)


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
                    year: int | None = None, nonlabor: float = 0.0, age60: bool = False,
                    no_valid_books: bool = False) -> dict:
    """income = הכנסה מיגיעה אישית; nonlabor = הכנסה חייבת שאינה מיגיעה אישית (121(א));
    age60 — השיעורים המופחתים חלים גם על nonlabor (121(ב)(1)); no_valid_books — 121(ב)(2): כל ההכנסה
    (היגיעה והאחרת) לפי לוח 121(א) ללא השיעורים המופחתים (אלא אם age60 ... אינו מועיל: 121(ב)(2) גובר)."""
    yp = year_params(year)
    gross, rows = bracketed(income, yp["brackets"])
    if no_valid_books:
        gross, rows = bracketed(income + nonlabor, nonlabor_brackets(yp["brackets"]))
        income = income + nonlabor
    elif nonlabor > 0:
        gross += nonlabor_tax_fn(income, nonlabor, yp["brackets"], age60)
        income = income + nonlabor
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
    nl = getattr(a, "non_labor_income", 0.0) * (12 if a.monthly else 1)
    r = income_tax_calc(income, a.credit_points, a.capital_income, a.year, nl,
                        getattr(a, "age60", False), getattr(a, "no_valid_books", False))
    income = r["income"]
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
    if nl or getattr(a, "no_valid_books", False):
        md.append("\n_פירוט המדרגות מציג את חלק היגיעה האישית בלבד; הכנסה שאינה מיגיעה אישית / ללא פנקסים קבילים חושבה לפי 121(א), 121(ב)(2)._")
    else:
        md.append("\n**אזהרה:** כל ההכנסה חושבה כהכנסה מיגיעה אישית (שיעורים מופחתים 121(ב)). שכירות/ריבית/הכנסה שאינה מיגיעה אישית — השתמש ב-`--non-labor-income`; ללא פנקסים קבילים — `--no-valid-books` (121(ב)(2)).")
    md.append("\n_הערה: זיכויים נוספים (תרומות 35% לפי סעיף 46, ביטוח חיים/פנסיה סעיף 45א, ילדים, אזור פיתוח, תואר) אינם כלולים — הוסף נקודות/זיכויים לפי הצורך._")
    return {"result": r, "markdown": "\n".join(md)}


# ── national insurance ───────────────────────────────────────────────────
def ni_rates(year: int | None) -> dict:
    """שיעורי ב"ל לשנה: 2026 (הוראת השעה בלוח י') כברירת מחדל; 2027 — הנוסח הקבוע של לוח י' (tax_data history)."""
    h = NI.get("history", {}).get(str(year)) if year else None
    if not h:
        return NI
    merged = json.loads(json.dumps(NI))
    for kind in ("employee", "self_employed"):
        for band in ("reduced", "full"):
            merged[kind][band]["ni"] = h[kind][band]["ni"]
    merged["employer"] = h["employer"]
    return merged


def ni_calc(monthly: float, kind: str, year: int | None = None) -> dict:
    NI = ni_rates(year)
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
    r = ni_calc(monthly, a.type, getattr(a, "year", None))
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
    yr = getattr(a, "year", None)
    w = None if yr and str(yr) in NI.get("history", {}) else only_data_year_warning(yr, "שיעורי ותקרות ביטוח לאומי")
    if yr and str(yr) in NI.get("history", {}):
        w = (f"שנת {yr}: שיעורי ב\"ל לפי {NI['history'][str(yr)]['basis']} סף מופחת ותקרה — ערכי 2026 (מתואמים ב-1 בינואר; לעדכן). "
             + ("שיעורי בעל שליטה (טור 2) — ערכי 2026." if a.type == "controlling" else ""))
    if w:
        md += "\n\n**" + w + "**"
    return {"result": r, "markdown": md}


def ni_nonworker_calc(monthly: float, status: str = "regular", spouse_pension: bool = False,
                      income_from_work: bool = False, average_wage: float | None = None,
                      year: int | None = None) -> dict:
    """ב"ל ובריאות למי שאינו עובד ואינו עובד עצמאי ("מבוטח אחר"), לפי חודש.
    - הכנסה: 345(א) לחוק ב"ל — כל מקורות סעיף 2 לפקודה; הכנסות פטורות לפי 350(א)(6)-(7) מוחרגות על-ידי הקורא.
    - צוק 348(א1): הכנסה שאינה מעבודה ושאינה עולה על 25% מהשכר הממוצע — לא באה בחשבון (ואז 348(ב)).
    - מינימום 348(ב) + לוח י"א פרט 4: 15% מהשכר הממוצע; מקסימום 348(א) + לוח י"א פרט 4→2: 5×הסכום הבסיסי.
    - שיעורים: לוח י' (טור שאינו עובד); status≠regular: 351(ב)/(ג) — פטור מענפים 335(ב),(ה),(ז),(ח),(ט).
    - בריאות: 14(ג)(2) — 5.17% ולא פחות מסכום המינימום; 14(ה)(2) — קצבת אזרח ותיק: סכום קבוע; 14(ה)(1) — עם השלמת הכנסה: סכום המינימום."""
    W = NI["non_worker"]
    aw = average_wage if average_wage is not None else DATA["pension"]["average_wage_monthly_2026"]
    low, cap = NI["reduced_threshold_monthly"], NI["max_insurable_monthly"]
    red_rate, full_rate = W["reduced_ni"], W["full_ni"]
    if year and str(year) in NI.get("history", {}):          # 2027: הנוסח הקבוע (רק סך הכל — אין פירוט ענפים)
        nw = NI["history"][str(year)]["non_worker"]
        red_rate, full_rate = nw["reduced"], nw["full"]
    exempt_branches = status != "regular"
    if exempt_branches:
        if year and str(year) in NI.get("history", {}):
            raise SystemExit("פירוט ענפים (351(ב)/(ג)) זמין לשנת 2026 בלבד — לא ל-" + str(year))
        keep = [k for k in W["branches"] if k not in W["branches_exempt_351_b"]]
        red_rate = sum(W["branches"][k]["reduced"] for k in keep)
        full_rate = sum(W["branches"][k]["full"] for k in keep)
    cliff = W["cliff_pct_of_average_wage"] * aw
    min_income = W["min_income_pct_of_average_wage"] * aw
    cliff_applied = (not income_from_work) and 0 < monthly <= cliff
    counted = 0.0 if cliff_applied else monthly                     # 348(א1)
    base = min(max(counted, min_income), cap)                        # 348(ב), 348(א)
    reduced = min(base, low)
    full = max(0.0, base - low)
    ni = reduced * red_rate + full * full_rate
    if status == "old-age-pension":
        health = W["old_age_health_with_spouse_monthly"] if spouse_pension else W["old_age_health_single_monthly"]   # 14(ה)(2)
        health_rule = "14(ה)(2) — סכום קבוע"
    elif status == "old-age-pension-supplement":
        health, health_rule = W["health_minimum_monthly"], "14(ה)(1) — סכום המינימום"
    else:
        health = max(min(counted, cap) * W["health_rate"], W["health_minimum_monthly"])
        health_rule = "14(ג)(2) — 5.17% ולא פחות מסכום המינימום"
    return {"monthly_income": monthly, "status": status, "average_wage_used": aw, "cliff_threshold": cliff,
            "cliff_applied": cliff_applied, "minimum_income": min_income, "counted_income": counted,
            "insurable": base, "ni_rate_reduced": red_rate, "ni_rate_full": full_rate,
            "ni": ni, "health": health, "health_rule": health_rule, "total": ni + health}


def cmd_ni_nonworker(a) -> dict:
    monthly = a.income / 12 if a.annual else a.income
    r = ni_nonworker_calc(monthly, a.status, a.spouse_pension, a.income_from_work, a.average_wage, getattr(a, "year", None))
    rows = [
        ("הכנסה חודשית חייבת בדמי ביטוח (345(א), אחרי הוצאות ישירות)", ils(monthly)),
        ("הכנסה פטורה לפי 350 (לא נכללה)", ils((a.exempt_income / 12) if a.annual else a.exempt_income)),
        (f"סף 'צוק' 348(א1) — 25% מהשכר הממוצע ({ils(r['average_wage_used'])})", ils(r["cliff_threshold"])),
        ("הוחל 'צוק' (ההכנסה לא באה בחשבון)", "כן" if r["cliff_applied"] else "לא"),
        ("הכנסה מזערית — לוח י\"א פרט 4 (15% מהשכר הממוצע)", ils(r["minimum_income"])),
        ("הכנסה מבוטחת (מזערית ≤ … ≤ תקרה)", ils(r["insurable"])),
        ("שיעור ב\"ל — על החלק המופחת / העליון", f"{pct(r['ni_rate_reduced'])} / {pct(r['ni_rate_full'])}"),
        ("דמי ביטוח לאומי", ils(r["ni"])),
        (f"דמי ביטוח בריאות ({r['health_rule']})", ils(r["health"])),
        ("**סה\"כ חודשי**", f"**{ils(r['total'])}**"),
        ("סה\"כ שנתי", ils(r["total"] * 12)),
    ]
    md = table(rows, "ביטוח לאומי ובריאות — מי שאינו עובד ואינו עובד עצמאי")
    missing = ["מעמד: האם הלקוח באמת אינו 'עובד' ואינו 'עובד עצמאי' (סעיף 1 לחוק ב\"ל: 20 שעות בשבוע, או הכנסה ≥ 50% מהשכר הממוצע, או 12 שעות + לוח א')?",
               "גיל ומין (גיל פרישה / 70 / לוח א'1), האם משולמת קצבת אזרח ותיק ואם עם השלמת הכנסה, ובן/בת זוג מקבל/ת קצבה (351, 14(ה))",
               "פירוט מקורות ההכנסה: אילו מהם פטורים לפי 350(א)(6)-(7) (דיבידנד 125ב, ריבית 125ג, שכירות 122/122א, פטורה ממס)? ההכנסה שהוזנה צריכה לכלול רק את החייבת",
               "האם ההכנסה היא הכנסה מעבודה (אז 348(א1) לא חל) והאם קיימת עקרת בית/קטין/אחר הפטור מבריאות (14(ז))",
               "האם ההכנסה שווה בין החודשים — 348(א1) אינו קובע אם הסף חודשי או שנתי; החישוב על ממוצע חודשי (שנתי÷12)"]
    md += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {m}" for m in missing)
    notes = ["השכר הממוצע לא מופיע בנוסח חוק הביטוח הלאומי שבספרייה; הערך 13,769 ₪ נלקח מהערת העורך לסעיף 47 לפקודה (tax_data pension) — לאמת מול הודעת ב\"ל; ניתן לעקוף ב-`--average-wage`.",
             "שיעור בריאות מופחת (3.23%, 14(ו1)) לא הוחל: הסעיף אינו מנה את מי שאינו עובד ואינו עצמאי — לאמת.",
             "סכומי הבריאות הקבועים (123 / 237 / 340 ₪) — הערות עורך (2026), מתעדכנים כקצבאות — לאמת."]
    if a.status != "regular":
        notes.append("351(ב)/(ג): פטור מענפי 335(ב),(ה),(ז),(ח),(ט) — נותר ענף תאונות (335(ד)); שיוך שורות לוח י' לסעיפי 335 הוא פרשנות — לאמת.")
    w = only_data_year_warning(getattr(a, "year", None), "הסכומים והשכר הממוצע") if not (getattr(a, "year", None) and str(a.year) in NI.get("history", {})) else \
        f"שנת {a.year}: שיעורי ב\"ל — הנוסח הקבוע (history); הסף, התקרה והשכר הממוצע — ערכי 2026 (לעדכן)."
    if w:
        notes.append(w)
    md += "\n\n" + "\n".join(f"_{n}_" for n in notes)
    r["missing_facts"], r["notes"] = missing, notes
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


# ── D19-F05: מס רכישה — מקרים מיוחדים (תקנות 2, 12, 12א, 20, 21 לתקנות מס רכישה) ─────────
def _rest_roll(d: date) -> date:
    """חוק הפרשנות 10(ג): מועד אחרון שחל בשבת עובר ליום ראשון (חגים — לא נבדקו)."""
    return d + timedelta(days=1) if d.weekday() == 5 else d


def purchase_tax_special_calc(kind: str, price: float, d: date, apt_type: str | None = None, land_with_plan: bool = False,
                              spouse_cohabiting: bool = False, entry_date: date | None = None,
                              date_assumed: bool = False) -> dict:
    """kind: non-residential | oleh-business | oleh-apartment | gift. d = יום המכירה (חתימת החוזה)."""
    py = purchase_period_year(d)
    notes, missing, steps, warns = [], [], [], []
    tax, refund = 0.0, 0.0
    eligible = True
    if date_assumed:
        warns.append("לא הוזן --date — הונח היום; יש להזין את יום המכירה בפועל")

    def window(label: str) -> None:
        nonlocal eligible
        # תקנה 12(ב) (חלה גם ב-12א(א) "בתוך התקופה הקבועה בתקנה 12(ב)"): מתחילה שנה לפני הכניסה לישראל לראשונה
        # ומסתיימת שבע שנים לאחר מכן; שנות שירות חובה/אזרחי אינן נמנות.
        if entry_date is None:
            missing.append(f"תאריך כניסה לישראל לראשונה כעולה (--entry-date) — {label} מותנית ברכישה בין שנה לפני הכניסה לשבע שנים אחריה "
                           "(12(ב)); שנות שירות חובה/אזרחי אינן נמנות — האם היה שירות כזה?")
            return
        lo, hi = _add_months(entry_date, -12), _add_months(entry_date, 84)
        if not (lo <= d <= hi):
            warns.append(f"יום המכירה {d.strftime('%d.%m.%Y')} מחוץ לחלון 12(ב) ({lo.strftime('%d.%m.%Y')}–{hi.strftime('%d.%m.%Y')}) "
                         "— ההטבה לא חלה, אלא אם יש שנות שירות חובה/אזרחי שאינן נמנות (יש לבדוק)")
            eligible = False

    if kind == "non-residential":
        rate = RE["purchase_tax_non_residential"]                      # תקנה 2(1)
        tax = price * rate
        steps.append(("שיעור — מכירת זכות במקרקעין שאינה דירת מגורים (תקנה 2(1))", pct(rate)))
        if land_with_plan:
            refund = tax / 6                                            # תקנה 2(1א): שישית
            steps.append(("החזר מותנה — שישית ממס הרכישה (תקנה 2(1א))", ils(refund)))
            missing.append("2(1א): האם התקבל היתר לבניית דירת מגורים אחת לפחות תוך 24 חודשים מיום המכירה, והאם המס לא הותר בניכוי לפי הפקודה? "
                           "(ההחזר מותנה בשניהם; חלות הוראות 103א)")
        notes.append("תקנה 2(1): 6% חל גם על פעולה באיגוד מקרקעין, למעט בניין/חלק ממנו שהוא דירת מגורים; דירת מגורים — לפי 9(ג1ג).")
        missing.append("האם הנכס אינו 'דירת מגורים' כהגדרתה בסעיף 9 (בניין/חלק ממנו שנועד לשמש למגורים; קבוצת רכישה — 9(ג) 'דירת מגורים'(2))?")
    elif kind == "oleh-business":
        ob = RE["purchase_tax_oleh_business"]
        thr = ob["threshold_by_year"].get(str(py))
        if thr is None:
            raise SystemExit(f"אין סכום 12(ב) לתקופת הסכומים {py} ב-tax_data.json (קיים 2022–2027) — יש לאמת מול הודעת המנהל לפי 9(ג2)/12(ו)")
        window("תקנה 12(ב)")
        low = min(price, thr) * ob["rate_up_to_threshold"]
        high = max(0.0, price - thr) * ob["rate_above_threshold"]
        tax = low + high
        steps += [(f"עד {ils(thr)} (תקופת הסכומים {py}) — {pct(ob['rate_up_to_threshold'])} (12(ב))", ils(low)),
                  (f"העולה על {ils(thr)} — {pct(ob['rate_above_threshold'])} (12(ב))", ils(high))]
        notes += ["12(ב): חל רק על בית עסק, לרבות משק חקלאי, שישמש לעסק של העולה או קרובו; פעם אחת בלבד (12(ד)); בני זוג — כאילו רכש העולה בלבד (12(ג)).",
                  "הסכום הנקוב מתעדכן לפי 9(ג2) (12(ו)); 2024–2027: 1,988,090 ₪ לפי הנוסח."]
        missing += ["האם הנכס בית עסק/משק חקלאי שישמש לעסק העולה או קרובו (ולא דירת מגורים — לה חלה 12א)?",
                    "האם כבר נוצלה ההטבה פעם אחת (12(ד))? האם העולה עומד בהגדרת 12(א)(1) (אשרת/תעודת עולה או א1)?"]
        if not eligible:
            tax_reg, _ = bracketed(price, [{"up_to": None, "rate": RE["purchase_tax_non_residential"]}])
            steps.append(("לעומת זאת — מס רגיל 6% (2(1)) אם ההטבה לא חלה", ils(tax_reg)))
    elif kind == "oleh-apartment":
        r = purchase_tax_rule("single", d)
        br = r["brackets"]
        a_amt, d_amt, e_amt = br[0]["up_to"], br[2]["up_to"], br[3]["up_to"]   # 9(ג1ג)(3)(א),(ד)-תחתון,(ה)
        warns += r["warnings"]
        window("תקנה 12א")
        reg_tax, _ = bracketed(price, br)
        if price > e_amt:
            eligible = False
            warns.append(f"שווי הזכות {ils(price)} עולה על {ils(e_amt)} (9(ג1ג)(3)(ה)) — תקנה 12א(ג): ההטבה אינה חלה; חל המס הרגיל לפי 9(ג1ג)")
            tax = reg_tax if r["key"] == "single" else bracketed(price, RE["purchase_tax_additional_apartment"])[0]
            steps.append(("מס רגיל (9(ג1ג)) — ההטבה אינה חלה", ils(tax)))
        else:
            t2 = max(0.0, min(price, d_amt) - a_amt) * 0.005
            t3 = (bracketed(price, br)[0] - bracketed(d_amt, br)[0]) if price > d_amt else 0.0
            tax = t2 + t3
            steps += [(f"עד {ils(a_amt)} (9(ג1ג)(3)(א)) — 0% (12א(א)(1))", ils(0)),
                      (f"{ils(a_amt)}–{ils(d_amt)} — 0.5% (12א(א)(2))", ils(t2)),
                      (f"מעל {ils(d_amt)} — המדרגות הקבועות ב-9(ג1ג)(3) (12א(א)(3))", ils(t3))]
            steps.append(("לעומת זאת — מס רגיל לדירה יחידה ללא הטבה", ils(reg_tax)))
        notes += ["12א: ההטבה מותנית בהתקיים 9(ג1ג)(2)(א) או (ב) (דירה יחידה / משפר דיור) וברכישה בחלון 12(ב); פעם אחת בלבד (12א(ב)); בני זוג — 12(ג) בשינויים המחויבים (12א(ד)).",
                  f"פירוש: 'הסכום המזערי הנקוב ב-(ד)' נקרא כגבול התחתון של פסקה (ד) ({ils(d_amt)}) — לאמת מול רו\"ח/נבו; "
                  f"'הסכום הנקוב ב-(ה)' ל-12א(ג) נקרא {ils(e_amt)}.",
                  "דירה בבנייה: תקופת הבנייה אינה נמנית בחלון 'שנה לפני הכניסה' בתנאים (עד 3 שנים מהרכישה לכניסה; אישור עולה בתוך שנה מהרכישה) — 12א(א) רישה."]
        missing += ["האם מתקיים 9(ג1ג)(2): הדירה היא דירתו היחידה של העולה (וקבוצת הרוכש — בן זוג וילדים עד 18 נספרים כרוכש אחד, 9(ג1ג)(4)(ג)) או שימכור את הדירה היחידה הקודמת בתוך 24 חודשים?",
                    "האם כבר נוצלה ההטבה (12א(ב))? האם הדירה נרכשה בשלבי בנייה (12א(א))?"]
    elif kind == "gift":
        if spouse_cohabiting and apt_type in ("single", "additional"):
            tax = 0.0
            steps.append(("מכירת דירת מגורים ללא תמורה לבן זוג המתגורר עמו בדירה — פטור (תקנה 21)", ils(0)))
            missing.append("האם בן הזוג מתגורר יחד עם המוכר בדירה (בפועל)? האם המכירה ללא תמורה כלל (כולל חלוקת חוב/משכנתה)?")
        else:
            if apt_type in ("single", "additional"):
                rr = purchase_tax_rule(apt_type, d)
                reg, _ = bracketed(price, rr["brackets"])
                warns += rr["warnings"]
                steps.append((f"מס רכישה רגיל — {rr['rule']}", ils(reg)))
            elif apt_type == "non-residential":
                reg = price * RE["purchase_tax_non_residential"]
                steps.append(("מס רכישה רגיל — 6% (2(1))", ils(reg)))
            else:
                raise SystemExit("gift: יש לציין --apt-type single|additional|non-residential (סיווג הנכס אצל המקבל) — המס הרגיל תלוי בו; לא ננחש")
            tax = reg / 3                                              # תקנה 20: שליש
            steps.append(("שליש ממס הרכישה הרגיל (תקנה 20)", ils(tax)))
            if spouse_cohabiting:
                notes.append("--spouse-cohabiting לא הוחל: תקנה 21 חלה על דירת מגורים בלבד; בנכס אחר — תקנה 20 (שליש).")
        missing += ["האם המכירה ללא תמורה כלל, מיחיד, ל'קרוב' לפי תקנה 1 (בן זוג — כולל מי שהיה בן זוג בששת החודשים שקדמו, הורה, צאצא, בן זוגו של צאצא, אח/אחות)?",
                    "סיווג הנכס אצל המקבל (דירה יחידה/נוספת/לא למגורים) — נקבע לפי נתוני המקבל (9(ג1ג)(2),(4))",
                    "האם קיימת משכנתה/חוב שמועבר עם הנכס (תמורה?) — אם כן, אין 'ללא תמורה' בחלקו"]
        notes.append("ההקלה כאן היא במס רכישה בלבד (תקנות 20–21); חבות במס שבח על העברה ללא תמורה — לבדוק בנפרד (ראו references/real-estate.md פרק 6).")
    else:
        raise SystemExit(f"kind לא מוכר: {kind}")
    net = tax - refund
    return {"kind": kind, "price": price, "date": d.isoformat(), "period_year": py, "tax": tax, "refund_if_conditions": refund,
            "net_after_refund": net, "eligible": eligible, "steps": steps, "notes": notes, "warnings": warns,
            "missing_facts": missing}


def cmd_purchase_tax_special(a) -> dict:
    explicit = bool(getattr(a, "date", None))
    d = parse_date(a.date) if explicit else date.today()
    entry = parse_date(a.entry_date) if getattr(a, "entry_date", None) else None
    r = purchase_tax_special_calc(a.kind, a.price, d, a.apt_type, a.land_with_plan, a.spouse_cohabiting, entry, not explicit)
    label = {"non-residential": "נכס שאינו דירת מגורים", "oleh-business": "עולה — בית עסק/משק חקלאי (12)",
             "oleh-apartment": "עולה — דירת מגורים (12א)", "gift": "מכירה ללא תמורה לקרוב (20–21)"}[a.kind]
    rows = [("שווי הזכות", ils(a.price)), ("יום המכירה", d.strftime("%d.%m.%Y")), *r["steps"],
            ("**סה\"כ מס רכישה**", f"**{ils(r['tax'])}**")]
    if r["refund_if_conditions"]:
        rows.append(("מס נטו אם יתקיימו תנאי ההחזר", ils(r["net_after_refund"])))
    md = table(rows, f"מס רכישה — {label}")
    if r["warnings"]:
        md += "\n\n" + "\n".join(f"**⚠️ {w}**" for w in r["warnings"])
    if r["notes"]:
        md += "\n\n**הערות:**\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    return {"result": r, "markdown": md}


# ── D19-F05: ציר זמן השגה וערר — מיסוי מקרקעין (87, 88) ──────────────────────────────────
def re_objection_calc(served: date, filed: date | None = None, docs_complete: date | None = None, sec82: bool = False,
                      declaration: date | None = None, decision_served: date | None = None) -> dict:
    """87(א) השגה — 30 יום מהמצאת השומה; 87(ד) החלטה — 8 חודשים מהמצאת ההשגה או 30 יום מאישור השלמת מסמכים, לפי המאוחר
    (הארכה מנומקת עד שנה); 87(ה) שומה לפי 82 — 12 חודשים מקבלת ההצהרה המפורטת; 87(ו) אי-מתן החלטה במועד = השגה התקבלה;
    88 — ערר תוך 30 יום מהמצאת ההחלטה."""
    out: dict = {"missing_facts": [], "notes": [], "warnings": []}
    obj_dl = _rest_roll(served + timedelta(days=DATA["procedures"].get("real_estate_objection_days", 30)))
    out["objection_deadline"] = obj_dl.isoformat()                         # 87(א); 10(א) לחוק הפרשנות: יום ההמצאה לא נמנה
    if filed:
        out["objection_late"] = filed > obj_dl
        if filed > obj_dl:
            out["warnings"].append("ההשגה הוגשה אחרי 30 היום — נדרשת הארכת מועד לפי 87(א) (נעדר מן הארץ/חולה/סיבה סבירה אחרת) והוכחה למנהל")
    if sec82:
        if declaration is None:
            out["missing_facts"].append("מועד קבלת ההצהרה המפורטת לפי 73 (87(ב),(ה)) — נדרש לספירת 12 החודשים")
        else:
            due = _rest_roll(_add_months(declaration, 12))
            out["decision_due"] = due.isoformat()
            out["decision_rule"] = "87(ה): 12 חודשים מיום קבלת ההצהרה המפורטת (שומה לפי 82)"
            out["decision_due_extended_max"] = None
            out["notes"].append("87(ה) אינו מזכיר הארכה (ההארכה שב-87(ד) — 'על אף האמור' ב-(ה)); יש לאמת אם ניתן להאריך.")
        out["notes"].append("87(ב): השגה על שומה לפי 82 — רק הצהרה מפורטת לפי 73 נחשבת כהשגה.")
    elif filed:
        d8 = _add_months(filed, 8)
        base = d8
        out["decision_rule"] = "87(ד): המאוחר מבין 8 חודשים מהמצאת ההשגה ל-30 יום מאישור המנהל כי הומצאו כל המסמכים"
        if docs_complete:
            d30 = docs_complete + timedelta(days=30)
            base = max(d8, d30)
            out["docs_30d"] = d30.isoformat()
        else:
            out["missing_facts"].append("האם ומתי אישר המנהל שהומצאו כל המסמכים והפרטים הנדרשים (87(ד))? אם אישר מאוחר — המועד נדחה (30 יום מהאישור)")
        due = _rest_roll(base)
        out["decision_due"] = due.isoformat()
        out["decision_due_8m"] = d8.isoformat()
        ext = _rest_roll(_add_months(filed, 12))
        out["decision_due_extended_max"] = ext.isoformat()
        out["notes"].append("87(ד): המנהל רשאי מטעמים מיוחדים להאריך עד תום שנה מהמצאת ההשגה — יש לבדוק אם ניתנה הודעת הארכה בכתב ומנומקת.")
    else:
        out["missing_facts"].append("מועד הגשת/המצאת ההשגה (87(ד)) — נדרש לחישוב מועד ההחלטה")
    if out.get("decision_due"):
        out["deemed_accepted_from"] = (date.fromisoformat(out["decision_due"]) + timedelta(days=1)).isoformat()
        out["notes"].append("87(ו): לא ניתנה החלטה במהלך התקופה (לרבות תקופה שהוארכה כדין) — ההשגה נחשבת כמתקבלת. אין להסתמך על כך בלי לאמת "
                            "שלא ניתנה הארכה ושההשגה הוגשה כדין והמצאתה הוכחה.")
    if decision_served:
        a_dl = _rest_roll(decision_served + timedelta(days=DATA["procedures"].get("real_estate_appeal_committee_days", 30)))
        out["appeal_deadline"] = a_dl.isoformat()                          # 88
        if out.get("decision_due"):
            out["decision_after_due"] = decision_served > date.fromisoformat(out["decision_due"])
    else:
        out["notes"].append("88: ערר לוועדת ערר — 30 יום מיום שנמסרה ההחלטה; יש להזין --decision-served לחישוב המועד.")
    out["notes"].append("ימי חג/שבתון על פי חיקוק שחלים בסוף התקופה לא נבדקו (אין לוח חגים); שבת הועברה ליום ראשון (10(ג) לחוק הפרשנות). "
                        "הספירה בחודשים — חודשים לוחיים; לאמת מול נבו.")
    return out


def cmd_re_objection(a) -> dict:
    p = lambda s: parse_date(s) if s else None
    r = re_objection_calc(p(a.served), p(a.filed), p(a.docs_complete), a.sec82, p(a.declaration), p(a.decision_served))
    f = lambda iso: (lambda d: f"{d.strftime('%d.%m.%Y')} (יום {HEB_DAYS[d.weekday()]})")(date.fromisoformat(iso))
    rows = [("השגה — מועד אחרון (87(א))", f(r["objection_deadline"]))]
    if r.get("decision_due"):
        rows.append((f"החלטת המנהל — מועד אחרון ({r['decision_rule'].split(':')[0]})", f(r["decision_due"])))
    if r.get("decision_due_extended_max"):
        rows.append(("החלטה — מקסימום עם הארכה מנומקת (87(ד))", f(r["decision_due_extended_max"])))
    if r.get("deemed_accepted_from"):
        rows.append(("חזקת קבלת ההשגה (87(ו)) — מהיום", f(r["deemed_accepted_from"])))
    if r.get("appeal_deadline"):
        rows.append(("ערר לוועדת ערר (88)", f(r["appeal_deadline"])))
    md = table(rows, "ציר זמן השגה וערר — מיסוי מקרקעין").replace("| פריט | סכום |", "| אירוע | מועד |")
    if r["warnings"]:
        md += "\n\n" + "\n".join(f"**⚠️ {w}**" for w in r["warnings"])
    md += "\n\n**הערות:**\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — יש לשאול (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    return {"result": r, "markdown": md}


# ── shevach (capital gains on real estate), linear ──────────────────────
D2001 = date(2001, 11, 7)
D2012 = date(2012, 1, 1)
D2014 = date(2014, 1, 1)


# ── D20-F05: פטורי מקרקעין — דירת מגורים, ירושה, 49א–49ז (חוק מיסוי מקרקעין) ─────────────────
def _tri_all(items: list) -> bool | None:
    """הצטברות תנאים: False אם אחד מהם נכשל; None אם אחד לא ידוע; אחרת True."""
    if any(i is False for i in items):
        return False
    if any(i is None for i in items):
        return None
    return True


def _parse_other_dwellings(spec: str | None, sale: date | None) -> tuple[bool | None, list[str], list[str], list[str]]:
    """פענוח --other-dwellings לפי חזקות 49ג/49ד. מחזיר (האם דירה יחידה, פירוט, עובדות חסרות, הערות).
    אסימונים: none | replacement=DATE (49ג(1)) | protected (49ג(2)) | share=F (49ג(3)) | inh-share=F (49ג(3) ירושה)
    | inherited-49b5 (49ג(4)) | assoc=F, assoc-inh=F (49ד) | other."""
    if spec is None:
        return None, [], ["האם בבעלות המוכר (בישראל ובאזור) דירת מגורים נוספת על הנמכרת? פרט כל דירה: נרכשה כתחליף (תאריך)? שכירות מוגנת לפני 1.1.1997? "
                          "חלק בה (שליש/מחצית בירושה)? התקבלה בירושה בתנאי 49ב(5)(א),(ב)? בבעלות איגוד (49ד)? — 49ב(2), 49ג, 49ד (--other-dwellings)"], []
    detail, missing, notes = [], [], []
    counted = False
    spec = spec.strip()
    if spec in ("", "none"):
        return True, ["אין דירה נוספת"], [], []
    for tok in [t.strip() for t in spec.split(",") if t.strip()]:
        k, _, v = tok.partition("=")
        if k == "replacement":
            if not v:
                raise SystemExit("--other-dwellings: replacement דורש תאריך רכישה (replacement=YYYY-MM-DD)")
            if sale is None:
                missing.append("יום המכירה (--sale-date) — נדרש לבדיקת חלון 24 החודשים של 49ג(1)")
                continue
            pd_ = parse_date(v)
            if _add_months(sale, -24) <= pd_ <= sale:
                detail.append(f"דירה חלופית שנרכשה {pd_:%d.%m.%Y} — בתוך 24 החודשים שקדמו למכירה, אינה נספרת (49ג(1))")
                notes.append("49ג(1): נדרש שנרכשה 'כתחליף' לדירה הנמכרת — לאמת עובדתית שהיא תחליף")
            else:
                detail.append(f"דירה שנרכשה {pd_:%d.%m.%Y} — מחוץ ל-24 החודשים שקדמו למכירה, נספרת (49ג(1))")
                counted = True
        elif k == "protected":
            detail.append("דירה בשכירות מוגנת לפני 1.1.1997 — אינה נספרת (49ג(2))")
        elif k in ("share", "inh-share"):
            f = float(v)
            cap = 1 / 2 if k == "inh-share" else 1 / 3
            if f <= cap + 1e-12:
                detail.append(f"חלק {f:g} בדירה{' שנתקבלה בירושה' if k == 'inh-share' else ''} (עד {'מחצית' if k == 'inh-share' else 'שליש'}) — אינו נספר (49ג(3))")
            else:
                detail.append(f"חלק {f:g} בדירה — מעל {'מחצית' if k == 'inh-share' else 'שליש'}, נספר (49ג(3))")
                counted = True
        elif k == "inherited-49b5":
            detail.append("דירה שנתקבלה בירושה בתנאי 49ב(5)(א),(ב) — אינה נספרת (49ג(4))")
        elif k in ("assoc", "assoc-inh"):
            f = float(v)
            cap = 1 / 2 if k == "assoc-inh" else 1 / 3
            if f > cap + 1e-12:
                detail.append(f"דירה באיגוד, חלק {f:g} (מעל {'מחצית' if k == 'assoc-inh' else 'שליש'}) — נחשבת דירה נוספת (49ד)")
                notes.append("49ד: אינה נספרת אם הדירה לא הושכרה בשכירות מוגנת לפני 1.1.1997 או שהיא מלאי עסקי של האיגוד — לאמת")
                counted = True
            else:
                detail.append(f"דירה באיגוד, חלק {f:g} — אינו עולה על {'מחצית' if k == 'assoc-inh' else 'שליש'}, אינה נספרת (49ד)")
        elif k == "other":
            detail.append("דירה נוספת שאינה בגדר חזקות 49ג/49ד — נספרת")
            counted = True
        else:
            raise SystemExit(f"--other-dwellings: אסימון לא מוכר '{tok}' (none, replacement=DATE, protected, share=F, inh-share=F, inherited-49b5, assoc=F, assoc-inh=F, other)")
    if missing:
        return (False if counted else None), detail, missing, notes
    return (not counted), detail, [], notes


def _gift_check(a, sale: date | None, missing: list, warns: list, notes: list) -> tuple[bool | None, str]:
    """49ו — דירה שנתקבלה במתנה: אין פטור עד חלוף 4 שנים (לא התגורר) / 3 שנים (התגורר דרך קבע). מחזיר (ok, פירוט)."""
    g = getattr(a, "received_by_gift", None)
    if g is None:
        missing.append("האם הדירה התקבלה במתנה — או שהמוכר קיבל 50% לפחות ממחירה במתנה בתוך 3 השנים שקדמו לרכישה? (49ו(א),(ג)(1); --received-by-gift)")
        return None, "49ו — לא ידוע אם התקבלה במתנה"
    if not g:
        return True, "49ו — הדירה לא התקבלה במתנה (ולא 50% ממחירה) — הסייג אינו חל"
    since = parse_date(a.owner_since) if getattr(a, "owner_since", None) else None
    if since is None:
        missing.append("מועד שבו נעשה המוכר בעל הדירה שנתקבלה במתנה (--owner-since; ברכישה במימון מתנה — מועד הרכישה, יש לאמת) — 49ו(א)")
    if a.lived_regularly is None:
        missing.append("האם הדירה שימשה דרך קבע למגוריו של המוכר, ומאיזה מועד (--lived-regularly, --lived-since)? — 49ו(א)(1) מול (2)")
    births = [parse_date(x) for x in (getattr(a, "birth_date", None), getattr(a, "spouse_birth_date", None)) if x]
    if sale is None or since is None or a.lived_regularly is None:
        return None, "49ו — חסרות עובדות"
    if a.lived_regularly:
        lived = parse_date(a.lived_since) if getattr(a, "lived_since", None) else None
        if lived is None:
            missing.append("מועד תחילת מגורי הקבע (--lived-since) — 49ו(א)(2): 3 שנים מיום שהחל לגור בה דרך קבע בהיותו בעלה")
            return None, "49ו — חסר מועד מגורים"
        start, years = max(since, lived), 3
        cite = "49ו(א)(2)"
    else:
        start, years = since, 4
        cite = "49ו(א)(1)"
    if births:
        older = min(births)                       # 49ו(ג)(2): בבעלות משותפת לבני זוג — גילו של המבוגר
        if len(births) == 2:
            notes.append("49ו(ג)(2): בבעלות משותפת של בני זוג — נלקח גילו של המבוגר מביניהם")
        if _add_months(older, 216) > start:        # 49ו(ב): קיבל לפני שמלאו לו 18 — המניין מיום שמלאו לו 18
            start = _add_months(older, 216)
            notes.append(f"49ו(ב): קבלה לפני גיל 18 — המניין מיום {start:%d.%m.%Y}")
    end = _add_months(start, years * 12)
    if sale > end:
        return True, f"{cite} — חלפו {years} שנים (עד {end:%d.%m.%Y}), הסייג אינו חוסם"
    if sale == end:
        warns.append(f"49ו: יום המכירה חופף ליום חלוף {years} השנים ({end:%d.%m.%Y}) — 'עד שיחלפו' — יום גבול, יש לאמת; לא נקבע")
        return None, f"{cite} — יום גבול"
    return False, f"{cite} — לא חלפו {years} שנים (חולפות {end:%d.%m.%Y}); אין פטור בפרק עד אז"


def re_exemption_calc(a) -> dict:
    """בדיקת זכאות לפטור ממס שבח בדירת מגורים (49א, 49ב(2),(5),(6), 49ה, 49ו) וחישוב חלק פטור/חייב (49א(א1), 49ה(א1), 49ז).
    אינה מנחשת: עובדה שלא הוזנה — עובדה חסרה, והתוצאה None (לא ידוע)."""
    route = a.route
    V = a.sale_value
    sale = parse_date(a.sale_date) if getattr(a, "sale_date", None) else None
    X = RE["exemptions_49"]
    ceiling = float(RE["shevach_single_apartment_exemption_ceiling"])
    missing, warns, notes, steps, checks = [], [], [], [], []

    def chk(name: str, ok: bool | None, cite: str, ask: str | None = None) -> None:
        checks.append({"check": name, "ok": ok, "cite": cite})
        if ok is None and ask:
            missing.append(f"{ask} — {cite}")

    # תנאי סף — 49א(א): תושב (או תושב חוץ ללא דירה בארצו), מכירת כל הזכויות, בקשה בהצהרה לפי 73, דירת מגורים מזכה
    if a.resident is False:
        chk("תושב חוץ — אישור שלטונות המס בארץ התושבות שאין לו דירה", a.foreign_cert, "49א(א)",
            "תושב חוץ: האם המציא אישור משלטונות המס במדינת תושבותו שאין לו שם דירת מגורים? (--foreign-cert)")
    else:
        chk("תושב ישראל", a.resident, "49א(א)", "האם המוכר תושב ישראל? אם תושב חוץ — --no-resident ואישור (--foreign-cert) (--resident)")
    chk("מכירת כל הזכויות בדירה המזכה", a.all_rights, "49א(א)", "האם נמכרות כל זכויות המוכר בדירה? (--all-rights)")
    chk("בקשה לפטור במועד הצהרת 73", a.request_in_declaration, "49א(א)",
        "האם הוגשה/תוגש בקשה לפטור במועד הגשת ההצהרה לפי סעיף 73? (--request-in-declaration)")
    chk("דירת מגורים מזכה (בעיקרה למגורים 4/5 מהתקופה או 4 השנים האחרונות)", a.qualifying, "סעיף 1 'דירת מגורים מזכה'",
        "האם הדירה שימשה בעיקרה למגורים ב-4/5 מתקופת השבח או ב-4 השנים שקדמו למכירה (תקופה ללא שימוש נחשבת מגורים)? (--qualifying)")
    gift_ok, gift_msg = _gift_check(a, sale, missing, warns, notes)
    chk(gift_msg, gift_ok, "49ו")

    exempt_if = 0.0              # הפטור (בשקלים) אם כל התנאים יתקיימו
    pct_note = ""

    if route == "single":
        since = parse_date(a.dwelling_since) if a.dwelling_since else None
        if since is None or sale is None:
            chk("בעלות 18 חודשים לפחות מיום שהיתה לדירת מגורים", None, "49ב(2)",
                "מאיזה יום הדירה היא 'דירת מגורים' ויום המכירה? (--dwelling-since, --sale-date)")
        else:
            months = X["single_apartment_49b2_ownership_months"]
            ok18 = sale >= _add_months(since, months)
            chk(f"בעלות {months} חודשים לפחות (מ-{since:%d.%m.%Y}; מלאים ב-{_add_months(since, months):%d.%m.%Y})", ok18, "49ב(2)")
        les = a.last_exempt_sale
        if les is None:
            chk("לא נמכרה דירה אחרת בפטור לפי 49ב(2) ב-18 החודשים שקדמו", None, "49ב(2)",
                "האם מכר ב-18 החודשים שקדמו למכירה דירת מגורים אחרת בפטור לפי 49ב(2)? (--last-exempt-sale DATE, או none)")
        elif les.strip().lower() == "none":
            chk("לא נמכרה דירה אחרת בפטור לפי 49ב(2) ב-18 החודשים שקדמו", True, "49ב(2)")
        elif sale is None:
            chk("חלון 18 החודשים מהמכירה הקודמת", None, "49ב(2)", "יום המכירה (--sale-date)")
        else:
            prior = parse_date(les)
            lo = _add_months(sale, -X["single_apartment_49b2_cooling_months"])
            inwin = lo <= prior <= sale
            if prior == lo:
                warns.append(f"49ב(2): המכירה הקודמת חלה ביום הגבול של חלון 18 החודשים ({lo:%d.%m.%Y}) — נספרה כבתוך החלון; יש לאמת")
            chk(f"מכירה קודמת בפטור 49ב(2) ב-{prior:%d.%m.%Y} — {'בתוך' if inwin else 'מחוץ ל'}חלון 18 החודשים (מ-{lo:%d.%m.%Y})", not inwin, "49ב(2)")
        only, detail, miss, nts = _parse_other_dwellings(a.other_dwellings, sale)
        chk("דירתו היחידה בישראל ובאזור (בהתחשב בחזקות 49ג, 49ד): " + ("; ".join(detail) if detail else "טרם נבדק"), only, "49ב(2); 49ג; 49ד")
        missing.extend(miss); notes.extend(nts)
        if any(t.strip().split("=")[0] in ("protected", "share", "inh-share") for t in (a.other_dwellings or "").split(",")):
            if a.prior_49g_applied is None:
                missing.append("האם חזקת 49ג (חלק עד שליש / שכירות מוגנת) כבר הוחלה במכירה פטורה לפי 49ב(2) של דירה אחרת? "
                               "אם כן — אין פטור 49ב(2) בדירה הזו (סיפת 49ב(2); --prior-49g-applied)")
                checks.append({"check": "סיפת 49ב(2): חזקת 49ג כבר הוחלה במכירה פטורה אחרת", "ok": None, "cite": "49ב(2) סיפה"})
            else:
                chk("סיפת 49ב(2): חזקת 49ג לא הוחלה כבר במכירה פטורה אחרת", not a.prior_49g_applied, "49ב(2) סיפה")
        exempt_if = V

    elif route in ("inherit", "inherit-public"):
        if route == "inherit":
            rel = a.heir_relation
            chk("יורש: בן זוג המוריש / צאצא / בן זוג של צאצא (" + (rel or "לא הוזן") + ")",
                None if rel is None else rel in ("spouse", "descendant", "descendant-spouse"), "49ב(5)(א)",
                "מה הקרבה למוריש: בן זוג / צאצא / בן זוג של צאצא / אחר? (--heir-relation spouse|descendant|descendant-spouse|other)")
            cite_pre = "49ב(5)(ב),(ג)"
        else:
            chk("המוכר מוסד ציבורי (61(ד)/(ה))", a.public_institution, "49ב(6)(א)", "האם המוכר 'מוסד ציבורי' לפי 61(ד)/(ה)? (--public-institution)")
            chk("המוסד מגיש דין וחשבון שנתי (9(2) לפקודה) והגיש כדין בשנים שקדמו", a.pi_annual_report, "49ב(6)(ב)(1)", "האם הוגש דין וחשבון שנתי כדין? (--pi-annual-report)")
            chk("כל התמורה לשימוש למטרות ציבוריות ורו\"ח אישר בדין וחשבון", a.pi_proceeds_used, "49ב(6)(ב)(2)", "האם כל התמורה שימשה למטרות ציבוריות והרו\"ח אישר? (--pi-proceeds-used)")
            chk("המוריש קבע בצוואה שימוש מוגדר בכל התמורה ורו\"ח אישר", a.pi_will_specified, "49ב(6)(ב)(5)", "האם בצוואה נקבע שימוש מוגדר בתמורה? (--pi-will-specified)")
            cite_pre = "49ב(6)(ב)(3),(4)"
        dw = a.decedent_dwellings
        chk(f"לפני הפטירה המוריש בעלה של דירת מגורים אחת בלבד ({dw if dw is not None else 'לא הוזן'})",
            None if dw is None else dw == 1, cite_pre, "כמה דירות מגורים היו בבעלות המוריש לפני פטירתו? (--decedent-dwellings)")
        chk("אילו מכר המוריש בחייו — היה פטור (בדיקה עצמאית של 49ב(2) על המוריש)", a.decedent_exempt, cite_pre,
            "האם אילו מכר המוריש את הדירה בחייו היה פטור (בעלות 18 חודשים, דירה יחידה, 49א)? (--decedent-exempt)")
        if getattr(a, "death_date", None):
            dd = parse_date(a.death_date)
            if dd < date(1981, 4, 1):
                notes.append("26(א)(1): מוריש שנפטר לפני 1.4.1981 — שווי הרכישה ביום הפטירה (או שווי מס עזבון); יום הרכישה לפי 37(1)(ו) — אין חלוקה לינארית רגילה; לבדוק")
            else:
                notes.append("26(א)(2): מוריש שנפטר מ-1.4.1981 — שווי ויום הרכישה כאילו מכר המוריש (37(1)(ז)) — מיוחסים ליורש")
        notes.append("49ג(4): דירה שהתקבלה בירושה בתנאי 49ב(5)(א),(ב) אינה נספרת כדירה נוספת של היורש במכירת דירתו היחידה")
        exempt_if = V

    elif route == "onetime":
        if a.additional_value is None:
            missing.append("שווי הדירה הנוספת (--additional-value) — 49ה(א)(3): סכום השווי של שתי הדירות יחד")
        add_v = a.additional_value
        j1, j2 = float(X["one_time_49e_joint_value_ceiling"]), float(X["one_time_49e_partial_joint_value_ceiling"])
        n = a.additional_count
        chk(f"בבעלות במועד המכירה דירת מגורים נוספת אחת בלבד ({n if n is not None else 'לא הוזן'}; לא כולל הדירה החלופית)",
            None if n is None else n == 1, "49ה(א)(1)", "כמה דירות מגורים נוספות (מלבד הנמכרת, ומלבד הדירה החלופית) בבעלותו במועד המכירה? (--additional-count)")
        chk("49ה(ב): הפטור לא ניתן למוכר אחד יותר מפעם אחת — לא נוצל בעבר", None if a.used_before is None else not a.used_before, "49ה(ב)",
            "האם המוכר (או 'מוכר אחד' — בן זוג וילדים עד 18, 49ב) כבר ניצל פטור לפי 49ה? (--used-before)")
        if sale and a.additional_sale_date:
            asd = parse_date(a.additional_sale_date)
            lim = _add_months(sale, X["one_time_49e_months_to_sell_additional"])
            chk(f"הדירה הנוספת נמכרה {asd:%d.%m.%Y} — בתוך {X['one_time_49e_months_to_sell_additional']} חודשים מהמכירה הראשונה (עד {lim:%d.%m.%Y})",
                sale <= asd <= lim, "49ה(א)(2)")
        elif sale:
            chk("הדירה הנוספת נמכרה בפטור בתוך 12 חודשים מהמכירה הראשונה", None, "49ה(א)(2)",
                "מתי נמכרה/תימכר הדירה הנוספת? (--additional-sale-date; אם טרם נמכרה — הפטור מותנה)")
            if not a.additional_sale_date:
                notes.append("49ה(א)(2): אם הדירה הנוספת טרם נמכרה — הפטור בדירה הראשונה מותנה במכירתה בפטור בתוך 12 חודשים; לשקול הצהרה מותנית/מעקב")
        else:
            chk("הדירה הנוספת נמכרה בתוך 12 חודשים", None, "49ה(א)(2)", "יום המכירה הראשונה ויום מכירת הנוספת (--sale-date, --additional-sale-date)")
        if a.additional_exempt is None:
            chk("הדירה הנוספת נמכרת בפטור ממס", None, "49ה(א)(2)", "האם מכירת הדירה הנוספת פטורה ממס (אילו תנאים — 49ב/49ה)? (--additional-exempt)")
        else:
            chk("הדירה הנוספת נמכרת בפטור ממס", a.additional_exempt, "49ה(א)(2)")
        if add_v is not None:
            joint = V + add_v
            steps.append(("סכום השווי המשותף (49ה(א)(3))", ils(joint)))
            if joint <= j1:
                exempt_if = V
                chk(f"שווי משותף {ils(joint)} עד {ils(j1)}", True, "49ה(א)(3)")
            elif joint <= j2:
                exempt_if = min(V, max(0.0, j1 - add_v))
                chk(f"שווי משותף {ils(joint)} מעל {ils(j1)} ועד {ils(j2)} — פטור חלקי: {ils(j1)} − שווי הנוספת", True, "49ה(א1)")
                if add_v > j1:
                    warns.append("שווי הדירה הנוספת עולה על 2,252,000 — ההפרש שלילי, הפטור בדירה הראשונה 0 (49ה(א1))")
                pct_note = "49ה(א1): היתרה = זכות אחרת חייבת, ניכויים ותוספות מיוחסים ביחס שווי היתרה לשווי המכירה"
            else:
                exempt_if = 0.0
                chk(f"שווי משותף {ils(joint)} מעל {ils(j2)} — אין פטור", False, "49ה(א1)")
        if a.replacement_price is None or a.replacement_date is None or add_v is None:
            chk("דירה חלופית בשווי שלושה רבעים לפחות משווי הדירות, שנרכשה בשנה שלפני/אחרי מכירת הנוספת", None, "49ה(א)(4)",
                "מה מחיר הדירה החלופית ומתי נרכשה/תירכש (בישראל או באזור)? (--replacement-price, --replacement-date; ודורש --additional-value)")
        else:
            need = X["one_time_49e_replacement_share_min"] * (V + add_v)
            chk(f"מחיר חלופית {ils(a.replacement_price)} מול 3/4 מהשווי המשותף {ils(need)}", a.replacement_price >= need, "49ה(א)(4)")
            if a.additional_sale_date:
                asd = parse_date(a.additional_sale_date)
                rd = parse_date(a.replacement_date)
                chk(f"רכישת החלופית {rd:%d.%m.%Y} בטווח שנה לפני עד שנה אחרי מכירת הנוספת ({asd:%d.%m.%Y})",
                    _add_months(asd, -12) <= rd <= _add_months(asd, 12), "49ה(א)(4)")
            else:
                chk("מועד הרכישה של החלופית ביחס למכירת הנוספת", None, "49ה(א)(4)", "יום מכירת הדירה הנוספת (--additional-sale-date)")
        notes.append("49ה(א): 'על אף 49ב' — אין דרישת 18 חודשים/דירה יחידה; נדרשת עדיין דירת מגורים מזכה ותנאי 49א(א)")
        notes.append("49ה(א2): הסכומים קפואים בשנות המס 2025–2027 (מתואמים 2025); 'סכום השווי' — לפי שווי המכירה (לאמת הגדרה לפי שווי המכירה)")

    # תקרת 49א(א1) — לכל מסלולי 49ב; 49ז — זכויות בנייה
    sale_taxable_fraction = None
    if route in ("single", "inherit", "inherit-public"):
        if a.value_without_rights is not None:
            v0 = a.value_without_rights
            sh = a.seller_share
            c2, floor = float(X["building_rights_49z_value_ceiling"]) * sh, float(X["building_rights_49z_min_total_exemption_pre_1997"]) * sh
            e1 = min(v0, V)
            e2 = min(v0, max(0.0, c2 - v0)) if v0 < c2 else 0.0
            tot = e1 + e2
            steps += [("49ז(א)(1): פטור עד סכום שווי הדירה (ללא זכויות בנייה)", ils(e1)),
                      (f"49ז(א)(2): פטור נוסף — הנמוך מבין שווי הדירה לבין ({ils(c2)} − שווי הדירה)", ils(e2))]
            if a.pre1997 is None:
                missing.append("האם בנייתה הסתיימה לפני 1.4.1997 והמוכר רכש אותה לפני מועד זה? (רצפת 607,000 ₪ — 49ז(א)(3); --pre1997)")
            elif a.pre1997:
                if tot < floor:
                    steps.append((f"49ז(א)(3): רצפת פטור כולל ({ils(floor)})", ils(floor)))
                tot = max(tot, floor)
            if sh < 1:
                notes.append("49ז(א1): מכירת חלק — הסכומים ב-(א)(2),(3) מוכפלים בחלק המוכר; שווי הדירה והמכירה מוזנים לחלק הנמכר (לאמת)")
            tot = min(tot, V)
            if tot > ceiling:
                warns.append(f"49ז(א)(1) 'בכפוף ל-49א' — הפטור הכולל {ils(tot)} הוגבל לתקרת 49א(א1) ({ils(ceiling)}); יחס 49ז/49א(א1) — יש לאמת")
                tot = ceiling
            exempt_if = tot
            pct_note = "49ז(א)(4): יתרת שווי המכירה = זכות אחרת חייבת, ניכויים ותוספות מיוחסים ביחס השווי"
        else:
            if V > ceiling:
                steps.append((f"49א(א1): שווי המכירה מעל התקרה {ils(ceiling)} — פטור עד התקרה בלבד", ils(ceiling)))
            exempt_if = min(V, ceiling)
            if V > ceiling:
                pct_note = "49א(א1): ההפרש = דמי מכר של זכות אחרת חייבת; שווי רכישה, ניכויים ותוספות — ביחס חלק השווי לשווי המכירה"
            notes.append("אם התמורה הושפעה מזכויות לבנייה נוספת — ספק --value-without-rights (49ז(א)(1))")
    exempt_if = min(exempt_if, V)
    taxable_if = V - exempt_if

    eligible = _tri_all([c["ok"] for c in checks])
    exempt = exempt_if if eligible else (0.0 if eligible is False else None)
    taxable = V - exempt if exempt is not None else None
    frac = (taxable_if / V) if V > 0 else 0.0
    gain_taxable = None
    if a.gain is not None:
        gain_taxable = max(0.0, a.gain) * frac if eligible else (a.gain if eligible is False else None)
        if a.gain < 0 and eligible:
            notes.append("הפסד — הפטור אינו משנה את סכומו; ייתכן שאין זכות לקיזוז הפסד בעסקה פטורה (לבדוק 49א–49ב והוראות הקיזוז)")
    if eligible is None:
        notes.insert(0, "הזכאות לא נקבעה — עובדות חסרות. החישוב להלן הוא 'אילו התקיימו כל התנאים'.")
    return {"route": route, "eligible": eligible, "sale_value": V, "exempt_value_if_eligible": exempt_if, "taxable_value_if_eligible": taxable_if,
            "taxable_fraction_if_eligible": frac, "exempt_value": exempt, "taxable_value": taxable, "taxable_gain": gain_taxable,
            "checks": checks, "steps": steps, "missing_facts": missing, "warnings": warns, "notes": notes, "split_note": pct_note}


def cmd_re_exemption(a) -> dict:
    r = re_exemption_calc(a)
    label = {"single": "דירה יחידה — 49ב(2)", "inherit": "ירושה — 49ב(5)", "inherit-public": "ירושה למוסד ציבורי — 49ב(6)",
             "onetime": "פטור חד-פעמי לשתי דירות — 49ה"}[a.route]
    verdict = {True: "**זכאי** (בכפוף לעובדות שהוזנו)", False: "**אינו זכאי**", None: "**לא נקבע — עובדות חסרות**"}[r["eligible"]]
    sym = {True: "✓", False: "✗", None: "?"}
    md = table([("שווי המכירה", ils(r["sale_value"])), *r["steps"],
                ("פטור (אילו התקיימו כל התנאים)", ils(r["exempt_value_if_eligible"])),
                ("חלק חייב (אילו התקיימו כל התנאים)", f"{ils(r['taxable_value_if_eligible'])} ({pct(r['taxable_fraction_if_eligible'])} מהשווי)"),
                ("**מסקנה**", verdict)] +
               ([("שבח חייב אחרי יחס", ils(r["taxable_gain"]))] if r["taxable_gain"] is not None else []),
               f"פטור ממס שבח — {label}")
    md += "\n\n**בדיקת תנאים:**\n" + "\n".join(f"- {sym[c['ok']]} {c['check']} ({c['cite']})" for c in r["checks"])
    if r["warnings"]:
        md += "\n\n" + "\n".join(f"**⚠️ {w}**" for w in r["warnings"])
    if r["split_note"]:
        md += f"\n\n- {r['split_note']}"
    if r["notes"]:
        md += "\n\n**הערות:**\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += "\n\n_לאחר קביעת הפטור: החלק החייב מוזן ל-`calc.py shevach` (שבח והניכויים מוכפלים ביחס); 49ג/49ד חלות לעניין 49ב(2) בלבד._"
    return {"result": r, "markdown": md}


def _days(a: date, b: date) -> int:
    return max(0, (b - a).days)


def _months(a: date, b: date) -> int:
    """חודשים קלנדריים בין שני תאריכים (הפרש מספרי החודשים; היום בחודש אינו משפיע)."""
    return max(0, (b.year * 12 + b.month) - (a.year * 12 + a.month))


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
        cpi_note = f"**(חושב סכום אינפלציוני אוטומטית כי לא הוזן ערך חיובי; להשבתה: --no-auto-cpi)** מדד ידוע ביום הרכישה ({kp}) {ip:.2f} → ביום המכירה ({ks}) {is_:.2f}; שיעור עליית מדד {pct(is_ / ip - 1)} (סדרת הלמ\"ס המשורשרת)"
    # M1: הסכום האינפלציוני אינו יכול להפוך שבח להפסד ריאלי גדול מהנומינלי. כשהשבח קטן מהסכום האינפלציוני —
    # כל השבח אינפלציוני (הגדרות "סכום אינפלציוני"/"שבח ריאלי" בסעיף 47); הפסד נשאר הפסד נומינלי.
    infl_full = a.inflation_amount
    a.inflation_amount = min(max(0.0, infl_full), max(0.0, nominal))
    real = max(0.0, nominal - a.inflation_amount)
    loss = -nominal if nominal < 0 else 0.0
    # 47 (הגדרות "שבח ריאלי עד יום התחילה"/"עד יום המעבר"): "כיחס שבין התקופה שמיום הרכישה ועד יום X לבין התקופה
    # שמיום הרכישה ועד ליום המכירה" — החוק אינו קובע יחידת מדידה. ברירת מחדל: ימים; --by-months: חודשים קלנדריים.
    # עקביות יום החיתוך: כל תקופה נמדדת [התחלה, סוף) — יום החיתוך שייך לתקופה שאחריו, והתקופה האחרונה = סך פחות הקודמות,
    # כך שסכום החלקים תמיד שווה לכלל התקופה.
    by_m = getattr(a, "by_months", False)
    unit = _months if by_m else _days
    unit_name = "חודשים" if by_m else "ימים"
    total_days = unit(p, s)
    if total_days <= 0:
        raise SystemExit("תקופת הבעלות קצרה מחודש — אין חלוקה לינארית לפי חודשים; השתמש בימים")
    periods = []
    lin_warn = []

    lin_exempt_eff = bool(a.linear_exempt)
    if a.linear_exempt and s <= D2014:
        lin_exempt_eff = False        # 47: "שבח ריאלי עד יום המעבר" חל רק על מכירה לאחר יום המעבר — חישוב רגיל
        lin_warn.append("מכירה עד 1.1.2014 — ההגדרה \"שבח ריאלי עד יום המעבר\" חלה רק על מכירה לאחר יום המעבר; 48א(ב2) אינו חל — חושב בחישוב לינארי רגיל.")
    if lin_exempt_eff:
        if p >= D2014:
            lin_warn.append("רכישה ביום המעבר או אחריו — 48א(ב2) חל רק על דירה \"שיום רכישתה היה לפני יום המעבר\"; אין חלק פטור.")
        exempt_days = unit(p, min(s, D2014))
        taxed_days = total_days - exempt_days
        periods.append(("עד 1.1.2014 (יום המעבר) — פטור (48א(ב2)(1)(א))", exempt_days, 0.0))
        periods.append(("מ-1.1.2014 ועד המכירה (48א(ב2)(1)(ב))", taxed_days, 0.25))
    else:
        d1 = unit(p, min(s, D2001))
        d2 = unit(max(p, D2001), min(s, D2012)) if s > D2001 else 0
        periods.append(("עד 7.11.2001 (השיעור הגבוה ביותר ב-121 — 48א(ב1)(1)(א))", d1, a.pre2001_rate))
        periods.append(("7.11.2001 – 31.12.2011", d2, 0.20))
        periods.append(("מ-1.1.2012 ועד המכירה", total_days - d1 - d2, 0.25))

    rows, tax = [], 0.0
    for label, days, rate in periods:
        if days <= 0:
            continue
        share = real * days / total_days
        t = max(0.0, share) * rate
        tax += t
        rows.append({"period": label, "days": days, "gain": share, "rate": rate, "tax": t})

    md = ["### חישוב מס שבח — חישוב לינארי" + (" מוטב (דירת מגורים)" if lin_exempt_eff else ""), "",
          "| פריט | סכום |", "|---|---|",
          f"| שווי מכירה | {ils(a.sale_price)} |", f"| שווי רכישה | {ils(a.purchase_price)} |",
          f"| ניכויים והוצאות (סעיף 39) | {ils(a.deductions)} |", f"| שבח נומינלי | {ils(nominal)} |",
          f"| סכום אינפלציוני (על מחיר הרכישה) | {ils(a.inflation_amount)}"
          + (f" (מוגבל לשבח הנומינלי; מחושב {ils(infl_full)})" if infl_full > a.inflation_amount + 0.5 else "") + " |",
          f"| **שבח ריאלי** | **{ils(real)}** |",
          *([f"| **הפסד (נומינלי) לקיזוז** | **{ils(loss)}** |"] if loss else []), "",
          *([f"_{cpi_note}_", ""] if cpi_note else []),
          f"**שיטת החלוקה: לפי {unit_name}** — " + ("חודשים קלנדריים (הפרש מספרי החודשים; היום בחודש אינו נספר)" if by_m else
          "ימים, כל תקופה מיום תחילתה ועד יום החיתוך (לא כולל) — יום החיתוך שייך לתקופה שאחריו") +
          ". סעיף 47 קובע יחס בין \"תקופות\" ואינו קובע יחידה; התוצאות בין השיטות שונות מעט — לציין בחוות הדעת את השיטה.", "",
          *[f"**⚠️ {w}**" for w in lin_warn], *([""] if lin_warn else []),
          f"| תקופה | {unit_name} | שבח מיוחס | שיעור | מס |", "|---|---|---|---|---|"]
    md += [f"| {r['period']} | {r['days']:,} | {ils(r['gain'])} | {pct(r['rate'])} | {ils(r['tax'])} |" for r in rows]
    md += ["", f"**מס שבח משוער: {ils(tax)}**"]
    notes = ["הסכום האינפלציוני חושב על מחיר הרכישה בלבד; ניכויים (סעיף 39) מתואמים בנפרד לפי מועד הוצאתם — בחישוב סופי יש להצמיד כל הוצאה מיום הוצאתה (ראו פקודת cpi).",
             "סכום אינפלציוני שנצבר עד 31.12.1993 חייב ב-10% — לא כלול בחישוב.",
             "מס יסף: שבח מעל הסף השנתי חייב ב-3%+2% (הכנסה הונית) — לבדוק לפי סך הכנסות השנה."]
    if not lin_exempt_eff:
        notes.insert(0, f"החלק שעד 7.11.2001 חויב ב-{pct(a.pre2001_rate)} — לפי 48א(ב1)(1)(א) זהו \"שיעור המס הגבוה ביותר הקבוע בסעיף 121 לפקודה\" (47% לפי 121(א)(3)), ולא שיעור שולי של המוכר; אם השיעור הגבוה ב-121 שונה — לעדכן --pre2001-rate.")
    else:
        notes.insert(0, RE["linear_exempt_note"])
    md += ["", "**הערות:**", *[f"- {n}" for n in notes]]
    if loss:
        md += ["- **הפסד:** אין מס שבח; ההפסד הוא ההפסד הנומינלי (אין 'הפסד ריאלי' בשל אינפלציה) — קיזוז הפסדים — ראו 48ב לחוק מיסוי מקרקעין וסעיף 92 לפקודה (לאמת)."]
    return {"result": {"nominal": nominal, "inflation_amount": a.inflation_amount, "real": real, "loss": loss,
                       "tax": tax, "periods": rows, "unit": "months" if by_m else "days"}, "markdown": "\n".join(md)}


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
    if P <= 0:
        raise SystemExit("--profit חייב להיות חיובי")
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


def death_grant_cap(year: int | None) -> tuple[float, str]:
    """תקרת הפטור לשנת עבודה במענק מוות — 9(7א)(ב)(2), לפי שנה. שנה שאינה בנתונים — שגיאה (אין ברירת מחדל שקטה)."""
    y = DATA_YEAR if year is None else int(year)
    by = IT.get("death_grant_exemption_by_year", {})
    if str(y) not in by:
        raise SystemExit(f"אין תקרת פטור למענק מוות (9(7א)(ב)(2)) לשנת {y} ב-tax_data.json — יש לאתר את הסכום בנוסח הסעיף")
    return float(by[str(y)]), ""


def cmd_retirement_grant(a) -> dict:
    """מענק פרישה/מוות: פטור 9(7א)(א)/(ב) + מס על החלק החייב, בלי פריסה ועם פריסה לפי 8(ג)(3) (לפי בקשה)."""
    import math
    death = a.type == "death"
    if death:
        cap, _ = death_grant_cap(a.year)
        months, basis = 2, "9(7א)(ב)(1)-(2)"
    else:
        cap, _ = severance_cap(a.year)
        months, basis = 1, "9(7א)(א)(1)-(2)"
    yp = year_params(a.year)
    per_year = min(cap, months * a.last_salary)          # הנמוך: N משכורות או התקרה לשנת עבודה (שנה חלקית — יחסית, בשנים עשרוניות)
    statutory_exempt = min(a.grant, per_year * a.years)
    extra = min(a.discretionary_exempt, a.grant - statutory_exempt)   # פטור עודף — שיקול דעת המנהל, 9(7א)(א)(1)/(ב)(1) סיפא (סכום שנקבע בפועל — קלט)
    exempt = statutory_exempt + extra
    taxable = a.grant - exempt
    _extra_warn = (f"⚠️ פטור עודף של {ils(extra)} מעבר לתקרה הסטטוטורית ({ils(statutory_exempt)}) — מותנה בהחלטת המנהל בפועל (9(7א)); לא בכל מקרה ניתן — לאמת אישור כתוב." if extra > 0 else "")
    max_back = min(6, max(1, math.ceil(a.years))) if a.years > 0 else 1   # 8(ג)(3): שנות העבודה, עד 6 שנות מס המסתיימות בשנת הקבלה
    if a.spread_years is not None and a.spread_years > 6:
        raise SystemExit("פריסה מעל 6 שנות מס — רק בהיתר המנהל (8(ג)(3) סיפא), שיקול דעת; החישוב כאן מכסה עד 6 שנים אחורה")
    if a.spread_years is not None and a.spread_years != int(a.spread_years):
        raise SystemExit("--spread-years חייב להיות מספר שלם")
    chosen = int(a.spread_years) if a.spread_years else max_back
    other = a.other_income

    def tax_at(inc: float) -> float:
        return income_tax_calc(inc, a.credit_points, year=a.year)["total_tax"]

    base = tax_at(other)
    one_shot = tax_at(other + taxable) - base                          # ללא פריסה: כל החלק החייב בשנת הקבלה
    rows = []
    for n in range(1, max_back + 1):
        part = taxable / n
        total = n * (tax_at(other + part) - base)                      # 8(ג)(3): חלקים שנתיים שווים, כל חלק על הכנסות אותה שנה
        rows.append((n, part, total))
    if chosen > max_back:
        raise SystemExit(f"--spread-years {chosen} גדול ממספר שנות העבודה/שנות הפריסה האפשרי ({max_back}) — 8(ג)(3): חלקים שנתיים בשנות העבודה, עד 6")
    tax_chosen = next(t for n, _, t in rows if n == chosen)
    best = min(rows, key=lambda r: (round(r[2], 2), r[0]))
    md = [table([
        (f"מענק {'מוות' if death else 'פרישה'} ברוטו", ils(a.grant)),
        ("משכורת אחרונה חודשית / שנות עבודה", f"{ils(a.last_salary)} / {a.years:g}"),
        (f"פטור לשנת עבודה (הנמוך {'ממשכורת חודש' if months == 1 else 'משתי משכורות'} ומ-{ils(cap)} — {basis})", ils(per_year)),
        ("פטור לפי החוק (× שנות עבודה, עד גובה המענק)", ils(statutory_exempt)),
        ("פטור עודף שאישר המנהל (קלט — שיקול דעת)", ils(extra)),
        ("**חלק חייב במס**", f"**{ils(taxable)}**"),
        ("הכנסה חייבת אחרת בשנה (הנחה: זהה בכל שנות הפריסה)", ils(other)),
        ("מס שנתי על ההכנסה האחרת בלבד (כולל מס יסף)", ils(base)),
        ("**מס על החלק החייב — ללא פריסה**", f"**{ils(one_shot)}**"),
        (f"**מס על החלק החייב — פריסה ל-{chosen} שנים (8(ג)(3))**", f"**{ils(tax_chosen)}**"),
        ("חיסכון מהפריסה שנבחרה", ils(one_shot - tax_chosen)),
    ], "מענק פרישה/מוות — פטור ופריסה (9(7א), 8(ג)(3))")]
    md.append("\n| שנות פריסה | חלק שנתי | מס כולל |\n|---|---|---|")
    md += [f"| {n} | {ils(p_)} | {ils(t)} |" for n, p_, t in rows]
    md.append(f"\n_פריסה מיטבית מבין 1–{max_back}: {best[0]} שנים (מס {ils(best[2])})._")
    md += ["", "**הנחות ומגבלות:**",
           f"- הפריסה לפי 8(ג)(3) היא לפי **בקשת הנישום**; עד {max_back} שנות מס אחורה (שנות העבודה, לא יותר מ-6, המסתיימות בשנת הקבלה). פריסה קדימה/לתקופה אחרת — רק בהיתר המנהל, שיקול דעת.",
           f"- כל השנים מחושבות במדרגות ובנקודת הזיכוי של שנת {yp['year']} (אין כאן מדרגות היסטוריות לכל שנת פריסה) ועם אותה הכנסה אחרת בכל שנה — בפועל יש להזין הכנסות אמיתיות לכל שנה (דוחות שנים קודמות; שנה שכבר נסגרה — שומה מתוקנת).",
           "- מס היסף נכלל לפי 121ב(ד) (הוראות 8(ג) חלות בחישוב ההכנסה החייבת לעניין מס היסף). ביטוח לאומי ומס בריאות על המענק לא חושבו — לאמת בנפרד.",
           "- ניכוי במקור (תקנה 7 לתקנות ניכוי ממשכורת) וקבלת היתר/אישור פטור (9(7א)(א)(4)(5)) אינם מחושבים כאן.",
           "- משכורת אחרונה שהוגדלה באופן בלתי סביר סמוך לפרישה, או עבודה חלקית — 9(7א)(ג),(ד): הפטור עלול להיקבע בלי ההגדלה / לפי משכורת מלאה לשנות העבודה המלאה."]
    missing = []
    if a.last_salary == 0:
        missing.append("משכורת אחרונה (חודשית, מלאה) — 0 הוזנה; ללא משכורת הפטור 0")
    if a.other_income == 0:
        missing.append("הכנסה חייבת אחרת בשנת הקבלה ובשנות הפריסה — 0 הוזנה (הפריסה תיראה כדאית פחות/יותר בהתאם)")
    if _extra_warn:
        md += ["", "**" + _extra_warn + "**"]
    if missing:
        md += ["", "**עובדות חסרות — שאל את המשתמש (לא לנחש):**"] + [f"- {m}" for m in missing]
    md += ["", "**שאלות שיש לברר לפני מסקנה:** האם מדובר בפרישה/מוות או בפיטורים/הסכם עזיבה (סיווג המענק); שנות העבודה אצל המעביד (כולל חלקי שנה); "
           "האם הפקדות מעביד זוכו/נוכו (3(ה3)); האם מוצה פטור במענקים קודמים (קיבוע זכויות 9א — `calc.py fixation`); האם יש רצף פיצויים/קצבה (9(7א)(א)(4))."]
    return {"result": {"type": a.type, "exempt_statutory": statutory_exempt, "exempt_discretionary": extra, "exempt": exempt,
                       "taxable": taxable, "cap_per_year": cap, "months_multiplier": months, "per_year_exempt": per_year,
                       "tax_no_spread": one_shot, "spread_years": chosen, "tax_spread": tax_chosen,
                       "saving": one_shot - tax_chosen, "best_spread_years": best[0], "best_tax": best[2],
                       "max_spread_years": max_back, "table": [{"years": n, "part": p_, "tax": t} for n, p_, t in rows]},
            "markdown": "\n".join(md)}


# ── capital gain (securities) ────────────────────────────────────────────
def cmd_capital_gain(a) -> dict:
    if a.unlinked_bond:   # 91(ב)(3)(א): אג"ח/מילווה/הלוואה לא צמודים — 15% (20% בעל מניות מהותי), כל הרווח ריאלי
        rate = IT["passive_income_rates"]["capital_gain_unlinked_bond_significant_shareholder" if a.significant
                                          else "capital_gain_unlinked_bond_regular"]
    else:
        rate = IT["passive_income_rates"]["capital_gain_real_significant_shareholder" if a.significant
                                          else "capital_gain_real_regular"]
    yp = year_params(getattr(a, "year", None))
    gain = max(0.0, a.gain)          # M2: הפסד — אין מס; ההפסד לקיזוז לפי סעיף 92
    loss = max(0.0, -a.gain)
    # 91(ב)(1): "כאמור בסעיף 121, בשיעור שלא יעלה על 25%" כשלב הגבוה ביותר. מתחת לגיל 60 הכנסה שאינה מיגיעה
    # אישית ממוסה מ-31% (121(א)) — ולכן התקרה היא השיעור בפועל; בן 60+ — מדרגות 121(ב)(1) עשויות להיות נמוכות ממנה.
    age60 = getattr(a, "age60", False) and not a.unlinked_bond
    base = capped_stacked_tax(a.other_income, gain, yp["brackets"], rate) if age60 else gain * rate
    st = surtax(a.other_income + gain, gain, yp["surtax"], additional_capital=yp["year"] >= 2025)
    total = base + st["total"]
    md = table([
        ("רווח הון ריאלי" if not loss else "**הפסד הון (לקיזוז — סעיף 92)**", ils(gain) if not loss else f"**{ils(loss)}**"),
        ((f"מס לפי 121(ב)(1) כשלב הגבוה, עד {pct(rate)} (בן 60+)" if age60 else f"מס בשיעור {pct(rate)}"), ils(base)),
        ("מס יסף 3%", ils(st["general"])),
        ("מס יסף נוסף 2% (הכנסה הונית)", ils(st["capital_extra"])),
        ("**סה\"כ מס**", f"**{ils(total)}**"),
        ("שיעור אפקטיבי", pct(total / gain if gain else 0)),
    ], f"שנת מס {yp['year']} — " + "מס רווח הון — ניירות ערך / נכס הוני" + (" (אג\"ח לא צמודה — 91(ב)(3), כל הרווח נומינלי = ריאלי)" if a.unlinked_bond else ""))
    md += "\n\n_קיזוז הפסדים (סעיף 92): הפסד הון מקוזז כנגד רווח הון; הפסד מני\"ע גם כנגד דיבידנד/ריבית מאותם ני\"ע (בשיעור שאינו עולה על שיעור המס החל)._"
    return {"result": {"tax": base, "surtax": st, "total": total, "loss": loss}, "markdown": md}


# ── crypto / digital assets: real gain, CPI split, loss offset, 30-day report (D07-F05) ─────────────
_CRYPTO_CUTOFF = date(1994, 1, 1)      # 88 "סכום אינפלציוני חייב" (2): נכס שנרכש לפני 31.12.1993 — לא מטופל כאן
_CRYPTO_FIXED = date(2003, 1, 1)       # 88 "מועד קובע": 1 בינואר 2003
_CRYPTO_CHANGE = date(2012, 1, 1)      # 88 "מועד השינוי": 1 בינואר 2012
_CRYPTO_PRE_CHANGE_RATE = 0.20         # 91(ב1)(1)(א)(2): "בשיעור שלא יעלה על 20%" — רווח ריאלי עד מועד השינוי


def _parse_crypto_lot(s: str) -> dict:
    """--lot COST:PROCEEDS:BUY_DATE:SELL_DATE  (מחיר מקורי כולל עמלות; תמורה נטו מהוצאות מכירה — 88 "תמורה", "מחיר מקורי")."""
    parts = str(s).split(":")
    if len(parts) != 4:
        raise SystemExit(f"--lot '{s}' — פורמט נדרש COST:PROCEEDS:BUY_DATE:SELL_DATE (למשל 100000:250000:2020-03-20:2026-03-20)")
    try:
        cost, proceeds = float(parts[0]), float(parts[1])
    except ValueError:
        raise SystemExit(f"--lot '{s}' — סכומים חייבים להיות מספרים")
    if cost < 0 or proceeds < 0:
        raise SystemExit(f"--lot '{s}' — סכומים אינם יכולים להיות שליליים")
    buy, sell = parse_date(parts[2]), parse_date(parts[3])
    if sell < buy:
        raise SystemExit(f"--lot '{s}' — תאריך המכירה מוקדם מתאריך הרכישה")
    if buy < _CRYPTO_FIXED:
        raise SystemExit(f"--lot '{s}' — רכישה לפני 1.1.2003 (המועד הקובע): חלוקה לשלוש תקופות לפי 91(ב1)(1)(א) ושיעור 121 על החלק הראשון — לא מומש כאן, לחשב ידנית")
    return {"cost": cost, "proceeds": proceeds, "buy": buy, "sell": sell}


def cmd_crypto_gain(a) -> dict:
    """מכירה/המרה של נכס דיגיטלי (מטבע מבוזר) שאינו מלאי עסקי — רווח הון ריאלי לפי 88/91/92.
    ריווח הון = תמורה − יתרת מחיר מקורי (88); סכום אינפלציוני = חלק הריווח השווה לעליית יתרת המחיר המקורי המתואם (88, 'סכום אינפלציוני');
    ריווח הון ריאלי = ריווח הון − סכום אינפלציוני (88). נכס שנרכש אחרי 31.12.1993 — הסכום האינפלציוני אינו 'חייב' (88 'סכום אינפלציוני חייב' (2)) ולכן פטור.
    המס: 91(ב)(1) עד 25%; לנכס שנרכש לפני מועד השינוי — החלק היחסי (ימי החזקה) עד 31.12.2011 עד 20% (91(ב1)(1)(ב), 88 'רווח הון ריאלי לאחר המועד הקובע ועד למועד השינוי')."""
    if not a.lot:
        raise SystemExit("נדרש לפחות --lot אחד")
    yp = year_params(getattr(a, "year", None))
    rate_post = IT["passive_income_rates"]["capital_gain_real_regular"]      # 91(ב)(1)
    lots, tot_B, tot_C, tot_loss, warns = [], 0.0, 0.0, 0.0, []
    for raw in a.lot:
        L = _parse_crypto_lot(raw)
        if L["buy"] < _CRYPTO_CUTOFF:
            raise SystemExit(f"--lot '{raw}' — רכישה לפני 1.1.1994: 'סכום אינפלציוני חייב' (88) — לא מומש כאן")
        gain = L["proceeds"] - L["cost"]                                    # 88 "ריווח הון" / "הפסד הון"
        kb, ib = known_cpi(L["buy"]); ks, i_s = known_cpi(L["sell"])
        adj = L["cost"] * i_s / ib                                          # 88 "יתרת המחיר המקורי המתואם" (ללא השבחה/פחת)
        infl = min(max(gain, 0.0), max(0.0, adj - L["cost"]))              # 88 "סכום אינפלציוני" — לא יותר מהריווח
        real = max(gain, 0.0) - infl                                        # 88 "ריווח הון ריאלי"
        days = (L["sell"] - L["buy"]).days
        pre = max(0, (min(_CRYPTO_CHANGE, L["sell"]) - max(L["buy"], _CRYPTO_FIXED)).days)
        frac_pre = (pre / days) if days else 0.0                            # 88 "רווח הון ריאלי לאחר המועד הקובע ועד למועד השינוי"
        B = real * frac_pre if L["buy"] < _CRYPTO_CHANGE else 0.0
        C = real - B
        tot_B += B; tot_C += C; tot_loss += max(-gain, 0.0)
        due = L["sell"] + timedelta(days=30)                                # 91(ד)(1): 30 ימים מיום המכירה
        lots.append({"cost": L["cost"], "proceeds": L["proceeds"], "buy": str(L["buy"]), "sell": str(L["sell"]),
                     "gain": gain, "cpi_buy": ib, "cpi_sell": i_s, "inflationary": infl, "real_gain": real,
                     "real_pre_2012": B, "real_post_2012": C, "report_due": str(due)})
        if L["sell"].year != yp["year"]:
            warns.append(f"מכירה ב-{L['sell']} אינה בשנת המס {yp['year']} — הפסדים/רווחים מקוזזים רק באותה שנת מס (92(א)); הזן --year מתאים או הפרד שנות מס")
    loss_pool = tot_loss + a.carry_loss
    off_C = min(tot_C, loss_pool); loss_pool -= off_C                       # 92(א)(1): הפסד מקוזז תחילה כנגד רווח הון ריאלי (סדר בין שיעורים — הנחה, ראו הערות)
    off_B = min(tot_B, loss_pool); loss_pool -= off_B
    net_B, net_C = tot_B - off_B, tot_C - off_C
    tax = net_B * _CRYPTO_PRE_CHANGE_RATE + net_C * rate_post
    net_real = net_B + net_C
    st = surtax(a.other_income + net_real, net_real, yp["surtax"], additional_capital=yp["year"] >= 2025)   # 121ב(ה): ללא סכום אינפלציוני
    total = tax + st["total"]
    rows = [("סה\"כ רווח הון ריאלי (לפני קיזוז)", ils(tot_B + tot_C)),
            ("  מזה עד 31.12.2011 (91(ב1)) — עד 20%", ils(tot_B)),
            ("הפסדי הון השנה (סעיף 92(א)(1))", ils(tot_loss)),
            ("הפסד מועבר מדוח שהוגש (92(ב))", ils(a.carry_loss)),
            ("רווח ריאלי חייב לאחר קיזוז", ils(net_real)),
            ("מס בסיסי", ils(tax)),
            ("מס יסף 3%", ils(st["general"])),
            ("מס יסף נוסף 2% (הוני)", ils(st["capital_extra"])),
            ("**סה\"כ מס**", f"**{ils(total)}**"),
            ("יתרת הפסד להעברה (92(ב), בכפוף להגשת דוח)", ils(loss_pool))]
    md = [table(rows, f"שנת מס {yp['year']} — נכס דיגיטלי: רווח הון ריאלי"), "", "**פירוט לפי מכירה:**", "",
          "| רווח/הפסד נומינלי | סכום אינפלציוני (פטור) | רווח ריאלי | דוח + מקדמה עד (91(ד)(1)) |", "|---|---|---|---|"]
    md += [f"| {ils(l['gain'])} | {ils(l['inflationary'])} | {ils(l['real_gain'])} | {l['report_due']} |" for l in lots]
    md += ["", "**הנחות ומגבלות:**",
           "- הסיווג כהוני (לא עסקי/מלאי עסקי — 85(ג), 89(ג)) הוא קלט, לא תוצאה; מבחני עסק פסיקתיים — לאמת.",
           "- מחיר מקורי ותמורה בש\"ח: המרת מטבע חוץ לש\"ח ביום הרכישה/המכירה; כלל 'שער המטבע כמדד' ב-88 מוגבל לנייר ערך — לא חל על מטבע מבוזר (קריאת הנוסח; לאמת).",
           "- מדד ידוע (15 לחודש) לפי cpi_series.json; ללא הוצאות השבחה/החזקה (88 'מחיר מקורי'). זיהוי יחידות (FIFO/ממוצע) — אין הוראה בפקודה; יש לקבוע ולתעד.",
           "- 91(ב)(1) קובע **תקרה** (שלב הגבוה בסולם); בן 60+ עם הכנסה נמוכה — המס בפועל עשוי להיות נמוך (ראו `capital-gain --age60`).",
           "- סדר קיזוז הפסדים בין רווח עד/אחרי 2012 אינו מוגדר בחוק — המחושב מקזז תחילה מול החלק ב-25% (לטובת הנישום); לאמת.",
           "- מקדמה (91(ד)(1)): תשולם עם הדוח בגובה המס על הרווח; המסלול החצי-שנתי 91(ד)(2ג)(ב) לניירות ערך בלבד. על הכנסה החייבת במס יסף לא חלות הוראות 91(ד) לעניין מקדמות (121ב(ב)).",
           "- הפסד שלא דווח לא יועבר לשנים הבאות (92(ב)). הפסד מעסקה עתידית על קריפטו הוא הפסד מני\"ע (88) — 92(א)(4) עשוי לחול; לא מחושב."] + [f"- {w}" for w in warns]
    missing = []
    if a.other_income == 0:
        missing.append("הכנסה חייבת אחרת בשנה (משפיעה על מס יסף) — 0 הוזנה")
    if a.carry_loss == 0:
        missing.append("הפסדי הון מועברים משנים קודמות שדווחו (92(ב)) — 0 הוזנו")
    missing += ["האם הסוחר נחשב עוסק (תדירות/היקף/מימון) או משקיע — לא ניחשנו",
                "האם העמלות/עלויות רכישה ומכירה נכללו במחיר המקורי ובתמורה",
                "האם כל ההמרות קריפטו-לקריפטו נכללו כמכירות נפרדות (88 'מכירה' — חליפין)"]
    md += ["", "**עובדות חסרות — שאל את המשתמש (לא לנחש):**"] + [f"- {m}" for m in missing]
    return {"result": {"year": yp["year"], "lots": lots, "real_pre_2012": tot_B, "real_post_2012": tot_C,
                       "losses_current": tot_loss, "loss_carried_in": a.carry_loss, "offset_post_2012": off_C, "offset_pre_2012": off_B,
                       "net_real_gain": net_real, "tax": tax, "surtax": st, "total": total, "loss_remaining": loss_pool},
            "markdown": "\n".join(md)}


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
    if P <= 0:
        raise SystemExit("--profit חייב להיות חיובי")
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
    def roll(d):
        """חוק הפרשנות 10(ג): ימי מנוחה נמנים, זולת אם הם הימים האחרונים בתקופה — מועד שחל בשבת עובר ליום ראשון.
        חגים ושבתונים על פי חיקוק אינם בלוח כאן — מסומן לבדיקה."""
        return d + timedelta(days=1) if d.weekday() == 5 else d
    for label, days in DEADLINE_RULES[a.type]:
        raw1 = served + timedelta(days=days)   # 10(א): יום ההמצאה אינו נמנה
        d1 = roll(raw1)
        raw2 = dated + timedelta(days=days) if dated else None
        out.append({"action": label, "days": days, "deadline": d1.isoformat(), "deadline_before_rest_day_rule": raw1.isoformat(),
                    "conservative": roll(raw2).isoformat() if raw2 else None})
        d2 = roll(raw2) if raw2 else None
        f = lambda d: f"{d.strftime('%d.%m.%Y')} (יום {HEB_DAYS[d.weekday()]})" if d else "—"
        md.append(f"| {label} | {f(d1)} | {f(d2)} |")
    md += ["", "**המלצה:** הגש עד המועד השמרני. שמור מעטפה, אישור מסירה ותדפיס מעקב דואר רשום — "
           "חזקת המסירה בדואר רשום עלולה להקדים את יום ההמצאה. מועד שחל בשבת הועבר ליום ראשון לפי סעיף 10(ג) לחוק הפרשנות; "
           "**חג או שבתון על פי חיקוק בסוף התקופה — לא נבדק כאן (אין לוח חגים); לבדוק ידנית.** עדיף לא להסתמך על ההארכה."]
    return {"result": {"deadlines": out}, "markdown": "\n".join(md)}


# ── D22-F05: ציר זמן שומה / השגה / ערעור / התיישנות (145, 147, 150, 152, 153, 238; תקנה 2; חוק ההתיישנות 5; חוק הפרשנות 10) ──
def procedures_timeline_calc(filing_date: date | None = None, no_report: bool = False, assessment_date: date | None = None,
                             served: date | None = None, mailed: date | None = None, objection_filed: date | None = None,
                             order_served: date | None = None, order_mailed: date | None = None,
                             conviction_date: date | None = None, officer_used_145a2: bool | None = None,
                             cause_date: date | None = None, land: str | None = None) -> dict:
    """מועדים בהליכי שומה לפי נוסח החוק. לא מנחש עובדות חסרות — מחזיר missing_facts.
    הנחה (לאימות): שנת המס = שנה קלנדרית (הגדרת 'שנת מס' אינה בנוסח שבספרייה)."""
    rows: list = []
    missing: list = []
    notes: list = []
    warns: list = []

    def add(key, rule, label, raw, rolled=True, note=""):
        d = _rest_roll(raw) if rolled else raw
        rows.append({"key": key, "rule": rule, "label": label, "date": d.isoformat(), "raw": raw.isoformat(), "note": note})
        return d

    # --- המצאה: 238(א) דואר רשום בישראל = יום הששי שלאחר יום המשלוח; 149: ביד או בדואר רשום
    service = served
    if mailed and not served:
        service = mailed + timedelta(days=6)
        notes.append("המצאה בדואר רשום (238(א)): נחשבת ביום הששי שלאחר יום המשלוח — החישוב בהנחה של נמען בישראל; המועד לפי 'יום' אינו כולל את יום המשלוח (10(א) לחוק הפרשנות).")
    elif mailed and served:
        warns.append("הוזנו גם מועד המצאה בפועל וגם מועד משלוח — חושב לפי המצאה בפועל; חזקת 238(א) עשויה להקדים — לבדוק את המועד המוקדם.")
    # --- השגה 150(א): 30 יום מיום המצאת הודעת השומה
    if service:
        add("objection", "150(א)", "השגה בכתב לפקיד השומה — מועד אחרון", service + timedelta(days=30),
            note="30 יום מהמצאת הודעת השומה; יום ההמצאה לא נמנה (10(א) לחוק הפרשנות); הארכה — רק בהוכחת מניעה (נעדר/חולה/סיבה סבירה) לפקיד השומה")
        if objection_filed and objection_filed > date.fromisoformat(rows[-1]["date"]):
            warns.append("ההשגה הוגשה אחרי 30 הימים — נדרשת בקשת הארכה מנומקת לפי 150(א) (סיפא).")
    else:
        missing.append("מתי הומצאה הודעת השומה לנישום ובאיזו דרך (ביד / דואר רשום — ואז מועד המשלוח)? (149, 238(א)) — הם קובעים את תחילת 30 יום ההשגה")

    # --- שומה לפי 145(ב): לא הוגש דוח
    if no_report:
        if assessment_date:
            add("manager_147_no_report", "147(א)(1)", "צו המנהל (עיון/חקירה) — מועד אחרון לשומה לפי 145(ב)",
                _add_months(assessment_date, 72), note="שש שנים מיום שנעשתה השומה לפי 145(ב)")
        else:
            missing.append("באיזה יום נעשתה השומה לפי 145(ב)? (לצורך תקופת 6 השנים בסעיף 147(א)(1))")
        notes.append("לא הוגש דוח: אין מגבלת זמן על פקיד השומה לפי 145(ב) בנוסח; רק דוח שהוגש נחשב השגה על שומה כזו (150(ב)); אין זכות טיעון/הנמקה לפי 158א(ג).")
        if objection_filed:
            add("deemed_accept_145b", "152(ג) (סיפא)", "השגה על שומה לפי 145(ב) — מתקבלת אם הפקיד לא פעל עד",
                date(objection_filed.year + 5, 12, 31),
                note="חמש שנים מתום שנת המס ש'הוגשה' בה ההשגה (הדוח) — קריאה מילולית; ⚠️ הנוסח אינו מפרש אם 'שבה הוגשה' מתייחס להשגה או לדוח — לאמת")
        else:
            missing.append("האם ומתי הוגש דוח (שהוא ההשגה לפי 150(ב)) על שומה לפי 145(ב)?")
    else:
        # --- 145(א)(2): ארבע שנים מתום שנת המס שבה נמסר הדוח
        if filing_date:
            fy = filing_date.year
            end145 = date(fy + 4, 12, 31)
            d145 = add("review_145a2", "145(א)(2)", "בדיקת הדוח / שומה לפי מיטב השפיטה — מועד אחרון", end145,
                       note=f"ארבע שנים מתום שנת המס שבה נמסר הדוח (שנת ההגשה {fy}, לא שנת המס שבגינה)")
            add("fix_145a2a", "145(א)(2א)", "תיקון טעות חשבונית בשומה לפי 145(א)(2)(ב) — מועד אחרון",
                date(fy + 5, 12, 31), note="שנה מתום התקופה שבפסקה (2); רק טעות חשבונית בניכויים/זיכויים/פטורים")
            add("fix_145a3", "145(א)(3)", "תיקון טעות חשבון בדוח / החלת דין על מי שלא ניהל פנקסים — מועד אחרון",
                _add_months(filing_date, 6), note="שישה חודשים מיום קבלת הדוח; הדוח נשאר שומה עצמית (10(ב) לחוק הפרשנות)")
            # 152(ג)
            e152 = end145
            if objection_filed:
                one_year = _add_months(objection_filed, 12)
                e152 = max(end145, one_year)
                add("deemed_accept_152c", "152(ג)", "השגה מתקבלת מכוח הדין אם לא הושג הסכם ולא ניתן צו עד", e152,
                    note="המאוחר מבין: 4 שנים מתום שנת הגשת הדוח, או שנה מיום הגשת ההשגה; החזקה חלה ביום שלאחר מכן")
            else:
                missing.append("מתי הוגשה ההשגה? (152(ג) — מועד קבלת ההשגה מכוח הדין)")
            # 147(א)(1)-(3)
            base = _add_months(e152, 12)
            m147 = base
            if conviction_date:
                m147 = max(base, _add_months(conviction_date, 12))
            add("manager_147", "147(א)(1)-(2)", "צו המנהל (עיון/חקירה) — מועד אחרון", m147,
                note="שנה אחרי המאוחר מבין תקופות 145(א) / 152(ג)" + ("; או שנה מההרשעה/כופר (147(א)(2)) — המאוחר" if conviction_date else ""))
            if officer_used_145a2 is False:
                warns.append("147(א)(3): פקיד השומה לא הפעיל את 145(א)(2) — המנהל רשאי לפעול רק אם הנישום הורשע (216(8), 216ב, 217–220) או הוטל כופר (221). אם אין הרשעה/כופר — צו המנהל מוגבל; טענת הגנה מרכזית.")
            elif officer_used_145a2 is None:
                missing.append("האם פקיד השומה בדק את הדוח / הפעיל 145(א)(2) או שהשומה העצמית נשארה כמות שהיא? (147(א)(3) — פתיחה בידי המנהל רק בהרשעה/כופר)")
            if conviction_date is None:
                missing.append("האם הייתה הרשעה בעבירה לפי 216(8), 216ב, 217–220 או כופר לפי 221? (147(א)(2) — מאריך את מועד המנהל)")
        else:
            missing.append("מתי נמסר הדוח לפי סעיף 131 (תאריך הגשה בפועל)? המניין ב-145(א)(2), 152(ג), 147(א) רץ משנת ההגשה ולא משנת המס שבגינה")
            missing.append("האם הוגש דוח בכלל? (אם לא — 145(ב) ללא מגבלת זמן; השגה רק בדוח — 150(ב); ללא זכות טיעון — 158א(ג)); ניתן לסמן --no-report")

    # --- ערעור 153 + תקנה 2
    osv = order_served
    if order_mailed and not order_served:
        osv = order_mailed + timedelta(days=6)
        notes.append("הצו נשלח בדואר רשום — 238(א): נחשב מומצא ביום הששי שלאחר המשלוח (נמען בישראל).")
    if osv:
        add("appeal", "153(א) + תקנה 2 לתקנות (ערעורים בעניני מס הכנסה)", "ערעור לבית המשפט המחוזי — מועד אחרון",
            osv + timedelta(days=30), note="30 יום מיום מסירת השומה/הצו למערער (תקנה 2 מדברת על 'שומה'; החלתה על צו לפי 152(ב) לפי 153(א) — לאמת בנסיבות)")
    else:
        notes.append("ערעור (153) — מועד 30 יום נמנה מהמצאת צו/החלטת פקיד השומה לפי 152(ב); לא הוזן מועד המצאה.")
    if order_served or order_mailed or objection_filed:
        notes.append("אם הוצא צו מנהל (147) מקטין לפני תום מועד הערעור ולפני שהוגש ערעור — זכות הערעור על השומה נשללת ונשארת רק על הצו (147(ה)); לבדוק מיד.")

    # --- חוק ההתיישנות 5
    lim = None
    if cause_date:
        if land is None:
            missing.append("האם התביעה במקרקעין, ואם כן — האם הנכס נרשם בספרי האחוזה לאחר סידור זכות קנין? (5(1)/5(2) לחוק ההתיישנות: 7 / 15 / 25 שנה)")
        else:
            yrs = {"none": 7, "land": 15, "land-settled": 25}[land]
            lim = add("limitation_5", "5 לחוק ההתיישנות", f"התיישנות תביעה אזרחית ({yrs} שנים) — היום האחרון להגשת תובענה",
                      _add_months(cause_date, 12 * yrs), note="מיום שנולדה עילת התובענה (6); 10(ב) לחוק הפרשנות — החודש האחרון ביום שמספרו כיום האירוע")
        warns.append("חוק ההתיישנות אינו פוגע בתקופת התיישנות הקבועה בדין אחר (27) — מועדי 145/147/152 קבועים בפקודה; תחולת החוק על תביעות גבייה/השבה בין הרשות לנישום נקבעת בפסיקה — יש לאמת לפני טענה.")
        notes.append("כללי משנה: טענת התיישנות יש להעלות בהזדמנות הראשונה (3); המרוץ מתחיל מיום העילה (6), ובהעלמת עובדות שלא בשליטת התובע — מיום שנודעו (8); הודאה בכתב או ביצוע מקצת הזכות — תקופה חדשה (9; לא הודאה עם טיעון התיישנות) — סיכון בהסדר תשלומים.")
    elif land is not None:
        missing.append("מהו מועד לידת עילת התובענה (cause-date)?")
    notes.append("תקופות לפי חוק הפרשנות 10: יום האירוע אינו נמנה (א); תקופה בחודשים/שנים מסתיימת ביום שמספרו כיום האירוע (ב); מועד אחרון שחל בשבת הוזז ליום ראשון (ג). **חגים ושבתונים — אין לוח חגים כאן; לבדוק ידנית.** המועדים 'המקוריים' מופיעים ב-raw.")
    notes.append("הנחה: 'שנת מס' = שנה קלנדרית (31 בדצמבר); הגדרת 'שנת מס' אינה בנוסח הסעיף 1 שבספרייה — יש לאמת.")
    return {"rows": rows, "missing_facts": missing, "notes": notes, "warnings": warns,
            "service_date": service.isoformat() if service else None}


def cmd_procedures_timeline(a) -> dict:
    p = lambda s: parse_date(s) if s else None
    r = procedures_timeline_calc(p(a.filing_date), a.no_report, p(a.assessment_date), p(a.served), p(a.mailed),
                                 p(a.objection_filed), p(a.order_served), p(a.order_mailed), p(a.conviction_date),
                                 a.officer_used_145a2, p(a.cause_date), a.land)
    f = lambda iso: (lambda d: f"{d.strftime('%d.%m.%Y')} (יום {HEB_DAYS[d.weekday()]})")(date.fromisoformat(iso))
    md = ["### ציר זמן — שומה, השגה, ערעור והתיישנות", ""]
    if r["rows"]:
        md += ["| מועד | סעיף | תאריך | הערה |", "|---|---|---|---|"]
        md += [f"| {x['label']} | {x['rule']} | **{f(x['date'])}** | {x['note']} |" for x in r["rows"]]
    else:
        md.append("_לא ניתן לחשב מועד — חסרות עובדות (ראו להלן)._")
    if r["missing_facts"]:
        md += ["", "**עובדות חסרות — לשאול את הלקוח (לא לנחש):**"] + [f"- {m}" for m in r["missing_facts"]]
    if r["warnings"]:
        md += ["", "**אזהרות:**"] + [f"- ⚠️ {w}" for w in r["warnings"]]
    md += ["", "**הערות:**"] + [f"- {n}" for n in r["notes"]]
    return {"result": r, "markdown": "\n".join(md)}


# ── D23-F05: קנסות, ריבית והפרשי הצמדה, החזרי מס יתר (159א, 160, 185–187, 188, 190, 191, 195ב) ──
PIR = DATA["penalties_interest_refunds"]     # פרמטרים נקובים — D23-F04, נבדקים ב-param_check


def linkage_interest_calc(amount: float, d_from: date, d_to: date, index_ratio: float | None = None,
                          rate: float | None = None) -> dict:
    """159א(א): הפרשי הצמדה וריבית = סכום × שיעור עליית המדד בתקופה + ריבית 4% לשנה על הסכום *לאחר* ההצמדה.
    הנוסח אינו קובע: (1) אילו מדדים (כאן — המדד הידוע בכל תאריך, כמו `cpi`); (2) חישוב חלקי שנה (כאן — ימים/365, פשוטה);
    (3) מה קורה כשהמדד ירד (כאן — 'עליית מדד' ⇒ לא פחות מ-0). שלושתן הנחות מוצהרות בפלט."""
    r = PIR["linkage_interest_rate_159a"] if rate is None else rate
    days = (d_to - d_from).days
    out = {"amount": amount, "from": d_from.isoformat(), "to": d_to.isoformat(), "days": max(days, 0), "rate": r,
           "index_from": None, "index_to": None, "index_ratio_raw": 1.0, "index_ratio": 1.0,
           "linkage": 0.0, "linked_amount": amount, "interest": 0.0, "total_addition": 0.0, "warnings": []}
    if days <= 0:
        out["warnings"].append(f"התקופה ריקה ({d_from.isoformat()} עד {d_to.isoformat()}) — אין הפרשים")
        return out
    if index_ratio is None:
        kf, i_f = known_cpi(d_from)
        kt, i_t = known_cpi(d_to)
        raw = i_t / i_f
        out["index_from"], out["index_to"] = kf, kt
    else:
        raw = index_ratio
    ratio = max(1.0, raw)
    if index_ratio is not None and raw < 0.5:
        out["warnings"].append(f"--index-ratio={raw} נראה כשיעור עלייה ולא כמקדם — הפרמטר הוא מקדם (למשל 1.03 לעלייה של 3%)")
    if raw < 1.0:
        out["warnings"].append(f"המדד ירד בתקופה (מקדם {raw:.4f}) — חושב כ-0 הצמדה ('שיעור עליית המדד', 159א(א)); "
                               "לאמת מול הנחיות הרשות אם מתקיימת הצמדה שלילית")
    out["index_ratio_raw"], out["index_ratio"] = raw, ratio
    out["linkage"] = amount * (ratio - 1.0)                       # 159א(א): סכום × עליית המדד
    out["linked_amount"] = amount * ratio
    out["interest"] = out["linked_amount"] * r * days / 365.0     # 159א(א): 4% לשנה על הסכום לאחר הצמדה
    out["total_addition"] = out["linkage"] + out["interest"]
    return out


def penalties_interest_calc(kind: str, amount: float | None, tax_year: int | None = None, from_date: date | None = None,
                            to_date: date | None = None, due_date: date | None = None, paid_date: date | None = None,
                            payment_date: date | None = None, refund_date: date | None = None,
                            report_date: date | None = None, assessment_date: date | None = None,
                            fine_paid_date: date | None = None, index_ratio: float | None = None,
                            rate: float | None = None) -> dict:
    """הפרשי הצמדה וריבית לפי מקור החיוב. kind: unpaid-tax (187(א)(1)) | refund (159א(ג), 160(א)) |
    advance-late (190(א)(1)) | withholding (187(ג)(1)) | generic (186, 185, 191(ג3) ועוד — תאריכים מפורשים)."""
    rows, missing, warns, notes = [], [], [], []
    res: dict = {"kind": kind}
    eoy = (lambda y: date(y, 12, 31))
    if amount is None:
        missing.append("סכום הבסיס (מס / מקדמה / החזר / ניכוי) — בלי סכום אין חישוב")
    base_from = base_to = None
    no_fine = False
    rule = ""
    if kind == "unpaid-tax":
        rule = "187(א)(1)"
        if tax_year is None:
            missing.append("שנת המס של החוב (187(א)(1): ההפרשים מתום שנת המס). למי שיש לו תקופת שומה מיוחדת — תום התקופה המיוחדת במקום תום שנת המס; הזן --from-date")
        base_from = from_date or (eoy(tax_year) if tax_year else None)
        base_to = paid_date or to_date
        if base_to is None:
            missing.append("יום התשלום בפועל (או יום החישוב) — --paid-date")
        notes.append("187(ב): אין כפל — לא חל על תקופה שחייבים בה הפרשים לפי 185(2) או 186. 192: המנהל רשאי להקטין/לוותר אם הפיגור לא נגרם ממעשה או מחדל התלויים ברצון הנישום.")
    elif kind == "refund":
        rule = "159א(ג) / 160(א)"
        if tax_year is None:
            missing.append("שנת המס שלגביה הוגש הדוח (159א(ג): ההפרשים מתום שנת המס או מיום התשלום, המאוחר)")
        if payment_date is None:
            missing.append("מועד תשלום המס היתר (159א(ג): 'מתום שנת המס או מיום התשלום, לפי המאוחר'); לא הוזן — חושב מתום שנת המס, כלומר בהנחה ששולם עד תום שנת המס (ניכוי/מקדמות)")
        if tax_year:
            base_from = max(eoy(tax_year), payment_date) if payment_date else eoy(tax_year)
        if from_date:
            base_from = from_date
        base_to = refund_date or to_date
        if base_to is None:
            missing.append("יום ההחזר בפועל (או יום החישוב) — --refund-date")
        # מועדי ההחזר
        if tax_year and report_date:
            d90 = report_date + timedelta(days=PIR["refund_after_report_days_159a_b"])
            jul = date(tax_year + 1, 7, 31)
            due = max(d90, jul)
            rows.append(("מועד החזר לפי דוח — 159א(ב): המאוחר מבין 90 יום מההגשה ל-31 ביולי שלאחר שנת המס", due.isoformat(),
                         f"{d90.isoformat()} / {jul.isoformat()}"))
            res["refund_due_159a_b"] = due.isoformat()
            res["refund_hold_until_159a_b1"] = (report_date + timedelta(days=PIR["refund_hold_max_days_159a_b1"])).isoformat()
            notes.append("159א(ב) מותנה בדוח המבוסס על פנקסים קבילים (או מסמכים נאותים) ובכך שבשומה האחרונה לא נמצאו הפנקסים בלתי קבילים. "
                         "159א(ב1): אם חסרים דוחות (131/135) המנהל רשאי לעכב עד 90 יום מהגשתם.")
            if report_date > eoy(tax_year + PIR["refund_assessment_report_max_years_160a"]):
                warns.append(f"הדוח הוגש אחרי תום 6 שנים מתום שנת המס — 160(א) מחייב דוח שהוגש 'לא יאוחר מתום שש שנים' אחריה; החזר לפי 160 מוטל בספק")
        if tax_year and assessment_date:
            pay_year = payment_date.year if payment_date else tax_year
            a1 = _add_months(assessment_date, 12 * PIR["refund_after_assessment_years_160a"])
            a2 = eoy(pay_year + PIR["refund_after_tax_year_end_years_160a"])
            due160 = max(a1, a2)
            rows.append(("מועד החזר לפי שומה — 160(א): המאוחר מבין שנה מהשומה לשנתיים מתום שנת המס שבה שולם המס", due160.isoformat(),
                         f"{a1.isoformat()} / {a2.isoformat()}"))
            res["refund_due_160a"] = due160.isoformat()
            notes.append("160(א): 'שנת המס שבה שולם המס' — חושבה לפי שנת תאריך התשלום (או שנת המס אם לא הוזן); לאמת. "
                         "160(ב): אין החזר לשנה שלא הוגש עליה דוח / הוזנח / נישום מעל הדוח, אלא אם הוכח שאין מקור במרמה או מזיד; אינו חל על החזר אחרי השגה או ערעור.")
        if not report_date and not assessment_date:
            missing.append("מועד הגשת הדוח (159א(ב)) או יום עריכת השומה (160(א)) — לקביעת מועד ההחזר החוקי")
        notes.append("9(24): ריבית והפרשי הצמדה על מס ששולם ביתר פטורים ממס — אלא אם הם הכנסה עסקית של הנישום (2(1)). "
                     "159א(ד): החזר שהתברר שלא הגיע — חוב מס מתום שנת המס, למעט הפרשי ההצמדה והריבית שהוחזרו.")
    elif kind == "advance-late":
        rule = "190(א)(1)(א)"
        if tax_year is None:
            missing.append("שנת המס שלגביה נדרשה המקדמה (190(א)(1)(א): הקנס מסתיים במועד התשלום או בתום שנת המס, המוקדם)")
        if due_date is None:
            missing.append("המועד שנקבע לתשלום המקדמה (due-date) — 175; אם לא צוין מועד והמקדמה נקבעה כסכום כולל — מחצית התקופה (190(א)(1)(ד)); אם נדחה לפי 175(ו) — 190(א)(1)(ג)")
        end_cap = eoy(tax_year) if tax_year else None
        if paid_date is None:
            notes.append("לא הוזן יום תשלום — הקנס חושב עד תום שנת המס (הסוף המרבי לפי 190(א)(1)(א)). אם המקדמה שולמה קודם — הזן --paid-date.")
        if due_date and end_cap:
            late_to = min(paid_date, end_cap) if paid_date else end_cap
            days_late = ((paid_date or end_cap) - due_date).days
            res["days_late"] = days_late
            if days_late <= PIR["advance_late_days_190a1"]:
                rows.append(("פיגור", f"{days_late} ימים", f"אינו עולה על {PIR['advance_late_days_190a1']} ימים — אין קנס (190(א)(1)(א): 'יותר משבעה ימים')"))
                res["fine_190"] = 0.0
                no_fine = True
            base_from, base_to = due_date, late_to
            res["penalty_period_end"] = late_to.isoformat()
        notes.append("190(א)(1)(ב): לקנס מתווספים הפרשי הצמדה וריבית מתום תקופת הקנס עד תשלום הקנס; הקנס הוא חוב מס לעניין 195א. "
                     "190(ד): הקנס אינו 'מס ששולם' לעניין תביעת הקלה. 192: המנהל רשאי להקטין/לוותר אם הפיגור לא נגרם ממעשה או מחדל התלויים ברצון הנישום.")
    elif kind == "withholding":
        rule = "187(ג)(1)"
        if due_date is None:
            missing.append("המועד שבו היה חייב להעביר את הסכומים לפקיד השומה (due-date). אם הסכום כולל לתקופה ללא מועד מסוים — ההפרשים ממחצית התקופה (187(ג)(1) סיפא) — הזן --from-date")
        else:
            pm_year, pm = (due_date.year, due_date.month - 1) if due_date.month > 1 else (due_date.year - 1, 12)
            base_from = date(pm_year, pm, PIR["withholding_interest_start_day_187c"])
            rows.append(("תחילת התקופה — 187(ג)(1): היום ה-14 בחודש שקדם למועד ההעברה", base_from.isoformat(), ""))
        if from_date:
            base_from = from_date
        base_to = paid_date or to_date
        if base_to is None:
            missing.append("יום ההעברה בפועל (או יום החישוב) — --paid-date")
        missing.append("האם המקבל כלל את הסכום בדוחו (187(ג)(2)) — אז המועד נקבע לפי תום שנת המס של אותו דוח; לא מחושב כאן")
    elif kind == "generic":
        rule = "159א(א)"
        base_from, base_to = from_date, to_date or paid_date or refund_date
        if base_from is None or base_to is None:
            missing.append("תאריך התחלה וסיום (--from-date, --to-date) לפי הסעיף הרלוונטי (186 — תקופת הדחייה; 185(2) — מהגשת הערעור עד פסק הדין; 191(ג3)/189(ב)/195ח — מיום התשלום עד ההחזרה)")
    else:
        raise SystemExit(f"סוג לא מוכר: {kind}")
    res["rule"] = rule
    if amount is not None and base_from and base_to and not no_fine:
        lk = linkage_interest_calc(amount, base_from, base_to, index_ratio, rate)
        res["linkage"] = lk
        warns += lk["warnings"]
        rows += [("סכום הבסיס", ils(amount), ""), ("תקופה", f"{base_from.isoformat()} עד {base_to.isoformat()}", f"{lk['days']} ימים"),
                 (f"הצמדה למדד — {rule}",
                  ils(lk["linkage"]), f"מקדם {lk['index_ratio']:.4f}" + (f" (מדד {lk['index_from']} → {lk['index_to']})" if lk["index_from"] else " (מקדם שהוזן)")),
                 (f"ריבית {pct(lk['rate'])} לשנה על הסכום המוצמד — 159א(א)", ils(lk["interest"]), f"{lk['days']}/365"),
                 ("**סה\"כ הפרשי הצמדה וריבית**", f"**{ils(lk['total_addition'])}**", "")]
        res["total_addition"] = lk["total_addition"]
        res["grand_total"] = amount + lk["total_addition"]
        if kind == "advance-late" and lk["days"] and res.get("days_late", 0) > PIR["advance_late_days_190a1"]:
            res["fine_190"] = lk["total_addition"]
            if fine_paid_date:
                fp = linkage_interest_calc(lk["total_addition"], base_to, fine_paid_date, index_ratio, rate)
                res["fine_on_fine"] = fp["total_addition"]
                rows.append(("הפרשים על הקנס מתום תקופת הקנס עד תשלומו — 190(א)(1)(ב)", ils(fp["total_addition"]), f"{base_to.isoformat()} עד {fine_paid_date.isoformat()}"))
                warns += fp["warnings"]
            else:
                missing.append("יום תשלום הקנס (--fine-paid-date) — 190(א)(1)(ב): לקנס מתווספים הפרשים מתום תקופת הקנס")
        elif kind == "advance-late":
            res["fine_190"] = 0.0
    notes.append("הנחות החישוב: מדד ידוע בכל תאריך (כמו `cpi`); ריבית פשוטה ימים/365; עליית מדד שלילית = 0. הנוסח (159א(א)) אינו קובע שיטת חישוב לחלקי שנה — "
                 "לאמת מול מחשבון הרשות / הנחיית פקיד שומה לפני הגשה.")
    return {"rows": rows, "missing_facts": missing, "warnings": warns, "notes": notes, **res}


def _full_months(due: date, filed: date) -> int:
    """מספר חודשים מלאים (188(ה)) מ-due עד filed: n הגדול ביותר כך ש-_add_months(due, n) <= filed. אין הגדרה ב-188(ה) מעבר ל'חודש מלא' — המוסכמה מוצהרת בפלט."""
    n = 0
    while _add_months(due, n + 1) <= filed:
        n += 1
    return n


LATE_FILING_KINDS = {
    # kind: (סעיף, תיאור, מפתח סכום, חובה/שיקול דעת)
    "188a": ("188(א)", "אי-הגשת דוח שנתי במועד 132", "late_filing_monthly_base_2016_188a", "יוטל (חובה)"),
    "188a1": ("188(א1)", "אי-פירוט פעולה חייבת בדיווח (131(ז))", "late_filing_unreported_action_monthly_base_2016_188a1", "רשאי (שיקול דעת)"),
    "188c": ("188(ג)", "דוח לפי 161 או 171", "withholding_report_monthly_base_2016_188cd", "רשאי (שיקול דעת)"),
    "188d": ("188(ד)", "דוחות ניכוי 164–166", "withholding_report_monthly_base_2016_188cd", "יוטל (חובה)"),
    "188g": ("188(ז) רישא", "דוח לפי 135(1)", "late_filing_135_1_monthly_188g", "יוטל (חובה)"),
    "188g-late": ("188(ז) סיפא", "דוח לפי 135(1) אחרי המועד המאוחר שנקבע לבקשתו — due-date = המועד המאוחר", "late_filing_135_1_after_extension_monthly_base_2016_188g", "יוטל (חובה)"),
    "195b-online": ("195ב(א)", "עיצום כספי — דוח מקוון לא הוגש עד המועד ב-132/166", "online_filing_sanction_195b_a", "רשאי (שיקול דעת)"),
    "195b-exchanger": ("195ב(ב)", "עיצום כספי — חלפן כספים שלא הגיש דוח 141א", "currency_exchanger_sanction_195b_b", "רשאי (שיקול דעת)"),
}


def late_filing_calc(kind: str, due_date: date | None = None, filed_date: date | None = None, months: int | None = None,
                     monthly_amount: float | None = None, year: int | None = None) -> dict:
    """קנס/עיצום על אי-הגשת דוח: חודשים מלאים × סכום חודשי. סכומי 188 נקובים 2016 ומתואמים לפי 188(ח) — הסכום המתואם אינו בנוסח
    (נדרש --monthly-amount מהודעה ברשומות); סכומי 195ב לפי הערת העורך (2023–2026)."""
    if kind not in LATE_FILING_KINDS:
        raise SystemExit(f"סוג לא מוכר: {kind}")
    sec, desc, key, mand = LATE_FILING_KINDS[kind]
    missing, warns, notes, rows = [], [], [], []
    res: dict = {"kind": kind, "section": sec, "mandatory": mand.startswith("יוטל")}
    # חודשים
    if months is None:
        if due_date is None or filed_date is None:
            missing.append("מועד ההגשה החוקי (due-date; 132: 30.4 / 31.5 לחשבונאות כפולה או דוח עצמאי מקוון — או מועד שנקבע/הוארך) ויום ההגשה בפועל (filed-date) — או מספר חודשי פיגור מלאים (--months)")
        elif filed_date <= due_date:
            months = 0
            notes.append("הדוח הוגש במועד — אין קנס.")
        else:
            months = _full_months(due_date, filed_date)
            notes.append("188(ה): 'חודש' = חודש מלא. מוסכמה בחישוב: חודש מלא נספר כשחלף מספר שלם של חודשים לועזיים מהמועד (יום זהה בחודש; בחודש קצר — היום האחרון). "
                         "אם המועד חל בשבת/חג — 10(ג) לחוק הפרשנות (לא נבדק כאן). לאמת מול פקיד השומה.")
    res["months"] = months
    # סכום חודשי
    amount, amount_note = None, ""
    if kind.startswith("195b"):
        tbl = PIR[key]
        if monthly_amount is not None:
            amount, amount_note = monthly_amount, "סכום שהוזן"
        elif year is None:
            missing.append("שנה לצורך הסכום המעודכן ל-195ב (195ה: מתעדכן ב-1 בינואר) — --year; הנוסח נותן 2023–2026 בהערת העורך")
        elif str(year) in tbl:
            amount, amount_note = float(tbl[str(year)]), f"195ב לפי הערת העורך לשנת {year}"
        else:
            missing.append(f"הסכום לשנת {year} אינו בנוסח שבספרייה (2023–2026) — 195ה(ג): הודעה ברשומות; הזן --monthly-amount")
        notes.append("195ב(א)/(ג) 'רשאי' (שיקול דעת המנהל; 'יסוד סביר'); 195ג: תשלום תוך 30 ימים; 195ד: כתב טענות תוך 30 ימים (אינו מעכב תשלום). "
                     "היחס בין 188(א) ל-195ב(א) בדוח מקוון — לא מוכרע בנוסח; לאמת איזה מסלול הופעל. 195ח(ב): כתב אישום — אין עיצום.")
    else:
        nominal = PIR.get(key) if key in PIR else DATA["self_employed"]["penalties"].get(key)
        if monthly_amount is not None:
            amount, amount_note = monthly_amount, "סכום מתואם שהוזן — לאמת מול הודעה ברשומות (188(ח))"
        else:
            amount, amount_note = float(nominal), "הסכום הנקוב (2016) — לא מתואם"
            res["amount_is_nominal_2016"] = True
            if kind != "188g":
                warns.append("סכום 188 הנקוב (נכון לשנת 2016) מתואם ב-1 בינואר מדי שנה לפי עליית המדד (188(ח)); הסכום המתואם לשנת הפיגור אינו בנוסח — "
                             "החישוב להלן מהסכום הנקוב ואינו הסכום המוטל. לאמת מול הודעה ברשומות / פקיד שומה, והזן --monthly-amount")
                missing.append("הסכום המתואם בפועל לחודש לפי 188(ח) לשנת הפיגור — הודעת הרשות/רשומות")
            else:
                warns.append("188(ז) רישא: הסכום 200 ש\"ח אינו נושא הערת 'נכון לשנת 2016' בנוסח; 188(ח) מתאם 'הסכומים הנקובים' — לאמת אם ובאיזו שנה מתואם")
        notes.append("189(ב): הוגשה תביעה פלילית על אותה עבירה — אין קנס 188; שולם — יוחזר (עם הפרשים). 192: המנהל רשאי להקטין/לוותר אם הפיגור לא נגרם ממעשה או מחדל התלויים ברצון הנישום "
                     "(192 מזכיר 188 אך לא את 195ב).")
    res["monthly_amount"], res["amount_basis"] = amount, amount_note
    if months is not None and amount is not None:
        res["total"] = months * amount
        rows += [("סעיף", sec, desc), ("אופי", mand, ""), ("חודשי פיגור מלאים", str(months), ""),
                 ("סכום חודשי", ils(amount), amount_note), ("**סה\"כ**", f"**{ils(months * amount)}**", f"{months} × {ils(amount)}")]
    return {"rows": rows, "missing_facts": missing, "warnings": warns, "notes": notes, **res}


def deficit_fine_calc(deficit: float, tax_due: float, proved_no_negligence: bool | None = None, intentional: bool | None = None,
                      g1_grounds: bool | None = None, g1_imposed: bool = False, indicted: bool | None = None,
                      tax_year: int | None = None, fine_paid_date: date | None = None, index_ratio: float | None = None) -> dict:
    """קנס גירעון 191: (ב) 15% אם הגירעון > 50% מהמס ולא הוכח שלא התרשל; (ג) כפל (30%) אם טעמים סבירים למזיד;
    (ג1) 30% (שיקול דעת) אם גירעון > 500 אלף ₪ וגם > 50% מהמס ומחמש עילות; (ג2) אין כפל בין (ג1) ל-(ב)/(ג); (ג3) כתב אישום — אין קנס;
    (ה) הפרשי הצמדה וריבית על הקנס."""
    rows, missing, warns, notes = [], [], [], []
    ratio = deficit / tax_due if tax_due > 0 else float("inf")
    over50 = ratio > PIR_DEF["threshold"]                     # 191(ב): 'העולה על 50%' — חיוב חמור
    over500 = deficit > PIR_DEF["g1_threshold"]               # 191(ג1): 'העולה על 500 אלף'
    fine_b = deficit * PIR_DEF["pct_b"]
    fine_c = 2 * fine_b                                       # 191(ג): 'כפל הקנסות הנקובים בסעיף קטן (ב)'
    fine_g1 = deficit * PIR_DEF["pct_g1"]
    res: dict = {"deficit": deficit, "tax_due": tax_due, "ratio": ratio, "over_50pct": over50, "over_500k": over500}
    cands = {}
    if indicted:
        res.update({"fine": 0.0, "basis": "191(ג3)"})
        rows.append(("**קנס גירעון**", "**0 ₪**", "191(ג3): הוגש כתב אישום בשל אחת העילות — לא יחויב בקנס על הגירעון; ששילם — יוחזר בתוספת הפרשים"))
        return {"rows": rows, "missing_facts": missing, "warnings": warns, "notes": notes, **res}
    if indicted is None:
        missing.append("האם הוגש כתב אישום נגד הנישום בשל אותו מעשה (191(ג3) — אין קנס גירעון)")
    if not over50:
        rows.append(("סף 50% — 191(ב)/(ג1)", f"{pct(ratio)} ≤ 50%", "הגירעון אינו עולה על 50% מהמס — אין קנס לפי (ב) או (ג1)"))
    else:
        if proved_no_negligence is None:
            missing.append("האם הנישום הוכיח להנחת דעת פקיד השומה שלא התרשל בעריכת הדוח / באי מסירתו (191(ב)) — קובע אם קנס 15% חל")
        if proved_no_negligence is not True:
            cands["b"] = fine_b
        if intentional is None:
            missing.append("האם למנהל טעמים סבירים להאמין שהגירעון נוצר במזיד ומתוך כוונה להתחמק (191(ג))")
        elif intentional:
            cands["c"] = fine_c
            warns.append("191(ג): 'יווסף ... כפל הקנסות הנקובים בסעיף קטן (ב)' — חושב כקנס כולל של 30% (כפל 15%). הנוסח אינו מבהיר אם הכפל בא במקום 15% או נוסף לו (45%), "
                         "ואינו קובע סף 50% ל-(ג) במפורש — דורש הכרעת רו\"ח")
    if over50 and over500:
        if g1_grounds is None:
            missing.append("האם הגירעון נובע מאחת מחמש העילות ב-191(ג1) (פעולה חייבת בדיווח שלא דווחה; פעולה בניגוד להחלטת מיסוי מ-3 השנים שקדמו; עסקה מלאכותית/בדויה; חוות דעת/עמדה חייבת בדיווח שלא דווחה)")
        elif g1_grounds:
            cands["g1"] = fine_g1
    elif over50 and not over500:
        notes.append("191(ג1) אינו חל: הגירעון אינו עולה על 500,000 ₪ לשנה (הסכום נקוב; אין בנוסח הוראת תיאום — לאמת).")
    # בחירה
    chosen, basis = 0.0, "אין"
    if g1_imposed and "g1" in cands:
        chosen, basis = cands["g1"], "191(ג1)"
        notes.append("191(ג2): הוטל קנס לפי (ג1) — לא יוטל קנס לפי (ב) או (ג) על אותו גירעון.")
    elif "c" in cands:
        chosen, basis = cands["c"], "191(ג)"
    elif "b" in cands:
        chosen, basis = cands["b"], "191(ב)"
    if "g1" in cands and not g1_imposed:
        notes.append(f"191(ג1) 'רשאי': החלופה 30% ({ils(fine_g1)}) אינה מוטלת אלא אם פקיד השומה הטיל אותה (--g1-imposed). אם הוטלה — היא במקום (ב)/(ג) (191(ג2)).")
    res.update({"candidates": cands, "fine": chosen, "basis": basis})
    rows += [("גירעון", ils(deficit), ""), ("המס שהנישום חייב בו (בסיס ה-50%)", ils(tax_due), f"היחס {pct(ratio)}"),
             ("**קנס גירעון**", f"**{ils(chosen)}**", basis)]
    if chosen and tax_year:
        if tax_year >= 2029:
            warns.append("191(א): לדוח לשנת 2029 ואילך מוגדר 'גירעון' בנפרד למס ולתוספת למס (81ב(א)) — החישוב כאן אינו מפצל")
        if fine_paid_date:
            start = max(date(tax_year, 12, 31), date(1985, 2, 28))   # 191(ה): תום שנת המס או 28.2.1985, המאוחר
            lk = linkage_interest_calc(chosen, start, fine_paid_date, index_ratio)
            res["interest_on_fine"] = lk["total_addition"]
            rows.append(("הפרשי הצמדה וריבית על הקנס — 191(ה)", ils(lk["total_addition"]), f"{start.isoformat()} עד {fine_paid_date.isoformat()}"))
            warns += lk["warnings"]
        else:
            missing.append("יום תשלום הקנס (--fine-paid-date) — 191(ה): הפרשי הצמדה וריבית מתום שנת המס עד התשלום")
    elif chosen and not tax_year:
        missing.append("שנת המס (--tax-year) — לחישוב ההפרשים על הקנס לפי 191(ה)")
    notes.append("191(ד): הקנס כדין שומה לעניין 149–152 — ניתן להשיג עליו. 192 אינו כולל את 191(ב)–(ג1) ברשימת הקנסות שהמנהל רשאי להקטין (רק 191א, 191ג — ושם 'ג' הוא 'לירות' שלא הומרו) — הדרך היא השגה.")
    return {"rows": rows, "missing_facts": missing, "warnings": warns, "notes": notes, **res}


PIR_DEF = {"threshold": DATA["self_employed"]["penalties"]["deficit_threshold_pct_of_tax_191b"],
           "pct_b": DATA["self_employed"]["penalties"]["deficit_fine_pct_191b"],
           "pct_g1": DATA["self_employed"]["penalties"]["deficit_fine_pct_191g1"],
           "g1_threshold": DATA["self_employed"]["penalties"]["deficit_threshold_191g1"]}


def cmd_penalties(a) -> dict:
    p = lambda s: parse_date(s) if s else None
    if a.mode == "interest":
        if a.kind is None:
            raise SystemExit("--kind חובה ב-mode interest: unpaid-tax | refund | advance-late | withholding | generic")
        r = penalties_interest_calc(a.kind, a.amount, a.tax_year, p(a.from_date), p(a.to_date), p(a.due_date), p(a.paid_date),
                                    p(a.payment_date), p(a.refund_date), p(a.report_date), p(a.assessment_date), p(a.fine_paid_date),
                                    a.index_ratio, a.rate)
        title = f"הפרשי הצמדה וריבית — {r['rule'] or a.kind}"
    elif a.mode == "late-filing":
        if a.kind is None:
            raise SystemExit("--kind חובה ב-mode late-filing: " + " | ".join(LATE_FILING_KINDS))
        r = late_filing_calc(a.kind, p(a.due_date), p(a.filed_date), a.months, a.monthly_amount, a.year)
        title = f"קנס / עיצום על אי-הגשת דוח — {r['section']}"
    else:
        if a.deficit is None or a.tax_due is None:
            raise SystemExit("--deficit ו---tax-due חובה ב-mode deficit-fine")
        r = deficit_fine_calc(a.deficit, a.tax_due, a.proved_no_negligence, a.intentional, a.g1_grounds, a.g1_imposed,
                              a.indicted, a.tax_year, p(a.fine_paid_date), a.index_ratio)
        title = "קנס גירעון — 191"
    md = [f"### {title}", ""]
    if r["rows"]:
        md += ["| פריט | ערך | הערה |", "|---|---|---|"] + [f"| {x[0]} | {x[1]} | {x[2]} |" for x in r["rows"]]
    else:
        md.append("_לא ניתן לחשב — חסרות עובדות (ראו להלן)._")
    if r["missing_facts"]:
        md += ["", "**עובדות חסרות — לשאול את הלקוח (לא לנחש):**"] + [f"- {m}" for m in r["missing_facts"]]
    if r["warnings"]:
        md += ["", "**אזהרות:**"] + [f"- ⚠️ {w}" for w in r["warnings"]]
    md += ["", "**הערות:**"] + [f"- {n}" for n in r["notes"]]
    return {"result": r, "markdown": "\n".join(md)}


# ── דוח שנתי (חישוב מס כולל ליחיד) ─────────────────────────────────────
def cmd_annual(a) -> dict:
    j = json.loads(Path(a.input).read_text(encoding="utf-8"))
    for k, v in j.items():   # L1: סכומים שליליים אינם קבילים (הפסדים — לקזז לפני ההזנה)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v < 0:
            raise SystemExit(f"שדה '{k}' שלילי ({v}) — הזן סכומים חיוביים בלבד")
    _known = {"year", "age60", "salary", "business_income", "deductions", "rent_regular", "other_non_labor", "credit_points",
              "donations", "other_credits", "dividend", "dividend_significant", "capital_gain", "capital_gain_significant",
              "interest", "interest_rate", "rent_10pct", "withheld", "advances"}
    for k, v in j.items():
        if isinstance(v, str):
            raise SystemExit(f"שדה '{k}' הוא מחרוזת ({v!r}) — הזן מספר")
    _unknown = sorted(k for k in j if k not in _known and not k.startswith("_"))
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
    taxable_all = labor + other_nonlabor + sum(j.get(k, 0) for k in ("dividend", "dividend_significant", "capital_gain",
                                                                     "capital_gain_significant", "interest", "rent_10pct"))
    don = donation_calc(j.get("donations", 0), taxable_all, yp["year"]) if j.get("donations") else None   # L8: 46 — מינימום ותקרה
    credits = cp * yp["cp"] + (don["credit"] if don else 0.0) + j.get("other_credits", 0)
    ordinary = max(0.0, labor_tax + nonlabor_tax - credits)
    PR = IT["passive_income_rates"]
    passive = {
        "דיבידנד (מהותי)": (j.get("dividend_significant", 0), PR["dividend_significant_shareholder"]),
        "דיבידנד": (j.get("dividend", 0), PR["dividend_regular"]),
        "רווח הון ריאלי": (j.get("capital_gain", 0), PR["capital_gain_real_regular"]),
        "רווח הון — בעל מהותי": (j.get("capital_gain_significant", 0), PR["capital_gain_real_significant_shareholder"]),
        "ריבית": (j.get("interest", 0), j.get("interest_rate", PR["interest_unlinked_deposits"])),
        "שכירות — מסלול 10%": (j.get("rent_10pct", 0), PR["rent_residential_10pct_track"]),
    }
    passive_tax = sum(v * r for v, r in passive.values())
    capital_total = sum(v for k, (v, r) in passive.items()) + other_nonlabor   # 121ב(ה): הכנסה שאינה מיגיעה אישית — ממקור הוני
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
    if _unknown:
        md = (f"⚠️ **שדות לא מוכרים בקובץ הקלט נתעלמו מהם: {', '.join(_unknown)} — התוצאה אינה כוללת אותם. "
              f"שדות תקפים: {', '.join(sorted(_known))}.**\n\n") + md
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
    cap = cb.get("price_cap_by_year", {}).get(str(getattr(a, "year", None)), cb["price_cap_2026"])
    price = min(a.price, cap)
    red = cb["monthly_reduction_2026"].get(a.type, 0)
    yr = getattr(a, "year", None)
    ev_expired = bool(yr and yr > 2028 and red)
    if ev_expired:
        red = 0  # הוראת השעה להפחתת רכב ירוק — עד 31.12.2028
    rate = getattr(a, "rate", None) if getattr(a, "rate", None) is not None else cb["rate"]
    monthly = max(0.0, _round10(price * rate) - red)
    tax_m = monthly * a.marginal_rate
    md = table([
        ("מחיר מחירון (מתואם)", ils(a.price)),
        ("מחיר לחישוב (עד תקרה)", ils(price)),
        (f"שיעור שווי שימוש", pct(rate)),
        (f"הפחתה לרכב {a.type}", ils(red)),
        ("**שווי שימוש חודשי**", f"**{ils(monthly)}**"),
        (f"מס חודשי (שולי {pct(a.marginal_rate)})", ils(tax_m)),
        ("שווי שנתי / מס שנתי", f"{ils(monthly * 12)} / {ils(tax_m * 12)}"),
    ], "שווי שימוש ברכב צמוד")
    md += "\n\n_" + cb["note"] + " בנוסף — ב\"ל ובריאות על השווי (עד התקרה)._"
    if a.type == "hybrid":
        md += ("\n\n**⚠️ היברידי:** ההפחתה לפי תקנה 1(ג1) (הוראת שעה) חלה על רכב שנרשם **מ-1.1.2010**; רכב היברידי שנרשם קודם — "
               "לפי תקנה 1(ב1) ומסכומי התוספת שאינה בספרייה. תקנה 1(ה) אוסרת כפל הפחתות. לאמת מועד רישום לפני הסתמכות.")
    if ev_expired:
        md += "\n\n**⚠️ הוראת השעה להפחתת רכב ירוק חלה עד 31.12.2028 — לא הוחלה הפחתה לשנת %d (לאמת הארכה בחקיקה).**" % yr
    if not getattr(a, "rate", None):
        md += "\n\n**⚠️ שיעור 2.48% הוא מדרגה (7); תקנה 2(א) קובעת 2.6% כשהמחיר המשוקלל ל-2010 עד 123,000 ₪ — ניתן לעקוף עם --rate 0.026.**"
    w = only_data_year_warning(getattr(a, "year", None), "תקרת המחיר וההפחתות לרכב ירוק")
    if w:
        md += "\n\n**" + w + "**"
    return {"result": {"monthly_value": monthly, "monthly_tax": tax_m}, "markdown": md}


# ── תוספת מס על רווחים שלא חולקו (81ב–81ג) ──────────────────────────────
def retained_calc(accumulated, expenses=0.0, avg_expenses=0.0, net_assets=0.0, companies=1, waivers=0,
                  dividends=0.0, taxed_dividends=None, losses=0.0, exempt_profits=0.0, prev_excess=None,
                  exempt_option1=False):
    """81א–81ג: תוספת 2% על רווחים עודפים.
    exempt_option1 = החברה בחרה לחשב רווחים נצברים פטורים לפי פסקה (1) להגדרה (81א) — אז לפי 81ג(ג)
    הרצפה היא הגבוה מבין פסקאות (1) ו-(2) של 81ג(א) בלבד, בלי רצפת הנכסים של פסקה (3).
    accumulated = רווחים נצברים (77(א), בניכוי סכומים שיוחסו לבעל מניות) בתום השנה הקודמת;
    exempt_profits = רווחים נצברים פטורים (81א) — מופחתים לחישוב 'רווחים נצברים חייבים'.
    prev_excess = הרווחים העודפים בתום השנה הקודמת (לפטור 81ב(ב)(2)); ברירת מחדל — העודפים המחושבים."""
    rp = DATA["corporate"]["retained_profits_tax"]
    taxed_dividends = dividends if taxed_dividends is None else taxed_dividends
    taxable_acc = max(0.0, accumulated - exempt_profits)
    share = rp["base_threshold"] / max(1, companies - waivers)
    floors = {"750K (חלק החברה)": share, "הוצאות (השנה/ממוצע 3 שנים)": max(expenses, avg_expenses),
              "עלות נכסים נטו (81ג(א)(3))": net_assets}
    if exempt_option1 and exempt_profits > 0:
        floors.pop("עלות נכסים נטו (81ג(א)(3))")  # 81ג(ג)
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
                      a.dividends, a.taxed_dividends, a.losses, a.exempt_profits, a.prev_excess,
                      getattr(a, 'exempt_option1', False))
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
    if getattr(a, "year", None) in (None, 2025, 2026, 2027, 2028, 2029, 2030):
        md += ("\n\n_הערה: הוראות המעבר בסעיף 5 לחוק ההתייעלות הכלכלית (מיסוי רווחים לא מחולקים), ס\"ח 3343 עמ' 163 "
               "(הפחתת הרווחים העודפים לחברה שחילקה דיבידנד ששולם מס בשלו בשנים 2025–2030, והקלה לשנים 2026–2029 לפי חלוקה "
               "עד 30.11.2025) **אינן מחושבות כאן** — יש לבחון אותן בנפרד לפני הסתמכות על התוצאה._")
    md += ("\n\n_רצפת הנכסים והוצאות נמדדות **בתום שנת המס הנוכחית**; הרווחים הנצברים — **בתום השנה הקודמת** (81ג(א)). "
           "הגדרות: `lookup.py ordinance 81א` / `81ג`. התוספת אינה מותרת בניכוי (81ד) ואין עליה מקדמות (81ו(ב))._")
    return {"result": r, "markdown": md}


# ── D09-F05: רצפת הנכסים (81ג(א)(3)) והשוואת חלופות "רווחים נצברים פטורים" (81א) ──────
def retained_assets_calc(assets_cost: float, special_assets_cost: float = 0.0, equity: float = 0.0,
                         related_loan: float = 0.0, held_entities_cost: float = 0.0) -> dict:
    """81ג(א)(3): עלות נכסי החברה, בהפחתת עלות נכסים מיוחדים, הון עצמי ויתרת הלוואה מצד קשור (103),
    ובתוספת עלות חבר בני אדם מוחזק (10%+ מהזכות לרווחים) — והכול בתום שנת המס.
    assets_cost = עלות כלל הנכסים (מזומן, מלאי, יתרת מחיר מקורי/שווי רכישה בתוספת הפחת — "עלות" ב-81ג(א)(3));
    equity = הון מניות/פרמיה בלבד (עודפים אינם הון עצמי)."""
    net = assets_cost - special_assets_cost - equity - related_loan + held_entities_cost
    return {"net_assets": net, "negative": net < 0,
            "parts": {"עלות נכסי החברה": assets_cost, "נכסים מיוחדים (הפחתה)": special_assets_cost,
                      "הון עצמי (הפחתה)": equity, "הלוואה מצד קשור (הפחתה)": related_loan,
                      "חבר בני אדם מוחזק (תוספת)": held_entities_cost}}


def cmd_retained_assets(a) -> dict:
    r = retained_assets_calc(a.assets_cost, a.special_assets, a.equity, a.related_loan, a.held_cost)
    rows = [("עלות נכסי החברה בתום שנת המס", ils(a.assets_cost)),
            ("בהפחתת: עלות נכסים מיוחדים", f"({ils(a.special_assets)})"),
            ("בהפחתת: הון עצמי (מניות/פרמיה בלבד)", f"({ils(a.equity)})"),
            ("בהפחתת: יתרת הלוואה מצד קשור (103)", f"({ils(a.related_loan)})"),
            ("בתוספת: עלות חבר בני אדם מוחזק (10%+)", ils(a.held_cost)),
            ("**עלות נכסים נטו — רצפה 81ג(א)(3)**", f"**{ils(r['net_assets'])}**")]
    md = table(rows, "רצפת הנכסים — 81ג(א)(3)")
    if r["negative"]:
        md += "\n\n**התוצאה שלילית — הרצפה אינה מכריעה (הגבוה מבין 750 אלף / הוצאות / נכסים נטו).**"
    md += ("\n\n_הזן את התוצאה ב-`retained --net-assets`. עובדות שיש לברר ולא לנחש: אילו מהנכסים 'מיוחדים' ואיזה חריג חל "
           "(81ג(א)(3) 'נכסים מיוחדים' (1)–(6)); אישור רו\"ח לליווי פיננסי; האם החברה נדרשת להון עצמי לפי דין; "
           "האם 'עלות' כוללת הוספת הפחת; האם החזקה ב-10%+ בחבר בני אדם שרוב שוויו אינו נכסים מיוחדים. "
           "`lookup.py ordinance 81ג`._")
    return {"result": r, "markdown": md}


def retained_exempt_compare(accumulated, opt1_profits=0.0, special_assets_cost=0.0, opt2_profits=0.0, **kw) -> dict:
    """81א "רווחים נצברים פטורים" — בחירת הנישום בין חלופה (1) לחלופה (2):
    (1) רווחים מהסוגים (א)–(ד) בהפחתת עלות נכסים מיוחדים; בחירתה מסירה את רצפת הנכסים (81ג(ג));
    (2) רווחים מאותם סוגים שהופקו בשבע שנות המס שקדמו (כלשון הסעיף — ללא הפחתת נכסים מיוחדים; יש לאמת).
    kw — שאר פרמטרי retained_calc (expenses, avg_expenses, net_assets, companies, waivers, dividends ...)."""
    e1 = max(0.0, opt1_profits - special_assets_cost)
    runs = {"ללא פטור": retained_calc(accumulated, exempt_profits=0.0, **kw),
            "חלופה (1)": retained_calc(accumulated, exempt_profits=e1, exempt_option1=True, **kw),
            "חלופה (2)": retained_calc(accumulated, exempt_profits=opt2_profits, exempt_option1=False, **kw)}
    best = min(runs.items(), key=lambda kv: (kv[1]["tax"], kv[1]["excess"]))[0]
    return {"exempt_option1": e1, "exempt_option2": opt2_profits, "runs": runs, "best": best}


def cmd_retained_exempt(a) -> dict:
    kw = dict(expenses=a.expenses, avg_expenses=a.avg_expenses or 0.0, net_assets=a.net_assets, companies=a.companies,
              waivers=a.waivers, dividends=a.dividends, taxed_dividends=a.taxed_dividends, losses=a.losses,
              prev_excess=a.prev_excess)
    r = retained_exempt_compare(a.accumulated, a.opt1_profits, a.special_assets, a.opt2_profits, **kw)
    rows = [("רווחים נצברים (תום השנה הקודמת)", ils(a.accumulated)),
            ("פטורים — חלופה (1): רווחים בהפחתת נכסים מיוחדים", ils(r["exempt_option1"])),
            ("פטורים — חלופה (2): רווחי 7 שנים", ils(r["exempt_option2"]))]
    for k, v in r["runs"].items():
        rows.append((f"{k}: רווחים עודפים / תוספת 2%", f"{ils(v['excess'])} / {ils(v['tax'])}"
                     + (" — פטור 81ב(ב)" if v["exempt"] else "")))
    rows.append(("**החלופה המטיבה (לפי החישוב)**", f"**{r['best']}**"))
    md = table(rows, "השוואת חלופות רווחים נצברים פטורים — 81א, 81ג(ג)")
    md += ("\n\n_הבחירה בין החלופות היא של הנישום (81א). בחלופה (1) אין רצפת נכסים (81ג(ג)). "
           "סכום חלופה (2) לפי לשון הסעיף ('כל הרווחים הנצברים בפסקה (1) שהופקו בשבע שנות המס שקדמו') — "
           "ללא הפחתת נכסים מיוחדים; יש לאמת מול נוסח רשומות/הנחיות רשות המסים. "
           "הוראות המעבר של תיקון תשפ\"ה־3 אינן בספרייה (יש לאמת)._")
    return {"result": r, "markdown": md}


# ── חברות: שיעור דיבידנד (125ב, 126) ובדיקת חלוקה (302) ─────────────────────
def _add_months(d: date, n: int) -> date:
    """הוספת n חודשים לוחיים; יום שאינו קיים בחודש היעד — היום האחרון בו."""
    m0 = d.month - 1 + n
    y, m = d.year + m0 // 12, m0 % 12 + 1
    last = (date(y + (m // 12), m % 12 + 1, 1) - timedelta(days=1)).day
    return date(y, m, min(d.day, last))


def dividend_rate_calc(a) -> dict:
    """שיעור המס על דיבידנד לפי סוג המקבל. 125ב(1)–(5); 126(א)–(ה) לחברה ישראלית רגילה."""
    D = a.dividend
    corp = DATA["corporate"]["corporate_tax_rate"]            # 126(א)
    reg = IT["passive_income_rates"]["dividend_regular"]       # 125ב(1),(3),(4),(5) — 25%
    sig = IT["passive_income_rates"]["dividend_significant_shareholder"]  # 125ב(2),(3),(5) — 30%
    r: dict = {"dividend": D, "recipient": a.recipient, "missing_facts": [], "notes": []}
    if a.recipient in ("individual", "family-company", "foreign-corp"):
        # 125ב(2)/(3)/(5): מהותי במועד הקבלה או בכל עת ב-12 החודשים שקדמו (88)
        if a.material == "unknown":
            r["missing_facts"].append("האם המקבל היה בעל מניות מהותי (88: 10% לפחות באחד מאמצעי השליטה, לבדו או יחד עם אחר) "
                                      "בחברה המחלקת במועד הקבלה או בכל עת ב-12 החודשים שקדמו לו?")
            r["rate_if_regular"], r["rate_if_material"] = reg, sig
            r["tax_if_regular"], r["tax_if_material"] = D * reg, D * sig
            r["rate"] = r["tax"] = None
        else:
            r["rate"] = sig if a.material == "yes" else reg
            r["tax"] = D * r["rate"]
        r["basis"] = {"individual": "125ב(1)/(2)", "family-company": "125ב(3)", "foreign-corp": "125ב(5)"}[a.recipient]
        if a.recipient == "foreign-corp":
            r["notes"].append("תושב חוץ: שיעור הפנים בלבד — שיעור מופחת לפי אמנה למניעת כפל מס אינו מחושב כאן (יש לאמת בנוסח האמנה).")
        if a.recipient == "individual" and r["tax"] is not None:
            r["burden_on_pretax_profit"] = corp + (1 - corp) * r["rate"]   # 126(א) + 125ב על הנותר
    elif a.recipient == "public-inst":
        r["rate"], r["tax"], r["basis"] = reg, D * reg, "125ב(4)"          # דיבידנד שאינו פטור בלבד
        r["notes"].append("125ב(4) חל על דיבידנד שאינו פטור ממס בידי מוסד ציבורי/קופת גמל (9(2)); דיבידנד פטור — 0.")
    else:  # israeli-company: 126(ב)–(ה)
        r["basis"] = "126(ב)–(ה)"
        if a.source == "unknown" or (a.source == "israel" and a.payer_taxed == "unknown"):
            if a.source == "unknown":
                r["missing_facts"].append("האם הדיבידנד מקורו בהכנסות שהופקו/נצמחו בישראל (126(ב)) או מחוץ לישראל / מקורו מחוץ לישראל (126(ג))?")
            else:
                r["missing_facts"].append("האם החברה המחלקת (במישרין או בעקיפין) חייבת במס חברות (126(ב))?")
            r["rate"] = r["tax"] = None
        elif a.source == "israel" and a.payer_taxed == "yes":
            r["rate"], r["tax"] = 0.0, 0.0
            r["notes"].append("126(ב): לא נכללת בהכנסה החייבת. הערה: הכנסה שנקבע לה שיעור מס מיוחד — גם היא מוחרגת מההכנסה החייבת לפי (ב), אך אינה נבחנת כאן.")
        elif a.source == "israel":
            r["rate"], r["tax"] = corp, D * corp
            r["notes"].append("המחלקת אינה חייבת במס חברות — 126(ב) אינו חל; נכלל בהכנסה החייבת ב-126(א).")
        else:
            if a.holding_pct is None and not a.treaty:
                r["missing_facts"].append("שיעור ההחזקה באמצעי השליטה בחברה המחלקת (126(ג): 25% או יותר) או קיומו של הסכם למניעת כפל מס "
                                          "— עד אז מוצג חישוב ללא גילום")
            elig = (a.holding_pct or 0.0) >= 0.25 or a.treaty
            under = a.underlying_tax          # מס ששולם על ההכנסה שממנה חולק הדיבידנד
            wht = a.withholding_tax           # מס חוץ שנוכה מהדיבידנד עצמו
            if elig:
                grossed = D + under            # "הדיבידנד המגולם" — 126(ג)
                tax_before = grossed * corp    # 126(א) על ההכנסה המגולמת
                credit_raw = under + wht       # 126(ד) + זיכוי מס חוץ (חלק י' פרק ג')
                credit = min(credit_raw, tax_before)   # 126(ה): הזיכוי אינו עולה על המס; אין 205א
                r.update(grossed_up_income=grossed, tax_before_credit=tax_before, credit_claimed=credit_raw,
                         credit_allowed=credit, lost_excess_credit=credit_raw - credit, tax=tax_before - credit,
                         rate=(tax_before - credit) / D if D else 0.0)
                r["notes"].append("הנחה: --dividend הוא הדיבידנד ברוטו לפני ניכוי מס החוץ שנוכה ממנו; החישוב אינו בודק את הוכחת תשלום המס הזר.")
            else:
                credit = min(wht, D * corp)
                r.update(grossed_up_income=D, tax_before_credit=D * corp, credit_allowed=credit, tax=D * corp - credit,
                         rate=(D * corp - credit) / D if D else 0.0)
                r["notes"].append("ללא החזקה של 25% ובלי אמנה — אין גילום (126(ג)); מס חוץ שנוכה מהדיבידנד עצמו נבחן בנפרד לפי חלק י' פרק ג' (הזיכוי מוגבל למס הישראלי).")
    # 302 — מבחן הרווח ומבחן יכולת הפירעון (חוק החברות)
    chk = {}
    if a.profits is not None:
        chk["profit_test"] = D <= a.profits
        chk["profit_headroom"] = a.profits - D
    else:
        r["missing_facts"].append("יתרת הרווחים לפי 302(ב) לחוק החברות (עודפים לפי הדוחות המותאמים האחרונים, בניכוי חלוקות קודמות)")
    if a.financials_date and a.distribution_date:
        fd, dd = parse_date(a.financials_date), parse_date(a.distribution_date)
        chk["financials_cutoff"] = _add_months(dd, -6)          # 302(ב): לא מוקדם ביותר מ-6 חודשים
        chk["financials_fresh"] = fd >= chk["financials_cutoff"]
    if a.solvency == "unknown":
        r["missing_facts"].append("מבחן יכולת הפירעון 302(א): האם אין חשש סביר שהחלוקה תמנע מהחברה לעמוד בחבויותיה הקיימות והצפויות? (שיקול דעת הדירקטוריון — 307)")
    chk["solvency_declared"] = a.solvency
    r["distribution_check"] = chk
    return r


def cmd_dividend_rate(a) -> dict:
    r = dividend_rate_calc(a)
    names = {"individual": "יחיד", "family-company": "חברה משפחתית", "public-inst": "מוסד ציבורי/קופת גמל",
             "foreign-corp": "חבר בני אדם תושב חוץ", "israeli-company": "חברה ישראלית (126)"}
    rows = [("דיבידנד", ils(a.dividend)), ("מקבל", names[a.recipient]), ("בסיס", r["basis"] + " לפקודה")]
    if r.get("rate") is None and "rate_if_regular" in r:
        rows += [(f"אם אינו מהותי ({pct(r['rate_if_regular'])})", ils(r["tax_if_regular"])),
                 (f"אם מהותי ({pct(r['rate_if_material'])})", ils(r["tax_if_material"]))]
    elif r.get("rate") is None:
        rows.append(("**מס**", "**לא ניתן לחשב — חסרות עובדות**"))
    else:
        if "grossed_up_income" in r:
            rows += [("הכנסה מדיבידנד (מגולמת)", ils(r["grossed_up_income"])), ("מס חברות לפני זיכוי", ils(r["tax_before_credit"])),
                     ("זיכוי מותר", f"({ils(r['credit_allowed'])})")]
            if r.get("lost_excess_credit"):
                rows.append(("זיכוי עודף שאינו מועבר (126(ה); אין 205א)", ils(r["lost_excess_credit"])))
        rows += [("שיעור אפקטיבי על הדיבידנד", pct(r["rate"])), ("**מס**", f"**{ils(r['tax'])}**")]
        if "burden_on_pretax_profit" in r:
            rows.append(("נטל כולל על רווח לפני מס חברות (23% + 125ב על הנותר)", pct(r["burden_on_pretax_profit"])))
    md = table(rows, "שיעור המס על דיבידנד — 125ב, 126")
    c = r["distribution_check"]
    if "profit_test" in c:
        md += f"\n\n**302(א) מבחן הרווח:** {'עומד' if c['profit_test'] else 'אינו עומד'} (יתרה/חוסר: {ils(c['profit_headroom'])})."
    if "financials_fresh" in c:
        md += (f"\n\n**302(ב) עדכניות הדוחות:** הדוחות צריכים להיות לא מוקדמים מ-{c['financials_cutoff'].isoformat()} — "
               f"{'עומד' if c['financials_fresh'] else 'אינו עומד'}.")
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות (לשאול את המשתמש — לא לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    md += ("\n\n_לא כלול: מס יסף 121ב על דיבידנד ליחיד (`surtax`), רווחים כלואים 81א–81ו (`retained`), "
           "ניכוי במקור/הסכמי מס, וחבות בביטוח לאומי. נוסח: `lookup.py ordinance 125ב` / `126`; `lookup.py companies_law 302`._")
    return {"result": r, "markdown": md}


# ── העברת נכס לחברה (104א, 104ד(4), 104ז(א)) והחלפת מניות (104ח) ───────────
def restructure_calc(a) -> dict:
    d = parse_date(a.date)
    r: dict = {"type": a.type, "date": d.isoformat(), "conditions": [], "missing_facts": [], "notes": []}
    if a.type == "104a":
        # 104א(א)(1)(א): לפחות 90% בכל אחת מהזכויות מיד לאחר ההעברה
        if a.holding_after is None:
            r["missing_facts"].append("שיעור ההחזקה של המעביר בכל אחת מהזכויות בחברה (הון, הצבעה, רווחים...) מיד לאחר ההעברה")
        else:
            r["conditions"].append(("104א(א)(1)(א)", "החזקה של 90% לפחות בכל אחת מהזכויות", a.holding_after >= 0.90))
        # 104א(א)(3): יחס הזכויות שהוקצו = יחס שווי הנכס לשווי החברה מיד לאחר ההעברה
        if None in (a.rights_value, a.total_rights_value, a.asset_value, a.company_value_after):
            r["missing_facts"].append("שווי שוק של: הזכויות שהוקצו, כלל הזכויות בחברה, הנכס המועבר ושווי החברה מיד לאחר ההעברה (104א(א)(3))")
        else:
            lhs = a.rights_value / a.total_rights_value
            rhs = a.asset_value / a.company_value_after
            r["ratio_rights"], r["ratio_asset"] = lhs, rhs
            r["conditions"].append(("104א(א)(3)", f"יחס זכויות {pct(lhs)} מול יחס שווי {pct(rhs)} (נדרש שוויון)", abs(lhs - rhs) <= a.ratio_tol))
        if a.full_rights is None:
            r["missing_facts"].append("האם הועברו מלוא זכויות המעביר בנכס (104א(א) רישא)? במקרקעין/איגוד — 104א(ב1) מחייב זאת במפורש")
        else:
            r["conditions"].append(("104א(א) רישא; (ב1)", "העברת מלוא הזכויות בנכס", a.full_rights))
        if a.asset_kind == "inventory":
            r["conditions"].append(("104", "מלאי עסקי אינו 'נכס' — 104א אינו חל", False))
        elif a.asset_kind == "unknown":
            r["missing_facts"].append("סוג הנכס (מלאי עסקי, מיטלטלין לשימוש אישי ודירת מגורים שלא להשתכרות אינם 'נכס' לפי 104)")
        r["required_period_end"] = _add_months(d, 24)               # 103 "תקופה הנדרשת" (3): שנתיים מיום ההעברה
        r["notice_deadline"] = d + timedelta(days=30)               # 104ז(א): תוך 30 ימים ממועד ההעברה (תנאי)
        if a.notice_date:
            nd = parse_date(a.notice_date)
            r["conditions"].append(("104ז(א)", f"הודעה לפקיד השומה עד {r['notice_deadline'].isoformat()} (נמסרה {nd.isoformat()})",
                                    nd <= r["notice_deadline"]))
        else:
            r["missing_facts"].append("האם ומתי נמסרה הודעה לפקיד השומה (תנאי לפטור; מועד אחרון מחושב)")
        if a.asset_value is not None:
            r["purchase_tax_05"] = a.asset_value * 0.005            # 104ד(4): 0.5% משווי המכירה
        r["notes"].append("104ד(4): במקום מס שבח שלא חויב — מס רכישה 0.5% משווי הנכס (חל על מקרקעין; לנכס שאינו מקרקעין יש לבחון חבות). "
                          "104ה: רציפות מחיר מקורי ויום רכישה; 104ו: מחיר מקורי של המניות.")
    else:  # 104h — החלפת מניות
        r["request_deadline"] = d - timedelta(days=30)               # 104ח(ב)(1)(ה): בקשה 30 ימים לפחות לפני
        r["half_deadline"] = _add_months(d, 24)                      # 104ח(א): מחצית — 24 חודשים
        r["rest_deadline"] = _add_months(d, 48)                      # 104ח(א): יתרה — 48 חודשים
        if a.request_date:
            rd = parse_date(a.request_date)
            r["conditions"].append(("104ח(ב)(1)(ה)", f"בקשה למנהל עד {r['request_deadline'].isoformat()} (הוגשה {rd.isoformat()})",
                                    rd <= r["request_deadline"]))
        else:
            r["missing_facts"].append("מתי הוגשה בקשה למנהל (30 ימים לפחות לפני ההחלפה) והאם התקבל אישורו")
        if a.blocked_end:
            be = parse_date(a.blocked_end)
            r["half_deadline_blocked"] = max(r["half_deadline"], _add_months(be, 6))   # מניות חסומות: המאוחר
            r["rest_deadline_blocked"] = max(r["rest_deadline"], _add_months(be, 6))
        r["notes"].append("104ח היא דחיית אירוע המס (לא פטור): המס נגבה ביום המכירה — המוקדם מבין מכירת המניה המוקצית ותום תקופת הדחיה; "
                          "נדרשים נאמן, כל המניות של המעביר וצד קשור, ומניות שוות זכויות. ניכוי במקור והעברה תוך 7 ימים (104ח(ז)(2)). "
                          "חישוב המס בתום הדחייה (חלוקה לינארית, 91) אינו כלול.")
    r["all_met"] = bool(r["conditions"]) and all(c[2] for c in r["conditions"]) and not r["missing_facts"]
    return r


def cmd_restructure(a) -> dict:
    r = restructure_calc(a)
    title = "העברת נכס לחברה — 104א" if a.type == "104a" else "החלפת מניות — 104ח"
    rows = [("מועד", r["date"])]
    if a.type == "104a":
        rows += [("סוף 'התקופה הנדרשת' (103: שנתיים)", r["required_period_end"].isoformat()),
                 ("מועד אחרון להודעה (104ז(א): 30 ימים)", r["notice_deadline"].isoformat())]
        if "purchase_tax_05" in r:
            rows.append(("מס רכישה 0.5% (104ד(4)) — אם חל", ils(r["purchase_tax_05"])))
    else:
        rows += [("מועד אחרון להגשת בקשה (30 יום לפני)", r["request_deadline"].isoformat()),
                 ("תום דחייה — מחצית (24 חודשים)", r["half_deadline"].isoformat()),
                 ("תום דחייה — יתרה (48 חודשים)", r["rest_deadline"].isoformat())]
        if "half_deadline_blocked" in r:
            rows += [("מניות חסומות — מחצית (המאוחר)", r["half_deadline_blocked"].isoformat()),
                     ("מניות חסומות — יתרה (המאוחר)", r["rest_deadline_blocked"].isoformat())]
    md = table(rows, title)
    if r["conditions"]:
        md += "\n\n| סעיף | תנאי | מתקיים |\n|---|---|---|\n" + "\n".join(
            f"| {s} | {t} | {'כן' if ok else '**לא**'} |" for s, t, ok in r["conditions"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות (לשאול את המשתמש — לא לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    md += "\n\n_נוסח: `lookup.py ordinance 104א` / `104ד` / `104ז` / `104ח` / `103`. התנאים שבתקנות ובאישורי המנהל אינם נבחנים כאן._"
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
    rate = IT["passive_income_rates"]["capital_gain_real_significant_shareholder" if a.significant
                                      else "capital_gain_real_regular"]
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


# ── זיכוי ממס זר (סל אחד) + זיכוי עקיף לחברה (126(ג)–(ה)) ──────────────
def ftc_indirect_calc(dividend: float, withholding: float, underlying_tax: float, holding: float) -> dict:
    """126(ג): חברה נישומה (מחזיקה ≥25% מאמצעי השליטה בחברה האחרת) רשאית לבקש שיובאו בחשבון מסי החוץ —
    ההכנסה = "הדיבידנד המגולם" (הדיבידנד + המס ששולם על ההכנסה שממנה חולק); 126(ד) זיכוי בגובה מס החברות של החברה
    המחלקת; 126(ה) הזיכוי (כולל זיכוי ישיר לפי חלק י' פרק שלישי) לא יעלה על המס החל על ההכנסה מדיבידנד, ולא חל 205א.
    dividend = הדיבידנד ברוטו (לפני ניכוי במקור בחו"ל)."""
    rate = DATA["corporate"]["corporate_tax_rate"]          # 126(א)
    if holding < 0.25:
        raise SystemExit("126(ג): \"החברה הנישומה\" — מחזיקה ב-25% או יותר מאמצעי השליטה (88). בהחזקה נמוכה — רק זיכוי ישיר (--mode direct)")
    # (א) בלי בקשה: הדיבידנד נכלל בהכנסה החייבת (126(ג) רישה) — מס חברות, זיכוי ישיר על הניכוי במקור
    tax_a = dividend * rate
    credit_a = min(withholding, tax_a)
    # (ב) בבקשה: דיבידנד מגולם
    grossed = dividend + underlying_tax
    tax_b = grossed * rate
    credit_b = min(underlying_tax + withholding, tax_b)
    return {"rate": rate, "dividend": dividend, "withholding": withholding, "underlying_tax": underlying_tax,
            "direct": {"taxable": dividend, "il_tax": tax_a, "credit": credit_a, "net_il_tax": tax_a - credit_a,
                       "excess_foreign_tax": max(0.0, withholding - tax_a)},
            "indirect": {"grossed_up": grossed, "il_tax": tax_b, "credit": credit_b, "net_il_tax": tax_b - credit_b,
                         "lost_credit": max(0.0, underlying_tax + withholding - tax_b)},
            "best": "indirect" if tax_b - credit_b < tax_a - credit_a else "direct"}


def cmd_ftc(a) -> dict:
    if a.mode == "company-indirect":
        if a.dividend is None or a.holding is None:
            raise SystemExit("--mode company-indirect דורש --dividend (ברוטו), --holding, ו---underlying-tax או --sub-profit + --sub-tax")
        und = a.underlying_tax
        if und is None:
            if a.sub_profit is None or a.sub_tax is None:
                raise SystemExit("הזן --underlying-tax, או --sub-profit (רווח לפני מס בחברה הזרה) ו---sub-tax (המס הזר עליו)")
            after = a.sub_profit - a.sub_tax
            if after <= 0:
                raise SystemExit("רווח אחרי מס בחברה הזרה חייב להיות חיובי")
            und = a.sub_tax * min(1.0, a.dividend / after)        # המס המיוחס לחלק שחולק
        r = ftc_indirect_calc(a.dividend, a.withholding, und, a.holding)
        d, i = r["direct"], r["indirect"]
        md = [f"### זיכוי עקיף — דיבידנד מחברה זרה לחברה ישראלית (126(ג)–(ה)), מס חברות {pct(r['rate'])}", "",
              "| פריט | ללא בקשה (126(ג) רישה + זיכוי ישיר) | בבקשה — דיבידנד מגולם (126(ג)–(ה)) |", "|---|---|---|",
              f"| דיבידנד ברוטו | {ils(a.dividend)} | {ils(a.dividend)} |",
              f"| + מס חברות זר על ההכנסה שממנה חולק | — | {ils(und)} |",
              f"| **הכנסה חייבת** | {ils(d['taxable'])} | **{ils(i['grossed_up'])}** |",
              f"| מס חברות ישראלי | {ils(d['il_tax'])} | {ils(i['il_tax'])} |",
              f"| זיכוי: ניכוי במקור בחו\"ל ({ils(a.withholding)}) | ({ils(d['credit'])}) | — |",
              f"| זיכוי: מס חברות זר + ניכוי במקור, עד המס (126(ד),(ה)) | — | ({ils(i['credit'])}) |",
              f"| **מס לתשלום בישראל** | **{ils(d['net_il_tax'])}** | **{ils(i['net_il_tax'])}** |", "",
              f"**עדיף: {'בקשה לזיכוי עקיף' if r['best'] == 'indirect' else 'ללא בקשה (זיכוי ישיר בלבד)'}** "
              f"(חיסכון {ils(abs(d['net_il_tax'] - i['net_il_tax']))}).", "",
              "**דוגמה מחושבת (שיטה):** חברה זרה מרוויחה 120,000 ומשלמת מס חברות זר 20,000; מחלקת את כל היתרה — דיבידנד 100,000 "
              f"לחברה ישראלית המחזיקה 30%. דיבידנד מגולם = 100,000 + 20,000 = 120,000; מס {pct(r['rate'])} = {ils(120000 * r['rate'])}; "
              f"זיכוי עקיף 20,000 → מס בישראל {ils(120000 * r['rate'] - 20000)}. ללא בקשה: 100,000 × {pct(r['rate'])} = {ils(100000 * r['rate'])}."]
        if i["lost_credit"] > 0.5:
            md.append(f"\n**זיכוי שאינו מנוצל {ils(i['lost_credit'])} — אינו מועבר לשנים הבאות (126(ה): \"ולא יחולו הוראות סעיף 205א\").**")
        md.append("\n_126(ג): \"הכנסה שממנה חולק הדיבידנד\" כוללת הכנסה של חברה המוחזקת במישרין ≥50% בידי החברה האחרת (שכבה שנייה) — "
                  "הוסף את המס המיוחס לה ל---underlying-tax. 126(ב) (פטור בין-חברתי) חל רק על דיבידנד שמקורו בהכנסות שהופקו בישראל. "
                  "הזיכוי העקיף ניתן לפי בקשת החברה או לפי אמנה. `lookup.py ordinance \"126(ג)\"`._")
        return {"result": r, "markdown": "\n".join(md)}
    if a.foreign_income is None or a.foreign_tax is None or a.israeli_rate is None:
        raise SystemExit("--mode direct דורש --foreign-income, --foreign-tax, --israeli-rate")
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
           "דיבידנד מחברה זרה המוחזקת ≥25% בידי חברה ישראלית — זיכוי עקיף בבחירה: `ftc --mode company-indirect` (126(ג)–(ה))._")
    return {"result": {"credit": credit, "net_il_tax": il_tax - credit}, "markdown": md}


# ── זיכוי ממס זר ליחיד — תקרה לפי "סל" (199, 200(ב), 201(א), 204, 205א, 207ב) ─────
def ftc_individual_calc(total_ordinary: float, credit_points: float, foreign_ordinary: float, foreign_tax: float,
                        carry_forward: float = 0.0, special_income: float = 0.0, special_rate: float = 0.0,
                        special_foreign_tax: float = 0.0, special_carry: float = 0.0, year: int | None = None,
                        resident: bool = True, exempt: bool = False, lag_months: float = 0.0) -> dict:
    """יחיד תושב ישראל, סל אחד של הכנסה רגילה + סל אחד של הכנסה בשיעור מיוחד.
    204(ג): תקרת הזיכוי = יחס ההכנסה (הכנסות חוץ רגילות מהמקור ÷ כלל ההכנסה הרגילה) × מס ההכנסה על כלל ההכנסה הרגילה, לפני זיכוי לפי הסימן.
    204(ב): בשיעור מיוחד — עד המס החל בישראל על אותן הכנסות.  205א(א): עודף — קדימה 5 שנים, מאותו מקור.
    הנחה מסומנת: "מס ההכנסה על כלל ההכנסה הרגילה" = המס לאחר נקודות זיכוי אישיות (ולא כולל מס יסף 121ב)."""
    if foreign_ordinary > total_ordinary + 1e-9:
        raise SystemExit("204(ג): הכנסות החוץ הרגילות מהסל אינן יכולות לעלות על כלל ההכנסה הרגילה (הן חלק ממנה)")
    base = income_tax_calc(total_ordinary, credit_points, year=year)
    il_tax_total = base["tax_after_credits"]
    ratio = foreign_ordinary / total_ordinary if total_ordinary > 0 else 0.0     # 204(ג) "יחס ההכנסה"
    cap = ratio * il_tax_total                                                    # 204(ג) "תקרת הזיכוי"
    special_cap = special_income * special_rate                                   # 204(ב)
    blocked = None
    if not resident:
        blocked = "200(ב): לא יזוכו מסי ישראל לשנת מס אלא אם האדם היה תושב ישראל באותה שנה — אין זיכוי"
    elif exempt:
        blocked = "201(א): לא יופחתו מסי חוץ ששולמו בשל הכנסת חוץ הפטורה ממס בישראל — אין זיכוי"
    late = lag_months > 24
    eligible_o = 0.0 if (blocked or late) else foreign_tax
    eligible_s = 0.0 if (blocked or late) else special_foreign_tax
    cur_o = min(eligible_o, cap)
    carry_o = min(carry_forward if not blocked else 0.0, max(0.0, cap - cur_o))
    cur_s = min(eligible_s, special_cap)
    carry_s = min(special_carry if not blocked else 0.0, max(0.0, special_cap - cur_s))
    il_special_tax = special_cap
    credit = cur_o + carry_o + cur_s + carry_s
    return {"year": base["year"], "il_tax_on_ordinary": il_tax_total, "income_ratio": ratio, "ordinary_cap": cap,
            "ordinary_credit_current": cur_o, "ordinary_credit_carry": carry_o,
            "ordinary_excess_new": max(0.0, eligible_o - cur_o), "ordinary_carry_left": carry_forward - carry_o if not blocked else carry_forward,
            "special_cap": special_cap, "special_credit_current": cur_s, "special_credit_carry": carry_s,
            "special_excess_new": max(0.0, eligible_s - cur_s), "special_carry_left": special_carry - carry_s if not blocked else special_carry,
            "total_credit": credit, "il_tax_special": il_special_tax,
            "net_il_tax_ordinary": il_tax_total - cur_o - carry_o, "net_il_tax_special": il_special_tax - cur_s - carry_s,
            "blocked": blocked, "paid_late": late}


def cmd_ftc_individual(a) -> dict:
    if a.foreign_ordinary > a.ordinary_income:
        raise SystemExit("--foreign-ordinary חלק מ---ordinary-income ולכן אינו יכול לעלות עליו (204(ג))")
    if a.special_income and a.special_rate is None:
        raise SystemExit("--special-income דורש --special-rate (שיעור המס המיוחד בישראל, 204(ב))")
    r = ftc_individual_calc(a.ordinary_income, a.credit_points, a.foreign_ordinary, a.foreign_tax, a.carry_forward,
                            a.special_income, a.special_rate or 0.0, a.special_foreign_tax, a.special_carry, a.year,
                            not a.non_resident, a.exempt, a.lag_months)
    rows = [("כלל ההכנסה הרגילה (חייבת)", ils(a.ordinary_income)),
            ("מזה: הכנסות חוץ רגילות מהסל (נטו)", ils(a.foreign_ordinary)),
            ("יחס ההכנסה (204(ג))", f"{r['income_ratio']:.4f}"),
            ("מס הכנסה על כלל ההכנסה הרגילה (אחרי נקודות זיכוי)", ils(r["il_tax_on_ordinary"])),
            ("**תקרת הזיכוי — הכנסה רגילה (204(א),(ג))**", f"**{ils(r['ordinary_cap'])}**"),
            ("מס זר ששולם על הסל", ils(a.foreign_tax)),
            ("זיכוי בשנה מהמס הזר השוטף", ils(r["ordinary_credit_current"])),
            ("זיכוי מעודף משנים קודמות (205א(א))", ils(r["ordinary_credit_carry"])),
            ("עודף חדש להעברה (עד 5 שנים, אותו מקור)", ils(r["ordinary_excess_new"])),
            ("יתרת עודף ישן שלא נוצל", ils(r["ordinary_carry_left"]))]
    if a.special_income:
        rows += [(f"הכנסה בשיעור מיוחד {pct(a.special_rate)} — תקרה (204(ב))", ils(r["special_cap"])),
                 ("זיכוי — שוטף + עודף", ils(r["special_credit_current"] + r["special_credit_carry"])),
                 ("עודף חדש להעברה (שיעור מיוחד)", ils(r["special_excess_new"]))]
    rows.append(("**סה\"כ זיכוי**", f"**{ils(r['total_credit'])}**"))
    md = table(rows, "זיכוי ממס זר ליחיד — תקרה לפי סל (199–205א)")
    notes = []
    if r["blocked"]:
        notes.append(f"**{r['blocked']}**")
    if r["paid_late"]:
        notes.append("207ב: מס חוץ ששולם אחרי 24 חודשים מתום שנת המס — אינו בר זיכוי בשנה זו; יזוכה בשנת התשלום כנגד הכנסות חוץ מאותו מקור (שימו לב: חריג לרווחים שלא שולמו לפי 75ב).")
    notes.append("_הנחות: סל אחד לכל סוג; המס הזר מתורגם לשקלים לפי כללי המנהל (200(ג) — לא נקראו, יש לאמת שער/מועד). עודף משנים קודמות — הוזן כשהוא כבר מוצמד למדד (205א(א)) ובתוך חמש השנים; "
                 "סדר הניצול (שוטף לפני עודף) הוא הנחה. מס יסף (121ב) אינו נכלל והאם מס זר מזוכה כנגדו — לאמת. 206: המס הזר אינו מותר בניכוי. "
                 "אמנה יכולה לקבוע שיעור מרבי למקור ולשנות את שיטת הזיכוי (196) — יש לקרוא את נוסחה._")
    return {"result": r, "markdown": md + "\n\n" + "\n\n".join(notes)}


# ── מע"מ — סכום מס לפי מועד חיוב, מועד דוח תקופתי, סינון ניכוי תשומות (1, 2, 7, 38, 41, 47א, 67, 67א, 69א) ─────
VAT_DETAILED_TURNOVER = 500_000      # 69א(ז)(1): "מחזור עסקאותיו עולה על 500,000 שקלים חדשים" (נקוב; תחולה על דוח שהוגש מ-1.10.2025)
VAT_DETAILED_DUE_DAYS = 23           # 67א(ד)(1): "בתוך 23 ימים לאחר תקופת הדוח"
VAT_REGULAR_DUE_DAYS = 15            # 67(ב): "תוך חמישה עשר יום לאחר תקופת הדו״ח"
VAT_DEDUCTION_MONTHS = 6             # 38(א): "בתוך ששה חדשים מיום הוצאת החשבונית"


def _add_months(d: date, n: int) -> date:
    y, m = divmod(d.month - 1 + n, 12)
    y += d.year
    m += 1
    import calendar
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def vat_amount_calc(amount: float, basis: str, charge_date: date) -> dict:
    """סעיף 2: שיעור אחד, כפי שקבע שר האוצר בצו. השיעור נלקח מ-tax_data לפי מועד החיוב (סעיפים 22, 24, 29 — לא מועד החשבונית).
    18% מ-1.1.2025 (DATA.vat.rate_effective_from); 17% בשנים 2023–2024 (IT.history.<שנה>.vat — צו השיעור אינו בספרייה, 🟡)."""
    eff = parse_date(DATA["vat"]["rate_effective_from"])
    if charge_date >= eff:
        rate, src = DATA["vat"]["rate"], "tax_data.vat.rate (סעיף 2 + הצו; מ-1.1.2025)"
    else:
        h = IT.get("history", {}).get(str(charge_date.year))
        if not h or "vat" not in h:
            raise SystemExit(f"אין שיעור מע\"מ לשנת {charge_date.year} ב-tax_data.json — יש לאתר את הצו הרלוונטי")
        rate, src = h["vat"], f"tax_data.income_tax.history.{charge_date.year}.vat (🟡 צו השיעור אינו בספרייה)"
    if basis == "net":
        net = amount
        vat = round(net * rate, 2)
        gross = round(net + vat, 2)
    else:  # gross: המחיר כולל מס — סעיף 7 מגדיר "מחיר" כתמורה; האם הוסכם שהיא כוללת מס — עובדה שיש לאמת
        gross = amount
        net = round(gross / (1 + rate), 2)
        vat = round(gross - net, 2)
    return {"rate": rate, "rate_source": src, "charge_date": charge_date.isoformat(), "net": net, "vat": vat, "gross": gross}


def cmd_vat_amount(a) -> dict:
    cd = parse_date(a.charge_date) if a.charge_date else date.today()
    r = vat_amount_calc(a.amount, a.basis, cd)
    md = table([("מועד החיוב שנבחן", cd.strftime("%d.%m.%Y")), ("שיעור המס", pct(r["rate"])),
                ("מחיר העסקה ללא מס", f"{r['net']:,.2f} ₪"), ("מע\"מ", f"{r['vat']:,.2f} ₪"),
                ("סכום כולל מס", f"{r['gross']:,.2f} ₪")], "מע\"מ על עסקה (סעיפים 2, 7)")
    missing = []
    if not a.charge_date:
        missing.append("מועד החיוב (22 טובין — מסירה; 24 שירות — קבלת התמורה; 29(1א) בסיס מצטבר; 28/29(1) מקרקעין ומקדמות) — לא צוין; נלקח היום")
    missing.append("סוג העסקה: חייבת / שיעור אפס (30) / פטורה — החישוב מניח עסקה חייבת בשיעור הרגיל")
    if a.basis == "gross":
        missing.append("האם הסכום המוסכם כולל מע\"מ — החישוב מניח שכן (סעיף 7: המחיר הוא התמורה שהוסכמה)")
    notes = [f"מקור השיעור: {r['rate_source']}.",
             "שינוי שיעור — לפי מועד החיוב ולא מועד החשבונית (סעיפים 22–29); מקדמה שחויבה בעת תשלומה (29(1)) — לחשב לפי מועדה."]
    res = dict(r, missing_facts=missing)
    md += "\n\n" + "\n".join(f"- {n}" for n in notes) + "\n\n**עובדות חסרות — יש לשאול (אין לנחש):**\n" + "\n".join(f"- {m}" for m in missing)
    return {"result": res, "markdown": md}


def _vat_postpone(due: date, rest: set, friday_is_workday: bool = True) -> tuple[date, bool]:
    """67(ב1) / 67א(ה): אם בחמשת הימים שקדמו למועד היו לפחות שלושה ימי מנוחה — המועד ביום החול הרביעי שמתום ימי המנוחה הבאים ברצף.
    ימי מנוחה = שבת + החגים שהוזנו (--rest-days; אין לוח חגים). הרצף: רצף ימי המנוחה הכולל את יום המנוחה האחרון בחלון (כולל יום המועד עצמו אם הוא יום מנוחה)."""
    from datetime import timedelta
    def is_rest(d):
        return d.weekday() == 5 or d in rest or (not friday_is_workday and d.weekday() == 4)
    window = [due - timedelta(days=i) for i in range(1, 6)]
    in_win = [d for d in window if is_rest(d)]
    if len(in_win) < 3:
        return due, False
    last = due if is_rest(due) else max(in_win)
    while is_rest(last + timedelta(days=1)):
        last += timedelta(days=1)
    d, n = last, 0
    while n < 4:
        d += timedelta(days=1)
        if not is_rest(d):
            n += 1
    return d, True


def vat_report_calc(turnover: float, double_entry: bool, period_end: date, rest: set, year_ceiling: float | None,
                    detailed_permit: bool = False) -> dict:
    from datetime import timedelta
    if period_end < date(2025, 9, 1):
        raise SystemExit("הפקודה נתמכת לתקופות דיווח שנסתיימו מ-1.9.2025 (סף הדיווח המפורט 500,000 ₪ — תיקון 64; ספים קודמים: ר' references/vat.md)")
    detailed = turnover > VAT_DETAILED_TURNOVER or double_entry or detailed_permit          # 69א(ז)(1),(3)
    days = VAT_DETAILED_DUE_DAYS if detailed else VAT_REGULAR_DUE_DAYS                       # 67א(ד)(1) / 67(ב)
    raw = period_end + timedelta(days=days)                                                  # חוק הפרשנות 10(א): יום האירוע אינו נמנה
    due_pp, postponed = _vat_postpone(raw, rest)
    due_alt, post_alt = _vat_postpone(raw, rest, friday_is_workday=False)
    exempt_possible = year_ceiling is not None and turnover <= year_ceiling                  # הגדרת "עוסק פטור", סעיף 1
    return {"detailed_reporting": detailed, "period_basis": "monthly" if detailed else "bimonthly_default",
            "due_days": days, "due_raw": raw.isoformat(), "raw_weekday": HEB_DAYS[raw.weekday()],
            "postponed_67b1": postponed, "due_after_postponement": due_pp.isoformat(),
            "due_if_friday_not_chol": due_alt.isoformat(), "turnover_within_exempt_ceiling": exempt_possible,
            "exempt_ceiling": year_ceiling,
            "conservative_due": min(raw, due_pp).isoformat()}


def cmd_vat_report(a) -> dict:
    ye = parse_date(a.period_end)
    rest = {parse_date(x) for x in a.rest_days.split(",") if x.strip()} if a.rest_days else set()
    ceil = {2024: 120000, 2025: 120000, 2026: DATA["vat"]["exempt_dealer_ceiling_annual"]}.get(a.ceiling_year or ye.year)
    r = vat_report_calc(a.turnover, a.double_entry, ye, rest, ceil, a.detailed_permit)
    f = lambda s: (lambda d: f"{d.strftime('%d.%m.%Y')} (יום {HEB_DAYS[d.weekday()]})")(parse_date(s))
    rows = [("מחזור עסקאות (סעיף 1)", ils(a.turnover)),
            ("חייב בדיווח מפורט (69א(ז))", "כן" if r["detailed_reporting"] else "לא"),
            ("תקופת דיווח", "חודש (67א(א))" if r["detailed_reporting"] else "חודשיים (67(א2)) — אלא אם נקבעה תקופה ארוכה/קצרה יותר"),
            ("סוף תקופת הדוח", ye.strftime("%d.%m.%Y")),
            (f"מועד סטטוטורי ({'67א(ד)(1) — 23 ימים' if r['detailed_reporting'] else '67(ב) — 15 יום'})", f(r["due_raw"]))]
    if r["postponed_67b1"]:
        rows.append(("מועד אחרי דחייה (67(ב1)/67א(ה))", f(r["due_after_postponement"])))
        rows.append(("אם יום שישי אינו 'יום חול' — מועד חלופי 🟡", f(r["due_if_friday_not_chol"])))
    rows.append(("**המועד השמרני להגשה**", f"**{f(r['conservative_due'])}**"))
    md = table(rows, "מע\"מ — מועד דוח תקופתי (67, 67א, 69א)")
    notes = []
    if not a.rest_days:
        notes.append("**חגים וימי מנוחה נוספים לא נבדקו** — לא הוזנו ב---rest-days (אין לוח חגים). דחייה לפי 67(ב1) נבדקת רק לפי שבתות; הזן את ימי החג בטווח 5 הימים שלפני המועד.")
    if not r["postponed_67b1"] and parse_date(r["due_raw"]).weekday() == 5:
        notes.append("המועד חל בשבת — לפי סעיף 10(ג) לחוק הפרשנות (לא נקרא כאן; כמו בפקודת deadlines) מועד שחל בשבת עובר ליום ראשון 🟡; השמרני — יום שישי הקודם.")
    notes.append("תשלום והגשה מקוונים: מועד דוח מקוון שאינו מפורט (\"ה-19\") אינו בחוק ובתקנות שבספרייה — 🟡; תקנה 23ג(ג) — תשלום תוך 2 ימי עסקים מקליטה (לא נקרא כאן).")
    if r["detailed_reporting"] and ye < date(2025, 10, 1):
        notes.append("הסף 500,000 ₪ חל על דוח שהוגש מ-1.10.2025 (תיקון 64) — לבדוק תחולה.")
    if not r["detailed_reporting"]:
        notes.append("הערה לרו\"ח: כל עוסק שמחזורו מעל 500,000 ₪ חייב בדיווח מפורט חודשי (67א), ולכן תקרת 1,775,000 ₪ שב-67(א2) רלוונטית בפועל רק למי שמחזורו עד 500,000 ₪ — היחס בין הסעיפים אינו מוסדר בנוסח (🟡).")
    if r["turnover_within_exempt_ceiling"]:
        notes.append(f"המחזור אינו עולה על תקרת עוסק פטור ({ils(r['exempt_ceiling'])}) — ייתכן שהעוסק פטור ואינו מגיש דוח תקופתי; תלוי ברישום (53, 59), בסוג העסק (הרשימה אינה בספרייה) ובכך שהמחזור נבחן בכל עסקיו (סעיף 1).")
    missing = ["מחזור העסקאות בשנה שחלפה (או הצפוי בשנה השוטפת) — לפי הגדרת סעיף 1, ללא מכירת ציוד" if a.turnover == 0 else
               "האם המחזור כולל את כל עסקי העוסק ומנוכה ממנו מכירת ציוד (סעיף 1)",
               "האם חלה חובת הנהלת חשבונות כפולה (69א(ז)(1)) — אם לא צוין --double-entry",
               "מהם חודשי תקופת הדיווח שנקבעה לעוסק (זוגות החודשים לדוח דו-חודשי נקבעים בהוראות שר האוצר לפי 67(א) — אינם בספרייה) ואם המנהל התיר/קבע תקופה אחרת",
               "ימי חג/חול המועד בטווח 5 הימים שלפני המועד (אין לוח חגים בכלי)"]
    md += "\n\n" + "\n\n".join(f"- {n}" for n in notes) + "\n\n**עובדות חסרות — יש לשאול (אין לנחש):**\n" + "\n".join(f"- {m}" for m in missing)
    return {"result": dict(r, missing_facts=missing), "markdown": md}


def vat_input_calc(invoice_date: date, net_amount: float, claim_date: date | None, allocation: bool | None,
                   taxable_use: bool | None, cash_sanction: bool = False) -> dict:
    deadline = _add_months(invoice_date, VAT_DEDUCTION_MONTHS)                                 # 38(א)
    th = DATA["vat"]["invoice_allocation_threshold"]
    if invoice_date >= date(2026, 6, 1):
        threshold, th_note = th["from_2026_06"], "38(א1): 5,000 ₪"
    elif invoice_date >= date(2026, 1, 1):
        threshold, th_note = th["2026_jan_may"], "38(א1): 10,000 ₪ (ינואר–מאי 2026)"
    elif invoice_date.year in (2024, 2025):
        threshold, th_note = th[str(invoice_date.year)], f"🟡 {invoice_date.year}: {th[str(invoice_date.year)]:,} ₪ — מקורות משניים, אינו בנוסח המשולב"
    else:
        raise SystemExit("אין סף מספר הקצאה לחשבונית שהוצאה לפני 2024 ב-tax_data.json")
    reasons, missing = [], []
    if cash_sanction:
        reasons.append("38(א2): תשלום שהוטל בגינו עיצום כספי לפי חוק לצמצום השימוש במזומן — אין ניכוי, אלא אם הוכח למנהל ששולם מס כדין")
    if taxable_use is False:
        reasons.append("41: תשומה שאינה לשימוש בעסקה החייבת — אין ניכוי (תשומה מעורבת — שיעור יחסי, ר' תקנה 18 לתקנות)")
    elif taxable_use is None:
        missing.append("האם התשומה משמשת לעסקאות חייבות בלבד / פטורות / מעורבות (סעיף 41)")
    if net_amount > threshold:
        if allocation is False:
            reasons.append(f"38(א1): חשבונית מעל {threshold:,} ₪ ללא מספר הקצאה — אין ניכוי; בקשת מספר בדיעבד אינה מאריכה את מועד 38(א) (47(א2)(4))")
        elif allocation is None:
            missing.append(f"האם החשבונית (מעל {threshold:,} ₪ ללא מס) כוללת מספר הקצאה שהקצה המנהל")
    late = None
    if claim_date is None:
        missing.append("מועד הדוח שבו מתבקש הניכוי (38(א): בתוך 6 חודשים מיום הוצאת החשבונית)")
    else:
        late = claim_date > deadline
        if late:
            reasons.append(f"38(א): הניכוי נדרש אחרי {deadline.strftime('%d.%m.%Y')} — חלפו 6 חודשים; המנהל רשאי להאריך עד 5 שנים (116(א)) — נדרשת בקשה; אין זכות")
    status = "אין ניכוי / לא ניתן לאשר" if reasons else ("חסרות עובדות — לא ניתן להכריע" if missing else "ניתן לנכות לפי הבדיקות שבוצעו")
    return {"deadline_38a": deadline.isoformat(), "allocation_threshold": threshold, "threshold_note": th_note,
            "over_threshold": net_amount > threshold, "late": late, "blockers": reasons, "missing_facts": missing, "status": status}


def cmd_vat_input(a) -> dict:
    inv = parse_date(a.invoice_date)
    claim = parse_date(a.claim_date) if a.claim_date else None
    r = vat_input_calc(inv, a.net_amount, claim, a.allocation_number, a.taxable_use, a.cash_sanction)
    rows = [("תאריך החשבונית", inv.strftime("%d.%m.%Y")), ("סכום ללא מס", ils(a.net_amount)),
            ("מועד אחרון לניכוי (38(א) — 6 חודשים)", parse_date(r["deadline_38a"]).strftime("%d.%m.%Y")),
            ("סף מספר הקצאה", f"{r['allocation_threshold']:,} ₪ ({r['threshold_note']})"),
            ("מעל הסף", "כן" if r["over_threshold"] else "לא"), ("**מסקנה**", f"**{r['status']}**")]
    md = table(rows, "ניכוי מס תשומות — סינון ראשוני (38, 41)")
    if r["blockers"]:
        md += "\n\n**חסמים:**\n" + "\n".join(f"- {b}" for b in r["blockers"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — יש לשאול (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += ("\n\n- בדיקות נוספות שלא בוצעו: חשבונית מס כדין על שם העוסק (38(א), 40א), רכב/אירוח/טובות הנאה (תקנות 14–16), "
           "תשומות לפני רישום (40), חשבונית פיקטיבית (50). הסף נבחן לפי תאריך החשבונית — הנוסח אינו מפרש אם לפי מועד הוצאתה או מועד הניכוי 🟡.")
    ph = 29112 if inv >= date(2026, 7, 1) else None
    if ph:
        md += f"\n- 47א (חובת הקונה): רכישה בין 362 ל-{ph:,} ₪ — חשבונית מס או תשלום בהעברה/אשראי/שיק למוטב בלבד; {ph:,} ₪ ומעלה — חשבונית מס וללא מזומן (הסכומים מיולי 2026; ערך הרכישה — הנוסח אינו מבחין בין ברוטו לנטו 🟡)."
    return {"result": r, "markdown": md}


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
    cap_rate = IT["passive_income_rates"]["capital_gain_options_102_capital_track"]
    tax = work * marginal + capital * cap_rate
    md = table([
        ("תמורה", ils(proceeds)), ("מחיר מימוש", ils(cost)), ("רווח כולל", ils(gain)),
        ("רכיב עבודה (ממוצע 30 יום לפני הקצאה − מחיר מימוש)" if a.public else "רכיב עבודה (חברה פרטית — אין)", ils(work)),
        (f"רכיב הוני ({pct(cap_rate)})", ils(capital)),
        (f"מס על רכיב העבודה (שולי {pct(marginal)})", ils(work * marginal)),
        ("מס על הרכיב ההוני", ils(capital * cap_rate)),
        ("**סה\"כ מס**", f"**{ils(tax)}**"),
    ], "אופציות/RSU — סעיף 102, מסלול רווח הון עם נאמן")
    if work_capped:
        md += "\n\n**רכיב העבודה הוגבל לשווי ההטבה במועד המימוש (102(ב)(3) סיפא); הרכיב ההוני — 0.**"
    if raw_gain < 0:
        md += f"\n\n**הפסד {ils(-raw_gain)} — אין מס; בדוק קיזוז לפי סעיף 92.**"
    md += ("\n\n_בתנאי 24 חודשים מההקצאה בנאמן; מכירה מוקדמת — כל הרווח הכנסת עבודה. רכיב העבודה — גם ב\"ל ובריאות; "
           "מס יסף 3% על הכל ו-2% על הרכיב ההוני מעל הסף. עובד שעבר לחו\"ל — ייחוס לפי תקופות._")
    return {"result": {"work": work, "capital": capital, "tax": tax}, "markdown": md}


# ── נקודות זיכוי (33א–45, 66) ───────────────────────────────────────────
CPT = IT["credit_points"]


def _child_pts(table_: dict, age: int) -> float:
    if age < 0 or age > 18:
        return 0.0
    if 6 <= age <= 17:
        return table_["6-17"]
    return table_.get(str(age), 0.0)


def _months_in_year(start_idx_month: tuple[int, int], n_from: int, n_to: int, year: int) -> int:
    """כמה מהחודשים n_from..n_to (1 = חודש start) נופלים בשנת year."""
    y0, m0 = start_idx_month
    cnt = 0
    for n in range(n_from, n_to + 1):
        k = y0 * 12 + (m0 - 1) + (n - 1)
        if k // 12 == year:
            cnt += 1
    return cnt


def oleh_points(aliyah: date, year: int) -> tuple[float, list[str]]:
    """35(א),(ג): חודש העלייה נספר כחודש הראשון (הנחה — מסומנת בפלט)."""
    sched = CPT["oleh_schedule_from_2022"] if aliyah.year >= 2022 else CPT["oleh_schedule_before_2022"]
    pts, n, parts = 0.0, 1, []
    for length, per in sched:
        k = _months_in_year((aliyah.year, aliyah.month), n, n + length - 1, year)
        if k:
            pts += k * per
            parts.append(f"{k} חודשים × {per:.4g}")
        n += length
    return pts, parts


def soldier_points(discharge: date, service_months: float, woman: bool, year: int) -> tuple[float, int]:
    """39א: החודשים 1..36 שלאחר החודש שבו הסתיים השירות הסדיר."""
    full = CPT["soldier_39a_full_service_months_woman" if woman else "soldier_39a_full_service_months_man"]
    per = CPT["soldier_39a_full_per_month"] if service_months >= full else CPT["soldier_39a_partial_per_month"]
    nxt = discharge.year * 12 + discharge.month   # החודש שלאחר חודש השחרור (0-based index + 1)
    k = _months_in_year((nxt // 12, nxt % 12 + 1), 1, CPT["soldier_39a_months"], year)
    return k * per, k


def reservist_points(days: int, year: int) -> tuple[float, str]:
    """39ב — ימי מילואים כלוחם בשנת המס הקודמת."""
    if year in (2026, 2027):
        t = CPT["reservist_39b_temp_2026_2027"]
        if days < 30:
            return 0.0, "הוראת שעה 2026–2027: פחות מ-30 ימים — אין נקודות"
        if days < 40:
            return t["30-39"], "הוראת שעה 39ב(א)(1)"
        if days < 50:
            return t["40-49"], "הוראת שעה 39ב(א)(2)"
        extra = (days - 50) // t["step_days"] * t["step"]
        return min(t["max"], t["50+"] + extra), "הוראת שעה 39ב(א)(3)–(4)"
    t = CPT["reservist_39b_permanent"]
    if days < t["min_days"]:
        return 0.0, "פחות מ-20 ימים"
    return min(t["max"], t["base"] + (days - t["min_days"]) // t["step_days"] * t["step"]), "39ב(א)(1)–(2)"


def degree_points(kind: str, end_year: int, study_years: int, year: int) -> tuple[float, str]:
    """40ג: מסיום 2023 — כמספר שנות הלימוד (עד 3 / 2), החל בשנה שלאחר הסיום; סיום 2014–2022 — שנה אחת
    (השנה שלאחר הסיום או זו שאחריה, לבחירה — כאן מונחת השנה שלאחר הסיום)."""
    pts = CPT["degree_first_40c"] if kind == "first" else CPT["degree_second_40c"]
    mx = CPT["degree_first_max_years"] if kind == "first" else CPT["degree_second_max_years"]
    if 2014 <= end_year <= 2022:
        yrs = [end_year + 1]
        note = "סיום 2014–2022: שנת מס אחת — הונחה השנה שלאחר הסיום (אפשר לבחור בשנה שאחריה)"
    else:
        yrs = list(range(end_year + 1, end_year + 1 + min(max(1, study_years), mx)))
        note = f"שנות מס {yrs[0]}–{yrs[-1]}"
    return (pts if year in yrs else 0.0), note


def credit_points_calc(a) -> dict:
    """מחזיר רשימת פריטים: (סעיף, תיאור, נקודות, רק-יגיעה-אישית) + שאלות פתוחות."""
    year = a.year or DATA_YEAR
    yp = year_params(year)
    rows, questions = [], []
    if year < 2024 and (a.child or []):
        questions.append("שנת מס לפני 2024: לוח נקודות הילדים כאן הוא נוסח 66(ג) ו-40(ב) מ-1.1.2024 (ס\"ח 3184, סעיף 3); לשנים קודמות — לאמת מול הנוסח כפי שהיה לפני התיקון")

    def add(sec, desc, pts, labor_only=False):
        if pts:
            rows.append({"section": sec, "item": desc, "points": pts, "labor_only": labor_only})

    if a.resident:
        add("34", "תושב ישראל", CPT["resident"])
        add("36", "זיכוי נסיעה (תושב)", CPT["travel"])
    else:
        questions.append("לא סומן --resident: נקודות 34 ו-36 (2.25) ניתנות רק לתושב ישראל")
    if a.woman:
        add("36א", "אישה", CPT["woman"])
    # ילדים
    births = [int(x) for x in (a.child or [])]
    if births and not a.parent:
        raise SystemExit("יש ילדים — חובה --parent mother|father (וגם --family אם אין שני הורים בבית)")
    fam = a.family
    one_parent_bonus = 0.0
    for b in births:
        age = year - b
        if age < 0:
            continue
        if fam == "two-parent":
            if a.parent == "mother":
                pts, sec = _child_pts(CPT["child_mother_66c4"], age), "66(ג)(4)(א)"
            else:
                pts, sec = _child_pts(CPT["child_father_66c5"], age), "66(ג)(5)"
        elif fam == "single-custodial":
            pts, sec = _child_pts(CPT["child_single_parent_40b1"], age) if age <= 18 else 0.0, "40(ב)(1)"
        else:   # single-noncustodial — 40(ב)(1א) (לוח האב)
            pts, sec = _child_pts(CPT["child_father_66c5"], age), "40(ב)(1א)"
        if b in (a.defer_birth_point or []) and age == 0:
            pts -= 1; sec += " + 66(ג)(4)(א1)/40(ב)(1א1) נקודה נדחתה לשנה הבאה"
        if b in (a.defer_birth_point or []) and age == 1:
            pts += 1; sec += " + נקודת שנת הלידה שנדחתה (66(ג)(4)(א1)/40(ב)(1א1))"
        add(sec, f"ילד יליד {b} (גיל {age} בשנת המס)", pts, labor_only=True)
    if births and fam == "single-custodial":
        questions.append("40(ב)(1): רק אם הילדים נמצאים אצלך, כלכלתם עליך, ואינך זכאי/ת לנקודה לפי 37")
        if a.one_parent_child and a.separated:
            raise SystemExit("--one-parent-child (הורה נפטר/לא רשום) ו---separated (הורים חיים בנפרד) — מצבים שונים; בחר אחד")
        if a.one_parent_child:
            add("40(ב)(1ב)", "ילד להורה אחד (הורה נפטר / לא רשום)", CPT["single_parent_one_parent_child_40b1b"], labor_only=True)
        elif a.separated:
            add("40(ב)(2)", "הורים החיים בנפרד — ההורה הזכאי לפי 40(ב)(1)", CPT["separated_parents_40b2"])
        else:
            questions.append("הורה עצמאי: האם ההורה השני נפטר/לא רשום (--one-parent-child) או שההורים חיים בנפרד (--separated)? "
                             "כל אחד מזכה בנקודה נוספת — 40(ב)(1ב) / 40(ב)(2)")
    if births and fam == "single-noncustodial":
        if a.support_share is None:
            questions.append("40(ב)(2): אם כלכלת הילדים מחולקת — הזן --support-share (חלקך בהוצאות, 0–1) לנקודה או חלקה")
        elif a.support_share > 0:
            add("40(ב)(2)", f"הורה שאינו משמורן — חלק {pct(a.support_share)} בכלכלה", CPT["separated_parents_40b2"] * min(1.0, a.support_share))
    if a.disabled_children:
        add("45(א)", f"{a.disabled_children} ילדים משותקים/עיוורים/עם מוגבלות שכלית–התפתחותית",
            CPT["disabled_child_45"] * a.disabled_children)
        questions.append("45(ג): רק אם לא נדרש זיכוי לפי 44 (החזקה במוסד) בעד אותו ילד; תנאים בתקנות (45(ד))")
    if a.spouse_support:
        if not a.calc:
            raise SystemExit("--spouse-support (37) דורש --calc separate|joint: בחישוב נפרד — 1⁄2 נקודה בלבד (66(ג)(2))")
        add("37" + (" + 66(ג)(2)" if a.calc == "separate" else ""), "כלכלת בן זוג — יחיד מוטב (גיל פרישה/עיוור/נכה)",
            CPT["spouse_support_37_separate"] if a.calc == "separate" else CPT["spouse_support_37"])
    if a.remarried_alimony:
        add("40א", "גרוש שנישא מחדש ומשלם מזונות", CPT["remarried_alimony_40a"])
    if a.teen:
        add("40ב", "מלאו לו/לבן זוגו 16 אך לא 18", CPT["teen_40b"])
    # עולה / תושב חוזר
    if a.aliyah_date:
        d = parse_date(a.aliyah_date)
        p, parts = oleh_points(d, year)
        add("35(א)", f"עולה מ-{d.strftime('%d.%m.%Y')}: " + (" + ".join(parts) or "—"), p)
        questions.append("35: חודש העלייה נספר כחודש הראשון (הנחה); היעדרות רצופה של 6 חודשים–3 שנים אינה נמנית לבקשתך (35(ג)) — "
                         "ואז התקופה נדחית; הזיכוי ניתן רק בפעם הראשונה")
    if a.returning_date:
        d = parse_date(a.returning_date)
        lo, hi = (parse_date(x) for x in CPT["returning_resident_window"])
        if lo <= d <= hi:
            p, parts = oleh_points(d, year)
            add("35(ד) תושב חוזר", "שב 16.5.2010–30.9.2012 אחרי 6 שנים: " + (" + ".join(parts) or "—"), p)
        else:
            questions.append(f"תושב חוזר ששב ב-{d.strftime('%d.%m.%Y')}: הגדרת \"תושב חוזר\" ב-35(ד) חלה רק על מי ששב "
                             "16.5.2010–30.9.2012 — אין נקודות לפי 35 (בדוק פטורים לפי 14 ו'תושב חוזר ותיק')")
    if a.discharge_date:
        if a.service_months is None:
            raise SystemExit("--discharge-date (39א) דורש --service-months (חודשי שירות סדיר מלאים)")
        d = parse_date(a.discharge_date)
        p, k = soldier_points(d, a.service_months, a.woman, year)
        add("39א", f"חייל משוחרר ({k} חודשים בשנת המס מתוך 36)", p, labor_only=True)
    if a.reserve_days is not None:
        p, note = reservist_points(int(a.reserve_days), year)
        add("39ב", f"מילואים כלוחם {int(a.reserve_days)} ימים בשנה הקודמת ({note})", p)
        if year in (2026, 2027):
            questions.append("39ב: הוראת השעה ל-2026–2027 קוראת 30/40/50 ימים — לאמת מול נוסח תיקון 283 ברשומות")
    deg = vo = None
    if a.degree:
        if a.degree_end_year is None:
            raise SystemExit("--degree דורש --degree-end-year (ו---study-years)")
        deg = degree_points(a.degree, a.degree_end_year, a.study_years or 3, year)
    if a.vocational_end_year:
        vy = [a.vocational_end_year + 1] if 2018 <= a.vocational_end_year <= 2022 else \
            list(range(a.vocational_end_year + 1, a.vocational_end_year + 1 + min(max(1, a.vocational_years or 1), CPT["vocational_max_years"])))
        vo = (CPT["vocational_40d"] if year in vy else 0.0, f"שנות מס {vy[0]}–{vy[-1]}")
    if deg and vo and deg[0] and vo[0]:
        questions.append("40ה: זכאי גם לתואר וגם לתעודת מקצוע — יש לבחור אחד; נבחר הגבוה")
        if vo[0] > deg[0]:
            deg = None
        else:
            vo = None
    if deg:
        add("40ג", f"תואר {'ראשון' if a.degree == 'first' else 'שני'} — {deg[1]}", deg[0])
        questions.append("40ג(ה): בכפוף להמצאת אישור זכאות לתואר; 40ג(ג1) — אפשר לדחות לאחר התמחות")
    if vo:
        add("40ד", f"תעודת מקצוע — {vo[1]}", vo[0])
    if yp["year"] != DATA_YEAR:
        questions.append(f"הלוחות לפי נוסח הסעיפים הנוכחי (ספריית החקיקה) — לשנת {yp['year']} יש לוודא שלא חל נוסח קודם (66(ג), 40(ב), 39ב תוקנו לאחרונה)")
    total = sum(r["points"] for r in rows)
    labor_only = sum(r["points"] for r in rows if r["labor_only"])
    for r in rows:
        r["annual_value"] = r["points"] * yp["cp"]
    return {"year": yp["year"], "credit_point_annual": yp["cp"], "rows": rows, "total_points": total,
            "total_value": total * yp["cp"], "labor_only_points": labor_only, "questions": questions}


CP_DEFAULTS = dict(year=None, resident=False, woman=False, parent=None, family="two-parent", child=None, defer_birth_point=None,
                   one_parent_child=False, separated=False, support_share=None, disabled_children=0, spouse_support=False,
                   calc=None, remarried_alimony=False, teen=False, aliyah_date=None, returning_date=None, discharge_date=None,
                   service_months=None, reserve_days=None, degree=None, degree_end_year=None, study_years=None,
                   vocational_end_year=None, vocational_years=None)


def credit_points_profile(**kw) -> dict:
    """credit_points_calc מתוך מילון (לשימוש opportunities.py)."""
    import types
    unknown = set(kw) - set(CP_DEFAULTS)
    if unknown:
        raise ValueError(f"שדות לא מוכרים: {unknown}")
    return credit_points_calc(types.SimpleNamespace(**{**CP_DEFAULTS, **kw}))


def cmd_credit_points(a) -> dict:
    r = credit_points_calc(a)
    md = [f"### נקודות זיכוי — שנת מס {r['year']} (נקודה = {ils(r['credit_point_annual'])} לשנה, סעיף 33א)", "",
          "| סעיף | פריט | נקודות | שווי שנתי |", "|---|---|---|---|"]
    md += [f"| {x['section']} | {x['item']}{' ‡' if x['labor_only'] else ''} | {x['points']:.4g} | {ils(x['annual_value'])} |"
           for x in r["rows"]]
    md += [f"| | **סה\"כ** | **{r['total_points']:.4g}** | **{ils(r['total_value'])}** |", ""]
    if r["labor_only_points"]:
        md.append(f"‡ {r['labor_only_points']:.4g} נקודות מקוזזות **רק כנגד המס על הכנסה מיגיעה אישית** (66(ג)(4),(5); 40(ב)(1א),(1ב); 39א).")
    md.append("נקודות זיכוי אינן מוחזרות מעבר למס (33א: \"המקוזז כנגד המס לאותה שנה\"). בן זוג שנישא/התגרש באמצע השנה — 41 (חלוקה ל-12).")
    if r["questions"]:
        md += ["", "**עובדות שיש לאשר / שאלות לפני הסתמכות:**", *[f"- {q}" for q in r["questions"]]]
    md.append("\n_לא נכללו: אזור מזכה (11), נכה/עיוור (9(5)), בן זוג עובד/עוזר בחישוב מאוחד (38, 39), החזקת קרוב במוסד (44 — זיכוי 35%), "
              "נקודות קצבה (40(א) — משולמות ע\"י ב\"ל). `lookup.py ordinance <סעיף>`._")
    return {"result": r, "markdown": "\n".join(md)}


# ── תרומות (46) ──────────────────────────────────────────────────────────
def donation_calc(donations: float, taxable_income: float, year: int | None = None, company: bool = False,
                  carried: float = 0.0, tax: float | None = None, rnd_deduction: float = 0.0) -> dict:
    D = IT["donations"]
    y = str(year or DATA_YEAR)
    if y not in D["min_annual_by_year"]:
        raise SystemExit(f"אין סכומי סעיף 46 לשנת {y} ב-tax_data.json (נתמכות {min(D['min_annual_by_year'])}–{max(D['min_annual_by_year'])})")
    minimum, cap_amt = D["min_annual_by_year"][y], D["cap_amount_by_year"][y]
    rate = DATA["corporate"]["corporate_tax_rate"] if company else D["credit_rate_individual"]
    cap = min(D["cap_pct_of_taxable"] * max(0.0, taxable_income), cap_amt)
    # 46א: תרומות + ניכוי מו"פ (20א) עד 50% מההכנסה החייבת לפני ניכוי המו"פ
    cap46a = max(0.0, D["combined_rnd_cap_pct_46a"] * taxable_income - rnd_deduction)
    cap = min(cap, cap46a)
    qualifies = donations > minimum
    cur_elig = min(donations, cap) if qualifies else 0.0
    carry_elig = min(carried, max(0.0, cap - cur_elig))   # הנחה: תרומות השנה תחילה, ואז העודף מהשנים הקודמות
    eligible = cur_elig + carry_elig
    credit = eligible * rate
    used = credit if tax is None else min(credit, max(0.0, tax))
    carry_out = (donations - cur_elig) if qualifies else 0.0
    return {"donations": donations, "minimum": minimum, "qualifies": qualifies, "cap": cap, "cap_pct_amount": D["cap_pct_of_taxable"] * taxable_income,
            "cap_amount": cap_amt, "rate": rate, "eligible_current": cur_elig, "eligible_carried": carry_elig,
            "eligible": eligible, "credit": credit, "credit_used": used, "credit_unused": credit - used,
            "carryforward": carry_out, "carried_unused": carried - carry_elig}


def cmd_donation(a) -> dict:
    tax = a.tax
    if tax is None and not a.company:
        tax = income_tax_calc(a.taxable_income, a.credit_points, year=a.year)["tax_after_credits"] if a.credit_points is not None else None
    r = donation_calc(a.donations, a.taxable_income, a.year, a.company, a.carried, tax, a.rnd_deduction)
    rows = [("תרומות בשנה למוסד מאושר (46) / קרן לאומית", ils(a.donations)),
            (f"מינימום — \"סכום העולה על\" {ils(r['minimum'])}", "✓ עומד" if r["qualifies"] else "✗ אין זיכוי"),
            (f"תקרה: הנמוך מ-30% מההכנסה החייבת ({ils(r['cap_pct_amount'])}) ומ-{ils(r['cap_amount'])}", ils(r["cap"])),
            ("תרומות השנה המזכות", ils(r["eligible_current"])),
            ("עודף משנים קודמות שנוצל (עד 3 שנים)", ils(r["eligible_carried"])),
            (f"**זיכוי ({pct(r['rate'])})**", f"**{ils(r['credit'])}**")]
    if tax is not None:
        rows.append(("מס לפני הזיכוי", ils(tax)))
        rows.append(("**זיכוי שנוצל בפועל**", f"**{ils(r['credit_used'])}**"))
        if r["credit_unused"] > 0.5:
            rows.append(("זיכוי שלא נוצל (אין החזר — 'יזוכה מהמס שהוא חייב בו')", ils(r["credit_unused"])))
    rows.append(("עודף מעל התקרה — יועבר ל-3 השנים הבאות (46(א))", ils(r["carryforward"])))
    md = table(rows, f"זיכוי בשל תרומות — סעיף 46 ({'חבר בני אדם' if a.company else 'יחיד'})")
    md += ("\n\n_מינימום, תקרה ושיעור — 46(א) (\"207 ש״ח\", \"30% מההכנסה החייבת\", \"10,354,816 ש״ח\" לשנים 2024–2027). "
           "הסף 207 הוחל על סך התרומות בשנה. סדר הניצול (תרומות השנה לפני עודף שהועבר) — הנחה, לאמת. "
           "46א: תרומות + ניכוי מו\"פ (20א) עד 50% מההכנסה החייבת. מוסד שאישורו בוטל (46(א1),(ד)) — אין זיכוי._")
    return {"result": r, "markdown": md}


# ── מס יסף (121ב) — פקודה עצמאית ──────────────────────────────────────────
# סעיף 121ב(ה): "הכנסה חייבת" — למעט סכום אינפלציוני (88; 47 לחוק מיסוי מקרקעין), ולרבות שבח;
# שבח ממכירת דירת מגורים — רק אם שווי המכירה עולה על 5,385,285 ₪ (נקוב לשנת 2026) והמכירה אינה פטורה.
SURTAX_RESIDENTIAL_SALE_THRESHOLD_2026 = 5_385_285


def surtax_full_calc(total: float, capital: float, year: int | None = None, inflationary: float = 0.0,
                     residential_gain: float = 0.0, residential_sale_value: float | None = None,
                     residential_exempt: bool = False) -> dict:
    """121ב(א),(א1),(ה): total = סך ההכנסה החייבת (כולל ההונית ושבח); capital = החלק ההוני שבה.
    inflationary — סכום אינפלציוני שנכלל ב-total וב-capital ואינו נחשב (121ב(ה) 'הכנסה חייבת')."""
    if capital > total + 1e-9:
        raise SystemExit("--capital-income גדול מ---taxable-income: ההכנסה ההונית היא חלק מההכנסה החייבת הכוללת")
    yp = year_params(year)
    notes, questions = [], []
    res_excluded = 0.0
    if residential_gain > 0:
        if residential_sale_value is None:
            raise SystemExit("--residential-gain דורש --residential-sale-value (121ב(ה): מבחן שווי המכירה)")
        if residential_exempt:
            res_excluded = residential_gain
            notes.append("שבח דירת מגורים פטורה — אינו 'הכנסה חייבת' (121ב(ה)): הוחרג")
        elif residential_sale_value <= SURTAX_RESIDENTIAL_SALE_THRESHOLD_2026:
            res_excluded = residential_gain
            notes.append(f"שווי מכירה {ils(residential_sale_value)} אינו עולה על {ils(SURTAX_RESIDENTIAL_SALE_THRESHOLD_2026)} — השבח הוחרג (121ב(ה))")
        else:
            notes.append(f"שווי מכירה {ils(residential_sale_value)} עולה על {ils(SURTAX_RESIDENTIAL_SALE_THRESHOLD_2026)} והמכירה אינה פטורה — השבח נכלל (121ב(ה))")
        if yp["year"] != 2026:
            questions.append("סכום 5,385,285 ₪ נקוב ב-121ב(ה) לשנת 2026 בלבד (מתואם לפי 9(ג2) לחוק מיסוי מקרקעין) — לשנה אחרת יש לאמת")
    t = max(0.0, total - inflationary - res_excluded)
    c = max(0.0, capital - inflationary - res_excluded)
    st = surtax(t, c, yp["surtax"], additional_capital=yp["year"] >= 2025)
    if yp["year"] < 2025:
        questions.append("121ב(א1) (2% על הכנסה הונית) נוסף בתיקון תשפ״ה־2 — לא הוחל לשנה זו; לאמת תחולה")
    if inflationary:
        questions.append("הונח שהסכום האינפלציוני נכלל גם בחלק ההוני (רווח הון/שבח) — אם לא, יש לתקן את --capital-income")
    questions.append("121ב(ד): לעניין הסעיף חל 8(ג) על ההכנסות הקבועות בו — לאמת אם ההכנסה כוללת רווח מ-8(ג)")
    questions.append("121ב(ג): הסעיף חל 'על אף כל חיקוק' — גם הכנסה החייבת בשיעור מיוחד (דיבידנד, רווח הון, ריבית) נספרת לסף; "
                     "לא ננקטת פטור/ניכוי נוסף")
    questions.append("121ב(ב): על ההכנסה החייבת במס נוסף לא חל 91(ד) (פטור ממקדמות) — יש לשלם מקדמות גם על מס היסף")
    return {"year": yp["year"], "threshold": yp["surtax"], "total_counted": t, "capital_counted": c,
            "excluded_residential": res_excluded, "excluded_inflationary": inflationary, **{k: st[k] for k in
            ("above", "capital_above", "general", "capital_extra")}, "surtax": st["total"], "notes": notes, "questions": questions}


def cmd_surtax(a) -> dict:
    r = surtax_full_calc(a.taxable_income, a.capital_income, a.year, a.inflationary_amount, a.residential_gain,
                         a.residential_sale_value, a.residential_exempt)
    rows = [(f"סף 121ב(א) — שנת {r['year']}", ils(r["threshold"])),
            ("הכנסה חייבת הנמנית (אחרי הוצאת אינפלציוני ושבח דירה שאינו נכלל)", ils(r["total_counted"])),
            ("מתוכה הכנסה ממקור הוני", ils(r["capital_counted"])),
            ("חלק מעל הסף — 3% (121ב(א))", ils(r["above"])),
            ("מס יסף 3%", ils(r["general"])),
            ("חלק הוני מעל הסף — 2% (121ב(א1))", ils(r["capital_above"])),
            ("מס יסף נוסף 2%", ils(r["capital_extra"])),
            ("**סה\"כ מס יסף**", f"**{ils(r['surtax'])}**")]
    md = table(rows, f"מס יסף — סעיף 121ב ({r['year']})")
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    md += "\n\n**עובדות שיש לאשר / הנחות:**\n" + "\n".join(f"- {q}" for q in r["questions"])
    md += ("\n\n_'הכנסה חייבת ממקור הוני' — כל הכנסה חייבת למעט 2(1),(2) (עסק/משלח יד/עבודה) והכנסה מיגיעה אישית אחרת (121ב(ה)). "
           "פקודה זו אינה מחשבת את המס הרגיל — ראו income-tax/annual._")
    return {"result": r, "markdown": md}


# ── זיכוי בעד החזקת קרוב במוסד (44) ─────────────────────────────────────
# סעיף 44: זיכוי 35% מאותו חלק מהסכומים ששולמו העולה על 12.5% מההכנסה החייבת.
INSTITUTION_CREDIT_RATE = 0.35        # 44: "זיכוי ממס של 35%"
INSTITUTION_THRESHOLD_PCT = 0.125     # 44: "העולה על 12.5% מהכנסתו החייבת"
# הערת הנוסח המשולב לסעיף 44 (תקנות התשנ"ו): תקרת הכנסה מזכה — 2023: 182,000 יחיד / 291,000 זוג; 2024–2027: 188,000 / 301,000.
# לא נקראו התקנות עצמן — לאמת (הכלל היחיד המופעל רק עם --apply-income-cap).
INSTITUTION_INCOME_CAP = {2023: (182_000, 291_000), 2024: (188_000, 301_000), 2025: (188_000, 301_000),
                          2026: (188_000, 301_000), 2027: (188_000, 301_000)}


def institution_credit_calc(paid: float, taxable_income: float, year: int | None = None, joint: bool = False,
                            apply_income_cap: bool = False, tax: float | None = None) -> dict:
    y = year or DATA_YEAR
    if y not in INSTITUTION_INCOME_CAP:
        raise SystemExit(f"אין תקרת הכנסה מזכה לשנת {y} (נתמכות 2023–2027)")
    cap = INSTITUTION_INCOME_CAP[y][1 if joint else 0]
    floor_ = INSTITUTION_THRESHOLD_PCT * taxable_income
    excess = max(0.0, paid - floor_)
    credit = excess * INSTITUTION_CREDIT_RATE
    over_cap = taxable_income > cap
    if apply_income_cap and over_cap:
        credit = 0.0
    used = credit if tax is None else min(credit, max(0.0, tax))
    return {"year": y, "paid": paid, "taxable_income": taxable_income, "floor": floor_, "excess": excess,
            "credit": credit, "credit_used": used, "credit_unused": credit - used, "income_cap": cap,
            "over_income_cap": over_cap, "cap_applied": apply_income_cap and over_cap}


def cmd_institution_credit(a) -> dict:
    r = institution_credit_calc(a.paid, a.taxable_income, a.year, a.joint, a.apply_income_cap, a.tax)
    rows = [("סכומים ששולמו בשנה להחזקה במוסד מיוחד", ils(r["paid"])),
            ("הכנסה חייבת", ils(r["taxable_income"])),
            ("12.5% מההכנסה החייבת (44)", ils(r["floor"])),
            ("החלק העולה על 12.5%", ils(r["excess"])),
            ("**זיכוי 35%**", f"**{ils(r['credit'])}**")]
    if a.tax is not None:
        rows += [("מס לפני הזיכוי", ils(a.tax)), ("זיכוי שנוצל בפועל", ils(r["credit_used"]))]
    md = table(rows, f"זיכוי בעד החזקת קרוב במוסד — סעיף 44 ({r['year']})")
    qs = ["44: הקרוב — ילד, בן זוג או הורה משותקים לחלוטין, מרותקים למיטה בתמידות, עיוורים או בלתי שפויים בדעתם (או ילד עם מוגבלות שכלית–התפתחותית) — המוחזק ב'מוסד מיוחד'; תנאים נוספים בתקנות — לאמת",
          "45(ג): לא ניתן גם זיכוי לפי 44 וגם נקודות 45 בעד אותו ילד (ראו credit-points --disabled-children)"]
    if r["over_income_cap"]:
        qs.append(f"הכנסה חייבת {ils(r['taxable_income'])} עולה על 'תקרת ההכנסה המזכה' {ils(r['income_cap'])} "
                  f"({'זוג' if a.joint else 'יחיד'}) לפי הערת הנוסח המשולב — " +
                  ("הזיכוי אופס (--apply-income-cap)" if r["cap_applied"] else
                   "לא הופעל; יש לבדוק בתקנות התשנ\"ו אם התקרה שוללת את הזיכוי (--apply-income-cap לאפס)"))
    md += "\n\n**עובדות שיש לאשר:**\n" + "\n".join(f"- {q}" for q in qs)
    return {"result": r, "markdown": md}


# ── בן זוג עוזר (39) ─────────────────────────────────────────────────────
# סעיף 39: 1½ נקודות זיכוי (אינו זכאי לנקודת קיצבה לפי 40(א)) / 1¾ (זכאי) + נקודת 37 ליחיד מוטב;
# רק אם הבן זוג עזר לפחות 24 שעות בכל שבוע בתוך 9 חדשים של שנת המס בהשגת הכנסה מעסק/משלח יד.
# 66(ג)(2): בחישוב נפרד — אין זכאות לפי 38 ו-39.
SPOUSE_HELPER_POINTS = 1.5
SPOUSE_HELPER_POINTS_PENSION = 1.75
SPOUSE_HELPER_MIN_HOURS = 24
SPOUSE_HELPER_MIN_MONTHS = 9


def spouse_helper_calc(hours_per_week: float, months: float, pension_point: bool, eligible_37: bool,
                       calc: str, year: int | None = None) -> dict:
    yp = year_params(year)
    questions = ["39: העזרה חייבת להיות בהשגת הכנסה של היחיד מעסק או ממשלח יד (לא משכר עבודה)",
                 "39: 'בתוך 9 חדשים' — לא כתוב אם רצופים; הונח שמספיקים 9 חודשי עזרה בשנה — לאמת",
                 "38 מול 39: מי שזכאי לשניהם — לפי אחד מהם לבחירתו (39, סיפא); 38 לא מחושב כאן (ראו הערה בדוח)"]
    if calc == "separate":
        return {"year": yp["year"], "points": 0.0, "value": 0.0, "qualifies": False, "reason": "66(ג)(2): בחישוב נפרד אין זכאות לפי 39",
                "questions": questions, "credit_point_annual": yp["cp"]}
    qualifies = hours_per_week >= SPOUSE_HELPER_MIN_HOURS and months >= SPOUSE_HELPER_MIN_MONTHS
    pts = 0.0
    if qualifies:
        pts = SPOUSE_HELPER_POINTS_PENSION if pension_point else SPOUSE_HELPER_POINTS
        if eligible_37:
            pts += DATA["income_tax"]["credit_points"]["spouse_support_37"]
    reason = "" if qualifies else (f"נדרשות {SPOUSE_HELPER_MIN_HOURS} שעות בשבוע (נתון {hours_per_week:g}) "
                                   f"במשך {SPOUSE_HELPER_MIN_MONTHS} חודשים (נתון {months:g})")
    return {"year": yp["year"], "points": pts, "value": pts * yp["cp"], "qualifies": qualifies, "reason": reason,
            "questions": questions, "credit_point_annual": yp["cp"]}


def cmd_spouse_helper(a) -> dict:
    r = spouse_helper_calc(a.hours_per_week, a.months, a.pension_point, a.eligible_37, a.calc, a.year)
    rows = [("זכאות לפי 39", "כן" if r["qualifies"] else "לא"),
            ("נקודות זיכוי", f"{r['points']:.4g}"),
            (f"שווי שנתי (נקודה = {ils(r['credit_point_annual'])}, 33א)", ils(r["value"]))]
    if r["reason"]:
        rows.append(("סיבה", r["reason"]))
    md = table(rows, f"זיכוי בן זוג עוזר — סעיף 39 ({r['year']})")
    md += "\n\n**עובדות שיש לאשר:**\n" + "\n".join(f"- {q}" for q in r["questions"])
    return {"result": r, "markdown": md}


# ── פנסיה לעצמאי — זכאות ושכבות (47, 45א) ────────────────────────────────
def pension_calc(income: float, deposit: float, biz: float | None = None, insured: float = 0.0,
                 employer_deposits: float = 0.0, year: int | None = None, disability_deducted: bool = False,
                 threshold_override: float | None = None, credit_first: bool = False) -> dict:
    """income = סך ההכנסה החייבת לפני ניכוי 47/47א; deposit = הפקדות היחיד לקופת גמל לקצבה; insured = הכנסה מבוטחת
    (שכר שבעדו הפקיד מעסיק לקצבה); employer_deposits — לצורך מבחן עמית מוטב (47(א)(7))."""
    P = DATA["pension"]
    y = str(year or DATA_YEAR)
    thr_by = P["mutav_threshold_annual_by_year"]
    if y not in thr_by and threshold_override is None:
        raise SystemExit(f"אין סף עמית מוטב (47(א)(7)) לשנת {y} ב-tax_data.json (נתמכות {', '.join(thr_by)}) — הזן --mutav-threshold (16% מהשכר הממוצע השנתי)")
    biz = income - insured if biz is None else biz
    # 47(א)(1) ו-45א(ד)(1): הסכומים משתנים בין 2023 ל-2024–2027 (הערות התיאום בנוסח) — לפי שנה; ברירת מחדל: שנת הנתונים
    Q1 = P.get("qualifying_income_labor_by_year", {}).get(y, P["qualifying_income_labor_annual"])
    Q2 = P.get("qualifying_income_no_labor_by_year", {}).get(y, P["qualifying_income_no_labor_annual"])
    floor_amt = P.get("credit_floor_by_year", {}).get(y, P["credit_floor_amount"])
    threshold = threshold_override if threshold_override is not None else thr_by[y]
    mutav = (deposit + employer_deposits) >= threshold
    steps, warns = [], []
    rem = deposit
    extra45f_base = max(0.0, min(biz, 2 * Q1 - insured))                    # 45א(ו)
    if mutav:
        l1_base = max(0.0, min(income, Q1) - insured)                      # 47(א)(3)
        ai = max(0.0, min(min(max(0.0, income - insured), Q1),             # 47(א)(5)(1)
                          min(income, P["additional_income_multiplier"] * Q1) - max(insured, Q1)))   # (5)(2)
        if insured > 0:
            cbase = max(0.0, min(income - insured, 2 * Q1 - min(Q1, insured)))   # 45א(ה)(2)(ב)(2)(ב)
            ccap = P["credit_base_rate_self"] * cbase
            warns.append("זיכוי על הכנסה מבוטחת (45א(ה)(2)(ב)(2)(א) — 7%) מטופל דרך המעסיק/טופס 106 — לא נכלל")
        else:
            cbase = min(income, 2 * Q1)                                        # 45א(ה)(2)(ב)(1)
            ccap = max(floor_amt, min(deposit, P["credit_base_rate_self"] * cbase))   # 45א(ה)(1)
        d1_cap = P["mutav_l1_rate"] * l1_base
        l1 = ("47(ב1)(1) ניכוי 11% מההכנסה לעמית עצמאי", l1_base, d1_cap, "deduction")
        cr = (f"45א(ב),(ה) זיכוי 35% — 5% מההכנסה עד פעמיים {2 * Q1:,.0f}", cbase, ccap, "credit")
        cr6 = ("45א(ו) זיכוי 0.5% נוסף (לא נוכה אובדן כושר לפי 32(14)(ב))", biz,
               0.0 if disability_deducted else P["credit_extra_45f_rate"] * extra45f_base, "credit")
        order = [cr, cr6, l1] if credit_first else [l1, cr, cr6]
        d1 = 0.0
        for lbl, base, cap_, kind in order:
            v = min(rem, cap_); rem -= v
            if lbl is l1[0]:
                d1 = v
            steps.append((lbl, base, v, kind))
        # 47(ב1)(2) — רק כשההפקדות עולות על 16% מהשכר הממוצע (קריאת התנאי; ראו אזהרה)
        d2 = 0.0
        if deposit + employer_deposits > threshold:
            after_l1 = deposit - d1
            d2a = min(rem, P["l2_base_rate"] * ai)
            d2b = min(max(0.0, after_l1 - P["l2_extra_trigger"] * ai), P["l2_extra_rate"] * ai, rem - d2a)
            d2 = d2a + max(0.0, d2b); rem -= d2
        steps.append(("47(ב1)(2) ניכוי 7% מההכנסה הנוספת + עד 4% מעל 12%", ai, d2, "deduction"))
        optimal = d1_cap + P["credit_base_rate_self"] * cbase + \
            (0 if disability_deducted else P["credit_extra_45f_rate"] * extra45f_base) + \
            (P["l2_base_rate"] + P["l2_extra_rate"]) * ai
    else:
        if insured > 0:
            warns.append("לא עמית מוטב ויש הכנסת עבודה מבוטחת — 47(ב)(2)/45א(ד)(2)(ב)(2) לא מודלו; לחשב ידנית")
        q = min(max(0.0, income - insured), Q2)                              # 47(א)(1)(2) — הכנסה שאינה הכנסת עבודה
        ccap = max(floor_amt, min(deposit, P["credit_base_rate_self"] * q))            # 45א(ד)
        da_ = (f"47(ב)(1) ניכוי 7% מהכנסה מזכה שאינה הכנסת עבודה (עד {Q2:,.0f})", q, P["non_mutav_rate"] * q, "deduction")
        cr = (f"45א(ב),(ד) זיכוי 35% — 5% מההכנסה המזכה (או {floor_amt:,.0f})", q, ccap, "credit")
        cr6 = ("45א(ו) זיכוי 0.5% נוסף", biz, 0.0 if disability_deducted else P["credit_extra_45f_rate"] * extra45f_base, "credit")
        for lbl, base, cap_, kind in ([cr, cr6, da_] if credit_first else [da_, cr, cr6]):
            v = min(rem, cap_); rem -= v
            steps.append((lbl, base, v, kind))
        db = max(0.0, min(deposit - P["non_mutav_extra_trigger"] * q, P["non_mutav_extra_rate"] * q, rem)); rem -= db
        steps.append(("47(ב)(1) ניכוי נוסף עד 4% בשל החלק העולה על 12%", q, db, "deduction"))
        optimal = (P["non_mutav_rate"] + P["credit_base_rate_self"] + P["non_mutav_extra_rate"]) * q + \
            (0 if disability_deducted else P["credit_extra_45f_rate"] * extra45f_base)
        if optimal >= threshold:
            warns.append(f"הפקדה בהיקף המנצל את 47(ב) ({ils(optimal)}) כבר עוברת את סף עמית מוטב — חשב שוב עם ההפקדה המתוכננת")
    ded = sum(s[2] for s in steps if s[3] == "deduction")
    credit_base = sum(s[2] for s in steps if s[3] == "credit")
    return {"mutav": mutav, "threshold": threshold, "deduction": ded, "credit_base": credit_base,
            "credit": credit_base * P["credit_pct"], "unused_deposit": rem, "steps": steps, "warnings": warns,
            "optimal_deposit": optimal}


def cmd_pension(a) -> dict:
    year = getattr(a, "year", None)
    P = DATA["pension"]
    t_before = income_tax_calc(a.income, a.credit_points, year=year)["tax_after_credits"]
    best = None
    for cf in (False, True):     # 47(ג) אוסר כפל; סדר הייחוס בין ניכוי לזיכוי אינו קבוע בחוק — נבחר הסדר המיטיב
        rr = pension_calc(a.income, a.deposit, a.business_income, a.insured_income, a.employer_deposits, year,
                          a.disability_deducted, getattr(a, "mutav_threshold", None), credit_first=cf)
        ta = max(0.0, income_tax_calc(a.income - rr["deduction"], a.credit_points, year=year)["tax_after_credits"] - rr["credit"])
        if best is None or ta < best[1] - 0.5:
            best = (rr, ta, cf)
    r, t_after, credit_first = best
    rows = [("הכנסה חייבת (לפני ניכוי 47/47א)", ils(a.income)),
            ("הפקדה שנתית לקופת גמל לקצבה (שלך)", ils(a.deposit)),
            (f"מבחן עמית מוטב 47(א)(7): הפקדות ≥ 16% מהשכר הממוצע ({ils(r['threshold'])})",
             "✓ עמית מוטב" if r["mutav"] else "✗ **אינו עמית מוטב** — 47(ב)/45א(ד) במקום 47(ב1)/45א(ה)")]
    rows += [(f"{lbl} (בסיס {ils(base)})", ils(v)) for lbl, base, v, _ in r["steps"]]
    rows += [("סה\"כ ניכוי", ils(r["deduction"])), ("סה\"כ סכום לזיכוי × 35% (45א(ב))", f"{ils(r['credit_base'])} → {ils(r['credit'])}"),
             ("הפקדה שלא זיכתה בהטבה", ils(r["unused_deposit"])),
             ("מס לפני ההפקדה", ils(t_before)), ("מס אחרי", ils(t_after)),
             ("**חיסכון מס**", f"**{ils(t_before - t_after)}**")]
    rows.append((f"הפקדה המנצלת את מלוא ההטבה ({'עמית מוטב' if r['mutav'] else 'לא-מוטב, 47(ב)/45א(ד)'})", ils(r["optimal_deposit"])))
    md = table(rows, "הפקדה לפנסיה — עצמאי (47, 45א)")
    md += (f"\n\n**סדר הייחוס:** {'זיכוי תחילה, אחר כך ניכוי' if credit_first else 'ניכוי תחילה, אחר כך זיכוי'} "
           "(נבחר הסדר המיטיב מבין השניים — החוק אינו קובע סדר; 47(ג): סכום שנוכה אינו מזכה גם בזיכוי). "
           "השכבות: 11% (47(ב1)(1)) · 5% זיכוי (45א(ה)) · 0.5% (45א(ו)) · 7% ועוד 4% מעל 12% (47(ב1)(2)). 47(ב1)(2) מותנה בכך שההפקדות *עולות* על 16% מהשכר הממוצע "
           "(קריאה: תנאי סף; קריאה חלופית — רק החלק העודף מזכה בניכוי לפי (2) — לאמת).")
    if not a.disability_deducted:
        md += "\n**הנחה:** לא נוכה ביטוח אובדן כושר לפי 32(14)(ב) — אחרת אין 0.5% לפי 45א(ו) (הוסף --disability-deducted)."
    md += "\n" + "".join(f"\n**⚠️ {w}**" for w in r["warnings"])
    md += "\n_" + P["mutav_source"] + "_"
    return {"result": {"saving": t_before - t_after, "optimal_deposit": r["optimal_deposit"], "mutav": r["mutav"],
                       "deduction": r["deduction"], "credit": r["credit"], "steps": r["steps"],
                       "credit_first": credit_first}, "markdown": md}


# ── קרן השתלמות — D04-F05: מגבלת הפקדת מעביד (3(ה)), ניכוי עצמאי (17(5א)), מועד משיכה פטורה (9(16א)/(16ב)) ──
SF_EMPLOYER_RATE = 0.075          # 3(ה): "ולא יותר מ־7.5% מהמשכורת הקובעת לגבי כל עובד אחר"
SF_EMPLOYER_RATE_TEACHER = 0.084  # 3(ה): "8.4% מהמשכורת הקובעת לגבי עובד הוראה"
SF_EMPLOYEE_RATE = 0.025          # 9(16א)(ג) "הפקדה מוטבת" (2)(ב): 2.5% מהמשכורת הקובעת


def _add_years(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:        # 29 בפברואר
        return d.replace(year=d.year + n, day=28)


def _month_end(y: int, m: int) -> date:
    return date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)


def sf_first_payment_date(paid: date, for_month: tuple[int, int] | None = None) -> tuple[date, date, date | None]:
    """9(16א)(ג) "מועד התשלום הראשון": המוקדם מבין (1) סוף חודש התשלום, (2) סוף החודש שבעדו שולם — אך לא לפני
    תחילת שנת המס שבה שולם. מחזיר (המועד, פסקה 1, פסקה 2)."""
    c1 = _month_end(paid.year, paid.month)
    if for_month is None:
        return c1, c1, None
    c2 = max(_month_end(*for_month), date(paid.year, 1, 1))
    return min(c1, c2), c1, c2


def study_fund_calc(mode: str, year: int | None = None, salary: float | None = None, employer_deposit: float | None = None,
                    employee_deposit: float = 0.0, teacher: bool = False, agreement_rate: float | None = None,
                    business_income: float | None = None, deposit: float | None = None,
                    taxable_income: float | None = None, credit_points: float = 2.25,
                    first_paid: date | None = None, for_month: tuple[int, int] | None = None,
                    withdrawal: date | None = None, retirement_age: bool | None = None, for_study: bool | None = None,
                    self_employed: bool = False, balance: float | None = None, withdrawn: float | None = None,
                    prior_study_12m: bool | None = None, employer_salary: float = 0.0) -> dict:
    missing, warns, res = [], [], {"mode": mode}
    if mode == "employer":
        # 3(ה): סכום מעביד שאינו עולה על המגבלה — הכנסת עבודה בעת קבלתו; העודף — בעת ההפקדה לקרן
        cap_m = float(DATA["savings"]["study_fund_employee_salary_cap_monthly"])     # "משכורת קובעת" — 15,712 מ-3/2004
        rate = SF_EMPLOYER_RATE_TEACHER if teacher else SF_EMPLOYER_RATE
        base = min(salary, cap_m)
        stat = rate * base
        limit = stat if agreement_rate is None else min(stat, agreement_rate * base)   # "בגבולות ההסכם הקיבוצי, אך לא יותר מ..."
        if agreement_rate is None:
            missing.append("שיעור ההפקדה בהסכם הקיבוצי החל על העובד (--agreement-rate) — ללא זה המגבלה היא התקרה בחוק בלבד")
        excess = max(0.0, employer_deposit - limit)
        # 9(16א)(ג)(2)(א),(ב): הפקדת עובד מוטבת — עד שליש מסכום המעביד (בשיעור 3(ה)) או 2.5% מהמשכורת הקובעת (הגבוה)
        emp_q = min(employee_deposit, max(min(employer_deposit, stat) / 3, SF_EMPLOYEE_RATE * base))
        res.update(base_salary=base, statutory_rate=rate, statutory_limit=stat, limit=limit,
                   taxable_at_deposit=excess, taxable_on_receipt=employer_deposit - excess,
                   employee_qualifying=emp_q, employee_nonqualifying=max(0.0, employee_deposit - emp_q))
        if employee_deposit > emp_q:
            warns.append("הפקדת עובד מעל 'הפקדה מוטבת' (9(16א)(ג)(2)) — הרווחים על העודף אינם פטורים; לא חושב. (ג) הסכם קיבוצי שאושר לפני 12.6.2002 לא נבדק")
    elif mode == "self-employed":
        y = str(year or DATA_YEAR)
        S = DATA["savings"]
        cap_by = S["study_fund_self_employed_income_cap_by_year"]
        if y not in cap_by:
            raise SystemExit(f"אין תקרת הכנסה קובעת (17(5א)) לשנת {y} ב-tax_data.json (נתמכות {', '.join(cap_by)})")
        cap_inc = float(cap_by[y])
        basis = min(business_income, cap_inc)
        if employer_salary:  # תקנה 2(5): ההכנסה הקובעת מופחתת במשכורת הקובעת שבגינה מפקיד המעביד (סכום שנתי)
            sal_cap = 12 * float(DATA["savings"]["study_fund_employee_salary_cap_monthly"])   # 12 × משכורת קובעת 3(ה)
            if employer_salary < 20000:
                warns.append("--employer-salary הוא סכום **שנתי**; הערך שהוזן נראה חודשי — לוודא (הוכפל ב-12 לא אוטומטית)")
            basis = max(0.0, basis - min(employer_salary, sal_cap, cap_inc))
        ded_cap = S["study_fund_self_employed_deductible_rate"] * basis                  # 17(5א): 4.5% מההכנסה הקובעת
        ded = min(deposit, ded_cap)
        ex_cap = S["study_fund_self_employed_cg_exempt_deposit_cap_by_year"].get(y)
        if ex_cap is None:
            missing.append(f"ההפקדה המוטבת (9(16ב)(א)) לשנת {y} אינה בנוסח — לא ניתן לקבוע את הפטור על רווחים")
        res.update(year=int(y), income_cap=cap_inc, basis=basis, deduction_cap=ded_cap, deduction=ded,
                   over_cap=max(0.0, deposit - ded_cap), exempt_deposit_cap=ex_cap,
                   deposit_above_exempt_cap=None if ex_cap is None else max(0.0, deposit - ex_cap))
        if ex_cap is not None and deposit > ex_cap:
            warns.append("הפקדה מעל 'ההפקדה המוטבת' (9(16ב)(א)) — רווחים יחסיים על העודף אינם פטורים בעת משיכה; לא חושב")
        if taxable_income is not None:
            t0 = income_tax_calc(taxable_income, credit_points, year=year)["tax_after_credits"]
            t1 = income_tax_calc(max(0.0, taxable_income - ded), credit_points, year=year)["tax_after_credits"]
            res.update(tax_before=t0, tax_after=t1, saving=t0 - t1)
        else:
            missing.append("הכנסה חייבת כוללת (--taxable-income) — נדרשת לחישוב חיסכון המס")
    else:  # withdrawal
        fp, c1, c2 = sf_first_payment_date(first_paid, for_month)
        if for_month is None:
            missing.append("החודש שבעדו שולם התשלום הראשון (--first-paid-for YYYY-MM) — פסקה (2) עלולה להקדים את המועד")
        if retirement_age is None:
            missing.append("האם הגיע לגיל הפרישה (--retirement-age / --no-retirement-age)")
        if for_study is None:
            missing.append("האם הסכום שימש להשתלמות (--for-study / --not-for-study)")
        years = 3 if (retirement_age or for_study) else 6          # 9(16א)(א)/(16ב)(א)
        track = ("גיל פרישה" if retirement_age else "השתלמות") + " — 3 שנים" if years == 3 else "מסלול רגיל — 6 שנים"
        exempt_from = _add_years(fp, years)
        passed = withdrawal > exempt_from            # "חלפו" — בחירה שמרנית: ביום השנה עצמו עדיין לא חלפו (לאמת)
        sec = "9(16ב)" if self_employed else "9(16א)"
        res.update(first_payment_date=fp, cand1=c1, cand2=c2, years=years, track=track, exempt_from=exempt_from,
                   exempt=passed, section=sec)
        if not passed and years == 6 and (retirement_age is None or for_study is None):
            warns.append("תוצאת 'לא פטור' מבוססת על מסלול 6 שנים — אם הגיע לגיל פרישה או הסכום שימש להשתלמות, ייתכן 3 שנים")
        if for_study and balance and withdrawn is not None:
            if prior_study_12m is None:
                missing.append("האם בוצעה משיכה להשתלמות ב-12 החודשים שקדמו (--prior-study-12m / --no-prior-study-12m)")
            res["closes_account"] = not (withdrawn <= balance / 3 and prior_study_12m is False)   # 9(16א)(ב)
        if not passed:
            warns.append("משיכה לפני המועד: סכומי מעביד — הכנסת עבודה בקבלה (3(ה)); רווחים — הכנסה מריבית/הפרשי הצמדה (3(ה4)(1)) — "
                         "לא חושב (נדרש פירוק קרן/הצמדה/רווח)")
    res["missing_facts"], res["warnings"] = missing, warns
    return res


def cmd_study_fund(a) -> dict:
    mode = a.mode
    kw = dict(mode=mode, year=a.year)
    need = {"employer": ("salary", "employer_deposit"), "self-employed": ("business_income", "deposit"),
            "withdrawal": ("first_paid", "withdrawal")}[mode]
    for n in need:
        if getattr(a, n) is None:
            raise SystemExit(f"--{n.replace('_', '-')} נדרש במצב {mode}")
    if mode == "employer":
        kw.update(salary=a.salary, employer_deposit=a.employer_deposit, employee_deposit=a.employee_deposit,
                  teacher=a.teacher, agreement_rate=a.agreement_rate)
    elif mode == "self-employed":
        kw.update(business_income=a.business_income, deposit=a.deposit, taxable_income=a.taxable_income,
                  credit_points=a.credit_points, employer_salary=getattr(a, "employer_salary", 0.0) or 0.0)
    else:
        fm = None
        if a.first_paid_for:
            try:
                yy, mm = a.first_paid_for.split("-")
                fm = (int(yy), int(mm)); date(fm[0], fm[1], 1)
            except ValueError:
                raise SystemExit("--first-paid-for חייב להיות YYYY-MM")
        kw.update(first_paid=parse_date(a.first_paid), for_month=fm, withdrawal=parse_date(a.withdrawal),
                  retirement_age=a.retirement_age, for_study=a.for_study, self_employed=a.self_employed,
                  balance=a.balance, withdrawn=a.withdrawn, prior_study_12m=a.prior_study_12m)
    r = study_fund_calc(**kw)
    if mode == "employer":
        rows = [("משכורת קובעת (עד תקרת 3(ה))", ils(r["base_salary"])),
                (f"תקרה סטטוטורית {pct(r['statutory_rate'])} — 3(ה)", ils(r["statutory_limit"])),
                ("הגבול החל (הנמוך מהסכם קיבוצי ותקרה)", ils(r["limit"])),
                ("הפקדת מעביד", ils(a.employer_deposit)),
                ("**הכנסת עבודה בעת ההפקדה (העודף)**", f"**{ils(r['taxable_at_deposit'])}**"),
                ("הכנסת עבודה בעת קבלה (עד הגבול)", ils(r["taxable_on_receipt"]))]
        if a.employee_deposit:
            rows += [("הפקדת עובד מוטבת — 9(16א)(ג)(2)", ils(r["employee_qualifying"]))]
        md = table(rows, "קרן השתלמות — הפקדת מעביד (3(ה))")
    elif mode == "self-employed":
        rows = [("הכנסה קובעת (עד תקרה לשנה)", ils(r["basis"])), ("תקרת ניכוי 4.5% — 17(5א)", ils(r["deduction_cap"])),
                ("הפקדה", ils(a.deposit)), ("**ניכוי מותר**", f"**{ils(r['deduction'])}**"),
                ("הפקדה מעל תקרת הניכוי", ils(r["over_cap"]))]
        if "saving" in r:
            rows += [("מס לפני", ils(r["tax_before"])), ("מס אחרי", ils(r["tax_after"])), ("**חיסכון מס**", f"**{ils(r['saving'])}**")]
        md = table(rows, "קרן השתלמות לעצמאי — ניכוי 17(5א)")
    else:
        rows = [("מועד התשלום הראשון — 9(16א)(ג)", str(r["first_payment_date"])), ("פסקה (1) סוף חודש התשלום", str(r["cand1"])),
                ("פסקה (2) סוף חודש הזיכוי (לא לפני תחילת שנת המס)", str(r["cand2"]) if r["cand2"] else "לא הוזן"),
                (f"מסלול: {r['track']}", f"{r['years']} שנים"), ("פטור מ-", str(r["exempt_from"])),
                (f"**משיכה ב-{a.withdrawal}** ({r['section']})", "**פטורה**" if r["exempt"] else "**לפני המועד — לא פטורה**")]
        if "closes_account" in r:
            rows.append(("משיכה להשתלמות סוגרת חשבון? (9(16א)(ב))", "כן" if r["closes_account"] else "לא — עד שליש ללא משיכה ב-12 חודשים"))
        md = table(rows, "קרן השתלמות — מועד משיכה פטורה")
    for m in r["missing_facts"]:
        md += f"\n**עובדה חסרה:** {m}"
    for w in r["warnings"]:
        md += f"\n**⚠️ {w}**"
    return {"result": r, "markdown": md}


# ── שכירים: שווי רכב מלא (תקנות שווי השימוש ברכב 1–2), משכורת בלתי קבועה (תקנה 4), כרטיס עובד (תקנה 2) ──
def _round10(x: float) -> float:
    """עיגול לסכום הקרוב שהוא מכפלה של 10 ₪ — תקנה 2(א) (חצי כלפי מעלה, לא עיגול בנקאי)."""
    return math.floor(x / 10 + 0.5) * 10


def car_adjusted_price(original: float, reg_year: int, year: int, index_ratio: float | None = None,
                       avg_price: float | None = None, fx_ratio: float = 1.0, cap: float | None = None) -> dict:
    """המחיר המתואם לצרכן — תקנה 1 (הגדרות), לפי ההגדרות 'המחיר המתואם לצרכן', 'הפרש ההתאמה', 'יחס השערים'."""
    steps = []
    if reg_year == year:
        adj = original                                            # תקנה 1 "המחיר המתואם לצרכן" (1): בשנת הרישום — המחיר המקורי
        steps.append(("שנת הרישום = שנת המס: המחיר המקורי", adj))
        diff = 0.0
    else:
        revalued = original * max(fx_ratio, 1.0)                  # "המחיר המשוערך" = מקורי × יחס השערים (יחס השערים ≥ 1)
        d1 = max(0.0, avg_price - revalued)                       # "הפרש ההתאמה" (1): ממוצע פחות משוערך, לא פחות מאפס
        d2 = avg_price - original                                 # "הפרש ההתאמה" (2): ממוצע פחות מקורי
        diff = min(d1, d2)                                        # הנמוך משניהם
        steps.append(("הפרש ההתאמה = min(ממוצע−משוערך (לא פחות מ-0), ממוצע−מקורי)", diff))
        if abs(diff / original) < 0.01:                           # תקנה 1 (2): הפרש מתחת ל-1% מהמקורי — מתעלמים ממנו
            base = original
            steps.append(("|הפרש/מקורי| < 1% — יחס המדדים × המחיר המקורי בלבד", base))
        else:
            base = original + diff
            steps.append(("מקורי + הפרש ההתאמה", base))
        adj = index_ratio * base                                  # יחס המדדים × בסיס
        steps.append((f"× יחס המדדים {index_ratio:g}", adj))
    capped = min(adj, cap) if cap is not None else adj            # "והכל לא יותר מ-450,000 (מתואם)"
    return {"adjusted": capped, "before_cap": adj, "cap": cap, "difference": diff, "steps": steps}


def car_value_calc(year: int, vehicle: str = "car", ctype: str = "regular", price: float | None = None,
                   original: float | None = None, reg_year: int | None = None, index_ratio: float | None = None,
                   avg_price: float | None = None, fx_ratio: float = 1.0, cap: float | None = None,
                   rate: float | None = None, reduction: float | None = None, before_2010: bool = False,
                   m1n1: bool = True, months: float = 12.0, marginal: float = 0.35) -> dict:
    """שווי שימוש ברכב — תקנות מס הכנסה (שווי השימוש ברכב) 1–2 + הוראת שעה תקנה 1. מחזיר 'needs' (עובדות חסרות) במקום לנחש."""
    cb = DATA["car_benefit"]
    needs, notes, steps = [], [], []
    if vehicle == "motorcycle":                                    # תקנה 2(ב): אופנוע L3 — סכום קבוע, לא תלוי בשיעור/תקרה/הפחתות
        mc = cb.get("motorcycle_monthly_by_year", {}).get(str(year))
        if mc is None:
            needs.append(f"שווי חודשי לאופנוע L3 לשנת {year} אינו ב-tax_data.json (תקנה 2(ב)) — לאמת מול הודעת הרשות")
            return {"needs": needs, "monthly_value": None}
        monthly = float(mc)
        steps.append(("תקנה 2(ב): שווי חודשי קבוע לאופנוע L3", monthly))
    else:
        if before_2010:
            needs.append("רכב שנרשם לראשונה לפני 1.1.2010: הוראת השעה (תקנה 1(ב1)) מפחיתה מ'הסכומים הנקובים בתוספת' לתקנות העיקריות, "
                         "והתוספת אינה בספרייה — יש להזין שווי לפי התוספת או לאמת מול הרשות; תקנה 2(א) לא הופעלה")
            return {"needs": needs, "monthly_value": None}
        if ctype != "regular" and not m1n1:
            notes.append("הפחתת רכב ירוק חלה על רכב שסיווגו M1/N1 בלבד (הוראת שעה, תקנה 1(ג1),(ד1),(ד2)) — לא הופחת")
        use_cap = cap if cap is not None else cb["price_cap_by_year"].get(str(year))
        if use_cap is None:
            needs.append(f"תקרת המחיר המתואם לשנת {year} אינה בנוסח (תקנה 1, 'המחיר המתואם לצרכן') — יש להזין --cap מהודעת הרשות")
        if price is not None:
            adj, before_cap = min(price, use_cap) if use_cap is not None else price, price
            steps.append(("מחיר מתואם לצרכן (הוזן)", price))
        else:
            if original is None:
                needs.append("המחיר המקורי של הרכב (מחירון היבואן ביום הרישום לראשונה או 1.1 בשנת הרישום, המאוחר) — או --price אם המחיר המתואם כבר ידוע")
            if reg_year is None:
                needs.append("שנת הרישום לראשונה")
            elif reg_year > year:
                needs.append("שנת הרישום מאוחרת משנת המס")
            if original is not None and reg_year is not None and reg_year < year:
                if index_ratio is None:
                    needs.append("יחס המדדים: מדד ידוע ב-1.1 של שנת המס חלקי מדד ידוע ב-1.1 של שנת הרישום")
                if avg_price is None:
                    needs.append("'המחיר הממוצע' (ממוצע מחירי המחירון בשנת הרישום, תקנה 1) לצורך הפרש ההתאמה — או אישור שאין הפרש")
        if needs:
            return {"needs": needs, "monthly_value": None}
        if price is None:
            r = car_adjusted_price(original, reg_year, year, index_ratio, avg_price, fx_ratio, use_cap)
            adj, before_cap = r["adjusted"], r["before_cap"]
            steps += r["steps"]
        if use_cap is not None and before_cap > use_cap:
            notes.append(f"המחיר המתואם הוגבל לתקרה {ils(use_cap)} (תקנה 1)")
        steps.append(("מחיר מתואם לצרכן לחישוב (אחרי תקרה)", adj))
        use_rate = rate if rate is not None else cb["rate"]
        rounded = _round10(adj * use_rate)                         # תקנה 2(א): מכפלה בשיעור, עיגול ל-10 ₪ — לפני ההפחתה (הוראת שעה 'אחרי מכפלה של 10')
        steps.append((f"× שיעור שווי שימוש {pct(use_rate)}, מעוגל ל-10 ₪", rounded))
        red = 0.0
        if ctype != "regular" and m1n1:
            if reduction is not None:
                red = reduction
            elif year == DATA_YEAR:
                red = float(cb["monthly_reduction_2026"][ctype])   # הוראת שעה 1(ג1)/(ד1)/(ד2) — 2026
            elif 2022 <= year <= 2028:
                needs.append(f"סכום ההפחתה ל{ctype} בשנת {year} אינו ב-tax_data.json — יש להזין --reduction (הוראת שעה תקנה 1(ו): מתואם ב-1.1)")
                return {"needs": needs, "monthly_value": None}
            if not (2022 <= year <= 2028):
                red = 0.0
                notes.append("הוראת השעה חלה 1.1.2022–31.12.2028 — אין הפחתה בשנה זו")
            steps.append((f"הפחתת רכב {ctype} (הוראת שעה, תקנה 1; אין כפל הפחתות לפי 1(ה))", -red))
        monthly = max(0.0, rounded - red)
        if rounded - red < 0:
            notes.append("ההפחתה עולה על השווי — נקבע 0 (הנוסח אינו קובע במפורש; לאמת)")
    tax_m = monthly * marginal
    return {"needs": [], "monthly_value": monthly, "annual_value": monthly * months, "period_value": monthly * months,
            "monthly_tax": tax_m, "period_tax": tax_m * months, "steps": steps, "notes": notes, "months": months}


def cmd_car_value(a) -> dict:
    year = a.year or DATA_YEAR
    r = car_value_calc(year, a.vehicle, a.type, a.price, a.original_price, a.reg_year, a.index_ratio, a.avg_price,
                       a.fx_ratio, a.cap, a.rate, a.reduction, a.registered_before_2010, not a.not_m1n1, a.months, a.marginal_rate)
    if r["needs"]:
        md = "### שווי שימוש ברכב — חסרות עובדות\n\n" + "\n".join(f"- ❓ {n}" for n in r["needs"])
        return {"result": r, "markdown": md}
    rows = [(k, ils(v)) for k, v in r["steps"]]
    rows += [("**שווי שימוש חודשי**", f"**{ils(r['monthly_value'])}**"),
             (f"שווי ל-{a.months:g} חודשים", ils(r["period_value"])),
             (f"מס (שולי {pct(a.marginal_rate)}) ל-{a.months:g} חודשים", ils(r["period_tax"]))]
    md = table(rows, f"שווי שימוש ברכב — שנת מס {year}")
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- ⚠️ {n}" for n in r["notes"])
    md += ("\n\n_תקנות שווי השימוש ברכב 1–2 (+ הוראת שעה תקנה 1). לא נבדקו כאן: רכב תפעולי/שימוש חלקי בחודש (תקנות 3 ואילך), "
           "שיעור שווי השימוש (2.48% לפי מדרגה (7) — תלוי בנתון סטטיסטי), יבוא אישי (פחת שימוש 1% לחודש). ב\"ל ובריאות על השווי — לא כלולים._")
    return {"result": r, "markdown": md}


def monthly_wht(monthly: float, credit_points: float, year: int | None = None) -> float:
    """קירוב לניכוי חודשי: מדרגות שנתיות/12 פחות נקודות זיכוי (תוספת א׳ לתקנות ניכוי ממשכורת אינה בספרייה — יש לאמת מול הטבלה)."""
    yp = year_params(year)
    tax = bracketed(monthly * 12, yp["brackets"])[0] - credit_points * yp["cp"]
    return max(0.0, tax) / 12


def irregular_salary_calc(monthly: float, irregular: float, credit_points: float, bankrupt: bool = False,
                          year: int | None = None) -> dict:
    """ניכוי ממשכורת בלתי קבועה — תקנה 4(א) לתקנות ניכוי ממשכורת: 12 × [מס(משכורת החודש + 1/12 מהבלתי קבועה) − מס(משכורת החודש)];
    פושט רגל/חברה בפירוק — לא פחות מ-25%."""
    base = monthly_wht(monthly, credit_points, year)
    with_x = monthly_wht(monthly + irregular / 12, credit_points, year)
    diff = with_x - base                                           # "הפרש המס"
    wht = 12 * diff                                                # תקנה 4(א): הפרש המס × 12
    floor = 0.25 * irregular if bankrupt else 0.0                  # תקנה 4(א) סיפא: פושט רגל / חברה בפירוק — לא פחות מ-25%
    return {"monthly_salary": monthly, "irregular": irregular, "tax_on_monthly": base, "tax_on_monthly_plus_twelfth": with_x,
            "tax_difference": diff, "withholding_formula": wht, "withholding": max(wht, floor), "floor_applied": wht < floor,
            "effective_rate": (max(wht, floor) / irregular) if irregular else 0.0}


def cmd_irregular_salary(a) -> dict:
    r = irregular_salary_calc(a.monthly_salary, a.irregular, a.credit_points, a.bankrupt, a.year)
    md = table([
        ("משכורת חודש קבועה", ils(r["monthly_salary"])),
        ("משכורת בלתי קבועה", ils(r["irregular"])),
        ("מס חודשי על המשכורת (קירוב)", ils(r["tax_on_monthly"])),
        ("מס חודשי על המשכורת + 1/12 מהבלתי קבועה", ils(r["tax_on_monthly_plus_twelfth"])),
        ("הפרש המס", ils(r["tax_difference"])),
        ("הפרש המס × 12 (תקנה 4(א))", ils(r["withholding_formula"])),
        ("**ניכוי במקור על המשכורת הבלתי קבועה**", f"**{ils(r['withholding'])}**"),
        ("שיעור ניכוי אפקטיבי", pct(r["effective_rate"])),
    ], "ניכוי ממשכורת בלתי קבועה — תקנה 4")
    if r["floor_applied"]:
        md += "\n\n- הוחל רצפה 25% (פושט רגל/חברה בפירוק — תקנה 4(א) סיפא)."
    md += ("\n\n_קירוב: 'המס שיש לנכות ממשכורת החודש' נלקח כמדרגות שנתיות/12 בניכוי נקודות זיכוי/12; תוספת א׳ לתקנות אינה בספרייה — לאמת מול הטבלה. "
           "ללא מס יסף. עובד יומי (תקנה 4(ב), ×300, תוספת ב׳), שינוי שיעור בידי פקיד השומה (4(ג)) ומענק פרישה — לא מחושבים. "
           "ניסוח 'הפרש המס' בתקנה אינו חד-משמעי — פורש כהפרש בין מס על משכורת החודש+1/12 לבין מס על משכורת החודש._")
    md += "\n\n**שאלות:** האם התשלום 'משכורת בלתי קבועה' לפי הגדרה בתקנה 1 (בונוס/הטבה/תשלום נפרד)? מה משכורת החודש בפועל, ויש הכנסה נוספת (תיאום מס/0101)?"
    return {"result": r, "markdown": md}


def cmd_wht_card(a) -> dict:
    """מועדי כרטיס עובד (טופס 0101) — תקנה 2(א),(ד)."""
    out = []
    if a.start_date:
        s = parse_date(a.start_date)
        first = parse_date(a.first_salary_date) if a.first_salary_date else None
        cand = [s + timedelta(days=7)]
        if first:
            cand.append(first)                                     # 2(א)(1): תוך שבוע מתחילת העבודה או ביום קבלת המשכורת הראשונה — המוקדם
        due = min(cand)
        out.append(("מילוי כרטיס עובד ראשון (2(א)(1))", due.strftime("%d.%m.%Y")))
        out.append(("עדכון שנתי הבא (2(א)(2))", f"01.01.{s.year + 1}"))
    if a.change_date:
        c = parse_date(a.change_date)
        out.append(("הודעה על שינוי פרטים (2(ד))", (c + timedelta(days=7)).strftime("%d.%m.%Y")))
    if not out:
        raise SystemExit("יש להזין --start-date ו/או --change-date")
    md = table(out, "מועדי כרטיס עובד (טופס 0101)")
    md += ("\n\n_'תוך שבוע ימים' חושב כ-7 ימים קלנדריים מהיום הקובע (יש לאמת שיטת מנייה). פטורים: עובד יומי/זר (2(א)), מעביד ממוכן באישור המנהל (2(ה)). "
           "עבודה נוספת: הצהרה אצל מעביד אחד (2(ב)) — השאלה: האם יש מקום עבודה נוסף או קצבה חייבת?_")
    return {"result": dict(out), "markdown": md}


# ── D03-F05: עצמאים — מקדמות (174–181) והוצאות מוגבלות בתקנות ────────────────
def cmd_advances(a) -> dict:
    """מקדמות לפי 175(א): 10 תשלומים של 10% ממס 'השנה הקובעת' (174), 15 בכל חודש פברואר–נובמבר.
    בדיקת סף להגדלה לפי 180(ב)(2) והתראת פיגור לפי 190(א)(1)(א). אין חישוב הפרשי הצמדה וריבית (159א) ואין דחיית 175(ו)."""
    year = a.year if a.year is not None else DATA_YEAR
    missing = []
    if a.base_tax is None:
        missing = ["מס השנה הקובעת (174) — מהשומה האחרונה (שנה שנשומה עד 1 בינואר); אם אין שומה כלל — עסק חדש, סעיף 181 (אומדן + הצהרות)",
                   "האם השומה סופית או שנויה במחלוקת (178: הגבוה מבין הסכום שאינו שנוי במחלוקת לבין הקביעה האחרונה)",
                   "האם המדינה קבעה לנישום מקדמות לפי אחוז ממחזור (175(ב)) — אז האחוז נקבע בהודעת פקיד השומה"]
        md = ("### מקדמות — חסרות עובדות (לא מנחשים)\n\n" + "\n".join(f"- {m}" for m in missing)
              + "\n\n_175(א), 174, 178, 181 לפקודה._")
        return {"result": {"missing": missing}, "markdown": md}
    inst = a.base_tax * 0.10                       # 175(א): 10% מהמס לשנה הקובעת
    months = list(range(2, 12))                    # 175(א): פברואר עד נובמבר
    rows = [(f"15.{m:02d}.{year}", ils(inst)) for m in months]
    total = inst * len(months)                     # 10 × 10% = 100% מהמס לשנה הקובעת
    rows.append(("**סה\"כ מקדמות לשנה**", f"**{ils(total)}**"))
    res = {"installment": inst, "installments": len(months), "total": total, "year": year}
    md = table(rows, f"מקדמות {year} — 10% מהמס לשנה הקובעת ({ils(a.base_tax)})")
    if a.expected_tax is not None:                 # 180(ב)(2): עליית מס צפויה
        gap = a.expected_tax - total
        threshold = min(0.20 * total, 500000.0)    # "20% לפחות או 500,000 לפחות, לפי הנמוך"
        eligible = gap > 0 and gap >= threshold
        res.update({"gap": gap, "increase_threshold": threshold, "increase_possible": eligible})
        md += (f"\n\n**180(ב)(2):** מס צפוי {ils(a.expected_tax)} מול מקדמות {ils(total)} — פער {ils(gap)}; סף = הנמוך מבין 20% "
               f"({ils(0.20 * total)}) ל-500,000 ₪ = {ils(threshold)}. "
               + ("הפער מגיע לסף — פקיד השומה **רשאי** להגדיל מקדמות (שיקול דעת; ההחלטה ניתנת להשגה כשומה)."
                  if eligible else "הפער אינו מגיע לסף — אין עילה להגדלה לפי (ב)(2)."))
        if gap < 0:
            md += ("\n\n**180(א):** המס הצפוי נמוך מהמס לשנה הקובעת — ניתן לבקש מפקיד השומה פטור/הקטנה "
                   "(שיקול דעת; **לא** למי שחייב בפנקסים ואינו מנהלם).")
    if a.days_late is not None:
        res["late_penalty_applies"] = a.days_late > 7
        md += ("\n\n**190(א)(1)(א):** " + (f"פיגור של {a.days_late:g} ימים (> 7) — יווסף קנס בגובה הפרשי הצמדה וריבית (159א) "
               "מהמועד ועד התשלום או תום שנת המס, המוקדם; הסכום אינו מחושב כאן (דורש מדד וריבית)."
               if a.days_late > 7 else f"פיגור של {a.days_late:g} ימים (≤ 7) — אין קנס פיגור במקדמה."))
    md += ("\n\n_175(א), 174, 180 לפקודה. אינו כולל: דחיית מועד לפי 175(ו) (ימי מנוחה — לבדוק בלוח), מקדמות לפי מחזור (175(ב)), "
           "חברה/חברה משפחתית (175(ג)–(ה)), ניכוי במקור שקוזז כמקדמה (177 — רק באישור בכתב)._")
    return {"result": res, "markdown": md}


# תקנות מס הכנסה (ניכוי הוצאות מסויימות), תשל"ב-1972 — סכומים מתואמים (הערות העורך בנוסח; לאמת מול רשומות)
EXP_REGS = {
    "refreshments_rate": 0.80,        # תקנה 2(1)
    "gift_cap_per_person": 240.0,     # תקנה 2(4): "בשנים 2024 עד 2027, 240 ש״ח לשנה לאדם" (בישראל)
    "landline_cap": 26600.0,          # תקנה 2ב(א)(1): 2024–2027 (ב-(א)(2) הנוסח: "2024 ו-2025" — אי-התאמה)
    "landline_floor1": 2700.0,        # תקנה 2ב(א)(1)
    "landline_floor2": 5300.0,        # תקנה 2ב(א)(2)
    "mobile_cap": 1380.0,             # תקנה 2ב(ג)(1): 2023–2027
}
CAR_RATES = {  # תקנות ניכוי הוצאות רכב, תקנה 2: סעיף → שיעור
    "regular": ("2(1)", 0.45), "l3": ("2(1א)", 0.25), "taxi": ("2(1ב)", 0.90),
    "tour": ("2(1ג)", 0.80), "driving": ("2(1ד)", 0.775), "driving-auto": ("2(1ד)", 0.68),
}


def cmd_expenses(a) -> dict:
    """הוצאות מוגבלות בתקנות: כיבוד (2(1)), מתנות (2(4)), נייד (2ב(ג)), טלפון קווי בבית (2ב(א)), רכב (תקנות רכב 2)."""
    E = EXP_REGS
    rows, res, missing, notes = [], {}, [], []
    year = a.year if a.year is not None else DATA_YEAR
    if year not in (2024, 2025, 2026, 2027):
        notes.append(f"⚠️ סכומי 2(4), 2ב(א), 2ב(ג) בטבלה מתואמים ל-2024–2027 — לשנת {year} יש לאמת מול הנוסח.")
    if a.refreshments is not None:
        v = a.refreshments * E["refreshments_rate"]            # 2(1)
        rows.append(("כיבוד קל במקום העיסוק — 80% [תקנה 2(1)]", ils(v))); res["refreshments"] = v
        notes.append("2(1): רק במקום העיסוק; אירוח בארץ — אינו מותר כלל (תקנה 3).")
    if a.gift:
        v = sum(min(g, E["gift_cap_per_person"]) for g in a.gift)   # 2(4): תקרה לאדם לשנה
        rows.append((f"מתנות ({len(a.gift)} מקבלים, תקרה {ils(E['gift_cap_per_person'])} לאדם) [תקנה 2(4)]", ils(v))); res["gifts"] = v
        notes.append("2(4): מותר רק אם נרשמו פרטי המקבל, מקום נתינה וקבלות; מתנה בחו\"ל — 15$ לאדם (לא מחושב כאן). "
                     "יש לצרף את כל המתנות לאותו אדם בשנה כסכום אחד.")
    if a.mobile is not None:
        if a.mobile_employment:                                     # 2ב(ג)(3)
            v = 0.0
            notes.append("2ב(ג)(3): נייד שהוצא בייצור הכנסת עבודה — לא מותר כלל.")
        else:
            v = a.mobile - min(E["mobile_cap"], a.mobile / 2)       # 2ב(ג)(1): לא יותר הנמוך מבין 1,380 למחצית
        rows.append(("טלפון נייד — מותר בניכוי [תקנה 2ב(ג)]", ils(v))); res["mobile"] = v
        if not a.mobile_employment:
            missing.append("נייד: האם ההוצאה בייצור הכנסת עבודה (שכיר)? (2ב(ג)(3)) — הונח שלא; אם הנייד הועמד לעובד — מותר במלואו (2ב(ג)(2))")
    if a.landline is not None:
        if not a.home_main_business:                                # 2ב(א): ברירת מחדל — אין ניכוי
            v = 0.0
            missing.append("טלפון קווי בבית: האם בית המגורים משמש את **עיקר** העסק (והוכח לפקיד השומה)? ללא כך — אין ניכוי (2ב(א))")
        else:
            if a.landline_months > 12:
                raise SystemExit("--landline-months חייב להיות בין 0 ל-12 (2ב(א1): יחס ל-12)")
            k = a.landline_months / 12.0                            # 2ב(א1): שיעור השימוש — מכפיל גם את ההוצאות וגם את הסכומים
            exp_k = a.landline * k
            cap, f1, f2 = E["landline_cap"] * k, E["landline_floor1"] * k, E["landline_floor2"] * k
            v = min(0.8 * exp_k, max(0.0, exp_k - f1)) if exp_k <= cap else max(0.0, exp_k - f2)
        rows.append(("טלפון קווי בבית — מותר בניכוי [תקנה 2ב(א)]", ils(v))); res["landline"] = v
    if a.car_expenses is not None:
        sec, rate = CAR_RATES[a.car_type]
        if a.usage_value is None:
            missing.append("רכב: שווי השימוש השנתי (תקנות שווי השימוש) — נדרש לחישוב 'הוצאות פחות שווי'; הונח 0 (אז הניכוי = הוצאות מלאות — לא סביר)")
        u = a.usage_value or 0.0
        v = max(a.car_expenses - u, rate * a.car_expenses)         # תקנה 2: "לפי הגבוה"
        rows.append((f"רכב — הגבוה מבין (הוצאות − שווי) ל-{pct(rate)} [תקנות רכב {sec}]", ils(v))); res["car"] = v
        notes.append("רכב: הוצאות החזקה כוללות פחת (תקנה 1); חל על הכנסה שאינה הכנסת עבודה; דורש רישום קריאת מונה (תקנה 6).")
    if not rows:
        raise SystemExit("לא צוין פריט — השתמש באחד מ: --refreshments --gift --mobile --landline --car-expenses")
    md = table(rows, f"הוצאות מוגבלות — עצמאי ({year})")
    if missing:
        md += "\n\n**עובדות חסרות/הנחות:**\n" + "\n".join(f"- {m}" for m in missing)
    md += "\n\n" + "\n".join(f"_{n}_" for n in notes)
    md += "\n\n_הסכומים הנקובים מופיעים כהערת עורך בנוסח המשולב — לאמת מול רשומות לפני ציטוט._"
    return {"result": res, "markdown": md}


# ── securities-sale (D06-F05) ────────────────────────────────────────────
SEC_FIXING_DATE = date(2003, 1, 1)     # 88 "מועד קובע"
SEC_CHANGE_DATE = date(2012, 1, 1)     # 88 "מועד השינוי"
SEC_MID_CAP = 0.20                     # 91(ב1)(1)(א)(2): "בשיעור שלא יעלה על 20%"
SEC_WHT_REAL = 0.25                    # תקנה 2(א) לתקנות ניכוי מתמורה: 25% מרווח ההון הריאלי
SEC_WHT_UNLINKED = 0.15                # תקנה 2(ב): נייר ערך שאינו צמוד — 15% מרווח ההון


def cmd_securities_sale(a) -> dict:
    """מכירת נייר ערך בידי יחיד: רווח הון → סכום אינפלציוני → רווח ריאלי → קיזוז הפסדים (92) → מס (91(ב),(ב1),(ג))
    → מס יסף (121ב) → ניכוי במקור (תקנה 2). עובדות חסרות נשאלות ולא מנוחשות."""
    yp = year_params(getattr(a, "year", None))
    P = IT["passive_income_rates"]
    missing, warns, rows = [], [], []
    ub = a.unlinked_bond
    # 88 "ריווח הון" = תמורה − יתרת מחיר מקורי; "הפסד הון" = יתרת מחיר מקורי − תמורה
    gain_nom = a.proceeds - a.cost
    loss_now = max(0.0, -gain_nom)
    gain_nom = max(0.0, gain_nom)
    # 88 "סכום אינפלציוני" = החלק מהריווח השווה לעודף יתרת המחיר המקורי המתואם על יתרת המחיר המקורי
    # 91(ב)(3)(א): באג"ח לא צמודה כל הרווח נחשב ריאלי
    if ub:
        infl, adj_cost = 0.0, a.cost
    else:
        if a.index_ratio is None:
            missing.append("יחס המדד (מדד ביום המכירה ÷ מדד ביום הרכישה; בנייר ערך נקוב/צמוד למטבע חוץ — יחס שער המטבע, 88 'מדד') — "
                           "הונח 1.0 (אין סכום אינפלציוני) — מחמיר; חשב מדד עם `calc.py cpi` והזן --index-ratio")
        ratio = a.index_ratio if a.index_ratio is not None else 1.0
        adj_cost = a.cost * max(1.0, ratio)   # 88 "יתרת המחיר המקורי המתואם" — מדד שלילי אינו מקטין (העודף בלבד)
        infl = min(gain_nom, max(0.0, adj_cost - a.cost))
    real = gain_nom - infl                    # 88 "ריווח הון ריאלי" = ריווח ההון פחות הסכום האינפלציוני
    # 92(א)(1): הפסד שוטף מקוזז תחילה כנגד רווח הון ריאלי; 92(ב): הפסד מועבר — רק כנגד רווח הון, בשנים הבאות
    cur_loss = a.current_loss
    off_cur = min(real, cur_loss)
    off_carry = min(real - off_cur, a.carry_loss)
    taxable_real = real - off_cur - off_carry
    carry_out = (cur_loss - off_cur) + (a.carry_loss - off_carry) + loss_now
    rate = P["capital_gain_unlinked_bond_significant_shareholder" if a.significant else "capital_gain_unlinked_bond_regular"] if ub \
        else P["capital_gain_real_significant_shareholder" if a.significant else "capital_gain_real_regular"]
    nl = nonlabor_brackets(yp["brackets"])
    base_inc = a.other_income

    def top_tax(amount, cap):                  # "כשלב הגבוה ביותר", שיעור שלא יעלה על cap
        if amount <= 0:
            return 0.0
        return capped_stacked_tax(base_inc, amount, yp["brackets"] if a.age60 else nl, cap)

    # 91(ב1): נכס שנרכש לפני מועד השינוי — חלוקה לינארית לפי ימי החזקה
    pd_, sd_ = (parse_date(a.purchase_date) if a.purchase_date else None), (parse_date(a.sale_date) if a.sale_date else None)
    linear = False
    if pd_ and sd_:
        if sd_ < pd_:
            raise SystemExit("תאריך המכירה מוקדם מתאריך הרכישה")
        if pd_ < SEC_CHANGE_DATE:
            if a.listed_pre2012 is None and not a.exempt_fund:
                missing.append("האם נייר הערך רשום למסחר בבורסה והתרשם לפני 1.1.2012 (או יחידה בקרן נאמנות פטורה)? אם כן — אין חלוקה לינארית "
                               "(91(ב1)(1ב)); הונח שלא — חלוקה לינארית")
            linear = not (a.listed_pre2012 or a.exempt_fund)
        if pd_ < SEC_FIXING_DATE:
            missing.append("רכישה לפני 1.1.2003: האם יש רווחים ראויים לחלוקה (94ב) שיש להפחית מהרווח לפי 91(ב1)(1א)? לא הופחתו — נדרש חישוב רווחים ראויים")
    else:
        missing.append("תאריכי רכישה ומכירה (--purchase-date --sale-date) — נדרשים לבדיקת חלוקה לינארית לנכס שנרכש לפני 1.1.2012 (91(ב1)); "
                           "ללא תאריכים הונח שיעור 91(ב) על כל הרווח")
    if linear:
        tot = (sd_ - pd_).days
        if tot <= 0:
            raise SystemExit("תקופת ההחזקה חייבת להיות חיובית כדי לחלק לינארית")
        d_pre = max(0, (SEC_FIXING_DATE - pd_).days)                              # 88: עד היום שקדם למועד הקובע
        d_mid = max(0, (min(SEC_CHANGE_DATE, sd_) - max(pd_, SEC_FIXING_DATE)).days)  # מהמועד הקובע/רכישה עד היום שקדם למועד השינוי
        d_mid = min(d_mid, tot - d_pre)
        d_post = tot - d_pre - d_mid
        parts = [("עד 31.12.2002 — מדרגות 121", taxable_real * d_pre / tot, None),
                 ("1.1.2003–31.12.2011 — עד 20% (25% מהותי; 15%/20% אג\"ח לא צמודה)", taxable_real * d_mid / tot,
                  rate if ub else (0.25 if a.significant else SEC_MID_CAP)),
                 (f"מ-1.1.2012 — עד {pct(rate)} [91(ב)]", taxable_real * d_post / tot, rate)]
        base_tax, stack = 0.0, 0.0
        for label, amt, cap in parts:
            if amt <= 0:
                continue
            if cap is None:     # 91(ב1)(1)(א)(1): "כאמור בסעיף 121"
                t = stacked_tax(base_inc + stack, amt, yp["brackets"] if a.age60 else nl)
            else:
                t = capped_stacked_tax(base_inc + stack, amt, yp["brackets"] if a.age60 else nl, cap)
            rows.append((f"{label}: {ils(amt)}", ils(t)))
            base_tax += t
            stack += amt
        lin_info = {"days_total": tot, "days_pre2003": d_pre, "days_2003_2011": d_mid, "days_from_2012": d_post}
        warns.append("חלוקה לפי ימי החזקה (88); כללי עיגול תקופות שקבע שר האוצר לא נבדקו — לאמת. הפסדים קוזזו יחסית בין התקופות (הנחה).")
    else:
        base_tax = top_tax(taxable_real, rate)
        rows.append((f"מס על רווח ריאלי {ils(taxable_real)} — עד {pct(rate)} [91(ב)]", ils(base_tax)))
        lin_info = None
    # 91(ג): מס 10% על "סכום אינפלציוני חייב" — רק לנכס שנרכש לפני 1.1.1994 — לא מחושב
    if pd_ and pd_ < date(1994, 1, 1) and infl > 0:
        warns.append("נכס שנרכש לפני 1.1.1994: חלק מהסכום האינפלציוני עשוי להיות 'סכום אינפלציוני חייב' ב-10% (88, 91(ג)) — דורש חישוב לפי מדד 31.12.1993; לא חושב כאן.")
    elif not pd_ and infl > 0:
        missing.append("האם הנכס נרכש לפני 1.1.1994? אם כן — 'סכום אינפלציוני חייב' ב-10% (91(ג)) — לא חושב")
    st = surtax(a.other_income + taxable_real, taxable_real, yp["surtax"], additional_capital=yp["year"] >= 2025)
    total = base_tax + st["total"]
    # תקנה 2: ניכוי במקור ממוכר יחיד — 25% מרווח הון ריאלי; 15% מרווח ההון בנייר ערך שאינו צמוד
    wht = (SEC_WHT_UNLINKED * gain_nom) if ub else (SEC_WHT_REAL * real)
    if a.significant:
        warns.append("תקנה 2(א): הניכוי במקור הוא 25% גם למוכר בעל מניות מהותי — ההפרש עד 30% ייגבה בדוח השנתי/במקדמה (91(ד)).")
    res = {"gain_nominal": gain_nom, "loss_nominal": loss_now, "adjusted_cost": adj_cost, "inflationary_amount": infl,
           "real_gain": real, "offset_current_loss": off_cur, "offset_carry_loss": off_carry, "taxable_real_gain": taxable_real,
           "loss_carried_forward": carry_out, "rate_cap": rate, "tax": base_tax, "surtax": st, "total_tax": total,
           "statutory_withholding": wht, "linear": linear, "linear_days": lin_info}
    md_rows = [("תמורה", ils(a.proceeds)), ("יתרת מחיר מקורי", ils(a.cost))]
    if loss_now:
        md_rows.append(("**הפסד הון (88)**", f"**{ils(loss_now)}**"))
    else:
        md_rows += [("ריווח הון נומינלי", ils(gain_nom)), ("סכום אינפלציוני (פטור — 88)", ils(infl)),
                    ("**ריווח הון ריאלי**", f"**{ils(real)}**")]
    if cur_loss or a.carry_loss:
        md_rows += [("קיזוז הפסד שוטף — 92(א)(1)", ils(off_cur)), ("קיזוז הפסד מועבר — 92(ב)", ils(off_carry)),
                    ("רווח ריאלי חייב", ils(taxable_real))]
    md_rows += rows
    md_rows += [("מס יסף 3% (121ב(א))", ils(st["general"])), ("מס יסף נוסף 2% (121ב(א1))", ils(st["capital_extra"])),
                ("**סה\"כ מס**", f"**{ils(total)}**")]
    if carry_out:
        md_rows.append(("הפסד לקיזוז בשנים הבאות (92(ב) — בכפוף להגשת דוח)", ils(carry_out)))
    md_rows.append(("ניכוי במקור צפוי (תקנה 2)", ils(wht)))
    if a.withheld is not None:
        res["balance_vs_withheld"] = total - a.withheld
        md_rows.append(("**יתרה לתשלום (+) / החזר (−) מול מה שנוכה**", f"**{ils(total - a.withheld)}**"))
    md = table(md_rows, f"מכירת נייר ערך — יחיד, שנת מס {yp['year']}")
    if missing:
        md += "\n\n**עובדות חסרות/הנחות:**\n" + "\n".join(f"- {m}" for m in missing)
    notes = warns + ["הבחנה הון/עסק (89(ג)) והאם 'בעל מניות מהותי' במועד המכירה או ב-12 החודשים שקדמו (91(ב)(2)) — לברר.",
                     "קיזוז הפסד מני\"ע גם כנגד ריבית/דיבידנד (92(א)(4)) — לא חושב כאן.",
                     "מכירה בחסר/עסקה עתידית/ני\"ע זר: ניכוי וחישוב לפי תקנות 3–4 — לא מחושב כאן."]
    md += "\n\n" + "\n".join(f"_{n}_" for n in notes)
    res["missing_facts"], res["warnings"] = missing, warns
    return {"result": res, "markdown": md}


# ── בעלי שליטה: משיכות 3(ט1), הלוואה 3(י), ייחוס 62א (D08-F05) ────────────
EMP_BEN = DATA["employment_benefits"]


def _cs() -> dict:
    """ספי בעלי שליטה מ-tax_data.json (corporate.controlling_shareholders)."""
    return DATA["corporate"]["controlling_shareholders"]


def _marginal_121(other: float, extra: float, year: int | None) -> float:
    """מס (כולל מס יסף) על הכנסה חייבת 'extra' שנערמת מעל הכנסה אחרת — לפי סעיף 121 + 121ב(א); ללא נקודות זיכוי."""
    if extra <= 0:
        return 0.0
    return (income_tax_calc(other + extra, 0.0, 0.0, year)["total_tax"]
            - income_tax_calc(other, 0.0, 0.0, year)["total_tax"])


def _dividend_tax_125b(other: float, div: float, year: int | None) -> dict:
    """דיבידנד לבעל מניות מהותי: 125ב(2) 30% + מס יסף 121ב(א)+(א1) על החלק ההוני."""
    yp = year_params(year)
    rate = IT["passive_income_rates"]["dividend_significant_shareholder"]
    st_all = surtax(other + div, div, yp["surtax"], yp["year"] >= 2025)["total"]
    st_other = surtax(other, 0.0, yp["surtax"], yp["year"] >= 2025)["total"]
    return {"gross": div, "rate": rate, "tax": div * rate, "surtax": st_all - st_other,
            "total": div * rate + st_all - st_other}


def withdrawal_3t1_calc(amount: float = 0.0, peak_current: float | None = None, peak_prior: float | None = None,
                        credit_balance: float = 0.0, bank_loan: float = 0.0, profits: str = "unknown",
                        distributable_profits: float | None = None, profit_share: float = 1.0,
                        employment: bool = False, other_income: float = 0.0,
                        asset_cost: float = 0.0, asset_credit: float = 0.0, apartment_loan: float = 0.0,
                        is_apartment: bool = False, market_use_value: float | None = None,
                        use_payments: float = 0.0, use_days: int = 365, rate: float | None = None,
                        interim_days: int | None = None, interest_paid: float = 0.0,
                        year: int | None = None) -> dict:
    """סעיף 3(ט1) לפקודה — משיכת כספים/העמדת נכס לבעל מניות מהותי."""
    thr = _cs().get("withdrawal_3t1_cumulative_threshold", 100000)   # 3(ט1)(1) "מאה אלף שקלים חדשים"
    yy = DATA_YEAR if year is None else int(year)
    missing, assumed = [], []
    res: dict = {"threshold": thr}

    # ── משיכת כספים ──
    cash = {"amount": amount}
    if amount > 0:
        pc, pp = peak_current, peak_prior
        if pc is None:
            pc = amount; assumed.append("--peak-current לא הוזן: הוחזק כסכום המשיכה (שיא היתרה המצטברת ביום כלשהו בשנת המשיכה)")
        if pp is None:
            pp = 0.0; assumed.append("--peak-prior לא הוזן: הוחזק 0 — לא היו משיכות/חובות בשנה שלפני (3(ט1)(1) בוחן גם 'ביום כלשהו בשנת המס שלפניה')")
        # 3(ט1)(1) "משיכה של כספים": לא יראו משיכה אם הסכום המצטבר לא עלה על 100,000 ביום כלשהו בשנה ובשנה שלפניה
        de_min = pc <= thr and pp <= thr
        base = 0.0 if de_min else max(0.0, amount - credit_balance - bank_loan)   # 3(ט1)(6)(א)(1)-(2)
        cash.update({"peak_current": pc, "peak_prior": pp, "de_minimis": de_min, "credit_balance": credit_balance,
                     "bank_loan": bank_loan, "base": base, "charge_year": yy + 1})   # מועד החיוב (1): תום שנה שלאחר
        if bank_loan:
            missing.append("הלוואה בנקאית (6)(א)(2): לאמת שהיא לשנתיים לפחות, הועברה תוך 60 ימים, הבעלים נושא בכל העלויות, ללא ערובת החברה")
        div = other_amt = 0.0
        if base > 0:
            if profits == "yes":
                # 3(ט1)(2)(א): דיבידנד אם היו רווחים (302(ב) לחוק החברות) ובהתאם לחלקו בהם
                cap = base if distributable_profits is None else min(base, distributable_profits * profit_share)
                if distributable_profits is None:
                    assumed.append("לא הוזן --distributable-profits: כל הבסיס סווג כדיבידנד (3(ט1)(2)(א) 'בהתאם לחלקו בהם' — יש להגביל לחלקו ברווחים לפי 302(ב))")
                div = cap
                other_amt = base - cap
            elif profits == "no":
                other_amt = base
            else:
                missing.append("האם היו 'רווחים' לפי 302(ב) לחוק החברות במועד החיוב (יתרת עודפים או עודפי שנתיים — הגבוה; דוחות לא מוקדמים מ-6 חודשים) — לא ידוע; מוצגים שני תרחישים")
        cash.update({"dividend_part": div, "other_part": other_amt})
        kind = "2(2) (הכנסת עבודה)" if employment else "2(1) (עסק/משלח יד)"
        cash["other_kind"] = kind
        if profits == "unknown" and base > 0:
            cash["scenario_all_dividend"] = _dividend_tax_125b(other_income, base, year)
            cash["scenario_no_profits"] = {"gross": base, "total": _marginal_121(other_income, base, year)}
        else:
            if div:
                cash["dividend_tax"] = _dividend_tax_125b(other_income, div, year)
            if other_amt:
                cash["other_tax"] = {"gross": other_amt, "total": _marginal_121(other_income, other_amt, year)}   # דיבידנד ממוסה נפרד (125ב) — אינו מעלה מדרגות 121
        if interim_days is not None and base > 0:
            r = rate if rate is not None else EMP_BEN["loan_benefit_max_interest_by_year"].get(str(yy))
            if r is None:
                missing.append(f"שיעור ריבית 3(ט) לשנת {yy} — לא ב-tax_data.json; הזן --rate")
            else:
                # 3(ט1)(8): עד מועד החיוב חל 3(ט) — הפרש ריבית = קרן × שיעור × ימים/365 פחות ריבית ששולמה
                diff = max(0.0, amount * r * interim_days / 365 - interest_paid)
                cash["interim_3t"] = {"rate": r, "days": interim_days, "interest_paid": interest_paid, "difference": diff}
                assumed.append("שיעור 3(ט): הערת עורך בסעיף 3(ט) (תקנות 1985 אינן בספרייה) — יש לאמת; מנגנון חישוב ההפרש הותאם מתקנה 3 לתקנות 3(י) (אנלוגיה, לא נוסח 3(ט))")
        elif base > 0:
            missing.append("ימי ההחזקה לפני מועד החיוב (--interim-days) לחישוב ריבית רעיונית לפי 3(ט) לפי 3(ט1)(8)")
    res["cash"] = cash

    # ── נכס ──
    asset = {"cost": asset_cost}
    if asset_cost > 0:
        ded2 = apartment_loan if is_apartment else 0.0   # 3(ט1)(6)(ב)(2): רק בדירה
        if apartment_loan and not is_apartment:
            assumed.append("--apartment-loan התעלמות: ניכוי (6)(ב)(2) חל בנכס שהוא דירה בלבד")
        if apartment_loan and is_apartment:
            missing.append("הלוואה על דירה (6)(ב)(2): לאמת תאגיד בנקאי, שעבוד קבוע על אותה דירה, לתקופה של 3 שנים לפחות")
        charge = max(0.0, asset_cost - asset_credit - ded2)   # 3(ט1)(6)(ב)
        r = rate if rate is not None else EMP_BEN["loan_benefit_max_interest_by_year"].get(str(yy))
        if r is None:
            missing.append(f"שיעור 3(ט)(1) לשנת {yy} — לא ב-tax_data.json; הזן --rate")
            use_val = None
        else:
            if market_use_value is None:
                missing.append("שווי שוק של השימוש בנכס (--market-use-value) — 3(ט1)(7) דורש את הגבוה מבין שווי השוק ל-שיעור×עלות")
            floor = r * asset_cost
            annual = max(market_use_value or 0.0, floor)
            use_val = max(0.0, annual * use_days / 365 - use_payments)   # 3(ט1)(7): בניכוי תשלומים ששילם
            assumed.append("שיעור 3(ט)(1) מהערת העורך בסעיף 3(ט) — יש לאמת מול התקנות; חלוקה ל-use_days יחסית (הנוסח אינו קובע חישוב יחסי)")
        asset.update({"credit_balance": asset_credit, "apartment_loan_deducted": ded2, "charge_base": charge,
                      "charge_tax": _marginal_121(other_income, charge, year),
                      "rate": r, "annual_use_value": None if use_val is None else use_val,
                      "use_tax": None if use_val is None else _marginal_121(other_income, use_val, year),
                      "note": "מועד החיוב — תום שנת ההעמדה ותום כל שנה עד ההשבה"})
        asset["note2"] = "סיווג הבסיס (דיבידנד/עבודה/עסק) לפי 3(ט1)(2) חל גם על נכס — המחשבון מחשב לפי מדרגות 121 (שמרני); אם היו רווחים — לבחון דיבידנד"
    res["asset"] = asset
    if year is not None and yy != DATA_YEAR:
        assumed.append(f"שנת {yy}: מדרגות מ-year_params; ספי 100,000 ו-125ב לפי הנוסח (ללא תיאום)")
    res["missing_facts"] = missing
    res["assumptions"] = assumed
    res["year"] = yy
    return res


def cmd_withdrawal_3t1(a) -> dict:
    r = withdrawal_3t1_calc(a.amount, a.peak_current, a.peak_prior, a.credit_balance, a.bank_loan, a.profits,
                            a.distributable_profits, a.profit_share, a.employment, a.other_income, a.asset_cost,
                            a.asset_credit, a.apartment_loan, a.apartment, a.market_use_value, a.use_payments,
                            a.use_days, a.rate, a.interim_days, a.interest_paid, a.year)
    rows = []
    c = r["cash"]
    if c.get("amount"):
        rows += [("משיכת כספים", ils(c["amount"])),
                 ("שיא יתרה — שנת המשיכה / שנה קודמת", f"{ils(c['peak_current'])} / {ils(c['peak_prior'])}"),
                 (f"סף דה-מינימיס 3(ט1)(1) ({ils(r['threshold'])}) — {'פטור' if c['de_minimis'] else 'חרג — כל המשיכה נספרת'}", "")]
        if not c["de_minimis"]:
            rows += [("בניכוי יתרת זכות (6)(א)(1)", f"({ils(c['credit_balance'])})"),
                     ("בניכוי הלוואה בנקאית (6)(א)(2)", f"({ils(c['bank_loan'])})"),
                     (f"**בסיס הכנסה במועד החיוב (תום {c['charge_year']})**", f"**{ils(c['base'])}**")]
            if "dividend_tax" in c:
                d = c["dividend_tax"]
                rows.append((f"דיבידנד {ils(d['gross'])}: 125ב 30% + מס יסף", f"{ils(d['tax'])} + {ils(d['surtax'])} = **{ils(d['total'])}**"))
            if "other_tax" in c:
                o = c["other_tax"]
                rows.append((f"{c['other_kind']} {ils(o['gross'])}: מדרגות 121 + יסף (בלי נקודות זיכוי)", f"**{ils(o['total'])}**"))
            if "scenario_all_dividend" in c:
                d = c["scenario_all_dividend"]
                rows += [("תרחיש א — יש רווחים (דיבידנד)", ils(d["total"])),
                         (f"תרחיש ב — אין רווחים ({c['other_kind']})", ils(c["scenario_no_profits"]["total"]))]
            if "interim_3t" in c:
                i = c["interim_3t"]
                rows.append((f"3(ט) עד מועד החיוב ({i['days']} ימים × {pct(i['rate'])})", ils(i["difference"])))
    s = r["asset"]
    if s.get("cost"):
        rows += [("עלות נכס", ils(s["cost"])), ("בסיס הכנסה — עלות בניכוי (6)(ב)", f"**{ils(s['charge_base'])}**"),
                 ("מס על הבסיס (121)", ils(s["charge_tax"]))]
        if s.get("annual_use_value") is not None:
            rows += [("שווי שימוש שנתי (7)", ils(s["annual_use_value"])), ("מס על שווי השימוש", ils(s["use_tax"]))]
    md = table(rows, "משיכות בעל מניות מהותי — סעיף 3(ט1)")
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — לברר, לא לנחש:**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    if r["assumptions"]:
        md += "\n\n**הנחות:**\n" + "\n".join(f"- {m}" for m in r["assumptions"])
    md += ("\n\n_לא מחושב: ביטוח לאומי; כללי אנטי-תכנון 3(ט1)(3)–(5) (השבה ומשיכה מחדש); חריג (9) הלוואה לחברה אחרת; "
           "הוראות תחולה ומעבר של התיקון (אינן בספרייה). `lookup.py ordinance \"3(ט1)\"`._")
    return {"result": r, "markdown": md}


def loan_3i_calc(principal: float, days: int = 365, interest_accrued: float = 0.0, year: int | None = None,
                 rate: float | None = None, actual_rate: float | None = None, lender_company: bool = True) -> dict:
    """סעיף 3(י) + תקנות 2–3 לתקנות שיעור ריבית: הפרש ריבית = קרן × שיעור × ימים/365 − ריבית שנצברה."""
    yy = DATA_YEAR if year is None else int(year)
    by = _cs().get("interest_3i_by_year", {})
    notes = []
    if actual_rate is not None:
        # תקנה 2(ב): גב אל גב — השיעור שנקבע להלוואה שנתן
        r, basis = actual_rate, "תקנה 2(ב) (גב-אל-גב) — התנאים המצטברים נדרשים (14 ימים, סכום, מועדים ושיעור זהים, לא מקרוב)"
    elif rate is not None:
        r, basis = rate, "שיעור שהוזן ידנית"
    elif str(yy) in by:
        r, basis = float(by[str(yy)]), f"תקנה 2(א) — שנת {yy} (הערת עורך בנוסח)"
    else:
        raise SystemExit(f"אין שיעור 3(י) לשנת {yy} ב-tax_data.json (תקנה 5א מעדכנת שנתית) — הזן --rate")
    gross = principal * r * days / 365          # תקנה 2(א)
    diff = max(0.0, gross - interest_accrued)   # תקנה 3
    if gross - interest_accrued < 0:
        notes.append("ריבית בפועל גבוהה מהשיעור — אין הפרש ריבית (לא נוצרת הכנסה שלילית)")
    corp = DATA["corporate"]["corporate_tax_rate"]   # 126(א)
    return {"principal": principal, "days": days, "rate": r, "basis": basis, "imputed_interest": gross,
            "interest_accrued": interest_accrued, "difference": diff,
            "tax_if_company": diff * corp if lender_company else None, "notes": notes, "year": yy}


def cmd_loan_3i(a) -> dict:
    r = loan_3i_calc(a.principal, a.days, a.interest_accrued, a.year, a.rate, a.actual_rate, not a.lender_individual)
    rows = [("קרן ההלוואה", ils(r["principal"])), ("ימי ההלוואה בשנת המס (תקנה 1 'תקופת הלוואה')", str(r["days"])),
            (f"שיעור — {r['basis']}", pct(r["rate"])), ("ריבית רעיונית = קרן × שיעור × ימים/365", ils(r["imputed_interest"])),
            ("ריבית שנצברה לפי תנאי ההלוואה", f"({ils(r['interest_accrued'])})"),
            ("**הפרש ריבית — הכנסה לפי 2(4) בידי המלווה (3(י)(1))**", f"**{ils(r['difference'])}**")]
    if r["tax_if_company"] is not None:
        rows.append(("מס חברות עליו (126(א))", ils(r["tax_if_company"])))
    md = table(rows, "הפרש ריבית — סעיף 3(י) ותקנות שיעור ריבית")
    md += ("\n\n**לבדוק לפני הסתמכות:** (1) הלוואה שסעיף 3(ט) חל עליה (בעל שליטה 5%+ שהוא יחיד לווה מחברה בשליטתו) מוחרגת מ-3(י) — "
           "אז חל 3(ט) והחישוב כאן אינו רלוונטי; (2) 'יחסים מיוחדים' (85א(ב)) בין הצדדים; (3) החרגות 'הלוואה': חוב לקוחות/ספקים, מוסד ציבורי, "
           "עסקה בין-לאומית, שטר הון; (4) הלוואה במטבע חוץ — תקנה 4 (שער + 3%) אינה מחושבת כאן; (5) מוסד כספי — תקנה 5.")
    if r["notes"]:
        md += "\n\n" + "; ".join(r["notes"])
    return {"result": r, "markdown": md}


def pc62a_calc(total_income: float = 0.0, service_income: float = 0.0, months: int = 0, employees: float = 0.0,
               attributed_income: float = 0.0, other_income: float = 0.0, activity_income: float = 0.0,
               activity_taxable: float = 0.0, related_payments: float = 0.0, controllers: int = 1,
               profit_share: float = 1.0, prev_accumulated: float | None = None, other_company: bool | None = None,
               has_material_holder: bool | None = None, year: int | None = None,
               already_attributed_a: float = 0.0, partnership_share: float | None = None) -> dict:
    """סעיף 62א: (א)(3)+(5) חזקת עובד; (א1) ייחוס מפעילות עתירת יגיעה אישית."""
    res: dict = {"missing_facts": []}
    # (א)(3): 70% מההכנסה, 22 חודשים מתוך 36; (א)(5): 4 מועסקים ומעלה — פסקה (3) לא חלה
    if total_income > 0:
        ratio = service_income / total_income
        ok70, ok22, small = ratio >= 0.70, months >= 22, employees < 4
        res["presumption"] = {"ratio": ratio, "ge_70": ok70, "months": months, "ge_22_months": ok22,
                              "employees": employees, "under_4_employees": small,
                              "applies": ok70 and ok22 and small}
        if res["presumption"]["applies"]:
            res["presumption"]["note"] = "62א(א)(3): יראו כעובד מיום תחילת השירות; ההכנסה תיוחס כיגיעה אישית לפי 2(2) (62א(א)(2))"
        if attributed_income > 0 and res["presumption"]["applies"]:
            res["presumption"]["attributed_tax"] = _marginal_121(other_income, attributed_income, year)
        res["missing_facts"].append("סך ההכנסה בבסיס המבחן צריך להיות ללא 'הכנסות מיוחדות'/'רווחים מיוחדים' (דיבידנד, רווח הון, שבח); המבחן הוא על סך ההכנסה **או** ההכנסה החייבת — כאן נבדקה ההכנסה בלבד")
        res["missing_facts"].append("השירות לאדם אחד או לקרובו (88) — לא לפי לקוחות נפרדים; ספירת מועסקים: עד 4 שעות ביום = חצי; יחסי לחלק שנה; אדם וקרובו = אחד (62א(א)(5))")
    # (א1)
    if activity_income > 0:
        pe = activity_taxable + related_payments
        prof = pe / activity_income
        small_ok = activity_income < 30_000_000 * controllers   # (א1)(1)(א)
        prof_ok = prof > 0.25                                    # (א1)(1)(ב) "עלה על 25%"
        base = max(0.0, activity_taxable - 0.25 * (activity_income - related_payments))   # (א1)(1)
        base = max(0.0, base - already_attributed_a)   # (א1)(2)(א): חלק שיוחס לפי (א) מופחת — מניעת כפל
        a1 = {"profitability": prof, "income_below_cap": small_ok, "cap": 30_000_000 * controllers,
              "profitability_gt_25": prof_ok, "attribution_before_share": base, "attributed": base * profit_share if small_ok and prof_ok else 0.0}
        exempt = None
        if has_material_holder:
            if prev_accumulated is not None and other_company is not None:
                exempt = (not other_company) and prev_accumulated <= 750_000   # (א1)(2)(ג)(1)-(2)
            else:
                res["missing_facts"].append("פטור (א1)(2)(ג): נדרשים --prev-accumulated (רווחים נצברים 77(א) בתום השנה הקודמת) ו---other-company (בעל שליטה בחברה אחרת)")
        elif has_material_holder is None:
            res["missing_facts"].append("האם יש 'מחזיק מהותי' (30%+ יחיד תושב) — תנאי לפטור (א1)(2)(ג)")
        a1["exempt_2c"] = exempt
        if partnership_share is not None and partnership_share < 0.10:
            a1["attributed"] = 0.0   # (א1)(2)(ב)(2): חלק שותפות < 10% — (א1)(1) לא חל, חל (א2)
            a1["partnership_lt_10"] = True
            res["missing_facts"].append("חלק החברה בשותפות < 10% — (א1)(1) אינו חל; יש לבחון 55% לפי 62א(א2)")
        if exempt:
            a1["attributed"] = 0.0
        if a1["attributed"] > 0:
            a1["tax"] = _marginal_121(other_income, a1["attributed"], year)
        res["a1"] = a1
        res["missing_facts"].append("חלק החברה בהכנסות שותפות (א1)(2)(ב) ו'בעל מניות פעיל' (30%+ או יגיעה אישית/ניהול) — לבדוק; חלק שיוחס לפי (א) מופחת (א1)(2)(א)")
    return res


def cmd_pc62a(a) -> dict:
    r = pc62a_calc(a.total_income, a.service_income, a.months, a.employees, a.attributed_income, a.other_income,
                   a.activity_income, a.activity_taxable, a.related_payments, a.controllers, a.profit_share,
                   a.prev_accumulated, a.other_company, a.material_holder, a.year,
                   getattr(a, 'already_attributed_a', 0.0), getattr(a, 'partnership_share', None))
    rows = []
    p = r.get("presumption")
    if p:
        rows += [("שיעור הכנסה משירות לאדם אחד (נדרש ≥70%)", f"{pct(p['ratio'])} — {'✓' if p['ge_70'] else '✗'}"),
                 ("חודשי שירות מתוך 36 (נדרש ≥22)", f"{p['months']} — {'✓' if p['ge_22_months'] else '✗'}"),
                 ("מועסקים (פסקה (3) לא חלה ב-4+)", f"{p['employees']:g} — {'✓' if p['under_4_employees'] else '✗'}"),
                 ("**חזקת עובד 62א(א)(3)**", "**חלה**" if p["applies"] else "**אינה חלה**")]
        if "attributed_tax" in p:
            rows.append(("מס על ההכנסה המיוחסת (121, בלי נקודות זיכוי)", ils(p["attributed_tax"])))
    q = r.get("a1")
    if q:
        rows += [("שיעור רווחיות (א1) = (חייבת + תשלומים לקשורה) ÷ הכנסה", f"{pct(q['profitability'])} — {'>25% ✓' if q['profitability_gt_25'] else '✗'}"),
                 (f"הכנסה מהפעילות מתחת לתקרה {ils(q['cap'])}", "✓" if q["income_below_cap"] else "✗"),
                 ("ייחוס לפני חלק בעל המניות", ils(q["attribution_before_share"])),
                 ("**הכנסה מיוחסת לבעל המניות הפעיל**", f"**{ils(q['attributed'])}**")]
        if q["exempt_2c"] is not None:
            rows.append(("פטור (א1)(2)(ג)", "חל" if q["exempt_2c"] else "אינו חל"))
        if "tax" in q:
            rows.append(("מס על ההכנסה המיוחסת", ils(q["tax"])))
    md = table(rows, "ייחוס הכנסה מחברת מעטים — סעיף 62א")
    md += "\n\n**עובדות לבירור:**\n" + "\n".join(f"- {m}" for m in r["missing_facts"]) if r["missing_facts"] else ""
    md += "\n\n_`lookup.py ordinance 62א`. תחולת תיקון תשפ\"ה־3 על (א1) — הוראות המעבר אינן בספרייה (יש לאמת)._"
    return {"result": r, "markdown": md}


# ── ישויות שקופות: מכירת מניה — התאמת תמורה/מחיר מקורי (64(ג)(5), 64א(א)(7), 64א1(ב)(8)) ──

def transparent_sale_calc(regime: str, proceeds: float, cost: float, undistributed: float | None = None,
                          share_fraction: float | None = None, net_attributed: float | None = None,
                          unoffset_losses: float = 0.0, owner_died: bool = False,
                          index_ratio: float | None = None, buyer_cost: float | None = None) -> dict:
    """התאמות במכירת מניה בחברת בית (64(ג)(5)), חברה משפחתית (64א(א)(7)) וחברה שקופה (64א1(ב)(8)).
    מחשב רק את ההתאמות; שיעור המס — `securities-sale` עם התמורה והמחיר המותאמים."""
    law = {"house": "64(ג)(5)", "family": "64א(א)(7)", "transparent": "64א1(ב)(8)"}[regime]
    missing: list[str] = []
    notes: list[str] = []
    if undistributed is None:
        missing.append("הרווחים שהצטברו בשנות ההטבה ולא חולקו (--undistributed) — לא נכללו; נדרש חישוב לפי הגדרת 'רווחים' בסעיף")
    if share_fraction is None:
        missing.append("חלק המניה הנמכרת בזכויות לרווחי החברה ÷ כלל הזכויות (--share-fraction, 0–1) — לא נכלל")
    und = max(0.0, undistributed or 0.0)
    frac = share_fraction or 0.0
    # 64(ג)(5)(א) / 64א(א)(7)(א) / 64א1(ב)(8)(א): הפחתה מהתמורה (מוכר) ומהמחיר המקורי (רוכש) = רווחים שלא חולקו × יחס הזכויות
    reduction = und * frac
    adj_proceeds, adj_cost = proceeds - reduction, cost
    losses_attr = 0.0
    if net_attributed is None:
        missing.append("הכנסה חייבת מנוכי הפסדים שיוחסה למוכר בשנות ההטבה (--net-attributed; שלילי = הפסד נטו) — לא נכללה")
    elif net_attributed < 0:
        losses_attr = -net_attributed        # "הפסדים" — רק סכום שלילי
    if regime in ("house", "family"):
        if regime == "family":
            if owner_died:
                losses_attr = 0.0
                notes.append("64א(א)(7)(ג)(1): הנישום שההפסדים יוחסו לו נפטר לפני המכירה — ההפסדים אינם מתווספים לתמורה")
            notes.append("64א(א)(7)(ג)(1): נספרים רק הפסדים שיוחסו מ-2014 ואילך — --net-attributed צריך להיות מחושב לשנים אלה בלבד")
        adj_proceeds += losses_attr                                   # הפסדים מתווספים לתמורה
    else:
        used = min(losses_attr, cost)                                 # 64א1(ב)(8)(ג): עד גובה המחיר המקורי המתואם
        adj_cost = cost - used
        if losses_attr > cost:
            notes.append("64א1(ב)(8)(ג): ההפסדים עולים על המחיר המקורי — ההפחתה הוגבלה למחיר המקורי; יש לאמת אם 'מחיר מקורי מתואם' כולל התאמת מדד")
        losses_attr = used
    gain = adj_proceeds - adj_cost
    infl = real = None
    if gain > 0:
        ratio = index_ratio if index_ratio is not None else 1.0
        infl = min(gain, max(0.0, adj_cost * (max(1.0, ratio) - 1.0)))   # 88 "סכום אינפלציוני"
        real = gain - infl
        if index_ratio is None:
            missing.append("יחס המדד (--index-ratio) — הונח 1.0 (אין סכום אינפלציוני)")
    offset = None
    if regime in ("house", "family") and losses_attr > 0 and unoffset_losses > 0 and real is not None:
        # 64(ג)(5)(ג)(2) / 64א(א)(7)(ג)(2): הפסד שנוסף לתמורה, הניתן לקיזוז לפי 28/92 וטרם קוזז
        offset = min(unoffset_losses, losses_attr, real)
    res = {"regime": regime, "law": law, "reduction": reduction, "adjusted_proceeds": adj_proceeds,
           "adjusted_cost": adj_cost, "losses_used": losses_attr, "gain": gain, "inflationary": infl,
           "real_gain": real, "offsettable_loss": offset, "buyer_cost_reduction": reduction,
           "buyer_cost_after": (buyer_cost - reduction) if buyer_cost is not None else None,
           "section_94b_applies": False, "notes": notes, "missing_facts": missing}
    if adj_proceeds < 0:
        res["notes"].append("התמורה המותאמת שלילית — לבדוק את חישוב הרווחים שלא חולקו")
    return res


def cmd_transparent_sale(a) -> dict:
    r = transparent_sale_calc(a.regime, a.proceeds, a.cost, a.undistributed, a.share_fraction, a.net_attributed,
                              a.unoffset_losses, a.owner_died, a.index_ratio, a.buyer_cost)
    names = {"house": "חברת בית", "family": "חברה משפחתית", "transparent": "חברה שקופה"}
    rows = [("מסלול", f"{names[a.regime]} — {r['law']}"),
            ("הפחתה (רווחים שלא חולקו × יחס זכויות)", ils(r["reduction"])),
            ("תמורה מותאמת", ils(r["adjusted_proceeds"])),
            ("מחיר מקורי מותאם", ils(r["adjusted_cost"])),
            ("הפסדים שהותאמו" + (" (נוספו לתמורה)" if a.regime != "transparent" else " (הופחתו מהמחיר המקורי)"), ils(r["losses_used"])),
            ("**ריווח הון (לפני סכום אינפלציוני)**", f"**{ils(r['gain'])}**")]
    if r["real_gain"] is not None:
        rows += [("סכום אינפלציוני (88)", ils(r["inflationary"])), ("ריווח הון ריאלי", ils(r["real_gain"]))]
    if r["offsettable_loss"] is not None:
        rows.append(("הפסד שניתן לקזז מהרווח הריאלי (28/92)", ils(r["offsettable_loss"])))
    rows.append(("הפחתה מהמחיר המקורי של הרוכש", ils(r["buyer_cost_reduction"])))
    if r["buyer_cost_after"] is not None:
        rows.append(("מחיר מקורי של הרוכש לאחר הפחתה", ils(r["buyer_cost_after"])))
    rows.append(("סעיף 94ב", "אינו חל בשל שנות ההטבה"))
    md = table(rows, "מכירת מניה בישות שקופה — התאמת תמורה ומחיר מקורי")
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות לבירור:**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += ("\n\n_שיעור המס על הרווח הריאלי: `securities-sale` עם התמורה והמחיר המותאמים. `lookup.py ordinance 64` / `64א` / `64א1`. "
           "64א חלה רק על חברה משפחתית שבקשתה הוגשה לפני כניסת תקנות 64א1 לתוקף — יש לאמת את מעמד החברה._")
    return {"result": r, "markdown": md}

# ── נאמנויות: הכנסת הנאמן 75ו, נאמנות תושבי ישראל 75ז, סיום 75ח (D12-F05) ──
TRUST_REVOCABLE_CLAUSES = {   # 75ג, הגדרה "נאמנות הדירה" — אחת די
    1: "אפשרות ביטול/החזרה ליוצר, לבן זוגו, לעיזבונו או לחבר-בני-אדם מוחזק",
    2: "היוצר או בן זוגו נהנה, או יכול להיות נהנה",
    3: "נהנה הוא ילד של היוצר שטרם מלאו לו 18 והיוצר/בן זוגו בחיים",
    4: "נהנה הוא חבר-בני-אדם ש-10%+ מאמצעי השליטה בו בידי היוצר/בן זוגו/ילד קטין (חבר-בני-אדם מוחזק)",
    5: "הנאמן או מגן הנאמנות הוא היוצר או חבר-בני-אדם מוחזק",
    6: "הנאמן או המגן הוא קרוב של היוצר (ללא הצדקה מיוחדת שהוכחה למנהל)",
    7: "ליוצר או לקרובו יכולת לכוון את הנאמן, לתת הוראות, אישורו נדרש או יכולת לבטל/להחליף נאמן",
    8: "זהות נהנה (או בעל מניות בנהנה תאגיד) אינה ידועה — ללא הוכחה לפקיד השומה",
    9: "נהנים הוחלפו או נוספו בלי הוראה במסמכי הנאמנות",
}
TRUST_CESSATION = {
    "foreign-beneficiary": ("75ח(ב)", "הנאמנות הפכה לנאמנות נהנה תושב חוץ: לעניין חלק ה' נכסי הנאמן נחשבים כנמכרו ביום הסיום לתושב חוץ (מכירה רעיונית)"),
    "foreign-creator": ("75ח(ג)", "הנאמנות הפכה לנאמנות יוצר תושב חוץ: חל סעיף 100א ביום הסיום, בשינויים המחויבים"),
    "creator-died-foreign-beneficiaries": ("75ח(ד)", "אחרון היוצרים שהיה תושב ישראל נפטר וכל הנהנים תושבי חוץ: חל סעיף 75יב"),
}


def _parse_clauses(v):
    """None=לא נמסר; '' / 'none'/'0' = אין; '1,5' = רשימה. מחזיר list[int] או None."""
    if v is None:
        return None
    v = str(v).strip().lower()
    if v in ("", "none", "0", "-"):
        return []
    out = []
    for t in v.split(","):
        t = t.strip()
        if not t.isdigit() or not 1 <= int(t) <= 9:
            raise SystemExit(f"--revocable-clauses: ערך לא תקין '{t}' — מספרי פסקאות 1–9 של הגדרת 'נאמנות הדירה' (75ג), או none")
        out.append(int(t))
    return sorted(set(out))


def trust_income_calc(ordinary: float = 0.0, special: list[tuple[float, float]] | None = None, year: int | None = None,
                      revocable_clauses=None, affidavit: bool | None = None,
                      creator_res_creation: bool | None = None, benef_res_creation: bool | None = None,
                      creator_res_year: bool | None = None, benef_res_year: bool | None = None,
                      all_creators_deceased: bool = False, testamentary: bool = False,
                      distributed: float = 0.0, dist_date: date | None = None, report_date: date | None = None,
                      reported_both: bool | None = None, dist_benef_resident: bool | None = None,
                      benef_other: float = 0.0, election_75z8: bool = False, single_creator_resident: bool | None = None,
                      creator_other: float = 0.0, cessation: str | None = None) -> dict:
    special = special or []
    notes, missing = [], []
    yp = year_params(year)
    yr = yp["year"]
    max_rate = yp["brackets"][-1]["rate"]                      # 75ו(ד): השיעור המרבי שבסעיף 121(א)
    spec_total = sum(a for a, _ in special)
    total = ordinary + spec_total
    res = {"year": yr, "ordinary": ordinary, "special": special, "total_income": total, "max_rate": max_rate,
           "notes": notes, "missing_facts": missing}

    # 75ג "נאמנות הדירה" / "בלתי הדירה"
    if revocable_clauses is None:
        revocable = None
        missing.append("אילו מ-9 החלופות בהגדרת 'נאמנות הדירה' (75ג) מתקיימות (--revocable-clauses 1,5 או none) ומה נמסר בתצהיר")
    elif revocable_clauses:
        revocable = True
    elif affidavit is False:
        revocable = True                                       # 75ג(10): אי-מסירת תצהיר = הדירה
        notes.append("לא נמסר תצהיר מאושר — נאמנות הדירה מכוח פסקה (10) להגדרה (75ג)")
    elif affidavit is None:
        revocable = None
        missing.append("האם נמסר לפקיד השומה תצהיר מאושר של היוצר והנאמן, בטופס ובמועד שקבע המנהל (75ג, 'נאמנות בלתי הדירה' ופסקה (10)) — בלעדיו הנאמנות הדירה")
    else:
        revocable = False
    res["revocable"] = revocable
    res["revocable_clauses"] = [{"n": n, "text": TRUST_REVOCABLE_CLAUSES[n]} for n in (revocable_clauses or [])]

    # 75ז(א): נאמנות תושבי ישראל
    resident = None
    if testamentary:
        resident = False
        notes.append("75ז(א)(3): נאמנות לפי צוואה (75יב) אינה נאמנות תושבי ישראל")
    elif all_creators_deceased:
        if benef_res_year is None:
            missing.append("האם בשנת המס יש נהנה תושב ישראל (נאמנות שכל יוצריה נפטרו) — 75ז(א)(1)")
        else:
            resident = bool(benef_res_year)
    else:
        need = [("תושבות היוצר במועד היצירה", creator_res_creation), ("תושבות נהנה במועד היצירה", benef_res_creation)]
        yr_res = None if (creator_res_year is None and benef_res_year is None) else bool(creator_res_year or benef_res_year)
        need.append(("האם בשנת המס יוצר או נהנה אחד לפחות תושב ישראל", yr_res))
        for label, val in need:
            if val is None:
                missing.append(f"{label} — 75ז(א)(1)")
        if all(v is not None for _, v in need):
            resident = bool(creator_res_creation and benef_res_creation and yr_res)
            if not resident:
                notes.append("75ז(א)(1) לא מתקיים. ייתכן שחל 75ז(א)(2) (סל שיורי: נאמנות שאינה תושבי חוץ/נהנה תושב חוץ/קרובים) — "
                             "מותנה בסיווג לפי 75ט, 75י, 75ח1 (מחוץ להיקף מחשבון זה; ראו F01-map)")
    res["resident_trust"] = resident

    # 75ח: סיום
    if cessation:
        sec, txt = TRUST_CESSATION[cessation]
        res["cessation"] = {"section": sec, "consequence": txt}
        missing.append("שווי נכסי הנאמן ביום הסיום, מחיר מקורי ותאריכי רכישה — לחישוב רווח ההון/מס יציאה (לא מחושב כאן; 75ח(ב),(ג) מפנים לחלק ה' ו-100א)")

    if resident is not True:
        res["mode"] = "no-calc"
        if resident is False and not cessation:
            notes.append("הכנסת הנאמן אינה מחושבת כאן: הייחוס והמיסוי נקבעים לפי 75ט/75י/75ח1/75יב")
        return res

    # 75ז(ח): בחירת יוצר כבר שומה
    if election_75z8:
        if revocable is False:
            raise SystemExit("75ז(ח) חל רק על נאמנות הדירה — הנתונים מציינים נאמנות בלתי הדירה")
        if single_creator_resident is not True:
            missing.append("האם יש יוצר אחד בלבד (יוצר ובן זוגו תושב ישראל = אחד) והוא תושב ישראל; והוגשה בקשה עם הדוח לשנת היצירה — 75ז(ח)")
        tax = _trust_attr_tax(creator_other, ordinary, special, yr)
        res.update(mode="creator-assessee-75z8", creator_tax=tax, total_tax=tax)
        notes.append("75ז(ח): בר השומה והחיוב הוא היוצר (לא הנאמן); אין מדרגות מרביות 75ו(ד). הבחירה מחייבת לשנים הבאות. חוב מס סופי נגבה גם מנכסי הנאמן")
        return res

    # הכנסה שחולקה — 75ז(ז)
    dist_info = None
    attributed = 0.0
    if distributed > 0:
        d = {"distributed": distributed, "conditions": {}}
        if revocable is not False:
            d["eligible"] = False if revocable else None
            d["why"] = "75ז(ז) חל רק על נאמנות בלתי הדירה" + ("" if revocable else " — סיווג לא ידוע")
        else:
            conds = {}
            if dist_date is None:
                missing.append("מועד החלוקה — 75ז(ז)(1)")
                conds["1_timing"] = None
            else:
                six = date(yr + 1, 6, 30)                       # "תום שישה חודשים מסוף שנת המס"
                deadline = min(six, report_date) if report_date else six
                d["deadline"] = deadline.isoformat()
                conds["1_timing"] = dist_date <= deadline
                if dist_date == deadline:
                    notes.append("החלוקה ביום האחרון — בנוסח 'לפני תום' (75ז(ז)(1)); יש לאמת אם יום זה נכלל")
                if report_date is None:
                    notes.append("לא הוזן מועד הגשת הדוח — המועד האחרון חושב לפי 6 חודשים מסוף השנה (30.6); אם הדוח הוגש מוקדם יותר, המועד מוקדם")
            if reported_both is None:
                missing.append("האם הנאמן דיווח (131) על ההכנסה כמחולקת, הנהנה כלל אותה בדוחו, והוגשה הודעה על הבחירה — 75ז(ז)(2)–(4)")
            conds["2_4_reporting"] = reported_both
            if dist_benef_resident is None:
                missing.append("האם הנהנה שקיבל תושב ישראל — 75ז(ז) (חלוקה 'לנהנה תושב ישראל')")
            conds["benef_resident"] = dist_benef_resident
            d["conditions"] = conds
            vals = list(conds.values())
            ok_all = False if any(v is False for v in vals) else (None if any(v is None for v in vals) else True)
            d["eligible"] = ok_all
            if ok_all:
                attributed = min(distributed, total)
                if distributed > total:
                    notes.append("הסכום שחולק עולה על הכנסת הנאמן — רק עד גובה ההכנסה מיוחס לנהנה לפי 75ז(ז); היתרה אינה בהיקף מחשבון זה")
                missing.append("האם כתב הנאמנות ייעד את ההכנסה שחולקה לנהנה ממקור מסוים — אחרת הייחוס יחסי לכל מקור (75ז(ז)(5))")
        dist_info = d
    res["distribution"] = dist_info

    # 75ז(ז)(5): ייחוס יחסי לכל מקור הכנסה
    frac = attributed / total if total > 0 else 0.0
    b_ord, b_spec = ordinary * frac, [(a * frac, r) for a, r in special]
    t_ord, t_spec = ordinary - b_ord, [(a - a * frac, r) for a, r in special]
    trustee_tax = t_ord * max_rate + sum(a * r for a, r in t_spec)          # 75ו(ד),(ה)
    res["trustee_tax"] = trustee_tax
    res["trustee_ordinary"], res["trustee_special"] = t_ord, t_spec
    res["trustee_rate_note"] = f"75ו(ד): {pct(max_rate)} (השיעור המרבי שבסעיף 121(א)); 75ו(ה): שיעור מיוחד להכנסה מסוגה ליחיד"
    benef_tax = 0.0
    if attributed > 0:
        benef_tax = _trust_attr_tax(benef_other, b_ord, b_spec, yr)
        res["beneficiary_attributed"] = attributed
        res["beneficiary_tax"] = benef_tax
    res["total_tax"] = trustee_tax + benef_tax
    res["mode"] = "trustee-75o"
    notes.append("75ז(ב): בנאמנות תושבי ישראל ההכנסה מיוחסת ליוצר, אך בר השומה והחיוב הוא הנאמן (75ו(ג)) במס מרבי 75ו(ד) — "
                 "ללא נקודות זיכוי (75ו(ו)), ללא קיזוז הפסדי היוצר/הנהנה (75ו(ט))")
    notes.append("מס יסף (121ב) על הנאמן — לא נכלל; יש לאמת אם חל על הכנסת הנאמן (75ו(ד) מפנה ל-121 בלבד)")
    return res


def _trust_attr_tax(other: float, ordinary: float, special: list[tuple[float, float]], year: int | None) -> float:
    """מס על הכנסה מיוחסת ליחיד: רגילה (שאינה יגיעה אישית) 121(א) בערימה מעל הכנסה אחרת + מס יסף; מיוחדת — בשיעורה."""
    yp = year_params(year)
    tax = 0.0
    sp_total = sum(a for a, _ in special)
    if ordinary > 0:
        tax += nonlabor_tax_fn(other, ordinary, yp["brackets"])
    if ordinary > 0 or sp_total > 0:   # 121ב(א): ההכנסה החייבת כוללת גם הכנסה בשיעור מיוחד (הגדרה בסעיף 1)
        tax += (income_tax_calc(other + ordinary + sp_total, 0.0, 0.0, year)["surtax"]["total"]
                - income_tax_calc(other, 0.0, 0.0, year)["surtax"]["total"])
    return tax + sum(a * r for a, r in special)


def cmd_trust_income(a) -> dict:
    sp = []
    for t in a.special or []:
        try:
            amt, rate = t.split(":")
            amt, rate = float(amt), float(rate)
            if not (math.isfinite(amt) and math.isfinite(rate)) or amt < 0 or not 0 <= rate < 1:
                raise ValueError
        except ValueError:
            raise SystemExit(f"--special: צורה סכום:שיעור (שיעור כשבר 0–1), קיבלתי '{t}'")
        sp.append((amt, rate))
    r = trust_income_calc(a.ordinary_income, sp, a.year, _parse_clauses(a.revocable_clauses), a.affidavit,
                          a.creator_resident_creation, a.beneficiary_resident_creation, a.creator_resident_year,
                          a.beneficiary_resident_year, a.all_creators_deceased, a.testamentary, a.distributed,
                          a.distribution_date, a.report_date, a.reported_both, a.distribution_beneficiary_resident,
                          a.beneficiary_other_income, a.election_75z8, a.single_creator_resident,
                          a.creator_other_income, a.cessation)
    yn = {True: "כן", False: "לא", None: "לא ידוע"}
    rows = [("סיווג: נאמנות הדירה (75ג)", yn[r["revocable"]]),
            ("נאמנות תושבי ישראל (75ז(א))", yn[r["resident_trust"]])]
    if r.get("cessation"):
        rows.append((f"סיום — {r['cessation']['section']}", r["cessation"]["consequence"]))
    if r["mode"] != "no-calc":
        rows += [("הכנסה רגילה", ils(r["ordinary"])), ("הכנסה בשיעור מיוחד (75ו(ה))", ils(sum(x for x, _ in r["special"])))]
    if r["mode"] == "trustee-75o":
        rows += [(f"מס הנאמן (75ו(ד) {pct(r['max_rate'])} + (ה))", ils(r["trustee_tax"]))]
        if r.get("beneficiary_tax") is not None:
            rows += [("הכנסה שיוחסה לנהנה (75ז(ז))", ils(r["beneficiary_attributed"])), ("מס הנהנה", ils(r["beneficiary_tax"]))]
        rows.append(("**סה\"כ מס**", f"**{ils(r['total_tax'])}**"))
    elif r["mode"] == "creator-assessee-75z8":
        rows += [("מס היוצר (75ז(ח))", f"**{ils(r['total_tax'])}**")]
    md = table(rows, f"הכנסת נאמנות — 75ג–75ח (שנת {r['year']})")
    d = r.get("distribution")
    if d:
        md += f"\n\n**חלוקה 75ז(ז):** " + ("מתקיימת" if d.get("eligible") else "אינה מתקיימת" if d.get("eligible") is False else "לא ניתן לקבוע") + \
              (f" — מועד אחרון {d['deadline']}" if d.get("deadline") else "") + (f" — {d['why']}" if d.get("why") else "")
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות לבירור:**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += "\n\n_`lookup.py ordinance 75ג|75ו|75ז|75ח`. נאמנויות 75ט–75יח (תושבי חוץ, נהנה תושב חוץ/ישראל, קרובים, צוואה) — לא מחושבות כאן._"
    return {"result": r, "markdown": md}



# ── תושבות (סעיף 1) ועולים / תושבים חוזרים (14, 97(ב), 350א לב"ל) — D13-F05 ───────────
def residency_days_calc(days_year: int, days_prev1: int | None = None, days_prev2: int | None = None,
                        abroad_year: int | None = None, abroad_next: int | None = None,
                        center_abroad_two_after: bool | None = None) -> dict:
    """חזקות הימים בהגדרת "תושב ישראל" (סעיף 1, (א)(2)) + תנאי "תושב חוץ" (סעיף 1). ימים — "לרבות חלק מיום"."""
    missing, notes = [], []
    pres_a = days_year >= 183                                    # 1 "תושב ישראל" (א)(2)(א)
    pres_b: bool | None
    total3 = None
    if days_year < 30:                                           # (א)(2)(ב): 30 ימים או יותר בשנת המס
        pres_b = False
    elif days_prev1 is None or days_prev2 is None:
        pres_b = None
        missing.append("ימי שהייה בישראל בשנה שקדמה ובשנתיים שקדמו (לבדיקת 425 ימים — סעיף 1 \"תושב ישראל\" (א)(2)(ב))")
    else:
        total3 = days_year + days_prev1 + days_prev2            # (א)(2)(ב): שנת המס + שנתיים שקדמו
        pres_b = total3 >= 425
    if pres_a or pres_b:
        presumed = True
    elif pres_b is None:
        presumed = None
    else:
        presumed = False
    if presumed is False:
        notes.append("אין חזקה לתושבות — אך הדבר אינו קובע שהיחיד תושב חוץ: מרכז החיים נבחן במכלול קשרים (1 (א)(1)); החזקה ניתנת לסתירה גם בידי פקיד השומה (1 (א)(3))")
        missing.append("מרכז חיים: בית קבע, מגורי בן/בת זוג וילדים, מקום עיסוק, אינטרסים כלכליים פעילים ומהותיים, פעילות בארגונים (1 (א)(1)(א)-(ה))")
    elif presumed:
        notes.append("קיימת חזקה שמרכז החיים בישראל — ניתנת לסתירה בידי היחיד (ובידי פקיד השומה) לפי 1 (א)(3); סתירה דורשת עובדות על מרכז החיים")
        missing.append("אם היחיד מבקש לסתור: עובדות מרכז החיים (בית קבע, משפחה, עיסוק, אינטרסים כלכליים, ארגונים) — 1 (א)(1)")
    fixed_abroad = None                                          # 1 "תושב חוץ" (א)-(ב)
    if abroad_year is not None or abroad_next is not None:
        if abroad_year is None or abroad_next is None:
            missing.append("ימים מחוץ לישראל בשנת המס ובשנה שאחריה — שניהם נדרשים לתנאי 1 \"תושב חוץ\" (א)")
        else:
            cond_a = abroad_year >= 183 and abroad_next >= 183  # "בכל שנה, בשנת המס ובשנת המס שלאחריה"
            if not cond_a:
                fixed_abroad = False
            elif center_abroad_two_after is None:
                missing.append("מרכז החיים בשתי שנות המס שלאחר מכן — לא בישראל? (1 \"תושב חוץ\" (ב))")
            else:
                fixed_abroad = bool(center_abroad_two_after)
    return {"days_year": days_year, "days_3y_total": total3, "presumption_183": pres_a, "presumption_30_425": pres_b,
            "presumed_resident": presumed, "toshav_hutz_conditions_met": fixed_abroad, "notes": notes, "missing_facts": missing}


def cmd_residency_days(a) -> dict:
    for nm in ("days_year", "days_prev1", "days_prev2", "abroad_year", "abroad_next"):
        v = getattr(a, nm)
        if v is not None and v > 366:
            raise SystemExit(f"--{nm.replace('_', '-')}: לא יותר מ-366 ימים בשנה")
    r = residency_days_calc(int(a.days_year), None if a.days_prev1 is None else int(a.days_prev1),
                            None if a.days_prev2 is None else int(a.days_prev2),
                            None if a.abroad_year is None else int(a.abroad_year),
                            None if a.abroad_next is None else int(a.abroad_next), a.center_abroad_two_after)
    yn = {True: "כן", False: "לא", None: "לא ניתן לקבוע — חסרות עובדות"}
    rows = [("חזקה (א)(2)(א): 183 ימים בשנת המס", "כן" if r["presumption_183"] else "לא"),
            ("חזקה (א)(2)(ב): 30 ימים ו-425 ב-3 שנים" + (f" (סה\"כ {r['days_3y_total']})" if r["days_3y_total"] is not None else ""),
             yn[r["presumption_30_425"]]),
            ("**קיימת חזקת תושבות**", f"**{yn[r['presumed_resident']]}**")]
    if r["toshav_hutz_conditions_met"] is not None or a.abroad_year is not None:
        rows.append(("תנאי \"תושב חוץ\" (שהייה בחו\"ל 183+ בשתי שנים + מרכז חיים)", yn[r["toshav_hutz_conditions_met"]]))
    if a.days_year is not None and a.abroad_year is not None and int(a.days_year) + int(a.abroad_year) > 366:
        r["notes"].append(f"⚠ סתירה בנתונים: {int(a.days_year)} ימים בישראל + {int(a.abroad_year)} ימים בחו\"ל בשנה אחת עולה על 366 — יש לבדוק את הקלט")
    if r["presumed_resident"] and r["toshav_hutz_conditions_met"]:
        r["notes"].append("⚠ הנתונים מקיימים גם חזקת תושבות וגם תנאי תושב חוץ — אינם יכולים להתקיים יחד בשנה אחת; יש לבדוק את הקלט")
    md = table(rows, "תושבות יחיד — חזקות ימים (סעיף 1 לפקודה)")
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות לבירור:**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += "\n\n_`lookup.py ordinance 1`. תושבות לצורכי ביטוח לאומי — אינה מוגדרת בנוסח שבספרייה (יש לאמת). אמנת מס — tie-breaker נפרד._"
    return {"result": r, "markdown": md}


def olim_calc(status: str, arrival: date, years_abroad: float | None = None, resident_2007_2009: bool | None = None,
              adaptation_notice: date | None = None, certificate: date | None = None, country_in_schedule: bool | None = None,
              purchase: date | None = None, sale: date | None = None, real_gain: float | None = None,
              significant: bool = False, gift_exempt: bool | None = None, israel_linked: bool | None = None) -> dict:
    """עולה / תושב חוזר: תקופות פטור (14(א), 14(ג)), שנת הסתגלות (14(ב)), רווח הון 97(ב)(1)-(3), פטור ב"ל 350א.
    תחילת התקופה = יום ההגעה (14(ב)(2)(א): שנת ההסתגלות נספרת בתקופה); "תום" התקופה = יום לפני יום השנה ה-N (הנחה, מסומנת)."""
    missing, notes = [], []
    category = status
    income_years = 10
    if status == "returning":
        if years_abroad is None:
            missing.append("שנים רצופות כתושב חוץ לפני החזרה (14(א) \"תושב חוזר ותיק\": 10; 14(ג) \"תושב חוזר\": 6)")
            category = "unknown"
        else:
            need_vet = 5 if resident_2007_2009 else 10         # 14(א) "תושב חוזר ותיק" — 5 לגבי מי שהיה לתושב בשנות המס 2007–2009
            if resident_2007_2009 is None:
                missing.append("האם היה לתושב ישראל בשנות המס 2007–2009 (14(א): 5 שנים רצופות במקום 10)")
            if resident_2007_2009 is None and 5 <= years_abroad < 10:
                category = "unknown"   # התוצאה תלויה בעובדה שאינה ידועה: תושב חוזר ותיק / תושב חוזר / אינו תושב חוזר
                notes.append("התוצאה תלויה בשאלה אם היה לתושב ישראל בשנות המס 2007–2009: "
                             "כן — תושב חוזר ותיק (14(א), פטור 10 שנים); לא — " + ("תושב חוזר (14(ג), פטור 5 שנים)" if years_abroad >= 6 else "אינו תושב חוזר, אין פטור"))
            elif years_abroad >= need_vet:
                category = "veteran-returning"
            elif years_abroad >= 6:
                category, income_years = "returning", 5
            else:
                category = "none"
    if category == "none":
        notes.append("פחות מ-6 שנים רצופות כתושב חוץ — אינו תושב חוזר לפי 14(ג) ואינו תושב חוזר ותיק לפי 14(א); אין פטור לפי סעיף 14")
    result: dict = {"category": category, "arrival": arrival.isoformat()}
    if category in ("oleh", "veteran-returning", "returning"):
        period_end = _add_years(arrival, income_years) - timedelta(days=1)
        result.update({"income_exempt_years": income_years, "income_exempt_through": period_end.isoformat()})
        notes.append(f"פטור {income_years} שנים על הכנסות מחוץ לישראל מהמועד שהיה לתושב ({'14(א)' if income_years == 10 else '14(ג) — רק הכנסות שאינן מעסק, מנכסים שנרכשו בחו\"ל כתושב חוץ'}); "
                     "הפטור בבחירה — ניתן לבקש אחרת")
    # שנת הסתגלות 14(ב)
    if category in ("oleh", "veteran-returning"):
        deadline = arrival + timedelta(days=90)
        ad_end = _add_years(arrival, 1) - timedelta(days=1)
        result.update({"adaptation_notice_deadline": deadline.isoformat(), "adaptation_year_through": ad_end.isoformat()})
        if adaptation_notice is None:
            missing.append(f"האם נמסרה הודעה על בחירה בשנת הסתגלות (14(ב)(1)) — מועד אחרון {deadline.isoformat()} (90 ימים מיום ההגעה)")
        else:
            ok = adaptation_notice <= deadline
            result["adaptation_notice_in_time"] = ok
            notes.append(("הודעה על שנת הסתגלות הוגשה במועד" if ok else "**הודעה על שנת הסתגלות הוגשה באיחור — התנאי ב-14(ב)(1) לא התקיים**")
                         + f" (הוגשה {adaptation_notice.isoformat()}; מועד אחרון {deadline.isoformat()})")
        notes.append("שנת הסתגלות (אם נבחרה) אינה נחשבת ל\"תושב\" אך נספרת בתקופת הפטור ובתקופות 14(ב)(2)(א)-(ד),(ו)")
    elif category == "returning":
        notes.append("שנת הסתגלות 14(ב) חלה על עולה ותושב חוזר ותיק בלבד — לא על תושב חוזר לפי 14(ג)")
    if arrival.year >= 2026 and category in ("oleh", "veteran-returning"):
        notes.append("⚠ מי שהיה לתושב 'החל משנת 2026': בהערות העורך — פטורי הדיווח 134ב, 135(1)(ב), 75טז1(א1) נמחקו; הפטור ממס לפי 14(א) נשאר. הוראת התחולה אינה בספרייה — יש לאמת ברשומות")
    # רווח הון 97(ב)
    if sale is not None:
        gain_notes: list[str] = []
        if category not in ("oleh", "veteran-returning", "returning"):
            gain_notes.append("אין מעמד של עולה/תושב חוזר — 97(ב) אינו חל")
        elif purchase is None or real_gain is None:
            missing.append("תאריך רכישה ורווח הון ריאלי לחישוב 97(ב)")
        elif not purchase < arrival:
            gain_notes.append("הנכס נרכש במועד ההגעה או אחריו — אינו 'נכס שהיה לו מחוץ לישראל' (97(ב)(1)) / נכס שנרכש בהיותו תושב חוץ (97(ב)(2)); אין חישוב — לבדוק")
        else:
            boundary = _add_years(arrival, 10)
            gain_notes.append("מכירה לפי 97(ב)(1)/(2) — נכס מחוץ לישראל / נרכש בחו\"ל כתושב חוץ" )
            if gift_exempt:
                result["gain_exempt"] = 0.0
                gain_notes.append("נכס שהתקבל במתנה פטורה לפי 97(א)(5) מ-1.1.2007 אינו 'נכס' לעניין 97(ב) — אין פטור")
            else:
                if gift_exempt is None:
                    missing.append("האם הנכס התקבל במתנה פטורה לפי 97(א)(5) (מ-1.1.2007) — מוחרג מ'נכס' ב-97(ב)(1)")
                if category == "returning" and israel_linked is None:
                    missing.append("האם הנכס (או הזכות בחבר בני אדם תושב חוץ) הוא במישרין או בעקיפין זכות בנכס שהיה בישראל — 97(ב)(2)")
                    gain_notes.append("**לא ניתן לקבוע את הפטור** — חסרה עובדת הקישור לישראל (97(ב)(2)); לא חושב מס. אין להסיק פטור")
                elif category == "returning" and israel_linked:
                    gain_notes.append("הנכס הוא זכות בנכס בישראל — 97(ב)(2) אינו חל")
                else:
                    if gift_exempt is None:
                        gain_notes.append("⚠ החישוב מניח שהנכס לא התקבל במתנה פטורה (97(א)(5)); אם התקבל — אין פטור לפי 97(ב)")
                    if category == "returning":
                        gain_notes.append("97(ב)(2): נדרש שהנכס נרכש בהיות המוכר תושב חוץ — לא נבדק כאן מעבר לכך שהרכישה קדמה ליום החזרה; יש לאמת")
                    if real_gain <= 0:
                        gain_notes.append("אין רווח הון ריאלי — אין מס")
                        exempt, taxable = max(0.0, real_gain), 0.0
                    elif sale < boundary:
                        exempt, taxable = real_gain, 0.0
                        gain_notes.append("נמכר בתוך 10 שנים — פטור מלא (97(ב)(1)/(2))")
                    else:
                        ratio = _days(purchase, boundary) / max(1, _days(purchase, sale))
                        exempt, taxable = real_gain * ratio, real_gain * (1 - ratio)
                        result["linear_ratio"] = ratio
                        gain_notes.append("נמכר אחרי 10 שנים — פטור לינארי (97(ב)(3)): הרווח הריאלי × (רכישה→תום 10 שנים) ÷ (רכישה→מכירה); היתרה לפי 91(ב)")
                    rate = IT["passive_income_rates"]["capital_gain_real_significant_shareholder" if significant else "capital_gain_real_regular"]
                    result.update({"gain_exempt": exempt, "gain_taxable": taxable, "gain_rate": rate, "gain_tax": taxable * rate,
                                   "gain_ten_year_boundary": boundary.isoformat()})
                    gain_notes.append("סכום אינפלציוני, מס יסף (121ב), ניכוי מס זר ואמנה — אינם מחושבים כאן; השיעור 91(ב) הוא 'שיעור שלא יעלה על' ומחושב כחלק עליון")
        notes += gain_notes
    # ביטוח לאומי 350א
    if certificate is not None or country_in_schedule is not None:
        if certificate is None:
            missing.append("תאריך מתן אשרת/תעודת עולה (350א(א)) לחישוב חמש השנים")
        else:
            nw_end = _add_years(certificate, 5) - timedelta(days=1)
            if nw_end < date(2026, 1, 1):
                result["ni_350a_window_through"] = None
                notes.append("350א — חמש השנים מאשרת/תעודת העולה הסתיימו לפני 1.1.2026 (תחילת הוראת השעה) — אין פטור")
            else:
                result["ni_350a_window_through"] = min(nw_end, date(2035, 12, 31)).isoformat()
                notes.append("350א — הוראת שעה 1.1.2026–31.12.2035; פטור על הכנסה לפי 2(1)/(2) שבעדה משולמים דמי ביטוח סוציאלי במדינת המוצא; "
                             "לחישוב — חלון חמש שנים מתאריך האשרה/תעודה")
        if country_in_schedule is None:
            missing.append("האם מדינת המוצא מנויה בלוח ט\"ז1 לחוק הביטוח הלאומי (הלוח אינו בספרייה — יש לאמת)")
        elif not country_in_schedule:
            notes.append("מדינת המוצא אינה בלוח ט\"ז1 — אין פטור לפי 350א")
        result["ni_350a_country_in_schedule"] = country_in_schedule
    result["notes"], result["missing_facts"] = notes, missing
    return result


def cmd_olim(a) -> dict:
    arrival = parse_date(a.arrival_date)
    r = olim_calc(a.status, arrival, a.years_abroad, a.resident_2007_2009,
                  None if a.adaptation_notice_date is None else parse_date(a.adaptation_notice_date),
                  None if a.certificate_date is None else parse_date(a.certificate_date), a.country_in_schedule,
                  None if a.purchase_date is None else parse_date(a.purchase_date),
                  None if a.sale_date is None else parse_date(a.sale_date), a.real_gain, a.significant, a.gift_exempt, a.israel_linked)
    names = {"oleh": "עולה (14(א))", "veteran-returning": "תושב חוזר ותיק (14(א))", "returning": "תושב חוזר (14(ג))",
             "none": "אינו תושב חוזר", "unknown": "לא ידוע"}
    rows = [("מעמד", names[r["category"]]), ("יום ההגעה / היות תושב", arrival.isoformat())]
    if "income_exempt_through" in r:
        rows.append((f"פטור הכנסות מחו\"ל — {r['income_exempt_years']} שנים עד וכולל", r["income_exempt_through"]))
    if "adaptation_year_through" in r:
        rows.append(("שנת הסתגלות 14(ב) (אם נבחרה) עד וכולל", r["adaptation_year_through"]))
        rows.append(("מועד אחרון להודעה (90 ימים)", r["adaptation_notice_deadline"]))
    if "gain_tax" in r:
        rows += [("רווח הון ריאלי פטור — 97(ב)", ils(r["gain_exempt"])), ("רווח חייב — 91(ב)", ils(r["gain_taxable"])),
                 (f"**מס ({pct(r['gain_rate'])})**", f"**{ils(r['gain_tax'])}**")]
    if r.get("ni_350a_window_through"):
        rows.append(("חלון 350א לב\"ל עד וכולל (בכפוף ללוח ט\"ז1)", r["ni_350a_window_through"]))
    md = table(rows, "עולים ותושבים חוזרים — 14, 97(ב), 350א")
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות לבירור:**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += ("\n\n_הנחה: 'עשר שנים מהמועד' — עד היום שלפני יום השנה העשירי (לאמת). `lookup.py ordinance 14|97` · `lookup.py ni 350א`. "
           "נקודות זיכוי לעולה — `credit-points --aliyah-date`; מס רכישה לעולה — תקנות מס רכישה 12–12א (לא מחושב כאן)._")
    return {"result": r, "markdown": md}


# ── חברה נשלטת זרה (75ב) וחברת משלח יד זרה (75ב1) ───────────────────────
def _tri_all(vals: list) -> bool | None:
    """True אם כולם True; False אם לפחות אחד False; None אם יש חסר ואין False."""
    if any(v is False for v in vals):
        return False
    return True if all(v is True for v in vals) else None


def cfc_calc(passive_profit: float = 0.0, foreign_tax: float = 0.0, current_loss: float = 0.0, carried_loss: float = 0.0,
             distributed: float = 0.0, share: float | None = None, held_fraction: float = 1.0, rate: float | None = None,
             oleh_10y: bool = False, public_pct: float | None = None, passive_majority: bool | None = None,
             passive_foreign_rate: float | None = None, il_holding: float | None = None, il_with_relatives: float | None = None,
             veto: bool | None = None, control_moment: bool | None = None, controller_holding: float | None = None,
             prior_notional: float | None = None, prior_tax_paid: bool | None = None, index_ratio: float = 1.0,
             actual_dividend: float | None = None, sale_proceeds: float | None = None,
             foreign_tax_on_div: float | None = None, credit_cap_126: float | None = None,
             tax_on_foreign_income: float = 0.0, tax_on_il_income: float = 0.0, notional_tax_paid: float | None = None) -> dict:
    """CFC — 75ב. מחשבון עובדות-חסרות: אינו מנחש; כל נתון חסר מופיע ב-missing_facts."""
    miss, notes = [], []
    # 75ב(א)(1)(א): "פחות מ־30%" הונפקו לציבור
    t_public = None if public_pct is None else public_pct < 0.30
    # 75ב(א)(1)(ב): רוב ההכנסה או רוב הרווחים פסיביים
    t_passive = passive_majority
    # 75ב(א)(1)(ג): שיעור המס הזר "אינו עולה על 15%"
    t_tax = None if passive_foreign_rate is None else passive_foreign_rate <= 0.15
    # 75ב(א)(1)(ד): "למעלה מ־50%"; או "למעלה מ־40%" ויחד עם קרוב תושב חוץ "למעלה מ־50%"; או זכות מניעה
    if il_holding is None:
        t_ctrl = None
    elif veto is True or il_holding > 0.50:
        t_ctrl = True
    elif il_holding > 0.40:
        t_ctrl = True if (il_with_relatives or 0.0) > 0.50 else (False if il_with_relatives is not None and veto is False else None)
    else:
        t_ctrl = False if veto is False else None
    # (ד)(1)(א)/(ב): המועדים שבהם נבדקת השליטה
    t_moment = control_moment
    status = _tri_all([t_public, t_passive, t_tax, t_ctrl, t_moment])
    for name, v in [("75ב(א)(1)(א) שיעור שהונפק לציבור (--public-pct)", t_public),
                    ("75ב(א)(1)(ב) רוב הכנסה/רווחים פסיביים (--passive-majority)", t_passive),
                    ("75ב(א)(1)(ג) שיעור המס הזר האפקטיבי על ההכנסה הפסיבית (--passive-foreign-rate)", t_tax),
                    ("75ב(א)(1)(ד) החזקת תושבי ישראל (--il-holding, --il-with-relatives, --veto)", t_ctrl),
                    ("75ב(א)(1)(ד)(1)(א)-(ב) מועד בדיקת השליטה (--control-moment)", t_moment)]:
        if v is None:
            miss.append(name)
    # 75ב(א)(3): בעל שליטה — תושב ישראל המחזיק ב-10% לפחות
    is_controller = None if controller_holding is None else controller_holding >= 0.10
    if is_controller is None:
        miss.append("75ב(א)(3) שיעור ההחזקה של הנישום באמצעי השליטה (--controller-holding; נדרש 10% לפחות)")
    # 75ב(א)(12): רווחים שלא שולמו = רווחי הכנסה פסיבית, בניכוי מסים והפסדים, שלא שולמו באותה שנה
    base = passive_profit - foreign_tax - current_loss - carried_loss
    undistributed = max(0.0, base - distributed)
    # 75ב(ב)(1)-(2): חלקו היחסי; רכישה במהלך השנה — לפי תקופת ההחזקה היחסית
    notional = tax = None
    if share is None:
        miss.append("75ב(א)(8) שיעור הזכות ברווחים ביום האחרון של שנת המס של החברה (--share)")
    else:
        notional = undistributed * share * held_fraction
        if oleh_10y:
            notional = 0.0
            notes.append("75ב(א)(15): מי שהיה לתושב ישראל לראשונה/תושב חוזר ותיק וטרם חלפו 10 שנים אינו \"תושב ישראל\" — אינו בעל שליטה, ולא נוצר דיבידנד רעיוני.")
        if rate is None:
            miss.append("שיעור המס על הדיבידנד הרעיוני — סעיף 75ב עצמו אינו קובע שיעור (--rate); יש לאמת מקור השיעור לפני חישוב המס")
        else:
            tax = notional * rate
    if status is False or is_controller is False:
        why = "החברה אינה חברה נשלטת זרה (אחד מתנאי 75ב(א)(1) לא מתקיים)" if status is False else \
              "הנישום אינו בעל שליטה — נדרשת החזקה של 10% לפחות (75ב(א)(3))"
        notional = tax = None
        notes.append(f"**אין דיבידנד רעיוני ואין מס לפי 75ב:** {why}.")
    if held_fraction != 1.0:
        notes.append("held-fraction: 75ב(ב)(2) \"לפי תקופת ההחזקה היחסית\" — שיטת חישוב היחס (ימים/חודשים) אינה מפורטת בנוסח; יש לאמת.")
    if status is not True:
        notes.append("הדיבידנד הרעיוני מחושב בהנחה שהחברה היא CFC; החיוב מותנה בקיום כל התנאים ב-75ב(א)(1).")
    # 75ב(ד)(1): דיבידנד בפועל — הפחתת הדיבידנד הרעיוני (מתואם), ובלבד ששולם המס
    div = None
    if actual_dividend is not None:
        if prior_notional is None:
            miss.append("75ב(ד)(1) דיבידנד רעיוני שנתחייב בשנים קודמות (--prior-notional)")
        elif prior_tax_paid is None:
            miss.append("75ב(ד)(1) האם שולם המס בשל הדיבידנד הרעיוני (--prior-tax-paid; קיזוז הפסד/ניכוי הוצאה נחשב כתשלום — 75ב(ד)(2))")
        else:
            idx = prior_notional * index_ratio
            off = min(actual_dividend, idx) if prior_tax_paid else 0.0
            div = {"indexed_notional": idx, "offset": off, "taxable_actual": actual_dividend - off}
    # 75ב(ה)(1): מכירת אמצעי שליטה
    sale = None
    if sale_proceeds is not None:
        if prior_notional is None or prior_tax_paid is None:
            miss.append("75ב(ה)(1) סכום הדיבידנד הרעיוני שטרם חולק ואם שולם עליו המס (--prior-notional, --prior-tax-paid)")
        else:
            red = prior_notional * index_ratio if prior_tax_paid else 0.0
            sale = {"reduction": red, "taxable_proceeds": sale_proceeds - red}
            if sale["taxable_proceeds"] < 0:
                notes.append("75ב(ה)(1): הדיבידנד הרעיוני המתואם עולה על התמורה — הנוסח אינו מפרט; יש לאמת.")
    # 75ב(ד1): מס זר על הדיבידנד בפועל — הסדר (1)→(2)→(3) והתקרות (4)
    fcredit = None
    if foreign_tax_on_div is not None:
        if credit_cap_126 is None:
            miss.append("75ב(ד1)(4) תקרת הזיכוי לפי 126(ג)+(ה) (או חלק י' פרק ג' סימן ב') — --credit-cap-126; בלעדיה התוצאה היא חסם עליון")
        if notional_tax_paid is None:
            miss.append("75ב(ד1)(4) המס ששולם בפועל על הדיבידנד הרעיוני, בלי קיזוז הפסד/הוצאה, מתואם למדד (--notional-tax-paid); בלעדיו התוצאה היא חסם עליון")
        if not tax_on_foreign_income and not tax_on_il_income:
            miss.append("75ב(ד1)(1)-(2) המס על הכנסות החוץ והמס על הכנסות הנישום בישראל (--tax-on-foreign-income, --tax-on-il-income); "
                        "לא הוזנו (0) — כל הזיכוי מוצג כ'משולם לבעל המניות' ואינו אמין")
        cap = min([foreign_tax_on_div] + [c for c in (credit_cap_126, notional_tax_paid) if c is not None])
        c1 = min(cap, tax_on_foreign_income)                         # (ד1)(1)
        c2 = min(cap - c1, tax_on_il_income)                         # (ד1)(2)
        c3 = cap - c1 - c2                                           # (ד1)(3) — משולם לבעל המניות
        fcredit = {"cap": cap, "against_foreign_income": c1, "against_il_income": c2, "paid_to_shareholder": c3,
                   "residual_part_J": foreign_tax_on_div - cap, "upper_bound": credit_cap_126 is None or notional_tax_paid is None}
    return {"cfc_status": status, "tests": {"public_lt_30": t_public, "passive_majority": t_passive, "foreign_tax_le_15": t_tax,
            "israeli_control": t_ctrl, "control_moment": t_moment}, "controller": is_controller,
            "profits_base": base, "undistributed": undistributed, "notional_dividend": notional, "rate": rate, "tax": tax,
            "actual_dividend": div, "sale": sale, "foreign_credit": fcredit, "notes": notes, "missing_facts": miss}


def fpc_calc(profit: float | None = None, addbacks: float = 0.0, reciprocal: bool | None = None, share: float | None = None,
             foreign_tax: float = 0.0, controlling: bool | None = None, oleh_10y: bool = False,
             few_owners: bool | None = None, il_individuals: float | None = None, controllers_engaged: bool | None = None,
             majority_special: bool | None = None, in_decree: bool | None = None,
             actual_dividend: float | None = None, recipient: str | None = None, material: bool | None = None,
             tax_paid_net: float | None = None) -> dict:
    """FPC — 75ב1. שיעור הדיבידנד הרעיוני = 126(א) (tax_data.json: corporate_tax_rate)."""
    miss, notes = [], []
    rate = DATA["corporate"]["corporate_tax_rate"]                   # 75ב1(ד)(1) → 126(א)
    t_75 = None if il_individuals is None else il_individuals >= 0.75  # 75ב1(א)(2): "75% או יותר"
    status = _tri_all([few_owners, t_75, controllers_engaged, majority_special, in_decree])
    for name, v in [("75ב1(א)(1) חברת מעטים לפי 76(א) (--few-owners)", few_owners),
                    ("75ב1(א)(2) החזקת יחידים תושבי ישראל, ללא עולה/תושב חוזר ותיק בתוך 10 שנים (--il-individuals)", t_75),
                    ("75ב1(א)(3) בעלי שליטה/קרוביהם (50%+) עוסקים עבור החברה במשלח יד מיוחד (--controllers-engaged)", controllers_engaged),
                    ("75ב1(א)(4) מרבית ההכנסה/רווחים ממשלח יד מיוחד (--majority-special)", majority_special),
                    ("הכללת המקצוע בצו משלח יד מיוחד (--in-decree)", in_decree)]:
        if v is None:
            miss.append(name)
    notes.append("\"משלח יד מיוחד\" נקבע בצו שר האוצר (צו מס הכנסה (קביעת משלח יד מיוחד), התשס\"ג-2003) — הצו אינו בספרייה; יש לאמת מול הצו שהמקצוע כלול בו.")
    if profit is None:
        miss.append("75ב1(א),(ב) רווחי משלח היד המיוחד שהופקו מחוץ לישראל לפי דיני המס החלים (--profit)")
    if share is None:
        miss.append("75ב1(א) שיעור הזכות ברווחים ביום האחרון של שנת המס, במישרין ובעקיפין (--share)")
    if controlling is None:
        miss.append("האם בעל המניות הוא \"בעל שליטה\" (75ב(א)(3), 10%+) — --controlling/--no-controlling")
    if addbacks and not reciprocal:
        notes.append("75ב1(ג): תוספות (דיבידנד/רווח הון פטורים, ניכויים שאינם מוכרים חשבונאית) חלות על תושב מדינה גומלת (196) — לא נוספו כי --reciprocal לא הוצהר.")
    adj = None if profit is None else profit + (addbacks if reciprocal else 0.0)
    notional = tax_before = credit = net = excess = None
    if status is False:
        notes.append("**החברה אינה חברת משלח יד זרה (אחד מתנאי 75ב1(א) לא מתקיים) — אין דיבידנד רעיוני ואין מס לפי 75ב1.**")
        adj = None
    elif status is None:
        notes.append("⚠ סטטוס חברת משלח יד זרה לא הוכח (עובדות חסרות) — החישוב להלן הוא תרחיש בהנחה שהחברה כזו, ולא קביעה.")
    if adj is not None and share is not None:
        notional = max(0.0, adj) * share
        if oleh_10y:
            notes.append("75ב1(ד)(4): תושב ישראל לראשונה/תושב חוזר ותיק בתוך 10 שנים — הטבות 14(א) על חלקו ברווחי חוץ; החישוב להלן מאופס.")
            notional = 0.0
        if controlling is False:
            notes.append("75ב1(ד)(3): בעל מניות שאינו בעל שליטה — החיוב רק במועד התשלום בפועל; לא נוצר דיבידנד רעיוני כעת.")
            tax_before = credit = net = excess = 0.0
        elif controlling is True:
            tax_before = notional * rate                              # 75ב1(ד)(1)
            fz = foreign_tax * share                                  # 75ב1(ה)(1)
            credit = min(fz, tax_before)                              # 75ב1(ה)(2)
            excess = fz - credit if not oleh_10y else 0.0
            net = tax_before - credit
            if excess > 0:
                notes.append("75ב1(ה)(2): הזיכוי מוגבל למס בישראל; עודף המס הזר — הנוסח אינו קובע העברה/החזר; יש לאמת (205א).")
    div = None
    if controlling is True and material is False:
        notes.append("⚠ סתירה בקלט: בעל שליטה (10%+) הוא בהכרח בעל מניות מהותי (125ב) — חושב לפי מהותי (--material).")
        material = True
    if actual_dividend is not None:
        if recipient != "individual":
            notes.append("75ב1(ו)(1): בעל מניות חברה — יתרת הדיבידנד לפי 126(ב) + זיכוי 75ב1(ו)(1)(ב) — לא מחושב כאן (--recipient individual לחישוב ליחיד).")
        elif net is None and tax_paid_net is None:
            miss.append("75ב1(ו)(2) המס ששולם בפועל לפי (ד) לאחר זיכוי (ה) (--tax-paid-net)")
        elif material is None:
            miss.append("125ב: בעל מניות מהותי (10%+, 88) — --material/--no-material")
        else:
            paid = tax_paid_net if tax_paid_net is not None else net
            red = min(actual_dividend, paid)                          # 75ב1(ו)(2): "יופחת מהדיבידנד המס ששולם"
            r125 = IT["passive_income_rates"]["dividend_significant_shareholder" if material else "dividend_regular"]  # 125ב
            div = {"reduction": red, "remaining": actual_dividend - red, "rate_125b": r125, "tax_125b": (actual_dividend - red) * r125}
            notes.append("75ב1(ו)(2): לא חושבו זיכוי 204 ותקרת סך המס (שיעור 121 + 121ב) — יש לבדוק ידנית.")
    return {"fpc_status": status, "rate_126a": rate, "profit_adjusted": adj, "notional_dividend": notional,
            "tax_before_credit": tax_before, "foreign_credit": credit, "net_tax": net, "excess_foreign_tax": excess,
            "actual_dividend": div, "notes": notes, "missing_facts": miss}


def cmd_foreign_entities(a) -> dict:
    yn = {True: "כן", False: "לא", None: "לא ידוע"}
    if a.mode == "cfc":
        r = cfc_calc(a.passive_profit, a.foreign_tax, a.current_loss, a.carried_loss, a.distributed, a.share, a.held_fraction,
                     a.rate, a.oleh_10y, a.public_pct, a.passive_majority, a.passive_foreign_rate, a.il_holding,
                     a.il_with_relatives, a.veto, a.control_moment, a.controller_holding, a.prior_notional, a.prior_tax_paid,
                     a.index_ratio, a.actual_dividend, a.sale_proceeds, a.foreign_tax_on_div, a.credit_cap_126,
                     a.tax_on_foreign_income, a.tax_on_il_income, a.notional_tax_paid)
        rows = [("חברה נשלטת זרה (75ב(א)(1))", yn[r["cfc_status"]]), ("בעל שליטה (75ב(א)(3))", yn[r["controller"]]),
                ("רווחים פסיביים אחרי מס והפסדים (75ב(א)(12))", ils(r["profits_base"])),
                ("רווחים שלא שולמו", ils(r["undistributed"]))]
        if r["notional_dividend"] is not None:
            rows.append(("**דיבידנד רעיוני (75ב(ב))**", f"**{ils(r['notional_dividend'])}**"))
        if r["tax"] is not None:
            rows.append((f"מס בשיעור {pct(r['rate'])} (שיעור שהוזן)", f"**{ils(r['tax'])}**"))
        if r["actual_dividend"]:
            d = r["actual_dividend"]
            rows += [("דיבידנד רעיוני מתואם (75ב(ד)(1))", ils(d["indexed_notional"])), ("הפחתה מהדיבידנד בפועל", ils(d["offset"])),
                     ("דיבידנד בפועל החייב", ils(d["taxable_actual"]))]
        if r["sale"]:
            rows += [("הפחתה מהתמורה (75ב(ה)(1))", ils(r["sale"]["reduction"])), ("תמורה חייבת", ils(r["sale"]["taxable_proceeds"]))]
        if r["foreign_credit"]:
            f = r["foreign_credit"]
            rows += [("זיכוי מס זר על הדיבידנד — תקרה (75ב(ד1)(4))" + (" [חסם עליון]" if f["upper_bound"] else ""), ils(f["cap"])),
                     ("כנגד הכנסות חוץ (ד1)(1)", ils(f["against_foreign_income"])), ("כנגד הכנסות בישראל (ד1)(2)", ils(f["against_il_income"])),
                     ("משולם לבעל המניות (ד1)(3)", ils(f["paid_to_shareholder"])), ("יתרה — חלק י' (ד1)(5)", ils(f["residual_part_J"]))]
        title = "חברה נשלטת זרה — 75ב"
        foot = "_`lookup.py ordinance 75ב|75ב(א)(12)|75ב(ד1)`. פרטי תחולה — לאמת מול רשומות._"
    else:
        r = fpc_calc(a.profit, a.addbacks, a.reciprocal, a.share, a.foreign_tax, a.controlling, a.oleh_10y, a.few_owners,
                     a.il_individuals, a.controllers_engaged, a.majority_special, a.in_decree, a.actual_dividend,
                     a.recipient, a.material, a.tax_paid_net)
        rows = [("חברת משלח יד זרה (75ב1(א))", yn[r["fpc_status"]]), ("שיעור 126(א)", pct(r["rate_126a"]))]
        if r["notional_dividend"] is not None:
            rows.append(("**דיבידנד רעיוני (75ב1(ד)(1))**", f"**{ils(r['notional_dividend'])}**"))
        if r["net_tax"] is not None:
            rows += [("מס לפני זיכוי", ils(r["tax_before_credit"])), ("זיכוי מס חברות זר (75ב1(ה))", ils(r["foreign_credit"])),
                     ("**מס לתשלום**", f"**{ils(r['net_tax'])}**"), ("עודף מס זר", ils(r["excess_foreign_tax"]))]
        if r["actual_dividend"]:
            d = r["actual_dividend"]
            rows += [("הפחתה מהדיבידנד בפועל (75ב1(ו)(2))", ils(d["reduction"])), ("יתרה", ils(d["remaining"])),
                     (f"מס 125ב ({pct(d['rate_125b'])})", ils(d["tax_125b"]))]
        title = "חברת משלח יד זרה — 75ב1"
        foot = "_`lookup.py ordinance 75ב1`. הצו הקובע משלח יד מיוחד אינו בספרייה._"
    md = table(rows, title)
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    return {"result": r, "markdown": md + "\n\n" + foot}


# ── מע"מ מיוחד: שיעור אפס / פטור / אילת / פינוי-בינוי (D18-F05) ─────────────
def _judge(conds: list) -> tuple[list, list]:
    """conds: (flag, value, wanted, fail_msg, question). ערך None = עובדה חסרה (לא מנחשים)."""
    fails, missing = [], []
    for flag, val, want, fail_msg, q in conds:
        if val is None:
            missing.append(f"`{flag}` — {q}")
        elif val != want:
            fails.append(fail_msg)
    return fails, missing


def _verdict(fails: list, missing: list) -> str:
    # תנאי שנכשל קובע גם כשעובדות אחרות חסרות; חסרה עובדה ואין כשל — לא קובעים
    return "no" if fails else ("unknown" if missing else "yes")


def vat_treatment_calc(net: float, input_vat: float, rate: float) -> dict:
    """השוואת חייב / שיעור אפס / פטור על אותה עסקה (מחיר בלי מע"מ + מס תשומות שנצבר בגינה).
    חייב: מס עסקאות = net×rate (סעיף 2). אפס: מס עסקאות 0, ותשומות מנוכות — דינו כחייב (30(ב)).
    פטור: מס עסקאות 0, ותשומות אינן מנוכות (41). תוצאה שלילית = עודף תשומות (החזר — סעיף 39)."""
    out = {}
    for cat in ("taxable", "zero", "exempt"):
        o = net * rate if cat == "taxable" else 0.0
        d = 0.0 if cat == "exempt" else input_vat          # 41 לעומת 30(ב)
        out[cat] = {"output_vat": o, "deductible_input": d, "net_vat": o - d}
    out["cost_of_exempt_vs_zero"] = input_vat  # 41 מול 30(ב): תשומות שאינן מנוכות בפטור
    return {"net": net, "input_vat": input_vat, "rate": rate, "cats": out}


def zero_service_calc(nonres, abroad, il_activity, dual, customs_value, il_property, reg12a_b, visiting, excluded) -> dict:
    """שיעור אפס לשירות לתושב חוץ — 30(א)(5), 30(ג), תקנה 12א(א),(ב),(ג). כל הארגומנטים: True/False/None (None = לא ידוע)."""
    conds = [
        ("--recipient-nonresident", nonres, True, "הלקוח אינו 'תושב חוץ' לפי סעיף 1 (30(א)(5))", "האם הלקוח תושב חוץ (יחיד היושב דרך קבע בחו\"ל / תאגיד שנרשם או התאגד רק מחוץ לישראל — סעיף 1)?"),
        ("--recipient-abroad", abroad, True, "הלקוח אינו 'נמצא מחוץ לישראל' (30(ג))", "האם הלקוח נמצא מחוץ לישראל בעת מתן השירות?"),
        ("--recipient-il-activity", il_activity, False, "ללקוח יש עסקים או פעילות בישראל (30(ג))", "האם יש ללקוח עסקים או פעילות בישראל?"),
        ("--visiting-nonresident", visiting, False, "נושא ההסכם הוא שירות לתושב חוץ אחר בעת שהותו בישראל, ואינו מסוג 30(א)(8)/תקנה 12(ב) (תקנה 12א(ג))", "האם נושא ההסכם הוא שירות לתושב חוץ אחר בעת שהותו בישראל?"),
        ("--excluded-service", excluded, False, "השירות הוחרג בקביעת שר האוצר (30(א)(5), רישה)", "האם השירות הוחרג בצו/קביעה של שר האוצר לפי 30(א)(5)? (הצו אינו בספרייה — יש לאמת)"),
    ]
    fails, missing = _judge(conds)
    if dual is None:
        missing.append("`--dual-beneficiary` — האם נושא ההסכם הוא מתן השירות בפועל גם לתושב ישראל בישראל / לשותפות שרוב הזכויות בה לתושבי ישראל / לחברה תושבת ישראל?")
    if il_property is None:
        missing.append("`--il-property` — האם השירות ניתן לגבי נכס המצוי בישראל?")
    # מוטב כפול (30(א)(5) סיפא) — חריג: תמורה שהיא חלק מערך הטובין (סעיפים 129–133ט לפקודת המכס)
    if dual is True:
        if customs_value is False:
            fails.append("מוטב כפול: השירות ניתן גם לתושב ישראל/חברה תושבת ישראל ותמורתו אינה חלק מערך הטובין (30(א)(5), סיפא)")
        elif customs_value is None:
            missing.append("`--customs-value` — האם תמורת השירות מהווה חלק מערך הטובין לפי סעיפים 129–133ט לפקודת המכס?")
    # נכס בישראל (תקנה 12א(א)) — חריגים: ערך מכס / 12א(ב)(1)–(3)
    if il_property is True and customs_value is not True:
        if reg12a_b is True:
            pass
        elif reg12a_b is False and customs_value is False:
            fails.append("שירות לגבי נכס בישראל ללא חריג (תקנה 12א(א); חריגי 12א(ב) לא הוכחו)")
        else:
            if reg12a_b is None:
                missing.append("`--reg12a-b-exception` — האם הנכס כלי שיט/טיס/קיבול, או מטרת השירות יצוא הטובין שיצאו בפועל, או דלק שיצא בפועל (תקנה 12א(ב)(1)–(3))?")
            if customs_value is None and not any("--customs-value" in m for m in missing):
                missing.append("`--customs-value` — האם תמורת השירות מהווה חלק מערך הטובין לפי סעיפים 129–133ט לפקודת המכס?")
    return {"status": _verdict(fails, missing), "fails": fails, "missing": missing}


# ── D25-F05: מתנות וירושות במשפחה — סיווג קרבה, פטורים, רציפות מחיר/יום רכישה (97(א)(5), 88; 62, 4, 4א, 26, 29, 37, 46, 49ו; תקנות מס רכישה 1, 20, 21) ──
# טבלת קרבה. לכל יחס: (תווית, קרוב לעניין 97 לפקודה = פסקאות (1)-(2) להגדרה "קרוב" בסעיף 88,
#                        קרוב לעניין 62 לחוק מיסוי מקרקעין = פסקאות (1)-(2) להגדרה בסעיף 1 [True/False/"sibling" = בתנאי 62(א) סיפא],
#                        קרוב לעניין תקנות מס רכישה (תקנה 1) [True/False/"ex" = בן זוג לשעבר — רק אם היה בן זוג ב-6 החודשים שקדמו]).
FAMILY_RELATIONS = {
    "spouse":             ("בן זוג", True, True, True),
    "ex-spouse":          ("בן זוג לשעבר (גרוש/ה)", False, False, "ex"),               # 88 (1) "בן זוג"; תקנה 1: "לרבות מי שהיה בן זוג במשך ששה חדשים שקדמו"
    "parent":             ("הורה", True, True, True),
    "parent-spouse":      ("בן זוג של הורה (הורה חורג)", True, True, False),           # 88(1) "ובן זוגו של כל אחד מאלה"; 1(2) "ובני־זוגם"; תקנה 1 — אינו ברשימה
    "grandparent":        ("הורה של הורה (סב/סבתא)", True, True, False),               # 88(1) "הורה הורה"; 1(2) "הורי הורה"; תקנה 1 — אינם ברשימה
    "grandparent-spouse": ("בן זוג של סב/סבתא", True, True, False),
    "great-grandparent":  ("הורה של סב/סבתא", False, False, False),                    # הנוסח מגביל ל"הורה הורה" (שתי דרגות) — ראו הערה בפלט
    "child":              ("ילד", True, True, True),
    "descendant":         ("נכד/נינים וכל צאצא אחר", True, True, True),                # "צאצא" — ללא הגבלת דרגה
    "child-spouse":       ("בן/בת זוג של צאצא (כלה/חתן)", True, True, True),           # תקנה 1 "בן־זוגו של צאצא"
    "stepchild":          ("צאצא של בן הזוג (ילד חורג)", True, True, False),
    "stepchild-spouse":   ("בן זוג של צאצא של בן הזוג", True, True, False),
    "sibling":            ("אח/אחות", True, "sibling", True),
    "sibling-spouse":     ("בן/בת זוג של אח/אחות", True, False, False),                # 88(1) כן; 1(3) "ובני־זוגם" — מחוץ ל-(1)-(2) ולכן לא ל-62
    "nephew":             ("אחיין/אחיינית (צאצא של אח/אחות)", True, False, False),     # 88(2) כן — חל גם על 97; לחוק מיסוי מקרקעין — לא
    "uncle-aunt":         ("דוד/דודה (אח/אחות של הורה)", True, False, False),
    "other":              ("אדם אחר / שאינו קרוב", False, False, False),
}
ESTATE_CUTOFF = date(1981, 3, 31)      # 88 "מחיר מקורי" (4), "יום הרכישה" (2): "אחרי 31 במרס 1981" = 26(א)(2): 1.4.1981 או לאחר מכן
GIFT_1968 = date(1968, 4, 1)           # 88 "מחיר מקורי" (3)(ג): "מיום 1 באפריל 1968 ואילך"


def _tri_word(v) -> str:
    return "לא ידוע" if v is None else ("כן" if v else "לא")


def family_transfer_calc(asset: str, mode: str, relation: str, transfer_date: date | None = None, value: float | None = None,
                         donor_cost: float | None = None, donor_acq_date: date | None = None,
                         donor_individual: bool | None = None, sibling_source: bool | None = None, former_spouse_6m: bool | None = None,
                         recipient_nonresident: bool | None = None, good_faith: bool | None = None, consideration: bool | None = None,
                         divorce_judgment: bool | None = None, apt_type: str | None = None, spouse_cohabiting: bool | None = None,
                         recipient_birth: date | None = None, lived_since: date | None = None) -> dict:
    """asset: real-estate | other (נכס הון שאינו מקרקעין). mode: gift | inherit.
    אין ניחוש: עובדה שלא נמסרה (None) — נרשמת ב-missing_facts והמסקנה התלויה בה נשארת None."""
    if relation not in FAMILY_RELATIONS:
        raise SystemExit(f"--relation לא מוכר: {relation}")
    label, k_ord, k_land, k_regs = FAMILY_RELATIONS[relation]
    steps, notes, warns, missing = [], [], [], []
    r = {"asset": asset, "mode": mode, "relation": relation, "relation_label": label, "kin_ordinance_97": k_ord,
         "kin_land_62": None, "kin_purchase_tax_regs": None, "income_tax_exempt": None, "shevach_exempt": None,
         "purchase_tax": None, "purchase_tax_regular": None, "purchase_tax_basis": None,
         "recipient_cost": None, "recipient_acq_date": None, "recipient_cost_note": None, "earliest_49u_date": None}

    # ── קרבה ──
    if k_land == "sibling":
        r["kin_land_62"] = sibling_source          # 62(א) סיפא: אח/אחות — רק לגבי זכות שקיבלו מהורה/מהורי הורה בלא תמורה או בירושה
    else:
        r["kin_land_62"] = k_land
    r["kin_purchase_tax_regs"] = former_spouse_6m if k_regs == "ex" else k_regs
    steps.append(("קרוב לעניין 97 לפקודה (88 'קרוב' (1)-(2))", _tri_word(r["kin_ordinance_97"])))
    steps.append(("קרוב לעניין 62 לחוק מיסוי מקרקעין (1 'קרוב' (1)-(2) + 62(א) סיפא)", _tri_word(r["kin_land_62"])))
    steps.append(("קרוב לעניין מס רכישה (תקנה 1)", _tri_word(r["kin_purchase_tax_regs"])))
    if relation == "great-grandparent":
        notes.append("88 'קרוב' (1): 'הורה הורה' — שתי דרגות בלבד; הורה של סב אינו מנוי. הצאצא ('נין') כן 'צאצא'. הפרשנות — יש לאמת.")
    if relation == "ex-spouse":
        notes.append("88 'קרוב' (1) — 'בן זוג'; גרוש אינו בן זוג. בתקנה 1 לתקנות מס רכישה — 'לרבות מי שהיה בן זוג במשך ששה חדשים שקדמו למכירה'.")
    if k_land == "sibling" and sibling_source is None:
        missing.append("אח/אחות כנותן: האם הזכות במקרקעין התקבלה אצל הנותן מהורה או מהורי הורה בלא תמורה או בירושה? (62(א) סיפא; --sibling-source)")
    if k_regs == "ex" and former_spouse_6m is None:
        missing.append("האם היה בן זוג במשך ששת החודשים שקדמו למכירה? (תקנה 1 לתקנות מס רכישה; --former-spouse-6m)")
    if relation in ("nephew", "uncle-aunt") and asset == "real-estate":
        notes.append("אחיין/דוד הם 'קרוב' לעניין 97 לפקודה (88(2)) אך לא לעניין 62 — מתנת מקרקעין אליהם אינה פטורה משבח.")

    # ── נתוני בסיס לבדיקות עקביות ──
    if transfer_date is not None:
        if transfer_date < GIFT_1968 and mode == "gift":
            warns.append("מתנה לפני 1.4.1968 — כללי מחיר מקורי/יום רכישה שונים (88 'מחיר מקורי' (3)(א)-(ב); חוק מיסוי מקרקעין 35, 37(2)) — לא מחושב כאן.")
    else:
        missing.append("מועד המתנה/הפטירה (--date) — קובע תקופת הסכומים במס רכישה, כללי 1968/1981 ומניין 49ו")
    if mode == "gift" and consideration is True:
        warns.append("העברה בתמורה (כולל נטילת משכנתה/חוב) אינה 'מתנה' מלאה — יש לפצל: החלק בתמורה הוא מכירה רגילה (re-exemption / shevach / capital-gain); המסקנות להלן חלות רק על החלק ללא תמורה.")
    elif mode == "gift" and consideration is None:
        missing.append("האם יש תמורה כלשהי — כסף, נטילת משכנתה/חוב, איזון? (מתנה = העברה ללא תמורה; --consideration/--no-consideration)")

    # ══ ירושה ══
    if mode == "inherit":
        r["income_tax_exempt"] = True if asset == "other" else None
        r["shevach_exempt"] = True if asset == "real-estate" else None
        r["purchase_tax"] = 0.0 if asset == "real-estate" else None
        if asset == "real-estate":
            steps.append(("הורשה אינה 'מכירה' (4 לחוק מיסוי מקרקעין) — אין מס שבח ואין מס רכישה בעת הירושה", "0 ₪"))
        else:
            steps.append(("הורשה אינה 'מכירה' (88 'מכירה': '...אך למעט הורשה') — אין מס הכנסה על ההורשה", "0 ₪"))
        notes.append("בירושה הקרבה אינה רלוונטית לפטור — ההורשה אינה מכירה גם ל'מי שאינו קרוב'. הקרבה חשובה רק למתנה.")
        if transfer_date is None:
            pass
        elif transfer_date > ESTATE_CUTOFF:
            r["recipient_cost"], r["recipient_acq_date"] = donor_cost, donor_acq_date
            cite = "26(א)(2), 37(1)(ז)" if asset == "real-estate" else "88 'מחיר מקורי' (4), 'יום הרכישה' (2)"
            r["recipient_cost_note"] = (f"פטירה אחרי 31.3.1981 — רציפות: היורש נכנס לנעלי המוריש (מחיר/שווי רכישה ויום רכישה שהיו נקבעים אילו מכר המוריש) [{cite}]")
            if donor_cost is None or donor_acq_date is None:
                missing.append("עלות/שווי הרכישה ויום הרכישה של המוריש (--donor-cost, --donor-acq-date) — לפי הנוסח היורש ממשיך אותם")
        else:
            r["recipient_cost"], r["recipient_acq_date"] = value, transfer_date
            cite = "26(א)(1), 37(1)(ו)" if asset == "real-estate" else "88 'מחיר מקורי' (4)"
            r["recipient_cost_note"] = f"פטירה עד 31.3.1981 — שווי ביום הפטירה (או שווי לצורך מס עזבון) [{cite}]; חוק מס עזבון אינו בספרייה — יש לאמת"
            if value is None:
                missing.append("שווי הנכס ביום הפטירה (--value)")
            if asset == "other":
                notes.append("88 'יום הרכישה' — לפטירה עד 31.3.1981 אין הוראה מיוחדת; כלל 'היום שבו הגיע הנכס לידי הנישום או שנעשה זכאי לו, לפי המוקדם' — יש לאמת (מועד פטירה/צו ירושה).")
        if asset == "real-estate":
            notes.append("דירה בירושה — פטור בעת מכירה: 49ב(5)/(6) (`re-exemption --route inherit`); הוצאות העברה אינן כאן. ויתור על ירושה לטובת אחר — חוק הירושה אינו בספרייה; יש לאמת.")
            missing.append("האם מדובר בצו ירושה/קיום צוואה סופי, ומי היורשים בפועל (חוק הירושה, התשכ\"ה–1965 — אינו בספרייה)?")
        r.update(steps=steps, notes=notes, warnings=warns, missing_facts=missing)
        return r

    # ══ מתנה — מקרקעין ══
    if asset == "real-estate":
        dwelling = apt_type in ("single", "additional")
        if divorce_judgment:
            r["shevach_exempt"], r["purchase_tax"] = True, 0.0
            steps.append(("העברה לפי פסק דין אגב גירושין — 'אינה מכירה' (4א) — אין שבח ואין מס רכישה", "0 ₪"))
            r["recipient_cost_note"] = "4א: שווי הרכישה ויום הרכישה — של המעביר (רציפות, כולל לעניין 7א)"
            r["recipient_cost"], r["recipient_acq_date"] = donor_cost, donor_acq_date
            if donor_cost is None or donor_acq_date is None:
                missing.append("שווי רכישה ויום רכישה של המעביר (--donor-cost, --donor-acq-date)")
            notes.append("4א חל רק על העברה 'על פי פסק דין שניתן אגב הליכי גירושין' (גם מהם לילדיהם). הסכם גירושין/ממון ללא פסק דין — 62(א) ותקנות 20–21 (בדוק ללא '--divorce-judgment').")
            r.update(steps=steps, notes=notes, warnings=warns, missing_facts=missing)
            return r
        if divorce_judgment is None and relation in ("spouse", "ex-spouse", "child", "descendant"):
            missing.append("האם ההעברה נעשית על פי פסק דין שניתן אגב הליכי גירושין? (4א; --divorce-judgment/--no-divorce-judgment)")
        # שבח
        if donor_individual is None:
            missing.append("האם הנותן יחיד (לא חברה/איגוד)? 62(א): 'מיחיד לקרובו'")
        if donor_individual is False:
            r["shevach_exempt"] = False
            steps.append(("מס שבח — הנותן אינו יחיד: 62 אינו חל", "חייב"))
        elif r["kin_land_62"] is False:
            r["shevach_exempt"] = False
            steps.append(("מס שבח — המקבל אינו 'קרוב' לעניין 62(א)", "חייב"))
        elif r["kin_land_62"] is True and donor_individual is True:
            r["shevach_exempt"] = True
            steps.append(("מס שבח — פטור: מכירה ללא תמורה מיחיד לקרובו (62(א))", "0 ₪"))
        if r["shevach_exempt"] is False:
            notes.append("מתנה חייבת בשבח: שווי המכירה = שווי שוק (1 'תמורה'/ פרק 3); חישוב: `shevach` / `re-exemption` (דירת מגורים) עם שווי המתנה כ'תמורה'.")
        # שווי רכישה / יום רכישה אצל המקבל
        if r["shevach_exempt"] is True:
            r["recipient_cost"], r["recipient_acq_date"] = donor_cost, donor_acq_date
            r["recipient_cost_note"] = ("מתנה פטורה לפי 62 — המקבל נכנס לנעלי הנותן: שווי הרכישה = השווי שהיה נקבע אילו מכר הנותן (29 סיפא), "
                                        "יום הרכישה = יום הרכישה של הנותן (37(1)(א))")
            if donor_cost is None or donor_acq_date is None:
                missing.append("שווי הרכישה (מתואם לפי הפרק השלישי) ויום הרכישה של הנותן (--donor-cost, --donor-acq-date)")
        elif r["shevach_exempt"] is False:
            r["recipient_cost"], r["recipient_acq_date"] = value, transfer_date
            r["recipient_cost_note"] = "מתנה שאינה פטורה — שווי הרכישה = שווי ביום קבלתה (29 רישא); יום הרכישה = יום קבלת המתנה (37(1)(א),(ד)) — יש לאמת מול הנוסח"
            if value is None:
                missing.append("שווי השוק של הזכות ביום המתנה (--value)")
        notes.append("46(א): הוצאות עסקת המתנה אינן ניכוי בשבח של המקבל במכירה הבאה — חוץ מאגרת העברת מקרקעין ששולמה בעת המכירה הבאה.")
        # מס רכישה
        k = r["kin_purchase_tax_regs"]
        if value is None:
            missing.append("שווי הזכות (--value) — בסיס מס הרכישה")
        if apt_type is None:
            missing.append("סיווג הנכס אצל המקבל: דירה יחידה / נוספת / לא למגורים (--apt-type) — המס הרגיל תלוי בו (9(ג1ג)(2),(4))")
        if spouse_cohabiting is None and relation == "spouse" and dwelling:
            missing.append("האם בן הזוג מתגורר יחד עם המוכר בדירה? (תקנה 21; --spouse-cohabiting)")
        if value is not None and apt_type is not None and transfer_date is not None:
            if k is True:
                pt = purchase_tax_special_calc("gift", value, transfer_date, apt_type, False, bool(spouse_cohabiting and relation == "spouse"))
                r["purchase_tax"] = pt["tax"]
                r["purchase_tax_basis"] = "תקנה 21 — פטור" if pt["tax"] == 0 else "תקנה 20 — שליש ממס הרכישה הרגיל"
                r["purchase_tax_regular"] = (pt["tax"] * 3) if pt["tax"] else None
                warns += pt["warnings"]
                steps.append((r["purchase_tax_basis"], ils(pt["tax"])))
            elif k is False:
                if apt_type in ("single", "additional"):
                    rr = purchase_tax_rule(apt_type, transfer_date)
                    reg, _ = bracketed(value, rr["brackets"])
                    warns += rr["warnings"]
                else:
                    reg = value * RE["purchase_tax_non_residential"]
                r["purchase_tax"] = r["purchase_tax_regular"] = reg
                r["purchase_tax_basis"] = "המקבל אינו 'קרוב' לפי תקנה 1 — מס רכישה רגיל (תקנה 20 אינה חלה)"
                steps.append((r["purchase_tax_basis"], ils(reg)))
                notes.append("מס רכישה על מתנה שאינה לקרוב לפי תקנה 1 חושב על שווי הזכות במחיר השוק — בסיס המס כשאין תמורה: יש לאמת מול 9 לחוק.")
        if k is False and r["kin_land_62"] is True:
            notes.append("אי-התאמה בין הרשימות: הקרוב לעניין 62 (פטור משבח) רחב מהקרוב לפי תקנה 1 (שליש מס רכישה): "
                         "הורי הורה, בן זוג של הורה, צאצא של בן הזוג — פטורים משבח אך במס רכישה מלא.")
        if relation != "spouse" and spouse_cohabiting:
            notes.append("--spouse-cohabiting לא הוחל: תקנה 21 היא לבן זוג בלבד.")
        # 49ו
        if dwelling:
            if transfer_date is not None:
                start = transfer_date
                if recipient_birth is not None:
                    b18 = _add_years(recipient_birth, 18)
                    if b18 > transfer_date:
                        start = b18
                        notes.append("49ו(ב): המקבל קטין בעת המתנה — מניין השנים מיום שמלאו לו 18.")
                else:
                    missing.append("תאריך לידה של המקבל (--recipient-birth) — אם קיבל לפני גיל 18, מניין 49ו מתחיל בגיל 18 (49ו(ב))")
                if lived_since is not None:
                    st = max(start, lived_since)
                    r["earliest_49u_date"] = _add_years(st, 3)
                    steps.append(("49ו(א)(2): דירה ששימשה למגורי המקבל — פטור בכפוף לחלוף 3 שנים מתחילת המגורים", r["earliest_49u_date"].strftime("%d.%m.%Y")))
                else:
                    r["earliest_49u_date"] = _add_years(start, 4)
                    steps.append(("49ו(א)(1): דירה שלא שימשה למגורים — פטור בכפוף לחלוף 4 שנים מיום שנעשה בעלה", r["earliest_49u_date"].strftime("%d.%m.%Y")))
                    missing.append("האם המקבל מתגורר בדירה דרך קבע, ומאימתי? (--lived-since) — אם כן, התקופה 3 שנים מתחילת המגורים (49ו(א)(2))")
            notes.append("49ו חל על מכירת דירה שהמוכר קיבל במתנה (גם מתנה פטורה לפי 62) — זהו סייג לפטורי דירה בעת המכירה הבאה, אינו מס בעת המתנה; "
                         "בקבלת 50% לפחות ממחיר דירה במתנה בתוך 3 שנים שקדמו לרכישה — כמתנה (49ו(ג)(1)); בבעלות משותפת לבני זוג — גיל המבוגר (49ו(ג)(2)).")
        r.update(steps=steps, notes=notes, warnings=warns, missing_facts=missing)
        return r

    # ══ מתנה — נכס הון שאינו מקרקעין ══
    if recipient_nonresident is None:
        missing.append("האם המקבל תושב חוץ? 97(א)(5) סיפא: פטור רק ובלבד שמקבל המתנה אינו תושב חוץ (--recipient-nonresident)")
    if good_faith is None and not k_ord:
        missing.append("מקבל שאינו 'קרוב' לעניין 97: האם פקיד השומה שוכנע שהמתנה ניתנה בתום לב (ליחיד)? (97(א)(5); --good-faith)")
    if recipient_nonresident is True:
        r["income_tax_exempt"] = False
        steps.append(("מתנה לתושב חוץ — אין פטור לפי 97(א)(5); 'מכירה' (88) חייבת בשווי שוק ('תמורה')", "חייב"))
    elif k_ord:
        if recipient_nonresident is False:
            r["income_tax_exempt"] = True
            steps.append(("מתנה לקרוב (88 'קרוב' (1)-(2)) ולא לתושב חוץ — פטורה מרווח הון (97(א)(5))", "0 ₪"))
        notes.append("ניסוח 97(א)(5): 'מתנה לקרוב וכן מתנה ליחיד אחר, אם שוכנע פקיד השומה...' — חלות דרישת 'תום הלב' גם על קרוב אינה חד-משמעית בנוסח; כאן נקרא כמתייחס ליחיד אחר בלבד — יש לאמת.")
    else:
        if good_faith is True and recipient_nonresident is False:
            r["income_tax_exempt"] = True
            steps.append(("מתנה ליחיד אחר שפקיד השומה שוכנע בתום לבה, לא לתושב חוץ — פטורה (97(א)(5))", "0 ₪"))
        elif good_faith is False:
            r["income_tax_exempt"] = False
            steps.append(("מתנה למי שאינו קרוב ללא שכנוע בתום לב — אין פטור", "חייב"))
    if r["income_tax_exempt"] is True:
        r["recipient_cost"], r["recipient_acq_date"] = donor_cost, donor_acq_date
        r["recipient_cost_note"] = ("מתנה פטורה לפי 97(א)(5) — רציפות: מחיר מקורי = יתרת המחיר המקורי של הרוכש האחרון שרכש שלא במתנה פטורה (88 'מחיר מקורי' (3)(ג)(II)); "
                                    "יום רכישה = יום הרכישה שלו (88 'יום הרכישה' (1))")
        if donor_cost is None or donor_acq_date is None:
            missing.append("יתרת המחיר המקורי ויום הרכישה של הנותן (--donor-cost, --donor-acq-date)")
        notes.append("97(ב)(1): נכס שהתקבל במתנה פטורה לפי 97(א)(5) מ-1.1.2007 אינו 'נכס' לפטור 10 השנים של עולה/תושב חוזר ותיק.")
        if not k_ord:
            notes.append("ניסוח (3)(ג)(I) ('שלא מקרוב' — תמורה ביום המכירה) ו-(II) ('פטורה לפי 97(א)(5)' — רציפות) חופפים במתנה פטורה ליחיד שאינו קרוב — היחס ביניהם יש לאמת.")
    elif r["income_tax_exempt"] is False:
        r["recipient_cost"], r["recipient_acq_date"] = value, transfer_date
        r["recipient_cost_note"] = ("מתנה שאינה פטורה — לנותן 'מכירה' חייבת בשווי שוק; "
                                    "המקבל: אם לא מקרוב — מחיר מקורי = התמורה ביום המכירה (88 'מחיר מקורי' (3)(ג)(I)); "
                                    "מתנה מקרוב שאינה פטורה (מקבל תושב חוץ) אינה מוסדרת במפורש ב-(3)(ג) — יש לאמת")
        if value is None:
            missing.append("שווי השוק של הנכס ביום המתנה (--value)")
        notes.append("רווח ההון של הנותן: `capital-gain` / `securities-sale` עם שווי השוק כתמורה. ")
    notes.append("נכס = לא כולל מטלטלין לשימוש אישי/משפחתי ודירת מגורים (88 'נכס'); מקרקעין — לפי חוק מיסוי מקרקעין (`--asset real-estate`).")
    r.update(steps=steps, notes=notes, warnings=warns, missing_facts=missing)
    return r


def cmd_family_transfer(a) -> dict:
    d = parse_date(a.date) if a.date else None
    r = family_transfer_calc(
        a.asset, a.mode, a.relation, d, a.value, a.donor_cost, parse_date(a.donor_acq_date) if a.donor_acq_date else None,
        a.donor_individual, a.sibling_source, a.former_spouse_6m, a.recipient_nonresident, a.good_faith, a.consideration,
        a.divorce_judgment, a.apt_type, a.spouse_cohabiting,
        parse_date(a.recipient_birth) if a.recipient_birth else None, parse_date(a.lived_since) if a.lived_since else None)
    rows = [("סוג הנכס", "מקרקעין" if a.asset == "real-estate" else "נכס הון שאינו מקרקעין"),
            ("סוג ההעברה", "מתנה" if a.mode == "gift" else "ירושה"), ("יחס הקרבה (מקבל מול נותן/מוריש)", r["relation_label"]), *r["steps"]]
    if r["purchase_tax"] is not None and a.mode == "gift":
        rows.append(("**מס רכישה (מקבל)**", f"**{ils(r['purchase_tax'])}**"))
    if r["recipient_cost_note"]:
        rows.append(("שווי/מחיר רכישה אצל המקבל", ils(r["recipient_cost"]) if r["recipient_cost"] is not None else "—"))
        rows.append(("יום רכישה אצל המקבל", r["recipient_acq_date"].strftime("%d.%m.%Y") if r["recipient_acq_date"] else "—"))
    md = table(rows, "מתנה/ירושה במשפחה — פטורים ורציפות")
    if r["recipient_cost_note"]:
        md += "\n\n**בסיס אצל המקבל:** " + r["recipient_cost_note"]
    if r["warnings"]:
        md += "\n\n" + "\n".join(f"**⚠️ {w}**" for w in r["warnings"])
    if r["notes"]:
        md += "\n\n**הערות:**\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    return {"result": r, "markdown": md}


def eilat_vat_calc(kind: str, f: dict) -> dict:
    """הקלות מע"מ באילת — סעיף 5(א)–(ה) לחוק אזור סחר חפשי באילת. f: עובדות True/False/None."""
    sched2 = f.get("second_schedule")
    if kind == "import":                                       # 5(א)
        conds = [("--for-eilat-use", f.get("for_eilat_use"), True, "היבוא אינו לשם מכירה לצריכה/שימוש באזור אילת (5(א))", "האם הטובין מיובאים לאזור אילת לשם מכירתם לצריכה בו או לשימוש בו?"),
                 ("--second-schedule", sched2, False, "הטובין בתוספת השנייה — אין פטור (5(א))", "האם הטובין מפורטים בתוספת השנייה? (התוספת אינה בספרייה — יש לאמת)")]
        res, ref = "exempt", "5(א)"
    elif kind == "sale-to-eilat":                              # 5(ב)
        conds = [("--seller-resident", f.get("seller_resident"), False, "המוכר תושב אזור אילת (5(ב) דורש מוכר שאינו תושב)", "האם המוכר תושב אזור אילת?"),
                 ("--buyer-resident", f.get("buyer_resident"), True, "הקונה אינו עוסק תושב אזור אילת (5(ב))", "האם הקונה עוסק תושב אזור אילת (סעיף 1: יחיד — מגורים קבועים באילת 3 חודשים רצופים; תאגיד — עסק באילת ורישום כעוסק באילת)?"),
                 ("--for-eilat-business", f.get("for_eilat_business"), True, "הרכישה אינה לצורך עסקו של הקונה באזור אילת (5(ב))", "האם הרכישה לצורך עסקו של הקונה באזור אילת?"),
                 ("--zero-invoice-misuse", f.get("zero_invoice_misuse"), False, "הוצגה חשבונית אפס בכניסה לאילת בלי הטובין (5(ב), סיפת התנאי)", "האם תוצג/הוצגה חשבונית אפס בכניסה לאילת בלי שהטובין עם מציג החשבונית?")]
        if sched2 is True and f.get("taxi") is True:
            pass
        elif sched2 is True:        # תוספת שנייה: חריג מונית (5(ב)) — אם לא ידוע, שואלים ולא פוסלים
            conds.append(("--taxi", f.get("taxi"), True, "הטובין בתוספת השנייה והם אינם מונית (5(ב))", "האם הטובין מונית כמשמעותה בתקנות התעבורה?"))
        else:
            conds.append(("--second-schedule", sched2, False, "הטובין בתוספת השנייה (5(ב); חריג רק למונית)", "האם הטובין מפורטים בתוספת השנייה? (התוספת אינה בספרייה — יש לאמת)"))
        res, ref = "zero", "5(ב)"
    elif kind == "sale-in-eilat":                              # 5(ג)
        conds = [("--seller-resident", f.get("seller_resident"), True, "המוכר אינו עוסק תושב אזור אילת (5(ג))", "האם המוכר עוסק תושב אזור אילת?"),
                 ("--goods-in-eilat", f.get("goods_in_eilat"), True, "הטובין אינם מצויים באזור אילת (5(ג))", "האם הטובין מצויים באזור אילת בעת המכירה?"),
                 ("--for-eilat-use", f.get("for_eilat_use"), True, "הטובין אינם לצריכה/שימוש באזור אילת (5(ג))", "האם הטובין לצריכה באזור אילת או לשימוש בו?"),
                 ("--second-schedule", sched2, False, "הטובין בתוספת השנייה — אין פטור (5(ג))", "האם הטובין מפורטים בתוספת השנייה? (התוספת אינה בספרייה — יש לאמת)")]
        res, ref = "exempt", "5(ג)"
    elif kind == "real-estate":                                # 5(ד)
        conds = [("--property-in-eilat", f.get("property_in_eilat"), True, "המקרקעין אינם באזור אילת (5(ד))", "האם המקרקעין מצויים באזור אילת?")]
        if f.get("association") is True:
            conds.append(("--all-association-in-eilat", f.get("all_association_in_eilat"), True, "פעולה באיגוד מקרקעין — לא כל מקרקעי האיגוד באזור אילת (5(ד), סיפא)", "האם כל מקרקעי האיגוד מצויים באזור אילת?"))
        elif f.get("association") is None:
            conds.append(("--association", None, True, "", "האם המכירה היא פעולה באיגוד מקרקעין?"))
        res, ref = "exempt", "5(ד)"
    elif kind == "service":                                    # 5(ה)
        conds = [("--provider-resident", f.get("provider_resident"), True, "נותן השירות אינו תושב אזור אילת (5(ה))", "האם נותן השירות תושב אזור אילת?"),
                 ("--service-in-eilat", f.get("service_in_eilat"), True, "השירות אינו ניתן באזור אילת (5(ה))", "האם השירות ניתן באזור אילת?")]
        rel = f.get("relates_to")
        if rel == "sale":
            conds.append(("--subject-in-eilat", f.get("subject_in_eilat"), True, "שירות המתייחס לעסקת מכר — הנכס אינו באזור אילת (5(ה))", "האם הנכס נושא עסקת המכר מצוי באזור אילת?"))
        elif rel == "event":
            conds.append(("--subject-in-eilat", f.get("subject_in_eilat"), True, "שירות המתייחס לאירוע — האירוע אינו מתקיים באזור אילת (5(ה))", "האם האירוע מתקיים באזור אילת?"))
        res, ref = "exempt", "5(ה)"
    else:
        raise SystemExit(f"סוג עסקה לא מוכר: {kind}")
    fails, missing = _judge(conds)
    v = _verdict(fails, missing)
    return {"status": v, "result": res if v == "yes" else None, "ref": ref, "fails": fails, "missing": missing}


def eilat_credit_calc(year: int, eilat_income: float, other_income: float, months: int, consecutive12, full_year) -> dict:
    """זיכוי תושב אילת — סעיף 11(א),(ב) לחוק אזור סחר חפשי באילת: 10% מהכנסה מיגיעה אישית שהופקה באילת/חבל אילות,
    עד תקרה (tax_data.eilat_law), ולא יותר מהמס על אותה הכנסה כשהיא בשלב הגבוה ביותר בסולם (stacked_tax מעל other_income)."""
    E = DATA["eilat_law"]
    ceil = E["credit_ceiling_by_year"].get(str(year))
    if ceil is None:
        raise SystemExit(f"אין תקרה לשנת {year} ב-tax_data.json (eilat_law.credit_ceiling_by_year) — סעיף 11(ג): הסכום מתואם; יש לאתר את הסכום המתואם")
    missing, notes = [], []
    partial = months < 12 or full_year is False
    eligible = True
    if full_year is None and months >= 12:
        full_year = True
    if partial:
        if consecutive12 is None:
            eligible = None
            missing.append("`--consecutive-12` — האם היה תושב אילת 12 חודשים רצופים לפחות (11(ב))?")
        elif consecutive12 is False:
            eligible = False
        notes.append("11(ב): הזיכוי לתקופת התושבות בלבד. הסעיף אינו קובע אם התקרה מוקטנת יחסית — מוצג חישוב עם תקרה מלאה וחלופה עם תקרה יחסית (חודשים/12); 🟡 יש לאמת.")
    eligible_income = min(eilat_income, ceil)
    yp = year_params(year)
    cap_tax = stacked_tax(other_income, eligible_income, yp["brackets"])
    credit = min(E["credit_rate"] * eligible_income, cap_tax) if eligible else 0.0
    alt = None
    if partial and eligible:
        c2 = ceil * months / 12
        ei2 = min(eilat_income, c2)
        alt = min(E["credit_rate"] * ei2, stacked_tax(other_income, ei2, yp["brackets"]))
    notes.append("11(א): מי שזכאי לזיכוי זה אינו זכאי להנחה לפי סעיף 11 לפקודה. ההכנסה חייבת להיות מיגיעה אישית ושנצמחה/הופקה באזור אילת או חבל אילות — אימות עובדתי.")
    return {"year": year, "ceiling": ceil, "rate": E["credit_rate"], "eilat_income": eilat_income, "eligible_income": eligible_income,
            "cap_tax_top_layer": cap_tax, "eligible": eligible, "credit": credit, "credit_prorated_ceiling": alt,
            "missing": missing, "notes": notes}


def redevelopment_zero_calc(price: float, ceiling: float, rate: float) -> dict:
    """31א(ב): המס על חלק המחיר שאינו עולה על תקרת השווי — בשיעור אפס; העודף חייב בשיעור הרגיל (סעיף 2)."""
    zero_part = min(price, ceiling)
    excess = max(0.0, price - ceiling)
    return {"price": price, "ceiling": ceiling, "zero_part": zero_part, "taxable_part": excess, "vat": excess * rate, "rate": rate}


def redevelopment_ceiling(sold_value, added_rights, v120, v150, additions) -> float | None:
    """תקרת השווי — 49כב(א)(1) לחוק מיסוי מקרקעין: הגבוה מבין (1) 150%×(שווי הנמכרת − זכויות בנייה נוספות), (2) שווי דירה 120 מ"ר, (3) שווי דירה ב-150% משטח הנמכרת (עד 200 מ"ר); בתוספת שכירות/הוצאות."""
    if sold_value is None or v120 is None or v150 is None:
        return None
    return max(1.5 * (sold_value - (added_rights or 0.0)), v120, v150) + additions


def cmd_vat_special(a) -> dict:
    yn = {True: "כן", False: "לא", None: "לא ידוע"}
    rate = a.rate if a.rate is not None else DATA["vat"]["rate"]
    md, res = "", {}
    def facts_md(r, ok_txt, no_txt):
        t = {"yes": ok_txt, "no": no_txt, "unknown": "לא ניתן לקבוע — חסרות עובדות"}[r["status"]]
        s = f"**מסקנה: {t}**"
        if r["fails"]:
            s += "\n\nתנאים שלא מתקיימים:\n" + "\n".join(f"- {x}" for x in r["fails"])
        if r["missing"]:
            s += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {x}" for x in r["missing"])
        return s
    if a.mode == "treatment":
        if a.net is None or a.input_vat is None:
            raise SystemExit("--mode treatment דורש --net ו---input-vat")
        r = vat_treatment_calc(a.net, a.input_vat, rate)
        c = r["cats"]
        rows = [(f"מחיר העסקה (ללא מע\"מ)", ils(a.net)), ("מס תשומות בגין העסקה", ils(a.input_vat)), ("שיעור מע\"מ (סעיף 2)", pct(rate))]
        for k, lbl, ref in (("taxable", "חייב", "סעיף 2"), ("zero", "שיעור אפס", "30(א),(ב)"), ("exempt", "פטור", "31, 41")):
            rows.append((f"**{lbl}** ({ref}) — מס עסקאות / תשומות מנוכות / נטו", f"{ils(c[k]['output_vat'])} / {ils(c[k]['deductible_input'])} / **{ils(c[k]['net_vat'])}**"))
        rows.append(("עלות הפטור מול אפס (תשומות שאינן מנוכות — 41 מול 30(ב))", ils(c["cost_of_exempt_vs_zero"])))
        md = table(rows, "מע\"מ — חייב / אפס / פטור") + "\n\n_נטו שלילי = עודף תשומות (סעיף 39). תשומות מעורבות (עסקאות חייבות ופטורות) — חישוב יחסי, מחוץ לפקודה זו._"
        res = r
    elif a.mode == "zero-service":
        r = zero_service_calc(a.recipient_nonresident, a.recipient_abroad, a.recipient_il_activity, a.dual_beneficiary, a.customs_value,
                              a.il_property, a.reg12a_b_exception, a.visiting_nonresident, a.excluded_service)
        md = "### שיעור אפס לשירות לתושב חוץ — 30(א)(5)\n\n" + facts_md(r, "חל שיעור אפס לפי 30(א)(5) (בכפוף לתיעוד תקנה 12(א): מחיר/דרך תשלום/מטבע בספרים והסכם בכתב)", "אין שיעור אפס לפי 30(א)(5)")
        md += "\n\n_`lookup.py vat 30` ; `lookup.py vat_regs 12א`. פסיקה בעניין 'פעילות בישראל'/מוטב כפול — יש לאמת._"
        res = r
    elif a.mode == "eilat-vat":
        if not a.kind:
            raise SystemExit("--mode eilat-vat דורש --kind")
        f = dict(second_schedule=a.second_schedule, for_eilat_use=a.for_eilat_use, seller_resident=a.seller_resident, buyer_resident=a.buyer_resident,
                 for_eilat_business=a.for_eilat_business, zero_invoice_misuse=a.zero_invoice_misuse, taxi=a.taxi, goods_in_eilat=a.goods_in_eilat,
                 property_in_eilat=a.property_in_eilat, association=a.association, all_association_in_eilat=a.all_association_in_eilat,
                 provider_resident=a.provider_resident, service_in_eilat=a.service_in_eilat, relates_to=a.relates_to, subject_in_eilat=a.subject_in_eilat)
        r = eilat_vat_calc(a.kind, f)
        lbl = {"exempt": "פטור ממע\"מ", "zero": "מע\"מ בשיעור אפס"}.get(r["result"], "")
        md = f"### מע\"מ באילת — סעיף {r['ref']} לחוק אזור סחר חפשי באילת\n\n" + facts_md(r, f"{lbl} (סעיף {r['ref']})", "אין הקלה לפי סעיף 5 — חל הדין הרגיל, בכפוף לצווי סעיף 6 (אינם בספרייה — יש לאמת)")
        if r["result"] == "exempt":
            md += "\n\n_פטור = אין ניכוי תשומות (סעיף 41 לחוק מע\"מ)._"
        elif r["result"] == "zero":
            md += "\n\n_אפס — דינו כחייב; תשומות מנוכות (30(ב) לחוק מע\"מ)._"
        res = r
    elif a.mode == "eilat-credit":
        if a.eilat_income is None:
            raise SystemExit("--mode eilat-credit דורש --eilat-income")
        r = eilat_credit_calc(a.year or DATA_YEAR, a.eilat_income, a.other_income, a.months, a.consecutive_12, a.full_year)
        rows = [("שנה", str(r["year"])), ("תקרת הכנסה (11(א))", ils(r["ceiling"])), ("הכנסה מיגיעה אישית באילת", ils(r["eilat_income"])),
                ("הכנסה זכאית (עד התקרה)", ils(r["eligible_income"])), (f"{pct(r['rate'])} מההכנסה הזכאית", ils(r["rate"] * r["eligible_income"])),
                ("תקרת המס — מס על ההכנסה כשכבה עליונה", ils(r["cap_tax_top_layer"])), ("זכאי", yn[r["eligible"]]),
                ("**זיכוי**", f"**{ils(r['credit'])}**")]
        if r["credit_prorated_ceiling"] is not None:
            rows.append(("חלופה — תקרה יחסית (🟡)", ils(r["credit_prorated_ceiling"])))
        md = table(rows, "זיכוי תושב אילת — סעיף 11 לחוק אזור סחר חפשי באילת")
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
        if r["missing"]:
            md += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing"])
        res = r
    else:  # redevelopment
        ceiling = a.value_ceiling
        if ceiling is None:
            ceiling = redevelopment_ceiling(a.sold_unit_value, a.added_rights_value, a.unit120_value, a.unit150_value, a.ceiling_additions)
        if a.price is None or ceiling is None:
            raise SystemExit("--mode redevelopment דורש --price ובנוסף --value-ceiling או (--sold-unit-value, --unit120-value, --unit150-value)")
        r = redevelopment_zero_calc(a.price, ceiling, rate)
        md = table([("מחיר (ללא מע\"מ)", ils(r["price"])), ("תקרת השווי (49כב(א)(1) לחוק מיסוי מקרקעין)", ils(r["ceiling"])),
                    ("חלק בשיעור אפס (31א(ב))", ils(r["zero_part"])), ("חלק חייב", ils(r["taxable_part"])),
                    (f"**מע\"מ ({pct(rate)})**", f"**{ils(r['vat'])}**")], "פינוי-בינוי — מע\"מ לפי 31א(ב)")
        md += ("\n\n- הנחה: המחיר נקוב ללא מע\"מ. תוספת 'שכירות והוצאות כרוכות' לתקרה (49כב(א)(1), סיפא) — לפי `--ceiling-additions`; אם נוספת בפועל — לאמת עם המנהל. 🟡"
               "\n- מחוץ להיקף: 31א(ב1), (ב2), (ג) ו-31ב (תמ\"א 38 — הוראת שעה עד 31.12.2033).")
        res = r
    return {"result": res, "markdown": md}


# ── D16-F05: ניכוי במקור — תשלום לשירותים/נכסים, לתושב חוץ, דיבידנד לתושב חוץ, קנס 191א ──
def wht_payment_calc(kind, amount, in_kind_cost, books_ok, below_threshold, approved_rate, recipient,
                     certificate, self_liable, significant_12m, nominee_listed, net_agreed,
                     not_withheld, reasonable_excuse) -> dict:
    """חישוב הניכוי במקור בתשלום אחד. השיעורים מ-tax_data.json (withholding_at_source) — כל אחד מקושר לסעיף:
      services:         תקנה 2(א) לתקנות שירותים/נכסים — 20%; 2(ב) — 30% אם לא הוכח ניהול פנקסים והגשת דוחות ואין אישור; 2(ג) שווה כסף;
                        תקנה 3 — הקטנה באישור פקיד שומה (רק הקטנה); חריג סף לפי חוק עסקאות גופים ציבוריים (הסכום אינו בספרייה).
      foreign:          170(א) — יחיד 25 אגורות לכל לירה; חבר בני אדם — 126/127 (127 בוטל; 126(א)); 170(א) — שיעור אחר/פטור באישור; 170(ב).
      foreign-dividend: תקנה 2(ב)(1) — 30% בעל מניות מהותי (במועד הדיבידנד או ב-12 החודשים שקדמו); 2(ב)(2) — 25%; 2(ג) — 25% מניות בחברת רישומים.
      191א:             קנס 15% מן הסכומים שלא נוכו — רק אם לא היה צדק סביר."""
    W = DATA["withholding_at_source"]
    notes, missing = [], []
    r = {"kind": kind, "amount": amount, "rate": None, "statutory_rate": None, "withholding": None, "base": None,
         "net_paid_to_recipient": None, "gross_up": None, "scenarios": None, "fine_191a": None, "exempt_reason": None,
         "notes": notes, "missing_facts": missing}

    def finish(rate, base, statutory=None):
        r["rate"], r["base"], r["statutory_rate"] = rate, base, statutory if statutory is not None else rate
        if net_agreed:
            # אריתמטיקה בלבד (לא הוראת חוק): המשלם נושא במס — הסכום ברוטו = נטו / (1 − שיעור)
            if rate >= 1:
                raise SystemExit("שיעור ניכוי 100% — אין גילום")
            gross = base / (1 - rate)
            r["gross_up"] = gross
            r["base"] = gross
            r["withholding"] = gross * rate
            r["net_paid_to_recipient"] = base
            notes.append("הסכום הוזן כנטו (המשלם נושא במס) — גילום: נטו ÷ (1 − שיעור). זו אריתמטיקה, לא הוראת חוק; "
                         "יש לאמת אם ההסכם והדין מאפשרים גילום ומה בסיס החיוב אצל המקבל.")
        else:
            r["withholding"] = base * rate
            r["net_paid_to_recipient"] = base - r["withholding"]

    def apply_fine():
        if not not_withheld or r["withholding"] is None:
            return
        if reasonable_excuse is None:
            r["fine_191a"] = {"rate": W["non_withholding_fine_191a"], "amount_if_no_excuse": r["withholding"] * W["non_withholding_fine_191a"], "applies": None}
            missing.append("191א: האם היה צדק סביר לאי-הניכוי? (הקנס חל על מי ש'בלי הצדק סביר' לא ניכה)")
        elif reasonable_excuse:
            r["fine_191a"] = {"rate": W["non_withholding_fine_191a"], "amount": 0.0, "applies": False}
        else:
            f = r["withholding"] * W["non_withholding_fine_191a"]
            r["fine_191a"] = {"rate": W["non_withholding_fine_191a"], "amount": f, "applies": True}
        notes.append("191א: 'הסכומים שלא ניכה' פורש כסכומי המס שלא נוכו (לא התשלום ברוטו) — יש לאמת; הקנס נוסף לחבות המס "
                     "(שומה לפי 167), לריבית והפרשי הצמדה, ואינו מחליף אותם; המנהל רשאי להקטין (192).")

    if kind == "services":
        base_cash = amount + (in_kind_cost or 0.0)
        r_2a, r_2b = W["services_or_assets_regs_2a"], W["services_or_assets_regs_2b_no_books_or_approval"]
        if in_kind_cost:
            notes.append("תקנה 2(ג): תשלום בשווה כסף — המשלם קובע את סכום התשלום 'כפי שעלה לו'; פקיד השומה רשאי להגדיל/להקטין.")
        if below_threshold is True:
            r["withholding"], r["exempt_reason"] = 0.0, "תקנה 2(א): תשלום שאינו עולה על הסכום בסעיף 2(ב) לחוק עסקאות גופים ציבוריים — אין ניכוי"
            r["base"] = base_cash
            return r
        if below_threshold is None:
            missing.append("האם התשלום (לנכס/שירות) אינו עולה על הסכום הקבוע בסעיף 2(ב) לחוק עסקאות גופים ציבוריים? הסכום אינו בספרייה — לאמת ברשומות")
        if approved_rate is not None:
            statutory = r_2a if books_ok else r_2b
            if books_ok is None:
                statutory = r_2b
            eff = min(approved_rate, statutory)
            if approved_rate > statutory:
                notes.append(f"שיעור מאושר {pct(approved_rate)} גבוה מהשיעור בתקנה — תקנה 3 מתירה הקטנה בלבד; חושב {pct(eff)}.")
            notes.append("תקנה 3: הקטנה רק באישור בכתב מפקיד השומה — יש לצרף את האישור לתיק; בלעדיו יש לנכות לפי 2(א)/(ב).")
            finish(eff, base_cash, statutory)
        elif books_ok is None:
            r["scenarios"] = {pct(r_2a): base_cash * r_2a, pct(r_2b): base_cash * r_2b}
            missing.append("האם המקבל הוכיח לפקיד השומה ניהול פנקסים קבילים והגשת כל הדוחות, או שיש בידך אישור בכתב על כך? "
                           f"(כן → {pct(r_2a)} לפי 2(א); לא → {pct(r_2b)} לפי 2(ב))")
            r["base"] = base_cash
            r["statutory_rate"] = None
        else:
            finish(r_2a if books_ok else r_2b, base_cash)
        if r["rate"] is not None:
            notes.append("הבסיס לניכוי הוא הסכום שהוזן; האם מע\"מ נכלל בבסיס — לא נקבע בנוסח התקנה, יש לאמת בהוראות רשות המסים.")
        missing.append("האם התשלום הוא 'בעד שירותים או נכסים' כמפורט בצו (תשל\"ז–1977, אינו בספרייה)? שכר עבודה/שכירות/בניה ועוד — תקנות נפרדות")
        apply_fine()
        return r

    if kind == "foreign":
        if self_liable is True:
            r["withholding"], r["exempt_reason"] = 0.0, "170(ב): המשלם אחראי בעצמו לתשלום המס לפי 108–115 — 170(א) אינו חל"
            return r
        if self_liable is None:
            missing.append("170(ב): האם המשלם אחראי בעצמו לתשלום המס על ההכנסה לפי סעיפים 108–115 (מייצג/סוכן)? אם כן — אין ניכוי לפי 170(א)")
        if certificate == "exempt":
            r["withholding"], r["exempt_reason"] = 0.0, "170(א)/תקנה 2(1)–(2): אישור פקיד שומה — מס שולם / פטור מניכוי"
            r["base"] = amount
            notes.append("יש להחזיק את האישור בכתב (תקנה 2(1)–(2) לתקנות תושב חוץ); בלעדיו — ניכוי מלא.")
            return r
        if recipient is None:
            missing.append("האם מקבל התשלום יחיד או חבר בני אדם? (170(א): 25% ליחיד; חבר בני אדם — שיעור 126)")
            r["base"] = amount
            return r
        if recipient == "individual":
            stat = W["foreign_resident_individual_170a"]
            notes.append("170(א): 'מס של 25 אגורות לכל לירה' — ההמרה ל-25% פרשנית.")
        else:
            stat = DATA["corporate"]["corporate_tax_rate"]
            notes.append("170(א): חבר בני אדם — 'שיעור המוטל לפי 126 ו-127'; 127 בוטל (0% משנת 1992), לכן שיעור 126(א).")
        rate = stat
        if approved_rate is not None:
            rate = approved_rate
            notes.append("170(א): 'שיעור אחר שיקבע פקיד השומה בהודעה בכתב' — חובה בידך הודעה בכתב; אמנה לבדה אינה מחליפה אישור (יש לאמת מול תקנות תושב חוץ 2).")
        notes.append("170(א) חל רק על הכנסה שלא נוכה ממנה מס לפי 161/164 — דיבידנד/ריבית/שכירות וכו' בכללי 164; דיבידנד: kind foreign-dividend.")
        notes.append("170(א): 'משלם' כולל מוסד כספי שבאמצעותו משתלמת ההכנסה, אלא אם בידו אישור פקיד שומה הפוטר אותו.")
        notes.append("170(ג): קרן להשקעות במקרקעין המעבירה הכנסה חייבת — שיעור 64א4; אינו מחושב כאן.")
        finish(rate, amount, stat)
        apply_fine()
        return r

    # foreign-dividend
    if nominee_listed is True and significant_12m is True:   # 25% — כתוב בתקנה 2(ג) עצמה (אינו ב-tax_data)
        rate, why = 0.25, "תקנה 2(ג): בעל מניות מהותי בחברה רשומה בבורסה, מניות בחברת רישומים — 25%"
    elif significant_12m is True:
        rate, why = W["foreign_resident_dividend_significant_regs_2b1"], "תקנה 2(ב)(1): בעל מניות מהותי"
        if nominee_listed is None:
            missing.append("תקנה 2(ג): האם החברה רשומה בבורסה והמניות רשומות ומוחזקות בחברת רישומים? (אז 25% במקום 30%)")
    elif significant_12m is False:
        rate, why = W["foreign_resident_dividend_regular_regs_2b2"], "תקנה 2(ב)(2): שאינו בעל מניות מהותי"
    else:
        rate, why = None, None
        missing.append("האם המקבל היה בעל מניות מהותי בחברה במועד קבלת הדיבידנד או במועד כלשהו ב-12 החודשים שקדמו לתשלום? "
                       "(כן → 30% לפי 2(ב)(1); לא → 25% לפי 2(ב)(2))")
        r["scenarios"] = {pct(W["foreign_resident_dividend_significant_regs_2b1"]): amount * W["foreign_resident_dividend_significant_regs_2b1"],
                          pct(W["foreign_resident_dividend_regular_regs_2b2"]): amount * W["foreign_resident_dividend_regular_regs_2b2"]}
        r["base"] = amount
    if rate is not None:
        r["exempt_reason"] = None
        if approved_rate is not None:
            notes.append("שיעור מופחת (אמנה/אישור): נדרש אישור בכתב מפקיד השומה — בסיס הסמכות (תקנות אישור בדבר ניכוי במקור, התשמ\"א–1980) אינו בספרייה; יש לאמת. "
                         "לא נקבע בתקנה 2(ב) סעיף מקביל ל-2(א)(3) (שיעור מוגבל) לתושב חוץ.")
            r["note_applied_rate"] = why
            rate_eff = approved_rate
        else:
            rate_eff = rate
        notes.append(why)
        finish(rate_eff, amount, rate)
        apply_fine()
    notes.append("'בעל מניות מהותי' — הגדרה בסעיף 88: 10% לפחות באמצעי שליטה, לבד או יחד עם אחר; יש לאמת בעובדות. הנוסח המשולב של תקנה 2(ב)(1) מכיל שגיאת כתיב ('הדיבדנד').")
    notes.append("מס יסף (121ב) אינו חלק מהניכוי במקור לפי התקנות שנקראו; ניכוי המס ממקבל תושב חוץ אינו סוף הדרך — יש לבדוק אמנה ודיווח (0856).")
    return r


def cmd_wht_payment(a) -> dict:
    r = wht_payment_calc(a.kind, a.amount, a.in_kind_cost, a.books_ok, a.below_threshold, a.approved_rate, a.recipient,
                         a.certificate, a.self_liable, a.significant_12m, a.nominee_listed, a.net_agreed,
                         a.not_withheld, a.reasonable_excuse)
    titles = {"services": "ניכוי במקור — תשלום בעד שירותים/נכסים (תקנות 2–3)",
              "foreign": "ניכוי במקור — תשלום לתושב חוץ (170)",
              "foreign-dividend": "ניכוי במקור — דיבידנד לתושב חוץ (תקנה 2(ב))"}
    rows = [("סכום התשלום שהוזן" + (" (נטו)" if a.net_agreed else ""), ils(r["amount"]))]
    if r["exempt_reason"]:
        rows.append(("**ניכוי**", f"**0 ₪ — {r['exempt_reason']}**"))
    elif r["withholding"] is not None:
        rows += [("בסיס לניכוי", ils(r["base"])), ("שיעור ניכוי", pct(r["rate"])), ("**מס לנכות**", f"**{ils(r['withholding'])}**"),
                 ("סכום נטו למקבל", ils(r["net_paid_to_recipient"]))]
        if r["statutory_rate"] is not None and r["statutory_rate"] != r["rate"]:
            rows.append(("שיעור לפי הדין ללא אישור", pct(r["statutory_rate"])))
    elif r["scenarios"]:
        rows += [(f"אם ינוכה {k}", ils(v)) for k, v in r["scenarios"].items()]
    if r["fine_191a"]:
        f = r["fine_191a"]
        rows.append(("קנס 191א (" + pct(f["rate"]) + " מהמס שלא נוכה)",
                     ils(f["amount"]) if "amount" in f else f"{ils(f['amount_if_no_excuse'])} (אם לא היה צדק סביר)"))
    md = table(rows, titles[a.kind])
    if r["notes"]:
        md += "\n\n" + "\n".join(f"- {n}" for n in r["notes"])
    if r["missing_facts"]:
        md += "\n\n**עובדות חסרות — יש לשאול את הלקוח (אין לנחש):**\n" + "\n".join(f"- {m}" for m in r["missing_facts"])
    md += "\n\n_`lookup.py ordinance 164|170|191א` · `lookup.py services_wht_regs 2` · `lookup.py interest_dividend_wht_regs 2`. חקיקת משנה — לאמת מול רשומות. מועד העברה: ראו procedures-and-disputes.md._"
    return {"result": r, "markdown": md}


# ── CLI ──────────────────────────────────────────────────────────────────
# ── חוק המלאכים (חוק לעידוד תעשייה עתירת ידע (הוראת שעה), התשפ"ג–2023) — D24-F05 ──
_ANGELS = DATA["angels_law"]


def _add_months(d: date, m: int) -> date:
    """הוספת/הפחתת חודשים קלנדריים; יום החודש נחתך לסוף החודש (אריתמטיקה, לא הוראת חוק)."""
    y, mo = divmod(d.year * 12 + (d.month - 1) + m, 12)
    mo += 1
    dim = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1]
    return date(y, mo, min(d.day, dim))


def _angels_rate(a) -> tuple[float, str]:
    """2(ג): 'שיעור המס על רווח הון ... אילו היה מוכר ברווח את המניות' (חלק ה'): 91(ב)(1) — 25%; בעל מניות מהותי (88) — 30%."""
    if a.significant:
        return IT["passive_income_rates"]["capital_gain_real_significant_shareholder"], "30% (בעל מניות מהותי — 91(ב)(2))"
    return IT["passive_income_rates"]["capital_gain_real_regular"], "25% (91(ב)(1))"


def _parse_angel_inv(raw: str) -> dict:
    """AMOUNT:DATE[:PRIOR] — השקעה במזומן; PRIOR = השקעות קודמות באותה חברה (שלו/קרוביו) שנוכו/זוכו."""
    parts = raw.split(":")
    if len(parts) not in (2, 3):
        raise SystemExit(f"--inv '{raw}' — פורמט AMOUNT:DATE[:PRIOR]")
    try:
        amt = float(parts[0]); prior = float(parts[2]) if len(parts) == 3 else 0.0
    except ValueError:
        raise SystemExit(f"--inv '{raw}' — סכום לא תקין")
    if amt < 0 or prior < 0:
        raise SystemExit(f"--inv '{raw}' — סכומים אינם יכולים להיות שליליים")
    return {"amount": amt, "date": parse_date(parts[1]), "prior": prior}


def cmd_angels(a) -> dict:
    """חוק המלאכים: --mode credit = זיכוי ממס למשקיע מלאך (סעיף 2); --mode rollover = ניכוי השקעה מתמורת מכירה מזכה (סעיף 3).
    הסכומים והחלונות מ-tax_data.json['angels_law'] (מאומתים בנוסח); התנאים העובדתיים (חברת מו"פ, אישור רו"ח, קרבה) — קלט/שאלות, לא ניחוש."""
    P = _ANGELS
    start, end = parse_date(P["temporary_period_start"]), parse_date(P["temporary_period_end"])
    rate, rate_txt = _angels_rate(a)
    invs = [_parse_angel_inv(r) for r in a.inv]
    warns, missing = [], []
    for v in invs:
        if not (start <= v["date"] <= end):
            warns.append(f"השקעה {v['date']} מחוץ לתקופת הוראת השעה {start}–{end} (1(א); 2(ב)(1)) — אינה מזכה; הנוסח שבספרייה אינו כולל הארכה — לאמת ברשומות")
    if a.mode == "credit":
        cap_const = P["s2_max_investment_per_rd_company"]
        rows_inv, tot_q, tot_credit, tot_surtax_add = [], 0.0, 0.0, 0.0
        cum_prev = 0.0                                                      # השקעות קודמות באותה קריאה — מניחים אותה חברת מו"פ (לחברות שונות: להריץ בנפרד)
        for v in invs:
            q = max(0.0, v["amount"] - a.received)                          # 2(ו): סכומים שהתקבלו מהחברה מופחתים מההשקעה המזכה
            if not (start <= v["date"] <= end):
                q = 0.0                                                     # 2(ב)(1): רק השקעה בתקופת הוראת השעה מזכה
            mx = max(0.0, cap_const - v["prior"] - cum_prev)                # 2(ג) "סכום ההשקעה המרבי": 4 מ' פחות השקעות קודמות (כולל קודמות באותה קריאה)
            base = min(q, mx)                                               # 2(ג): הנמוך מבין ההשקעה המזכה והמרבית
            credit = base * rate                                            # 2(ג): × שיעור מס רווח הון
            cum_prev += base
            v["q"], v["max"], v["base"], v["credit"] = q, mx, base, credit
            tot_q += q; tot_credit += credit
            hold_end = _add_months(v["date"], 12 * P["s2_holding_years_from_investment"])   # 2(א) "תקופת ההטבה": מתחילת שנת ההשקעה עד תום 3 שנים
            v["hold_from"], v["hold_to"] = f"{v['date'].year}-01-01", str(hold_end)
            v["notice_year"] = v["date"].year + 1                           # 2(ב)(7): הודעה בדוח שנת המס הראשונה שלאחר שנת ההשקעה
            rows_inv.append(v)
        surtax_tax = None
        if a.taxable_income is not None:
            yr = invs[0]["date"].year if invs else None
            sf = surtax_full_calc(a.taxable_income, a.capital_income, yr)
            surtax_tax = sf["surtax"]
        elif a.surtax_paid is not None:
            surtax_tax = a.surtax_paid
        if surtax_tax is not None and tot_q > 0:
            tot_surtax_add = min(tot_q * rate, surtax_tax)                  # 2(ג) סיפא: תוספת — הנמוך מבין ההשקעה×שיעור לבין מס היסף לפי 121ב
        total = tot_credit + tot_surtax_add
        used = total if a.tax_available is None else min(total, max(0.0, a.tax_available))
        rows = [("שיעור מס רווח הון שהוחל", rate_txt),
                ("סכום ההשקעה המזכה (אחרי 2(ו))", ils(tot_q)),
                ("זיכוי בסיסי — 2(ג) רישא", ils(tot_credit)),
                ("תוספת בשל מס יסף — 2(ג) סיפא", ils(tot_surtax_add) if surtax_tax is not None else "לא חושב (לא הוזן מס יסף/הכנסה)"),
                ("**סה\"כ זיכוי ממס**", f"**{ils(total)}**")]
        if a.tax_available is not None:
            rows += [("מנוצל בשנת ההשקעה", ils(used)), ("מועבר לשנים הבאות — 2(ד)", ils(total - used))]
        md = [table(rows, "זיכוי ממס למשקיע מלאך — חוק המלאכים סעיף 2"), "", "**לפי השקעה:**", "",
              "| השקעה | מזכה (2(ו)) | תקרה 2(ג) | בסיס | זיכוי | תקופת הטבה 2(א) | הודעה בדוח שנת (2(ב)(7)) |", "|---|---|---|---|---|---|---|"]
        md += [f"| {ils(v['amount'])} ב-{v['date']} | {ils(v['q'])} | {ils(v['max'])} | {ils(v['base'])} | {ils(v['credit'])} | {v['hold_from']} עד {v['hold_to']} | {v['notice_year']} |" for v in rows_inv]
        md += ["", "**הנחות ומגבלות:**",
               "- 2(ג) סיפא: התוספת לפי 121ב חושבה כהנמוך מבין (ההשקעה המזכה × שיעור) לבין מס היסף בפועל; הנוסח מפנה ל'סכום ההשקעה המזכה' ולא ל'סכום המרבי' — לאמת פרשנות מול הנוסח הרשמי.",
               "- במכירת המניות: המחיר המקורי מופחת בסכום ההשקעה שזוכתה (2(ה)); הפרת תנאי (החזקה ישירה 3 שנים, תנאי חברת המו\"פ, 2(ח)) — ביטול הזיכוי למפרע + הפרשי הצמדה וריבית.",
               "- אין החזר מס: זיכוי עודף מועבר בלבד (2(ד)). אין כפל הטבה עם סעיף 3 לאותה השקעה (סעיף 4: בחירה אחת, ללא חזרה)."] + [f"- {w}" for w in warns]
        missing = ["האם החברה 'חברת מו\"פ' ביום ההשקעה והאם יש אישור רו\"ח (2(ב)(2), הגדרה בסעיף 1(א)) — לא ניחשנו",
                   "האם המשקיע (או קרוב) היה 'קרוב' של החברה מהתאגדותה עד ההשקעה (2(ב)(4))",
                   "האם ההשקעה שולמה במזומן במלואה והמניות הוקצו בתקופת הוראת השעה (2(ב)(1))",
                   "האם יש מטרה עיקרית של הימנעות ממס (2(ב)(3))"]
        if not a.significant:
            missing.append("האם המשקיע בעל מניות מהותי (30%) או רגיל (25%) — הונח רגיל")
        if all(v['prior'] == 0 for v in invs):
            missing.append("השקעות קודמות של המשקיע/קרוביו באותה חברה שזוכו/נוכו (מפחיתות את תקרת 4 מ' — 2(ג)) — 0 הוזן")
        if surtax_tax is None:
            missing.append("האם המשקיע חייב במס יסף (121ב) בשנת ההשקעה — לא הוזן")
        if a.tax_available is None:
            missing.append("מס שוטף צפוי להיוותר בשנת ההשקעה, לבחינת ניצול מול העברה (2(ד))")
        res = {"mode": "credit", "rate": rate, "qualifying": tot_q, "basic_credit": tot_credit, "surtax_addition": tot_surtax_add,
               "credit_total": total, "used": used, "carried_forward": total - used, "investments": [{k: (str(x) if isinstance(x, date) else x) for k, x in v.items()} for v in rows_inv]}
    else:
        if not a.signing_date:
            raise SystemExit("--mode rollover דורש --signing-date (יום חתימת הסכם המכירה המזכה — 3(א))")
        if a.real_gain is None:
            raise SystemExit("--mode rollover דורש --real-gain (רווח ההון הריאלי ממכירה מזכה — 3(ג))")
        sign = parse_date(a.signing_date)
        if not (start <= sign <= end):
            warns.append(f"יום החתימה {sign} מחוץ לתקופת הוראת השעה {start}–{end} — אינה 'מכירה מזכה' (3(א))")
        lo = _add_months(sign, -P["s3_window_months_before_signing"])      # 3(ב): 4 חודשים לפני
        hi = _add_months(sign, P["s3_window_months_after_signing"])        # 3(ב): 12 חודשים אחרי
        pool = max(0.0, a.real_gain)                                        # 3(ג): סך הניכוי ≤ רווח ההון הריאלי
        rows_inv, tot_ded = [], 0.0
        cum_prev = 0.0                                                      # מניחים אותה חברת מו"פ לכל ה-inv בקריאה
        for v in invs:
            in_win = lo <= v["date"] <= hi
            cap = max(0.0, P["s3_max_investment_per_rd_company"] - v["prior"] - cum_prev)   # 3(ג)(2): 5.5 מ' פחות קודמות
            per = min(v["amount"], cap)                                     # 3(ג): הנמוך מבין המזומן ל-5.5 מ'
            ded = min(per, pool) if in_win else 0.0
            cum_prev += ded
            pool -= ded; tot_ded += ded
            v.update({"in_window": in_win, "per_cap": per, "deduction": ded, "min_hold_until": str(_add_months(v["date"], P["s3_min_holding_months"]))})
            rows_inv.append(v)
            if not in_win:
                warns.append(f"השקעה {v['date']} מחוץ לחלון {lo}–{hi} (3(ב)) — לא מזכה בניכוי")
        deferred_tax = tot_ded * rate
        rows = [("שיעור מס רווח הון", rate_txt), ("רווח הון ריאלי ממכירה מזכה", ils(a.real_gain)),
                ("חלון השקעה (3(ב))", f"{lo} עד {hi}"), ("**סכום השקעה מוטב (ניכוי מהתמורה)**", f"**{ils(tot_ded)}**"),
                ("מס שנדחה (הערכה: ניכוי × שיעור; ללא מס יסף)", ils(deferred_tax)),
                ("יתרת רווח ריאלי חייב עכשיו", ils(max(0.0, a.real_gain - tot_ded)))]
        md = [table(rows, "ניכוי השקעה ממכירה מזכה (רולאובר) — חוק המלאכים סעיף 3"), "", "**לפי השקעה:**", "",
              "| השקעה | בחלון | מוטב לפי 3(ג) | ניכוי בפועל | החזקה מינימלית עד (3(ב)) |", "|---|---|---|---|---|"]
        md += [f"| {ils(v['amount'])} ב-{v['date']} | {'כן' if v['in_window'] else 'לא'} | {ils(v['per_cap'])} | {ils(v['deduction'])} | {v['min_hold_until']} |" for v in rows_inv]
        md += ["", "**הנחות ומגבלות:**",
               "- זו דחייה, לא פטור: המחיר המקורי של המניות המוקצות מופחת ברווח הריאלי שלא חויב (3(ב)); מכירה לקרוב — החזקה כל תקופת ההטבה לפי סעיף 2.",
               "- הרווח הריאלי (--real-gain) הוא קלט — חישובו (תמורה, מחיר מקורי, סכום אינפלציוני) נעשה בנפרד (capital-gain / securities-sale).",
               "- 3(ה): תמורה שלא שולמה תוך 30 ימים — פקיד שומה רשאי לאשר התחלת חלון 12 החודשים ביום התשלום (לא מחושב).",
               "- הניכוי ליחיד בלבד (3(ב)); מס היסף (121ב) אינו מחושב כאן — הקטנת הרווח עשויה להפחית גם אותו."] + [f"- {w}" for w in warns]
        missing = ["האם המוכר יחיד, והאם החברה הנמכרת 'חברה מועדפת בעלת מפעל טכנולוגי' (3(א)) — לא ניחשנו",
                   "האם החברה המושקעת 'חברת מו\"פ' ומתקיימים 2(ב)(1)–(4) (אישור רו\"ח, אי-קרבה, מזומן) — לא ניחשנו",
                   "יום חתימת ההסכם המדויק ומועדי התשלום בפועל",
                   "השקעות קודמות של המשקיע/קרוביו באותה חברה שהוטבו (מפחיתות את תקרת 5.5 מ' — 3(ג)(2))",
                   "האם ההשקעה נבחרה גם לזיכוי לפי סעיף 2 (אין כפל — סעיף 4, לאמת נוסח)"]
        res = {"mode": "rollover", "rate": rate, "real_gain": a.real_gain, "window_from": str(lo), "window_to": str(hi),
               "deduction_total": tot_ded, "tax_deferred_estimate": deferred_tax, "taxable_now": max(0.0, a.real_gain - tot_ded),
               "investments": [{k: (str(x) if isinstance(x, date) else x) for k, x in v.items()} for v in rows_inv]}
    md += ["", "**עובדות חסרות — שאל את המשתמש (לא לנחש):**"] + [f"- {m}" for m in missing]
    return {"result": res, "markdown": "\n".join(md)}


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
    p.add_argument("--non-labor-income", type=NONNEG, default=0.0, help="הכנסה חייבת שאינה מיגיעה אישית (שכירות וכד'), נערמת מעל --income — 121(א)")
    p.add_argument("--age60", action="store_true", help="יחיד בן 60+: שיעורים מופחתים גם על הכנסה שאינה מיגיעה אישית (121(ב)(1))")
    p.add_argument("--no-valid-books", action="store_true", help="לא נוהלו פנקסים קבילים — שיעורים מופחתים לא חלים (121(ב)(2)); כל ההכנסה כולל --non-labor-income")
    year_arg(p, "נתמכות 2023–2027 (ברירת מחדל: 2026)")
    p.set_defaults(fn=cmd_income_tax)

    p = sub.add_parser("ni"); p.add_argument("--income", type=NONNEG, required=True)
    p.add_argument("--type", choices=["employee", "controlling", "self-employed"], default="employee",
                   help="controlling = בעל שליטה בחברת מעטים (שיעורי טור 2 בלוח ב\"ל)")
    p.add_argument("--annual", action="store_true", help="ההכנסה שהוזנה היא שנתית")
    year_arg(p, "נתוני 2026 בלבד — שנה אחרת מדפיסה אזהרה")
    p.set_defaults(fn=cmd_ni)

    p = sub.add_parser("ni-nonworker", help="ב\"ל ובריאות למי שאינו עובד ואינו עובד עצמאי (345(א), 348(א1),(ב), 351(ב),(ג); בריאות 14(ג)(2),(ה))")
    p.add_argument("--income", type=NONNEG, required=True, help="הכנסה חייבת בדמי ביטוח (345(א)) — ללא הכנסות פטורות לפי 350")
    p.add_argument("--annual", action="store_true", help="ההכנסה שהוזנה היא שנתית")
    p.add_argument("--exempt-income", type=NONNEG, default=0.0, help="הכנסה פטורה לפי 350 — להצגה בלבד, אינה נכללת בחישוב")
    p.add_argument("--status", choices=["regular", "retirement-age", "old-age-pension", "old-age-pension-supplement"], default="regular",
                   help="retirement-age = הגיע לגיל פרישה וטרם קצבה (351(ג)); old-age-pension = קצבת אזרח ותיק / גבר 70 / אישה לפי לוח א'1 (351(ב), 14(ה)(2)); -supplement = בצירוף השלמת הכנסה (14(ה)(1))")
    p.add_argument("--spouse-pension", action="store_true", help="old-age-pension: תוספת בן זוג / לבן הזוג קצבה (14(ה)(2) — 340 ₪)")
    p.add_argument("--income-from-work", action="store_true", help="ההכנסה היא מעבודה — סעיף 348(א1) ('צוק') אינו חל")
    p.add_argument("--average-wage", type=POS, default=None, help="השכר הממוצע החודשי (ברירת מחדל: ערך 2026 מ-tax_data — לאמת מול ב\"ל)")
    year_arg(p, "2026 (ברירת מחדל) / 2027 (הנוסח הקבוע, ללא פירוט ענפים)")
    p.set_defaults(fn=cmd_ni_nonworker)

    p = sub.add_parser("purchase-tax"); p.add_argument("--price", type=NONNEG, required=True)
    p.add_argument("--type", choices=["single", "additional"], default="single")
    p.add_argument("--date", default=None, help="יום המכירה (חתימת החוזה) YYYY-MM-DD או DD.MM.YYYY; ברירת מחדל — היום (מודפס הכלל שהוחל)")
    p.add_argument("--assume-extended", action="store_true", help="להניח שהוראת השעה (8%%/10%%) הוארכה")
    p.set_defaults(fn=cmd_purchase_tax)

    p = sub.add_parser("purchase-tax-special", help="מס רכישה — לא דירה / עולה (12, 12א) / ללא תמורה לקרוב (20, 21)")
    p.add_argument("--kind", choices=["non-residential", "oleh-business", "oleh-apartment", "gift"], required=True)
    p.add_argument("--price", type=NONNEG, required=True)
    p.add_argument("--date", default=None, help="יום המכירה (חתימת החוזה); ברירת מחדל — היום (מודפס)")
    p.add_argument("--apt-type", choices=["single", "additional", "non-residential"], default=None, help="gift: סיווג הנכס אצל המקבל")
    p.add_argument("--land-with-plan", action="store_true", help="non-residential: קרקע עם תכנית המתירה דירה — החזר שישית מותנה (2(1א))")
    p.add_argument("--spouse-cohabiting", action="store_true", help="gift: דירת מגורים לבן זוג המתגורר עמו בדירה (תקנה 21)")
    p.add_argument("--entry-date", default=None, help="oleh-*: תאריך כניסה לישראל לראשונה (חלון 12(ב))")
    p.set_defaults(fn=cmd_purchase_tax_special)

    p = sub.add_parser("re-objection", help="ציר זמן השגה/ערר במיסוי מקרקעין (87, 88)")
    p.add_argument("--served", required=True, help="יום שנמסרה הודעת השומה")
    p.add_argument("--filed", default=None, help="יום שנמסרה/הוגשה ההשגה")
    p.add_argument("--docs-complete", default=None, help="יום שאישר המנהל כי הומצאו כל המסמכים (87(ד))")
    p.add_argument("--sec82", action="store_true", help="שומה לפי סעיף 82 (מבלי שהוגשה הצהרה) — 87(ב),(ה)")
    p.add_argument("--declaration", default=None, help="sec82: יום קבלת ההצהרה המפורטת")
    p.add_argument("--decision-served", default=None, help="יום שנמסרה החלטת המנהל (88)")
    p.set_defaults(fn=cmd_re_objection)

    p = sub.add_parser("re-exemption", help="פטור ממס שבח בדירת מגורים: דירה יחידה 49ב(2), ירושה 49ב(5)/(6), חד-פעמי 49ה, מתנה 49ו, תקרה 49א(א1), זכויות בנייה 49ז")
    TRIR = argparse.BooleanOptionalAction
    p.add_argument("--route", choices=["single", "inherit", "inherit-public", "onetime"], required=True)
    p.add_argument("--sale-value", type=NONNEG, required=True, help="שווי המכירה (onetime: שווי הדירה הראשונה הנמכרת)")
    p.add_argument("--sale-date", default=None, help="יום המכירה")
    p.add_argument("--gain", type=SIGNED, default=None, help="שבח מחושב (calc.py shevach) — יוכפל ביחס החלק החייב")
    for f_, h_ in (("resident", "49א(א): המוכר תושב ישראל (--no-resident = תושב חוץ)"), ("foreign-cert", "49א(א): תושב חוץ המציא אישור שלטונות המס שאין לו דירה"),
                   ("all-rights", "49א(א): נמכרות כל זכויות המוכר בדירה"), ("request-in-declaration", "49א(א): הוגשה/תוגש בקשה במועד הצהרת 73"),
                   ("qualifying", "דירת מגורים מזכה (סעיף 1)"), ("received-by-gift", "49ו: הדירה (או 50%% ממחירה) התקבלה במתנה"),
                   ("lived-regularly", "49ו: שימשה דרך קבע למגורי המוכר"), ("prior-49g-applied", "single: חזקת 49ג כבר הוחלה במכירה פטורה אחרת (סיפת 49ב(2))"),
                   ("decedent-exempt", "inherit*: אילו מכר המוריש בחייו — היה פטור"), ("public-institution", "inherit-public: המוכר מוסד ציבורי"),
                   ("pi-annual-report", "inherit-public: דין וחשבון שנתי"), ("pi-proceeds-used", "inherit-public: כל התמורה למטרות ציבוריות באישור רו\"ח"),
                   ("pi-will-specified", "inherit-public: שימוש מוגדר בצוואה"), ("additional-exempt", "onetime: מכירת הנוספת פטורה"),
                   ("used-before", "onetime: ניצל פטור 49ה בעבר (49ה(ב))"), ("pre1997", "49ז(א)(3): בנייתה הסתיימה ונרכשה לפני 1.4.1997")):
        p.add_argument("--" + f_, action=TRIR, default=None, help=h_)
    p.add_argument("--dwelling-since", default=None, help="single: היום שבו הדירה הפכה לדירת מגורים (18 חודשים — 49ב(2))")
    p.add_argument("--last-exempt-sale", default=None, help="single: יום מכירת דירה אחרת בפטור 49ב(2), או none")
    p.add_argument("--other-dwellings", default=None, help="single: none | replacement=DATE,protected,share=F,inh-share=F,inherited-49b5,assoc=F,assoc-inh=F,other (49ג, 49ד)")
    p.add_argument("--heir-relation", choices=["spouse", "descendant", "descendant-spouse", "other"], default=None)
    p.add_argument("--decedent-dwellings", type=int, default=None, help="inherit*: מספר דירות המגורים של המוריש לפני הפטירה")
    p.add_argument("--death-date", default=None, help="inherit*: יום הפטירה (26, 37)")
    p.add_argument("--additional-value", type=NONNEG, default=None, help="onetime: שווי הדירה הנוספת")
    p.add_argument("--additional-count", type=int, default=None, help="onetime: מספר דירות נוספות בבעלות במועד המכירה (ללא החלופית)")
    p.add_argument("--additional-sale-date", default=None); p.add_argument("--replacement-price", type=NONNEG, default=None)
    p.add_argument("--replacement-date", default=None)
    p.add_argument("--value-without-rights", type=NONNEG, default=None, help="49ז(א)(1): סכום שווי הדירה ללא זכויות בנייה נוספות")
    p.add_argument("--seller-share", type=RATE, default=1.0, help="49ז(א1): חלק המוכר בדירה (ברירת מחדל 1)")
    p.add_argument("--owner-since", default=None, help="49ו: יום שנעשה בעל הדירה"); p.add_argument("--lived-since", default=None)
    p.add_argument("--birth-date", default=None, help="49ו(ב): תאריך לידת המוכר"); p.add_argument("--spouse-birth-date", default=None, help="49ו(ג)(2)")
    p.set_defaults(fn=cmd_re_exemption)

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
    p.add_argument("--by-months", action="store_true",
                   help="חלוקה לינארית לפי חודשים קלנדריים במקום ימים (סעיף 47 אינו קובע יחידה; ברירת מחדל — ימים)")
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

    p = sub.add_parser("retirement-grant", help="מענק פרישה/מוות: פטור 9(7א) + מס עם/בלי פריסה 8(ג)(3)")
    p.add_argument("--grant", type=NONNEG, required=True, help="מענק ברוטו")
    p.add_argument("--years", type=NONNEG, required=True, help="שנות עבודה אצל המעביד (אפשר חלקי שנה)")
    p.add_argument("--last-salary", type=NONNEG, required=True, help="משכורת אחרונה חודשית (מלאה)")
    p.add_argument("--type", choices=["retirement", "death"], default="retirement", help="retirement — 9(7א)(א); death — 9(7א)(ב) (שתי משכורות לשנה)")
    p.add_argument("--other-income", type=NONNEG, default=0.0, help="הכנסה חייבת אחרת שנתית (בכל שנת פריסה — הנחה)")
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--discretionary-exempt", type=NONNEG, default=0.0, help="פטור עודף שאישר המנהל בפועל (9(7א)(א)(1)) — אם אין החלטה, 0")
    p.add_argument("--spread-years", type=NONNEG, default=None, help="מספר שנות פריסה (1–6); ברירת מחדל: המרבי לפי 8(ג)(3)")
    year_arg(p, "תקרות 9(7א): 2023–2027; מדרגות 2023–2027")
    p.set_defaults(fn=cmd_retirement_grant)

    p = sub.add_parser("capital-gain"); p.add_argument("--gain", type=SIGNED, required=True, help="רווח (או הפסד — שלילי)")
    p.add_argument("--significant", action="store_true")
    p.add_argument("--other-income", type=NONNEG, default=0.0, help="הכנסה חייבת אחרת באותה שנה (למס יסף)")
    p.add_argument("--unlinked-bond", action="store_true", help="אג\"ח/נע\"מ/מילווה/הלוואה לא צמודים — 91(ב)(3): 15%%/20%%")
    p.add_argument("--age60", action="store_true", help="יחיד בן 60+ — מדרגות 121(ב)(1) על רווח ההון כשלב הגבוה, עד התקרה (91(ב)(1))")
    year_arg(p, "סף מס יסף 2023–2027")
    p.set_defaults(fn=cmd_capital_gain)

    p = sub.add_parser("crypto-gain", help="נכס דיגיטלי/קריפטו: רווח ריאלי, סכום אינפלציוני, חלוקה לפני 2012, קיזוז הפסדים, מועד דוח 30 יום (88, 91, 92)")
    p.add_argument("--lot", action="append", required=True, help="COST:PROCEEDS:BUY_DATE:SELL_DATE (חוזר; הפסד = תמורה < עלות)")
    p.add_argument("--carry-loss", type=NONNEG, default=0.0, help="הפסד הון מועבר משנים קודמות שדווח (92(ב))")
    p.add_argument("--other-income", type=NONNEG, default=0.0, help="הכנסה חייבת אחרת באותה שנה (למס יסף)")
    year_arg(p, "סף מס יסף 2023–2027")
    p.set_defaults(fn=cmd_crypto_gain)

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

    p = sub.add_parser("procedures-timeline", help="ציר זמן שומה/השגה/ערעור/התיישנות: 145(א)(2),(2א),(3),(ב); 147; 150; 152(ג); 153+תקנה 2; 238; חוק ההתיישנות 5")
    TRI = argparse.BooleanOptionalAction
    p.add_argument("--filing-date", default=None, help="מועד מסירת הדוח לפי 131 (שנת ההגשה קובעת את המניין)")
    p.add_argument("--no-report", action="store_true", help="לא הוגש דוח — שומה לפי 145(ב)")
    p.add_argument("--assessment-date", default=None, help="no-report: יום השומה לפי 145(ב) (147(א)(1): שש שנים)")
    p.add_argument("--served", default=None, help="יום המצאת הודעת השומה בפועל (ביד)")
    p.add_argument("--mailed", default=None, help="יום משלוח הודעת השומה בדואר רשום (238(א): המצאה ביום הששי שלאחריו)")
    p.add_argument("--objection-filed", default=None, help="יום הגשת ההשגה (או הדוח, בשומה לפי 145(ב))")
    p.add_argument("--order-served", default=None, help="יום המצאת צו/החלטת פקיד השומה לפי 152(ב)")
    p.add_argument("--order-mailed", default=None, help="יום משלוח הצו בדואר רשום")
    p.add_argument("--conviction-date", default=None, help="יום הרשעה / תשלום כופר (147(א)(2))")
    p.add_argument("--officer-used-145a2", action=TRI, default=None, help="פקיד השומה הפעיל את 145(א)(2) (--no-... = השומה העצמית נשארה) — 147(א)(3)")
    p.add_argument("--cause-date", default=None, help="יום לידת עילת התובענה (חוק ההתיישנות 6)")
    p.add_argument("--land", choices=["none", "land", "land-settled"], default=None, help="5 לחוק ההתיישנות: שאינו מקרקעין (7) / מקרקעין (15) / מקרקעין שנרשמו לאחר סידור זכות קנין (25)")
    p.set_defaults(fn=cmd_procedures_timeline)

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
    p.add_argument("--rate", type=RATE, default=None, help="שיעור שווי שימוש אם שונה מ-2.48%% (למשל 0.026 — תקנה 2(א))")
    year_arg(p, "נתוני 2026 בלבד — שנה אחרת מדפיסה אזהרה")
    p.set_defaults(fn=cmd_car)

    p = sub.add_parser("pension", help="הפקדה לפנסיה — עצמאי (47, 45א; מבחן עמית מוטב)")
    p.add_argument("--income", type=NONNEG, required=True, help="סך ההכנסה החייבת לפני ניכוי 47/47א")
    p.add_argument("--deposit", type=NONNEG, required=True, help="הפקדות היחיד לקופת גמל לקצבה בשנה")
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--business-income", type=NONNEG, default=None, help="הכנסה מעסק/משלח יד (ל-45א(ו)); ברירת מחדל — income פחות insured")
    p.add_argument("--insured-income", type=NONNEG, default=0.0, help="הכנסה מבוטחת — שכר שבעדו הפקיד מעסיק לקצבה (47(א)(4))")
    p.add_argument("--employer-deposits", type=NONNEG, default=0.0, help="הפקדות מעסיק לקצבה בעדך — נספרות במבחן עמית מוטב 47(א)(7)")
    p.add_argument("--disability-deducted", action="store_true", help="נוכה ביטוח אובדן כושר לפי 32(14)(ב) — אין 0.5%% לפי 45א(ו)")
    p.add_argument("--mutav-threshold", type=POS, default=None, help="16%% מהשכר הממוצע השנתי לשנה שאינה בנתונים")
    year_arg(p, "הכנסה מזכה ורצפת זיכוי 2023–2027; סף עמית מוטב 2023–2026; מדרגות 2023–2027")
    p.set_defaults(fn=cmd_pension)

    p = sub.add_parser("retained", help="תוספת 2%% על רווחים שלא חולקו (81ב)")
    p.add_argument("--accumulated", type=NONNEG, required=True, help="רווחים נצברים (77(א)) בתום השנה הקודמת — ברוטו, לפני הפחתת רווחים פטורים; הפטורים מוזנים ב---exempt-profits והכלי מפחית אותם בעצמו")
    p.add_argument("--expenses", type=NONNEG, default=0.0); p.add_argument("--avg-expenses", type=NONNEG, default=0.0)
    p.add_argument("--net-assets", type=NONNEG, default=0.0, help="עלות נכסים בניכוי נכסים מיוחדים, הון עצמי והלוואות צד קשור")
    p.add_argument("--dividends", type=NONNEG, default=0.0, help="דיבידנד שחולק בשנת המס")
    p.add_argument("--taxed-dividends", type=NONNEG, default=None, help="דיבידנד ששולם עליו מס (ברירת מחדל = dividends)")
    p.add_argument("--losses", type=NONNEG, default=0.0); p.add_argument("--companies", type=int, default=1)
    p.add_argument("--waivers", type=int, default=0, help="חברות אחיות שוויתרו על חלקן ב-750K (81ג(א)(1))")
    p.add_argument("--exempt-profits", type=NONNEG, default=0.0, help="רווחים נצברים פטורים (81א) — מפעל מועדף/טכנולוגי/תעשייתי וכו'")
    p.add_argument("--exempt-option1", action="store_true", help="הפטורים חושבו לפי חלופה (1) להגדרה — לפי 81ג(ג) אין רצפת נכסים (81ג(א)(3))")
    p.add_argument("--prev-excess", type=NONNEG, default=None, help="רווחים עודפים בתום השנה הקודמת (לפטור 81ב(ב)(2)); אם לא הוזן — מודפסת הנחה")
    year_arg(p, "נתוני 2026 בלבד — שנה אחרת מדפיסה אזהרה")
    p.set_defaults(fn=cmd_retained)

    p = sub.add_parser("retained-assets", help="81ג(א)(3): חישוב עלות הנכסים נטו (רצפת הנכסים)")
    p.add_argument("--assets-cost", type=NONNEG, required=True, help="עלות כלל נכסי החברה בתום השנה (כולל הוספת הפחת)")
    p.add_argument("--special-assets", type=NONNEG, default=0.0, help="עלות נכסים מיוחדים (ני\"ע, נכס פיננסי, מקרקעין, הלוואות/פיקדונות/מזומן — למעט החריגים)")
    p.add_argument("--equity", type=NONNEG, default=0.0, help="הון עצמי — הון מניות או פרמיה בלבד")
    p.add_argument("--related-loan", type=NONNEG, default=0.0, help="יתרת הלוואה מצד קשור (103)")
    p.add_argument("--held-cost", type=NONNEG, default=0.0, help="עלות חבר בני אדם מוחזק (10%%+)")
    p.set_defaults(fn=cmd_retained_assets)

    p = sub.add_parser("retained-exempt", help="81א: השוואת חלופות (1)/(2) של רווחים נצברים פטורים והשפעה על התוספת")
    p.add_argument("--accumulated", type=NONNEG, required=True)
    p.add_argument("--opt1-profits", type=NONNEG, default=0.0, help="חלופה (1): רווחים נצברים מהסוגים (א)–(ד) לפני הפחתת נכסים מיוחדים")
    p.add_argument("--special-assets", type=NONNEG, default=0.0, help="חלופה (1): עלות נכסים מיוחדים להפחתה")
    p.add_argument("--opt2-profits", type=NONNEG, default=0.0, help="חלופה (2): אותם רווחים שהופקו בשבע שנות המס שקדמו")
    p.add_argument("--expenses", type=NONNEG, default=0.0); p.add_argument("--avg-expenses", type=NONNEG, default=0.0)
    p.add_argument("--net-assets", type=NONNEG, default=0.0)
    p.add_argument("--dividends", type=NONNEG, default=0.0); p.add_argument("--taxed-dividends", type=NONNEG, default=None)
    p.add_argument("--losses", type=NONNEG, default=0.0); p.add_argument("--companies", type=int, default=1)
    p.add_argument("--waivers", type=int, default=0); p.add_argument("--prev-excess", type=NONNEG, default=None)
    p.set_defaults(fn=cmd_retained_exempt)

    p = sub.add_parser("exit-tax", help="מס יציאה 100א — חלוקה לינארית")
    for f in ("cost", "sale-price"):
        p.add_argument(f"--{f}", type=NONNEG, required=True)
    for f in ("purchase-date", "departure-date", "sale-date"):
        p.add_argument(f"--{f}", required=True)
    p.add_argument("--significant", action="store_true")
    p.set_defaults(fn=cmd_exit)

    p = sub.add_parser("ftc", help="זיכוי ממס זר (ישיר) / זיכוי עקיף לחברה 126(ג)–(ה)")
    p.add_argument("--mode", choices=["direct", "company-indirect"], default="direct")
    p.add_argument("--foreign-income", type=NONNEG, default=None); p.add_argument("--foreign-tax", type=NONNEG, default=None)
    p.add_argument("--israeli-rate", type=RATE, default=None)
    p.add_argument("--dividend", type=NONNEG, default=None, help="company-indirect: דיבידנד ברוטו מהחברה הזרה (לפני ניכוי במקור)")
    p.add_argument("--withholding", type=NONNEG, default=0.0, help="company-indirect: מס שנוכה במקור בחו\"ל על הדיבידנד")
    p.add_argument("--underlying-tax", type=NONNEG, default=None, help="מס החברות הזר על ההכנסה שממנה חולק הדיבידנד (המיוחס לדיבידנד)")
    p.add_argument("--sub-profit", type=NONNEG, default=None, help="רווח לפני מס של החברה הזרה (לייחוס יחסי)")
    p.add_argument("--sub-tax", type=NONNEG, default=None, help="מס החברות הזר על אותו רווח")
    p.add_argument("--holding", type=RATE, default=None, help="שיעור ההחזקה באמצעי השליטה (נדרש ≥0.25 — 126(ג))")
    p.set_defaults(fn=cmd_ftc)

    p = sub.add_parser("ftc-individual", help="זיכוי ממס זר ליחיד — תקרה לפי סל, עודף 5 שנים (199–205א, 207ב)")
    p.add_argument("--ordinary-income", type=NONNEG, required=True, help="כלל ההכנסה הרגילה החייבת (כולל הכנסות החוץ הרגילות)")
    p.add_argument("--foreign-ordinary", type=NONNEG, required=True, help="הכנסות חוץ רגילות מהסל, נטו אחרי הוצאות/הפסדים (199)")
    p.add_argument("--foreign-tax", type=NONNEG, required=True, help="מסי חוץ ששולמו על הסל, בש\"ח")
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--carry-forward", type=NONNEG, default=0.0, help="עודף זיכוי מוצמד משנים קודמות לאותו סל (205א)")
    p.add_argument("--special-income", type=NONNEG, default=0.0, help="הכנסת חוץ בשיעור מס מיוחד (דיבידנד/ריבית/רווח הון) — 204(ב)")
    p.add_argument("--special-rate", type=RATE, default=None); p.add_argument("--special-foreign-tax", type=NONNEG, default=0.0)
    p.add_argument("--special-carry", type=NONNEG, default=0.0)
    p.add_argument("--lag-months", type=NONNEG, default=0.0, help="חודשים מתום שנת המס עד תשלום המס הזר (207ב: מעל 24)")
    p.add_argument("--non-resident", action="store_true", help="לא תושב ישראל באותה שנה (200(ב))")
    p.add_argument("--exempt", action="store_true", help="הכנסת החוץ פטורה בישראל (201(א))")
    year_arg(p, "שנת מס")
    p.set_defaults(fn=cmd_ftc_individual)

    p = sub.add_parser("vat-amount", help="מע\"מ על עסקה לפי מועד החיוב — נטו/ברוטו (2, 7)")
    p.add_argument("--amount", type=NONNEG, required=True)
    p.add_argument("--basis", choices=["net", "gross"], default="net", help="net — הסכום ללא מע\"מ; gross — כולל מע\"מ")
    p.add_argument("--charge-date", default=None, help="מועד החיוב (22/24/29) YYYY-MM-DD; ברירת מחדל — היום (מודפס כעובדה חסרה)")
    p.set_defaults(fn=cmd_vat_amount)

    p = sub.add_parser("vat-report", help="מועד דוח מע\"מ תקופתי: רגיל/מפורט, דחייה לפי 67(ב1) (1, 67, 67א, 69א)")
    p.add_argument("--turnover", type=NONNEG, required=True, help="מחזור עסקאות שנתי לפי הגדרת סעיף 1 (ללא מכירת ציוד)")
    p.add_argument("--period-end", required=True, help="היום האחרון של תקופת הדוח")
    p.add_argument("--double-entry", action="store_true", help="חובת הנה\"ח כפולה (69א(ז)(1))")
    p.add_argument("--detailed-permit", action="store_true", help="המנהל התיר דוח מפורט (69א(ז)(3))")
    p.add_argument("--rest-days", default=None, help="תאריכי חג/חול המועד מופרדים בפסיק (שבתות נחשבות אוטומטית)")
    p.add_argument("--ceiling-year", type=int, default=None, help="שנה לתקרת עוסק פטור (2024–2026); ברירת מחדל — שנת סוף התקופה")
    p.set_defaults(fn=cmd_vat_report)

    p = sub.add_parser("vat-input", help="ניכוי מס תשומות — מועד 6 חודשים, מספר הקצאה, שימוש חייב (38, 41)")
    p.add_argument("--invoice-date", required=True)
    p.add_argument("--net-amount", type=NONNEG, required=True, help="סכום החשבונית ללא מס")
    p.add_argument("--claim-date", default=None, help="מועד הדוח שבו מתבקש הניכוי")
    p.add_argument("--allocation-number", action=argparse.BooleanOptionalAction, default=None, help="לחשבונית מספר הקצאה (47(א2))")
    p.add_argument("--taxable-use", action=argparse.BooleanOptionalAction, default=None, help="התשומה לשימוש בעסקה חייבת (41)")
    p.add_argument("--cash-sanction", action="store_true", help="הוטל עיצום לפי חוק לצמצום השימוש במזומן (38(א2))")
    p.set_defaults(fn=cmd_vat_input)

    p = sub.add_parser("credit-points", help="נקודות זיכוי לפי פרופיל (34–45, 66)")
    year_arg(p, "שווי נקודה 2023–2027 (33א)")
    p.add_argument("--resident", action="store_true", help="תושב ישראל (34, 36)")
    p.add_argument("--woman", action="store_true", help="אישה (36א; וגם 22 חודשי שירות ב-39א)")
    p.add_argument("--parent", choices=["mother", "father"], default=None)
    p.add_argument("--family", choices=["two-parent", "single-custodial", "single-noncustodial"], default="two-parent",
                   help="two-parent = 66(ג)(4)/(5); single-custodial = 40(ב)(1); single-noncustodial = 40(ב)(1א)")
    p.add_argument("--child", action="append", type=int, help="שנת לידה של ילד (אפשר כמה)")
    p.add_argument("--defer-birth-point", action="append", type=int, help="שנת לידה של ילד שנקודה אחת משנת לידתו נדחתה לשנה שאחריה (66(ג)(4)(א1))")
    p.add_argument("--one-parent-child", action="store_true", help="40(ב)(1ב): ההורה השני נפטר או אינו רשום")
    p.add_argument("--separated", action="store_true", help="40(ב)(2): ההורים חיים בנפרד (להורה הזכאי לפי 40(ב)(1))")
    p.add_argument("--support-share", type=RATE, default=None, help="40(ב)(2): חלק ההורה שאינו משמורן בהוצאות הכלכלה")
    p.add_argument("--disabled-children", type=int, default=0, help="45: ילדים משותקים/עיוורים/עם מוגבלות שכלית–התפתחותית")
    p.add_argument("--spouse-support", action="store_true", help="37: כלכלת בן זוג, יחיד מוטב")
    p.add_argument("--calc", choices=["separate", "joint"], default=None, help="חישוב נפרד/מאוחד (ל-37 — 66(ג)(2))")
    p.add_argument("--remarried-alimony", action="store_true", help="40א")
    p.add_argument("--teen", action="store_true", help="40ב: מלאו לו או לבן זוגו 16 אך לא 18")
    p.add_argument("--aliyah-date", default=None, help="35: תאריך עלייה")
    p.add_argument("--returning-date", default=None, help="35(ד): תאריך שיבה של תושב חוזר")
    p.add_argument("--discharge-date", default=None, help="39א: תאריך סיום שירות סדיר")
    p.add_argument("--service-months", type=NONNEG, default=None, help="39א: חודשי שירות סדיר מלאים")
    p.add_argument("--reserve-days", type=NONNEG, default=None, help="39ב: ימי מילואים כלוחם בשנת המס הקודמת")
    p.add_argument("--degree", choices=["first", "second"], default=None, help="40ג")
    p.add_argument("--degree-end-year", type=int, default=None); p.add_argument("--study-years", type=int, default=None)
    p.add_argument("--vocational-end-year", type=int, default=None, help="40ד"); p.add_argument("--vocational-years", type=int, default=None)
    p.set_defaults(fn=cmd_credit_points)

    p = sub.add_parser("donation", help="זיכוי בשל תרומות — סעיף 46")
    p.add_argument("--donations", type=NONNEG, required=True, help="סך התרומות בשנה למוסדות מאושרים לפי 46")
    p.add_argument("--taxable-income", type=NONNEG, required=True, help="ההכנסה החייבת בשנה (לתקרת 30%%)")
    p.add_argument("--credit-points", type=NONNEG, default=None, help="לחישוב המס שממנו מקוזז הזיכוי (יחיד)")
    p.add_argument("--tax", type=NONNEG, default=None, help="המס לפני זיכוי התרומות (גובר על --credit-points)")
    p.add_argument("--carried", type=NONNEG, default=0.0, help="עודף תרומות מ-3 השנים הקודמות שטרם זוכה")
    p.add_argument("--rnd-deduction", type=NONNEG, default=0.0, help="ניכוי מו\"פ לפי 20א (לתקרה המשותפת 46א)")
    p.add_argument("--company", action="store_true", help="חבר בני אדם — זיכוי בשיעור 126(א)")
    year_arg(p, "סכומי 46 לשנים 2023–2027")
    p.set_defaults(fn=cmd_donation)

    p = sub.add_parser("surtax", help="מס יסף — סעיף 121ב (3%% + 2%% הוני)")
    p.add_argument("--taxable-income", type=NONNEG, required=True, help="סך ההכנסה החייבת (כולל ההונית ושבח)")
    p.add_argument("--capital-income", type=NONNEG, default=0.0, help="החלק ההוני מתוכה (121ב(ה)); חלק מ---taxable-income, לא נוסף עליו")
    p.add_argument("--inflationary-amount", type=NONNEG, default=0.0, help="סכום אינפלציוני שנכלל בהכנסה — אינו נמנה (121ב(ה))")
    p.add_argument("--residential-gain", type=NONNEG, default=0.0, help="שבח ממכירת דירת מגורים שנכלל בהכנסה ההונית")
    p.add_argument("--residential-sale-value", type=NONNEG, default=None, help="שווי מכירת דירת המגורים (מבחן 5,385,285 ₪)")
    p.add_argument("--residential-exempt", action="store_true", help="מכירת הדירה פטורה ממס")
    year_arg(p, "סף 121ב 2023–2027")
    p.set_defaults(fn=cmd_surtax)

    p = sub.add_parser("institution-credit", help="זיכוי בעד החזקת קרוב במוסד — סעיף 44")
    p.add_argument("--paid", type=NONNEG, required=True, help="סכומים ששולמו בשנה להחזקה במוסד")
    p.add_argument("--taxable-income", type=NONNEG, required=True)
    p.add_argument("--joint", action="store_true", help="תקרת ההכנסה המזכה של זוג")
    p.add_argument("--apply-income-cap", action="store_true", help="לאפס את הזיכוי מעל תקרת ההכנסה המזכה (הערת הנוסח המשולב; לאמת בתקנות)")
    p.add_argument("--tax", type=NONNEG, default=None, help="המס לפני הזיכוי (הזיכוי אינו מוחזר מעבר לו)")
    year_arg(p, "2023–2027")
    p.set_defaults(fn=cmd_institution_credit)

    p = sub.add_parser("spouse-helper", help="זיכוי בן זוג עוזר — סעיף 39")
    p.add_argument("--hours-per-week", type=NONNEG, required=True, help="שעות עזרה בשבוע")
    p.add_argument("--months", type=NONNEG, required=True, help="מספר חודשים בשנה שבהם נעזר")
    p.add_argument("--calc", choices=["joint", "separate"], required=True, help="חישוב מאוחד/נפרד (66(ג)(2))")
    p.add_argument("--pension-point", action="store_true", help="זכאי לנקודת קיצבה לפי 40(א)")
    p.add_argument("--eligible-37", action="store_true", help="יחיד מוטב לפי 37")
    year_arg(p, "שווי נקודה")
    p.set_defaults(fn=cmd_spouse_helper)

    p = sub.add_parser("options102", help="אופציות/RSU 102 הוני")
    p.add_argument("--shares", type=NONNEG, required=True); p.add_argument("--exercise-price", type=NONNEG, default=0.0)
    p.add_argument("--sale-price", type=NONNEG, required=True); p.add_argument("--avg-30d-before-grant", type=NONNEG, default=0.0)
    p.add_argument("--public", action="store_true"); p.add_argument("--marginal-rate", type=RATE, default=0.47)
    p.set_defaults(fn=cmd_options102)

    p = sub.add_parser("car-value", help="שווי שימוש ברכב מלא: מחיר מתואם, תקרה לפי שנה, אופנוע L3, הפחתות ירוקות, עובדות חסרות")
    p.add_argument("--vehicle", choices=["car", "motorcycle"], default="car", help="motorcycle = אופנוע L3 (תקנה 2(ב))")
    p.add_argument("--type", choices=["regular", "electric", "plugin", "hybrid"], default="regular")
    p.add_argument("--price", type=POS, default=None, help="המחיר המתואם לצרכן אם כבר ידוע")
    p.add_argument("--original-price", type=POS, default=None, help="המחיר המקורי (תקנה 1)")
    p.add_argument("--reg-year", type=int, default=None, help="שנת רישום לראשונה")
    p.add_argument("--index-ratio", type=POS, default=None, help="יחס המדדים: מדד 1.1 שנת המס / מדד 1.1 שנת הרישום")
    p.add_argument("--avg-price", type=POS, default=None, help="המחיר הממוצע (הפרש ההתאמה)")
    p.add_argument("--fx-ratio", type=POS, default=1.0, help="יחס השערים (לא פחות מ-1)")
    p.add_argument("--cap", type=POS, default=None, help="תקרת מחיר מתואם — לשנה שאינה ב-tax_data.json")
    p.add_argument("--rate", type=RATE, default=None, help="שיעור שווי שימוש אם שונה מ-2.48%%")
    p.add_argument("--reduction", type=NONNEG, default=None, help="הפחתה חודשית (הוראת שעה) לשנה שאינה 2026")
    p.add_argument("--registered-before-2010", action="store_true", help="נרשם לפני 1.1.2010 — התוספת אינה בספרייה (חסרה עובדה)")
    p.add_argument("--not-m1n1", action="store_true", help="סיווג שאינו M1/N1 — אין הפחתה ירוקה")
    p.add_argument("--months", type=NONNEG, default=12.0, help="חודשי שימוש בשנה")
    p.add_argument("--marginal-rate", type=RATE, default=0.35)
    year_arg(p, "2024–2026 (תקרה/אופנוע); הפחתות ירוקות 2026 בלבד")
    p.set_defaults(fn=cmd_car_value)

    p = sub.add_parser("irregular-salary", help="ניכוי ממשכורת בלתי קבועה — תקנה 4(א)")
    p.add_argument("--monthly-salary", type=NONNEG, required=True)
    p.add_argument("--irregular", type=NONNEG, required=True)
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--bankrupt", action="store_true", help="עובד של פושט רגל / חברה בפירוק — רצפה 25%%")
    year_arg(p, "מדרגות 2023–2027")
    p.set_defaults(fn=cmd_irregular_salary)

    p = sub.add_parser("wht-card", help="מועדי כרטיס עובד 0101 — תקנה 2")
    p.add_argument("--start-date", default=None); p.add_argument("--first-salary-date", default=None)
    p.add_argument("--change-date", default=None)
    p.set_defaults(fn=cmd_wht_card)

    p = sub.add_parser("advances", help="מקדמות — 175(א)/180 (עצמאי)")
    p.add_argument("--base-tax", type=NONNEG, default=None, help="המס לשנה הקובעת (174) מהשומה האחרונה")
    p.add_argument("--expected-tax", type=NONNEG, default=None, help="המס הצפוי לשנה השוטפת (לבדיקת 180)")
    p.add_argument("--days-late", type=NONNEG, default=None, help="ימי פיגור בתשלום מקדמה (190(א)(1))")
    year_arg(p, "שנת המקדמות")
    p.set_defaults(fn=cmd_advances)

    p = sub.add_parser("expenses", help="הוצאות מוגבלות בתקנות (כיבוד, מתנות, נייד, קווי, רכב)")
    p.add_argument("--refreshments", type=NONNEG, default=None, help="הוצאות כיבוד קל במקום העיסוק — 2(1)")
    p.add_argument("--gift", type=NONNEG, action="append", help="סך המתנות שניתנו לאדם אחד בשנה (בישראל); אפשר כמה — 2(4)")
    p.add_argument("--mobile", type=NONNEG, default=None, help="הוצאות טלפון נייד — 2ב(ג)")
    p.add_argument("--mobile-employment", action="store_true", help="הנייד בייצור הכנסת עבודה — 2ב(ג)(3)")
    p.add_argument("--landline", type=NONNEG, default=None, help="הוצאות טלפון קווי בבית — 2ב(א)")
    p.add_argument("--home-main-business", action="store_true", help="הבית משמש עיקר העסק (הוכח) — 2ב(א)")
    p.add_argument("--landline-months", type=NONNEG, default=12, help="חודשים שבהם הבית שימש עיקר העסק — 2ב(א1)")
    p.add_argument("--car-expenses", type=NONNEG, default=None, help="הוצאות החזקת רכב שנתיות (כולל פחת) — תקנות רכב 2")
    p.add_argument("--usage-value", type=NONNEG, default=None, help="שווי שימוש שנתי ברכב")
    p.add_argument("--car-type", choices=list(CAR_RATES), default="regular")
    year_arg(p, "שנת מס (סכומים מתואמים 2024–2027)")
    p.set_defaults(fn=cmd_expenses)

    p = sub.add_parser("study-fund", help="קרן השתלמות: הפקדת מעביד 3(ה) · ניכוי עצמאי 17(5א) · מועד משיכה פטורה 9(16א)/(16ב)")
    p.add_argument("--mode", choices=["employer", "self-employed", "withdrawal"], required=True)
    p.add_argument("--salary", type=NONNEG, default=None, help="employer: משכורת חודשית (הכנסת עבודה)")
    p.add_argument("--employer-deposit", type=NONNEG, default=None, help="employer: הפקדת מעביד חודשית")
    p.add_argument("--employee-deposit", type=NONNEG, default=0.0, help="employer: הפקדת עובד חודשית (בדיקת 'הפקדה מוטבת')")
    p.add_argument("--teacher", action="store_true", help="employer: עובד הוראה (8.4%%)")
    p.add_argument("--agreement-rate", type=RATE, default=None, help="employer: שיעור ההפקדה בהסכם הקיבוצי (שבר)")
    p.add_argument("--business-income", type=NONNEG, default=None, help="self-employed: הכנסה חייבת מעסק/משלח יד לפני הניכוי")
    p.add_argument("--employer-salary", type=NONNEG, default=0.0, help="self-employed: משכורת קובעת שבגינה המעביד מפקיד לקרן השתלמות (תקנה 2(5)) — מפחיתה את ההכנסה הקובעת")
    p.add_argument("--deposit", type=NONNEG, default=None, help="self-employed: הפקדה שנתית")
    p.add_argument("--taxable-income", type=NONNEG, default=None, help="self-employed: הכנסה חייבת כוללת לחישוב חיסכון")
    p.add_argument("--credit-points", type=NONNEG, default=2.25)
    p.add_argument("--first-paid", default=None, help="withdrawal: תאריך התשלום הראשון לחשבון")
    p.add_argument("--first-paid-for", default=None, help="withdrawal: החודש שבעדו שולם (YYYY-MM)")
    p.add_argument("--withdrawal", default=None, help="withdrawal: תאריך המשיכה")
    p.add_argument("--retirement-age", dest="retirement_age", action="store_true", default=None)
    p.add_argument("--no-retirement-age", dest="retirement_age", action="store_false")
    p.add_argument("--for-study", dest="for_study", action="store_true", default=None)
    p.add_argument("--not-for-study", dest="for_study", action="store_false")
    p.add_argument("--self-employed", action="store_true", help="withdrawal: חשבון עצמאי — 9(16ב)")
    p.add_argument("--balance", type=NONNEG, default=None); p.add_argument("--withdrawn", type=NONNEG, default=None)
    p.add_argument("--prior-study-12m", dest="prior_study_12m", action="store_true", default=None)
    p.add_argument("--no-prior-study-12m", dest="prior_study_12m", action="store_false")
    year_arg(p, "self-employed: 2023–2027")
    p.set_defaults(fn=cmd_study_fund)

    p = sub.add_parser("securities-sale", help="מכירת נייר ערך ליחיד: סכום אינפלציוני, קיזוז הפסדים 92, חלוקה לינארית 91(ב1), ניכוי במקור")
    p.add_argument("--proceeds", type=NONNEG, required=True, help="תמורה")
    p.add_argument("--cost", type=NONNEG, required=True, help="יתרת מחיר מקורי (כולל הוצאות לפי 88)")
    p.add_argument("--index-ratio", type=POS, default=None, help="מדד/שער ביום המכירה ÷ ביום הרכישה (88 'מדד')")
    p.add_argument("--significant", action="store_true", help="בעל מניות מהותי במועד המכירה או ב-12 החודשים שקדמו (91(ב)(2))")
    p.add_argument("--unlinked-bond", action="store_true", help="אג\"ח/נע\"מ/מילווה/הלוואה לא צמודים — 91(ב)(3)")
    p.add_argument("--purchase-date"); p.add_argument("--sale-date")
    p.add_argument("--listed-pre2012", dest="listed_pre2012", action="store_true", default=None, help="רשום בבורסה ונרשם לפני 1.1.2012 — 91(ב1)(1ב)")
    p.add_argument("--not-listed-pre2012", dest="listed_pre2012", action="store_false")
    p.add_argument("--exempt-fund", action="store_true", help="יחידה בקרן נאמנות פטורה — 91(ב1)(1ב)")
    p.add_argument("--other-income", type=NONNEG, default=0.0)
    p.add_argument("--current-loss", type=NONNEG, default=0.0, help="הפסד הון אחר באותה שנה — 92(א)(1)")
    p.add_argument("--carry-loss", type=NONNEG, default=0.0, help="הפסד הון מועבר משנים קודמות — 92(ב)")
    p.add_argument("--withheld", type=NONNEG, default=None, help="מס שנוכה בפועל (אישור 0867)")
    p.add_argument("--age60", action="store_true")
    year_arg(p, "מדרגות וסף מס יסף 2023–2027")
    p.set_defaults(fn=cmd_securities_sale)

    p = sub.add_parser("withdrawal-3t1", help="משיכות בעל מניות מהותי — 3(ט1): דה-מינימיס, בסיס הכנסה, סיווג, נכס, ריבית 3(ט)")
    p.add_argument("--amount", type=NONNEG, default=0.0, help="סכום משיכת כספים (הלוואה/חוב/ערובה)")
    p.add_argument("--peak-current", type=NONNEG, default=None, help="שיא היתרה המצטברת ביום כלשהו בשנת המשיכה")
    p.add_argument("--peak-prior", type=NONNEG, default=None, help="שיא היתרה ביום כלשהו בשנה שלפניה")
    p.add_argument("--credit-balance", type=NONNEG, default=0.0, help="יתרת זכות של בעל המניות בחברה (6)(א)(1) — בערכי מועד החיוב")
    p.add_argument("--bank-loan", type=NONNEG, default=0.0, help="הלוואה בנקאית לחברה שהועברה לבעל המניות (6)(א)(2)")
    p.add_argument("--profits", choices=["yes", "no", "unknown"], default="unknown", help="האם היו רווחים לפי 302(ב) לחוק החברות")
    p.add_argument("--distributable-profits", type=NONNEG, default=None, help="רווחים לפי 302(ב) (תקרת הדיבידנד)")
    p.add_argument("--profit-share", type=RATE, default=1.0, help="חלקו של בעל המניות ברווחים")
    p.add_argument("--employment", action="store_true", help="מתקיימים יחסי עובד-מעביד (3(ט1)(2)(ב)) — אחרת עסק (ג)")
    p.add_argument("--other-income", type=NONNEG, default=0.0, help="הכנסה חייבת אחרת של בעל המניות בשנת החיוב")
    p.add_argument("--asset-cost", type=NONNEG, default=0.0, help="עלות נכס שהועמד לשימוש (הגבוה: שווי רכישה+פחת / מאזן)")
    p.add_argument("--asset-credit", type=NONNEG, default=0.0); p.add_argument("--apartment", action="store_true")
    p.add_argument("--apartment-loan", type=NONNEG, default=0.0, help="הלוואה בנקאית עם שעבוד קבוע על הדירה (6)(ב)(2)")
    p.add_argument("--market-use-value", type=NONNEG, default=None, help="שווי שוק שנתי של השימוש בנכס (7)")
    p.add_argument("--use-payments", type=NONNEG, default=0.0); p.add_argument("--use-days", type=int, default=365)
    p.add_argument("--rate", type=RATE, default=None, help="שיעור 3(ט) (ברירת מחדל: הערת עורך ב-tax_data.json)")
    p.add_argument("--interim-days", type=int, default=None, help="ימי ההחזקה עד מועד החיוב (3(ט1)(8))")
    p.add_argument("--interest-paid", type=NONNEG, default=0.0)
    year_arg(p, "נתוני 2026 בלבד לשיעורי 3(ט)")
    p.set_defaults(fn=cmd_withdrawal_3t1)

    p = sub.add_parser("loan-3i", help="הפרש ריבית 3(י) + תקנות שיעור ריבית 2–3")
    p.add_argument("--principal", type=NONNEG, required=True); p.add_argument("--days", type=int, default=365)
    p.add_argument("--interest-accrued", type=NONNEG, default=0.0)
    p.add_argument("--rate", type=RATE, default=None, help="שיעור ידני (לשנה ללא נתון)")
    p.add_argument("--actual-rate", type=RATE, default=None, help="גב-אל-גב — תקנה 2(ב)")
    p.add_argument("--lender-individual", action="store_true", help="המלווה אינו חברה (ללא מס חברות)")
    year_arg(p, "2023–2026 לפי tax_data.json")
    p.set_defaults(fn=cmd_loan_3i)

    p = sub.add_parser("pc-62a", help="62א: חזקת עובד (א)(3),(5) וייחוס עתירת יגיעה (א1)")
    p.add_argument("--total-income", type=NONNEG, default=0.0, help="סך הכנסת החברה למבחן 70%% (ללא הכנסות/רווחים מיוחדים)")
    p.add_argument("--service-income", type=NONNEG, default=0.0, help="הכנסה משירות לאדם אחד או קרובו (88)")
    p.add_argument("--months", type=int, default=0, help="חודשי שירות מתוך 36")
    p.add_argument("--employees", type=NONNEG, default=0.0, help="מועסקים לפי (א)(5)")
    p.add_argument("--attributed-income", type=NONNEG, default=0.0); p.add_argument("--other-income", type=NONNEG, default=0.0)
    p.add_argument("--activity-income", type=NONNEG, default=0.0, help="הכנסה מפעילות עתירת יגיעה אישית (א1)")
    p.add_argument("--activity-taxable", type=SIGNED, default=0.0); p.add_argument("--related-payments", type=NONNEG, default=0.0)
    p.add_argument("--controllers", type=int, default=1); p.add_argument("--profit-share", type=RATE, default=1.0)
    p.add_argument("--prev-accumulated", type=NONNEG, default=None)
    p.add_argument("--other-company", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--material-holder", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--already-attributed-a", type=NONNEG, default=0.0, help="חלק שכבר יוחס לפי 62א(א) — מופחת לפי (א1)(2)(א)")
    p.add_argument("--partnership-share", type=RATE, default=None, help="חלק החברה בהכנסות שותפות; מתחת ל-10%% — (א1)(1) לא חל (א1)(2)(ב)(2)")
    year_arg(p, "מדרגות 121")
    p.set_defaults(fn=cmd_pc62a)

    p = sub.add_parser("transparent-sale", help="מכירת מניה בחברת בית/משפחתית/שקופה: התאמת תמורה ומחיר מקורי (64(ג)(5), 64א(א)(7), 64א1(ב)(8))")
    p.add_argument("--regime", choices=["house", "family", "transparent"], required=True, help="חברת בית (64) / משפחתית (64א) / שקופה (64א1)")
    p.add_argument("--proceeds", type=NONNEG, required=True, help="תמורה"); p.add_argument("--cost", type=NONNEG, required=True, help="מחיר מקורי")
    p.add_argument("--undistributed", type=NONNEG, default=None, help="רווחים שהצטברו בשנות ההטבה ולא חולקו")
    p.add_argument("--share-fraction", type=RATE, default=None, help="זכויות המניה הנמכרת לרווחים ÷ כלל הזכויות (0–1)")
    p.add_argument("--net-attributed", type=SIGNED, default=None, help="הכנסה חייבת נטו שיוחסה למוכר בשנות ההטבה (שלילי = הפסד)")
    p.add_argument("--unoffset-losses", type=NONNEG, default=0.0, help="הפסד שנוסף לתמורה, ניתן לקיזוז לפי 28/92 וטרם קוזז")
    p.add_argument("--owner-died", action="store_true", help="משפחתית: הנישום נפטר לפני המכירה — 64א(א)(7)(ג)(1)")
    p.add_argument("--index-ratio", type=POS, default=None); p.add_argument("--buyer-cost", type=NONNEG, default=None)
    p.set_defaults(fn=cmd_transparent_sale)

    p = sub.add_parser("dividend-rate", help="שיעור מס על דיבידנד לפי מקבל (125ב; 126(ב)–(ה) לחברה) + מבחן חלוקה 302")
    p.add_argument("--dividend", type=NONNEG, required=True)
    p.add_argument("--recipient", choices=["individual", "family-company", "public-inst", "foreign-corp", "israeli-company"], required=True)
    p.add_argument("--material", choices=["yes", "no", "unknown"], default="unknown", help="בעל מניות מהותי (88) במועד הקבלה או ב-12 החודשים שקדמו")
    p.add_argument("--source", choices=["israel", "abroad", "unknown"], default="unknown", help="מקור הדיבידנד (126(ב) מול (ג)) — לחברה ישראלית")
    p.add_argument("--payer-taxed", choices=["yes", "no", "unknown"], default="unknown", help="החברה המחלקת חייבת במס חברות (126(ב))")
    p.add_argument("--holding-pct", type=RATE, default=None, help="שיעור החזקה באמצעי השליטה בחברה המחלקת (126(ג): 25%%)")
    p.add_argument("--treaty", action="store_true", help="הסכם למניעת כפל מס מחייב להביא מסי חוץ בחשבון (126(ג))")
    p.add_argument("--underlying-tax", type=NONNEG, default=0.0, help="מס שבו חויבה המחלקת על ההכנסה שממנה חולק הדיבידנד (126(ג),(ד))")
    p.add_argument("--withholding-tax", type=NONNEG, default=0.0, help="מס חוץ שנוכה מהדיבידנד עצמו")
    p.add_argument("--profits", type=NONNEG, default=None, help="רווחים לפי 302(ב) לחוק החברות — לבדיקת מבחן הרווח")
    p.add_argument("--financials-date", default=None, help="תאריך הדוחות הכספיים (302(ב))")
    p.add_argument("--distribution-date", default=None, help="מועד החלוקה")
    p.add_argument("--solvency", choices=["yes", "no", "unknown"], default="unknown", help="מבחן יכולת הפירעון 302(א) מתקיים")
    p.set_defaults(fn=cmd_dividend_rate)

    p = sub.add_parser("restructure", help="העברת נכס לחברה 104א (תנאים, 90%%, יחס שווי, 0.5%%, הודעה 30 יום) / החלפת מניות 104ח (מועדי דחייה)")
    p.add_argument("--type", choices=["104a", "104h"], required=True)
    p.add_argument("--date", required=True, help="מועד העברת הנכס / החלפת המניות")
    p.add_argument("--holding-after", type=RATE, default=None, help="104א: החזקת המעביר בכל אחת מהזכויות מיד לאחר ההעברה")
    p.add_argument("--rights-value", type=NONNEG, default=None, help="104א: שווי שוק הזכויות שהוקצו למעביר")
    p.add_argument("--total-rights-value", type=POS, default=None, help="104א: שווי שוק כלל הזכויות בחברה מיד לאחר ההקצאה")
    p.add_argument("--asset-value", type=NONNEG, default=None, help="104א: שווי שוק הנכס המועבר")
    p.add_argument("--company-value-after", type=POS, default=None, help="104א: שווי שוק החברה מיד לאחר ההעברה")
    p.add_argument("--ratio-tol", type=RATE, default=0.0005, help="סטיית עיגול מותרת בבדיקת היחס (ברירת מחדל 0.05 נקודות אחוז)")
    p.add_argument("--full-rights", action=argparse.BooleanOptionalAction, default=None, help="הועברו מלוא זכויות המעביר בנכס")
    p.add_argument("--asset-kind", choices=["other", "inventory", "unknown"], default="unknown")
    p.add_argument("--notice-date", default=None, help="104א: מועד ההודעה לפקיד השומה (104ז(א))")
    p.add_argument("--request-date", default=None, help="104ח: מועד הגשת הבקשה למנהל")
    p.add_argument("--blocked-end", default=None, help="104ח: תום תקופת החסימה של מניות חסומות")
    p.set_defaults(fn=cmd_restructure)

    p = sub.add_parser("trust-income", help="הכנסת נאמנות: סיווג הדירה/בלתי הדירה (75ג), נאמנות תושבי ישראל (75ז), מס הנאמן (75ו), חלוקה (75ז(ז)), בחירת יוצר (75ז(ח)), סיום (75ח)")
    p.add_argument("--ordinary-income", type=NONNEG, default=0.0, help="הכנסת הנאמן הרגילה (מס מרבי 75ו(ד))")
    p.add_argument("--special", action="append", metavar="סכום:שיעור", help="הכנסה בשיעור מיוחד ליחיד (75ו(ה)), שיעור כשבר; ניתן לחזור")
    p.add_argument("--revocable-clauses", default=None, help="מספרי פסקאות 1–9 של 'נאמנות הדירה' (75ג) שמתקיימות, מופרדות בפסיק; none אם אין")
    p.add_argument("--affidavit", action=argparse.BooleanOptionalAction, default=None, help="נמסר תצהיר מאושר (75ג, פסקה (10))")
    p.add_argument("--creator-resident-creation", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--beneficiary-resident-creation", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--creator-resident-year", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--beneficiary-resident-year", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--all-creators-deceased", action="store_true"); p.add_argument("--testamentary", action="store_true", help="נאמנות לפי צוואה (75ז(א)(3))")
    p.add_argument("--distributed", type=NONNEG, default=0.0, help="הכנסה שחולקה לנהנה (75ז(ז))")
    p.add_argument("--distribution-date", type=date.fromisoformat, default=None); p.add_argument("--report-date", type=date.fromisoformat, default=None, help="מועד הגשת דוח הנאמן")
    p.add_argument("--reported-both", action=argparse.BooleanOptionalAction, default=None, help="נאמן ונהנה דיווחו + הודעה על בחירה (75ז(ז)(2)–(4))")
    p.add_argument("--distribution-beneficiary-resident", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--beneficiary-other-income", type=NONNEG, default=0.0)
    p.add_argument("--election-75z8", action="store_true", help="בחירת יוצר כבר שומה — 75ז(ח)")
    p.add_argument("--single-creator-resident", action=argparse.BooleanOptionalAction, default=None)
    p.add_argument("--creator-other-income", type=NONNEG, default=0.0)
    p.add_argument("--cessation", choices=sorted(TRUST_CESSATION), default=None, help="נאמנות שחדלה להיות תושבי ישראל — 75ח")
    year_arg(p, "מדרגות 121")
    p.set_defaults(fn=cmd_trust_income)

    p = sub.add_parser("residency-days", help="חזקות ימים בהגדרת תושב ישראל (סעיף 1) + תנאי תושב חוץ")
    p.add_argument("--days-year", type=NONNEG, required=True, help="ימי שהייה בישראל בשנת המס (חלק מיום = יום)")
    p.add_argument("--days-prev1", type=NONNEG, default=None, help="ימים בשנה שקדמה")
    p.add_argument("--days-prev2", type=NONNEG, default=None, help="ימים בשנתיים שקדמו (השנה הקודמת לה)")
    p.add_argument("--abroad-year", type=NONNEG, default=None, help="ימים מחוץ לישראל בשנת המס (תושב חוץ)")
    p.add_argument("--abroad-next", type=NONNEG, default=None, help="ימים מחוץ לישראל בשנה שאחריה")
    p.add_argument("--center-abroad-two-after", action=argparse.BooleanOptionalAction, default=None,
                   help="מרכז החיים לא בישראל בשתי שנות המס שלאחר מכן")
    p.set_defaults(fn=cmd_residency_days)

    p = sub.add_parser("olim", help="עולה / תושב חוזר: פטור 14, שנת הסתגלות, רווח הון 97(ב), חלון 350א לב\"ל")
    p.add_argument("--status", choices=["oleh", "returning"], required=True)
    p.add_argument("--arrival-date", required=True, help="יום ההגעה / היות לתושב ישראל")
    p.add_argument("--years-abroad", type=NONNEG, default=None, help="שנים רצופות כתושב חוץ לפני החזרה (returning)")
    p.add_argument("--resident-2007-2009", action=argparse.BooleanOptionalAction, default=None, help="היה לתושב בשנות המס 2007–2009 (14(א))")
    p.add_argument("--adaptation-notice-date", default=None, help="תאריך הגשת הודעת שנת הסתגלות 14(ב)(1)")
    p.add_argument("--certificate-date", default=None, help="תאריך אשרת/תעודת עולה (350א)")
    p.add_argument("--country-in-schedule", action=argparse.BooleanOptionalAction, default=None, help="מדינת המוצא בלוח ט\"ז1")
    p.add_argument("--purchase-date", default=None); p.add_argument("--sale-date", default=None)
    p.add_argument("--real-gain", type=SIGNED, default=None, help="רווח הון ריאלי")
    p.add_argument("--significant", action="store_true", help="בעל מניות מהותי (91(ב)(2))")
    p.add_argument("--gift-exempt", action=argparse.BooleanOptionalAction, default=None, help="נכס שהתקבל במתנה פטורה 97(א)(5)")
    p.add_argument("--israel-linked", action=argparse.BooleanOptionalAction, default=None, help="הנכס הוא זכות בנכס בישראל (97(ב)(2))")
    p.set_defaults(fn=cmd_olim)

    p = sub.add_parser("foreign-entities", help="חברה נשלטת זרה CFC (75ב) / חברת משלח יד זרה FPC (75ב1): תנאים, דיבידנד רעיוני, הפחתה, זיכוי מס זר")
    p.add_argument("--mode", choices=["cfc", "fpc"], required=True)
    TRI = argparse.BooleanOptionalAction
    p.add_argument("--share", type=RATE, default=None, help="שיעור הזכות ברווחים ביום האחרון של שנת המס (75ב(א)(8); 75ב1(א))")
    p.add_argument("--oleh-10y", action="store_true", help="עולה/תושב חוזר ותיק בתוך 10 שנים (75ב(א)(15); 75ב1(ד)(4))")
    p.add_argument("--foreign-tax", type=NONNEG, default=0.0, help="cfc: מס על ההכנסה הפסיבית; fpc: מס חברות זר ששולם בפועל על כל הרווחים")
    # CFC
    p.add_argument("--passive-profit", type=NONNEG, default=0.0, help="cfc: רווחי ההכנסה הפסיבית בשנה לפני מס והפסדים")
    p.add_argument("--current-loss", type=NONNEG, default=0.0); p.add_argument("--carried-loss", type=NONNEG, default=0.0)
    p.add_argument("--distributed", type=NONNEG, default=0.0, help="cfc: רווחים ששולמו לבעלי הזכויות באותה שנה")
    p.add_argument("--held-fraction", type=RATE, default=1.0, help="cfc: תקופת ההחזקה היחסית בשנת הרכישה (75ב(ב)(2))")
    p.add_argument("--rate", type=RATE, default=None, help="cfc: שיעור המס על הדיבידנד הרעיוני — 75ב אינו קובע; חובה לאמת")
    p.add_argument("--public-pct", type=RATE, default=None, help="cfc: שיעור שהונפק/נרשם לציבור (75ב(א)(1)(א))")
    p.add_argument("--passive-majority", action=TRI, default=None, help="cfc: רוב ההכנסה/הרווחים פסיביים (75ב(א)(1)(ב))")
    p.add_argument("--passive-foreign-rate", type=RATE, default=None, help="cfc: שיעור המס הזר על ההכנסה הפסיבית (75ב(א)(1)(ג))")
    p.add_argument("--il-holding", type=RATE, default=None, help="cfc: החזקת תושבי ישראל באמצעי שליטה (75ב(א)(1)(ד))")
    p.add_argument("--il-with-relatives", type=RATE, default=None, help="cfc: החזקת תושבי ישראל יחד עם קרובים תושבי חוץ")
    p.add_argument("--veto", action=TRI, default=None, help="cfc: זכות תושב ישראל למנוע החלטות ניהוליות מהותיות")
    p.add_argument("--control-moment", action=TRI, default=None, help="cfc: השליטה התקיימה בתום השנה / ביום בשנה וביום בשנה שלאחריה")
    p.add_argument("--controller-holding", type=RATE, default=None, help="cfc: החזקת הנישום באמצעי שליטה (בעל שליטה: 10%%+)")
    p.add_argument("--prior-notional", type=NONNEG, default=None, help="cfc: דיבידנד רעיוני שנתחייב בשנים קודמות")
    p.add_argument("--prior-tax-paid", action=TRI, default=None, help="cfc: שולם המס על הדיבידנד הרעיוני (כולל קיזוז הפסד/הוצאה)")
    p.add_argument("--index-ratio", type=POS, default=1.0, help="cfc: מקדם עליית המדד מתום שנת הדיבידנד הרעיוני (ראו `cpi`)")
    p.add_argument("--actual-dividend", type=NONNEG, default=None, help="דיבידנד בפועל (cfc 75ב(ד); fpc 75ב1(ו))")
    p.add_argument("--sale-proceeds", type=NONNEG, default=None, help="cfc: תמורה ממכירת אמצעי שליטה (75ב(ה))")
    p.add_argument("--foreign-tax-on-div", type=NONNEG, default=None, help="cfc: מס זר על הדיבידנד בפועל (75ב(ד1))")
    p.add_argument("--credit-cap-126", type=NONNEG, default=None, help="cfc: תקרת זיכוי לפי 126(ג)+(ה)")
    p.add_argument("--tax-on-foreign-income", type=NONNEG, default=0.0); p.add_argument("--tax-on-il-income", type=NONNEG, default=0.0)
    p.add_argument("--notional-tax-paid", type=NONNEG, default=None, help="cfc: מס ששולם על הדיבידנד הרעיוני (ללא קיזוז), מתואם למדד")
    # FPC
    p.add_argument("--profit", type=NONNEG, default=None, help="fpc: רווחי משלח יד מיוחד שהופקו מחוץ לישראל לפי דיני המס החלים")
    p.add_argument("--addbacks", type=NONNEG, default=0.0, help="fpc: תוספות 75ב1(ג) (מדינה גומלת בלבד)")
    p.add_argument("--reciprocal", action=TRI, default=None, help="fpc: תושבת מדינה גומלת (196)")
    p.add_argument("--controlling", action=TRI, default=None, help="fpc: בעל המניות הוא בעל שליטה")
    p.add_argument("--few-owners", action=TRI, default=None, help="fpc: חברת מעטים (76(א))")
    p.add_argument("--il-individuals", type=RATE, default=None, help="fpc: החזקת יחידים תושבי ישראל (75%%+)")
    p.add_argument("--controllers-engaged", action=TRI, default=None); p.add_argument("--majority-special", action=TRI, default=None)
    p.add_argument("--in-decree", action=TRI, default=None, help="fpc: המקצוע כלול בצו משלח יד מיוחד")
    p.add_argument("--recipient", choices=["individual", "company"], default=None)
    p.add_argument("--material", action=TRI, default=None, help="fpc: בעל מניות מהותי (125ב(2))")
    p.add_argument("--tax-paid-net", type=NONNEG, default=None, help="fpc: המס ששולם על הדיבידנד הרעיוני לאחר זיכוי")
    p.set_defaults(fn=cmd_foreign_entities)

    p = sub.add_parser("vat-special", help="מע\"מ מיוחד: חייב/אפס/פטור, שיעור אפס לשירות לתושב חוץ (30(א)(5)), אילת (5 לחוק אילת; זיכוי 11), פינוי-בינוי 31א(ב)")
    p.add_argument("--mode", choices=["treatment", "zero-service", "eilat-vat", "eilat-credit", "redevelopment"], required=True)
    TRI = argparse.BooleanOptionalAction
    p.add_argument("--rate", type=RATE, default=None, help="שיעור מע\"מ (ברירת מחדל: tax_data vat.rate)")
    p.add_argument("--net", type=NONNEG, default=None, help="treatment: מחיר העסקה ללא מע\"מ")
    p.add_argument("--input-vat", type=NONNEG, default=None, help="treatment: מס תשומות בגין העסקה")
    for f_, h_ in (("recipient-nonresident", "הלקוח תושב חוץ (סעיף 1)"), ("recipient-abroad", "הלקוח נמצא מחוץ לישראל (30(ג))"),
                   ("recipient-il-activity", "ללקוח עסקים/פעילות בישראל (30(ג))"), ("dual-beneficiary", "מוטב כפול (30(א)(5) סיפא)"),
                   ("customs-value", "התמורה חלק מערך הטובין (129–133ט לפקודת המכס)"), ("il-property", "השירות לגבי נכס בישראל (תקנה 12א(א))"),
                   ("reg12a-b-exception", "חריג תקנה 12א(ב)(1)–(3)"), ("visiting-nonresident", "שירות לתושב חוץ אחר בשהותו בישראל (תקנה 12א(ג))"),
                   ("excluded-service", "השירות הוחרג בקביעת שר האוצר (30(א)(5))")):
        p.add_argument("--" + f_, action=TRI, default=None, help="zero-service: " + h_)
    p.add_argument("--kind", choices=["import", "sale-to-eilat", "sale-in-eilat", "real-estate", "service"], default=None, help="eilat-vat: סוג עסקה = סעיף 5(א)/(ב)/(ג)/(ד)/(ה)")
    for f_, h_ in (("second-schedule", "הטובין בתוספת השנייה"), ("for-eilat-use", "לצריכה/שימוש באילת"), ("seller-resident", "המוכר תושב אזור אילת"),
                   ("buyer-resident", "הקונה עוסק תושב אזור אילת"), ("for-eilat-business", "לצורך עסק הקונה באילת"),
                   ("zero-invoice-misuse", "חשבונית אפס הוצגה בכניסה לאילת בלי הטובין"), ("taxi", "הטובין מונית"), ("goods-in-eilat", "הטובין באילת"),
                   ("property-in-eilat", "המקרקעין באילת"), ("association", "פעולה באיגוד מקרקעין"), ("all-association-in-eilat", "כל מקרקעי האיגוד באילת"),
                   ("provider-resident", "נותן השירות תושב אזור אילת"), ("service-in-eilat", "השירות ניתן באילת"), ("subject-in-eilat", "הנכס/האירוע באילת")):
        p.add_argument("--" + f_, action=TRI, default=None, help="eilat-vat: " + h_)
    p.add_argument("--relates-to", choices=["none", "sale", "event"], default="none", help="eilat-vat service: השירות מתייחס לעסקת מכר/אירוע (5(ה))")
    p.add_argument("--eilat-income", type=NONNEG, default=None, help="eilat-credit: הכנסה מיגיעה אישית שהופקה באילת/חבל אילות")
    p.add_argument("--other-income", type=NONNEG, default=0.0, help="eilat-credit: שאר ההכנסה החייבת (ההכנסה מאילת נערמת מעליה)")
    p.add_argument("--months", type=int, default=12, help="eilat-credit: חודשי תושבות בשנה")
    p.add_argument("--full-year", action=TRI, default=None, help="eilat-credit: תושב אילת כל שנת המס (11(א))")
    p.add_argument("--consecutive-12", action=TRI, default=None, help="eilat-credit: תושב אילת 12 חודשים רצופים לפחות (11(ב))")
    p.add_argument("--year", type=int, default=None, help="eilat-credit: שנת מס (2023–2027)")
    p.add_argument("--price", type=NONNEG, default=None, help="redevelopment: מחיר הזכות/שירותי הבנייה ללא מע\"מ")
    p.add_argument("--value-ceiling", type=NONNEG, default=None, help="redevelopment: תקרת השווי (49כב(א)(1) לחוק מיסוי מקרקעין) אם ידועה")
    p.add_argument("--sold-unit-value", type=NONNEG, default=None); p.add_argument("--added-rights-value", type=NONNEG, default=0.0)
    p.add_argument("--unit120-value", type=NONNEG, default=None, help="שווי דירה של 120 מ\"ר באותו מתחם")
    p.add_argument("--unit150-value", type=NONNEG, default=None, help="שווי דירה ב-150%% משטח הנמכרת (עד 200 מ\"ר)")
    p.add_argument("--ceiling-additions", type=NONNEG, default=0.0, help="תוספת שכירות והוצאות כרוכות (49כב(א)(1) סיפא)")
    p.set_defaults(fn=cmd_vat_special)

    p = sub.add_parser("wht-payment", help="ניכוי במקור בתשלום: שירותים/נכסים (תקנה 2), תושב חוץ (170), דיבידנד לתושב חוץ (תקנה 2(ב)), קנס 191א")
    p.add_argument("--kind", choices=["services", "foreign", "foreign-dividend"], required=True)
    TRIW = argparse.BooleanOptionalAction
    p.add_argument("--amount", type=NONNEG, required=True, help="סכום התשלום (בסיס הניכוי; עם --net-agreed — הסכום נטו)")
    p.add_argument("--in-kind-cost", type=NONNEG, default=0.0, help="services: שווי שעלה למשלם בשווה כסף (2(ג)) — נוסף לבסיס")
    p.add_argument("--books-ok", action=TRIW, default=None, help="services: המקבל הוכיח פנקסים קבילים והגשת דוחות / יש אישור בכתב (2(ב))")
    p.add_argument("--below-threshold", action=TRIW, default=None, help="services: התשלום אינו עולה על הסף בסעיף 2(ב) לחוק עסקאות גופים ציבוריים")
    p.add_argument("--approved-rate", type=RATE, default=None, help="שיעור שנקבע בכתב ע\"י פקיד השומה (services: הקטנה בלבד, תקנה 3; foreign: 170(א))")
    p.add_argument("--recipient", choices=["individual", "company"], default=None, help="foreign: יחיד / חבר בני אדם")
    p.add_argument("--certificate", choices=["exempt"], default=None, help="foreign: אישור בכתב — מס שולם / פטור מניכוי (תקנה 2(1)–(2))")
    p.add_argument("--self-liable", action=TRIW, default=None, help="foreign: המשלם אחראי בעצמו לתשלום המס לפי 108–115 (170(ב))")
    p.add_argument("--significant-12m", action=TRIW, default=None, help="foreign-dividend: בעל מניות מהותי במועד הדיבידנד או ב-12 החודשים שקדמו")
    p.add_argument("--nominee-listed", action=TRIW, default=None, help="foreign-dividend: חברה רשומה בבורסה, מניות בחברת רישומים (2(ג))")
    p.add_argument("--net-agreed", action="store_true", help="הסכום שהוזן נטו והמשלם נושא במס — גילום (אריתמטיקה, לא הוראת חוק)")
    p.add_argument("--not-withheld", action="store_true", help="המס לא נוכה בפועל — חישוב קנס 191א")
    p.add_argument("--reasonable-excuse", action=TRIW, default=None, help="היה צדק סביר לאי-הניכוי (191א)")
    p.set_defaults(fn=cmd_wht_payment)

    p = sub.add_parser("angels", help="חוק המלאכים (הוראת שעה עד 31.12.2026): זיכוי ממס למשקיע מלאך (סעיף 2) / ניכוי ממכירה מזכה (סעיף 3)")
    p.add_argument("--mode", choices=["credit", "rollover"], required=True, help="credit = סעיף 2; rollover = סעיף 3")
    p.add_argument("--inv", action="append", required=True, help="AMOUNT:DATE[:PRIOR] השקעה במזומן בחברת מו\"פ; PRIOR = השקעות קודמות באותה חברה שהוטבו (חוזר)")
    p.add_argument("--significant", action="store_true", help="בעל מניות מהותי — שיעור 30%% במקום 25%%")
    p.add_argument("--received", type=NONNEG, default=0.0, help="credit: סכומים שקיבל המשקיע מהחברה (2(ו)) — מופחתים מההשקעה")
    p.add_argument("--taxable-income", type=NONNEG, default=None, help="credit: הכנסה חייבת כוללת בשנת ההשקעה (לתוספת מס יסף 2(ג))")
    p.add_argument("--capital-income", type=NONNEG, default=0.0, help="credit: החלק ההוני בהכנסה החייבת (למס יסף)")
    p.add_argument("--surtax-paid", type=NONNEG, default=None, help="credit: מס יסף בפועל בשנת ההשקעה (חלופה ל---taxable-income)")
    p.add_argument("--tax-available", type=NONNEG, default=None, help="credit: מס שוטף שניתן לקזז בשנת ההשקעה (ליתרה מועברת — 2(ד))")
    p.add_argument("--signing-date", default=None, help="rollover: יום חתימת הסכם המכירה המזכה (3(א))")
    p.add_argument("--real-gain", type=NONNEG, default=None, help="rollover: רווח הון ריאלי ממכירה מזכה (3(ג))")
    p.set_defaults(fn=cmd_angels)

    p = sub.add_parser("penalties", help="קנסות, ריבית והפרשי הצמדה, החזרי מס יתר: interest (159א, 160, 186–187, 190), late-filing (188, 195ב), deficit-fine (191)")
    p.add_argument("--mode", choices=["interest", "late-filing", "deficit-fine"], required=True)
    TRIP = argparse.BooleanOptionalAction
    p.add_argument("--kind", default=None, help="interest: unpaid-tax | refund | advance-late | withholding | generic; late-filing: " + " | ".join(LATE_FILING_KINDS))
    p.add_argument("--amount", type=NONNEG, default=None, help="interest: סכום הבסיס (מס שלא שולם / החזר / מקדמה בפיגור / ניכוי שלא הועבר)")
    p.add_argument("--tax-year", type=int, default=None, help="שנת המס (תום שנת המס = 31.12; תקופת שומה מיוחדת — השתמש ב---from-date)")
    p.add_argument("--from-date", default=None, help="interest: תחילת התקופה במפורש (מחליף את הנגזר מהסעיף)")
    p.add_argument("--to-date", default=None, help="interest: סוף התקופה / יום החישוב")
    p.add_argument("--due-date", default=None, help="interest: מועד התשלום/ההעברה שנקבע (advance-late, withholding); late-filing: המועד החוקי להגשה")
    p.add_argument("--paid-date", default=None, help="interest: יום התשלום בפועל")
    p.add_argument("--payment-date", default=None, help="refund: מועד תשלום המס היתר")
    p.add_argument("--refund-date", default=None, help="refund: יום ההחזר")
    p.add_argument("--report-date", default=None, help="refund: מועד הגשת הדוח (159א(ב))")
    p.add_argument("--assessment-date", default=None, help="refund: יום עריכת השומה (160(א))")
    p.add_argument("--fine-paid-date", default=None, help="advance-late / deficit-fine: יום תשלום הקנס (הפרשים על הקנס — 190(א)(1)(ב); 191(ה))")
    p.add_argument("--index-ratio", type=POS, default=None, help="מקדם עליית מדד שנקבע ידנית (מחליף חיפוש בסדרה; 1.03 = 3%%)")
    p.add_argument("--rate", type=RATE, default=None, help="שיעור ריבית שנתי אחר (159א(א): שר האוצר רשאי לשנות; ברירת מחדל 4%%)")
    p.add_argument("--filed-date", default=None, help="late-filing: יום ההגשה בפועל (או יום החישוב)")
    p.add_argument("--months", type=int, default=None, help="late-filing: חודשי פיגור מלאים (מחליף חישוב מתאריכים)")
    p.add_argument("--monthly-amount", type=NONNEG, default=None, help="late-filing: סכום חודשי מתואם בפועל (188(ח) / 195ה — מהודעה ברשומות)")
    p.add_argument("--year", type=int, default=None, help="late-filing 195ב: שנה לסכום המעודכן")
    p.add_argument("--deficit", type=NONNEG, default=None, help="deficit-fine: סכום הגירעון (191(א))")
    p.add_argument("--tax-due", type=NONNEG, default=None, help="deficit-fine: המס שהנישום חייב בו לפי השומה (בסיס 50%%)")
    p.add_argument("--proved-no-negligence", action=TRIP, default=None, help="deficit-fine: הוכח להנחת דעת פקיד השומה שלא התרשל (191(ב))")
    p.add_argument("--intentional", action=TRIP, default=None, help="deficit-fine: טעמים סבירים להאמין שהגירעון נוצר במזיד (191(ג))")
    p.add_argument("--g1-grounds", action=TRIP, default=None, help="deficit-fine: הגירעון נובע מאחת מעילות 191(ג1)")
    p.add_argument("--g1-imposed", action="store_true", help="deficit-fine: פקיד השומה הטיל קנס לפי 191(ג1)")
    p.add_argument("--indicted", action=TRIP, default=None, help="deficit-fine: הוגש כתב אישום בשל אותו מעשה (191(ג3))")
    p.set_defaults(fn=cmd_penalties)

    p = sub.add_parser("family-transfer", help="מתנה/ירושה במשפחה: סיווג קרבה (97, 88, 62, תקנה 1), פטור מס הכנסה/שבח, מס רכישה (20–21), רציפות מחיר ויום רכישה, 49ו")
    TRIF = argparse.BooleanOptionalAction
    p.add_argument("--asset", choices=["real-estate", "other"], required=True, help="real-estate = מקרקעין (חוק מיסוי מקרקעין); other = נכס הון אחר (פקודה)")
    p.add_argument("--mode", choices=["gift", "inherit"], required=True)
    p.add_argument("--relation", choices=sorted(FAMILY_RELATIONS), required=True, help="קרבת המקבל לנותן/למוריש")
    p.add_argument("--date", default=None, help="יום המתנה / יום פטירת המוריש")
    p.add_argument("--value", type=NONNEG, default=None, help="שווי שוק ביום המתנה/הפטירה")
    p.add_argument("--donor-cost", type=NONNEG, default=None, help="שווי/מחיר מקורי (יתרה) אצל הנותן/המוריש — לרציפות")
    p.add_argument("--donor-acq-date", default=None, help="יום הרכישה אצל הנותן/המוריש")
    p.add_argument("--apt-type", choices=["single", "additional", "non-residential"], default=None, help="real-estate: סיווג הנכס אצל המקבל")
    p.add_argument("--recipient-birth", default=None, help="real-estate דירה: תאריך לידה של המקבל (49ו(ב))")
    p.add_argument("--lived-since", default=None, help="real-estate דירה: מאימתי המקבל מתגורר בה דרך קבע (49ו(א)(2))")
    for f_, h_ in (("donor-individual", "real-estate: הנותן יחיד (62(א))"), ("sibling-source", "הנותן אח/אחות: הזכות התקבלה מהורה/מהורי הורה בלא תמורה או בירושה (62(א))"),
                   ("former-spouse-6m", "בן זוג לשעבר: היה בן זוג ב-6 החודשים שקדמו למכירה (תקנה 1)"), ("recipient-nonresident", "other: המקבל תושב חוץ (97(א)(5))"),
                   ("good-faith", "other: מקבל שאינו קרוב — פקיד השומה שוכנע בתום לב (97(א)(5))"), ("consideration", "קיימת תמורה כלשהי (כולל משכנתה/איזון)"),
                   ("divorce-judgment", "real-estate: ההעברה לפי פסק דין אגב גירושין (4א)"), ("spouse-cohabiting", "real-estate: דירת מגורים לבן זוג המתגורר עמו (תקנה 21)")):
        p.add_argument("--" + f_, action=TRIF, default=None, help=h_)
    p.set_defaults(fn=cmd_family_transfer)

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
