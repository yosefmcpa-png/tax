#!/usr/bin/env python3
"""
מנוע הזדמנויות — סריקת פרופיל לקוח ומציאת חיסכון מס, החזרים ומועדים, מחושבים בש"ח וממוינים.

  python opportunities.py --input client.json [--today 2026-11-29]

תאריכים: YYYY-MM-DD או DD.MM.YYYY. הסך המודפס הוא "חיסכון מרבי בר-השגה" — מערך עקבי אחד: פריטים בלעדיים
(למשל משכורת מיטבית מול תוספת 81ב; דחיית רכישת דירה מול פטור דירה יחידה במכירה) לא נספרים יחד, וכשחשיפת 62א
סבירה — אופטימיזציית משכורת/דיבידנד ו-81ב מושהות ואינן נספרות.

פרופיל (כל השדות אופציונליים):
{
  "name": "...", "year": 2026, "gender": "m|f", "credit_points_claimed": 2.25,
  "salary_annual": 300000, "business_income": 0, "self_employed": false, "marginal_rate": 0.31,
  "employers_this_year": 1,
  "degree_completed_year": 2024, "degree_points_claimed": false,
  "aliyah_date": null, "discharge_date": null,
  "children_birth_years": [2019, 2023], "child_points_claimed": true,
  "donations_annual": 5000, "donations_claimed": false,
  "pension_deposit_self": 0, "study_fund_deposit_self": 0,
  "rent_monthly_residential": 0, "rent_track": "regular|10pct|exempt",
  "planned_purchase": {"type": "additional", "price": 2000000, "date": "2026-12-20"},
  "planned_capital_gain": 900000, "other_capital_income": 0,
  "controlling_shareholder": {"profit_before_salary": 900000, "monthly_salary": 15000,
                              "accumulated_profits": 3000000, "expenses": 400000, "net_assets": 500000,
                              "dividends_this_year": 0, "employees": 1, "main_client_share": 0.9},
  "apartments": [{"bought": "2009-03-01", "residence": false}, {"bought": "2016-01-01", "residence": true}],
  "years_not_filed_refund": [2021, 2022, 2023, 2024, 2025]
}
התוצאה היא הערכה ראשונית לפי חוק ונתונים מאומתים — כל הזדמנות מחייבת בדיקת עובדות לפני ביצוע.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import calc  # noqa: E402

CP = calc.IT["credit_point_annual"]


def ils(x):
    return calc.ils(x)


def _num(p, k, default=0.0):
    v = p.get(k, default)
    if v is None:
        return default
    if isinstance(v, (int, float)) and v < 0 and k not in ("planned_capital_gain",):
        raise SystemExit(f"שדה '{k}' שלילי ({v}) בפרופיל")
    return v


def exposure_62a(cs: dict, credit_points: float, other_income: float, year=None) -> dict:
    """62א(א)(2)–(3): הכנסת חברת המעטים מפעילות בעל השליטה "תיחשב כהכנסתו של היחיד" מיגיעה אישית.
    חשיפה = מס ההכנסה המיידי אם יוחס הרווח שנותר בחברה (אחרי עלות המשכורת) ליחיד, נערם מעל משכורתו והכנסתו האחרת,
    פחות המס המיידי במבנה הנוכחי (מס חברות 23% על היתרה + מס דיבידנד על הדיבידנד שחולק בפועל). לא כולל ב"ל על ההכנסה המיוחסת."""
    P = cs["profit_before_salary"]
    m = cs.get("monthly_salary", 0)
    emp = calc.ni_calc(m, "controlling")["employer"] * 12
    g = m * 12
    residual = max(0.0, P - g - emp)
    base = other_income + g
    it_base = calc.income_tax_calc(base, credit_points, year=year)["total_tax"]
    it_attr = calc.income_tax_calc(base + residual, credit_points, year=year)["total_tax"] - it_base
    corp = residual * calc.DATA["corporate"]["corporate_tax_rate"]
    div = min(cs.get("dividends_this_year", 0), residual * (1 - calc.DATA["corporate"]["corporate_tax_rate"]))
    div_tax = div * calc.IT["passive_income_rates"]["dividend_significant_shareholder"]
    current = corp + div_tax
    # מול חלוקה מלאה (כל היתרה כדיבידנד)
    full_div = residual * (1 - calc.DATA["corporate"]["corporate_tax_rate"])
    yp = calc.year_params(year)
    st_full = calc.surtax(base + full_div, full_div, yp["surtax"], yp["year"] >= 2025)["total"] - \
        calc.surtax(base, 0.0, yp["surtax"], yp["year"] >= 2025)["total"]
    full = corp + full_div * calc.IT["passive_income_rates"]["dividend_significant_shareholder"] + st_full
    return {"residual": residual, "attributed_tax": it_attr, "current_tax": current, "exposure": it_attr - current,
            "vs_full_distribution": it_attr - full}


