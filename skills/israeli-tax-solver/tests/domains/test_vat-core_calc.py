"""D17-F06 — מע"מ ליבה: vat-amount / vat-report / vat-input. כל ערך צפוי חושב ביד מנוסח החוק (lookup.py), לא דרך calc.py."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _run(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = _run(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# ── vat-amount (סעיפים 2, 7) ──────────────────────────────────────────
def test_amount_net_2026():        # סעיף 2 + הצו: 18% ; 1,000 × 18% = 180 ; ברוטו 1,180
    r = run("vat-amount", "--amount", "1000", "--basis", "net", "--charge-date", "2026-03-01")
    assert (r["rate"], r["vat"], r["gross"]) == (0.18, 180.0, 1180.0)


def test_amount_gross_backout():   # סעיף 2/7: 1,180 / 1.18 = 1,000 ; מע"מ 180
    r = run("vat-amount", "--amount", "1180", "--basis", "gross", "--charge-date", "2026-03-01")
    assert (r["net"], r["vat"]) == (1000.0, 180.0)


def test_amount_gross_rounding():  # סעיף 2: 100/1.18 = 84.7457… -> 84.75 ; מע"מ 15.25
    r = run("vat-amount", "--amount", "100", "--basis", "gross", "--charge-date", "2026-03-01")
    assert (r["net"], r["vat"], r["gross"]) == (84.75, 15.25, 100.0)


def test_amount_rate_change_boundary():   # סעיף 2 + הצו: 18% מ-1.1.2025 ; 31.12.2024 — 17% (🟡 צו התיקון אינו בספרייה; tax_data.history)
    before = run("vat-amount", "--amount", "1000", "--charge-date", "2024-12-31")
    after = run("vat-amount", "--amount", "1000", "--charge-date", "2025-01-01")
    assert before["vat"] == 170.0 and after["vat"] == 180.0


def test_amount_zero():            # סעיף 2: מחיר 0 — מס 0
    r = run("vat-amount", "--amount", "0", "--charge-date", "2026-03-01")
    assert (r["net"], r["vat"], r["gross"]) == (0.0, 0.0, 0.0)


def test_amount_negative_rejected():       # סעיף 7: קלט שלילי — הכלי דוחה (NONNEG); זיכוי נעשה בחשבונית זיכוי (48) מחוץ לפקודה
    assert _run("vat-amount", "--amount", "-100", "--charge-date", "2026-03-01").returncode != 0


def test_amount_year_without_rate_rejected():   # סעיף 2: אין שיעור בספרייה ל-2021 — אסור לנחש ; נדרשת עצירה
    assert _run("vat-amount", "--amount", "100", "--charge-date", "2021-06-01").returncode != 0


# ── vat-report (סעיפים 1, 67, 67א, 69א(ז)) ───────────────────────────
def test_report_regular_15_days():   # 67(ב): 15 יום ; 31.10.2025 + 15 = 15.11.2025 ; מחזור 500,000 אינו "עולה על" 500,000 (69א(ז)(1)) -> רגיל
    r = run("vat-report", "--turnover", "500000", "--period-end", "2025-10-31")
    assert r["detailed_reporting"] is False and r["due_raw"] == "2025-11-15" and r["conservative_due"] == "2025-11-15"


def test_report_detailed_23_days():  # 69א(ז)(1): 500,001 > 500,000 -> מפורט ; 67א(ד)(1): 23 יום ; 31.10.2025 + 23 = 23.11.2025
    r = run("vat-report", "--turnover", "500001", "--period-end", "2025-10-31")
    assert r["detailed_reporting"] is True and r["due_days"] == 23 and r["due_raw"] == "2025-11-23"


def test_report_double_entry_forces_detailed():   # 69א(ז)(1): הנה"ח כפולה ללא קשר למחזור ; 67א(ד)(1): 28.2.2026 + 23 = 23.3.2026
    r = run("vat-report", "--turnover", "100000", "--period-end", "2026-02-28", "--double-entry")
    assert r["detailed_reporting"] is True and r["due_raw"] == "2026-03-23"


def test_report_detailed_permit():   # 69א(ז)(3): היתר המנהל ; 30.4.2026 + 23 = 23.5.2026
    r = run("vat-report", "--turnover", "10000", "--period-end", "2026-04-30", "--detailed-permit")
    assert r["detailed_reporting"] is True and r["due_raw"] == "2026-05-23"


def test_report_month_end_arithmetic():   # 67(ב): 28.2.2026 + 15 = 15.3.2026 (פברואר 28 יום)
    r = run("vat-report", "--turnover", "300000", "--period-end", "2026-02-28")
    assert r["due_raw"] == "2026-03-15"


def test_report_postponement_three_rest_days():   # 67(ב1): מועד 15.5.2026 ; חלון 10–14.5 ; ימי מנוחה (מוזנים) 12,13,14 = 3 -> נדחה
    # אחרי ימי המנוחה (עד 14.5) ; ימי חול: 15.5(1), 16.5 שבת, 17(2), 18(3), 19(4) -> 19.5.2026 ; אם שישי אינו יום חול: 20.5.2026
    r = run("vat-report", "--turnover", "300000", "--period-end", "2026-04-30", "--rest-days", "2026-05-12,2026-05-13,2026-05-14")
    assert r["postponed_67b1"] is True and r["due_after_postponement"] == "2026-05-19" and r["due_if_friday_not_chol"] == "2026-05-20"
    assert r["conservative_due"] == "2026-05-15"      # השמרני — המועד המקורי, ללא הדחייה


def test_report_two_rest_days_no_postponement():   # 67(ב1): "לפחות שלושה" — שניים אינם מספיקים
    r = run("vat-report", "--turnover", "300000", "--period-end", "2026-04-30", "--rest-days", "2026-05-12,2026-05-13")
    assert r["postponed_67b1"] is False and r["due_after_postponement"] == "2026-05-15"


def test_report_postponement_detailed_67a_h():   # 67א(ה): מועד 23.4.2026 ; חלון 18–22.4 ; שבת 18 + מוזנים 19,20 = 3 -> נדחה ; 21(1),22(2),23(3),24(4) = 24.4.2026
    r = run("vat-report", "--turnover", "600000", "--period-end", "2026-03-31", "--rest-days", "2026-04-19,2026-04-20")
    assert r["postponed_67b1"] is True and r["due_after_postponement"] == "2026-04-24"
    assert r["due_if_friday_not_chol"] == "2026-04-26"      # 21,22,23 ; 24 שישי ו-25 שבת מנוחה ; 26 = הרביעי


def test_report_exempt_ceiling_boundary_2026():   # סעיף 1 "עוסק פטור": תקרה 122,833 (2026; "עד" — כולל) -> 122,833 בתוך התקרה, 122,834 מחוצה לה
    inside = run("vat-report", "--turnover", "122833", "--period-end", "2026-03-31")
    outside = run("vat-report", "--turnover", "122834", "--period-end", "2026-03-31")
    assert inside["turnover_within_exempt_ceiling"] is True and outside["turnover_within_exempt_ceiling"] is False


def test_report_zero_turnover():   # 67(ב): חובת הגשה גם בלי פעילות ("אף אם לא היו ... עסקים") ; מחזור 0 -> רגיל, 15 יום
    r = run("vat-report", "--turnover", "0", "--period-end", "2026-06-30")
    assert r["detailed_reporting"] is False and r["due_raw"] == "2026-07-15"


def test_report_before_sept_2025_rejected():   # הכלי מוגבל לתקופות מ-1.9.2025 — עצירה ולא ניחוש
    assert _run("vat-report", "--turnover", "100000", "--period-end", "2025-08-31").returncode != 0


# ── vat-input (סעיפים 38, 41, 47(א2), 116(א)) ─────────────────────────
def test_input_six_month_boundary():   # 38(א): ששה חדשים מיום הוצאת החשבונית ; 10.2.2026 -> 10.8.2026 (כולל), 11.8 — באיחור
    ok = run("vat-input", "--invoice-date", "2026-02-10", "--net-amount", "1000", "--claim-date", "2026-08-10", "--taxable-use", "--allocation-number")
    late = run("vat-input", "--invoice-date", "2026-02-10", "--net-amount", "1000", "--claim-date", "2026-08-11", "--taxable-use", "--allocation-number")
    assert ok["deadline_38a"] == "2026-08-10" and ok["late"] is False and ok["blockers"] == []
    assert late["late"] is True and late["status"].startswith("אין ניכוי")


def test_input_month_end_clamp():   # 38(א): 31.8.2025 + 6 חודשים — פברואר 2026 אינו כולל 31 -> 28.2.2026 ; 2024-08-31 -> 28.2.2025
    assert run("vat-input", "--invoice-date", "2025-08-31", "--net-amount", "100")["deadline_38a"] == "2026-02-28"
    assert run("vat-input", "--invoice-date", "2024-08-31", "--net-amount", "100")["deadline_38a"] == "2025-02-28"


def test_input_threshold_jan_may_2026():   # 38(א1): "עולה על" 10,000 (ינואר–מאי 2026) ; 10,000 — לא מעל ; 10,001 ללא הקצאה — חסם
    at = run("vat-input", "--invoice-date", "2026-05-31", "--net-amount", "10000", "--no-allocation-number", "--taxable-use")
    over = run("vat-input", "--invoice-date", "2026-05-31", "--net-amount", "10001", "--no-allocation-number", "--taxable-use")
    assert at["allocation_threshold"] == 10000 and at["over_threshold"] is False and at["blockers"] == []
    assert over["over_threshold"] is True and len(over["blockers"]) == 1


def test_input_threshold_from_june_2026():   # 38(א1): 5,000 מיוני 2026 ; 1.6.2026 — 5,000 לא מעל, 5,001 מעל
    at = run("vat-input", "--invoice-date", "2026-06-01", "--net-amount", "5000", "--no-allocation-number", "--taxable-use")
    over = run("vat-input", "--invoice-date", "2026-06-01", "--net-amount", "5001", "--no-allocation-number", "--taxable-use")
    assert at["allocation_threshold"] == 5000 and at["over_threshold"] is False
    assert over["over_threshold"] is True and over["status"].startswith("אין ניכוי")


def test_input_threshold_transition_dates():   # 38(א1): 31.5.2026 -> 10,000 ; 1.6.2026 -> 5,000 ; 31.12.2025 -> 20,000 (🟡 הוראת מעבר, מקור משני) ; 1.1.2026 -> 10,000
    th = lambda d: run("vat-input", "--invoice-date", d, "--net-amount", "1")["allocation_threshold"]
    assert (th("2025-12-31"), th("2026-01-01"), th("2026-05-31"), th("2026-06-01")) == (20000, 10000, 10000, 5000)


def test_input_over_threshold_allocation_unknown_is_missing_fact():   # 38(א1): מעל הסף ולא ידוע אם יש מספר הקצאה — עובדה חסרה, לא אישור
    r = run("vat-input", "--invoice-date", "2026-07-01", "--net-amount", "6000", "--claim-date", "2026-07-15", "--taxable-use")
    assert r["blockers"] == [] and r["status"].startswith("חסרות עובדות")


def test_input_non_taxable_use_blocks():   # 41: תשומה שאינה לעסקה חייבת — אין ניכוי
    r = run("vat-input", "--invoice-date", "2026-07-01", "--net-amount", "100", "--claim-date", "2026-07-15", "--no-taxable-use")
    assert r["status"].startswith("אין ניכוי") and len(r["blockers"]) == 1


def test_input_cash_sanction_blocks():   # 38(א2): עיצום לפי חוק צמצום השימוש במזומן — אין ניכוי
    r = run("vat-input", "--invoice-date", "2026-07-01", "--net-amount", "100", "--claim-date", "2026-07-15", "--taxable-use", "--cash-sanction")
    assert r["status"].startswith("אין ניכוי")


def test_input_clean_case_allowed():   # 38(א),(א1),41: בתוך 6 חודשים, מתחת לסף, שימוש חייב -> ניתן לנכות
    r = run("vat-input", "--invoice-date", "2026-07-01", "--net-amount", "4000", "--claim-date", "2026-12-31", "--taxable-use")
    assert r["status"].startswith("ניתן לנכות") and r["late"] is False


def test_input_zero_amount():   # 38(א1): 0 אינו עולה על הסף
    r = run("vat-input", "--invoice-date", "2026-07-01", "--net-amount", "0", "--claim-date", "2026-07-02", "--taxable-use")
    assert r["over_threshold"] is False and r["status"].startswith("ניתן לנכות")


def test_input_invoice_before_2024_rejected():   # אין סף בספרייה לפני 2024 — עצירה ולא ניחוש
    assert _run("vat-input", "--invoice-date", "2023-12-31", "--net-amount", "100").returncode != 0
