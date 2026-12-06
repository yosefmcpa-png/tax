"""
D24-F05 — calc.py angels: חוק לעידוד תעשייה עתירת ידע (הוראת שעה), התשפ"ג–2023, סעיפים 2, 3.
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py angels_law 2/3), לא דרך calc.py:
  זיכוי (2(ג)): min(השקעה מזכה, 4,000,000 − קודמות) × 25% (91(ב)(1)) / 30% (מהותי).
    1,000,000 → 250,000 ; 5,000,000 עם קודמות 500,000 → תקרה 3,500,000 → 875,000 ;
    1,000,000 עם קבלה מהחברה 200,000 (2(ו)) → 800,000 × 25% = 200,000 ; מהותי 1,000,000 × 30% = 300,000.
  תוספת מס יסף (2(ג) סיפא): min(1,000,000 × 25% = 250,000 ; מס יסף). מס יסף על הכנסה חייבת 1,000,000, סף 2026 = 721,560:
    (1,000,000 − 721,560) × 3% = 8,353.20. עם מס יסף מוזן 100,000 → min(250,000, 100,000) = 100,000.
  מס שוטף 150,000 מול זיכוי 250,000 → מנוצל 150,000, מועבר 100,000 (2(ד)).
  תקופת ההטבה: השקעה 2026-03-10 → עד 2029-03-10 (3 שנים, 2(א)); הודעה בדוח שנת 2027 (2(ב)(7)).
  רולאובר (3): חתימה 2026-03-01 → חלון 2025-11-01 עד 2027-03-01 (4 חודשים לפני, 12 אחרי; 3(ב)).
    השקעה 2,000,000 ברווח ריאלי 3,000,000 → ניכוי 2,000,000 ; מס שנדחה 500,000.
    השקעה 6,000,000 → תקרה 5,500,000, אך הרווח 3,000,000 → ניכוי 3,000,000 ; מס שנדחה 750,000.
    שתי השקעות 2,000,000 + 2,000,000 ברווח 3,000,000 → 2,000,000 + 1,000,000 = 3,000,000.
    השקעה ב-2027-03-02 (מחוץ לחלון) → 0. השקעה ב-2025-10-31 → 0 ; ב-2025-11-01 → בחלון.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "angels", *args], capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_credit_basic_25pct():
    r = run("--mode", "credit", "--inv", "1000000:2026-03-10")
    assert r["basic_credit"] == pytest.approx(250000) and r["credit_total"] == pytest.approx(250000)
    assert r["investments"][0]["hold_to"] == "2029-03-10" and r["investments"][0]["notice_year"] == 2027


def test_credit_cap_4m_less_prior():
    r = run("--mode", "credit", "--inv", "5000000:2026-03-10:500000")
    assert r["basic_credit"] == pytest.approx(875000)


def test_credit_received_from_company_reduces():
    r = run("--mode", "credit", "--inv", "1000000:2026-03-10", "--received", "200000")
    assert r["qualifying"] == pytest.approx(800000) and r["basic_credit"] == pytest.approx(200000)


def test_credit_significant_30pct():
    r = run("--mode", "credit", "--inv", "1000000:2026-03-10", "--significant")
    assert r["basic_credit"] == pytest.approx(300000)


def test_credit_surtax_addition_from_income():
    r = run("--mode", "credit", "--inv", "1000000:2026-03-10", "--taxable-income", "1000000")
    assert r["surtax_addition"] == pytest.approx(8353.20, abs=0.01)
    assert r["credit_total"] == pytest.approx(258353.20, abs=0.01)


def test_credit_surtax_addition_capped_by_investment_times_rate():
    r = run("--mode", "credit", "--inv", "1000000:2026-03-10", "--surtax-paid", "400000")
    assert r["surtax_addition"] == pytest.approx(250000)
    r = run("--mode", "credit", "--inv", "1000000:2026-03-10", "--surtax-paid", "100000")
    assert r["surtax_addition"] == pytest.approx(100000)


def test_credit_carry_forward():
    r = run("--mode", "credit", "--inv", "1000000:2026-03-10", "--tax-available", "150000")
    assert r["used"] == pytest.approx(150000) and r["carried_forward"] == pytest.approx(100000)


def test_credit_outside_period_warns():
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "angels", "--mode", "credit", "--inv", "1000000:2027-01-05"], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0 and "מחוץ לתקופת הוראת השעה" in r.stdout


def test_rollover_basic_and_tax_deferred():
    r = run("--mode", "rollover", "--inv", "2000000:2026-09-01", "--signing-date", "2026-03-01", "--real-gain", "3000000")
    assert (r["window_from"], r["window_to"]) == ("2025-11-01", "2027-03-01")
    assert r["deduction_total"] == pytest.approx(2000000) and r["tax_deferred_estimate"] == pytest.approx(500000)
    assert r["taxable_now"] == pytest.approx(1000000)


def test_rollover_capped_by_gain_and_per_company_cap():
    r = run("--mode", "rollover", "--inv", "6000000:2026-09-01", "--signing-date", "2026-03-01", "--real-gain", "3000000")
    assert r["deduction_total"] == pytest.approx(3000000) and r["tax_deferred_estimate"] == pytest.approx(750000)
    r = run("--mode", "rollover", "--inv", "6000000:2026-09-01", "--signing-date", "2026-03-01", "--real-gain", "9000000")
    assert r["deduction_total"] == pytest.approx(5500000)
    r = run("--mode", "rollover", "--inv", "6000000:2026-09-01:1500000", "--signing-date", "2026-03-01", "--real-gain", "9000000")
    assert r["deduction_total"] == pytest.approx(4000000)


def test_rollover_pool_shared_across_investments():
    r = run("--mode", "rollover", "--inv", "2000000:2026-04-01", "--inv", "2000000:2026-05-01", "--signing-date", "2026-03-01", "--real-gain", "3000000")
    assert r["deduction_total"] == pytest.approx(3000000)


def test_rollover_window_edges():
    base = ["--mode", "rollover", "--signing-date", "2026-03-01", "--real-gain", "3000000"]
    assert run(*base, "--inv", "1000000:2027-03-02")["deduction_total"] == 0
    assert run(*base, "--inv", "1000000:2027-03-01")["deduction_total"] == pytest.approx(1000000)
    assert run(*base, "--inv", "1000000:2025-10-31")["deduction_total"] == 0
    assert run(*base, "--inv", "1000000:2025-11-01")["deduction_total"] == pytest.approx(1000000)


def test_rollover_requires_signing_and_gain():
    r = run("--mode", "rollover", "--inv", "1000000:2026-09-01", ok=False)
    assert r.returncode != 0
