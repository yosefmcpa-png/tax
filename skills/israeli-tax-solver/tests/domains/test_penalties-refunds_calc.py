"""
D23-F06 — ביקורת בלתי-תלויה של calc.py penalties: קנסות, ריבית והפרשי הצמדה, החזרים.
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 159א/160/187/188/190/191/195ב) ומחשבון תאריכים של datetime —
לא דרך לוגיקת calc.py. כל הבדיקות עם --index-ratio מפורש (אין תלות בסדרת המדד), ובכל בדיקה הסעיף בהערה.
מוסכמות מוצהרות של calc.py (לא בנוסח): ריבית פשוטה ימים/365; עליית מדד שלילית = 0; 'חודש מלא' = מספר שלם של חודשים לועזיים.
"""
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "penalties", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = _raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    d = json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])
    return d.get("result", d)


def interest(amount, ratio, d_from, d_to):
    """נוסח 159א(א): סכום×(1+עליית מדד) ואז 4% לשנה על המוצמד; ימים/365 (מוסכמה מוצהרת)."""
    days = (d_to - d_from).days
    linked = amount * max(1.0, ratio)
    return (linked - amount) + linked * 0.04 * days / 365


# ── 159א(א), 187(א)(1): הפרשי הצמדה וריבית על חוב מס ──
def test_187a1_leap_year_366_days():
    # 31.12.2023→31.12.2024 = 366 ימים (2024 מעוברת); 200,000; מדד +2%: הצמדה 4,000; מוצמד 204,000; ריבית 204,000×4%×366/365
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "200000", "--tax-year", "2023",
            "--paid-date", "2024-12-31", "--index-ratio", "1.02")
    assert r["linkage"]["days"] == 366
    assert r["total_addition"] == pytest.approx(interest(200000, 1.02, date(2023, 12, 31), date(2024, 12, 31)), abs=0.01)
    assert r["total_addition"] == pytest.approx(4000 + 8160 * 366 / 365, abs=0.01)


def test_187a1_paid_on_year_end_no_period():
    # 187(א)(1): התקופה "מתום שנת המס ועד ליום התשלום" — שולם ב-31.12 עצמו: 0 ימים, אין הפרשים
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "100000", "--tax-year", "2024",
            "--paid-date", "2024-12-31", "--index-ratio", "1.05")
    assert r["linkage"]["days"] == 0
    assert r["total_addition"] == 0


def test_187a1_zero_amount():
    # סכום 0 — אין הפרשים גם עם מדד עולה
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "0", "--tax-year", "2024",
            "--paid-date", "2025-12-31", "--index-ratio", "1.05")
    assert r["total_addition"] == 0


def test_187a1_paid_before_year_end_empty_period():
    # שולם לפני תום שנת המס — תקופה ריקה (to<from), אין הפרשים ואין ימים שליליים
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "100000", "--tax-year", "2024",
            "--paid-date", "2024-06-30", "--index-ratio", "1.05")
    assert r["linkage"]["days"] == 0
    assert r["total_addition"] == 0


def test_159a_a_index_decline_is_zero_linkage():
    # 159א(א): "שיעור עליית מדד" — ירידה אינה מקטינה: הצמדה 0; ריבית 4% × 100,000 × 365/365 = 4,000
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "100000", "--tax-year", "2024",
            "--paid-date", "2025-12-31", "--index-ratio", "0.98")
    assert r["linkage"]["linkage"] == 0
    assert r["total_addition"] == pytest.approx(4000.0, abs=0.01)


def test_159a_a_custom_rate_override():
    # 159א(א): "או בשיעור אחר שקבע שר האוצר" — 6% במקום 4%: 100,000 × 6% = 6,000 (מדד 1.0, 365 יום)
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "100000", "--tax-year", "2024",
            "--paid-date", "2025-12-31", "--index-ratio", "1.0", "--rate", "0.06")
    assert r["total_addition"] == pytest.approx(6000.0, abs=0.01)


