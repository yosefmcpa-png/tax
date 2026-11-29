#!/usr/bin/env python3
"""
מנוע חישובי מס ישראלי — Israeli Tax Solver
==========================================
חישובים דטרמיניסטיים על בסיס scripts/tax_data.json (נתונים מתוארכים).
כל פקודה מדפיסה טבלת Markdown בעברית + JSON (עם --json).

שימוש:
  python calc.py income-tax --income 300000 --credit-points 2.25 [--capital-income 0] [--monthly]
  python calc.py ni --income 25000 --type employee|self-employed [--annual]
  python calc.py purchase-tax --price 2500000 --type single|additional
  python calc.py shevach --sale-price 3000000 --purchase-price 1200000 --purchase-date 2005-03-01 \
                         --sale-date 2026-06-01 [--deductions 0] [--inflation-amount 0] \
                         [--linear-exempt] [--pre2001-rate 0.47]
  python calc.py salary-vs-dividend --profit 600000 [--credit-points 2.25] [--other-income 0]
  python calc.py severance --grant 400000 --years 12 --last-salary 22000
  python calc.py capital-gain --gain 200000 [--significant] [--other-income 0]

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
NI = DATA["national_insurance"]
RE = DATA["real_estate"]


# ── helpers ──────────────────────────────────────────────────────────────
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
    """מס יסף (סעיף 121ב): 3% מעל הסף על כל ההכנסה + 2% נוספים על החלק ההוני שמעל הסף.
    החלק ההוני מחושב כ'קומה עליונה' (הנחה מקובלת) — לאמת בכל מקרה גבולי."""
    s = IT["surtax"]
    thr = threshold if threshold is not None else s["threshold_annual"]
    above = max(0.0, total_taxable - thr)
    capital_above = min(above, max(0.0, capital_part))
    general = above * s["rate_general"]
    extra = capital_above * s["rate_additional_capital"] if additional_capital else 0.0
    return {"threshold": thr, "above": above, "capital_above": capital_above,
            "general": general, "capital_extra": extra, "total": general + extra}


def table(rows: list[tuple[str, str]], title: str) -> str:
    out = [f"### {title}", "", "| פריט | סכום |", "|---|---|"]
    out += [f"| {k} | {v} |" for k, v in rows]
    return "\n".join(out)


def footer() -> str:
    m = DATA["_meta"]
    return (f"\n_נתוני שנת מס {m['tax_year']}, אומתו לאחרונה {m['verified_as_of']}. "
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
    key = "employee" if kind == "employee" else "self_employed"
    r = NI[key]
    ni = reduced * r["reduced"]["ni"] + full * r["full"]["ni"]
    health = reduced * r["reduced"]["health"] + full * r["full"]["health"]
    out = {"monthly_income": monthly, "insurable": base, "ni": ni, "health": health, "total": ni + health}
    if kind == "employee":
        out["employer"] = reduced * NI["employer"]["reduced"] + full * NI["employer"]["full"]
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
    if a.type == "employee":
        rows.append(("חלק מעסיק (חודשי)", ils(r["employer"])))
    else:
        rows.append(("ניכוי מותר לפי סעיף 47א (52% מב\"ל, חודשי)", ils(r["deductible_52pct_of_ni"])))
    label = "שכיר" if a.type == "employee" else "עצמאי"
    return {"result": r, "markdown": table(rows, f"ביטוח לאומי ובריאות — {label}")}


# ── purchase tax ─────────────────────────────────────────────────────────
def cmd_purchase_tax(a) -> dict:
    key = "purchase_tax_single_apartment" if a.type == "single" else "purchase_tax_additional_apartment"
    tax, rows = bracketed(a.price, RE[key])
    lines = [f"| {ils(b['from'])} – {ils(b['to'])} | {pct(b['rate'])} | {ils(b['tax'])} |" for b in rows]
    label = "דירה יחידה" if a.type == "single" else "דירה נוספת"
    md = [f"### מס רכישה — {label}", "", "| טווח שווי | שיעור | מס |", "|---|---|---|", *lines, "",
          f"**סה\"כ מס רכישה: {ils(tax)}** (שיעור אפקטיבי {pct(tax / a.price if a.price else 0)})",
          "", f"_{RE['purchase_tax_note']}_"]
    if a.type == "single":
        alt, _ = bracketed(a.price, RE["purchase_tax_additional_apartment"])
        md.append(f"\nלהשוואה — אילו סווגה כדירה נוספת: {ils(alt)} (פער {ils(alt - tax)}).")
    return {"result": {"tax": tax, "brackets": rows}, "markdown": "\n".join(md)}


# ── shevach (capital gains on real estate), linear ──────────────────────
D2001 = date(2001, 11, 7)
D2012 = date(2012, 1, 1)
D2014 = date(2014, 1, 1)


def _days(a: date, b: date) -> int:
    return max(0, (b - a).days)


def cmd_shevach(a) -> dict:
    p, s = date.fromisoformat(a.purchase_date), date.fromisoformat(a.sale_date)
    if s <= p:
        raise SystemExit("תאריך מכירה חייב להיות אחרי תאריך רכישה")
    nominal = a.sale_price - a.purchase_price - a.deductions
    if a.cpi_purchase and a.cpi_sale:
        # סכום אינפלציוני על מחיר הרכישה (ניכויים מתואמים לפי מועד הוצאתם — להוסיף ידנית אם מהותי)
        a.inflation_amount = a.purchase_price * (a.cpi_sale / a.cpi_purchase - 1)
    real = nominal - a.inflation_amount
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
          f"| סכום אינפלציוני | {ils(a.inflation_amount)} |", f"| **שבח ריאלי** | **{ils(real)}** |", "",
          "| תקופה | ימים | שבח מיוחס | שיעור | מס |", "|---|---|---|---|---|"]
    md += [f"| {r['period']} | {r['days']:,} | {ils(r['gain'])} | {pct(r['rate'])} | {ils(r['tax'])} |" for r in rows]
    md += ["", f"**מס שבח משוער: {ils(tax)}**"]
    notes = ["הסכום האינפלציוני מחושב לפי מדד המחירים לצרכן (סעיף 47) — אם לא סופק, השבח הריאלי מוערך ביתר.",
             "סכום אינפלציוני שנצבר עד 31.12.1993 חייב ב-10% — לא כלול בחישוב.",
             "מס יסף: שבח מעל הסף השנתי חייב ב-3%+2% (הכנסה הונית) — לבדוק לפי סך הכנסות השנה."]
    if not a.linear_exempt:
        notes.insert(0, f"החלק שעד 7.11.2001 חויב לפי הנחת שיעור {pct(a.pre2001_rate)} — בפועל לפי מדרגות המס של המוכר בשנת המכירה.")
    else:
        notes.insert(0, RE["linear_exempt_note"])
    md += ["", "**הערות:**", *[f"- {n}" for n in notes]]
    return {"result": {"nominal": nominal, "real": real, "tax": tax, "periods": rows}, "markdown": "\n".join(md)}


# ── salary vs dividend (controlling shareholder) ─────────────────────────
def salary_net_from_cost(cost: float, credit_points: float, other_income: float) -> dict:
    """Find gross salary G such that G + employer NI = cost (annual)."""
    lo, hi = 0.0, cost
    for _ in range(80):
        g = (lo + hi) / 2
        emp = ni_calc(g / 12, "employee")["employer"] * 12
        if g + emp > cost:
            hi = g
        else:
            lo = g
    g = lo
    emp = ni_calc(g / 12, "employee")["employer"] * 12
    ni_emp = ni_calc(g / 12, "employee")["total"] * 12
    it_total = income_tax_calc(g + other_income, credit_points)["total_tax"]
    it_other = income_tax_calc(other_income, credit_points)["total_tax"] if other_income else 0.0
    it = it_total - it_other
    net = g - it - ni_emp
    return {"gross": g, "employer_ni": emp, "income_tax": it, "employee_ni": ni_emp, "net": net}


def cmd_salary_vs_dividend(a) -> dict:
    P = a.profit
    sal = salary_net_from_cost(P, a.credit_points, a.other_income)

    corp = P * DATA["corporate"]["corporate_tax_rate"]
    div = P - corp
    div_tax = div * IT["passive_income_rates"]["dividend_significant_shareholder"]
    st = surtax(a.other_income + div, div)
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
    return {"result": {"salary": sal, "dividend": {"corp_tax": corp, "gross": div, "div_tax": div_tax,
                                                   "surtax": st, "net": div_net}},
            "markdown": "\n".join(md)}


# ── severance ────────────────────────────────────────────────────────────
def cmd_severance(a) -> dict:
    per_year = min(IT["severance_exemption_per_year"], 1.5 * a.last_salary)
    exempt = min(a.grant, per_year * a.years)
    taxable = a.grant - exempt
    spread_years = min(6, int(a.years // 4)) if a.years >= 6 else 0
    md = table([
        ("מענק פרישה ברוטו", ils(a.grant)),
        ("תקרת פטור לשנת עבודה (הנמוך מ-13,750 ל-1.5 משכורות)", ils(per_year)),
        (f"פטור × {a.years:g} שנים", ils(exempt)),
        ("**חלק חייב במס**", f"**{ils(taxable)}**"),
        ("שנות פריסה קדימה מקסימליות (שנה לכל 4 שנות עבודה, עד 6)", str(spread_years)),
    ], "פטור ממס על מענק פרישה — סעיף 9(7א)")
    md += ("\n\n_שיקולים: ניצול הפטור מקטין את 'סל הפטור' לקצבה (נוסחת השוויון בקיבוע זכויות, טופס 161ד); "
           "רצף קצבה/רצף פיצויים (טופס 161א) כחלופה; פריסה אחורה/קדימה בבקשה לפקיד השומה._")
    return {"result": {"exempt": exempt, "taxable": taxable, "spread_years": spread_years}, "markdown": md}


# ── capital gain (securities) ────────────────────────────────────────────
def cmd_capital_gain(a) -> dict:
    rate = IT["passive_income_rates"]["capital_gain_real_significant_shareholder" if a.significant
                                      else "capital_gain_real_regular"]
    base = a.gain * rate
    st = surtax(a.other_income + a.gain, a.gain)
    total = base + st["total"]
    md = table([
        ("רווח הון ריאלי", ils(a.gain)),
        (f"מס בשיעור {pct(rate)}", ils(base)),
        ("מס יסף 3%", ils(st["general"])),
        ("מס יסף נוסף 2% (הכנסה הונית)", ils(st["capital_extra"])),
        ("**סה\"כ מס**", f"**{ils(total)}**"),
        ("שיעור אפקטיבי", pct(total / a.gain if a.gain else 0)),
    ], "מס רווח הון — ניירות ערך / נכס הוני")
    md += "\n\n_קיזוז הפסדים (סעיף 92): הפסד הון מקוזז כנגד רווח הון; הפסד מני\"ע גם כנגד דיבידנד/ריבית מאותם ני\"ע (בשיעור שאינו עולה על שיעור המס החל)._"
    return {"result": {"tax": base, "surtax": st, "total": total}, "markdown": md}


# ── CLI ──────────────────────────────────────────────────────────────────
def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser(description="Israeli tax calculations (tax_data.json)")
    ap.add_argument("--json", action="store_true", help="הדפס גם JSON")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("income-tax"); p.add_argument("--income", type=float, required=True)
    p.add_argument("--credit-points", type=float, default=2.25)
    p.add_argument("--capital-income", type=float, default=0.0, help="הכנסה הונית באותה שנה (לחישוב מס יסף)")
    p.add_argument("--monthly", action="store_true", help="ההכנסה שהוזנה היא חודשית")
    p.add_argument("--year", type=int, default=None, help="שנת מס (ברירת מחדל: שנת הנתונים הנוכחית; קיימות גם 2023-2025)")
    p.set_defaults(fn=cmd_income_tax)

    p = sub.add_parser("ni"); p.add_argument("--income", type=float, required=True)
    p.add_argument("--type", choices=["employee", "self-employed"], default="employee")
    p.add_argument("--annual", action="store_true", help="ההכנסה שהוזנה היא שנתית")
    p.set_defaults(fn=cmd_ni)

    p = sub.add_parser("purchase-tax"); p.add_argument("--price", type=float, required=True)
    p.add_argument("--type", choices=["single", "additional"], default="single")
    p.set_defaults(fn=cmd_purchase_tax)

    p = sub.add_parser("shevach")
    for f in ("sale-price", "purchase-price"):
        p.add_argument(f"--{f}", type=float, required=True)
    p.add_argument("--purchase-date", required=True); p.add_argument("--sale-date", required=True)
    p.add_argument("--deductions", type=float, default=0.0)
    p.add_argument("--inflation-amount", type=float, default=0.0)
    p.add_argument("--cpi-purchase", type=float, default=None, help="מדד המחירים לצרכן הידוע ביום הרכישה")
    p.add_argument("--cpi-sale", type=float, default=None, help="מדד המחירים לצרכן הידוע ביום המכירה (אותו בסיס)")
    p.add_argument("--linear-exempt", action="store_true", help="חישוב לינארי מוטב לדירת מגורים")
    p.add_argument("--pre2001-rate", type=float, default=0.47)
    p.set_defaults(fn=cmd_shevach)

    p = sub.add_parser("salary-vs-dividend"); p.add_argument("--profit", type=float, required=True)
    p.add_argument("--credit-points", type=float, default=2.25)
    p.add_argument("--other-income", type=float, default=0.0)
    p.set_defaults(fn=cmd_salary_vs_dividend)

    p = sub.add_parser("severance"); p.add_argument("--grant", type=float, required=True)
    p.add_argument("--years", type=float, required=True); p.add_argument("--last-salary", type=float, required=True)
    p.set_defaults(fn=cmd_severance)

    p = sub.add_parser("capital-gain"); p.add_argument("--gain", type=float, required=True)
    p.add_argument("--significant", action="store_true")
    p.add_argument("--other-income", type=float, default=0.0)
    p.set_defaults(fn=cmd_capital_gain)

    a = ap.parse_args(argv)
    out = a.fn(a)
    print(out["markdown"])
    print(footer())
    if a.json:
        print("\n```json\n" + json.dumps(out["result"], ensure_ascii=False, indent=2, default=str) + "\n```")


if __name__ == "__main__":
    main(sys.argv[1:])
