"""
D17-F05 — calc.py vat-amount / vat-report / vat-input (חוק מע"מ 1, 2, 7, 38, 41, 47א, 67, 67א, 69א).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py vat <סעיף>), לא דרך calc.py:
  vat-amount: 1,000 נטו ב-1.3.2026 ב-18% -> מע"מ 180, כולל 1,180. 1,180 כולל -> נטו 1,000. 1,000 ב-1.6.2024 ב-17% -> 170.
  vat-report (לוח 2026: 19.9 שבת, 23.9 רביעי, 27.9 ראשון):
    מחזור 600,000 > 500,000 (69א(ז)(1)) -> דיווח מפורט, 23 ימים (67א(ד)(1)): סוף 31.8.2026 + 23 = 23.9.2026 (רביעי).
    ימי מנוחה בהזנה בלבד (בדיקה היפותטית): 21.9 ו-22.9 + שבת 19.9 = 3 בחמשת הימים 18-22.9 -> 67א(ה): רצף מסתיים 22.9;
    ימי חול: 23.9 (1), 24.9 (2), 25.9 שישי (3), 26.9 שבת, 27.9 ראשון (4) -> 27.9.2026.  אם שישי אינו "יום חול": 23,24,27,28 -> 28.9.
    מחזור 400,000, סוף 31.10.2026 -> 67(ב): +15 = 15.11.2026 (ראשון); 14.11 שבת בלבד בחלון -> אין דחייה.
    הנה"ח כפולה בלי קשר למחזור -> מפורט (69א(ז)(1)).
  vat-input: חשבונית 10.2.2026, 8,000 נטו (סף ינואר-מאי 2026: 10,000 -> מתחת); מועד אחרון 10.8.2026; ניכוי 1.9.2026 -> באיחור.
    חשבונית 15.7.2026, 6,000 (סף 5,000 מ-6/2026) ללא מספר הקצאה -> חסום; עם מספר ושימוש חייב, ניכוי 1.12.2026 (מועד אחרון 15.1.2027) -> מותר.
    חשבונית 31.8.2026 -> 6 חודשים -> 28.2.2027 (פברואר 2027 בן 28 ימים).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_vat_amount_net_and_gross_2026():
    r = run("vat-amount", "--amount", "1000", "--charge-date", "2026-03-01")
    assert (r["rate"], r["vat"], r["gross"]) == (0.18, 180.0, 1180.0)
    r = run("vat-amount", "--amount", "1180", "--basis", "gross", "--charge-date", "2026-03-01")
    assert (r["net"], r["vat"]) == (1000.0, 180.0)


def test_vat_amount_rate_by_charge_date_2024():
    r = run("vat-amount", "--amount", "1000", "--charge-date", "2024-06-01")
    assert r["rate"] == 0.17 and r["vat"] == 170.0
    assert any("סוג העסקה" in m for m in r["missing_facts"])


def test_vat_report_detailed_23_days_and_postponement():
    r = run("vat-report", "--turnover", "600000", "--period-end", "2026-08-31", "--rest-days", "2026-09-21,2026-09-22")
    assert r["detailed_reporting"] and r["due_days"] == 23
    assert r["due_raw"] == "2026-09-23"
    assert r["postponed_67b1"] and r["due_after_postponement"] == "2026-09-27"
    assert r["due_if_friday_not_chol"] == "2026-09-28"
    assert r["conservative_due"] == "2026-09-23"


def test_vat_report_regular_15_days_no_postponement():
    r = run("vat-report", "--turnover", "400000", "--period-end", "2026-10-31")
    assert not r["detailed_reporting"] and r["due_days"] == 15
    assert r["due_raw"] == "2026-11-15" and not r["postponed_67b1"]
    assert any("חגים" in m for m in r["missing_facts"])


def test_vat_report_double_entry_forces_detailed():
    r = run("vat-report", "--turnover", "100000", "--period-end", "2026-10-31", "--double-entry")
    assert r["detailed_reporting"] and r["due_raw"] == "2026-11-23"   # 31.10 + 23 ימים


def test_vat_report_rejects_period_before_threshold_change():
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "vat-report", "--turnover", "1", "--period-end", "2025-06-30"],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode != 0


def test_vat_input_late_claim_38a():
    r = run("vat-input", "--invoice-date", "2026-02-10", "--net-amount", "8000", "--claim-date", "2026-09-01", "--taxable-use")
    assert r["deadline_38a"] == "2026-08-10" and r["late"] is True
    assert r["allocation_threshold"] == 10000 and r["over_threshold"] is False


def test_vat_input_allocation_number_blocks_and_ok():
    base = ["vat-input", "--invoice-date", "2026-07-15", "--net-amount", "6000", "--claim-date", "2026-12-01", "--taxable-use"]
    r = run(*base, "--no-allocation-number")
    assert r["allocation_threshold"] == 5000 and r["over_threshold"] and r["blockers"]
    r = run(*base, "--allocation-number")
    assert not r["blockers"] and not r["missing_facts"] and r["deadline_38a"] == "2027-01-15"
    r = run(*base)   # בלי תשובה על מספר הקצאה — שואלים ולא מנחשים
    assert any("מספר הקצאה" in m for m in r["missing_facts"])


def test_vat_input_month_end_clamp():
    r = run("vat-input", "--invoice-date", "2026-08-31", "--net-amount", "100", "--taxable-use")
    assert r["deadline_38a"] == "2027-02-28"