def test_negative_amount_rejected():
    # קלט שלילי: אין חיוב שלילי בהפרשים — הקלט נדחה (NONNEG), לא מחושב
    r = _raw("--mode", "interest", "--kind", "unpaid-tax", "--amount", "-1000", "--tax-year", "2024",
             "--paid-date", "2025-12-31", "--index-ratio", "1.03")
    assert r.returncode != 0


def test_187a1_missing_facts_no_amount():
    # בלי סכום אין חישוב — עובדה חסרה, לא 0 שקט
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--tax-year", "2024", "--paid-date", "2025-12-31")
    assert r["missing_facts"] and "total_addition" not in r


# ── 159א(ב), 159א(ג), 160(א): החזר מס יתר ──
def test_159a_b_refund_due_90_days_later_than_july():
    # דוח 1.6.2024, שנת מס 2023: +90 יום = 30.8.2024; 31.7.2024 מוקדם יותר ⇒ המאוחר 30.8.2024
    r = run("--mode", "interest", "--kind", "refund", "--amount", "1000", "--tax-year", "2023",
            "--report-date", "2024-06-01", "--refund-date", "2024-12-31", "--index-ratio", "1.0")
    assert r["refund_due_159a_b"] == (date(2024, 6, 1) + timedelta(days=90)).isoformat() == "2024-08-30"


def test_159a_b_refund_due_july_31_later_than_90_days():
    # דוח 1.3.2024: +90 יום = 30.5.2024 ⇒ 31.7.2024 מאוחר יותר
    r = run("--mode", "interest", "--kind", "refund", "--amount", "1000", "--tax-year", "2023",
            "--report-date", "2024-03-01", "--refund-date", "2024-12-31", "--index-ratio", "1.0")
    assert r["refund_due_159a_b"] == "2024-07-31"


def test_159a_b_boundary_90_days_equals_july_31():
    # דוח 2.5.2024 + 90 יום = 31.7.2024 בדיוק (מאי 29 + יוני 30 + יולי 31 = 90) — שני המועדים זהים
    assert date(2024, 5, 2) + timedelta(days=90) == date(2024, 7, 31)
    r = run("--mode", "interest", "--kind", "refund", "--amount", "1000", "--tax-year", "2023",
            "--report-date", "2024-05-02", "--refund-date", "2024-12-31", "--index-ratio", "1.0")
    assert r["refund_due_159a_b"] == "2024-07-31"


def test_159a_b1_hold_90_days_from_report():
    # 159א(ב1): עיכוב עד 90 ימים מהגשת הדוחות החסרים
    r = run("--mode", "interest", "--kind", "refund", "--amount", "1000", "--tax-year", "2023",
            "--report-date", "2024-06-01", "--refund-date", "2024-12-31", "--index-ratio", "1.0")
    assert r["refund_hold_until_159a_b1"] == "2024-08-30"


def test_159a_c_interest_from_later_of_year_end_or_payment():
    # 159א(ג): "מתום שנת המס או מיום התשלום, לפי המאוחר": שנת 2023, שולם 15.3.2024 ⇒ מ-15.3.2024 עד 15.9.2024
    d_from, d_to = date(2024, 3, 15), date(2024, 9, 15)
    r = run("--mode", "interest", "--kind", "refund", "--amount", "10000", "--tax-year", "2023",
            "--payment-date", "2024-03-15", "--refund-date", "2024-09-15", "--index-ratio", "1.01")
    assert r["linkage"]["days"] == (d_to - d_from).days == 184
    assert r["total_addition"] == pytest.approx(interest(10000, 1.01, d_from, d_to), abs=0.01)


def test_159a_c_payment_before_year_end_uses_year_end():
    # שולם (ניכוי במקור) ב-15.3.2023 לשנת 2023 — המאוחר הוא תום השנה 31.12.2023
    d_from, d_to = date(2023, 12, 31), date(2024, 9, 30)
    r = run("--mode", "interest", "--kind", "refund", "--amount", "10000", "--tax-year", "2023",
            "--payment-date", "2023-03-15", "--refund-date", "2024-09-30", "--index-ratio", "1.0")
    assert r["linkage"]["days"] == (d_to - d_from).days == 274
    assert r["total_addition"] == pytest.approx(10000 * 0.04 * 274 / 365, abs=0.01)


