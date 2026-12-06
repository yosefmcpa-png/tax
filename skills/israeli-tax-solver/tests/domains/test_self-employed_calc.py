"""D03-F06 — ביקורת מחשבונים: עצמאים (מקדמות 174-181/190, הוצאות מוגבלות בתקנות).
כל ערך צפוי חושב ביד מנוסח החוק (lookup.py), לא דרך calc.py. בדיקות xfail(strict) = באג אמיתי מדווח ב-agents/out/D03/F06-report.md."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _proc(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = _proc(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def md(*args) -> str:
    r = _proc(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return r.stdout


# ── מקדמות ──────────────────────────────────────────────────────────────
def test_advances_ten_installments_sum_to_base_tax():
    # 175(א): 10 מקדמות × 10% = 100% מהמס לשנה הקובעת. 250,000 → 25,000 × 10
    r = run("advances", "--base-tax", "250000")
    assert r["installment"] == 25000 and r["installments"] == 10 and r["total"] == 250000


def test_advances_dates_feb_to_nov_on_15th():
    # 175(א): "ביום החמישה עשר של כל אחד מעשרת החדשים פברואר עד נובמבר" — לא ינואר ולא דצמבר
    out = md("advances", "--base-tax", "100000", "--year", "2027")
    for m in range(2, 12):
        assert f"15.{m:02d}.2027" in out
    assert "15.01.2027" not in out and "15.12.2027" not in out


def test_advances_threshold_equal_20pct_and_500k_boundary():
    # 180(ב)(2): הנמוך מבין 20% ל-500,000. מס בסיס 2,500,000 → 20% = 500,000 בדיוק (שני הצדדים שווים)
    r = run("advances", "--base-tax", "2500000", "--expected-tax", "3000000")
    assert r["increase_threshold"] == 500000 and r["increase_possible"] is True      # פער 500,000 = "לפחות"
    assert run("advances", "--base-tax", "2500000", "--expected-tax", "2999999")["increase_possible"] is False


def test_advances_threshold_capped_at_500k_for_large_base():
    # 180(ב)(2): בסיס 5,000,000 → 20% = 1,000,000; הנמוך = 500,000
    r = run("advances", "--base-tax", "5000000", "--expected-tax", "5500000")
    assert r["increase_threshold"] == 500000 and r["increase_possible"] is True
    assert run("advances", "--base-tax", "5000000", "--expected-tax", "5499999")["increase_possible"] is False


def test_advances_expected_equal_or_below_base_no_increase():
    # 180(ב)(2) דורש עלייה; פער 0 או שלילי — אין עילה. פער שלילי מפנה ל-180(א) (הקטנה)
    assert run("advances", "--base-tax", "100000", "--expected-tax", "100000")["increase_possible"] is False
    r = run("advances", "--base-tax", "100000", "--expected-tax", "50000")
    assert r["gap"] == -50000 and r["increase_possible"] is False
    assert "180(א)" in md("advances", "--base-tax", "100000", "--expected-tax", "50000")


@pytest.mark.parametrize("days,expected", [(0, False), (7, False), (7.5, True), (8, True)])
def test_advances_late_penalty_strictly_more_than_seven_days(days, expected):
    # 190(א)(1)(א): "פיגר יותר משבעה ימים" — 7 בדיוק: אין קנס; 7.5 > 7: יש
    assert run("advances", "--base-tax", "1000", "--days-late", str(days))["late_penalty_applies"] is expected


def test_advances_zero_base_tax_gives_zero_installments():
    # 175(א): 10% × 0 = 0; לא קורס
    r = run("advances", "--base-tax", "0")
    assert r["installment"] == 0 and r["total"] == 0 and r["installments"] == 10


def test_advances_missing_base_tax_with_other_args_still_asks():
    # 174/181: בלי מס שנה קובעת אין מקדמה — שואלים ולא מנחשים
    r = run("advances", "--expected-tax", "100000")
    assert "missing" in r and "installment" not in r


@pytest.mark.parametrize("args", [("advances", "--base-tax", "-1"), ("expenses", "--gift", "-5"),
                                  ("expenses", "--mobile", "-1"), ("expenses",)])
def test_negative_or_empty_input_rejected(args):
    # קלט שלילי / בלי פריט — כשל מפורש ולא תוצאה שקטה
    assert _proc(*args).returncode != 0


# ── הוצאות מוגבלות ──────────────────────────────────────────────────────
def test_expenses_refreshments_80pct():
    # תקנה 2(1): 80% — 12,345 × 0.8 = 9,876
    assert run("expenses", "--refreshments", "12345")["refreshments"] == pytest.approx(9876)
    assert run("expenses", "--refreshments", "0")["refreshments"] == 0


def test_expenses_gift_cap_boundary_240():
    # תקנה 2(4) (2024–2027): 240 לשנה לאדם. 240 → 240; 240.01 → 240; 239 → 239; 0 → 0
    r = run("expenses", "--gift", "240", "--gift", "240.01", "--gift", "239", "--gift", "0")
    assert r["gifts"] == pytest.approx(240 + 240 + 239 + 0)


@pytest.mark.parametrize("e,expected", [(0, 0), (100, 50), (2759, 1379.5), (2760, 1380), (2761, 1381)])
def test_expenses_mobile_min_half_or_1380(e, expected):
    # תקנה 2ב(ג)(1): לא מותר הנמוך מבין 1,380 למחצית. e=2760: מחצית=1,380 (שווים). e=2761: 1,380 → 2761−1380
    assert run("expenses", "--mobile", str(e))["mobile"] == pytest.approx(expected)


@pytest.mark.parametrize("e,expected", [
    (2700, 0),            # (א)(1): min(0.8×2,700=2,160; 2,700−2,700=0) = 0
    (2701, 1),            # min(2,160.8; 1) = 1
    (13500, 10800),       # min(10,800; 10,800) — שוויון בין 80% לעודף
    (26600, 21280),       # בדיוק התקרה: "שאינו עולה על" → (א)(1): min(21,280; 23,900)
    (26601, 21301),       # מעל התקרה → (א)(2): 26,601 − 5,300
])
def test_expenses_landline_thresholds(e, expected):
    # תקנה 2ב(א) (2024–2027): 26,600 / 2,700 / 5,300
    assert run("expenses", "--landline", str(e), "--home-main-business")["landline"] == pytest.approx(expected)


def test_expenses_landline_without_main_business_is_zero_even_if_huge():
    # תקנה 2ב(א): ברירת מחדל — לא יותרו בניכוי
    assert run("expenses", "--landline", "100000")["landline"] == 0


@pytest.mark.parametrize("ctype,rate", [("regular", 0.45), ("l3", 0.25), ("taxi", 0.90), ("tour", 0.80),
                                         ("driving", 0.775), ("driving-auto", 0.68)])
def test_expenses_car_rate_floor_when_usage_value_high(ctype, rate):
    # תקנות רכב 2(1),(1א),(1ב),(1ג),(1ד): הגבוה מבין (הוצאות − שווי שימוש) לשיעור×הוצאות.
    # E=10,000, שווי=9,000 → E−U=1,000 < rate×E בכל הסוגים
    assert run("expenses", "--car-expenses", "10000", "--usage-value", "9000", "--car-type", ctype)["car"] == pytest.approx(rate * 10000)


def test_expenses_car_usage_branch_wins_and_usage_above_expenses():
    # (1): E=10,000, U=1,000 → max(9,000; 4,500)=9,000. U>E: E−U שלילי → 45%×E=4,500
    assert run("expenses", "--car-expenses", "10000", "--usage-value", "1000")["car"] == 9000
    assert run("expenses", "--car-expenses", "10000", "--usage-value", "20000")["car"] == pytest.approx(4500)


def test_expenses_year_warning_outside_2024_2027():
    # הסכומים בתקנות 2(4), 2ב(א), 2ב(ג) נקובים ל-2024–2027 בלבד (2023: 230/25,700/2,600; ראו נוסח)
    assert "⚠️" in md("expenses", "--gift", "100", "--year", "2023")
    assert "⚠️" not in md("expenses", "--gift", "100", "--year", "2025")


# ── באגים אמיתיים (xfail strict — ראו F06-report.md) ─────────────────────
def test_bug_landline_zero_months_should_allow_nothing():
    # 2ב(א1): שיעור שימוש = 0/12 = 0; הוצאות × 0 = 0 → ניכוי 0
    assert run("expenses", "--landline", "5000", "--home-main-business", "--landline-months", "0")["landline"] == 0


def test_bug_landline_partial_year_scales_expenses_too():
    # 6 חודשים → k=½. הוצאות 30,000 → 15,000; תקרה 13,300; 15,000 > 13,300 → (א)(2): 15,000 − 5,300×½ = 12,350
    assert run("expenses", "--landline", "30000", "--home-main-business", "--landline-months", "6")["landline"] == 12350


def test_bug_landline_months_over_12_rejected():
    assert _proc("expenses", "--landline", "5000", "--home-main-business", "--landline-months", "13").returncode != 0
