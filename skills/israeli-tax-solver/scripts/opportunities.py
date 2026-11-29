#!/usr/bin/env python3
"""
מנוע הזדמנויות — סריקת פרופיל לקוח ומציאת חיסכון מס, החזרים ומועדים, מחושבים בש"ח וממוינים.

  python opportunities.py --input client.json [--today 2026-11-29]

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


def scan(p: dict, today: date) -> list[dict]:
    O = []
    mr = p.get("marginal_rate") or (calc.income_tax_calc(p.get("salary_annual", 0) + p.get("business_income", 0), 2.25)["marginal_rate"] or 0.0)

    def add(title, value, action, basis, deadline="", certainty="גבוהה"):
        O.append({"title": title, "value": round(value), "action": action, "basis": basis, "deadline": deadline, "certainty": certainty})

    # 1. מס רכישה — הוראת שעה
    pp = p.get("planned_purchase")
    if pp and pp.get("type") == "additional":
        temp, _ = calc.bracketed(pp["price"], calc.RE["purchase_tax_additional_apartment"])
        perm, _ = calc.bracketed(pp["price"], calc.RE["purchase_tax_additional_apartment_permanent"])
        end = calc.RE.get("purchase_tax_additional_apartment_temp_until", "2026-12-31")
        if pp.get("date", "") <= end and perm < temp:
            add("דחיית רכישת דירה נוספת לאחר תום הוראת השעה", temp - perm,
                f"רכישה (יום חתימת החוזה/המכירה) מ-1.1.2027 — מס {ils(perm)} במקום {ils(temp)}, **בכפוף לכך שלא יוצא צו הארכה**",
                "חוק מיסוי מקרקעין 9(ג1ו), 9(ג1ג)(1)", "החלטה לפני 31.12.2026", "בינונית — תלוי בצו הארכה")

    # 2. תואר אקדמי (40ג)
    dy = p.get("degree_completed_year")
    if dy and not p.get("degree_points_claimed"):
        years = [y for y in range(dy + 1, dy + 4) if y <= today.year and y >= today.year - 6]
        if dy >= 2023:  # שנה אחת להשלמה 2014–2022; מ-2023 עד 3 שנים — לאמת לפי 40ג
            add("נקודות זיכוי לתואר אקדמי שלא נוצלו", len(years) * CP,
                f"דרישה בדוח/טופס 135 לשנים {years}", "פקודה 40ג", "עד 6 שנים אחורה")

    # 3. תרומות (46)
    dn = p.get("donations_annual", 0)
    if dn and not p.get("donations_claimed"):
        add("זיכוי 35% על תרומות שלא נדרש", 0.35 * dn, "הגשת קבלות 46 בדוח/בתיאום", "פקודה 46(א)", "עד 6 שנים אחורה")

    # 4. עצמאי — פנסיה וקרן השתלמות
    if p.get("self_employed"):
        inc = p.get("business_income", 0)
        P = calc.DATA["pension"]
        base = min(inc, P["self_employed_qualifying_income_cap_annual"])
        optimal = base * (P["self_deduction_rate"] + P["self_credit_rate"])
        dep = p.get("pension_deposit_self", 0)
        if dep < optimal:
            gap = optimal - dep
            saving = min(gap, max(0, base * P["self_deduction_rate"] - dep)) * mr + \
                min(max(0, gap - max(0, base * P["self_deduction_rate"] - dep)), base * P["self_credit_rate"]) * 0.35
            add("השלמת הפקדה לפנסיה (עצמאי)", saving, f"הפקדה נוספת של כ-{ils(gap)} עד 31.12", "פקודה 47, 45א", "31.12 של שנת המס", "גבוהה (תקרות 2026 — לאמת)")
        sf_cap = min(calc.DATA["savings"]["study_fund_self_employed_deductible_cap"], inc * 0.045)
        sf = p.get("study_fund_deposit_self", 0)
        if sf < sf_cap:
            add("השלמת קרן השתלמות (עצמאי)", (sf_cap - sf) * mr, f"הפקדה נוספת של {ils(sf_cap - sf)}", "פקודה 17(5א)", "31.12 של שנת המס")

    # 5. שכירות למגורים — מסלול
    rm = p.get("rent_monthly_residential", 0)
    if rm:
        class A: pass
        a = A(); a.monthly_rent = rm; a.other_income = p.get("salary_annual", 0); a.expenses = p.get("rent_expenses", 0)
        a.depreciation = p.get("rent_depreciation", 0); a.credit_points = 0.0; a.age60 = p.get("age60", False)
        r = calc.cmd_rent(a)["result"]
        cur = {"exempt": r["exempt"], "10pct": r["ten"], "regular": r["regular"]}.get(p.get("rent_track", "regular"), r["regular"])
        best = min(r["exempt"], r["ten"], r["regular"])
        if cur - best > 100:
            add(f"מעבר למסלול שכירות זול יותר ({r['best']})", cur - best, "בחירת המסלול בדוח השנתי; ב-10% — תשלום עד 30 יום מתום השנה",
                "חוק הפטור לשכירות 2; פקודה 122", "דוח השנה")

    # 6. מס יסף — פיזור מימוש
    cg = p.get("planned_capital_gain", 0)
    if cg:
        y1 = calc.surtax(p.get("salary_annual", 0) + cg, cg + p.get("other_capital_income", 0))["total"]
        half = cg / 2
        y2 = 2 * calc.surtax(p.get("salary_annual", 0) + half, half + p.get("other_capital_income", 0) / 2)["total"]
        if y1 - y2 > 500:
            add("פיצול מימוש רווח הון בין שתי שנות מס", y1 - y2, "מימוש חלק מהנכס עד 31.12 והיתרה בינואר", "פקודה 121ב(א),(א1)", "31.12")

    # 7. בעל שליטה
    cs = p.get("controlling_shareholder")
    if cs:
        class B: pass
        b = B(); b.profit = cs["profit_before_salary"]; b.credit_points = p.get("credit_points_claimed", 2.25); b.other_income = 0.0; b.step = 500
        best = calc.cmd_optimize(b)["result"]
        # current: monthly salary as given
        m = cs.get("monthly_salary", 0)
        emp = calc.ni_calc(m, "employee")["employer"]
        g = m * 12; cost = (m + emp) * 12
        it = calc.income_tax_calc(g, b.credit_points)["total_tax"]; nie = calc.ni_calc(m, "employee")["total"] * 12
        left = cs["profit_before_salary"] - cost; div = left * 0.77
        cur_net = g - it - nie + div - div * 0.30 - calc.surtax(g + div, div)["total"] + calc.surtax(g, 0)["total"]
        if best["best_total_net"] - cur_net > 1000:
            add("משכורת חודשית מיטבית לבעל השליטה", best["best_total_net"] - cur_net,
                f"משכורת {ils(best['best_monthly_salary'])} לחודש במקום {ils(m)}", "פקודה 121, 125ב; חוק הב\"ל", "מתחילת החודש הבא")
        if cs.get("accumulated_profits"):
            exp = max(cs.get("expenses", 0), 0)
            floor = max(750000, exp, cs.get("net_assets", 0))
            excess = max(0, cs["accumulated_profits"] - floor)
            surcharge = 0.02 * max(0, excess - cs.get("dividends_this_year", 0))
            r81 = calc.retained_calc(cs["accumulated_profits"], cs.get("expenses", 0), cs.get("avg_expenses", 0),
                                     cs.get("net_assets", 0), cs.get("companies_controlled", 1), cs.get("waivers", 0),
                                     cs.get("dividends_this_year", 0), None, cs.get("losses_this_year", 0),
                                     cs.get("exempt_profits", 0))
            if r81["tax"] > 0:
                add("תוספת 2% על רווחים שלא חולקו (81ב) — ניתנת לאיפוס", r81["tax"],
                    f"דיבידנד מינימלי {ils(r81['min_dividend'])} ({r81['min_dividend_rule']}); או השקעה בנכסים תפעוליים / בחברה פעילה 10%+ "
                    f"עד 31.12; בדיקת ויתור חברות אחיות על ה-750K ורווחים נצברים פטורים",
                    "פקודה 81א–81ג", "31.12 של שנת המס", "גבוהה")
        if cs.get("main_client_share", 0) >= 0.7 and cs.get("employees", 0) < 4:
            add("חשיפת 62א — חברת שירותים אישיים (סיכון, לא חיסכון)", 0,
                "בדיקת 22 חודשים מתוך 36, מספר מועסקים, ו-62א(א1); שקילת דיווח/שינוי מבנה אמיתי", "פקודה 62א(א)(3),(5), 62א(א1)", "לפני הגשת הדוח", "סיכון")

    # 8. החזר מס שכיר — שנים פתוחות
    yrs = p.get("years_not_filed_refund") or []
    if p.get("employers_this_year", 1) > 1:
        add("תיאום מס בין מעסיקים", 0, "טופס 116 — מניעת ניכוי ביתר", "תקנות ניכוי מהשכר", "מיידי", "גבוהה")
    if yrs:
        refundable = [y for y in yrs if y >= today.year - 6]
        add("בדיקת החזרי מס לשנים פתוחות", 0, f"בחינת שנים {refundable} (עד 6 שנים אחורה): נקודות, תרומות, עבודה חלקית, הפסדי ני\"ע", "פקודה 160", "השנה הוותיקה ביותר נסגרת ב-31.12", "לבדיקה")

    # 9. דירות — לינארי מוטב וסדר מכירות
    apts = p.get("apartments") or []
    pre14 = [x for x in apts if x.get("bought", "9999") < "2014-01-01" and not x.get("residence")]
    if len(apts) >= 2 and pre14:
        add("סדר מכירת דירות — לינארי מוטב + פטור לדירה האחרונה", 0,
            "מכירת הדירה שנקנתה לפני 2014 ראשונה (פטור יחסי עד 1.1.2014), ואחר כך הדירה הנותרת כדירה יחידה בפטור", "חוק מיסוי מקרקעין 48א(ב2), 49ב(2)", "לפני חתימת חוזה", "גבוהה")

    # 10. עולה חדש
    ad = p.get("aliyah_date")
    if ad:
        d = date.fromisoformat(ad)
        add("עולה חדש — פטור על הכנסות מחו\"ל ונקודות זיכוי", 0,
            "סעיף 14 (10 שנים) למעט עבודה המבוצעת בישראל; " + ("חובת דיווח (תיקון 272) — הגיע מ-2026" if d.year >= 2026 else "פטור מדיווח נמשך (הגיע לפני 2026)"),
            "פקודה 14, 35, 4א", "", "גבוהה")
    return sorted(O, key=lambda o: -o["value"])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--input", required=True); ap.add_argument("--today", default=date.today().isoformat())
    a = ap.parse_args()
    p = json.loads(Path(a.input).read_text(encoding="utf-8"))
    today = date.fromisoformat(a.today)
    O = scan(p, today)
    total = sum(o["value"] for o in O)
    print(f"# מפת הזדמנויות — {p.get('name', 'לקוח')}\n")
    print(f"**חיסכון/החזר פוטנציאלי מוערך: {ils(total)}** · {len(O)} ממצאים\n")
    print("| # | הזדמנות | ערך משוער | פעולה | בסיס חוקי | מועד | ודאות |\n|---|---|---|---|---|---|---|")
    for i, o in enumerate(O, 1):
        v = ils(o["value"]) if o["value"] else "—"
        print(f"| {i} | {o['title']} | **{v}** | {o['action']} | {o['basis']} | {o['deadline']} | {o['certainty']} |")
    print("\n_הערכה ראשונית לפי נוסח החוק והנתונים המאומתים (tax_data.json). כל ממצא מחייב בדיקת עובדות ומסמכים לפני ביצוע._")


if __name__ == "__main__":
    main()
