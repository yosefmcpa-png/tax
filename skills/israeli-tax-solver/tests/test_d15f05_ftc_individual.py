"""
D15-F05 — calc.py ftc-individual: זיכוי ממס זר ליחיד, תקרה לפי סל (199, 200(ב), 201(א), 204, 205א, 207ב).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 199|204|205א|207ב), לא דרך calc.py:
  מס על 300,000 ב-2026: 84,120×10% + 36,600×14% + 107,280×20% + 72,000×31% = 57,312; פחות 2.25 נק' × 2,904 = 6,534 -> 50,778
  1. הכנסת חוץ רגילה 60,000 מתוך 300,000: יחס 0.2; תקרה 204(ג) = 0.2 × 50,778 = 10,155.60.
     מס זר 12,000 -> זיכוי 10,155.60; עודף חדש 1,844.40; נטו 50,778 - 10,155.60 = 40,622.40
  2. מס זר 8,000 + עודף קודם מוצמד 5,000: זיכוי שוטף 8,000; מרווח תקרה 2,155.60 -> ניצול עודף 2,155.60; יתרת עודף 2,844.40
  3. שיעור מיוחד 204(ב): 40,000 ב-25% -> תקרה 10,000; מס זר 12,000 -> זיכוי 10,000, עודף 2,000; מס זר 8,000 -> זיכוי 8,000, אין עודף
  4. 200(ב) לא תושב / 201(א) הכנסה פטורה -> אפס זיכוי. 207ב: 30 חודשים -> אין זיכוי בשנה
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
BASE = ["ftc-individual", "--ordinary-income", "300000", "--foreign-ordinary", "60000"]


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_cap_by_income_ratio_204c():
    r = run(*BASE, "--foreign-tax", "12000")
    assert r["il_tax_on_ordinary"] == pytest.approx(50778)
    assert r["ordinary_cap"] == pytest.approx(10155.6)
    assert r["ordinary_credit_current"] == pytest.approx(10155.6)
    assert r["ordinary_excess_new"] == pytest.approx(1844.4)
    assert r["net_il_tax_ordinary"] == pytest.approx(40622.4)


def test_carryforward_used_within_cap_205a():
    r = run(*BASE, "--foreign-tax", "8000", "--carry-forward", "5000")
    assert r["ordinary_credit_current"] == pytest.approx(8000)
    assert r["ordinary_credit_carry"] == pytest.approx(2155.6)
    assert r["ordinary_carry_left"] == pytest.approx(2844.4)
    assert r["ordinary_excess_new"] == 0


def test_special_rate_cap_204b():
    r = run(*BASE, "--foreign-tax", "0", "--special-income", "40000", "--special-rate", "0.25", "--special-foreign-tax", "12000")
    assert r["special_cap"] == pytest.approx(10000)
    assert r["special_credit_current"] == pytest.approx(10000)
    assert r["special_excess_new"] == pytest.approx(2000)
    r = run(*BASE, "--foreign-tax", "0", "--special-income", "40000", "--special-rate", "0.25", "--special-foreign-tax", "8000")
    assert r["special_credit_current"] == pytest.approx(8000) and r["special_excess_new"] == 0


@pytest.mark.parametrize("flag", ["--non-resident", "--exempt"])
def test_no_credit_non_resident_or_exempt(flag):
    r = run(*BASE, "--foreign-tax", "12000", flag)
    assert r["total_credit"] == 0 and r["blocked"]


def test_late_payment_207b():
    r = run(*BASE, "--foreign-tax", "12000", "--lag-months", "30")
    assert r["total_credit"] == 0 and r["paid_late"] is True
    assert run(*BASE, "--foreign-tax", "12000", "--lag-months", "24")["paid_late"] is False


def test_existing_ftc_commands_unchanged():
    r = run("ftc", "--foreign-income", "100000", "--foreign-tax", "30000", "--israeli-rate", "0.25")
    assert r["credit"] == pytest.approx(25000)
