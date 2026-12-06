"""
D02-F05 — שכירים: car-value (תקנות שווי השימוש ברכב 1–2 + הוראת שעה 1), irregular-salary (תקנה 4), wht-card (תקנה 2).
הערכים הצפויים חושבו ידנית מנוסח התקנות (lookup.py car_benefit_regs / car_benefit_temp_regs / payroll_wht_regs), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_car_year_of_registration_uses_original_price():
    # תקנה 1 (1): בשנת הרישום — המחיר המקורי. 300,000 × 2.48% = 7,440 (כבר מכפלה של 10)
    assert run("car-value", "--original-price", "300000", "--reg-year", "2026")["monthly_value"] == 7440


def test_car_price_cap_2026():
    # תקרה 596,860 (תקנה 1): 596,860 × 0.0248 = 14,801.728 → 14,800
    assert run("car-value", "--original-price", "700000", "--reg-year", "2026")["monthly_value"] == 14800


def test_car_price_cap_2025_by_year():
    # תקרה 2025: 583,100 × 0.0248 = 14,460.88 → 14,460
    assert run("car-value", "--original-price", "700000", "--reg-year", "2025", "--year", "2025")["monthly_value"] == 14460


def test_car_electric_reduction_after_rounding():
    # 250,000 × 0.0248 = 6,200; הפחתה חשמלי 1,380 (הוראת שעה 1(ד2)) אחרי העיגול → 4,820
    assert run("car-value", "--original-price", "250000", "--reg-year", "2026", "--type", "electric")["monthly_value"] == 4820


def test_car_plugin_and_hybrid_reductions():
    assert run("car-value", "--price", "250000", "--type", "plugin")["monthly_value"] == 6200 - 1150
    assert run("car-value", "--price", "250000", "--type", "hybrid")["monthly_value"] == 6200 - 580


def test_car_adjustment_difference_above_one_percent():
    # מקורי 200,000; ממוצע 210,000; יחס שערים 1 → משוערך 200,000; הפרש = min(10,000; 10,000) = 10,000 (5% ≥ 1%)
    # מתואם = 1.05 × 210,000 = 220,500; × 0.0248 = 5,468.4 → 5,470
    assert run("car-value", "--original-price", "200000", "--reg-year", "2023", "--index-ratio", "1.05",
               "--avg-price", "210000")["monthly_value"] == 5470


def test_car_adjustment_difference_below_one_percent_ignored():
    # הפרש 1,000 = 0.5% < 1% → 1.05 × 200,000 = 210,000; × 0.0248 = 5,208 → 5,210
    assert run("car-value", "--original-price", "200000", "--reg-year", "2023", "--index-ratio", "1.05",
               "--avg-price", "201000")["monthly_value"] == 5210


def test_car_fx_ratio_zeroes_difference():
    # משוערך = 1.1 × 200,000 = 220,000; (1) = max(0, 215,000−220,000) = 0; (2) = 15,000; הנמוך = 0 → 1.05 × 200,000 = 210,000 → 5,210
    assert run("car-value", "--original-price", "200000", "--reg-year", "2023", "--index-ratio", "1.05",
               "--avg-price", "215000", "--fx-ratio", "1.1")["monthly_value"] == 5210


def test_motorcycle_l3_by_year():
    # תקנה 2(ב): 2026 — 1,070; 2025 — 1,040 (ללא תלות במחיר/שיעור/הפחתות)
    assert run("car-value", "--vehicle", "motorcycle")["monthly_value"] == 1070
    assert run("car-value", "--vehicle", "motorcycle", "--year", "2025")["monthly_value"] == 1040


def test_car_missing_facts_are_asked_not_guessed():
    r = run("car-value", "--original-price", "200000", "--reg-year", "2023")
    assert r["monthly_value"] is None and len(r["needs"]) == 2
    assert run("car-value", "--price", "100000", "--registered-before-2010")["monthly_value"] is None
    assert run("car-value", "--price", "100000", "--year", "2027")["monthly_value"] is None  # תקרת 2027 לא בנוסח


def test_car_green_reduction_other_year_needs_reduction():
    assert run("car-value", "--price", "250000", "--type", "electric", "--year", "2025")["monthly_value"] is None
    assert run("car-value", "--price", "250000", "--type", "electric", "--year", "2025", "--reduction", "1340")["monthly_value"] == 6200 - 1340


def test_existing_car_command_unchanged():
    assert run("car", "--price", "300000")["monthly_value"] == 7440
    assert run("car", "--price", "300000", "--type", "electric")["monthly_value"] == 7440 - 1380


def test_irregular_salary_reg4a():
    # משכורת 15,000, בלתי קבועה 30,000, 2.25 נקודות (2026): מס שנתי על 180,000 = 8,412 + 5,124 + 11,856 = 25,392; זיכוי 2.25×2,904 = 6,534
    # → חודשי 18,858/12 = 1,571.5. על 17,500 (210,000 שנתי): 8,412 + 5,124 + 17,856 = 31,392 − 6,534 = 24,858 → 2,071.5
    # הפרש 500 × 12 = 6,000
    r = run("irregular-salary", "--monthly-salary", "15000", "--irregular", "30000")
    assert r["tax_difference"] == pytest.approx(500)
    assert r["withholding"] == pytest.approx(6000)


def test_irregular_salary_bankrupt_floor_25pct():
    # משכורת 0 ובלתי קבועה 12,000 (1,000 לחודש): 12,000 שנתי: מס 10% = 1,200 < זיכוי 6,534 → 0; רצפה 25% × 12,000 = 3,000
    r = run("irregular-salary", "--monthly-salary", "0", "--irregular", "12000", "--bankrupt")
    assert r["withholding_formula"] == 0 and r["withholding"] == 3000 and r["floor_applied"]


def test_wht_card_dates_reg2():
    # 2(א)(1): המוקדם מבין 7 ימים מתחילת העבודה (1.12 → 8.12) ומקבלת משכורת ראשונה (3.12) → 3.12.2026; 2(ד): שינוי ב-10.12 → 17.12
    r = run("wht-card", "--start-date", "2026-12-01", "--first-salary-date", "2026-12-03", "--change-date", "2026-12-10")
    assert r["מילוי כרטיס עובד ראשון (2(א)(1))"] == "03.12.2026"
    assert r["הודעה על שינוי פרטים (2(ד))"] == "17.12.2026"