def test_160a_due_assessment_plus_year_later():
    # 160(א): שנה מהשומה (10.3.2025→10.3.2026) מול שנתיים מתום שנת המס שבה שולם (שולם 2023 ⇒ 31.12.2025): המאוחר 10.3.2026
    r = run("--mode", "interest", "--kind", "refund", "--amount", "1000", "--tax-year", "2023",
            "--payment-date", "2023-12-31", "--assessment-date", "2025-03-10", "--refund-date", "2026-06-30", "--index-ratio", "1.0")
    assert r["refund_due_160a"] == "2026-03-10"


def test_160a_due_two_years_after_payment_year_later():
    # שומה 10.1.2024 ⇒ +שנה = 10.1.2025; שנתיים מתום 2023 = 31.12.2025 ⇒ המאוחר 31.12.2025
    r = run("--mode", "interest", "--kind", "refund", "--amount", "1000", "--tax-year", "2023",
            "--payment-date", "2023-12-31", "--assessment-date", "2024-01-10", "--refund-date", "2026-06-30", "--index-ratio", "1.0")
    assert r["refund_due_160a"] == "2025-12-31"


def test_160a_six_year_report_limit_boundary():
    # 160(א): דוח "לא יאוחר מתום שש שנים" אחרי שנת המס. שנת 2015 ⇒ תום 6 שנים = 31.12.2021
    base = ("--mode", "interest", "--kind", "refund", "--amount", "1000", "--tax-year", "2015",
            "--refund-date", "2026-06-30", "--index-ratio", "1.0")
    on_time = run(*base, "--report-date", "2021-12-31")
    late = run(*base, "--report-date", "2022-01-01")
    assert not any("שש שנים" in w for w in on_time["warnings"])
    assert any("שש שנים" in w for w in late["warnings"])


# ── 187(ג)(1): ניכוי במקור שלא הועבר ──
def test_187c1_starts_14th_of_month_before_due():
    # מועד העברה 15.3.2025 ⇒ התקופה מ-14.2.2025 (היום ה-14 בחודש שקדם) עד 14.6.2025 (120 ימים: 14+31+30+31+14... נמדד ע"י datetime)
    d_from, d_to = date(2025, 2, 14), date(2025, 6, 14)
    r = run("--mode", "interest", "--kind", "withholding", "--amount", "20000", "--due-date", "2025-03-15",
            "--paid-date", "2025-06-14", "--index-ratio", "1.0")
    assert r["linkage"]["from"] == "2025-02-14"
    assert r["linkage"]["days"] == (d_to - d_from).days
    assert r["total_addition"] == pytest.approx(20000 * 0.04 * (d_to - d_from).days / 365, abs=0.01)


def test_187c1_january_due_rolls_to_december_previous_year():
    # מועד העברה 10.1.2025 ⇒ החודש שקדם = דצמבר 2024 ⇒ 14.12.2024
    r = run("--mode", "interest", "--kind", "withholding", "--amount", "20000", "--due-date", "2025-01-10",
            "--paid-date", "2025-02-14", "--index-ratio", "1.0")
    assert r["linkage"]["from"] == "2024-12-14"


# ── 190(א)(1): קנס פיגור במקדמה ──
def test_190a1_a_seven_days_late_no_fine():
    # "פיגר יותר משבעה ימים": 15.3→22.3.2025 = 7 ימים ⇒ אין קנס
    r = run("--mode", "interest", "--kind", "advance-late", "--amount", "10000", "--tax-year", "2025",
            "--due-date", "2025-03-15", "--paid-date", "2025-03-22", "--index-ratio", "1.0")
    assert r["days_late"] == 7
    assert r["fine_190"] == 0


