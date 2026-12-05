#!/usr/bin/env python3
"""
בדיקת מקור לכל פרמטר מס בשנה השוטפת: האם הערך ב-tax_data.json מופיע בנוסח הסעיף שממנו הוא נלקח.

ספריית החקיקה עוקבת אחר התיקונים הרשמיים (official_watch.py ← מאגר החקיקה הלאומי של הכנסת). לכן:
חוק שתוקן → הספרייה נבנית מחדש → הערך כבר לא נמצא בסעיף → הבדיקה נכשלת → tax_data מסומן לעדכון.

סוגי מקור:
  statute  — הערך מופיע בנוסח הסעיף (נבדק אוטומטית)
  derived  — נגזר מערכים בחוק לפי נוסחה שבסעיף (נבדקים רכיבי הנוסחה)
  official — לוח רשמי שנשלף מאתר הרשות (ביטוח לאומי) — נבדק אוטומטית מול הערך שנשמר עם תאריך השליפה
  external — מקור רשמי שאינו בספרייה (חוק/צו/לוח אחר) — מסומן לאימות ידני, עם הפניה

  python param_check.py              # דוח + sources/param_provenance.json; קוד יציאה 1 אם ערך לא נמצא בסעיפו
"""
from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "scripts" / "tax_data.json").read_text())
LAWS = ROOT / "sources" / "laws"
OUT = ROOT / "sources" / "param_provenance.json"
_cache: dict[str, dict] = {}


def law(key: str) -> dict:
    if key not in _cache:
        _cache[key] = json.loads((LAWS / f"{key}.json").read_text())["sections"]
    return _cache[key]


def official_table(name: str) -> dict | None:
    f = ROOT / "sources" / "official_tables" / {"btl": "btl_employees.json"}[name]
    return json.loads(f.read_text()) if f.exists() else None


def get(path: str):
    cur = DATA
    for part in path.replace("]", "").replace("[", ".").split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def amount(v) -> list[str]:
    return [f"{int(v):,}"]


def pct(v) -> list[str]:
    p = round(v * 100, 2)
    s = f"{p:g}"
    return [f"{s}%", f"{s} %", f"{s}"]


def pct_ctx(tpl: str):
    """שיעור בהקשר המשפט שבנוסח (tpl עם {p}) — ולא '25' חשוף שמופיע בכל סעיף."""
    return lambda v: [tpl.format(p=f"{round(v * 100, 2):g}")]


def by_year(year: int):
    """סכום בהקשר השנה כפי שמופיע בהערת התיאום שבנוסח: 'בשנת 2023, X ש״ח' / 'בשנים 2024–2027, X ש״ח'.
    שנה בטווח 2024–2027 נבדקת מול אותו טווח — אם החוק יפצל את הטווח, הבדיקה תיכשל."""
    if year == 2023:
        return lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]
    if 2024 <= year <= 2027:
        return lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]
    raise ValueError(year)


def _sanction_base_year(key: str) -> int:
    return max(int(y) for y in DATA["penalties_interest_refunds"][key] if int(y) < 2023)


def sanction_base(key: str):
    """סכום עיצום נקוב: 'X שקלים חדשים ((נקוב לשנת B' (195ב/195י)."""
    by = _sanction_base_year(key)
    return lambda v: [f"{int(v):,} שקלים חדשים ((נקוב לשנת {by}"] 


def sanction_chain(key: str, y: int):
    """עיצום לפי שנה בהערת העורך: '... נקוב לשנת B; בשנת 2023, X ש״ח; בשנת 2024, Y ש״ח ...'.
    כל שנה נבדקת כזוג עוקב (השנה הקודמת; הנוכחית) — שינוי בכל אחד מהם בנוסח ייכשל."""
    def f(v):
        tbl = DATA["penalties_interest_refunds"][key]
        prev = f"נקוב לשנת {_sanction_base_year(key)}; " if y == 2023 else f"בשנת {y - 1}, {int(tbl[str(y - 1)]):,} ש״ח; "
        return [prev + f"בשנת {y}, {int(v):,} ש״ח"]
    return f


_SANCTIONS = (
    ("online_filing_sanction_195b_a", "195ב(א)", "עיצום על אי-הגשת דוח מקוון, לחודש מלא", "195ב"),
    ("currency_exchanger_sanction_195b_b", "195ב(ב)", "עיצום על חלפן כספים, לחודש מלא", "195ב"),
    ("financial_institution_sanction_195i_b", "195י(ב)", "עיצום על מוסד פיננסי — אי-דרישת מידע", "195י"),
    ("financial_institution_sanction_195i_c", "195י(ג)", "עיצום על מוסד פיננסי — מבקש להיות בעל חשבון", "195י"),
    ("financial_institution_sanction_195i_d", "195י(ד)", "עיצום על מוסד פיננסי — אי-העברת מידע", "195י"),
)


_PR = "income_tax.passive_income_rates."
_SW = "capital_markets.securities_withholding."
_IR = "capital_markets.interest_relief_by_year."
_FE = "foreign_entities."

def yr(year: int, span: str, unit: str = "ש״ח", suffix: str = ""):
    """מחרוזת חיפוש בהקשר שנה: span כלשונו בהערת העורך בנוסח ('בשנת 2023' / 'בשנים 2024 עד 2027').
    חייב לכסות את השנה — אחרת שגיאה בעת טעינה (מונע שורת CHECKS שמאמתת שנה לא נכונה)."""
    ys = [int(x) for x in re.findall(r"20\d\d", span)]
    assert ys and min(ys) <= year <= max(ys), f"span {span!r} אינו מכסה את {year}"
    return lambda v: [f"{span}, {int(v):,} {unit}{suffix}"]


def _p2(v) -> str:
    """אחוז בשתי ספרות אחרי הנקודה, כבשורות 'סך הכל' בלוח י' (7.00, 14.60)."""
    return f"{round(v * 100, 2):.2f}"


_NI = "national_insurance."
_HK = "((הוראת שעה בשנים 2024 עד 2027: "


def ni_total_row_2026(_v=None) -> list[str]:
    """שורת 'סך הכל' בלוח י' — נוסח הוראת השעה 2025–2026 (טורים: עובד/עצמאי/לא-עובד על החלק העליון,
    עובד/עצמאי/לא-עובד על המופחת, ניכוי עובד עליון/מופחת, הקצבת אוצר). הרכיבים הנבדקים נלקחים מ-tax_data;
    14.50 (בסיס), 7.00 (לא-עובד עליון) ו-6.92 (לא-עובד מופחת) קבועים — אין להם שדה ב-tax_data (ראו F04-params.md)."""
    g = lambda p: get(_NI + p)
    full_tot = g("employee.full.ni") + g("employer.full")
    red_tot = g("employee.reduced.ni") + g("employer.reduced")
    return [f"סך הכל14.50 {_HK}{_p2(full_tot)}))"
            f"{_p2(g('self_employed.full.ni'))}7.00"
            f"{_p2(red_tot)}{_p2(g('self_employed.reduced.ni'))}6.92"
            f"{_p2(g('employee.full.ni'))}{_p2(g('employee.reduced.ni'))}0.67"]


def ni_total_row_2027(_v=None) -> list[str]:
    """שורת 'סך הכל' בלוח י' — 'הנוסח הקבוע' (חל מ-2027), עם הוראת השעה לנפגעי עבודה 2024–2027."""
    h = get(_NI + "history.2027")
    full_tot = h["employee"]["full"]["ni"] + h["employer"]["full"]
    red_tot = h["employee"]["reduced"]["ni"] + h["employer"]["reduced"]
    return [f"סך הכל14.50 {_HK}{_p2(full_tot)}))"
            f"{_p2(h['self_employed']['full']['ni'])}{_p2(h['non_worker']['full'])}"
            f"3.85 {_HK}{_p2(red_tot)}))"
            f"{_p2(h['self_employed']['reduced']['ni'])}{_p2(h['non_worker']['reduced'])}"
            f"{_p2(h['employee']['full']['ni'])}{_p2(h['employee']['reduced']['ni'])}0.67"]