def scan(p: dict, today: date) -> list[dict]:
    O = []
    year = p.get("year")
    cp = _num(p, "credit_points_claimed", 2.25)
    salary = _num(p, "salary_annual"); biz = _num(p, "business_income")
    labor_income = salary + biz           # M9: כל הכנסת היגיעה האישית — שכר + עסק
    mr = p.get("marginal_rate") or (calc.income_tax_calc(labor_income, cp, year=year)["marginal_rate"] or 0.0)

    def add(title, value, action, basis, deadline="", certainty="גבוהה", key=None, group=None, counted=True, risk=False):
        O.append({"title": title, "value": round(value), "action": action, "basis": basis, "deadline": deadline,
                  "certainty": certainty, "key": key or title, "group": group, "counted": counted, "risk": risk, "notes": []})
        return O[-1]

    # 1. מס רכישה — הוראת שעה (H1: השוואת תאריכים כתאריך, לא כמחרוזת)
    pp = p.get("planned_purchase")
    purchase_item = None
    if pp and pp.get("type") == "additional":
        pdate = calc.parse_date(pp["date"]) if pp.get("date") else today
        rule = calc.purchase_tax_rule("additional", pdate)
        temp, _ = calc.bracketed(pp["price"], calc.RE["purchase_tax_additional_apartment"])
        perm, _ = calc.bracketed(pp["price"], calc.RE["purchase_tax_additional_apartment_permanent"])
        end = calc.parse_date(calc.RE.get("purchase_tax_additional_apartment_temp_until", "2026-12-31"))
        if pdate <= end and perm < temp:
            purchase_item = add("דחיית רכישת דירה נוספת לאחר תום הוראת השעה", temp - perm,
                f"רכישה (יום חתימת החוזה/המכירה) מ-{(end.replace(year=end.year + 1, month=1, day=1)).strftime('%d.%m.%Y')} — "
                f"מס {ils(perm)} במקום {ils(temp)}, **בכפוף לכך שלא יוצא צו הארכה**"
                + ("" if pp.get("date") else f" (לא צוין מועד — הונח {today.strftime('%d.%m.%Y')})"),
                "חוק מיסוי מקרקעין 9(ג1ו), 9(ג1ג)(1)", f"החלטה לפני {end.strftime('%d.%m.%Y')}", "בינונית — תלוי בצו הארכה",
                key="purchase_delay")

    # 2. תואר אקדמי (40ג)
    dy = p.get("degree_completed_year")
    if dy and not p.get("degree_points_claimed"):
        years = [y for y in range(dy + 1, dy + 4) if y <= today.year and y >= today.year - 6]
        if dy >= 2023 and years:  # שנה אחת להשלמה 2014–2022; מ-2023 עד 3 שנים — לאמת לפי 40ג
            add("נקודות זיכוי לתואר אקדמי שלא נוצלו", len(years) * CP,
                f"דרישה בדוח/טופס 135 לשנים {years}", "פקודה 40ג", "עד 6 שנים אחורה")

    # 3. תרומות (46)
    dn = _num(p, "donations_annual")
    if dn and not p.get("donations_claimed"):
        add("זיכוי 35% על תרומות שלא נדרש", 0.35 * dn, "הגשת קבלות 46 בדוח/בתיאום", "פקודה 46(א)", "עד 6 שנים אחורה")

    # 4. עצמאי — פנסיה וקרן השתלמות
    if p.get("self_employed"):
        inc = biz
        P = calc.DATA["pension"]
        base = min(inc, P["self_employed_qualifying_income_cap_annual"])
        optimal = base * (P["self_deduction_rate"] + P["self_credit_rate"])
        dep = _num(p, "pension_deposit_self")
        if dep < optimal:
            gap = optimal - dep
            saving = min(gap, max(0, base * P["self_deduction_rate"] - dep)) * mr + \
                min(max(0, gap - max(0, base * P["self_deduction_rate"] - dep)), base * P["self_credit_rate"]) * 0.35
            add("השלמת הפקדה לפנסיה (עצמאי)", saving, f"הפקדה נוספת של כ-{ils(gap)} עד 31.12", "פקודה 47, 45א", "31.12 של שנת המס", "גבוהה (תקרות 2026 — לאמת)")
        sf_cap = min(calc.DATA["savings"]["study_fund_self_employed_deductible_cap"], inc * 0.045)
        sf = _num(p, "study_fund_deposit_self")
        if sf < sf_cap:
            add("השלמת קרן השתלמות (עצמאי)", (sf_cap - sf) * mr, f"הפקדה נוספת של {ils(sf_cap - sf)}", "פקודה 17(5א)", "31.12 של שנת המס")

    # 5. שכירות למגורים — מסלול (M9: נערם מעל שכר + עסק; H6: אחרי נקודות זיכוי)
    rm = _num(p, "rent_monthly_residential")
    if rm:
        class A: pass
        a = A(); a.monthly_rent = rm; a.other_income = labor_income; a.expenses = _num(p, "rent_expenses")
        a.depreciation = _num(p, "rent_depreciation"); a.credit_points = cp; a.age60 = p.get("age60", False); a.year = year
        r = calc.cmd_rent(a)["result"]
        cur = {"exempt": r["exempt"], "10pct": r["ten"], "regular": r["regular"]}.get(p.get("rent_track", "regular"), r["regular"])
        best = min(r["exempt"], r["ten"], r["regular"])
        if cur - best > 100:
            add(f"מעבר למסלול שכירות זול יותר ({r['best']})", cur - best, "בחירת המסלול בדוח השנתי; ב-10% — תשלום עד 30 יום מתום השנה",
                "חוק הפטור לשכירות 2; פקודה 122", "דוח השנה")

    # 6. מס יסף — פיזור מימוש
    cg = p.get("planned_capital_gain", 0) or 0
    if cg > 0:
        y1 = calc.surtax(labor_income + cg, cg + _num(p, "other_capital_income"))["total"]
        half = cg / 2
        y2 = 2 * calc.surtax(labor_income + half, half + _num(p, "other_capital_income") / 2)["total"]
        if y1 - y2 > 500:
            add("פיצול מימוש רווח הון בין שתי שנות מס", y1 - y2, "מימוש חלק מהנכס עד 31.12 והיתרה בינואר", "פקודה 121ב(א),(א1)", "31.12")

    # 7. בעל שליטה — 62א תחילה (H10), ואז אופטימיזציה ו-81ב כחלופות בלעדיות
    cs = p.get("controlling_shareholder")
    if cs:
        m = cs.get("monthly_salary", 0)
        other_cs = biz + max(0.0, salary - 12 * m)     # M9: הכנסה אחרת מלבד המשכורת מהחברה
        likely_62a = cs.get("main_client_share", 0) >= 0.7 and cs.get("employees", 0) < 4
        if cs.get("main_client_share", 0) >= 0.7:
            ex = exposure_62a(cs, cp, other_cs, year)
            it = add("חשיפת 62א — חברת שירותים אישיים (סיכון, לא חיסכון)", max(0.0, ex["exposure"]),
                     f"ייחוס {ils(ex['residual'])} רווח לבעל השליטה כהכנסת עבודה: מס {ils(ex['attributed_tax'])} במקום {ils(ex['current_tax'])} "
                     f"במבנה הנוכחי (מס חברות + דיבידנד שחולק); מול חלוקה מלאה כדיבידנד — הפרש {ils(ex['vs_full_distribution'])} "
                     "(שלילי = הייחוס זול מחלוקה מלאה; החשיפה היא בעיקר אובדן דחיית המס בחברה). "
                     "ללא ב\"ל על ההכנסה המיוחסת. בדיקת 22 חודשים מתוך 36, מספר מועסקים (≥4 פוטר — 62א(א)(5)) ו-62א(א1); "
                     "שקילת דיווח/שינוי מבנה אמיתי",
                     "פקודה 62א(א)(2),(3),(5), 62א(א1)", "לפני הגשת הדוח",
                     "סיכון — סביר" if likely_62a else "סיכון — נמוך (4+ מועסקים)", key="62a", counted=False, risk=True)
        hold = " — **מושהה: 62א סביר; אם ההכנסה מיוחסת ליחיד, ההמלצה אינה רלוונטית במתכונת זו**" if likely_62a else ""

        class B: pass
        b = B(); b.profit = cs["profit_before_salary"]; b.credit_points = cp; b.other_income = other_cs; b.step = 500; b.year = year
        best = calc.cmd_optimize(b)["result"]
        cur_pt = calc.optimize_point(cs["profit_before_salary"], m, cp, other_cs, year)
        cur_net = cur_pt[2] if cur_pt else 0.0
        opt_item = None
        if best["best_total_net"] - cur_net > 1000:
            opt_item = add("משכורת חודשית מיטבית לבעל השליטה", best["best_total_net"] - cur_net,
                f"משכורת {ils(best['best_monthly_salary'])} לחודש במקום {ils(m)} (בהנחת חלוקת כל היתרה כדיבידנד באותה שנה)" + hold,
                "פקודה 121, 125ב; חוק הב\"ל", "מתחילת החודש הבא", "מותנה בשלילת 62א" if likely_62a else "גבוהה",
                key="salary_opt", group="cs_profit", counted=not likely_62a)
        r81_item = None
        if cs.get("accumulated_profits"):
            r81 = calc.retained_calc(cs["accumulated_profits"], cs.get("expenses", 0), cs.get("avg_expenses", 0),
                                     cs.get("net_assets", 0), cs.get("companies_controlled", 1), cs.get("waivers", 0),
                                     cs.get("dividends_this_year", 0), None, cs.get("losses_this_year", 0),
                                     cs.get("exempt_profits", 0), cs.get("prev_excess"))
            if r81["tax"] > 0:
                r81_item = add("תוספת 2% על רווחים שלא חולקו (81ב) — ניתנת לאיפוס", r81["tax"],
                    f"דיבידנד מינימלי {ils(r81['min_dividend'])} ({r81['min_dividend_rule']}); "
                    "השקעה בנכסים תפעוליים (81ג(א)(3)) — רק בטעם מסחרי אמיתי: רכישה בסוף שנה רק כדי להגדיל את הרצפה חשופה "
                    "להתעלמות לפי סעיף 86 (עסקה מלאכותית) ולקנס 191(ג1); בדיקת ויתור חברות אחיות על ה-750K ורווחים נצברים פטורים"
                    + ("" if cs.get("prev_excess") is not None else "; מבחן 81ב(ב)(2) — בהנחה שעודפי השנה הקודמת = עודפי השנה")
                    + hold,
                    "פקודה 81א–81ג, 86", "31.12 של שנת המס", "מותנה בשלילת 62א" if likely_62a else "בינונית",
                    key="retained_2pct", group="cs_profit", counted=not likely_62a)
        if opt_item and r81_item:
            for x, other in ((opt_item, r81_item), (r81_item, opt_item)):
                x["notes"].append(f"בלעדי מול \"{other['title']}\": האופטימיזציה מניחה חלוקת כל היתרה, ו-81ב מחושב על אפס דיבידנד — "
                                  "תרחישים שונים; בסך נספר רק הגבוה")

    # 8. החזר מס שכיר — שנים פתוחות
    yrs = p.get("years_not_filed_refund") or []
    if p.get("employers_this_year", 1) > 1:
        add("תיאום מס בין מעסיקים", 0, "טופס 116 — מניעת ניכוי ביתר", "תקנות ניכוי מהשכר", "מיידי", "גבוהה")
    refundable = [y for y in yrs if y >= today.year - 6]
    if refundable:   # L7: אין שנים פתוחות — אין ממצא
        add("בדיקת החזרי מס לשנים פתוחות", 0, f"בחינת שנים {refundable} (עד 6 שנים אחורה): נקודות, תרומות, עבודה חלקית, הפסדי ני\"ע", "פקודה 160", "השנה הוותיקה ביותר נסגרת ב-31.12", "לבדיקה")

    # 9. דירות — לינארי מוטב וסדר מכירות
    apts = p.get("apartments") or []
    pre14 = [x for x in apts if calc.parse_date(x.get("bought", "9999-12-31")) < date(2014, 1, 1) and not x.get("residence")]
    if len(apts) >= 2 and pre14:
        sale_item = add("סדר מכירת דירות — לינארי מוטב + פטור לדירה האחרונה", 0,
            "מכירת הדירה שנקנתה לפני 2014 ראשונה (פטור יחסי עד 1.1.2014), ואחר כך הדירה הנותרת כדירה יחידה בפטור",
            "חוק מיסוי מקרקעין 48א(ב2), 49ב(2)", "לפני חתימת חוזה", "גבוהה", key="sale_order")
        if purchase_item:
            for x in (purchase_item, sale_item):
                x["group"] = "apartments"
            sale_item["notes"].append("מתנגש עם רכישת הדירה הנוספת: לאחר הרכישה הדירה הנותרת אינה 'דירה יחידה' (49ב(2)) — "
                                      "הפטור מחייב מכירה לפני הרכישה או בחינת 49ב(2)/49ה; לתכנן את הסדר יחד")
            purchase_item["notes"].append("תלוי בתוכנית המכירות: רכישה תשלול את פטור הדירה היחידה בדירה הנותרת (49ב(2))")

    # 10. עולה חדש
    ad = p.get("aliyah_date")
    if ad:
        d = calc.parse_date(ad)
        add("עולה חדש — פטור על הכנסות מחו\"ל ונקודות זיכוי", 0,
            "סעיף 14 (10 שנים) למעט עבודה המבוצעת בישראל; " + ("חובת דיווח (תיקון 272) — הגיע מ-2026" if d.year >= 2026 else "פטור מדיווח נמשך (הגיע לפני 2026)"),
            "פקודה 14, 35, 4א", "", "גבוהה")
    O.sort(key=lambda o: (not o["risk"], -o["value"]))
    return O