def test_190a1_a_eight_days_late_fine_applies():
    # 8 ימים ⇒ קנס = הפרשים מהמועד שנקבע (לא מיום השמיני): 10,000×4%×8/365 = 8.77
    r = run("--mode", "interest", "--kind", "advance-late", "--amount", "10000", "--tax-year", "2025",
            "--due-date", "2025-03-15", "--paid-date", "2025-03-23", "--index-ratio", "1.0")
    assert r["days_late"] == 8
    assert r["fine_190"] == pytest.approx(10000 * 0.04 * 8 / 365, abs=0.01)


def test_190a1_a_period_capped_at_year_end():
    # שולם 1.2.2026 על מקדמה לשנת 2025 שמועדה 15.11.2025: תקופת הקנס עד תום השנה (המוקדם) = 46 ימים, לא 78
    d_from, d_to = date(2025, 11, 15), date(2025, 12, 31)
    r = run("--mode", "interest", "--kind", "advance-late", "--amount", "10000", "--tax-year", "2025",
            "--due-date", "2025-11-15", "--paid-date", "2026-02-01", "--index-ratio", "1.0")
    assert (d_to - d_from).days == 46
    assert r["penalty_period_end"] == "2025-12-31"
    assert r["fine_190"] == pytest.approx(10000 * 0.04 * 46 / 365, abs=0.01)


def test_190a1_b_fine_on_fine_from_end_of_penalty_period():
    # 190(א)(1)(ב): לקנס מתווספים הפרשים מתום תקופת הקנס (31.12.2025) עד תשלום הקנס (30.6.2026 = 181 ימים)
    fine = 10000 * 0.04 * 46 / 365
    r = run("--mode", "interest", "--kind", "advance-late", "--amount", "10000", "--tax-year", "2025",
            "--due-date", "2025-11-15", "--paid-date", "2026-02-01", "--fine-paid-date", "2026-06-30", "--index-ratio", "1.0")
    assert r["fine_on_fine"] == pytest.approx(fine * 0.04 * 181 / 365, abs=0.01)


# ── 188: קנס אי-הגשה ──
def test_188a_full_months_and_adjusted_amount():
    # 188(ה) חודש מלא: מועד 30.4.2025, הוגש 29.7.2025 ⇒ 2 חודשים מלאים (30.6 חלף; 30.7 טרם). סכום מתואם שהוזן 520 ⇒ 1,040
    r = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-07-29", "--monthly-amount", "520")
    assert r["months"] == 2
    assert r["total"] == 1040


def test_188a_exact_month_boundary_counts_full_month():
    # הוגש 30.7.2025 = בדיוק 3 חודשים מ-30.4.2025 ⇒ 3 חודשים מלאים
    r = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-07-30", "--monthly-amount", "520")
    assert r["months"] == 3 and r["total"] == 1560


def test_188a_less_than_one_month_zero_fine():
    # פיגור של 29 ימים בלבד (חודש חלקי) — "חודש" = חודש מלא ⇒ 0
    r = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-05-29", "--monthly-amount", "520")
    assert r["months"] == 0 and r["total"] == 0


def test_188a_filed_on_time_or_early_no_fine():
    # הוגש במועד או לפניו — אין קנס
    on = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-04-30", "--monthly-amount", "520")
    early = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-03-01", "--monthly-amount", "520")
    assert on["months"] == 0 and early["months"] == 0 and on["total"] == 0 and early["total"] == 0


def test_188a_nominal_amount_flagged_not_adjusted():
    # 188(א): 500 ₪ "נכון לשנת 2016"; 188(ח) מתאם בכל 1 בינואר ⇒ סכום נקוב מסומן כלא-מתואם + אזהרה + עובדה חסרה
    r = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-07-30")
    assert r["monthly_amount"] == 500 and r["amount_is_nominal_2016"] is True
    assert r["warnings"] and r["missing_facts"]


