"""
D02-F06 — שכירים: הכנסת עבודה, הטבות, שווי רכב ותיאום מס.
כל ערך צפוי מחושב ידנית מנוסח החוק (lookup.py), לא דרך calc.py.
מקורות: פקודה 2(2), 3(ט), 33א, 34, 36, 36א, 121, 121ב; תקנות שווי השימוש ברכב 1-2 ותקנות הוראת שעה 1(ג1),(ד1),(ד2),(ה).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = _raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def tax(income, year=None, cp=0, extra=()):
    a = ["income-tax", "--income", str(income), "--credit-points", str(cp), *extra]
    if year:
        a += ["--year", str(year)]
    return run(*a)


# ── מדרגות 121(ב)(1) לפי שנה: מס מצטבר בסוף כל מדרגה (חישוב ידני) ─────────────
# 2026-2027: 84,120→8,412 | 120,720→13,536 | 228,000→34,992 | 301,200→57,684 | 560,280→148,362
@pytest.mark.parametrize("income,expected", [
    (84120, 8412.0), (120720, 13536.0), (228000, 34992.0), (301200, 57684.0), (560280, 148362.0),
])
def test_121b1_bracket_boundaries_2026(income, expected):
    # 121(ב)(1): הכנסה מיגיעה אישית, טבלת 2026–2027 (הסכומים מתואמים)
    assert tax(income, 2026)["gross_tax"] == pytest.approx(expected)


def test_121_one_shekel_above_boundary_2026():
    # 121(ב)(1)(ג): מעל 228,000 — 31% על השקל הראשון
    assert tax(228001, 2026)["gross_tax"] == pytest.approx(34992.31)


# 2024-2025: 193,800→28,152 | 269,280→51,550.8 | 560,280→153,400.8
@pytest.mark.parametrize("year", [2024, 2025])
def test_121_brackets_2024_2025_differ_from_2026(year):
    # 121 טבלת 2024–2025: 20% עד 193,800; 31% עד 269,280
    assert tax(193800, year)["gross_tax"] == pytest.approx(28152.0)
    assert tax(269280, year)["gross_tax"] == pytest.approx(51550.8)
    assert tax(560280, year)["gross_tax"] == pytest.approx(153400.8)


def test_121_same_income_2025_vs_2026_difference():
    # הכנסה 300,000: 2025 = 51,550.8 + 0.35*30,720 = 62,302.8 ; 2026 = 57,684 - 0.31*1,200 = 57,312
    assert tax(300000, 2025)["gross_tax"] == pytest.approx(62302.8)
    assert tax(300000, 2026)["gross_tax"] == pytest.approx(57312.0)


def test_121_brackets_2023():
    # 121 טבלת 2023: 81,480/116,760/187,440/260,520/542,160 → מס מצטבר 8,148 / 13,087.2 / 27,223.2 / 49,878 / 148,452
    for inc, exp in [(81480, 8148.0), (116760, 13087.2), (187440, 27223.2), (260520, 49878.0), (542160, 148452.0)]:
        assert tax(inc, 2023)["gross_tax"] == pytest.approx(exp)


def test_121_top_bracket_47_percent_2026():
    # מעל 560,280: 47% — הכנסה 600,000: 148,362 + 0.47*39,720 = 167,030.4
    assert tax(600000, 2026)["gross_tax"] == pytest.approx(167030.4)


def test_121_year_2027_equals_2026():
    # 121(א),(ב)(1): "הסכומים מתואמים לשנים 2026–2027"
    assert tax(250000, 2027)["gross_tax"] == tax(250000, 2026)["gross_tax"]


def test_121_year_before_2023_rejected():
    # אין נתוני מדרגות לשנת 2022 בספרייה — חייב להיכשל בהודעה ולא לחשב בשקט לפי שנה אחרת
    r = _raw("income-tax", "--income", "100000", "--year", "2022")
    assert r.returncode != 0 and "2022" in (r.stderr + r.stdout)


# ── נקודות זיכוי 33א, 34, 36, 36א ─────────────────────────────────────────────
def test_33a_credit_point_value_by_year():
    # 33א: נקודת זיכוי — 2023: 2,820; 2024–2027: 2,904 ; גבר תושב = 34 (2) + 36 (1/4) = 2.25
    assert run("credit-points", "--resident", "--year", "2023")["total_value"] == pytest.approx(2.25 * 2820)
    assert run("credit-points", "--resident", "--year", "2024")["total_value"] == pytest.approx(2.25 * 2904)
    assert run("credit-points", "--resident", "--year", "2027")["total_value"] == pytest.approx(2.25 * 2904)


def test_36a_woman_adds_half_point():
    # 36א: אישה — 1/2 נקודה ⇒ 2 + 0.25 + 0.5 = 2.75 נקודות
    r = run("credit-points", "--resident", "--woman")
    assert r["total_points"] == pytest.approx(2.75)
    assert r["total_value"] == pytest.approx(2.75 * 2904)


def test_credit_points_non_resident_zero():
    # 34, 36: מוענקות ליחיד תושב ישראל בלבד — בלי --resident אין נקודות
    assert run("credit-points")["total_points"] == 0


def test_33a_credits_do_not_refund_below_zero_tax():
    # 33א "המקוזז כנגד המס": הכנסה 20,000 → מס 2,000 ; זיכוי 2.25*2,904 = 6,534 > מס ⇒ מס 0 (לא שלילי)
    r = tax(20000, 2026, cp=2.25)
    assert r["gross_tax"] == pytest.approx(2000.0)
    assert r["tax_after_credits"] == 0 and r["total_tax"] == 0


def test_net_tax_with_credits_2026():
    # הכנסה 120,000: 8,412 + 0.14*35,880 = 13,435.2 ; פחות 6,534 = 6,901.2
    assert tax(120000, 2026, cp=2.25)["tax_after_credits"] == pytest.approx(6901.2)


def test_monthly_flag_annualizes_x12():
    # הכנסה חודשית 10,000 = 120,000 לשנה (121(ב)(1)) ⇒ 13,435.2
    r = run("income-tax", "--income", "10000", "--monthly", "--credit-points", "0")
    assert r["income"] == 120000 and r["gross_tax"] == pytest.approx(13435.2)


def test_zero_income_zero_tax_no_division_error():
    r = tax(0, 2026, cp=2.25)
    assert r["total_tax"] == 0 and r["effective_rate"] == 0


def test_negative_income_rejected():
    # קלט שלילי נדחה ב-CLI
    assert _raw("income-tax", "--income", "-1").returncode != 0
    assert _raw("car", "--price", "-1").returncode != 0


# ── מס יסף 121ב ───────────────────────────────────────────────────────────────
def test_121b_surtax_at_threshold_zero_and_above():
    # 121ב(א): סף 721,560 (2024–2027). בדיוק בסף — 0; 100,000 מעל הסף — 3,000
    assert tax(721560, 2026)["surtax"]["general"] == 0
    assert tax(821560, 2026)["surtax"]["general"] == pytest.approx(3000.0)


def test_121b_surtax_threshold_2023():
    # 121ב(א): בשנת 2023 — 698,280 ; 798,280 ⇒ 3,000
    assert tax(698280, 2023)["surtax"]["general"] == 0
    assert tax(798280, 2023)["surtax"]["general"] == pytest.approx(3000.0)


def test_total_tax_800k_2026_with_surtax():
    # 148,362 + 0.47*239,720 (=112,668.4) = 261,030.4 ; זיכוי 6,534 ; יסף 0.03*78,440 = 2,353.2 ⇒ 256,849.6
    assert tax(800000, 2026, cp=2.25)["total_tax"] == pytest.approx(256849.6)


# ── שווי שימוש ברכב: תקנות 1-2 ───────────────────────────────────────────────
def car(price, typ="regular", year=None):
    a = ["car", "--price", str(price), "--type", typ]
    if year:
        a += ["--year", str(year)]
    return run(*a)["monthly_value"]


def test_car_reg2a_rate_248_rounded_to_10():
    # תקנה 2(א)(7): 2.48% ; 300,000*0.0248 = 7,440 (כבר מכפלת 10)
    assert car(300000) == 7440
    # 301,000*0.0248 = 7,464.8 → הקרוב למכפלת 10 = 7,460
    assert car(301000) == 7460


def test_car_reg1_price_cap_2026():
    # תקנה 1 "המחיר המתואם לצרכן": תקרה 596,860 בשנת 2026 ⇒ 596,860*0.0248 = 14,802.13 → 14,800 ; מחיר גבוה יותר זהה
    assert car(596860) == 14800
    assert car(2_000_000) == 14800


def test_car_reg1_cap_one_shekel_above():
    # 596,861 לא מעל התקרה בפועל — תוצאה זהה (בדיקת רציפות בגבול)
    assert car(596861) == 14800


@pytest.mark.parametrize("typ,reduction", [("hybrid", 580), ("plugin", 1150), ("electric", 1380)])
def test_car_temp_regs_green_reductions_2026(typ, reduction):
    # הוראת שעה: (ג1) היברידי 580 ; (ד1) פלאג-אין 1,150 ; (ד2) חשמלי 1,380 — מופחת אחרי העיגול (2(א) "אחרי מכפלה של 10")
    assert car(300000, typ) == 7440 - reduction


def test_car_green_reduction_never_negative():
    # מחיר 50,000: 1,240 − 1,380 ⇒ אין שווי שלילי
    assert car(50000, "electric") == 0


def test_car_zero_price_zero_value():
    assert car(0) == 0


def test_car_marginal_tax_is_value_times_rate():
    # מס חודשי = 7,440 * 0.47
    r = run("car", "--price", "300000", "--marginal-rate", "0.47")
    assert r["monthly_tax"] == pytest.approx(7440 * 0.47)


# ── באגים שתוקנו (תקרת מחיר לפי שנה) ──────────────
def test_car_cap_2025_uses_2025_cap():
    # 583,100*0.0248 = 14,460.88 → 14,460 (תקרת 2025 לפי תקנה 1)
    assert car(700000, year=2025) == 14460


def test_car_cap_2024_uses_2024_cap():
    # 563,790*0.0248 = 13,982.0 → 13,980
    assert car(700000, year=2024) == 13980


# ── נתוני הטבות בנתונים מול נוסח החוק (2(2), 3(ט)) ────────────────────────────
def _lookup(*a):
    return subprocess.run([sys.executable, str(SCRIPTS / "lookup.py"), *a], capture_output=True, text=True, timeout=30).stdout


def test_data_employment_benefit_constants_match_statute():
    # 3(ט): תקרת הלוואה 2023: 8,400 ; 2024–2027: 8,640. 2(2): טלפון נייד 115 בשנים 2023–2027
    d = json.loads((SCRIPTS / "tax_data.json").read_text(encoding="utf-8"))["employment_benefits"]
    s3, s2 = _lookup("ordinance", "3"), _lookup("ordinance", "2")
    assert d["loan_benefit_ceiling_by_year"]["2023"] == 8400 and "בשנת 2023, 8,400" in s3
    assert d["loan_benefit_ceiling_by_year"]["2026"] == 8640 and "בשנים 2024–2027, 8,640" in s3
    assert d["mobile_phone_benefit_cap_monthly"] == 115 and "בשנים 2023–2027, 115" in s2


def test_data_car_constants_match_regs():
    # תקנה 1 (תקרות 2024/2025/2026) ותקנה 2(ב) (אופנוע 1,010/1,040/1,070)
    d = json.loads((SCRIPTS / "tax_data.json").read_text(encoding="utf-8"))["car_benefit"]
    r1 = _lookup("car_benefit_regs", "1")
    for y, v in (("2024", "563,790"), ("2025", "583,100"), ("2026", "596,860")):
        assert f"{int(v.replace(',', '')):,}" == v and v in r1 and d["price_cap_by_year"][y] == int(v.replace(",", ""))
    r2 = _lookup("car_benefit_regs", "2")
    for y, v in (("2024", 1010), ("2025", 1040), ("2026", 1070)):
        assert d["motorcycle_monthly_by_year"][y] == v and f"{v:,}" in r2
