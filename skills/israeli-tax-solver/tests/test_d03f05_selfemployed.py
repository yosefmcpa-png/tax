"""D03-F05 — מקדמות (175/180/190) והוצאות מוגבלות בתקנות. כל ערך חושב ביד מנוסח הסעיף (lookup.py)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_advances_installments():          # 175(א): 10% × 80,000 = 8,000, עשרה תשלומים = 80,000
    r = run("advances", "--base-tax", "80000")
    assert r["installment"] == 8000 and r["installments"] == 10 and r["total"] == 80000


def test_advances_increase_threshold_20pct():   # 180(ב)(2): סף = min(20%×80,000=16,000; 500,000)=16,000
    r = run("advances", "--base-tax", "80000", "--expected-tax", "96000")
    assert r["increase_threshold"] == 16000 and r["increase_possible"] is True      # פער 16,000 = הסף (לפחות)
    assert run("advances", "--base-tax", "80000", "--expected-tax", "95999")["increase_possible"] is False


def test_advances_increase_threshold_500k():    # 180(ב)(2): 20%×10,000,000=2,000,000 > 500,000 → הסף 500,000
    r = run("advances", "--base-tax", "10000000", "--expected-tax", "10500000")
    assert r["increase_threshold"] == 500000 and r["increase_possible"] is True


def test_advances_late_over_7_days():      # 190(א)(1)(א): "יותר משבעה ימים"
    assert run("advances", "--base-tax", "1000", "--days-late", "7")["late_penalty_applies"] is False
    assert run("advances", "--base-tax", "1000", "--days-late", "8")["late_penalty_applies"] is True


def test_advances_missing_base_tax_asks_not_guesses():
    assert len(run("advances")["missing"]) >= 2


def test_expenses_refreshments_and_gifts():   # 2(1): 80%×1,000=800; 2(4): min(300,240)+min(200,240)=440
    r = run("expenses", "--refreshments", "1000", "--gift", "300", "--gift", "200")
    assert r["refreshments"] == 800 and r["gifts"] == 440


@pytest.mark.parametrize("e,expected", [(2000, 1000), (5000, 3620)])   # 2ב(ג)(1): לא יותר min(1,380; E/2)
def test_expenses_mobile(e, expected):
    assert run("expenses", "--mobile", str(e))["mobile"] == expected


def test_expenses_mobile_employment_income():   # 2ב(ג)(3)
    assert run("expenses", "--mobile", "3000", "--mobile-employment")["mobile"] == 0


def test_expenses_landline():
    assert run("expenses", "--landline", "5000")["landline"] == 0                                   # 2ב(א): בלי "עיקר עסק" — אין ניכוי
    assert run("expenses", "--landline", "5000", "--home-main-business")["landline"] == 2300        # (א)(1): min(4,000; 5,000−2,700)
    assert run("expenses", "--landline", "3000", "--home-main-business")["landline"] == 300         # min(2,400; 300)
    assert run("expenses", "--landline", "30000", "--home-main-business")["landline"] == 24700      # (א)(2): 30,000−5,300
    assert run("expenses", "--landline", "5000", "--home-main-business", "--landline-months", "6")["landline"] == 1150  # (א1): k=½ מכפיל גם הוצאות: min(2,000; 2,500−1,350)


def test_expenses_car():                    # תקנות רכב 2: max(E−U; rate×E)
    assert run("expenses", "--car-expenses", "40000", "--usage-value", "12000")["car"] == 28000    # 28,000 > 18,000
    assert run("expenses", "--car-expenses", "40000", "--usage-value", "30000")["car"] == 18000    # 10,000 < 45%×40,000
    assert run("expenses", "--car-expenses", "40000", "--usage-value", "30000", "--car-type", "taxi")["car"] == 36000  # 90%