@pytest.mark.parametrize("kind,nominal,mandatory", [
    ("188a1", 500, False),   # 188(א1): "רשאי", 500
    ("188c", 200, False),    # 188(ג): "רשאי", 200
    ("188d", 200, True),     # 188(ד): "יוטל", 200
    ("188g", 200, True),     # 188(ז) רישא: 200
    ("188g-late", 400, True),  # 188(ז) סיפא: 400 מהמועד המאוחר
])
def test_188_kind_amounts_and_mandatory(kind, nominal, mandatory):
    # שלושה חודשים מלאים (due 1.1.2025, filed 1.4.2025) ⇒ 3 × הסכום הנקוב בסעיף
    r = run("--mode", "late-filing", "--kind", kind, "--due-date", "2025-01-01", "--filed-date", "2025-04-01")
    assert r["months"] == 3 and r["monthly_amount"] == nominal and r["total"] == 3 * nominal
    assert r["mandatory"] is mandatory


# ── 195ב: עיצום כספי ──
@pytest.mark.parametrize("kind,year,amount", [
    ("195b-online", 2023, 540), ("195b-online", 2024, 560), ("195b-online", 2025, 580), ("195b-online", 2026, 600),
    ("195b-exchanger", 2023, 5490), ("195b-exchanger", 2024, 5670), ("195b-exchanger", 2025, 5870), ("195b-exchanger", 2026, 6000),
])
def test_195b_amount_by_year(kind, year, amount):
    # 195ב(א)/(ב): הסכומים לפי הערת העורך שבנוסח; 4 חודשים מלאים (1.2→1.6)
    r = run("--mode", "late-filing", "--kind", kind, "--due-date", "2025-02-01", "--filed-date", "2025-06-01", "--year", str(year))
    assert r["months"] == 4 and r["monthly_amount"] == amount and r["total"] == 4 * amount
    assert r["mandatory"] is False  # "רשאי"


def test_195b_year_2027_not_in_text_missing_fact():
    # 195ב אינו מציג סכום ל-2027 (195ה(ג): הודעה ברשומות) ⇒ אין המצאת סכום, עובדה חסרה
    r = run("--mode", "late-filing", "--kind", "195b-online", "--due-date", "2025-02-01", "--filed-date", "2025-06-01", "--year", "2027")
    assert "total" not in r and r["missing_facts"]


def test_195b_without_year_missing_fact():
    r = run("--mode", "late-filing", "--kind", "195b-online", "--due-date", "2025-02-01", "--filed-date", "2025-06-01")
    assert "total" not in r and r["missing_facts"]


# ── 191: קנס גירעון ──
def test_191b_exactly_50pct_no_fine():
    # 191(ב): "גרעון העולה על 50%" — בדיוק 50% (50,000/100,000) אינו עולה ⇒ אין קנס
    r = run("--mode", "deficit-fine", "--deficit", "50000", "--tax-due", "100000", "--no-proved-no-negligence", "--no-indicted")
    assert r["over_50pct"] is False and r["fine"] == 0


def test_191b_just_over_50pct_fine_15pct():
    # 50,001/100,000 > 50% ⇒ 15% × 50,001 = 7,500.15
    r = run("--mode", "deficit-fine", "--deficit", "50001", "--tax-due", "100000", "--no-proved-no-negligence", "--no-indicted")
    assert r["over_50pct"] is True
    assert r["fine"] == pytest.approx(7500.15, abs=0.01) and r["basis"] == "191(ב)"


def test_191b_proved_no_negligence_no_fine():
    # 191(ב): הוכיח להנחת דעת פקיד השומה שלא התרשל ⇒ אין קנס 15%
    r = run("--mode", "deficit-fine", "--deficit", "80000", "--tax-due", "100000", "--proved-no-negligence", "--no-indicted")
    assert r["fine"] == 0


def test_191g3_indictment_no_fine():
    # 191(ג3): הוגש כתב אישום ⇒ אין קנס גירעון
    r = run("--mode", "deficit-fine", "--deficit", "80000", "--tax-due", "100000", "--indicted")
    assert r["fine"] == 0 and r["basis"] == "191(ג3)"


