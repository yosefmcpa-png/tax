"""
D05-F05 — calc.py retirement-grant: פטור מענק פרישה/מוות (9(7א)(א),(ב)) + פריסה 8(ג)(3).
הערכים הצפויים חושבו ידנית מנוסח הסעיפים ומלוח 2026 (מדרגות 10/14/20/31/35/47%: 84,120/120,720/228,000/301,200/560,280;
נקודת זיכוי 2,904; 2.25 נקודות = 6,534) — לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


BASE = ["retirement-grant", "--grant", "300000", "--years", "10", "--last-salary", "20000", "--other-income", "150000"]


def test_retirement_exempt_is_lower_of_salary_and_cap_per_year():
    # 9(7א)(א)(1)-(2): min(20,000; 13,750) × 10 = 137,500 ; חייב 162,500
    r = run(*BASE)
    assert r["exempt"] == 137500 and r["taxable"] == 162500 and r["per_year_exempt"] == 13750


def test_retirement_low_salary_binds():
    # משכורת 9,000 < 13,750: 9,000 × 10 = 90,000
    r = run("retirement-grant", "--grant", "300000", "--years", "10", "--last-salary", "9000")
    assert r["exempt"] == 90000 and r["taxable"] == 210000


def test_partial_year_proportional():
    # "חלק יחסי ... בשל עבודה בחלק משנה": 7.5 שנים × 13,750 = 103,125
    r = run("retirement-grant", "--grant", "300000", "--years", "7.5", "--last-salary", "20000")
    assert r["exempt"] == pytest.approx(103125)


def test_grant_below_exemption_is_fully_exempt():
    r = run("retirement-grant", "--grant", "50000", "--years", "10", "--last-salary", "20000")
    assert r["exempt"] == 50000 and r["taxable"] == 0 and r["tax_no_spread"] == 0


def test_death_grant_two_salaries_and_cap():
    # 9(7א)(ב)(1)-(2): min(2×30,000; 27,520) × 10 = 275,200 ; חייב 224,800
    r = run("retirement-grant", "--type", "death", "--grant", "500000", "--years", "10", "--last-salary", "30000")
    assert r["per_year_exempt"] == 27520 and r["exempt"] == 275200 and r["taxable"] == 224800


def test_death_grant_two_salaries_binds():
    # 2 × 10,000 = 20,000 < 27,520 → 200,000 על 10 שנים
    r = run("retirement-grant", "--type", "death", "--grant", "500000", "--years", "10", "--last-salary", "10000")
    assert r["per_year_exempt"] == 20000 and r["exempt"] == 200000


def test_death_cap_2023():
    # (ב)(2): בשנת 2023 — 26,620
    r = run("retirement-grant", "--type", "death", "--grant", "500000", "--years", "10", "--last-salary", "30000", "--year", "2023")
    assert r["per_year_exempt"] == 26620


def test_tax_no_spread_and_spread_hand_computed():
    r = run(*BASE)
    # בסיס (150,000): 8,412 + 5,124 + 5,856 − 6,534 = 12,858
    # ללא פריסה (312,500): 8,412 + 5,124 + 21,456 + 22,692 + 3,955 − 6,534 = 55,105 → 42,247
    assert r["tax_no_spread"] == pytest.approx(42247)
    by = {t["years"]: t["tax"] for t in r["table"]}
    assert by[1] == pytest.approx(42247)
    # 2 שנים: חלק 81,250 → 231,250: 8,412+5,124+21,456+1,007.5−6,534 = 29,465.5 → −12,858 = 16,607.5 ×2 = 33,215
    assert by[2] == pytest.approx(33215)
    # 3 שנים: חלק 54,166.67 → 204,166.67: 8,412+5,124+16,689.33−6,534 = 23,691.33 → −12,858 = 10,833.33 ×3 = 32,500
    assert by[3] == pytest.approx(32500)
    assert r["spread_years"] == 6 and r["max_spread_years"] == 6


def test_spread_years_explicit_and_best():
    r = run(*BASE, "--spread-years", "2")
    assert r["spread_years"] == 2 and r["tax_spread"] == pytest.approx(33215)
    assert r["saving"] == pytest.approx(42247 - 33215)
    assert r["best_spread_years"] == 3 and r["best_tax"] == pytest.approx(32500)


def test_spread_limits():
    # 8(ג)(3): עד 6 שנות מס; מעבר — היתר המנהל (לא מחושב)
    assert run(*BASE, "--spread-years", "7", ok=False).returncode != 0
    # עבודה 3 שנים → לכל היותר 3 חלקים
    r = run("retirement-grant", "--grant", "100000", "--years", "3", "--last-salary", "20000")
    assert r["max_spread_years"] == 3
    assert run("retirement-grant", "--grant", "100000", "--years", "3", "--last-salary", "20000", "--spread-years", "5", ok=False).returncode != 0


def test_discretionary_exempt_is_input_only():
    # פטור עודף של המנהל — רק כקלט; לא מעבר ליתרת המענק
    r = run(*BASE, "--discretionary-exempt", "100000")
    assert r["exempt"] == 237500 and r["taxable"] == 62500
    r2 = run(*BASE, "--discretionary-exempt", "999999")
    assert r2["taxable"] == 0


def test_existing_severance_unchanged():
    r = run("severance", "--grant", "300000", "--years", "10", "--last-salary", "20000")
    assert r["exempt"] == 137500 and r["taxable"] == 162500