def best_consistent(O: list[dict]) -> tuple[float, set[str]]:
    """H10: סך בר-השגה — כל הפריטים הנספרים, ובכל קבוצה בלעדית רק הגבוה."""
    chosen, groups = set(), {}
    for o in O:
        if not o["counted"] or o["risk"]:
            continue
        if o["group"]:
            g = groups.get(o["group"])
            if g is None or o["value"] > g["value"]:
                groups[o["group"]] = o
        else:
            chosen.add(o["key"])
    chosen |= {o["key"] for o in groups.values()}
    return sum(o["value"] for o in O if o["key"] in chosen), chosen


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--input", required=True); ap.add_argument("--today", default=date.today().isoformat())
    a = ap.parse_args()
    p = json.loads(Path(a.input).read_text(encoding="utf-8"))
    today = calc.parse_date(a.today)
    O = scan(p, today)
    total, chosen = best_consistent(O)
    print(f"# מפת הזדמנויות — {p.get('name', 'לקוח')}\n")
    print(f"**חיסכון מרבי בר-השגה: {ils(total)}** · {len(O)} ממצאים "
          "(סך של מערך פריטים עקבי אחד: בכל קבוצת חלופות בלעדיות נספרה רק הגבוהה; פריטי סיכון ופריטים מושהים — לא נספרו)\n")
    risks = [o for o in O if o["risk"] and o["value"]]
    for o in risks:
        print(f"**⚠️ חשיפה לבדיקה לפני כל המלצה: {o['title']} — כ-{ils(o['value'])}**\n")
    print("| # | הזדמנות | ערך משוער | בסך? | פעולה | בסיס חוקי | מועד | ודאות |\n|---|---|---|---|---|---|---|---|")
    for i, o in enumerate(O, 1):
        v = ils(o["value"]) if o["value"] else "—"
        if o["risk"]:
            inc = "סיכון"
        elif o["key"] in chosen:
            inc = "כן"
        elif not o["counted"]:
            inc = "לא — מושהה"
        elif o["group"]:
            inc = "לא — חלופה בלעדית"
        else:
            inc = "כן"
        notes = "".join(f" ⟵ {n}" for n in o["notes"])
        print(f"| {i} | {o['title']} | **{v}** | {inc} | {o['action']}{notes} | {o['basis']} | {o['deadline']} | {o['certainty']} |")
    print("\n_הערכה ראשונית לפי נוסח החוק והנתונים המאומתים (tax_data.json). כל ממצא מחייב בדיקת עובדות ומסמכים לפני ביצוע._")


if __name__ == "__main__":
    main()