def test_191g1_threshold_exactly_500k_not_exceeded():
    # 191(ג1): "בסכום העולה על 500 אלף" — בדיוק 500,000 אינו עולה ⇒ ג1 לא חל; נשאר 15% = 75,000
    r = run("--mode", "deficit-fine", "--deficit", "500000", "--tax-due", "800000", "--no-proved-no-negligence",
            "--no-indicted", "--g1-grounds", "--g1-imposed")
    assert r["over_500k"] is False and r["fine"] == pytest.approx(75000.0) and r["basis"] == "191(ב)"


def test_191g1_above_500k_imposed_replaces_b():
    # 500,001 וגם >50% מהמס ועילה + הוטל ⇒ 30% = 150,000.30 במקום 15% (191(ג2): אין כפל)
    r = run("--mode", "deficit-fine", "--deficit", "500001", "--tax-due", "800000", "--no-proved-no-negligence",
            "--no-indicted", "--g1-grounds", "--g1-imposed")
    assert r["fine"] == pytest.approx(150000.30, abs=0.01) and r["basis"] == "191(ג1)"


def test_191g1_not_imposed_falls_back_to_b():
    # (ג1) "רשאי" — לא הוטל ⇒ 15% × 600,000 = 90,000
    r = run("--mode", "deficit-fine", "--deficit", "600000", "--tax-due", "900000", "--no-proved-no-negligence",
            "--no-indicted", "--g1-grounds")
    assert r["fine"] == pytest.approx(90000.0) and r["basis"] == "191(ב)"


def test_191g1_needs_over_50pct_even_if_over_500k():
    # גירעון 600,000 על מס 1,500,000 = 40% — אין (ב) ואין (ג1)
    r = run("--mode", "deficit-fine", "--deficit", "600000", "--tax-due", "1500000", "--no-proved-no-negligence",
            "--no-indicted", "--g1-grounds", "--g1-imposed")
    assert r["fine"] == 0


def test_191_zero_deficit_zero_tax_no_fine():
    # קלט אפס: גירעון 0 על מס 0 — אין קנס
    r = run("--mode", "deficit-fine", "--deficit", "0", "--tax-due", "0", "--no-proved-no-negligence", "--no-indicted")
    assert r["fine"] == 0


def test_191b_zero_tax_positive_deficit_over_50pct():
    # מס 0 וגירעון 1,000: הגירעון עולה על 50% מ-0 ⇒ 15% = 150 (ללא חלוקה באפס)
    r = run("--mode", "deficit-fine", "--deficit", "1000", "--tax-due", "0", "--no-proved-no-negligence", "--no-indicted")
    assert r["fine"] == pytest.approx(150.0)


def test_191e_interest_on_fine_from_year_end():
    # 191(ה): הפרשים על הקנס מתום שנת המס (31.12.2023) עד תשלום (31.12.2024 = 366 ימים); קנס 15%×100,000 = 15,000; מדד 1.0
    r = run("--mode", "deficit-fine", "--deficit", "100000", "--tax-due", "120000", "--no-proved-no-negligence",
            "--no-indicted", "--tax-year", "2023", "--fine-paid-date", "2024-12-31", "--index-ratio", "1.0")
    assert r["fine"] == pytest.approx(15000.0)
    assert r["interest_on_fine"] == pytest.approx(15000 * 0.04 * 366 / 365, abs=0.01)


def test_191a_year_2029_warning_split_deficit():
    # 191(א) (דוח לשנת 2029 ואילך): גירעון מוגדר בנפרד למס ולתוספת למס ⇒ אזהרה
    r = run("--mode", "deficit-fine", "--deficit", "100000", "--tax-due", "120000", "--no-proved-no-negligence",
            "--no-indicted", "--tax-year", "2029", "--fine-paid-date", "2030-12-31", "--index-ratio", "1.0")
    assert any("2029" in w for w in r["warnings"])
