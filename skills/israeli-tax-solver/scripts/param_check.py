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


_PR = "income_tax.passive_income_rates."
_SW = "capital_markets.securities_withholding."
_IR = "capital_markets.interest_relief_by_year."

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
    ("corporate.corporate_tax_rate", "מס חברות", "statute", "ordinance", "126", pct),
    ("corporate.retained_profits_tax.rate", "תוספת רווחים כלואים", "statute", "ordinance", "81ב", pct),
    ("corporate.retained_profits_tax.base_threshold", "רצפת 750 אלף", "statute", "ordinance", "81ג", lambda v: ["750 אלף", f"{int(v):,}"]),
    ("retirement.qualifying_pension_ceiling_monthly", "תקרת קצבה מזכה", "statute", "ordinance", "9א", amount),
    ("pension.employee_insured_salary_cap_monthly", "הכנסה מזכה (47) — חודשי", "derived", "ordinance", "47",
     lambda v: [f"{int(v * 12):,}"]),
    ("pension.self_employed_qualifying_income_cap_annual", "תקרת הכנסה לעמית עצמאי", "derived", "ordinance", "47",
     lambda v: [f"{int(v / 2):,}"]),
    ("national_insurance.reduced_threshold_monthly", "סף השיעור המופחת", "statute", "ni", "334", amount),
    ("national_insurance.self_employed.full.ni", "עצמאי — שיעור מלא", "statute", "ni", "?#8", pct),
    ("national_insurance.self_employed.reduced.ni", "עצמאי — שיעור מופחת", "statute", "ni", "?#8", pct),
    ("national_insurance.employee.reduced.ni", "שכיר — שיעור מופחת", "statute", "ni", "?#8", pct),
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
    ("procedures.vat_objection_days", "השגה מע\"מ — ימים", "statute", "vat", "82", lambda v: ["שלושים יום"] if v == 30 else ["?"]),
    ("procedures.vat_assessment_limitation_years", "התיישנות שומת מע\"מ — שנים", "statute", "vat", "77", lambda v: ["חמש שנים"] if v == 5 else ["?"]),
    ("procedures.vat_appeal_days", "ערעור מע\"מ — ימים", "statute", "vat_appeal_regs", "2", lambda v: ["שישים ימים"] if v == 60 else ["?"]),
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
    # מס יסף — סכום הסף בהקשר השנה (השלמה ל-D01: הערכים הקיימים נבדקים רק כמחרוזת חשופה)
    ("income_tax.history.2023.surtax_threshold", "121ב(א) — סף 2023 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2023)),
    ("income_tax.history.2024.surtax_threshold", "121ב(א) — סף 2024 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2024)),
    ("income_tax.history.2025.surtax_threshold", "121ב(א) — סף 2025 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2025)),
    ("income_tax.surtax.threshold_annual", "121ב(א) — סף 2026 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2026)),
    ("income_tax.history.2027.surtax_threshold", "121ב(א) — סף 2027 בהקשר השנה", "statute", "ordinance", "121ב", by_year(2027)),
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
                ov = tbl["data"]
                for part in section.split("."):
                    ov = ov.get(part) if isinstance(ov, dict) else None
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
