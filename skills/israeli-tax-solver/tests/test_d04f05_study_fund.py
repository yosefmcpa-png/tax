"""
D04-F05 — calc.py study-fund (קרן השתלמות): 3(ה), 17(5א), 9(16א)/(16ב), 3(ה4).
הערכים הצפויים חושבו ידנית מנוסח הסעיפים (lookup.py ordinance ...), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "study-fund", *args],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# ── 3(ה): הפקדת מעביד — 7.5% (8.4% הוראה) מהמשכורת הקובעת, עד 15,712 ₪ ─────────────────────
def test_employer_above_statutory_cap():
    # 20,000 > 15,712 → בסיס 15,712; 7.5% = 1,178.4; עודף 1,700 − 1,178.4 = 521.6
    r = run("--mode", "employer", "--salary", "20000", "--employer-deposit", "1700", "--agreement-rate", "0.075")
    assert r["statutory_limit"] == pytest.approx(1178.4)
    assert r["taxable_at_deposit"] == pytest.approx(521.6)
    assert r["taxable_on_receipt"] == pytest.approx(1178.4)


def test_employer_teacher_exact_limit_no_excess():
    # 10,000 × 8.4% = 840 → אין עודף
    r = run("--mode", "employer", "--salary", "10000", "--employer-deposit", "840", "--teacher", "--agreement-rate", "0.084")
    assert r["taxable_at_deposit"] == 0


def test_employer_agreement_lower_than_statute():
    # הסכם 6% → גבול 600 (נמוך מ-750); הפקדה 800 → עודף 200
    r = run("--mode", "employer", "--salary", "10000", "--employer-deposit", "800", "--agreement-rate", "0.06")
    assert r["limit"] == pytest.approx(600) and r["taxable_at_deposit"] == pytest.approx(200)


def test_employer_agreement_higher_capped_by_statute():
    # הסכם 10% → הגבול נחתך ל-7.5% = 750; הפקדה 800 → עודף 50
    r = run("--mode", "employer", "--salary", "10000", "--employer-deposit", "800", "--agreement-rate", "0.10")
    assert r["limit"] == pytest.approx(750) and r["taxable_at_deposit"] == pytest.approx(50)


def test_employer_missing_agreement_is_asked_not_guessed():
    r = run("--mode", "employer", "--salary", "10000", "--employer-deposit", "700")
    assert any("הסכם הקיבוצי" in m for m in r["missing_facts"])


def test_employee_qualifying_deposit():
    # 9(16א)(ג)(2): שליש מ-750 = 250; 2.5% × 10,000 = 250 → הפקדת עובד 300 → מוטבת 250
    r = run("--mode", "employer", "--salary", "10000", "--employer-deposit", "750", "--employee-deposit", "300",
            "--agreement-rate", "0.075")
    assert r["employee_qualifying"] == pytest.approx(250) and r["employee_nonqualifying"] == pytest.approx(50)


# ── 17(5א): ניכוי עצמאי — 4.5% מההכנסה הקובעת (תקרה לפי שנה) ─────────────────────────────
def test_self_employed_cap_by_year_2023():
    # 2023: תקרת הכנסה 283,905 → 4.5% = 12,775.725; הפקדה 10,000 → ניכוי מלא
    r = run("--mode", "self-employed", "--business-income", "400000", "--deposit", "10000", "--year", "2023")
    assert r["deduction_cap"] == pytest.approx(12775.725) and r["deduction"] == 10000


def test_self_employed_low_income():
    # 100,000 × 4.5% = 4,500; הפקדה 10,000 → ניכוי 4,500, עודף 5,500
    r = run("--mode", "self-employed", "--business-income", "100000", "--deposit", "10000", "--year", "2026")
    assert r["deduction"] == pytest.approx(4500) and r["over_cap"] == pytest.approx(5500)


def test_self_employed_tax_saving_35_bracket():
    # 2026: 4.5% × 293,397 = 13,202.865; 400,000 ו-386,797 במדרגת 35% (301,200–560,280) → חיסכון 13,202.865 × 0.35 = 4,621.00
    r = run("--mode", "self-employed", "--business-income", "400000", "--deposit", "20000",
            "--taxable-income", "400000", "--year", "2026")
    assert r["saving"] == pytest.approx(13202.865 * 0.35, abs=0.01)


def test_self_employed_2027_exempt_cap_missing_flagged():
    r = run("--mode", "self-employed", "--business-income", "100000", "--deposit", "1000", "--year", "2027")
    assert r["exempt_deposit_cap"] is None and any("2027" in m for m in r["missing_facts"])


# ── 9(16א)(ג): מועד התשלום הראשון + 6/3 שנים ───────────────────────────────────────────
def test_first_payment_date_paragraph2_not_before_tax_year():
    # שולם 10.1.2026 בעד 12/2025: (1) 31.1.2026; (2) סוף 12/2025 אך לא לפני 1.1.2026 → 1.1.2026; המוקדם 1.1.2026
    base = ["--mode", "withdrawal", "--first-paid", "2026-01-10", "--first-paid-for", "2025-12", "--no-retirement-age", "--not-for-study"]
    r = run(*base, "--withdrawal", "2032-01-02")
    assert r["first_payment_date"] == "2026-01-01" and r["exempt_from"] == "2032-01-01" and r["exempt"] is True
    assert run(*base, "--withdrawal", "2031-12-31")["exempt"] is False


def test_first_payment_date_earlier_for_month_wins():
    # שולם 10.5.2020 בעד 4/2020 → (1) 31.5; (2) 30.4 → 30.4.2020
    r = run("--mode", "withdrawal", "--first-paid", "2020-05-10", "--first-paid-for", "2020-04", "--withdrawal", "2027-01-01",
            "--no-retirement-age", "--not-for-study")
    assert r["first_payment_date"] == "2020-04-30"


def test_first_payment_date_end_of_payment_month_when_for_month_later():
    # שולם 10.2.2021 בעד 6/2021 → (1) 28.2.2021 מוקדם מ-(2) 30.6.2021
    r = run("--mode", "withdrawal", "--first-paid", "2021-02-10", "--first-paid-for", "2021-06", "--withdrawal", "2028-01-01",
            "--no-retirement-age", "--not-for-study")
    assert r["first_payment_date"] == "2021-02-28"


def test_retirement_age_three_years():
    # 15.3.2020 → 31.3.2020; גיל פרישה → 31.3.2023; 1.4.2023 פטורה; 31.3.2023 (יום השנה) — שמרני: לא פטורה
    b = ["--mode", "withdrawal", "--first-paid", "2020-03-15", "--first-paid-for", "2020-03", "--retirement-age", "--not-for-study"]
    assert run(*b, "--withdrawal", "2023-04-01")["exempt"] is True
    assert run(*b, "--withdrawal", "2023-03-31")["exempt"] is False


def test_study_track_three_years_and_self_employed_section():
    r = run("--mode", "withdrawal", "--first-paid", "2020-03-15", "--first-paid-for", "2020-03", "--withdrawal", "2024-01-01",
            "--no-retirement-age", "--for-study", "--self-employed")
    assert r["years"] == 3 and r["exempt"] is True and r["section"] == "9(16ב)"


def test_missing_facts_listed_for_withdrawal():
    r = run("--mode", "withdrawal", "--first-paid", "2020-03-15", "--withdrawal", "2022-01-01")
    m = " ".join(r["missing_facts"])
    assert "גיל הפרישה" in m and "להשתלמות" in m and "YYYY-MM" in m
    assert r["exempt"] is False and any("6 שנים" in w for w in r["warnings"])


def test_study_withdrawal_one_third_account_closing():
    # 9(16א)(ב): יתרה 90,000 — שליש = 30,000; משיכה להשתלמות 30,000 ללא משיכה ב-12 חודשים → לא סוגרת; 30,001 / עם משיכה קודמת → סוגרת
    b = ["--mode", "withdrawal", "--first-paid", "2020-03-15", "--first-paid-for", "2020-03", "--withdrawal", "2021-01-01",
         "--no-retirement-age", "--for-study", "--balance", "90000"]
    assert run(*b, "--withdrawn", "30000", "--no-prior-study-12m")["closes_account"] is False
    assert run(*b, "--withdrawn", "30001", "--no-prior-study-12m")["closes_account"] is True
    assert run(*b, "--withdrawn", "30000", "--prior-study-12m")["closes_account"] is True