# (נתיב ב-tax_data, תיאור, סוג, חוק, סעיף, מעצב)
CHECKS = [
    ("income_tax.brackets_annual[0].up_to", "מדרגת 10%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[1].up_to", "מדרגת 14%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[2].up_to", "מדרגת 20%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[3].up_to", "מדרגת 31%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[4].up_to", "מדרגת 35%", "statute", "ordinance", "121", amount),
    ("income_tax.credit_point_annual", "נקודת זיכוי שנתית", "statute", "ordinance", "33א", amount),
    ("income_tax.surtax.threshold_annual", "סף מס יסף", "statute", "ordinance", "121ב", amount),
    # ── D01-F04: מס הכנסה ליחיד — מדרגות, נקודת זיכוי, מס יסף, היסטוריה 2023–2027 (הערות התיאום בנוסח; הקפאה 120ב(ה))
    ("income_tax.brackets_annual[0].rate", "שיעור מדרגה ראשונה", "statute", "ordinance", "121", pct),
    ("income_tax.brackets_annual[1].rate", "שיעור מדרגה שנייה", "statute", "ordinance", "121", pct),
    ("income_tax.brackets_annual[2].rate", "שיעור מדרגה שלישית", "statute", "ordinance", "121", pct),
    ("income_tax.brackets_annual[3].rate", "שיעור מדרגה רביעית", "statute", "ordinance", "121", pct),
    ("income_tax.brackets_annual[4].rate", "שיעור מדרגה חמישית", "statute", "ordinance", "121", pct),
    ("income_tax.brackets_annual[5].rate", "שיעור מדרגה עליונה", "statute", "ordinance", "121", pct),
    ("income_tax.credit_point_monthly", "נקודת קיצבה (נקודת זיכוי חודשית)", "statute", "ordinance", "33א", amount),
    ("income_tax.surtax.rate_general", "מס יסף — שיעור כללי", "statute", "ordinance", "121ב", pct),
    ("income_tax.surtax.rate_additional_capital", "מס יסף — תוספת הונית", "statute", "ordinance", "121ב", pct),
    ("income_tax.credit_points.resident", "נקודות זיכוי תושב", "statute", "ordinance", "34", lambda v: ["שתי נקודות זיכוי"]),
    ("income_tax.credit_points.travel", "זיכוי נסיעה", "statute", "ordinance", "36", lambda v: ["1\u20444 נקודת זיכוי"]),
    ("income_tax.credit_points.woman", "זיכוי אישה", "statute", "ordinance", "36א", lambda v: ["1\u20442 נקודת זיכוי"]),
    ("income_tax.credit_points.teen_40b", "נקודת זיכוי לנער", "statute", "ordinance", "40ב", lambda v: ["נקודת זיכוי"]),
    ("income_tax.credit_points.disabled_child_45", "ילד עם מוגבלות", "statute", "ordinance", "45", lambda v: ["שתי נקודות זיכוי"]),
    ("income_tax.donations.credit_rate_individual", "זיכוי תרומות — יחיד", "statute", "ordinance", "46", pct),
    ("income_tax.donations.cap_pct_of_taxable", "תקרת תרומות באחוז מההכנסה", "statute", "ordinance", "46", pct),
    ("income_tax.donations.combined_rnd_cap_pct_46a", "תקרה משולבת תרומות+מו\"פ", "statute", "ordinance", "46א", pct),
    ("income_tax.donations.min_annual_by_year.2023", "סף תרומה מזכה 2023", "statute", "ordinance", "46", amount),
    ("income_tax.donations.min_annual_by_year.2024", "סף תרומה מזכה 2024–2027", "statute", "ordinance", "46", amount),
    ("income_tax.donations.cap_amount_by_year.2023", "תקרת תרומות 2023", "statute", "ordinance", "46", amount),
    ("income_tax.donations.cap_amount_by_year.2024", "תקרת תרומות 2024–2027", "statute", "ordinance", "46", amount),
    ("income_tax.severance_exemption_by_year.2023", "פטור פרישה לשנה — 2023", "statute", "ordinance", "9(7א)", amount),
    ("income_tax.severance_exemption_by_year.2024", "פטור פרישה לשנה — 2024–2027", "statute", "ordinance", "9(7א)", amount),
    # היסטוריה — מדרגות (הערכים מופיעים בלוח 121 לשנה שלהם; 2024–2025 זהה, 2026–2027 זהה)
    ("income_tax.history.2023.brackets_annual[0].up_to", "2023 — מדרגת 10%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2023.brackets_annual[1].up_to", "2023 — מדרגת 14%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2023.brackets_annual[2].up_to", "2023 — מדרגת 20%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2023.brackets_annual[3].up_to", "2023 — מדרגת 31%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2023.brackets_annual[4].up_to", "2023 — מדרגת 35%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2023.credit_point_annual", "2023 — נקודת זיכוי", "statute", "ordinance", "33א", amount),
    ("income_tax.history.2023.surtax_threshold", "2023 — סף מס יסף", "statute", "ordinance", "121", amount),
    ("income_tax.history.2024.brackets_annual[2].up_to", "2024 — מדרגת 20%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2024.brackets_annual[3].up_to", "2024 — מדרגת 31%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2024.brackets_annual[4].up_to", "2024 — מדרגת 35%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2024.credit_point_annual", "2024 — נקודת זיכוי", "statute", "ordinance", "33א", amount),
    ("income_tax.history.2024.surtax_threshold", "2024 — סף מס יסף", "statute", "ordinance", "121ב", amount),
    ("income_tax.history.2025.brackets_annual[2].up_to", "2025 — מדרגת 20% (הקפאה 120ב(ה))", "statute", "ordinance", "121", amount),
    ("income_tax.history.2025.brackets_annual[3].up_to", "2025 — מדרגת 31% (הקפאה 120ב(ה))", "statute", "ordinance", "121", amount),
    ("income_tax.history.2025.credit_point_annual", "2025 — נקודת זיכוי (הקפאה 120ב(ה))", "statute", "ordinance", "33א", amount),
    ("income_tax.history.2025.surtax_threshold", "2025 — סף מס יסף (הקפאה 120ב(ה))", "statute", "ordinance", "121ב", amount),
    ("income_tax.history.2027.brackets_annual[0].up_to", "2027 — מדרגת 10%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2027.brackets_annual[1].up_to", "2027 — מדרגת 14%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2027.brackets_annual[2].up_to", "2027 — מדרגת 20%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2027.brackets_annual[3].up_to", "2027 — מדרגת 31%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2027.brackets_annual[4].up_to", "2027 — מדרגת 35%", "statute", "ordinance", "121", amount),
    ("income_tax.history.2027.credit_point_annual", "2027 — נקודת זיכוי", "statute", "ordinance", "33א", amount),
    ("income_tax.history.2027.surtax_threshold", "2027 — סף מס יסף", "statute", "ordinance", "121ב", amount),
    ("income_tax.severance_exemption_per_year", "פטור מענק פרישה לשנה", "statute", "ordinance", "9(7א)", amount),
    ("corporate.corporate_tax_rate", "מס חברות", "statute", "ordinance", "126", lambda v: [f"בשיעור {round(v * 100):g}%"]),
    ("corporate.retained_profits_tax.rate", "תוספת רווחים כלואים", "statute", "ordinance", "81ב", pct_ctx("בשיעור של {p}% מסכום הרווחים העודפים")),
    ("corporate.retained_profits_tax.base_threshold", "רצפת 750 אלף", "statute", "ordinance", "81ג", lambda v: ["750 אלף שקלים חדשים"] if v == 750_000 else ["?"]),
    # ── D09-F04: רווחים כלואים — 81א, 81ג (פרמטרים נוספים)
    ("corporate.retained_profits_tax.exempt_accumulated_lookback_years", "81א — רווחים נצברים פטורים (חלופה 2): שבע שנות המס שקדמו", "statute", "ordinance", "81א",
     lambda v: ["שהופקו בשבע שנות המס שקדמו לשנת המס"] if v == 7 else ["?"]),
    ("corporate.retained_profits_tax.held_entity_min_pct", "81ג(א)(3) — חבר בני אדם מוחזק: 10% לפחות מהזכות לרווחים", "statute", "ordinance", "81ג",
     pct_ctx("בשיעור של {p}% לפחות מהזכות לרווחים בו")),
    ("retirement.qualifying_pension_ceiling_monthly", "תקרת קצבה מזכה", "statute", "ordinance", "9א", amount),
    ("pension.employee_insured_salary_cap_monthly", "הכנסה מזכה (47) — חודשי", "derived", "ordinance", "47",
     lambda v: [f"{int(v * 12):,}"]),
    ("pension.self_employed_qualifying_income_cap_annual", "תקרת הכנסה לעמית עצמאי", "derived", "ordinance", "47",
     lambda v: [f"{int(v / 2):,}"]),
    # ── D05-F04: פרישה — פטור פיצויים 9(7א), קצבה מזכה 9א, פנסיית עצמאי 47/45א, קרן השתלמות 17(5א)/9(16ב); בדיקה בהקשר שנה
    # (הערות התיאום בנוסח: "בשנת 2023, X; בשנים 2024–2027, Y" — המחרוזת כוללת את הקשר השנה, לא מספר חשוף)
    ("income_tax.severance_exemption_by_year.2023", "9(7א)(א)(2) — פטור לשנת עבודה — 2023 (בהקשר שנה)", "statute", "ordinance", "9(7א)", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("income_tax.severance_exemption_by_year.2024", "9(7א)(א)(2) — פטור לשנת עבודה — 2024 (בהקשר שנה)", "statute", "ordinance", "9(7א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("income_tax.severance_exemption_by_year.2025", "9(7א)(א)(2) — פטור לשנת עבודה — 2025 (בהקשר שנה)", "statute", "ordinance", "9(7א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("income_tax.severance_exemption_by_year.2026", "9(7א)(א)(2) — פטור לשנת עבודה — 2026 (בהקשר שנה)", "statute", "ordinance", "9(7א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("income_tax.severance_exemption_by_year.2027", "9(7א)(א)(2) — פטור לשנת עבודה — 2027 (בהקשר שנה)", "statute", "ordinance", "9(7א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("income_tax.severance_exemption_per_year", "9(7א)(א)(2) — פטור לשנת עבודה — שנת הנתונים (בהקשר שנה)", "statute", "ordinance", "9(7א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("retirement.qualifying_pension_ceiling_by_year.2012", "9א(א) — תקרת קצבה מזכה — הסכום הנקוב (2012)", "statute", "ordinance", "9א",
     lambda v: [f"{int(v):,} שקלים חדשים ((נקוב לשנת 2012"]),
    ("retirement.qualifying_pension_ceiling_by_year.2023", "9א(א) — תקרת קצבה מזכה — 2023 (בהקשר שנה)", "statute", "ordinance", "9א", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("retirement.qualifying_pension_ceiling_by_year.2024", "9א(א) — תקרת קצבה מזכה — 2024 (בהקשר שנה)", "statute", "ordinance", "9א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("retirement.qualifying_pension_ceiling_by_year.2025", "9א(א) — תקרת קצבה מזכה — 2025 (בהקשר שנה)", "statute", "ordinance", "9א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("retirement.qualifying_pension_ceiling_by_year.2026", "9א(א) — תקרת קצבה מזכה — 2026 (בהקשר שנה)", "statute", "ordinance", "9א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("retirement.qualifying_pension_ceiling_by_year.2027", "9א(א) — תקרת קצבה מזכה — 2027 (בהקשר שנה)", "statute", "ordinance", "9א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("retirement.qualifying_pension_ceiling_monthly", "9א(א) — תקרת קצבה מזכה — שנת הנתונים (בהקשר שנה)", "statute", "ordinance", "9א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("retirement.exempt_rate.2025", "9א(ז)(4) — שיעור פטור לקצבה מזכה 2025", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2025 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate.2026", "9א(ז)(5) — שיעור פטור לקצבה מזכה 2026", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2026 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate.2027", "9א(ז)(6) — שיעור פטור לקצבה מזכה 2027", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2027 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate.2028", "9א(ב) — שיעור פטור לקצבה מזכה מ-2028", "statute", "ordinance", "9א", lambda v: [f"{round(v * 100, 2):g}% ((החל משנת 2028"]),
    ("retirement.exempt_rate_by_year_ranges.0.rate", "9א(ז)(1) — שיעור פטור 2012–2015", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס 2012 עד 2015 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate_by_year_ranges.1.rate", "9א(ז)(2) — שיעור פטור 2016–2019", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס 2016 עד 2019 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate_by_year_ranges.2.rate", "9א(ז)(3) — שיעור פטור 2020–2024", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס 2020 עד 2024 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate_by_year_ranges.3.rate", "9א(ז)(4) — שיעור פטור 2025", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2025 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate_by_year_ranges.4.rate", "9א(ז)(5) — שיעור פטור 2026", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2026 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate_by_year_ranges.5.rate", "9א(ז)(6) — שיעור פטור 2027", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2027 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("retirement.exempt_rate_by_year_ranges.6.rate", "9א(ב) — שיעור פטור מ-2028", "statute", "ordinance", "9א", lambda v: [f"{round(v * 100, 2):g}% ((החל משנת 2028"]),
    ("retirement.exempt_rate_by_year_ranges.0.to", "9א(ז)(1) — סוף טווח 2012–2015", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס 2012 עד {v} – בכל מקום, במקום ”67%“ יקראו ”43.5%“"]),
    ("retirement.exempt_rate_by_year_ranges.1.from", "9א(ז)(2) — תחילת טווח 2016–2019", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס {v} עד 2019 – בכל מקום, במקום ”67%“ יקראו ”49%“"]),
    ("retirement.exempt_rate_by_year_ranges.1.to", "9א(ז)(2) — סוף טווח 2016–2019", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס 2016 עד {v} – בכל מקום, במקום ”67%“ יקראו ”49%“"]),
    ("retirement.exempt_rate_by_year_ranges.2.from", "9א(ז)(3) — תחילת טווח 2020–2024", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס {v} עד 2024 – בכל מקום, במקום ”67%“ יקראו ”52%“"]),
    ("retirement.exempt_rate_by_year_ranges.2.to", "9א(ז)(3) — סוף טווח 2020–2024", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס 2020 עד {v} – בכל מקום, במקום ”67%“ יקראו ”52%“"]),
    # ── D04-F04: ערכי from/to שנותרו ללא בדיקה בטווחי שיעור הפטור 9א(ז)
    ("retirement.exempt_rate_by_year_ranges.0.from", "9א(ז)(1) — תחילת טווח 2012–2015", "statute", "ordinance", "9א", lambda v: [f"לגבי שנות המס {v} עד 2015 – בכל מקום, במקום ”67%“ יקראו ”43.5%“"]),
    ("retirement.exempt_rate_by_year_ranges.3.from", "9א(ז)(4) — תחילת טווח 2025", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס {v} – בכל מקום, במקום ”67%“ יקראו ”57%“"]),
    ("retirement.exempt_rate_by_year_ranges.3.to", "9א(ז)(4) — סוף טווח 2025", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס {v} – בכל מקום, במקום ”67%“ יקראו ”57%“"]),
    ("retirement.exempt_rate_by_year_ranges.4.from", "9א(ז)(5) — תחילת טווח 2026", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס {v} – בכל מקום, במקום ”67%“ יקראו ”57.5%“"]),
    ("retirement.exempt_rate_by_year_ranges.4.to", "9א(ז)(5) — סוף טווח 2026", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס {v} – בכל מקום, במקום ”67%“ יקראו ”57.5%“"]),
    ("retirement.exempt_rate_by_year_ranges.5.from", "9א(ז)(6) — תחילת טווח 2027", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס {v} – בכל מקום, במקום ”67%“ יקראו ”62.5%“"]),
    ("retirement.exempt_rate_by_year_ranges.5.to", "9א(ז)(6) — סוף טווח 2027", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס {v} – בכל מקום, במקום ”67%“ יקראו ”62.5%“"]),
    ("retirement.exempt_rate_by_year_ranges.6.from", "9א(ב) — תחילת שיעור 67% (מ-2028)", "statute", "ordinance", "9א", lambda v: [f"((החל משנת {v};"]),
    ("income_tax.pension_exempt_share.2025", "9א(ז)(4) — שיעור פטור 2025 (income_tax.pension_exempt_share)", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2025 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("income_tax.pension_exempt_share.2026", "9א(ז)(5) — שיעור פטור 2026 (income_tax.pension_exempt_share)", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2026 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("income_tax.pension_exempt_share.2027", "9א(ז)(6) — שיעור פטור 2027 (income_tax.pension_exempt_share)", "statute", "ordinance", "9א", lambda v: [f"לגבי שנת המס 2027 – בכל מקום, במקום ”67%“ יקראו ”{round(v * 100, 2):g}%“"]),
    ("income_tax.pension_exempt_share.2028_plus", "9א(ב) — שיעור פטור מ-2028 (income_tax.pension_exempt_share)", "statute", "ordinance", "9א", lambda v: [f"{round(v * 100, 2):g}% ((החל משנת 2028"]),
    ("retirement.basket_multiplier", "9א(א) — מכפיל ההמרה להון", "statute", "ordinance", "9א", lambda v: [f"”מכפיל ההמרה להון“ – {int(v)}"]),
    ("retirement.grant_lookback_years", "9א(ג)(1) — מענקים פטורים: עד 32 שנות עבודה", "statute", "ordinance", "9א", lambda v: [f"ולא יותר מ־{int(v)} שנות עבודה"]),
    ("retirement.grant_reduction_factor", "9א(ג)(1)(ב) — מקדם = 35% × תקרה × 180 ÷ (13,750 × 32) (נגזר; מעוגל ל-2 ספרות)", "derived", "ordinance", "9א",
     lambda v: (["35% מתקרת הקצבה המזכה כשהוא מוכפל במכפיל ההמרה להון ומחולק בסכום המתקבל מהכפלת הסכום הפטור המרבי לכל שנת עבודה כאמור בסעיף 9(7א)(א)(2) ב־32"]
                if abs(0.35 * DATA["retirement"]["qualifying_pension_ceiling_monthly"] * DATA["retirement"]["basket_multiplier"]
                       / (DATA["income_tax"]["severance_exemption_per_year"] * DATA["retirement"]["grant_lookback_years"]) - v) < 0.005 else ["?"])),
    ("retirement.min_pension_for_commutation_monthly", "סכום קצבה מזערי (חוק קופות גמל 23) — 2026", "statute", "provident_funds_law", "23",
     lambda v: [f"3,850 שקלים חדשים ((מתואם לשנת 2008; בשנת 2026, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_labor_annual", "47(א)(1)(1) — הכנסה מזכה (הכנסת עבודה בלבד) — 2024–2027 (בהקשר שנה)", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_no_labor_annual", "47(א)(1)(2) — הכנסה מזכה (ללא הכנסת עבודה) — 2024–2027 (בהקשר שנה)", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.employee_insured_salary_cap_monthly", "47(א)(1)(1) — הכנסה מזכה חודשית ×12 (בהקשר שנה)", "derived", "ordinance", "47",
     lambda v: [f"בשנים 2024–2027, {int(v * 12):,} ש״ח"]),
    ("pension.self_employed_qualifying_income_cap_annual", "45א(ה)(2)(ב)(1) — פעמיים הכנסה מזכה (בהקשר שנה)", "derived", "ordinance", "47",
     lambda v: [f"בשנים 2024–2027, {int(v / 2):,} ש״ח"]),
    ("pension.additional_income_multiplier", "47(א)(5)(2) — שתי פעמים וחצי הכנסה מזכה", "statute", "ordinance", "47", lambda v: ["שתי פעמים וחצי"] if v == 2.5 else ["?"]),
    ("pension.credit_floor_amount", "45א(ד)(1),(ה)(1) — רצפת זיכוי 2024–2027 (בהקשר שנה)", "statute", "ordinance", "45א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.average_wage_monthly_2026", "47(א)(7) — השכר הממוצע במשק 2026 (הערת עורך)", "statute", "ordinance", "47", lambda v: [f"בשנת 2026, {int(v):,} ש״ח"]),
    ("pension.mutav_threshold_annual_by_year.2023", "47(א)(7) — 16% מהשכר הממוצע 2023", "statute", "ordinance", "47", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("pension.mutav_threshold_annual_by_year.2024", "47(א)(7) — 16% מהשכר הממוצע 2024", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2025, {int(v):,} ש״ח"]),
    ("pension.mutav_threshold_annual_by_year.2025", "47(א)(7) — 16% מהשכר הממוצע 2025", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2025, {int(v):,} ש״ח"]),
    ("pension.mutav_threshold_annual_by_year.2026", "47(א)(7) — 16% מהשכר הממוצע 2026", "statute", "ordinance", "47", lambda v: [f"בשנת 2026, {int(v):,} ש״ח"]),
    ("pension.mutav_threshold_pct", "47(א)(7) — עמית מוטב: 16% מהשכר הממוצע", "statute", "ordinance", "47", lambda v: [f"לא פחת מ־{round(v * 100, 2):g}% מסך כל השכר הממוצע"]),
    ("pension.self_deduction_rate", "47(ב1)(1) — ניכוי 11% מההכנסה לעמית עצמאי", "statute", "ordinance", "47", lambda v: [f"{round(v * 100, 2):g}% מההכנסה לעמית עצמאי"]),
    ("pension.mutav_l1_rate", "47(ב1)(1) — ניכוי שכבה 1 (עמית מוטב)", "statute", "ordinance", "47", lambda v: [f"{round(v * 100, 2):g}% מההכנסה לעמית עצמאי"]),
    ("pension.l2_base_rate", "47(ב1)(2) — 7% מההכנסה הנוספת", "statute", "ordinance", "47", lambda v: [f"{round(v * 100, 2):g}% מההכנסה הנוספת"]),
    ("pension.l2_extra_rate", "47(ב1)(2) — עד 4% נוספים מההכנסה הנוספת", "statute", "ordinance", "47", lambda v: [f"שלא יעלה על {round(v * 100, 2):g}% מההכנסה הנוספת"]),
    ("pension.l2_extra_trigger", "47(ב1)(2) — החלק העולה על 12%", "statute", "ordinance", "47", lambda v: [f"עולים על {round(v * 100, 2):g}% מהכנסתו הנוספת"]),
    ("pension.non_mutav_rate", "47(ב)(1) — לא-מוטב: 7% מהכנסה מזכה שאינה הכנסת עבודה", "statute", "ordinance", "47", lambda v: [f"{round(v * 100, 2):g}% מהכנסתו המזכה שאיננה הכנסת עבודה"]),
    ("pension.non_mutav_extra_rate", "47(ב)(1) — לא-מוטב: 4% נוספים", "statute", "ordinance", "47", lambda v: [f"ניכוי נוסף עד ל־{round(v * 100, 2):g}% מאותה הכנסה"]),
    ("pension.non_mutav_extra_trigger", "47(ב)(1) — לא-מוטב: החלק העולה על 12%", "statute", "ordinance", "47", lambda v: [f"סכום העולה על {round(v * 100, 2):g}% מהכנסתו"]),
    ("pension.credit_pct", "45א(ב) — זיכוי 35% על הפקדה לקופת גמל לקצבה", "statute", "ordinance", "45א", lambda v: [f"יזוכה ממס ב־{round(v * 100, 2):g}% מן הסכומים ששילמו הוא או בן זוגו בשנת המס לקופת גמל לקיצבה"]),
    ("pension.credit_base_rate_self", "45א(ה)(2)(ב)(1) — 5% מההכנסה החייבת", "statute", "ordinance", "45א", lambda v: [f"שלא היתה לו בשנת המס הכנסה מבוטחת – {round(v * 100, 2):g}% מהכנסתו החייבת"]),
    ("pension.credit_extra_45f_rate", "45א(ו) — 0.5% נוספים", "statute", "ordinance", "45א", lambda v: [f"עד לשיעור של {round(v * 100, 2):g}% מהכנסתו מעסק או ממשלח יד"]),
    ("pension.self_credit_rate", "45א(ה)(2)(ב)(1)+(ו) — 5% + 0.5% (נגזר)", "derived", "ordinance", "45א",
     lambda v: (["עד לשיעור של 0.5% מהכנסתו מעסק או ממשלח יד"]
                if abs(v - DATA["pension"]["credit_base_rate_self"] - DATA["pension"]["credit_extra_45f_rate"]) < 1e-9 else ["?"])),
    ("savings.study_fund_self_employed_deductible_rate", "17(5א) — ניכוי קרן השתלמות עצמאי 4.5%", "statute", "ordinance", "17(5א)", lambda v: [f"לא יעלו על {round(v * 100, 2):g}% מהכנסתו הקובעת"]),
    ("savings.study_fund_self_employed_income_cap", "17(5א) — הכנסה קובעת 2024–2027 (בהקשר שנה)", "statute", "ordinance", "17(5א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_income_cap", "3(ה2) — תקרת הסכום 2024–2027 (בהקשר שנה)", "statute", "ordinance", "3(ה2)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_deductible_cap", "17(5א) — 4.5% × הכנסה קובעת (נגזר; מעוגל לשקל)", "derived", "ordinance", "17(5א)",
     lambda v: ([f"בשנים 2024–2027, {int(DATA['savings']['study_fund_self_employed_income_cap']):,} ש״ח"]
                if round(DATA["savings"]["study_fund_self_employed_deductible_rate"] * DATA["savings"]["study_fund_self_employed_income_cap"]) == v else ["?"])),
    ("savings.study_fund_self_employed_cg_exempt_deposit_cap", "9(16ב)(א) — ההפקדה המוטבת 2025–2026 (2027 — לא בנוסח)", "statute", "ordinance", "9(16ב)",
     lambda v: [f"בשנים 2025 ו־2026, {int(v):,} ש״ח"]),
    ("savings.study_fund_employee_salary_cap_monthly", "3(ה) — משכורת קובעת: כפל התקרה (הערת עורך; יחידת 'לחודש' לא בהערה — לאמת)", "statute", "ordinance", "3(ה)",
     lambda v: [f"החל ממרץ 2004, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_labor_by_year.2023", "47(א)(1)(1) — הכנסה מזכה (הכנסת עבודה) — 2023", "statute", "ordinance", "47", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_labor_by_year.2024", "47(א)(1)(1) — הכנסה מזכה (הכנסת עבודה) — 2024", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_labor_by_year.2025", "47(א)(1)(1) — הכנסה מזכה (הכנסת עבודה) — 2025", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_labor_by_year.2026", "47(א)(1)(1) — הכנסה מזכה (הכנסת עבודה) — 2026", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_labor_by_year.2027", "47(א)(1)(1) — הכנסה מזכה (הכנסת עבודה) — 2027", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_no_labor_by_year.2023", "47(א)(1)(2) — הכנסה מזכה (ללא הכנסת עבודה) — 2023", "statute", "ordinance", "47", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_no_labor_by_year.2024", "47(א)(1)(2) — הכנסה מזכה (ללא הכנסת עבודה) — 2024", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_no_labor_by_year.2025", "47(א)(1)(2) — הכנסה מזכה (ללא הכנסת עבודה) — 2025", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_no_labor_by_year.2026", "47(א)(1)(2) — הכנסה מזכה (ללא הכנסת עבודה) — 2026", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.qualifying_income_no_labor_by_year.2027", "47(א)(1)(2) — הכנסה מזכה (ללא הכנסת עבודה) — 2027", "statute", "ordinance", "47", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.credit_floor_by_year.2023", "45א(ד)(1),(ה)(1) — רצפת זיכוי — 2023", "statute", "ordinance", "45א", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("pension.credit_floor_by_year.2024", "45א(ד)(1),(ה)(1) — רצפת זיכוי — 2024", "statute", "ordinance", "45א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.credit_floor_by_year.2025", "45א(ד)(1),(ה)(1) — רצפת זיכוי — 2025", "statute", "ordinance", "45א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.credit_floor_by_year.2026", "45א(ד)(1),(ה)(1) — רצפת זיכוי — 2026", "statute", "ordinance", "45א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("pension.credit_floor_by_year.2027", "45א(ד)(1),(ה)(1) — רצפת זיכוי — 2027", "statute", "ordinance", "45א", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_income_cap_by_year.2023", "17(5א) — הכנסה קובעת לקרן השתלמות עצמאי — 2023", "statute", "ordinance", "17(5א)", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_income_cap_by_year.2024", "17(5א) — הכנסה קובעת לקרן השתלמות עצמאי — 2024", "statute", "ordinance", "17(5א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_income_cap_by_year.2025", "17(5א) — הכנסה קובעת לקרן השתלמות עצמאי — 2025", "statute", "ordinance", "17(5א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_income_cap_by_year.2026", "17(5א) — הכנסה קובעת לקרן השתלמות עצמאי — 2026", "statute", "ordinance", "17(5א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_income_cap_by_year.2027", "17(5א) — הכנסה קובעת לקרן השתלמות עצמאי — 2027", "statute", "ordinance", "17(5א)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_cg_exempt_deposit_cap_by_year.2023", "9(16ב)(א) — ההפקדה המוטבת — 2023", "statute", "ordinance", "9(16ב)", lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_cg_exempt_deposit_cap_by_year.2024", "9(16ב)(א) — ההפקדה המוטבת — 2024", "statute", "ordinance", "9(16ב)", lambda v: [f"בשנת 2024, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_cg_exempt_deposit_cap_by_year.2025", "9(16ב)(א) — ההפקדה המוטבת — 2025", "statute", "ordinance", "9(16ב)", lambda v: [f"בשנים 2025 ו־2026, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_cg_exempt_deposit_cap_by_year.2026", "9(16ב)(א) — ההפקדה המוטבת — 2026", "statute", "ordinance", "9(16ב)", lambda v: [f"בשנים 2025 ו־2026, {int(v):,} ש״ח"]),
    ("national_insurance.reduced_threshold_monthly", "סף השיעור המופחת", "statute", "ni", "334", amount),
    ("national_insurance.self_employed.full.ni", "עצמאי — שיעור מלא", "statute", "ni", "?#8", pct),
    ("national_insurance.self_employed.reduced.ni", "עצמאי — שיעור מופחת", "statute", "ni", "?#8", pct),
    ("national_insurance.employee.reduced.ni", "שכיר — שיעור מופחת", "statute", "ni", "?#8", pct),
    # ── D21-F04: ביטוח לאומי ובריאות — הידוק בדיקות (שורת "סך הכל" בהקשרה, לא מספר חשוף) + כיסוי חסר
    ("national_insurance.reduced_threshold_monthly", "334(א) — מדרגת הגבייה המופחתת 2026 (בהקשר שנה)", "statute", "ni", "334",
     lambda v: [f"בשנת 2026, {int(v):,} ש״ח"]),
    ("national_insurance.max_insurable_monthly", "תקרה = 5 × הסכום הבסיסי 2026 (סעיף 1, פסקה (3) + לוח י\"א פרט 1)", "derived", "ni", "1",
     lambda v: [f"בשנת 2026, {int(round(v / 5)):,} ש״ח"]),
    ("national_insurance.employee.full.ni", "לוח י' (2025–2026) — שכיר: סך הכל על החלק העליון (שורה בהקשרה)", "statute", "ni", "?#8", ni_total_row_2026),
    ("national_insurance.employer.full", "לוח י' (2025–2026) — מעסיק מלא = סך הכל עליון − ניכוי עובד (שורה בהקשרה)", "derived", "ni", "?#8", ni_total_row_2026),
    ("national_insurance.employer.reduced", "לוח י' (2025–2026) — מעסיק מופחת = סך הכל מופחת − ניכוי עובד (שורה בהקשרה)", "derived", "ni", "?#8", ni_total_row_2026),
    ("national_insurance.self_employed.full.ni", "לוח י' (2025–2026) — עצמאי עליון (שורה בהקשרה)", "statute", "ni", "?#8", ni_total_row_2026),
    ("national_insurance.self_employed.reduced.ni", "לוח י' (2025–2026) — עצמאי מופחת (שורה בהקשרה)", "statute", "ni", "?#8", ni_total_row_2026),
    ("national_insurance.history.2027.employee.full.ni", "2027 — ניכוי עובד מלא (הנוסח הקבוע, שורה בהקשרה)", "statute", "ni", "?#8", ni_total_row_2027),
    ("national_insurance.history.2027.employer.reduced", "2027 — מעסיק מופחת = 3.95 − 0.40 (שורה בהקשרה)", "derived", "ni", "?#8", ni_total_row_2027),
    ("national_insurance.history.2027.employer.full", "2027 — מעסיק מלא = 14.60 − 7.00 (שורה בהקשרה)", "derived", "ni", "?#8", ni_total_row_2027),
    ("national_insurance.history.2027.self_employed.full.ni", "2027 — עצמאי עליון (שורה בהקשרה)", "statute", "ni", "?#8", ni_total_row_2027),
    ("national_insurance.history.2027.non_worker.reduced", "2027 — לא עובד ולא עצמאי, מופחת (שורה בהקשרה)", "statute", "ni", "?#8", ni_total_row_2027),
    ("national_insurance.history.2027.non_worker.full", "2027 — לא עובד ולא עצמאי, עליון (שורה בהקשרה)", "statute", "ni", "?#8", ni_total_row_2027),
    # בריאות — חוק ביטוח בריאות 14 (הלוח הרשמי של ב"ל כבר מאמת שכיר/בעל שליטה; כאן — הנוסח עצמו + עצמאי)
    ("national_insurance.employee.full.health", "14(ב)(1) — דמי בריאות שכיר: 5.17%", "statute", "health_insurance", "14",
     lambda v: [f"בשיעור של {round(v * 100, 2):g}% ((עד ועד בכלל 2024, 5%; בינואר 2025, 5.16%)) מהכנסת העובד"]),
    ("national_insurance.self_employed.full.health", "14(ג)(1) — דמי בריאות עצמאי: 5.17%", "statute", "health_insurance", "14",
     lambda v: [f"דמי ביטוח לאומי בעד עצמו, חייב לשלם למוסד דמי ביטוח בריאות בשיעור של {round(v * 100, 2):g}%"]),
    ("national_insurance.employee.reduced.health", "14(ו1) — דמי בריאות על החלק המופחת (שכיר): 3.23%", "statute", "health_insurance", "14",
     lambda v: [f"סעיף 341 לחוק הביטוח הלאומי, דמי ביטוח בריאות בשיעור של {round(v * 100, 2):g}%"]),
    ("national_insurance.self_employed.reduced.health", "14(ו1) — דמי בריאות על החלק המופחת (עצמאי): 3.23%", "statute", "health_insurance", "14",
     lambda v: [f"עובד עצמאי החייב בתשלום דמי ביטוח בריאות לפי אותם סעיפים קטנים, ישלמו על החלק מההכנסה שאינו עולה על הסכום המופחת שנקבע לפי סעיף 341 לחוק הביטוח הלאומי, דמי ביטוח בריאות בשיעור של {round(v * 100, 2):g}%"]),
    ("national_insurance.controlling_shareholder.employee.full.health", "14(ב)(1) — דמי בריאות בעל שליטה (שכיר): 5.17%", "statute", "health_insurance", "14",
     lambda v: [f"בשיעור של {round(v * 100, 2):g}% ((עד ועד בכלל 2024, 5%; בינואר 2025, 5.16%)) מהכנסת העובד"]),
    ("vat.rate", "שיעור מע\"מ", "statute", "vat", "2", pct),
    ("national_insurance.history.2027.employee.reduced.ni", "2027 — ניכוי עובד מופחת (נוסח קבוע)", "statute", "ni", "?#8", pct),
    ("national_insurance.history.2027.self_employed.reduced.ni", "2027 — עצמאי מופחת (נוסח קבוע)", "statute", "ni", "?#8", pct),
    ("vat.rate_effective_from", "תחילת שיעור 18% (1.1.2025) — צו שיעור המס", "external",
     "", "צו שינוי שיעור המס (2024) — נוסחו לא בספרייה (🟡); סעיף 2 מזכיר רק את צו 2005 (18%)", None),
    ("vat.exempt_dealer_ceiling_annual", "תקרת עוסק פטור", "statute", "vat", "1", amount),
    ("vat.invoice_allocation_threshold.from_2026_06", "מספר הקצאה 38(א1) — מיוני 2026", "statute", "vat", "38",
     lambda v: [f"עולה על {int(v):,} שקלים"]),
    ("vat.invoice_allocation_threshold.2026_jan_may", "מספר הקצאה 38(א1) — ינואר–מאי 2026", "statute", "vat", "38",
     lambda v: [f"מינואר 2026 ועד מאי 2026: {int(v):,}"]),
    ("vat.invoice_allocation_threshold.2025", "מספר הקצאה 38(א1) — 2025 (הוראת מעבר, לא בנוסח)", "external",
     "", "סעיף 38(א1) — הוראות מעבר/צו (לא בנוסח המשולב) — verify:false", None),
    ("vat.invoice_allocation_threshold.2024", "מספר הקצאה 38(א1) — 2024 (הוראת מעבר, לא בנוסח)", "external",
     "", "סעיף 38(א1) — הוראות מעבר/צו (לא בנוסח המשולב) — verify:false", None),
    ("vat.bimonthly_reporting_turnover_ceiling", "תקרת מחזור לדיווח דו-חודשי", "statute", "vat", "67", amount),
    ("vat.nonprofit_wage_exemption_ceiling_2026", "תקרת שכר מלכ\"ר פטור ממס שכר (2026)", "statute", "vat", "35", amount),
    ("vat.purchase_documentation_47a_from_2026_07.lower", "47א(א) — סף תחתון (מיולי 2026)", "statute", "vat", "47א", lambda v: [f"{int(v)} ש״ח"]),
    ("vat.purchase_documentation_47a_from_2026_07.upper", "47א(א),(ב) — סף עליון (מיולי 2026)", "statute", "vat", "47א", amount),
    ("vat.refund_report_surplus_threshold_reg23c_from_2026_07", "תקנה 23(ג) — עודף תשומות לדוח החזר", "statute", "vat_regs", "23", amount),
    ("eilat_law.credit_rate", "אילת 11(א) — שיעור הזיכוי ממס הכנסה", "statute", "eilat_law", "11", pct_ctx("בשיעור {p}%")),
    ("eilat_law.credit_ceiling_by_year.2023", "אילת 11(א) — תקרת הכנסה לזיכוי 2023", "statute", "eilat_law", "11",
     lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("eilat_law.credit_ceiling_by_year.2024", "אילת 11(א) — תקרת הכנסה לזיכוי 2024", "statute", "eilat_law", "11",
     lambda v: [f"בשנים 2024-2027, {int(v):,} ש״ח"]),
    ("eilat_law.credit_ceiling_by_year.2025", "אילת 11(א) — תקרת הכנסה לזיכוי 2025", "statute", "eilat_law", "11",
     lambda v: [f"בשנים 2024-2027, {int(v):,} ש״ח"]),
    ("eilat_law.credit_ceiling_by_year.2026", "אילת 11(א) — תקרת הכנסה לזיכוי 2026", "statute", "eilat_law", "11",
     lambda v: [f"בשנים 2024-2027, {int(v):,} ש״ח"]),
    ("eilat_law.credit_ceiling_by_year.2027", "אילת 11(א) — תקרת הכנסה לזיכוי 2027", "statute", "eilat_law", "11",
     lambda v: [f"בשנים 2024-2027, {int(v):,} ש״ח"]),
    ("income_tax.history.2025.vat", "שיעור מע\"מ 2025 — סעיף 2 (צו 2005: 18%)", "statute", "vat", "2", pct),
    ("income_tax.history.2024.vat", "שיעור מע\"מ 2024 (17% עד 31.12.2024) — צו שיעור המס", "external",
     "", "צו מס ערך מוסף (שיעור המס) — נוסח הצו 17% אינו בספרייה (🟡 לאמת ברשומות)", None),
    ("income_tax.history.2023.vat", "שיעור מע\"מ 2023 (17% עד 31.12.2024) — צו שיעור המס", "external",
     "", "צו מס ערך מוסף (שיעור המס) — נוסח הצו 17% אינו בספרייה (🟡 לאמת ברשומות)", None),
    ("procedures.vat_objection_days", "השגה מע\"מ — ימים", "statute", "vat", "82", lambda v: ["שלושים יום"] if v == 30 else ["?"]),
    ("procedures.vat_assessment_limitation_years", "התיישנות שומת מע\"מ — שנים", "statute", "vat", "77", lambda v: ["חמש שנים"] if v == 5 else ["?"]),
    ("procedures.vat_appeal_days", "ערעור מע\"מ — ימים", "statute", "vat_appeal_regs", "2", lambda v: ["שישים ימים"] if v == 60 else ["?"]),
    # ── D22-F04: שומות, השגות, ערעורים והתיישנות — procedures.* (מועדים נקובים בנוסח; אין הערות תיאום/תחולה לפי שנה)
    ("procedures.income_tax_objection_days", "150(א) — השגה על שומה: 30 יום מהמצאת הודעת השומה", "statute", "ordinance", "150",
     lambda v: ["תוך שלושים יום מיום המצאת הודעת השומה"] if v == 30 else ["?"]),
    ("procedures.income_tax_assessor_decision_on_objection_years", "152(ג) — השגה שלא הוכרעה בתום שנה מהגשתה = התקבלה", "statute", "ordinance", "152",
     lambda v: ["בתום שנה מיום שהוגשה השגה"] if v == 1 else ["?"]),
    ("procedures.income_tax_appeal_days", "תקנה 2 (ערעורים בעניני מס הכנסה) — ערעור: 30 יום מהמצאת השומה", "statute", "it_appeal_regs", "2",
     lambda v: ["תוך שלושים יום מהיום שבו נמסרה השומה למערער"] if v == 30 else ["?"]),
    ("procedures.income_tax_assessment_limitation_years", "145(א)(2) — 4 שנים מתום שנת המס שבה נמסר הדוח", "statute", "ordinance", "145",
     lambda v: ["תוך ארבע שנים מתום שנת המס שבה נמסר לו הדו״ח"] if v == 4 else ["?"]),
    ("procedures.real_estate_report_days", "73(א) — הצהרת מוכר: 30 ימים מיום המכירה", "statute", "realestate", "73",
     lambda v: [f"בתוך {int(v)} ימים מיום המכירה"]),
    ("procedures.real_estate_objection_days", "87(א) — השגה (מקרקעין): 30 ימים מהמצאת הודעת השומה", "statute", "realestate", "87",
     lambda v: [f"ותוגש בתוך {int(v)} ימים מיום שנמסרה לו הודעת השומה"]),
    ("procedures.real_estate_appeal_committee_days", "88 — ערר לוועדת ערר: 30 יום מהמצאת ההחלטה", "statute", "realestate", "88",
     lambda v: ["תוך שלושים יום מיום שנמסרה לו ההחלטה"] if v == 30 else ["?"]),
    ("real_estate.shevach_single_apartment_exemption_ceiling", "תקרת פטור דירה יחידה", "statute", "realestate", "49א", amount),
    ("real_estate.purchase_tax_single_apartment[0].up_to", "מס רכישה — דירה יחידה 0%", "statute", "realestate", "9", amount),
    ("real_estate.purchase_tax_additional_apartment[0].up_to", "מס רכישה — דירה נוספת 8%", "statute", "realestate", "9", amount),
    ("real_estate.purchase_tax_additional_apartment_permanent[0].up_to", "מס רכישה — סקאלה קבועה 5%", "statute", "realestate", "9", amount),
    ("real_estate.rent_residential_exemption_ceiling_monthly.value", "תקרת פטור שכירות", "statute", "rent_exemption", "2", amount),
    # ── לוח רשמי של המוסד לביטוח לאומי (official_tables.py → sources/official_tables/btl_employees.json)
    ("national_insurance.max_insurable_monthly", "תקרת ההכנסה המבוטחת", "official", "btl", "max_insurable_monthly", None),
    ("national_insurance.reduced_threshold_monthly", "סף השיעור המופחת (ב\"ל)", "official", "btl", "reduced_threshold_monthly", None),
    ("national_insurance.employee.reduced.health", "בריאות — שיעור מופחת", "official", "btl", "health.reduced.employee", None),
    ("national_insurance.employee.full.health", "בריאות — שיעור מלא", "official", "btl", "health.full.employee", None),
    ("national_insurance.employee.full.ni", "שכיר — שיעור מלא", "official", "btl", "ni.full.employee", None),
    ("national_insurance.employer.reduced", "מעסיק — שיעור מופחת", "official", "btl", "ni.reduced.employer", None),
    ("national_insurance.employer.full", "מעסיק — שיעור מלא", "official", "btl", "ni.full.employer", None),
    ("national_insurance.controlling_shareholder.employer.full", "בעל שליטה — מעסיק מלא", "official", "btl", "columns.controlling_shareholder.full_employer", None),
    ("national_insurance.controlling_shareholder.employer.reduced", "בעל שליטה — מעסיק מופחת", "official", "btl", "columns.controlling_shareholder.reduced_employer", None),
    # ── D02-F04: שכירים — שווי רכב / הטבות. הבדיקה מתאימה מחרוזת בתוך הסעיף, לכן המחרוזות כוללות את הקשר השנה / התקנה
    ("car_benefit.price_cap_2026", "תקרת מחיר לשווי רכב — 2026", "statute", "car_benefit_regs", "1",
     lambda v: [f"בשנת 2026, {int(v):,}"]),
    ("car_benefit.price_cap_by_year.2024", "תקרת מחיר לשווי רכב — 2024", "statute", "car_benefit_regs", "1",
     lambda v: [f"בשנת 2024, {int(v):,}"]),
    ("car_benefit.price_cap_by_year.2025", "תקרת מחיר לשווי רכב — 2025", "statute", "car_benefit_regs", "1",
     lambda v: [f"בשנת 2025, {int(v):,}"]),
    ("car_benefit.price_cap_by_year.2026", "תקרת מחיר לשווי רכב — 2026 (טבלת שנים)", "statute", "car_benefit_regs", "1",
     lambda v: [f"בשנת 2026, {int(v):,}"]),
    ("car_benefit.rate", "שיעור שווי שימוש 2.48% — מדרגה (7) בתקנה 2(א) (בחירת המדרגה לפי נתון סטטיסטי חיצוני — לאמת)", "statute",
     "car_benefit_regs", "2", lambda v: [f"136,000 שקלים חדשים – {round(v * 100, 2):g}%"]),
    ("car_benefit.motorcycle_monthly_by_year.2024", "שווי אופנוע L3 — 2024", "statute", "car_benefit_regs", "2",
     lambda v: [f"בשנת 2024, {int(v):,} ש״ח"]),
    ("car_benefit.motorcycle_monthly_by_year.2025", "שווי אופנוע L3 — 2025", "statute", "car_benefit_regs", "2",
     lambda v: [f"בשנת 2025, {int(v):,} ש״ח"]),
    ("car_benefit.motorcycle_monthly_by_year.2026", "שווי אופנוע L3 — 2026", "statute", "car_benefit_regs", "2",
     lambda v: [f"בשנת 2026, {int(v):,} ש״ח"]),
    # הפחתות רכב ירוק (הוראת שעה 1.1.2022–31.12.2028): המחרוזת כוללת את סכום הבסיס, ולכן מבדילה בין תקנות משנה (ג1)/(ד1)/(ד2)
    ("car_benefit.monthly_reduction_2026.electric", "הפחתת שווי — רכב חשמלי (1(ד2), בסיס 1,200 ₪ — 2026)", "statute",
     "car_benefit_temp_regs", "1", lambda v: [f"בהפחתת 1,200 שקלים חדשים“ ((מתואם לשנת 2022; בשנת 2026, {int(v):,}"]),
    ("car_benefit.monthly_reduction_2026.plugin", "הפחתת שווי — פלאג-אין (1(ד1), בסיס 1,000 ₪ — 2026)", "statute",
     "car_benefit_temp_regs", "1", lambda v: [f"בהפחתת 1,000 שקלים חדשים“ ((מתואם לשנת 2022; בשנת 2026, {int(v):,}"]),
    ("car_benefit.monthly_reduction_2026.hybrid", "הפחתת שווי — היברידי שנרשם מ-1.1.2010 (1(ג1), בסיס 500 ₪ — 2026)", "statute",
     "car_benefit_temp_regs", "1", lambda v: [f"בהפחתת 500 שקלים חדשים“ ((מתואם לשנת 2022; בשנת 2026, {int(v):,}"]),
    ("car_benefit.hybrid_registered_before_2010_reduction_by_year.2024",
     "הפחתת שווי — היברידי שנרשם לפני 1.1.2010 (1(ב1), בסיס 500 ₪ — 2024; ל-2026 הנוסח אינו מציין סכום)", "statute",
     "car_benefit_temp_regs", "1", lambda v: [f"((מתואם לשנת 2022; בשנת 2024, {int(v):,} ש״ח))"]),
    ("employment_benefits.mobile_phone_benefit_cap_monthly", "שווי רדיו טלפון נייד — תקרה חודשית 2023–2027", "statute",
     "ordinance", "2(2)", lambda v: [f"בשנים 2023–2027, {int(v)} ש״ח"]),
    ("employment_benefits.loan_benefit_ceiling_by_year.2023", "תקרת הלוואה (3(ט)) — 2023", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ("employment_benefits.loan_benefit_ceiling_by_year.2024", "תקרת הלוואה (3(ט)) — 2024", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("employment_benefits.loan_benefit_ceiling_by_year.2025", "תקרת הלוואה (3(ט)) — 2025", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("employment_benefits.loan_benefit_ceiling_by_year.2026", "תקרת הלוואה (3(ט)) — 2026", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("employment_benefits.loan_benefit_ceiling_by_year.2027", "תקרת הלוואה (3(ט)) — 2027", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("employment_benefits.loan_benefit_max_interest_by_year.2023", "ריבית מקסימלית להלוואת עובד — 2023", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנת 2023, {round(v * 100, 2):g}%"]),
    ("employment_benefits.loan_benefit_max_interest_by_year.2024", "ריבית מקסימלית להלוואת עובד — 2024", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנת 2024, {round(v * 100, 2):g}%"]),
    ("employment_benefits.loan_benefit_max_interest_by_year.2025", "ריבית מקסימלית להלוואת עובד — 2025", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנת 2025, {round(v * 100, 2):g}%"]),
    ("employment_benefits.loan_benefit_max_interest_by_year.2026", "ריבית מקסימלית להלוואת עובד — 2026", "statute", "ordinance", "3(ט)",
     lambda v: [f"בשנת 2026, {round(v * 100, 2):g}%"]),
    ("employment_benefits.employer_pension_component_cap_3e3_by_year.2023", "3(ה3)(1) תקרת הסכום — 2023", "statute", "ordinance", "3(ה3)",
     lambda v: [f"תקרת הסכום: בשנת 2023, {int(v):,} ש״ח"]),
    ("employment_benefits.employer_pension_component_cap_3e3_by_year.2024", "3(ה3)(1) תקרת הסכום — 2024", "statute", "ordinance", "3(ה3)",
     lambda v: [f"בשנת 2024, {int(v):,} ש״ח"]),
    ("employment_benefits.employer_pension_component_cap_3e3_by_year.2025", "3(ה3)(1) תקרת הסכום — 2025", "statute", "ordinance", "3(ה3)",
     lambda v: [f"בשנת 2025, {int(v):,} ש״ח"]),
    ("employment_benefits.employer_pension_component_cap_3e3_by_year.2026", "3(ה3)(1) תקרת הסכום — 2026", "statute", "ordinance", "3(ה3)",
     lambda v: [f"בשנת 2026, {int(v):,} ש״ח.)"]),
    ("employment_benefits.employer_severance_component_cap_3e3_by_year.2023", "3(ה3) תקרת הפיצויים/ההפקדה — 2023", "statute", "ordinance", "3(ה3)",
     lambda v: [f"תקרת ההפקדה: בשנת 2023, {int(v):,} ש״ח"]),
    ("employment_benefits.employer_severance_component_cap_3e3_by_year.2024", "3(ה3) תקרת הפיצויים/ההפקדה — 2024", "statute", "ordinance", "3(ה3)",
     lambda v: [f"תקרת ההפקדה: בשנת 2023, 39,300 ש״ח; בשנת 2024, {int(v):,} ש״ח"]),
    ("employment_benefits.employer_severance_component_cap_3e3_by_year.2025", "3(ה3) תקרת הפיצויים/ההפקדה — 2025", "statute", "ordinance", "3(ה3)",
     lambda v: [f"בשנת 2024, 41,500 ש״ח; בשנת 2025, {int(v):,} ש״ח"]),
    ("employment_benefits.employer_severance_component_cap_3e3_by_year.2026", "3(ה3) תקרת הפיצויים/ההפקדה — 2026", "statute", "ordinance", "3(ה3)",
     lambda v: [f"בשנת 2025, 44,100 ש״ח; בשנת 2026, {int(v):,} ש״ח"]),
    ("savings.study_fund_employee_salary_cap_monthly", "משכורת קובעת — קרן השתלמות שכיר (3(ה), הערת עורך \"החל ממרץ 2004\")", "statute",
     "ordinance", "3(ה)", lambda v: [f"החל ממרץ 2004, {int(v):,} ש״ח"]),
    ("savings.study_fund_self_employed_income_cap", "תקרת הכנסה קובעת — קרן השתלמות עצמאי (3(ה2)) 2024–2027", "statute",
     "ordinance", "3(ה2)", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    # ── D06-F04: שוק ההון — רווח הון, דיבידנד, ריבית, ניכוי במקור (שיעורים בהקשר המשפט; סכומים בהקשר השנה)
    (_PR + "dividend_regular", "דיבידנד ליחיד", "statute", "ordinance", "125ב", pct_ctx("(1) דיבידנד בידי יחיד – {p}%")),
    (_PR + "dividend_significant_shareholder", "דיבידנד ליחיד בעל מניות מהותי", "statute", "ordinance", "125ב",
     pct_ctx("בחבר־בני־אדם ששילם את הדיבידנד – {p}%")),
    (_PR + "capital_gain_real_regular", "רווח הון ריאלי ליחיד — תקרה", "statute", "ordinance", "91",
     pct_ctx("כאמור בסעיף 121, בשיעור שלא יעלה על {p}%, ויראו")),
    (_PR + "capital_gain_real_significant_shareholder", "רווח הון ריאלי — בעל מניות מהותי", "statute", "ordinance", "91",
     pct_ctx("יחויב במס בשיעור שלא יעלה על {p}%.")),
    (_PR + "capital_gain_unlinked_bond_regular", "אג\"ח/מילווה/הלוואה לא צמודים", "statute", "ordinance", "91",
     pct_ctx("שלא יעלה על {p}%, או של")),
    (_PR + "capital_gain_unlinked_bond_significant_shareholder", "אג\"ח לא צמודה — בעל מניות מהותי", "statute", "ordinance", "91",
     pct_ctx("או של {p}% לענין בעל מניות מהותי")),
    (_PR + "capital_gain_leveraged_101a", "רווח הון במימון ממונף (101א(ב))", "statute", "ordinance", "101א",
     pct_ctx("ניירות ערך במס בשיעור של {p}%")),
    (_PR + "capital_gain_options_102_capital_track", "102 — מסלול רווח הון עם נאמן", "statute", "ordinance", "102",
     pct_ctx("והוא יחויב עליו במס בשיעור של {p}%")),
    (_PR + "mutual_fund_exempt_distribution_125b1", "חלוקה מקרן נאמנות פטורה", "statute", "ordinance", "125ב1",
     pct_ctx("חייבים במס בשיעור של {p}%")),
    (_PR + "inflationary_amount_91c", "סכום אינפלציוני חייב", "statute", "ordinance", "91",
     pct_ctx("הסכום האינפלציוני החייב יהיה {p}%")),
    (_PR + "interest_unlinked_deposits", "ריבית על נכס לא צמוד", "statute", "ordinance", "125ג",
     pct_ctx("מריבית במס בשיעור של {p}%")),
    (_PR + "interest_regular", "ריבית — תקרה כללית", "statute", "ordinance", "125ג",
     pct_ctx("הכנסה מריבית בשיעור שלא יעלה על {p}%")),
    (_PR + "rent_residential_10pct_track", "שכירות מגורים — מסלול 10%", "statute", "ordinance", "122",
     pct_ctx("מס בשיעור של {p}% ממנה")),
    (_PR + "significant_shareholder_threshold", "בעל מניות מהותי — סף החזקה", "statute", "ordinance", "88",
     pct_ctx("ב־{p}% לפחות באחד או יותר")),
    (_PR + "significant_shareholder_lookback_months", "בעל מניות מהותי — 12 חודשים אחורה (125ב(2))", "statute", "ordinance", "125ב",
     lambda v: ["בשנים עשר החודשים שקדמו לו"] if v == 12 else ["?"]),
    (_PR + "significant_shareholder_lookback_months", "בעל מניות מהותי — 12 חודשים אחורה (91(ב)(2))", "statute", "ordinance", "91",
     lambda v: ["ב־12 החודשים שקדמו למכירה"] if v == 12 else ["?"]),
    (_SW + "sale_real_gain_individual", "ניכוי במקור — מכירת ני\"ע ליחיד", "statute", "securities_wht_regs", "2",
     pct_ctx("ינכה מס בשיעור של {p}% מרווח ההון הריאלי")),
    (_SW + "sale_unlinked_individual", "ניכוי במקור — ני\"ע לא צמוד", "statute", "securities_wht_regs", "2",
     pct_ctx("שאינו צמוד למדד, ינכה מס בשיעור של {p}% מרווח ההון")),
    (_SW + "mutual_fund_exempt_unit_individual", "ניכוי במקור — קרן נאמנות פטורה", "statute", "securities_wht_regs", "3א",
     pct_ctx("ינכה ממנו מס בשיעור של {p}%")),
    (_SW + "dividend_individual_significant_shareholder", "ניכוי במקור מדיבידנד — בעל מניות מהותי", "statute",
     "interest_dividend_wht_regs", "2", pct_ctx("שקדמו לתשלום – {p}%")),
    (_SW + "dividend_individual_regular", "ניכוי במקור מדיבידנד — יחיד", "statute", "interest_dividend_wht_regs", "2",
     pct_ctx("שאינו כמפורט בפסקה (1) – {p}%")),
    (_SW + "bank_interest_individual", "ניכוי במקור — ריבית מתאגיד בנקאי", "statute", "interest_dividend_wht_regs", "4",
     pct_ctx("ינכה ממנה מס בשיעור של {p}%, ואולם")),
    (_SW + "bank_interest_unlinked_individual", "ניכוי במקור — ריבית בנקאית על נכס לא צמוד", "statute", "interest_dividend_wht_regs", "4",
     pct_ctx("שאינו צמוד למדד, ינכה מס בשיעור של {p}%")),
    # סכומים לפי שנה — בהקשר הערת התיאום ("בשנת 2023" / "בשנים 2024–2027")
    *[(f"{_IR}{key}.{y}", f"{label} — {y}", "statute", "ordinance", sec, by_year(y))
      for key, label, sec in (("ceiling_125d", "125ד — התקרה המוטבת", "125ד"),
                              ("deduction_125d_b", "125ד(ב) — ניכוי מריבית", "125ד"),
                              ("deduction_125d_c1", "125ד(ג)(1) — ניכוי בגיל פרישה", "125ד"),
                              ("deduction_125d_c2", "125ד(ג)(2) — ניכוי בני זוג בגיל פרישה", "125ד"),
                              ("max_exempt_125e", "125ה — פטור מרבי 35%", "125ה"))
      for y in (2023, 2024, 2025, 2026, 2027)],
    ("capital_markets.rd_loss_recognition_92a.max_investment", "92א(ב) — תקרת השקעה מזכה", "statute", "ordinance", "92א",
     lambda v: ["עד לגובה של 5 מיליון שקלים חדשים"] if v == 5000000 else ["?"]),
    ("capital_markets.rd_loss_recognition_92a.qualifying_period_end", "92א — סוף 'התקופה הקובעת'", "statute", "ordinance", "92א",
     lambda v: ["(31 בדצמבר 2026)"] if v == "2026-12-31" else ["?"]),
    ("capital_markets.rd_loss_recognition_92a.provision_sunset", "92א — סוף הוראת השעה", "statute", "ordinance", "92א",
     lambda v: ["עד יום 31.12.2028"] if v == "2028-12-31" else ["?"]),
    ("capital_markets.loss_offset_inflationary_ratio_92", "92(א)(1) — קיזוז מול סכום אינפלציוני", "statute", "ordinance", "92",
     lambda v: ["כנגד שלושה וחצי שקלים חדשים"] if v == 3.5 else ["?"]),
    # ── D07-F04: נכסים דיגיטליים/קריפטו — חלוקה לינארית (91(ב1)), מועדי הגדרה (88), דוח ומקדמה (91(ד))
    ("capital_markets.linear_split_91b1.rate_fixed_to_change_date_regular", "91(ב1)(1)(א)(2) — שיעור בין המועד הקובע למועד השינוי", "statute", "ordinance", "91",
     pct_ctx("כאמור בסעיף 121 בשיעור שלא יעלה על {p}%, ואולם")),
    ("capital_markets.linear_split_91b1.rate_fixed_to_change_date_significant_shareholder", "91(ב1)(1)(א)(2) — כנ\"ל, בעל מניות מהותי", "statute", "ordinance", "91",
     pct_ctx("(ב)(2) – בשיעור שלא יעלה על {p}%, ובהתקיים")),
    ("capital_markets.linear_split_91b1.fixed_date", "88 — 'מועד קובע'", "statute", "ordinance", "88",
     lambda v: ["(1 בינואר 2003)"] if v == "2003-01-01" else ["?"]),
    ("capital_markets.linear_split_91b1.change_date", "88 — 'מועד השינוי'", "statute", "ordinance", "88",
     lambda v: ["(1 בינואר 2012)"] if v == "2012-01-01" else ["?"]),
    ("capital_markets.report_and_advance_91d.days_after_sale", "91(ד)(1) — דוח ומקדמה בתוך 30 יום", "statute", "ordinance", "91",
     lambda v: [f"בתוך {int(v)} ימים מיום המכירה"]),
    ("capital_markets.report_and_advance_91d.semiannual_report_months_days", "91(ד)(2ג)(ב) — דוח חצי-שנתי", "statute", "ordinance", "91",
     lambda v: ["ביום 31 ביולי וביום 31 בינואר"] if v == ["07-31", "01-31"] else ["?"]),
    # מס יסף — סכום הסף בהקשר השנה (השלמה ל-D01: הערכים הקיימים נבדקים רק כמחרוזת חשופה)
    ("income_tax.history.2023.surtax_threshold", "121ב(א) — סף 2023 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2023)),
    ("income_tax.history.2024.surtax_threshold", "121ב(א) — סף 2024 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2024)),
    ("income_tax.history.2025.surtax_threshold", "121ב(א) — סף 2025 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2025)),
    ("income_tax.surtax.threshold_annual", "121ב(א) — סף 2026 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2026)),
    ("income_tax.history.2027.surtax_threshold", "121ב(א) — סף 2027 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2027)),
    # ── D03-F04: עצמאים — הוצאות מוכרות, קרן השתלמות, ניהול פנקסים, הגשת דוח, מקדמות וקנסות (בהקשר שנה: yr())
    ("self_employed.expenses.light_refreshment_pct", "כיבוד קל — 80% (תקנה 2(1))", "statute", "expenses_regs", "2(1)", lambda v: [f"{int(round(v * 100))}% מההוצאות שהוצאו לכיבוד קל"]),
    ("self_employed.expenses.clothing_pct", "ביגוד עבודה — 80% (תקנה 2(6))", "statute", "expenses_regs", "2(6)", lambda v: [f"{int(round(v * 100))}% מההוצאות שהוציא נישום לרכישת ביגוד"]),
    ("self_employed.expenses.gifts_il_per_person_by_year.2023", "מתנות בישראל — 2023 (לאדם לשנה; הקפאה 120ב(ה))", "statute", "expenses_regs", "2(4)", yr(2023, "בשנת 2023", suffix=" לשנה לאדם")),
    ("self_employed.expenses.gifts_il_per_person_by_year.2024", "מתנות בישראל — 2024 (לאדם לשנה; הקפאה 120ב(ה))", "statute", "expenses_regs", "2(4)", yr(2024, "בשנים 2024 עד 2027", suffix=" לשנה לאדם")),
    ("self_employed.expenses.gifts_il_per_person_by_year.2025", "מתנות בישראל — 2025 (לאדם לשנה; הקפאה 120ב(ה))", "statute", "expenses_regs", "2(4)", yr(2025, "בשנים 2024 עד 2027", suffix=" לשנה לאדם")),
    ("self_employed.expenses.gifts_il_per_person_by_year.2026", "מתנות בישראל — 2026 (לאדם לשנה; הקפאה 120ב(ה))", "statute", "expenses_regs", "2(4)", yr(2026, "בשנים 2024 עד 2027", suffix=" לשנה לאדם")),
    ("self_employed.expenses.gifts_il_per_person_by_year.2027", "מתנות בישראל — 2027 (לאדם לשנה; הקפאה 120ב(ה))", "statute", "expenses_regs", "2(4)", yr(2027, "בשנים 2024 עד 2027", suffix=" לשנה לאדם")),
    ("self_employed.expenses.gifts_abroad_usd_per_person", "מתנות מחוץ לישראל — 15$ לאדם לשנה (נקוב, ללא תיאום בנוסח)", "statute", "expenses_regs", "2(4)", lambda v: [f"{int(v)} דולר של ארצות הברית לשנה לאדם"]),
    ("self_employed.expenses.mobile_phone_nondeductible_cap_by_year.2023", "טלפון נייד — סכום שאינו מותר (הנמוך עם מחצית) 2023", "statute", "expenses_regs", "2ב", yr(2023, "בשנים 2023 עד 2027")),
    ("self_employed.expenses.mobile_phone_nondeductible_cap_by_year.2024", "טלפון נייד — סכום שאינו מותר (הנמוך עם מחצית) 2024", "statute", "expenses_regs", "2ב", yr(2024, "בשנים 2023 עד 2027")),
    ("self_employed.expenses.mobile_phone_nondeductible_cap_by_year.2025", "טלפון נייד — סכום שאינו מותר (הנמוך עם מחצית) 2025", "statute", "expenses_regs", "2ב", yr(2025, "בשנים 2023 עד 2027")),
    ("self_employed.expenses.mobile_phone_nondeductible_cap_by_year.2026", "טלפון נייד — סכום שאינו מותר (הנמוך עם מחצית) 2026", "statute", "expenses_regs", "2ב", yr(2026, "בשנים 2023 עד 2027")),
    ("self_employed.expenses.mobile_phone_nondeductible_cap_by_year.2027", "טלפון נייד — סכום שאינו מותר (הנמוך עם מחצית) 2027", "statute", "expenses_regs", "2ב", yr(2027, "בשנים 2023 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2023.threshold", "טלפון קווי בבית — סף 2023 (תקנה 2ב(א)(1); ב-(א)(2) הערת העורך 2024–2025 בלבד)", "statute", "expenses_regs", "2ב", yr(2023, "בשנת 2023")),
    ("self_employed.expenses.landline_home_office_by_year.2023.floor_up_to_threshold", "טלפון קווי בבית — החלק העולה על ... עד הסף 2023", "statute", "expenses_regs", "2ב", yr(2023, "בשנת 2023")),
    ("self_employed.expenses.landline_home_office_by_year.2023.floor_above_threshold", "טלפון קווי בבית — החלק העולה על ... מעל הסף 2023", "statute", "expenses_regs", "2ב", yr(2023, "בשנת 2023")),
    ("self_employed.expenses.landline_home_office_by_year.2024.threshold", "טלפון קווי בבית — סף 2024 (תקנה 2ב(א)(1); ב-(א)(2) הערת העורך 2024–2025 בלבד)", "statute", "expenses_regs", "2ב", yr(2024, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2024.floor_up_to_threshold", "טלפון קווי בבית — החלק העולה על ... עד הסף 2024", "statute", "expenses_regs", "2ב", yr(2024, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2024.floor_above_threshold", "טלפון קווי בבית — החלק העולה על ... מעל הסף 2024", "statute", "expenses_regs", "2ב", yr(2024, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2025.threshold", "טלפון קווי בבית — סף 2025 (תקנה 2ב(א)(1); ב-(א)(2) הערת העורך 2024–2025 בלבד)", "statute", "expenses_regs", "2ב", yr(2025, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2025.floor_up_to_threshold", "טלפון קווי בבית — החלק העולה על ... עד הסף 2025", "statute", "expenses_regs", "2ב", yr(2025, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2025.floor_above_threshold", "טלפון קווי בבית — החלק העולה על ... מעל הסף 2025", "statute", "expenses_regs", "2ב", yr(2025, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2026.threshold", "טלפון קווי בבית — סף 2026 (תקנה 2ב(א)(1); ב-(א)(2) הערת העורך 2024–2025 בלבד)", "statute", "expenses_regs", "2ב", yr(2026, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2026.floor_up_to_threshold", "טלפון קווי בבית — החלק העולה על ... עד הסף 2026", "statute", "expenses_regs", "2ב", yr(2026, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2026.floor_above_threshold", "טלפון קווי בבית — החלק העולה על ... מעל הסף 2026", "statute", "expenses_regs", "2ב", yr(2026, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2027.threshold", "טלפון קווי בבית — סף 2027 (תקנה 2ב(א)(1); ב-(א)(2) הערת העורך 2024–2025 בלבד)", "statute", "expenses_regs", "2ב", yr(2027, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2027.floor_up_to_threshold", "טלפון קווי בבית — החלק העולה על ... עד הסף 2027", "statute", "expenses_regs", "2ב", yr(2027, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_by_year.2027.floor_above_threshold", "טלפון קווי בבית — החלק העולה על ... מעל הסף 2027", "statute", "expenses_regs", "2ב", yr(2027, "בשנים 2024 עד 2027")),
    ("self_employed.expenses.landline_home_office_pct", "טלפון קווי בבית — 80% (2ב(א)(1))", "statute", "expenses_regs", "2ב", lambda v: [f"הסכום בגובה {int(round(v * 100))}% מהוצאות החזקת הטלפון"]),
    ("self_employed.expenses.dev_area_rent_monthly_cap_by_year.2023", "שכירות דירה באזור פיתוח 17(13) — 2023 (לחודש)", "statute", "ordinance", "17(13)", yr(2023, "בשנת 2023")),
    ("self_employed.expenses.dev_area_rent_monthly_cap_by_year.2024", "שכירות דירה באזור פיתוח 17(13) — 2024 (לחודש)", "statute", "ordinance", "17(13)", yr(2024, "בשנים 2024–2027")),
    ("self_employed.expenses.dev_area_rent_monthly_cap_by_year.2025", "שכירות דירה באזור פיתוח 17(13) — 2025 (לחודש)", "statute", "ordinance", "17(13)", yr(2025, "בשנים 2024–2027")),
    ("self_employed.expenses.dev_area_rent_monthly_cap_by_year.2026", "שכירות דירה באזור פיתוח 17(13) — 2026 (לחודש)", "statute", "ordinance", "17(13)", yr(2026, "בשנים 2024–2027")),
    ("self_employed.expenses.dev_area_rent_monthly_cap_by_year.2027", "שכירות דירה באזור פיתוח 17(13) — 2027 (לחודש)", "statute", "ordinance", "17(13)", yr(2027, "בשנים 2024–2027")),
    ("self_employed.expenses.abroad_travel_2_2.lodging_threshold_usd.2024", "נסיעה לחו\"ל 2(2) — לינה — סף 70$ נקוב — 2024", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2024, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.lodging_threshold_usd.2025", "נסיעה לחו\"ל 2(2) — לינה — סף 70$ נקוב — 2025", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2025, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.lodging_threshold_usd.2026", "נסיעה לחו\"ל 2(2) — לינה — סף 70$ נקוב — 2026", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2026, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.recognized_lodging_cap_usd.2024", "נסיעה לחו\"ל 2(2) — לינה מוכרת — תקרה 160$ נקוב — 2024", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2024, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.recognized_lodging_cap_usd.2025", "נסיעה לחו\"ל 2(2) — לינה מוכרת — תקרה 160$ נקוב — 2025", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2025, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.recognized_lodging_cap_usd.2026", "נסיעה לחו\"ל 2(2) — לינה מוכרת — תקרה 160$ נקוב — 2026", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2026, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.daily_other_with_lodging_usd.2024", "נסיעה לחו\"ל 2(2) — הוצאות אחרות ליום עם לינה (45$ נקוב) — 2024", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2024, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.daily_other_with_lodging_usd.2025", "נסיעה לחו\"ל 2(2) — הוצאות אחרות ליום עם לינה (45$ נקוב) — 2025", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2025, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.daily_other_with_lodging_usd.2026", "נסיעה לחו\"ל 2(2) — הוצאות אחרות ליום עם לינה (45$ נקוב) — 2026", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2026, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.daily_other_no_lodging_usd.2024", "נסיעה לחו\"ל 2(2) — הוצאות אחרות ליום בלי לינה (75$ נקוב) — 2024", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2024, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.daily_other_no_lodging_usd.2025", "נסיעה לחו\"ל 2(2) — הוצאות אחרות ליום בלי לינה (75$ נקוב) — 2025", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2025, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.daily_other_no_lodging_usd.2026", "נסיעה לחו\"ל 2(2) — הוצאות אחרות ליום בלי לינה (75$ נקוב) — 2026", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2026, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.car_rental_daily_usd.2024", "נסיעה לחו\"ל 2(2) — שכירת רכב ליום (35$ נקוב) — 2024", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2024, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.car_rental_daily_usd.2025", "נסיעה לחו\"ל 2(2) — שכירת רכב ליום (35$ נקוב) — 2025", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2025, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.car_rental_daily_usd.2026", "נסיעה לחו\"ל 2(2) — שכירת רכב ליום (35$ נקוב) — 2026", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2026, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.education_monthly_per_child_usd.2024", "נסיעה לחו\"ל 2(2) — חינוך ילד לחודש (400$ נקוב) — 2024", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2024, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.education_monthly_per_child_usd.2025", "נסיעה לחו\"ל 2(2) — חינוך ילד לחודש (400$ נקוב) — 2025", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2025, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.education_monthly_per_child_usd.2026", "נסיעה לחו\"ל 2(2) — חינוך ילד לחודש (400$ נקוב) — 2026", "statute", "expenses_regs", "2(2)", lambda v: ["בשנת 2026, " + f"{int(v)}$"]),
    ("self_employed.expenses.abroad_travel_2_2.over_threshold_lodging_pct", "לינה מעל הסף — 75% (2(2)(ב)(1)(ב)(2))", "statute", "expenses_regs", "2(2)", lambda v: [f"{int(round(v * 100))}% מהוצאות הלינה המוכרות"]),
    ("self_employed.expenses.abroad_travel_2_2.listed_places_max_pct", "מקומות ברשימה — עד 125% (2(2)(ה))", "statute", "expenses_regs", "2(2)", lambda v: [f"עד {int(round(v * 100))}% מסכומי ההוצאות"]),
    ("self_employed.car_expenses.general_pct", "הוצאות רכב — רכב כללי (נקוב; ללא שנה)", "statute", "car_expenses_regs", "2", lambda v: [(lambda p: f"בגובה {p}% מהוצאות החזקת הרכב")(f"{v * 100:g}")]),
    ("self_employed.car_expenses.motorcycle_l3_pct", "הוצאות רכב — אופנוע L3 (1א) (נקוב; ללא שנה)", "statute", "car_expenses_regs", "2", lambda v: [(lambda p: f"בגובה {p}% מהוצאות החזקת הרכב")(f"{v * 100:g}")]),
    ("self_employed.car_expenses.taxi_bus_m1_pct", "הוצאות רכב — מונית/אוטובוס M1 (1ב) (נקוב; ללא שנה)", "statute", "car_expenses_regs", "2", lambda v: [(lambda p: f"בגובה {p}% מהוצאת החזקת הרכב")(f"{v * 100:g}")]),
    ("self_employed.car_expenses.patrol_desert_m1_pct", "הוצאות רכב — רכב סיור/מדברי M1 (1ג) (נקוב; ללא שנה)", "statute", "car_expenses_regs", "2", lambda v: [(lambda p: f"בגובה {p}% מהוצאות החזקת הרכב")(f"{v * 100:g}")]),
    ("self_employed.car_expenses.driving_instruction_pct", "הוצאות רכב — רכב להוראת נהיגה (1ד) (נקוב; ללא שנה)", "statute", "car_expenses_regs", "2", lambda v: [(lambda p: f"בגובה {p}% מהוצאות החזקת הרכב")(f"{v * 100:g}")]),
    ("self_employed.car_expenses.driving_instruction_two_cars_pct", "הוצאות רכב — הוראת נהיגה — שני כלי רכב, אחד אוטומטי (1ד) (נקוב; ללא שנה)", "statute", "car_expenses_regs", "2", lambda v: [(lambda p: f"במקום ”77.5%“ יקראו ”{p}%“")(f"{v * 100:g}")]),
    ("self_employed.study_fund.income_cap_by_year.2023", "קרן השתלמות עצמאי — הכנסה קובעת 2023 (17(5א))", "statute", "ordinance", "17(5א)", yr(2023, "בשנת 2023")),
    ("self_employed.study_fund.income_cap_by_year.2024", "קרן השתלמות עצמאי — הכנסה קובעת 2024 (17(5א))", "statute", "ordinance", "17(5א)", yr(2024, "בשנים 2024–2027")),
    ("self_employed.study_fund.income_cap_by_year.2025", "קרן השתלמות עצמאי — הכנסה קובעת 2025 (17(5א))", "statute", "ordinance", "17(5א)", yr(2025, "בשנים 2024–2027")),
    ("self_employed.study_fund.income_cap_by_year.2026", "קרן השתלמות עצמאי — הכנסה קובעת 2026 (17(5א))", "statute", "ordinance", "17(5א)", yr(2026, "בשנים 2024–2027")),
    ("self_employed.study_fund.income_cap_by_year.2027", "קרן השתלמות עצמאי — הכנסה קובעת 2027 (17(5א))", "statute", "ordinance", "17(5א)", yr(2027, "בשנים 2024–2027")),
    ("savings.study_fund_self_employed_income_cap", "קרן השתלמות עצמאי — הכנסה קובעת (שנת 2026)", "statute", "ordinance", "17(5א)", yr(2026, "בשנים 2024–2027")),
    ("savings.study_fund_self_employed_deductible_rate", "קרן השתלמות עצמאי — 4.5% מההכנסה הקובעת", "statute", "ordinance", "17(5א)", lambda v: [f"{round(v * 100, 2):g}% מהכנסתו הקובעת"]),
    ("savings.study_fund_self_employed_deductible_cap", "קרן השתלמות עצמאי — תקרת ניכוי (4.5% × הכנסה קובעת, מעוגל)", "derived", "ordinance", "17(5א)", lambda v: [f"{int(get('savings.study_fund_self_employed_income_cap')):,}"] if abs(v - get("savings.study_fund_self_employed_deductible_rate") * get("savings.study_fund_self_employed_income_cap")) < 1 else ["?"]),
    ("self_employed.study_fund.exempt_deposit_9_16b_by_year.2023", "קרן השתלמות עצמאי — ההפקדה המוטבת לפטור במשיכה 2023 (9(16ב))", "statute", "ordinance", "9(16ב)", yr(2023, "בשנת 2023")),
    ("self_employed.study_fund.exempt_deposit_9_16b_by_year.2024", "קרן השתלמות עצמאי — ההפקדה המוטבת לפטור במשיכה 2024 (9(16ב))", "statute", "ordinance", "9(16ב)", yr(2024, "בשנת 2024")),
    ("self_employed.study_fund.exempt_deposit_9_16b_by_year.2025", "קרן השתלמות עצמאי — ההפקדה המוטבת לפטור במשיכה 2025 (9(16ב))", "statute", "ordinance", "9(16ב)", yr(2025, "בשנים 2025 ו־2026")),
    ("self_employed.study_fund.exempt_deposit_9_16b_by_year.2026", "קרן השתלמות עצמאי — ההפקדה המוטבת לפטור במשיכה 2026 (9(16ב))", "statute", "ordinance", "9(16ב)", yr(2026, "בשנים 2025 ו־2026")),
    ("savings.study_fund_self_employed_cg_exempt_deposit_cap", "ההפקדה המוטבת 9(16ב) — 2026 (שם המפתח 'cg_exempt' מטעה: זהו פטור על משיכה, לא רווח הון)", "statute", "ordinance", "9(16ב)", yr(2026, "בשנים 2025 ו־2026")),
    ("self_employed.ni_deduction_47a_pct", "ניכוי 52% מדמי ביטוח לאומי של עצמאי (47א(א))", "statute", "ordinance", "47א", lambda v: [f"ניכוי של {int(round(v * 100))}% מהסכום ששילם"]),
    ("self_employed.bookkeeping.thresholds_no_year.service_provider.double_entry_turnover_above", "פנקסים — נותן שירות — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#20", lambda v: [f"נותן שירות שמחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.service_provider.mid_tier_turnover_above", "פנקסים — נותן שירות — דרגה בינונית מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#20", lambda v: [f"נותן שירות שמחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.service_provider.mid_tier_employees_min", "פנקסים — נותן שירות — מועסקים (דרגה בינונית) (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#20", lambda v: [f"אך בעסקו {int(v):,} מועסקים או יותר"]),
    ("self_employed.bookkeeping.thresholds_no_year.service_provider.inventory_material_value", "פנקסים — מלאי מהותי — ערך מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#20", lambda v: [f"ערך המלאי עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.retailer.double_entry_turnover_above", "פנקסים — קמעונאי — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#12", lambda v: [f"קמעונאי שמחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.retailer.mid_tier_turnover_above", "פנקסים — קמעונאי — דרגה ב' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#12", lambda v: [f"קמעונאי שמחזור עסקו עולה על {int(v):,} שקלים חדשים ואינו עולה על 3,800,000"]),
    ("self_employed.bookkeeping.thresholds_no_year.retailer.low_tier_turnover_above", "פנקסים — קמעונאי — דרגה ג' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#12", lambda v: [f"קמעונאי שמחזור עסקו עולה על {int(v):,} שקלים חדשים ואינו עולה על 2,150,000"]),
    ("self_employed.bookkeeping.thresholds_no_year.wholesaler.double_entry_turnover_above", "פנקסים — סיטונאי — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#11", lambda v: [f"סיטונאי שמחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.wholesaler.mid_tier_turnover_above", "פנקסים — סיטונאי — דרגה ב' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#11", lambda v: [f"סיטונאי שמחזור עסקו עולה על {int(v):,} שקלים חדשים אך אינו עולה על 10,100,000"]),
    ("self_employed.bookkeeping.thresholds_no_year.manufacturer.double_entry_turnover_above", "פנקסים — יצרן — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#10", lambda v: [f"יצרן שמחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.manufacturer.tier_b_turnover_above", "פנקסים — יצרן — דרגה ב' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#10", lambda v: [f"יצרן שמחזור עסקו עולה על {int(v):,} שקלים חדשים אך אינו עולה על 10,100,000"]),
    ("self_employed.bookkeeping.thresholds_no_year.manufacturer.tier_c_turnover_above", "פנקסים — יצרן — דרגה ג' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#10", lambda v: [f"יצרן שמחזור עסקו עולה על {int(v):,} שקלים חדשים אך אינו עולה על 3,800,000"]),
    ("self_employed.bookkeeping.thresholds_no_year.contractor.double_entry_turnover_above", "פנקסים — קבלן — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#13", lambda v: [f"קבלן שעלות הבניה בעסקו או מחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.contractor.mid_tier_turnover_above", "פנקסים — קבלן — דרגה ב' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#13", lambda v: [f"עולה על {int(v):,} שקלים חדשים ואינה עולה על 3,800,000 שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.contractor.work_account_unit_price_above", "פנקסים — קבלן — חשבון עבודה ליחידת בניה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#13", lambda v: [f"לכל יחידת בניה שמחירה נקבע בסכום העולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.real_estate_dealer.double_entry_turnover_above", "פנקסים — סוחר מקרקעין — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#18", lambda v: [f"סוחר מקרקעין שמחזור עסקו בתוספת עלות המלאי לסוף השנה הקובעת, עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.real_estate_broker.double_entry_annual_commission_above", "פנקסים — מתווך מקרקעין — עמלה שנתית מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#18", lambda v: [f"מתווך מקרקעין שעמלתו השנתית עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.car_dealer.double_entry_turnover_above", "פנקסים — סוחר רכב — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#19", lambda v: [f"סוחר רכב שמחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.car_broker.double_entry_annual_commission_above", "פנקסים — מתווך רכב — עמלה שנתית מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#19", lambda v: [f"מתווך רכב שעמלתו השנתית עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.farmer.double_entry_turnover_above", "פנקסים — חקלאי — חשבונאות כפולה מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#21", lambda v: [f"חקלאי שמחזורו בחקלאות עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.farmer.mid_tier_turnover_above", "פנקסים — חקלאי — דרגה ב' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "2#21", lambda v: [f"חקלאי שמחזורו בחקלאות עולה על {int(v):,} שקלים חדשים אך אינו עולה על 5,100,000"]),
    ("self_employed.bookkeeping.thresholds_no_year.garage.tier_a_turnover_above", "פנקסים — מוסך — דרגה א' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "5#12", lambda v: [f"כשמחזור עסקו עולה על {int(v):,} שקלים חדשים"]),
    ("self_employed.bookkeeping.thresholds_no_year.garage.tier_b_turnover_above", "פנקסים — מוסך — דרגה ב' מעל (ללא הערת תיאום/שנה בנוסח)", "statute", "bookkeeping_regs", "5#12", lambda v: [f"כשמחזור עסקו עולה על {int(v):,} שקלים חדשים ואינו עולה על 2,950,000"]),
    ("self_employed.bookkeeping.reg2_exempt_if_withheld_pct", "תקנה 2(א)(1) — פטור מניהול מערכת חשבונות אם נוכה ≥40%", "statute", "bookkeeping_regs", "2", lambda v: [f"בשיעור שאינו נמוך מ{chr(0x5be)}{int(round(v * 100))}%"]),
    ("self_employed.bookkeeping.reg2_exempt_if_withheld_pct_with_assessor_approval", "תקנה 2(א)(1) — באישור פקיד שומה ≥30%", "statute", "bookkeeping_regs", "2", lambda v: [f"בשיעור שאינו נמוך מ{chr(0x5be)}{int(round(v * 100))}%"]),
    ("self_employed.bookkeeping.retention_years_from_tax_year_end", "תקנה 25(ג) — שמירה 7 שנים מתום שנת המס (או 6 מהגשה, המאוחר)", "statute", "bookkeeping_regs", "25", lambda v: ["במשך שבע שנים מתום שנת המס"] if v == 7 else ["?"]),
    ("self_employed.bookkeeping.retention_years_from_filing", "תקנה 25(ג) — 6 שנים מיום הגשת הדוח", "statute", "bookkeeping_regs", "25", lambda v: ["במשך שש שנים מיום הגשת הדו״ח"] if v == 6 else ["?"]),
    ("self_employed.bookkeeping.retention_years_ancillary_docs", "תקנה 25(ד) — מסמכים נלווים 3 שנים מהגשה", "statute", "bookkeeping_regs", "25", lambda v: ["יישמרו במשך שלוש שנים לפחות"] if v == 3 else ["?"]),
    ("self_employed.bookkeeping.books_committee_appeal_days_130d", "130(ד)(1) — ערר לוועדה לקבילות פנקסים: 30 יום", "statute", "ordinance", "130", lambda v: [f"תוך {int(v)} יום מיום קבלת ההודעה"]),
    ("self_employed.bookkeeping.books_committee_request_months_130a2", "130(א)(2) — ערר על דחיית בקשה לשינוי הוראות: שלושה חדשים", "statute", "ordinance", "130", lambda v: ["תוך שלושה חדשים"] if v == 3 else ["?"]),
    ("self_employed.bookkeeping.inadmissible_books_review_request_days_130i2", "130(יא)(2) — בקשה לעיון חוזר: 30 ימים", "statute", "ordinance", "130", lambda v: [f"בתוך {int(v)} ימים מיום קבלת ההחלטה"]),
    ("self_employed.bookkeeping.inadmissible_books_appeal_days_130i2", "130(יא)(2) — ערעור: 60 ימים", "statute", "ordinance", "130", lambda v: [f"יהיה {int(v)} ימים מיום מתן החלטתו"]),
    ("self_employed.filing.tiny_business_turnover_ceiling_by_year.2024", "עסק זעיר 87ב(1) = תקרת עוסק פטור (חוק מע\"מ 1) — 2024", "statute", "vat", "1", yr(2024, "בשנים 2024 ו־2025")),
    ("self_employed.filing.tiny_business_turnover_ceiling_by_year.2025", "עסק זעיר 87ב(1) = תקרת עוסק פטור (חוק מע\"מ 1) — 2025", "statute", "vat", "1", yr(2025, "בשנים 2024 ו־2025")),
    ("self_employed.filing.tiny_business_turnover_ceiling_by_year.2026", "עסק זעיר 87ב(1) = תקרת עוסק פטור (חוק מע\"מ 1) — 2026", "statute", "vat", "1", yr(2026, "בשנת 2026")),
    ("self_employed.filing.tiny_business_deduction_pct_87d", "בעל עסק זעיר — ניכוי 30% ממחזור (87ד(א))", "statute", "ordinance", "87ד", lambda v: [f"{int(round(v * 100))}% ממחזור העסקאות"]),
    ("self_employed.filing.online_report_exemption_income_by_year.2023.single", "פטור מדוח עצמאי מקוון — יחיד 2023 (131(ב2) הערה)", "statute", "ordinance", "131", lambda v: [f"בשנת 2023, " + f"{int(v):,} ש״ח ליחיד"]),
    ("self_employed.filing.online_report_exemption_income_by_year.2023.couple", "פטור מדוח עצמאי מקוון — זוג 2023 (131(ב2) הערה)", "statute", "ordinance", "131", lambda v: [f"בשנת 2023, " + f"{int(get('self_employed.filing.online_report_exemption_income_by_year.2023.single')):,} ש״ח ליחיד, {int(v):,} ש״ח לזוג"]),
    ("self_employed.filing.online_report_exemption_income_by_year.2024.single", "פטור מדוח עצמאי מקוון — יחיד 2024 (131(ב2) הערה)", "statute", "ordinance", "131", lambda v: [f"בשנת 2024, " + f"{int(v):,} ש״ח ליחיד"]),
    ("self_employed.filing.online_report_exemption_income_by_year.2024.couple", "פטור מדוח עצמאי מקוון — זוג 2024 (131(ב2) הערה)", "statute", "ordinance", "131", lambda v: [f"בשנת 2024, " + f"{int(get('self_employed.filing.online_report_exemption_income_by_year.2024.single')):,} ש״ח ליחיד, {int(v):,} ש״ח לזוג"]),
    ("self_employed.filing.online_report_exemption_income_by_year.2025.single", "פטור מדוח עצמאי מקוון — יחיד 2025 (131(ב2) הערה)", "statute", "ordinance", "131", lambda v: [f"בשנת 2025, " + f"{int(v):,} ש״ח ליחיד"]),
    ("self_employed.filing.online_report_exemption_income_by_year.2025.couple", "פטור מדוח עצמאי מקוון — זוג 2025 (131(ב2) הערה)", "statute", "ordinance", "131", lambda v: [f"בשנת 2025, " + f"{int(get('self_employed.filing.online_report_exemption_income_by_year.2025.single')):,} ש״ח ליחיד, {int(v):,} ש״ח לזוג"]),
    ("self_employed.filing.exemption_regs_tables_2023_2026.table_1_salary_like", "תקנות פטור מדוח — טבלה 1 בנספחים (משכורת, תוספת א׳ — זיהוי לפי סדר; לאמת) 2023–2026", "statute", "filing_exemption_regs", "?", lambda v: [f"בשנים 2023–2026, {int(v):,} ש״ח"]),
    ("self_employed.filing.exemption_regs_tables_2023_2026.table_2_rent_like", "תקנות פטור מדוח — טבלה 2 בנספחים (הכנסה נוספת/שכירות — זיהוי לפי סדר; לאמת) 2023–2026", "statute", "filing_exemption_regs", "?#2", lambda v: [f"בשנים 2023–2026, {int(v):,} ש״ח"]),
    ("self_employed.filing.exemption_regs_tables_2023_2026.table_3a_unlabelled", "תקנות פטור מדוח — טבלה 3א בנספחים (זיהוי לפי סדר; לאמת) 2023–2026", "statute", "filing_exemption_regs", "?#3", lambda v: [f"בשנים 2023–2026, {int(v):,} ש״ח"]),
    ("self_employed.filing.exemption_regs_tables_2023_2026.table_3b_unlabelled", "תקנות פטור מדוח — טבלה 3ב בנספחים (זיהוי לפי סדר; לאמת) 2023–2026", "statute", "filing_exemption_regs", "?#3", lambda v: [f"בשנים 2023–2026, {int(v):,} ש״ח"]),
    ("self_employed.filing.exemption_regs_3a6b_foreign_assets_2023_2026", "תקנה 3(א)(6)(ב) — נכסי חוץ מעל (2023–2026)", "statute", "filing_exemption_regs", "3", lambda v: [f"בשנים 2023–2026, {int(v):,} ש״ח"]),
    ("self_employed.filing.exemption_regs_3a8_surtax_2024_2027", "תקנה 3(א)(8) — מס נוסף 121ב (2024–2027)", "statute", "filing_exemption_regs", "3", lambda v: [f"בשנים 2024–2027, {int(v):,} ש״ח"]),
    ("self_employed.filing.deadline_regular_132a", "132(א) — מועד הגשה: 30 באפריל", "statute", "ordinance", "132", lambda v: ["30 באפריל"] if v == "04-30" else ["?"]),
    ("self_employed.filing.deadline_double_entry_or_online_132b", "132(ב)(1),(1א) — חשבונאות כפולה / דוח עצמאי מקוון: 31 במאי", "statute", "ordinance", "132", lambda v: ["31 במאי"] if v == "05-31" else ["?"]),
    ("self_employed.advances.monthly_pct_of_prior_year_tax", "מקדמות 175(א) — 10% מהמס לשנה הקובעת", "statute", "ordinance", "175", lambda v: [f"מקדמה של {int(round(v * 100))}% מסכום המס"]),
    ("self_employed.advances.installments_feb_to_nov", "מקדמות 175(א) — עשרה תשלומים פברואר–נובמבר", "statute", "ordinance", "175", lambda v: ["עשרת החדשים פברואר עד נובמבר"] if v == 10 else ["?"]),
    ("self_employed.advances.payment_day_of_month", "מקדמות 175(א) — ב-15 בחודש", "statute", "ordinance", "175", lambda v: ["ביום החמישה עשר"] if v == 15 else ["?"]),
    # ── D11-F04: חברה משפחתית / שקופה / חברת בית — 125ב(3)
    (_PR + "dividend_family_company_125b3", "דיבידנד בידי חברה משפחתית — 125ב(3)", "statute", "ordinance", "125ב",
     pct_ctx("(3) דיבידנד בידי חברה משפחתית – {p}%")),
    (_PR + "dividend_family_company_significant_125b3", "דיבידנד בידי חברה משפחתית, נישום בעל מניות מהותי — 125ב(3)", "statute", "ordinance", "125ב",
     pct_ctx("בחברה ששילמה את הדיבידנד – {p}%")),
    ("self_employed.advances.family_company_dividend_addition_pct_175e", "מקדמות 175(ה) — חברה משפחתית שקיבלה דיבידנד: +25% מהדיבידנד", "statute", "ordinance", "175", lambda v: [f"בשיעור של {int(round(v * 100))}% מסכום הדיבידנד"]),
    ("self_employed.penalties.late_filing_monthly_base_2016_188a", "188(א) — קנס איחור בהגשת דוח לחודש (נקוב נכון ל-2016; תיאום לשנה לא בנוסח)", "statute", "ordinance", "188", lambda v: [f"קנס של {int(v)} שקלים חדשים ((נכון לשנת 2016))"]),
    ("self_employed.penalties.withholding_report_monthly_base_2016_188cd", "188(ג),(ד) — דוחות ניכוי/נוספים לחודש (נקוב נכון ל-2016)", "statute", "ordinance", "188", lambda v: [f"קנס של {int(v)} שקלים חדשים ((נכון לשנת 2016))"]),
    ("self_employed.penalties.missing_withholding_form_per_person_base_2016_188f", "188(ו) — אי-מסירת טופס ניכוי לכל אדם (נקוב נכון ל-2016)", "statute", "ordinance", "188", lambda v: [f"בסכום של {int(v)} ש״ח ((נכון לשנת 2016))"]),
    ("self_employed.penalties.deficit_fine_pct_191b", "191(ב) — קנס גרעון 15%", "statute", "ordinance", "191", lambda v: [f"בקנס בשיעור של {int(round(v * 100))}% מסכום הגרעון"]),
    ("self_employed.penalties.deficit_threshold_pct_of_tax_191b", "191(ב) — גרעון העולה על 50% מהמס", "statute", "ordinance", "191", lambda v: [f"גרעון העולה על {int(round(v * 100))}% מהמס"]),
    ("self_employed.penalties.deficit_fine_pct_191g1", "191(ג1) — קנס 30% (עמדה חייבת בדיווח וכו')", "statute", "ordinance", "191", lambda v: [f"קנס בשיעור של {int(round(v * 100))}% מסכום הגירעון"]),
    ("self_employed.penalties.deficit_threshold_191g1", "191(ג1) — גירעון מעל 500 אלף ₪", "statute", "ordinance", "191", lambda v: [f"בסכום העולה על {int(v // 1000)} אלף שקלים חדשים"]),
    # ── D08-F04: בעלי שליטה — 62א, 3(ט), 3(ט1), 3(י), 77, 81ב; בנוסף: רכיבי ב"ל של בעל שליטה ושיעורי מס משולבים
    ("national_insurance.controlling_shareholder.employee.reduced.health", "בעל שליטה — בריאות שכיר מופחת", "official", "btl", "health.reduced.employee", None),
    ("national_insurance.controlling_shareholder.employee.full.health", "בעל שליטה — בריאות שכיר מלא", "official", "btl", "health.full.employee", None),
    ("national_insurance.controlling_shareholder.employee.reduced.ni", "בעל שליטה — ב\"ל שכיר מופחת (סה\"כ שכיר פחות בריאות)", "official", "btl",
     "columns.controlling_shareholder.reduced_total_employee-health.reduced.employee", None),
    ("national_insurance.controlling_shareholder.employee.full.ni", "בעל שליטה — ב\"ל שכיר מלא (סה\"כ שכיר פחות בריאות)", "official", "btl",
     "columns.controlling_shareholder.full_total_employee-health.full.employee", None),
    ("corporate.combined_23_30", "מס משולב: חברה 23% + דיבידנד 30% (1-(1-0.23)(1-0.30))", "derived", "ordinance", "125ב",
     lambda v: (["בחבר־בני־אדם ששילם את הדיבידנד – 30%"]
                if abs(1 - (1 - DATA["corporate"]["corporate_tax_rate"]) * (1 - DATA["income_tax"]["passive_income_rates"]["dividend_significant_shareholder"]) - v) < 0.0005 else ["?"])),
    ("corporate.combined_23_30_with_surtax_5", "מס משולב כולל מס יסף 3%+2% (1-(1-0.23)(1-0.30-0.05))", "derived", "ordinance", "125ב",
     lambda v: (["בחבר־בני־אדם ששילם את הדיבידנד – 30%"]
                if abs(1 - (1 - DATA["corporate"]["corporate_tax_rate"]) * (1 - DATA["income_tax"]["passive_income_rates"]["dividend_significant_shareholder"]
                                                                          - DATA["income_tax"]["surtax"]["rate_general"] - DATA["income_tax"]["surtax"]["rate_additional_capital"]) - v) < 0.0005 else ["?"])),
    ("corporate.controlling_shareholders.loan_3t_controlling_pct", "3(ט)(1)(ג) — בעל שליטה: 5% מההון המונפק", "statute", "ordinance", "3(ט)",
     pct_ctx("{p}% לפחות מהון המניות שהוצא")),
    ("corporate.controlling_shareholders.withdrawal_3t1_cumulative_threshold", "3(ט1)(1) — סף משיכות מצטבר (100,000 ₪; כתוב במילים)", "statute", "ordinance", "3(ט1)",
     lambda v: ["על מאה אלף שקלים חדשים"] if v == 100000 else ["?"]),
    ("corporate.controlling_shareholders.interest_3i_by_year.2023", "תקנה 2(א) לתקנות שיעור ריבית 3(י) — 2023", "statute", "interest_3i_regs", "2",
     lambda v: [f"בשנת 2023, {round(v * 100, 2):g}%"]),
    ("corporate.controlling_shareholders.interest_3i_by_year.2024", "תקנה 2(א) לתקנות שיעור ריבית 3(י) — 2024", "statute", "interest_3i_regs", "2",
     lambda v: [f"בשנת 2024, {v * 100:.2f}%"]),
    ("corporate.controlling_shareholders.interest_3i_by_year.2025", "תקנה 2(א) לתקנות שיעור ריבית 3(י) — 2025", "statute", "interest_3i_regs", "2",
     lambda v: [f"בשנת 2025, {v * 100:.2f}%"]),
    ("corporate.controlling_shareholders.interest_3i_by_year.2026", "תקנה 2(א) לתקנות שיעור ריבית 3(י) — 2026", "statute", "interest_3i_regs", "2",
     lambda v: [f"בשנת 2026, {v * 100:.2f}%"]),
    ("corporate.controlling_shareholders.deemed_dividend_77.min_distribution_pct", "77(א) — חלוקה מינימלית 50% מהרווחים", "statute", "ordinance", "77",
     pct_ctx("בשיעור של {p}% לפחות מתוך רווחיה")),
    ("corporate.controlling_shareholders.deemed_dividend_77.years", "77(א) — חמש שנים לחלוקה", "statute", "ordinance", "77",
     lambda v: ["עד תום חמש שנים"] if v == 5 else ["?"]),
    ("corporate.controlling_shareholders.deemed_dividend_77.accumulated_floor", "77(א) — רווחים נצברים מעל 10 מיליון ₪ (במילים)", "statute", "ordinance", "77",
     lambda v: ["עולים על עשרה מיליון שקלים חדשים"] if v == 10_000_000 else ["?"]),
    ("corporate.controlling_shareholders.deemed_dividend_77.post_instruction_floor", "77(א) — רצפת רווחים נצברים אחרי הוראה: 6 מיליון ₪ (במילים)", "statute", "ordinance", "77",
     lambda v: ["משישה מיליון שקלים חדשים"] if v == 6_000_000 else ["?"]),
    ("corporate.controlling_shareholders.deemed_dividend_77.max_deemed_pct", "77(א) — עד 50% מהרווחים רואים כמחולקים", "statute", "ordinance", "77",
     pct_ctx("בחלק של עד {p}% מרווחיה")),
    ("corporate.controlling_shareholders.retained_profits_exemptions_81b.loss_pct_of_accumulated", "81ב(ב)(1) — הפסד מעל 10% מהרווחים הנצברים", "statute", "ordinance", "81ב",
     pct_ctx("עולה על {p}% מסכום הרווחים הנצברים")),
    ("corporate.controlling_shareholders.retained_profits_exemptions_81b.dividend_pct_of_excess", "81ב(ב)(2) — דיבידנד מעל 50% מהרווחים העודפים", "statute", "ordinance", "81ב",
     pct_ctx("עולה על {p}% מסכום הרווחים העודפים")),
    ("corporate.controlling_shareholders.retained_profits_exemptions_81b.dividend_pct_of_accumulated", "81ב(ב)(3) — דיבידנד 6% או יותר מהרווחים הנצברים", "statute", "ordinance", "81ב",
     pct_ctx("הוא בשיעור של {p}% או יותר")),
    ("corporate.controlling_shareholders.personal_exertion_62a.officer_exception_holding_pct", "62א(א)(1) — חריג נושא משרה: 25% באחר", "statute", "ordinance", "62א",
     pct_ctx("ב־{p}% או יותר באחד מאמצעי השליטה")),
    ("corporate.controlling_shareholders.personal_exertion_62a.employee_test_income_pct", "62א(א)(3) — מבחן 70% מההכנסה", "statute", "ordinance", "62א",
     pct_ctx("אם מקורן של {p}% או יותר")),
    ("corporate.controlling_shareholders.personal_exertion_62a.employee_test_min_employees", "62א(א)(5) — ארבעה מועסקים (פטור ממבחן 70%)", "statute", "ordinance", "62א",
     lambda v: ["המעסיקה ארבעה מועסקים או יותר"] if v == 4 else ["?"]),
    ("corporate.controlling_shareholders.personal_exertion_62a.material_holder_pct", "62א(א1)(2)(ג) — מחזיק מהותי 30%", "statute", "ordinance", "62א",
     pct_ctx("ב־{p}% לפחות מסוג כלשהו של אמצעי השליטה")),
    ("corporate.controlling_shareholders.personal_exertion_62a.high_labor_turnover_cap_per_controller", "62א(א1)(1)(א) — 30 מיליון ₪ לכל בעל שליטה", "statute", "ordinance", "62א",
     lambda v: ["30 מיליון שקלים חדשים"] if v == 30_000_000 else ["?"]),
    ("corporate.controlling_shareholders.personal_exertion_62a.profitability_threshold", "62א(א1)(1)(ב) — שיעור רווחיות מעל 25%", "statute", "ordinance", "62א",
     pct_ctx("שיעור הרווחיות של חברת המעטים עלה על {p}%")),
    ("corporate.controlling_shareholders.personal_exertion_62a.high_labor_deduction_share", "62א(א1)(1) — הפחתת 25% מההפרש", "statute", "ordinance", "62א",
     pct_ctx("בהפחתת סכום השווה למכפלה של {p}%")),
    ("corporate.controlling_shareholders.personal_exertion_62a.deemed_share_a2_a3", "62א(א3) — 55% מהדיבידנד שחולק לחברת מעטים", "statute", "ordinance", "62א",
     pct_ctx("{p}% מסכום הדיבידנד שחולק לחברת מעטים")),
    ("corporate.controlling_shareholders.personal_exertion_62a.accumulated_profits_ceiling", "62א(א1)(2)(ג)(2) — רווחים נצברים עד 750 אלף ₪", "statute", "ordinance", "62א",
     lambda v: ["750 אלף שקלים חדשים"] if v == 750_000 else ["?"]),
    # ── D10-F04: חברות — שיעורי מס חברות מועדפים (חוק לעידוד השקעות הון) ו-Pillar Two
    ("corporate.preferred_enterprise_rate", "51טז(2) — חברה מועדפת, מחוץ לאזור פיתוח א׳: 16%", "statute", "encouragement", "51טז",
     pct_ctx("באזור שאינו אזור פיתוח א׳ – {p}%")),
    ("corporate.preferred_enterprise_dev_zone_a", "51טז(1) — חברה מועדפת, אזור פיתוח א׳: 7.5%", "statute", "encouragement", "51טז",
     pct_ctx("(1) נמצא המפעל המועדף באזור פיתוח א׳ – {p}%")),
    ("corporate.preferred_tech_enterprise_rate", "51כה(1) — מפעל טכנולוגי מועדף: 12%", "statute", "encouragement", "51כה",
     pct_ctx("(1) על הכנסה טכנולוגית מועדפת חייבת של חברה מועדפת בעלת מפעל טכנולוגי מועדף, יוטל מס חברות בשיעור של {p}%")),
    ("corporate.special_preferred_tech_rate", "51כה(3) — מפעל טכנולוגי מועדף מיוחד: 6%", "statute", "encouragement", "51כה",
     pct_ctx("בעלת מפעל טכנולוגי מועדף מיוחד, יוטל מס חברות בשיעור של {p}%")),
    ("corporate.pillar_two_qdmtt", "מס משלים מקומי (QDMTT) 15% — הדין אינו בספרייה", "external",
     "", "מס משלים מקומי מוכר (Pillar Two) — הדין אינו בספרייה (🟡); לאמת מול רשומות / מאגר החקיקה הלאומי", None),
    # ── D12-F04: נאמנויות (75ג–75יח; 131(א)(5ב))
    ("trusts.close_relatives_distribution_rate", "75ח1(ד)(2) — נאמנות קרובים: חלוקה מהכנסות חו\"ל 30%", "statute", "ordinance", "75ח1",
     pct_ctx("תחויב במס בשיעור של {p}%")),
    ("trusts.close_relatives_election_rate", "75ח1(ד)(3) — נאמנות קרובים: בחירה למסות את ההכנסה המיועדת 25%", "statute", "ordinance", "75ח1",
     pct_ctx("ויחול עליה מס בשיעור של {p}%")),
    ("trusts.close_relatives_notice_days", "75ח1(ד)(1) — הודעה על נאמנות קרובים תוך 60 ימים", "statute", "ordinance", "75ח1",
     lambda v: [f"בתוך {int(v)} ימים מיום הקמתה"]),
    ("trusts.close_relatives_election_notice_days", "75ח1(ד)(3) — הודעת בחירה תוך 60 ימים מהקמה/הפיכה (המאוחר)", "statute", "ordinance", "75ח1",
     lambda v: [f"בתוך {int(v)} ימים מיום הקמת הנאמנות"]),
    ("trusts.creator_notice_days", "75טז1(א) — הודעת יוצר תוך 90 ימים מיצירה/הקניה", "statute", "ordinance", "75טז1",
     lambda v: [f"בתוך {int(v)} ימים מיום יצירת הנאמנות"]),
    ("trusts.trustee_testamentary_notice_days", "75טז2(א)(1) — הודעת נאמן על כינון נאמנות לפי צוואה תוך 90 ימים", "statute", "ordinance", "75טז2",
     lambda v: [f"בתוך {int(v)} ימים ממועד התקיימות"]),
    ("trusts.trustee_controllers_notice_days", "75טז2(ג)(1) — הודעת נאמן תושב ישראל על בעלי שליטה תוך 90 ימים", "statute", "ordinance", "75טז2",
     lambda v: [f"בתוך {int(v)} ימים ממועד יצירת הנאמנות"]),
    ("trusts.holding_company_notice_days", "75ג (הגדרת חברה להחזקת נכסי נאמנות)(2) — הודעה תוך 90 ימים מהתאגדות", "statute", "ordinance", "75ג",
     lambda v: [f"בתוך {int(v)} ימים מיום ההתאגדות"]),
    ("trusts.notice_deadline_day", "75טז1(ג)(1), 75טז2(א)(2)-(3) — מועד הודעה: 30 באפריל בשנת המס שלאחר", "statute", "ordinance", "75טז1",
     lambda v: [f"עד יום {v} בשנת המס"]),
    ("trusts.minor_child_age", "75ג (נאמנות הדירה)(3) — ילד היוצר שטרם מלאו לו 18", "statute", "ordinance", "75ג",
     lambda v: [f"טרם מלאו לו {int(v)} שנים"]),
    ("trusts.held_corporation_control_pct", "75ג (נאמנות הדירה)(4) — חבר-בני-אדם מוחזק: 10% או יותר מאמצעי השליטה", "statute", "ordinance", "75ג",
     pct_ctx("ש־{p}% או יותר מסוג כלשהו של אמצעי השליטה")),
    ("trusts.creator_notice_exemption_years", "75טז1(א1) — פטור עשר שנים מהודעה (עולה/תושב חוזר ותיק; בוטל למי שהפך לתושב מ-2026)", "statute", "ordinance", "75טז1",
     lambda v: ["במשך עשר שנים מהמועד שהיה לתושב ישראל"] if v == 10 else ["?"]),
    ("trusts.designated_distribution_months", "75ז(ז)(1) — חלוקה עד שישה חודשים מסוף שנת המס", "statute", "ordinance", "75ז",
     lambda v: ["לפני תום שישה חודשים מסוף שנת המס"] if v == 6 else ["?"]),
    ("trusts.beneficiary_report_age", "131(א)(5ב)(7) — נהנה תושב ישראל בן 25 ומעלה מדווח", "statute", "ordinance", "131",
     lambda v: [f"נהנה תושב ישראל שמלאו לו {int(v)} שנים"]),
    ("trusts.beneficiary_report_assets_threshold", "131(א)(5ב)(7) — שווי נכסי נאמנות לפחות 500,000 ₪ (נקוב, ללא הערת תיאום)", "statute", "ordinance", "131",
     lambda v: [f"פחות מ־{int(v):,} שקלים חדשים"]),
    # ── D14-F04: חברה נשלטת זרה (75ב) וחברת משלח יד זרה (75ב1) — ספים; אין הערות תיאום לפי שנה (2023–2027 אחיד)
    (_FE + "cfc_public_float_below", "75ב(א)(1)(א) — CFC: פחות מ-30% הונפקו לציבור/נרשמו", "statute", "ordinance", "75ב",
     lambda v: [f"פחות מ־{round(v * 100):g}% מהמניות"]),
    (_FE + "cfc_foreign_tax_max_rate", "75ב(א)(1)(ג) — CFC: מס זר על הכנסה פסיבית עד 15%", "statute", "ordinance", "75ב",
     lambda v: [f"אינו עולה על {round(v * 100):g}%"]),
    (_FE + "cfc_israeli_control_over", "75ב(א)(1)(ד) — CFC: למעלה מ-50% בידי תושבי ישראל", "statute", "ordinance", "75ב",
     lambda v: [f"למעלה מ־{round(v * 100):g}% באחד או יותר מאמצעי השליטה בו מוחזקים, במישרין או בעקיפין, בידי תושבי ישראל"]),
    (_FE + "cfc_israeli_control_with_relatives_over", "75ב(א)(1)(ד) — CFC: למעלה מ-40% (ויחד עם קרוב תושב חוץ מעל 50%)", "statute", "ordinance", "75ב",
     lambda v: [f"או שלמעלה מ־{round(v * 100):g}% באחד או יותר מאמצעי השליטה בו מוחזקים בידי תושבי ישראל"]),
    (_FE + "cfc_controlling_holder_min", "75ב(א)(3) — CFC: בעל שליטה = 10% לפחות", "statute", "ordinance", "75ב",
     lambda v: [f"ב־{round(v * 100):g}% לפחות באחד מאמצעי השליטה"]),
    (_FE + "cfc_dividend_foreign_tax_over", "75ב(א)(5)(א)(2) — דיבידנד שאינו פסיבי: מס זר מעל 15%", "statute", "ordinance", "75ב",
     lambda v: [f"מס זר בשיעור העולה על {round(v * 100):g}%"]),
    (_FE + "cfc_dividend_holding_listed_abroad_min", "75ב(א)(5)(א)(2) — החזקה 5% לפחות בחברה הנסחרת בחו\"ל", "statute", "ordinance", "75ב",
     lambda v: [f"{round(v * 100):g}% לפחות בחברה הנסחרת בבורסה מחוץ לישראל"]),
    (_FE + "cfc_dividend_holding_other_min", "75ב(א)(5)(א)(2) — החזקה 10% לפחות בחברה אחרת", "statute", "ordinance", "75ב",
     lambda v: [f"{round(v * 100):g}% לפחות בחברה אחרת"]),
    (_FE + "cfc_new_resident_years", "75ב(א)(15) — עולה/תושב חוזר ותיק: עד עשר שנים", "statute", "ordinance", "75ב",
     lambda v: ["וטרם חלפו עשר שנים מהמועד שהיה לתושב ישראל"] if v == 10 else ["?"]),
    (_FE + "fpc_israeli_individuals_min", "75ב1(א)(2) — FPC: 75% או יותר בידי יחידים תושבי ישראל", "statute", "ordinance", "75ב1",
     lambda v: [f"{round(v * 100):g}% או יותר באחד או יותר מאמצעי השליטה בו מוחזקים"]),
    (_FE + "fpc_controllers_hold_min", "75ב1(א)(3) — FPC: בעלי השליטה/קרוביהם מחזיקים 50% או יותר", "statute", "ordinance", "75ב1",
     lambda v: [f"ב־{round(v * 100):g}% או יותר באחד או יותר מאמצעי השליטה"]),
    (_FE + "fpc_controllers_entity_hold_min", "75ב1(א)(3) — FPC: עיסוק דרך חברה המוחזקת בשיעור 50% לפחות", "statute", "ordinance", "75ב1",
     lambda v: [f"בשיעור של {round(v * 100):g}% לפחות"]),
    (_FE + "fpc_deemed_dividend_rate_126a", "75ב1(ד)(1) — FPC: דיבידנד רעיוני בשיעור 126(א) (= מס חברות)", "derived", "ordinance", "75ב1",
     lambda v: (["ויחול עליו שיעור המס הקובע בסעיף 126(א)"]
                if abs(v - DATA["corporate"]["corporate_tax_rate"]) < 1e-9 else ["?"])),
    # ── D15-F04: זיכוי ממס זר (199-210) וזיכוי עקיף (126(ג)-(ה)) — מונחים נקובים בנוסח, אחידים 2023-2027
    ("foreign_tax_credit.carryforward_years", "205א(א) — העברת עודף זיכוי: חמש השנים הבאות", "statute", "ordinance", "205א",
     lambda v: ["בחמש השנים הבאות בזו אחר זו"] if v == 5 else ["?"]),
    ("foreign_tax_credit.indirect_min_holding", "126(ג) — 'החברה הנישומה': החזקה 25% לפחות באמצעי השליטה", "statute", "ordinance", "126",
     lambda v: [f"ב־{round(v * 100):g}% או יותר מאמצעי השליטה"]),
    ("foreign_tax_credit.indirect_second_tier_min_holding", "126(ג) — שכבה שנייה: החזקה ישירה 50% לפחות", "statute", "ordinance", "126",
     lambda v: [f"בשיעור של {round(v * 100):g}% לפחות"]),
    ("foreign_tax_credit.payment_window_months", "207ב — מס זר בר זיכוי בשנת ההכנסה אם שולם עד 24 חודשים מתום שנת המס", "statute", "ordinance", "207ב",
     lambda v: ["לא יאוחר מעשרים וארבעה חודשים מתום אותה שנת מס"] if v == 24 else ["?"]),
    ("foreign_tax_credit.amendment_window_years", "210 — תיקון זיכוי על אף ההתיישנות: שנתיים", "statute", "ordinance", "210",
     lambda v: ["לא יאוחר מתום שנתיים לאחר"] if v == 2 else ["?"]),
    ("foreign_tax_credit.cfl_credit_block_years_before", "207ד — חסימת זיכוי: שנתיים שקדמו לשנת קיזוז ההפסד", "statute", "ordinance", "207ד",
     lambda v: ["בשנתיים שקדמו לשנת המס שבה קוזז ההפסד"] if v == 2 else ["?"]),
    ("foreign_tax_credit.cfl_credit_block_years_after", "207ד — חסימת זיכוי: חמש השנים שלאחריה", "statute", "ordinance", "207ד",
     lambda v: ["ובחמש השנים שלאחריה"] if v == 5 else ["?"]),
    # ── D13-F04: תושבות / עולים / תושבים חוזרים — 35(א),(ד) נקודות זיכוי לעולה ותושב חוזר; 34+36+36א תושב; 9(ג1ג) מס רכישה (דירה יחידה — 4(ב) כוללת עולה/תושב חוזר ותיק שבתוך שנתיים)
    ('income_tax.credit_points.oleh_schedule_from_2022[0][1]', '35(א) — עולה 2022+ שלב א: נקודת זיכוי לחודש', 'statute', 'ordinance', '35', lambda v: ["1⁄12 נקודת זיכוי לכל חודש משנים־עשר החודשים הראשונים מעלייתו לישראל"] if abs(v - 1 / 12) < 1e-9 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_from_2022[0][0]', '35(א) — עולה 2022+ שלב א: מספר החודשים בשלב', 'statute', 'ordinance', '35', lambda v: ["1⁄12 נקודת זיכוי לכל חודש משנים־עשר החודשים הראשונים מעלייתו לישראל"] if v == 12 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_from_2022[1][1]', '35(א) — עולה 2022+ שלב ב: נקודת זיכוי לחודש', 'statute', 'ordinance', '35', lambda v: ["1⁄4 נקודת זיכוי לכל חודש משמונה־עשר החודשים שלאחריהם"] if abs(v - 1 / 4) < 1e-9 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_from_2022[1][0]', '35(א) — עולה 2022+ שלב ב: מספר החודשים בשלב', 'statute', 'ordinance', '35', lambda v: ["1⁄4 נקודת זיכוי לכל חודש משמונה־עשר החודשים שלאחריהם"] if v == 18 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_from_2022[2][1]', '35(א) — עולה 2022+ שלב ג: נקודת זיכוי לחודש', 'statute', 'ordinance', '35', lambda v: ["1⁄6 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if abs(v - 1 / 6) < 1e-9 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_from_2022[2][0]', '35(א) — עולה 2022+ שלב ג: מספר החודשים בשלב', 'statute', 'ordinance', '35', lambda v: ["1⁄6 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if v == 12 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_from_2022[3][1]', '35(א) — עולה 2022+ שלב ד: נקודת זיכוי לחודש', 'statute', 'ordinance', '35', lambda v: ["1⁄12 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if abs(v - 1 / 12) < 1e-9 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_from_2022[3][0]', '35(א) — עולה 2022+ שלב ד: מספר החודשים בשלב', 'statute', 'ordinance', '35', lambda v: ["1⁄12 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if v == 12 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_before_2022[0][1]', '35(א) — עולה לפני 2022 שלב א: נקודת זיכוי לחודש', 'statute', 'ordinance', '35', lambda v: ["1⁄4 נקודת זיכוי לכל חודש משמונה עשר החדשים הראשונים לעלייתו לישראל"] if abs(v - 1 / 4) < 1e-9 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_before_2022[0][0]', '35(א) — עולה לפני 2022 שלב א: מספר החודשים בשלב', 'statute', 'ordinance', '35', lambda v: ["1⁄4 נקודת זיכוי לכל חודש משמונה עשר החדשים הראשונים לעלייתו לישראל"] if v == 18 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_before_2022[1][1]', '35(א) — עולה לפני 2022 שלב ב: נקודת זיכוי לחודש', 'statute', 'ordinance', '35', lambda v: ["1⁄6 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if abs(v - 1 / 6) < 1e-9 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_before_2022[1][0]', '35(א) — עולה לפני 2022 שלב ב: מספר החודשים בשלב', 'statute', 'ordinance', '35', lambda v: ["1⁄6 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if v == 12 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_before_2022[2][1]', '35(א) — עולה לפני 2022 שלב ג: נקודת זיכוי לחודש', 'statute', 'ordinance', '35', lambda v: ["1⁄12 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if abs(v - 1 / 12) < 1e-9 else ["?"]),
    ('income_tax.credit_points.oleh_schedule_before_2022[2][0]', '35(א) — עולה לפני 2022 שלב ג: מספר החודשים בשלב', 'statute', 'ordinance', '35', lambda v: ["1⁄12 נקודת זיכוי לכל חודש משנים עשר החדשים שלאחריהם"] if v == 12 else ["?"]),
    ('income_tax.credit_points.returning_resident_window[0]', '35(ד) — תושב חוזר: תחילת החלון (16.5.2010)', 'statute', 'ordinance', '35', lambda v: ["(16 במאי 2010)"] if v == "2010-05-16" else ["?"]),
    ('income_tax.credit_points.returning_resident_window[1]', '35(ד) — תושב חוזר: סוף החלון (30.9.2012)', 'statute', 'ordinance', '35', lambda v: ["(30 בספטמבר 2012)"] if v == "2012-09-30" else ["?"]),
    ('income_tax.resident_credit_points.man', '34 + 36 — תושב (גבר): 2 + 1⁄4 = 2.25', 'derived', 'ordinance', '36', lambda v: ["1⁄4 נקודת זיכוי כזיכוי נסיעה"] if v == 2.25 else ["?"]),
    ('income_tax.resident_credit_points.woman', '34 + 36 + 36א — תושבת: 2 + 1⁄4 + 1⁄2 = 2.75', 'derived', 'ordinance', '36א', lambda v: ["1⁄2 נקודת זיכוי"] if v == 2.75 else ["?"]),
    # ── D13-F04: מס רכישה 9(ג1ג)(1),(3), 9(ג1ו), 9(ג2) — מדרגות, היסטוריה 2022–2024 (עמודות הלוח), הוראת שעה, הקפאה 2025–2027
    ('real_estate.purchase_tax_single_apartment[0].up_to', '9(ג1ג)(3)(א) — דירה יחידה: עד סכום 0% (נקוב 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"על חלק השווי שעד {int(v):,} שקלים חדשים ((נקוב לשנת 2025)) – לא ישולם מס"] if get("real_estate.purchase_tax_single_apartment[0].rate") == 0 else ["?"]),
    ('real_estate.purchase_tax_single_apartment[1].up_to', '9(ג1ג)(3)(ב) — דירה יחידה: תקרת מדרגה (נקוב 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_single_apartment[0].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_single_apartment[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_single_apartment[1].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_single_apartment[1].rate', '9(ג1ג)(3)(ב) — דירה יחידה: שיעור (נקוב 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_single_apartment[0].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_single_apartment[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_single_apartment[1].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_single_apartment[2].up_to', '9(ג1ג)(3)(ג) — דירה יחידה: תקרת מדרגה (נקוב 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_single_apartment[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_single_apartment[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_single_apartment[2].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_single_apartment[2].rate', '9(ג1ג)(3)(ג) — דירה יחידה: שיעור (נקוב 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_single_apartment[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_single_apartment[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_single_apartment[2].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_single_apartment[3].up_to', '9(ג1ג)(3)(ד) — דירה יחידה: תקרת מדרגה (נקוב 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_single_apartment[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_single_apartment[3].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_single_apartment[3].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_single_apartment[3].rate', '9(ג1ג)(3)(ד) — דירה יחידה: שיעור (נקוב 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_single_apartment[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_single_apartment[3].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_single_apartment[3].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_single_apartment[4].rate', '9(ג1ג)(3)(ה) — דירה יחידה: שיעור מדרגה עליונה', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_single_apartment[3].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(v * 100, 2):g}%"]),
    ('real_estate.purchase_tax_single_apartment_history.2022[0].up_to', '9(ג1ג)(3) לוח — 2022 — תקרת מדרגה 1 (עמודה סמוכה 2023)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2023[0].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2022[1].up_to', '9(ג1ג)(3) לוח — 2022 — תקרת מדרגה 2 (עמודה סמוכה 2023)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2023[1].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2022[2].up_to', '9(ג1ג)(3) לוח — 2022 — תקרת מדרגה 3 (עמודה סמוכה 2023)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2023[2].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2022[3].up_to', '9(ג1ג)(3) לוח — 2022 — תקרת מדרגה 4 (עמודה סמוכה 2023)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2023[3].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2023[0].up_to', '9(ג1ג)(3) לוח — 2023 — תקרת מדרגה 1 (עמודה סמוכה 2024)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2024[0].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2023[1].up_to', '9(ג1ג)(3) לוח — 2023 — תקרת מדרגה 2 (עמודה סמוכה 2024)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2024[1].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2023[2].up_to', '9(ג1ג)(3) לוח — 2023 — תקרת מדרגה 3 (עמודה סמוכה 2024)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2024[2].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2023[3].up_to', '9(ג1ג)(3) לוח — 2023 — תקרת מדרגה 4 (עמודה סמוכה 2024)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment_history.2024[3].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2024[0].up_to', '9(ג1ג)(3) לוח — 2024 — תקרת מדרגה 1 (עמודה סמוכה 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment[0].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2024[1].up_to', '9(ג1ג)(3) לוח — 2024 — תקרת מדרגה 2 (עמודה סמוכה 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment[1].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2024[2].up_to', '9(ג1ג)(3) לוח — 2024 — תקרת מדרגה 3 (עמודה סמוכה 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment[2].up_to')):,}"]),
    ('real_estate.purchase_tax_single_apartment_history.2024[3].up_to', '9(ג1ג)(3) לוח — 2024 — תקרת מדרגה 4 (עמודה סמוכה 2025–2027)', 'statute', 'realestate', '9',
     lambda v: [f"{int(v):,}{int(get('real_estate.purchase_tax_single_apartment[3].up_to')):,}"]),
    ('real_estate.purchase_tax_additional_apartment[0].rate', '9(ג1ו)(1)(א) — דירה נוספת (הוראת שעה): 8% עד התקרה', 'statute', 'realestate', '9',
     lambda v: [f"שעד {int(get('real_estate.purchase_tax_additional_apartment[0].up_to')):,} שקלים חדשים ((מתואם לשנת 2025)) – {round(v * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment[1].rate', '9(ג1ו)(1)(ב) — דירה נוספת (הוראת שעה): 10% מעל התקרה', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment[0].up_to')):,} שקלים חדשים ((מתואם לשנת 2025)) – {round(v * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_temp_until', '9(ג1ו)(1) — תוקף הוראת השעה (הארכה: ק"ת תשפ"ה 626)', 'statute', 'realestate', '9',
     lambda v: [f"הוראכה עד יום {v[8:]}.{v[5:7]}.{v[:4]}"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[0].rate', '9(ג1ג)(1)(א) — סקאלה קבועה: שיעור מדרגה 1', 'statute', 'realestate', '9',
     lambda v: [f"שעד {int(get('real_estate.purchase_tax_additional_apartment_permanent[0].up_to')):,} שקלים חדשים ((מתואם לשנת 2025)) – {round(v * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[1].up_to', '9(ג1ג)(1) — סקאלה קבועה: מדרגה 2 (תקרה)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment_permanent[0].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_additional_apartment_permanent[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_additional_apartment_permanent[1].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[1].rate', '9(ג1ג)(1) — סקאלה קבועה: מדרגה 2 (שיעור)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment_permanent[0].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_additional_apartment_permanent[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_additional_apartment_permanent[1].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[2].up_to', '9(ג1ג)(1) — סקאלה קבועה: מדרגה 3 (תקרה)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment_permanent[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_additional_apartment_permanent[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_additional_apartment_permanent[2].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[2].rate', '9(ג1ג)(1) — סקאלה קבועה: מדרגה 3 (שיעור)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment_permanent[1].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_additional_apartment_permanent[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_additional_apartment_permanent[2].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[3].up_to', '9(ג1ג)(1) — סקאלה קבועה: מדרגה 4 (תקרה)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment_permanent[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_additional_apartment_permanent[3].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_additional_apartment_permanent[3].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[3].rate', '9(ג1ג)(1) — סקאלה קבועה: מדרגה 4 (שיעור)', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment_permanent[2].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) ועד {int(get('real_estate.purchase_tax_additional_apartment_permanent[3].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(get('real_estate.purchase_tax_additional_apartment_permanent[3].rate') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_apartment_permanent[4].rate', '9(ג1ג)(1)(ה) — סקאלה קבועה: שיעור עליון', 'statute', 'realestate', '9',
     lambda v: [f"העולה על {int(get('real_estate.purchase_tax_additional_apartment_permanent[3].up_to')):,} שקלים חדשים ((נקוב לשנת 2025)) – {round(v * 100, 2):g}%"]),
    ('real_estate.purchase_tax_frozen_years.from', '9(ג2) — תחילת הקפאת התיאום (2025)', 'statute', 'realestate', '9',
     lambda v: [f"למעט בשנות המס {v} עד {get('real_estate.purchase_tax_frozen_years.to')}"]),
    ('real_estate.purchase_tax_frozen_years.to', '9(ג2) — סוף הקפאת התיאום (2027)', 'statute', 'realestate', '9',
     lambda v: [f"למעט בשנות המס {get('real_estate.purchase_tax_frozen_years.from')} עד {v}"]),
    # ── D23-F04: קנסות, ריבית והפרשי הצמדה, החזרי מס יתר — 159א, 160, 185, 187, 188, 190, 190א, 191ב, 191ג, 192א, 195ב-195ד, 195י
    ("penalties_interest_refunds.linkage_interest_rate_159a", "159א(א) — ריבית על הפרשי הצמדה וריבית: 4% לשנה", "statute", "ordinance", "159א",
     pct_ctx("בתוספת ריבית בשיעור של {p}% לשנה")),
    ("penalties_interest_refunds.refund_after_report_days_159a_b", "159א(ב) — החזר לפי דוח: 90 יום מהגשה", "statute", "ordinance", "159א",
     lambda v: [f"תוך {int(v)} יום מיום שהגיש את הדו״ח"]),
    ("penalties_interest_refunds.refund_after_report_date_159a_b", "159א(ב) — החזר לפי דוח: או 31 ביולי (המאוחר)", "statute", "ordinance", "159א",
     lambda v: ["או ביום 31 ביולי בשנת המס שלאחר שנת המס"] if v == "07-31" else ["?"]),
    ("penalties_interest_refunds.refund_hold_max_days_159a_b1", "159א(ב1) — עיכוב החזר עד 90 ימים", "statute", "ordinance", "159א",
     lambda v: [f"לתקופה שלא תעלה על {int(v)} ימים מיום שיוגשו"]),
    ("penalties_interest_refunds.refund_assessment_report_max_years_160a", "160(א) — דוח הוגש עד תום 6 שנים", "statute", "ordinance", "160",
     lambda v: ["לא יאוחר מתום שש שנים אחריה"] if v == 6 else ["?"]),
    ("penalties_interest_refunds.refund_after_assessment_years_160a", "160(א) — החזר תוך שנה מהשומה", "statute", "ordinance", "160",
     lambda v: ["תוך שנה מיום שנערכה השומה"] if v == 1 else ["?"]),
    ("penalties_interest_refunds.refund_after_tax_year_end_years_160a", "160(א) — או שנתיים מתום שנת המס (המאוחר)", "statute", "ordinance", "160",
     lambda v: ["או תוך שנתיים לאחר תום שנת המס שבה שולם המס"] if v == 2 else ["?"]),
    ("penalties_interest_refunds.judgment_underpayment_days_185_2", "185(2) — השלמת חוסר אחרי פסק דין: 15 יום", "statute", "ordinance", "185",
     lambda v: [f"תשולם היתרה תוך {int(v)} יום מיום מסירת ההחלטה"]),
    ("penalties_interest_refunds.withholding_interest_start_day_187c", "187(ג)(1) — הפרשים על ניכוי: מיום ה-14 לחודש שקדם", "statute", "ordinance", "187",
     lambda v: [f"המתחילה ביום ה־{int(v)} לחודש שקדם ליום שבו היה חייב להעביר"]),
    ("penalties_interest_refunds.advance_late_days_190a1", "190(א)(1)(א) — קנס פיגור במקדמה: יותר מ-7 ימים", "statute", "ordinance", "190",
     lambda v: ["פיגר אדם יותר משבעה ימים בתשלום מקדמה"] if v == 7 else ["?"]),
    ("penalties_interest_refunds.offset_withholding_multiplier_190a", "190א — קיזוז ניכוי שלא כדין: פי 3", "statute", "ordinance", "190א",
     lambda v: ["קנס בסכום של פי שלושה מסכום הניכוי"] if v == 3 else ["?"]),
    ("penalties_interest_refunds.no_books_addition_first_year_191b", "191ב(א) — אי-ניהול פנקסים: 10% מההכנסה החייבת", "statute", "ordinance", "191ב",
     lambda v: [f"ייווסף למס שהוא חייב בו לאותה שנה {round(v * 100):g}% מההכנסה החייבת"]),
    ("penalties_interest_refunds.no_books_addition_following_years_191b", "191ב(א) — שנים לאחר מכן: 20%", "statute", "ordinance", "191ב",
     lambda v: [f"ייווספו {round(v * 100):g}% מהכנסה כאמור"]),
    ("penalties_interest_refunds.no_books_advances_increase_if_10_191b_b", "191ב(ב) — הגדלת מקדמות 20% (תוספת 10%)", "statute", "ordinance", "191ב",
     lambda v: [f"ב־{round(v * 100):g}% אם התוספת למס היתה 10%"]),
    ("penalties_interest_refunds.no_books_advances_increase_if_20_191b_b", "191ב(ב) — הגדלת מקדמות 40% (תוספת 20%)", "statute", "ordinance", "191ב",
     lambda v: [f"וב־{round(v * 100):g}% אם התוספת למס היתה 20%"]),
    ("penalties_interest_refunds.deficit_fine_intentional_pct_191c", "191(ג) — כפל הקנס (2 × 15%) = 30% במזיד", "derived", "ordinance", "191",
     lambda v: ["יווסף לסכום המס שאותו נישום חייב בו, כפל הקנסות הנקובים בסעיף קטן (ב)"]
     if abs(v - 2 * DATA["self_employed"]["penalties"]["deficit_fine_pct_191b"]) < 1e-9 else ["?"]),
    ("penalties_interest_refunds.payment_days_192a", "192א — מועד תשלום ריבית/קנס: 30 יום מההודעה", "statute", "ordinance", "192א",
     lambda v: [f"תוך {'שלושים' if v == 30 else '?'} ימים מיום משלוח ההודעה על החיוב"]),
    ("penalties_interest_refunds.late_filing_unreported_action_monthly_base_2016_188a1", "188(א1) — אי-פירוט פעולה חייבת בדיווח (נקוב 2016)", "statute", "ordinance", "188",
     lambda v: [f"רשאי פקיד השומה להטיל עליו קנס של {int(v)} שקלים חדשים ((נכון לשנת 2016))"]),
    ("penalties_interest_refunds.late_filing_135_1_monthly_188g", "188(ז) — דוח לפי 135(1): 200 ₪ לחודש (ללא הערת 2016 בנוסח)", "statute", "ordinance", "188",
     lambda v: [f"יוטל עליו, בעד כל חודש של פיגור, קנס של {int(v)} שקלים חדשים; אולם"]),
    ("penalties_interest_refunds.late_filing_135_1_after_extension_monthly_base_2016_188g", "188(ז) — אחרי המועד המאוחר: 400 ₪ לחודש (נקוב 2016)", "statute", "ordinance", "188",
     lambda v: [f"יוטל עליו קנס של {int(v)} שקלים חדשים ((נכון לשנת 2016))"]),
    ("penalties_interest_refunds.sanction_payment_days_195c", "195ג — תשלום עיצום: 30 יום ממשלוח הודעת החיוב", "statute", "ordinance", "195ג",
     lambda v: [f"בתוך {int(v)} ימים מיום משלוח הודעת החיוב"]),
    ("penalties_interest_refunds.statement_of_claims_days_195d", "195ד(א) — כתב טענות: 30 יום", "statute", "ordinance", "195ד",
     lambda v: [f"בתוך {int(v)} ימים מיום משלוח ההודעה כאמור"]),
    *[(f"penalties_interest_refunds.{k}.{y}", f"{sec} — {lbl} — {y}", "statute", "ordinance", sk, sanction_chain(k, y))
      for k, sec, lbl, sk in _SANCTIONS for y in (2023, 2024, 2025, 2026)],
    *[(f"penalties_interest_refunds.{k}.{_sanction_base_year(k)}", f"{sec} — {lbl} — סכום נקוב", "statute", "ordinance", sk, sanction_base(k))
      for k, sec, lbl, sk in _SANCTIONS],
    # ── D16-F04: ניכוי במקור — שירותים/נכסים, תושב חוץ, דיבידנד לתושב חוץ, קנס 191א, תקרת פטור הימורים (הערת תיאום ב-164)
    ("withholding_at_source.services_or_assets_regs_2a", "ניכוי משירותים/נכסים — שיעור רגיל (תקנה 2(א))", "statute", "services_wht_regs", "2",
     pct_ctx("ינכה מתשלומים אלה מס בשיעור של {p}%.")),
    ("withholding_at_source.services_or_assets_regs_2b_no_books_or_approval", "ניכוי משירותים/נכסים — מקבל ללא פנקסים/אישור (תקנה 2(ב))", "statute", "services_wht_regs", "2",
     pct_ctx("ינוכה מס בשיעור של {p}%.")),
    ("withholding_at_source.foreign_resident_individual_170a", "170(א) — ניכוי מיחיד תושב חוץ: 25 אגורות לכל לירה", "derived", "ordinance", "170",
     lambda v: ["מס של 25 אגורות לכל לירה אם מקבל התשלום הוא יחיד"] if v == 0.25 else ["?"]),
    ("withholding_at_source.foreign_resident_dividend_significant_regs_2b1", "ניכוי מדיבידנד לתושב חוץ — בעל מניות מהותי (תקנה 2(ב)(1))", "statute", "interest_dividend_wht_regs", "2",
     lambda v: [f"שולם הדיבדנד לתושב חוץ שהיה בעל מניות מהותי באותו חבר־בני־אדם במועד קבלת הדיבידנד או במועד כלשהו בשנים עשר החודשים שקדמו לתשלום – {round(v * 100, 2):g}%"]),
    ("withholding_at_source.foreign_resident_dividend_regular_regs_2b2", "ניכוי מדיבידנד לתושב חוץ — אחר (תקנה 2(ב)(2))", "statute", "interest_dividend_wht_regs", "2",
     pct_ctx("שולם הדיבידנד לתושב חוץ שאינו כמפורט בפסקה (1) – {p}%")),
    ("withholding_at_source.non_withholding_fine_191a", "191א — קנס על אי-ניכוי 15%", "statute", "ordinance", "191א",
     pct_ctx("יהיה חייב בקנס בשיעור של {p}% מן הסכומים שלא ניכה")),
    ("withholding_at_source.gambling_exempt_ceiling_base_2019", "164 (הערת עורך) — תקרת פטור הימורים, נקוב 2019", "statute", "ordinance", "164",
     lambda v: [f"עד תקרת פטור של {int(v):,} שקלים חדשים (נקוב לשנת 2019"]),
    ("withholding_at_source.gambling_exempt_ceiling_by_year.2023", "164 (הערת עורך) — תקרת פטור הימורים 2023", "statute", "ordinance", "164", by_year(2023)),
    *[(f"withholding_at_source.gambling_exempt_ceiling_by_year.{y}", f"164 (הערת עורך) — תקרת פטור הימורים {y}", "statute", "ordinance", "164", by_year(y))
      for y in (2024, 2025, 2026, 2027)],
    # ── D19-F04: מיסוי מקרקעין — שבח, רכישה, לינארי (נוסח 9, 47, 48א, 49א; תקנות מס רכישה 2, 12; התוספת השלישית לחוק התכנון והבנייה)
    ('real_estate.purchase_tax_non_residential', 'תקנה 2(1) — מקרקעין שאינם דירת מגורים: שיעור', 'statute', 'purchase_tax_regs', '2',
     lambda v: [f"למעט בנין או חלק ממנו שהוא דירת מגורים – {round(v * 100, 2):g}%"]),
    ('real_estate.purchase_tax_additional_temp_from', '9(ג1ו)(1) — תחילת הוראת השעה (28.11.2021)', 'statute', 'realestate', '9',
     lambda v: [f"((ביום {v[8:]}.{v[5:7]}.{v[:4]}))"]),
    ('real_estate.shevach_single_apartment_exemption_ceiling', '49א(א1) — הקפאת התיאום 2025–2027', 'statute', 'realestate', '49א',
     lambda v: ["למעט בשנות המס 2025 עד 2027"]),
    ('real_estate.linear_exempt_cutoff', '47 — "יום המעבר" (1.1.2014)', 'statute', 'realestate', '47',
     lambda v: [f"”יום המעבר“ – כ״ט בטבת התשע״ד ({int(v[8:])} בינואר {v[:4]})"]),
    ('real_estate.shevach_rates_individual.from_2012_01_01', '48א(ב)(1) — יחיד: עד 25%', 'statute', 'realestate', '48א',
     lambda v: [f"בשיעור של עד {round(v * 100, 2):g}%"]),
    ('real_estate.shevach_rates_individual.2001_11_07_to_2011_12_31', '48א(ב1)(1)(ב) — 7.11.2001 עד מועד השינוי: עד 20%', 'statute', 'realestate', '48א',
     lambda v: [f"בשיעור כאמור בסעיף 121 לפקודה עד {round(v * 100, 2):g}%"]),
    ('real_estate.shevach_rates_individual.significant_shareholder_in_association_from_2012', '48א(ב)(1א) — בעל מניות מהותי באיגוד: עד 30%', 'statute', 'realestate', '48א',
     lambda v: [f"בשיעור של עד {round(v * 100, 2):g}%, בפעולה באיגוד מקרקעין"]),
    ('real_estate.betterment_levy_rate', 'התוספת השלישית 3 — שיעור היטל ההשבחה: מחצית ההשבחה', 'statute', 'planning_law', '3#4',
     lambda v: ["שיעור ההיטל הוא מחצית ההשבחה"] if v == 0.5 else ["?"]),
    ('real_estate.rent_residential_exemption_ceiling_by_year.2022', 'פטור שכירות 2(א) — 2022', 'statute', 'rent_exemption', '2',
     lambda v: [f"בשנת 2022, {int(v):,} ש״ח"]),
    ('real_estate.rent_residential_exemption_ceiling_by_year.2023', 'פטור שכירות 2(א) — 2023', 'statute', 'rent_exemption', '2',
     lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ('real_estate.rent_residential_exemption_ceiling_by_year.2024', 'פטור שכירות 2(א) — 2024 (טווח 2024–2027)', 'statute', 'rent_exemption', '2', by_year(2024)),
    ('real_estate.rent_residential_exemption_ceiling_by_year.2025', 'פטור שכירות 2(א) — 2025 (טווח 2024–2027)', 'statute', 'rent_exemption', '2', by_year(2025)),
    ('real_estate.rent_residential_exemption_ceiling_by_year.2026', 'פטור שכירות 2(א) — 2026 (טווח 2024–2027)', 'statute', 'rent_exemption', '2', by_year(2026)),
    ('real_estate.rent_residential_exemption_ceiling_by_year.2027', 'פטור שכירות 2(א) — 2027 (טווח 2024–2027)', 'statute', 'rent_exemption', '2', by_year(2027)),
    ('real_estate.purchase_tax_oleh_business.threshold_by_year.2022', 'תקנה 12(ב) — עולה, בית עסק: סכום 2022', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשנת 2022, {int(v):,} ש״ח"]),
    ('real_estate.purchase_tax_oleh_business.threshold_by_year.2023', 'תקנה 12(ב) — עולה, בית עסק: סכום 2023', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשנת 2023, {int(v):,} ש״ח"]),
    ('real_estate.purchase_tax_oleh_business.threshold_by_year.2024', 'תקנה 12(ב) — עולה, בית עסק: סכום 2024 (טווח 2024 עד 2027)', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשנים 2024 עד 2027, {int(v):,} ש״ח"]),
    ('real_estate.purchase_tax_oleh_business.threshold_by_year.2025', 'תקנה 12(ב) — עולה, בית עסק: סכום 2025 (טווח 2024 עד 2027)', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשנים 2024 עד 2027, {int(v):,} ש״ח"]),
    ('real_estate.purchase_tax_oleh_business.threshold_by_year.2026', 'תקנה 12(ב) — עולה, בית עסק: סכום 2026 (טווח 2024 עד 2027)', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשנים 2024 עד 2027, {int(v):,} ש״ח"]),
    ('real_estate.purchase_tax_oleh_business.threshold_by_year.2027', 'תקנה 12(ב) — עולה, בית עסק: סכום 2027 (טווח 2024 עד 2027)', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשנים 2024 עד 2027, {int(v):,} ש״ח"]),
    ('real_estate.purchase_tax_oleh_business.rate_up_to_threshold', 'תקנה 12(ב) — עולה, בית עסק: שיעור עד הסכום', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשיעור של {round(v * 100, 2):g}% ועל חלק השווי העולה על סכום כאמור בשיעור של {round(get('real_estate.purchase_tax_oleh_business.rate_above_threshold') * 100, 2):g}%"]),
    ('real_estate.purchase_tax_oleh_business.rate_above_threshold', 'תקנה 12(ב) — עולה, בית עסק: שיעור מעל הסכום', 'statute', 'purchase_tax_regs', '12',
     lambda v: [f"בשיעור של {round(get('real_estate.purchase_tax_oleh_business.rate_up_to_threshold') * 100, 2):g}% ועל חלק השווי העולה על סכום כאמור בשיעור של {round(v * 100, 2):g}%"]),
    # --- D20-F04: פטורי פרק חמישי 1 (49ב, 49ה, 49ו, 49ז) ---
    ('real_estate.exemptions_49.one_time_49e_joint_value_ceiling', '49ה(א)(3) — תקרת שווי משותף (מתואם 2025, קפוא 2025–2027)', 'statute', 'realestate', '49ה',
     lambda v: [f"לא עלה על {int(v):,} שקלים חדשים ((מתואם לשנת 2025))"]),
    ('real_estate.exemptions_49.one_time_49e_partial_joint_value_ceiling', '49ה(א1) — תקרת פטור חלקי (מתואם 2025)', 'statute', 'realestate', '49ה',
     lambda v: [f"לא עלה על {int(v):,} שקלים חדשים ((מתואם לשנת 2025))"]),
    ('real_estate.exemptions_49.one_time_49e_joint_value_ceiling', '49ה(א1) — ההפרש מחושב מול 2,252,000 (אותה תקרה כמו (א)(3))', 'statute', 'realestate', '49ה',
     lambda v: [f"להפרש שבין {int(v):,} שקלים חדשים ((מתואם לשנת 2025))"]),
    ('real_estate.exemptions_49.one_time_49e_months_to_sell_additional', '49ה(א)(2) — מכירת הדירה הנוספת בתוך 12 חודשים', 'statute', 'realestate', '49ה',
     lambda v: [f"בתוך {int(v)} חודשים מיום מכירת הדירה הראשונה"]),
    ('real_estate.exemptions_49.one_time_49e_replacement_share_min', '49ה(א)(4) — דירה חלופית: שלושה רבעים לפחות', 'statute', 'realestate', '49ה',
     lambda v: ["בסכום השווה לשלושה רבעים לפחות משווי הדירות"] if v == 0.75 else ["?"]),
    ('real_estate.exemptions_49.building_rights_49z_value_ceiling', '49ז(א)(2) — תקרת פטור נוסף בשל זכויות בנייה (מתואם 2025)', 'statute', 'realestate', '49ז',
     lambda v: [f"נמוך מ־{int(v):,} שקלים חדשים ((מתואם לשנת 2025))"]),
    ('real_estate.exemptions_49.building_rights_49z_min_total_exemption_pre_1997', '49ז(א)(3) — פטור כולל מזערי לדירה שנרכשה לפני 1.4.1997 (מתואם 2025)', 'statute', 'realestate', '49ז',
     lambda v: [f"לא יפחת מ־{int(v):,} שקלים חדשים ((מתואם לשנת 2025))"]),
    ('real_estate.exemptions_49.single_apartment_49b2_ownership_months', '49ב(2) — בעלות 18 חודשים לפחות', 'statute', 'realestate', '49ב',
     lambda v: [f"במשך {int(v)} חודשים לפחות מיום שהיתה לדירת מגורים"]),
    ('real_estate.exemptions_49.single_apartment_49b2_cooling_months', '49ב(2) — לא מכר דירה בפטור ב-18 החודשים שקדמו', 'statute', 'realestate', '49ב',
     lambda v: [f"במשך שמונה עשר החודשים שקדמו"] if v == 18 else ["?"]),
    ('real_estate.exemptions_49.gift_49v_years_not_resident', '49ו(א)(1) — מתנה: 4 שנים (לא שימשה למגורים)', 'statute', 'realestate', '49ו',
     lambda v: ["עד שיחלפו ארבע שנים מיום שנעשה בעלה"] if v == 4 else ["?"]),
    ('real_estate.exemptions_49.gift_49v_years_resident', '49ו(א)(2) — מתנה: 3 שנים (שימשה למגורים)', 'statute', 'realestate', '49ו',
     lambda v: ["שלוש שנים"] if v == 3 else ["?"]),
    ('real_estate.exemptions_49.gift_49v_min_share_of_price', '49ו(ג)(1) — קבלת 50% ממחיר הדירה = מתנה', 'statute', 'realestate', '49ו',
     lambda v: [f"קבלת {round(v * 100):g}% לפחות ממחיר הדירה במתנה"]),
    # ── D24-F04: עידוד השקעות (51טז/51כא/51כה/51יח/51כו) וחוק המלאכים — ערכים שנוספו ל-tax_data.json
    ("corporate.preferred_tech_enterprise_dev_zone_a", "51כה(2) — מפעל טכנולוגי מועדף באזור פיתוח א׳: 7.5%", "statute", "encouragement", "51כה",
     pct_ctx("הנמצא באזור פיתוח א׳, יוטל מס חברות בשיעור של {p}%")),
    ("corporate.special_preferred_enterprise_dev_zone_a", "51כא(א)(1) — מפעל מועדף מיוחד, אזור פיתוח א׳: 5%", "statute", "encouragement", "51כא",
     pct_ctx("נמצא המפעל המועדף המיוחד באזור פיתוח א׳ – {p}%")),
    ("corporate.special_preferred_enterprise_rate", "51כא(א)(2) — מפעל מועדף מיוחד, מחוץ לאזור פיתוח א׳: 8%", "statute", "encouragement", "51כא",
     pct_ctx("נמצא המפעל המועדף המיוחד באזור שאינו אזור פיתוח א׳ – {p}%")),
    ("corporate.special_preferred_min_preferred_income", "51כא(ג)(1) — הכנסה מועדפת של המפעל המועדף המיוחד: מיליארד ₪ לפחות", "statute", "encouragement", "51כא",
     lambda v: ["היה 1 מיליארד שקלים חדשים או יותר"] if v == 1_000_000_000 else ["?"]),
    ("corporate.special_preferred_min_company_revenue", "51כא(ג)(2) — סך הכנסות החברה המועדפת: 10 מיליארד ₪ לפחות", "statute", "encouragement", "51כא",
     lambda v: ["היה 10 מיליארד שקלים חדשים או יותר"] if v == 10_000_000_000 else ["?"]),
    ("corporate.preferred_dividend_rate_51yh", "51יח — דיבידנד שמקורו בהכנסה מועדפת (בניכוי המס): 20%", "statute", "encouragement", "51יח",
     pct_ctx("יחול שיעור מס של {p}%")),
    ("corporate.tech_dividend_rate_51kv", "51כו(1) — דיבידנד ממפעל טכנולוגי: 20%", "statute", "encouragement", "51כו",
     pct_ctx("המחולקים כדיבידנד, יוטל מס בשיעור של {p}%")),
    ("corporate.tech_dividend_foreign_corp_rate_51kv", "51כו(2) — דיבידנד לחבר בני אדם תושב חוץ (90%+): 4%", "statute", "encouragement", "51כו",
     pct_ctx("כדיבידנד לחבר בני אדם שהוא תושב חוץ, יוטל מס בשיעור של {p}%")),
    ("corporate.tech_dividend_foreign_corp_min_holding_51kv", "51כו(2)(א) — החזקה ישירה 90% או יותר", "statute", "encouragement", "51כו",
     lambda v: [f"{round(v * 100):g}% או יותר מהמניות בחברה מוחזקים במישרין"]),
    ("angels_law.temporary_period_start", "חוק המלאכים 1(א) — תחילת תקופת הוראת השעה (31.7.2023)", "statute", "angels_law", "1",
     lambda v: [f"((ביום {int(v[8:])}.{int(v[5:7])}.{v[:4]}))"]),
    ("angels_law.temporary_period_end", "חוק המלאכים 1(א) — סוף תקופת הוראת השעה (31.12.2026)", "statute", "angels_law", "1",
     lambda v: [f"({int(v[8:])} בדצמבר {v[:4]})"] if v[5:7] == "12" else ["?"]),
    ("angels_law.s2_max_investment_per_rd_company", "חוק המלאכים 2(ג) — ”סכום ההשקעה המרבי“: 4 מיליון ₪", "statute", "angels_law", "2",
     lambda v: [f"סכום שאינו עולה על {int(v) // 1_000_000} מיליון שקלים חדשים"]),
    ("angels_law.s2_holding_years_from_investment", "חוק המלאכים 2(א) — תקופת ההטבה: עד תום שלוש שנים ממועד ההשקעה", "statute", "angels_law", "2",
     lambda v: ["עד תום שלוש שנים מהמועד האמור"] if v == 3 else ["?"]),
    ("angels_law.s3_max_investment_per_rd_company", "חוק המלאכים 3(ג)(2) — תקרת השקעה מוטבת לחברה: 5.5 מיליון ₪", "statute", "angels_law", "3",
     lambda v: [f"{v / 1_000_000:g} מיליון שקלים חדשים, בהפחתת השקעות אחרות"]),
    ("angels_law.s3_window_months_after_signing", "חוק המלאכים 3(ב) — השקעה בתוך 12 חודשים אחרי יום החתימה", "statute", "angels_law", "3",
     lambda v: ["בתוך תקופה של שנים עשר חודשים לאחר יום החתימה"] if v == 12 else ["?"]),
    ("angels_law.s3_window_months_before_signing", "חוק המלאכים 3(ב) — או ארבעה חודשים לפניו", "statute", "angels_law", "3",
     lambda v: ["או של ארבעה חודשים לפניו"] if v == 4 else ["?"]),
    ("angels_law.s3_min_holding_months", "חוק המלאכים 3(ב) — החזקה במניות המוקצות: 6 חודשים לפחות", "statute", "angels_law", "3",
     lambda v: ["לתקופה שלא תפחת משישה חודשים ממועד ההשקעה"] if v == 6 else ["?"]),
    ("angels_law.rd_company_max_cumulative_tech_income", "חוק המלאכים 1(א) ”חברת מו״פ“ (3) — הכנסות טכנולוגיות מצטברות: עד 4.5 מיליון ₪", "statute", "angels_law", "1",
     lambda v: [f"לא עלה על {v / 1_000_000:g} מיליון שקלים חדשים, והיקף ההכנסות הכולל"]),
    ("angels_law.rd_company_max_cumulative_total_income", "חוק המלאכים 1(א) ”חברת מו״פ“ (3) — סך הכנסות מצטבר: עד 12 מיליון ₪", "statute", "angels_law", "1",
     lambda v: [f"באותה תקופה לא עלה על {int(v) // 1_000_000} מיליון שקלים חדשים"]),
    ("angels_law.rd_company_max_investments_and_loans", "חוק המלאכים 1(א) ”חברת מו״פ“ (4) — השקעות והלוואות: עד 12 מיליון ₪", "statute", "angels_law", "1",
     lambda v: [f"אינו עולה על {int(v) // 1_000_000} מיליון שקלים חדשים;"]),
    ("angels_law.rd_company_min_rd_expense_share", "חוק המלאכים 1(א) ”חברת מו״פ“ (5) — הוצאות מו״פ: 7% לפחות מההכנסות (ממוצע 3 שנים)", "statute", "angels_law", "1",
     pct_ctx("היו בשיעור של {p}% לפחות בממוצע לשנה")),
    ("angels_law.rd_company_min_ip_expense_share", "חוק המלאכים 1(א) ”חברת מו״פ“ (6) — 70% לפחות מההוצאות לפיתוח נכס לא מוחשי מוטב", "statute", "angels_law", "1",
     pct_ctx("{p}% לפחות מהוצאות החברה")),
    ("angels_law.s5_foreign_target_min_purchase_usd", "חוק המלאכים 5 — חברת חוץ מזכה: סכום רכישה נקי 20 מיליון דולר לפחות", "statute", "angels_law", "5",
     lambda v: [f"היה {int(v) // 1_000_000} מיליון דולר של ארצות הברית"]),
    ("angels_law.s5_israeli_acquirer_min_paid_pct_certain", "חוק המלאכים 5(ג)(2)(א) — תשלום בפועל 25% מסכום הרכישה הוודאי", "statute", "angels_law", "5",
     pct_ctx("שילמה בפועל {p}% מסכום הרכישה הוודאי")),
    ("angels_law.s5_israeli_acquirer_min_paid_pct_net", "חוק המלאכים 5(ג)(2)(א) — או 10% מסכום הרכישה הנקי (הנמוך)", "statute", "angels_law", "5",
     pct_ctx("או {p}% מסכום הרכישה הנקי")),
    ("angels_law.s6_min_loan_usd", "חוק המלאכים 6(ב)(3) — הלוואה במזומן 10 מיליון דולר לפחות", "statute", "angels_law", "6",
     lambda v: [f"הוא {int(v) // 1_000_000} מיליון דולר ארה״ב או יותר"]),
    ("angels_law.s6_min_tech_income_prior_year", "חוק המלאכים 6(ב)(2) — הכנסה טכנולוגית בשנה שקדמה להלוואה: מעל 30 מיליון ₪", "statute", "angels_law", "6",
     lambda v: [f"עלתה על {int(v) // 1_000_000} מיליון שקלים חדשים"]),
    # --- D25-F04: משפחה ועושר — מתנות, בני זוג וקרובים (מס רכישה על מתנה, 49א(א1), 49ו, נקודת זיכוי 37) ---
    ('real_estate.gift_purchase_tax', 'תקנה 20 (מס רכישה) — מכירה ללא תמורה מיחיד לקרובו: שליש ממס הרכישה הרגיל', 'statute', 'purchase_tax_regs', '20',
     lambda v: ["במכירת זכות במקרקעין ללא תמורה מיחיד לקרובו, יהיה מס הרכישה שליש ממס הרכישה הרגיל"]),
    ('real_estate.gift_purchase_tax', 'תקנה 21 (מס רכישה) — דירת מגורים ללא תמורה לבן זוג המתגורר עמו: פטור', 'statute', 'purchase_tax_regs', '21',
     lambda v: ["ללא תמורה לבן־זוג המתגורר יחד אתו בדירה, פטורה ממס רכישה"]),
    ('real_estate.gift_purchase_tax', 'תקנה 1 (מס רכישה) — "קרוב": הורה, צאצא, בן זוגו של צאצא, אח ואחות (הורי הורה אינם ברשימה)', 'statute', 'purchase_tax_regs', '1',
     lambda v: ["”קרוב“ – בן זוג, לרבות מי שהיה בן זוג במשך ששה חדשים שקדמו למכירת זכות במקרקעין, הורה, צאצא, בן־זוגו של צאצא, אח ואחות;"]),
    ('real_estate.shevach_single_apartment_exemption_ceiling', '49א(א1) — תקרת פטור דירה יחידה בהקשר ההערה (מתואם 2025)', 'statute', 'realestate', '49א',
     lambda v: [f"עלה סכום שווי המכירה על {int(v):,} שקלים חדשים ((מתואם לשנת 2025))"]),
    ('real_estate.exemptions_49.gift_49v_years_resident', '49ו(א)(2) — מתנה ששימשה למגורים: שלוש שנים מיום תחילת המגורים כבעלים', 'statute', 'realestate', '49ו',
     lambda v: ["מיום שהחל לגור בה דרך קבע בהיותו בעלה – שלוש שנים"] if v == 3 else ["?"]),
    ('income_tax.credit_points.spouse_support_37', '37 — נקודת זיכוי אחת ליחיד מוטב שכלכלת בן זוגו עליו', 'statute', 'ordinance', '37',
     lambda v: ["תובא בחשבון נקודת זיכוי אחת"] if v == 1.0 else ["?"]),
    ('income_tax.credit_points.spouse_support_37_separate', '66(ג)(2) — חישוב נפרד: 1⁄2 נקודת זיכוי לפי 37', 'statute', 'ordinance', '66',
     lambda v: ["לענין זכאות לפי סעיף 37 של יחיד מוטב, כהגדרתו באותו סעיף, תובא בחשבון 1\u20442 נקודת זיכוי בלבד"] if v == 0.5 else ["?"]),
]


def run() -> dict:
    rows = []
    for path, label, kind, key, section, fmt in CHECKS:
        v = get(path)
        rec = {"path": path, "label": label, "value": v, "kind": kind, "law": key, "section": section}
        if kind == "official":
            tbl = official_table(key)
            if tbl is None:
                rec.update(found=None, status="🟡 הלוח הרשמי לא נשלף (הרץ official_tables.py)")
            else:
                def _dig(path):
                    o = tbl["data"]
                    for part in path.split("."):
                        o = o.get(part) if isinstance(o, dict) else None
                    return o
                # "a-b" = הפרש בין שני ערכי לוח (למשל סה"כ שכיר פחות בריאות = ב"ל)
                if "-" in section:
                    a, b = (_dig(x) for x in section.split("-", 1))
                    ov = None if a is None or b is None else round(float(a) - float(b), 6)
                else:
                    ov = _dig(section)
                ok = ov is not None and abs(float(ov) - float(v)) < 1e-6
                rec.update(found=ok, official_value=ov, fetched_at=tbl["fetched_at"], source_url=tbl["url"],
                           section_display="לוח רשמי — ביטוח לאומי",
                           status=(f"✅ תואם ללוח הרשמי של ביטוח לאומי (נשלף {tbl['fetched_at'][:10]})" if ok
                                   else f"🔴 בלוח הרשמי: {ov} — לעדכן את tax_data.json"))
        elif kind == "external":
            rec.update(found=None, status="🟡 מקור רשמי מחוץ לספרייה — לאמת ידנית")
        else:
            secs = law(key)
            text = "\n".join(t["text"] for k, t in secs.items() if k == section or k.startswith(section + "("))
            needles = fmt(v)
            hit = next((n for n in needles if n in text), None)
            shown = "טבלת השיעורים שבחוק (לוח)" if section.startswith("?#") else f"סעיף {section}"
            rec["section_display"] = shown
            rec.update(found=bool(hit), needle=hit or needles[0],
                       status=(f"✅ מופיע ב{shown}" + (" (רכיב הנוסחה)" if kind == "derived" else "")) if hit
                       else f"🔴 לא נמצא ב{shown} — ייתכן שהחוק תוקן; לעדכן את tax_data.json")
        rows.append(rec)
    status = {}
    sp = ROOT / "sources" / "official_status.json"
    if sp.exists():
        st = json.loads(sp.read_text())
        status = {k: {"checked_at": st.get("checked_at"), "status": r.get("status"),
                      "official_latest_publication": r.get("official_latest_publication")}
                  for k, r in st["laws"].items()}
    return {"checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tax_year": DATA["_meta"]["tax_year"], "params": rows, "laws_official_status": status}


def report(r: dict) -> str:
    ok = sum(1 for p in r["params"] if p["found"])
    bad = [p for p in r["params"] if p["found"] is False]
    ext = [p for p in r["params"] if p["found"] is None]
    lines = [f"# מקור לכל פרמטר — שנת המס {r['tax_year']}", "",
             f"נבדק {r['checked_at']}: {ok} ערכים נמצאו בנוסח הסעיף, {len(bad)} לא נמצאו, {len(ext)} ממקור רשמי מחוץ לספרייה.", "",
             "| פרמטר | ערך | מקור | מצב |", "|---|---|---|---|"]
    for p in r["params"]:
        src = ("ביטוח לאומי — לוח רשמי" if p["kind"] == "official" else f"{p['law']} {p['section']}") if p["law"] else p["section"]
        lines.append(f"| {p['label']} | {p['value']} | {src} | {p['status']} |")
    return "\n".join(lines)


def main() -> None:
    r = run()
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(report(r))
    sys.exit(1 if any(p["found"] is False for p in r["params"]) else 0)


if __name__ == "__main__":
    main()
