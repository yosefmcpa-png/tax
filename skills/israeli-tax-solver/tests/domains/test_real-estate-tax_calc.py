"""
D19-F06 — מבקר מחשבונים: מיסוי מקרקעין (שבח, רכישה, חישוב לינארי, השגה/ערר).
הערכים הצפויים חושבו ידנית מנוסח החוק/התקנות (lookup.py realestate / purchase_tax_regs), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def run_raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = run_raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def ptax(price, kind="single", date="2026-06-01", *extra):
    return run("purchase-tax", "--price", str(price), "--type", kind, "--date", date, *extra)["tax"]


def special(kind, price, date="2026-06-01", *extra):
    return run("purchase-tax-special", "--kind", kind, "--price", str(price), "--date", date, *extra)


def shevach(*extra, **kw):
    a = ["shevach", "--no-auto-cpi", "--sale-price", str(kw["sale"]), "--purchase-price", str(kw["buy"]),
         "--purchase-date", kw["pd"], "--sale-date", kw["sd"]]
    return run(*a, *extra)


# ───────────────────────── מס רכישה — דירה יחידה, 9(ג1ג)(3) ─────────────────────────
def test_single_apt_bracket_boundaries_2026():
    # 9(ג1ג)(3)(א)-(ה) נקוב 2025–2027: 0% עד 1,978,745; 3.5% עד 2,347,040; 5% עד 6,055,070; 8% עד 20,183,565; 10% מעל
    assert ptax(1_978_745) == 0
    assert ptax(1_978_746) == pytest.approx(0.035)
    assert ptax(2_347_040) == pytest.approx(368_295 * 0.035)                      # 12,890.325
    assert ptax(6_055_070) == pytest.approx(12_890.325 + 3_708_030 * 0.05)        # 198,291.825
    assert ptax(20_183_565) == pytest.approx(198_291.825 + 14_128_495 * 0.08)     # 1,328,571.425
    assert ptax(25_000_000) == pytest.approx(1_328_571.425 + 4_816_435 * 0.10)    # 1,810,214.925


def test_single_apt_zero_price_and_negative_rejected():
    # 9(ג1ג)(3)(א) — מחיר 0 → מס 0; קלט שלילי נדחה ע"י ה-CLI
    assert ptax(0) == 0
    assert run_raw("purchase-tax", "--price", "-1", "--date", "2026-06-01").returncode != 0


def test_single_apt_history_2022_2023_amounts():
    # 9(ג1ג)(3) — עמודות "מתואם ל־2022" / "מתואם ל־2023": תקרת 3.5% = 2,141,605 / 2,276,360
    assert ptax(2_141_605, "single", "2022-06-01") == pytest.approx((2_141_605 - 1_805_545) * 0.035)   # 11,762.1
    assert ptax(2_276_360, "single", "2023-06-01") == pytest.approx((2_276_360 - 1_919_155) * 0.035)   # 12,502.175


def test_single_apt_period_year_boundary_jan_15_16():
    # 9(ג1ג)(3): "לכל שנת מס החל מ־16 בינואר וכלה ב־15 בינואר בשנה העוקבת" — 15.1.2023 עוד בתקופת 2022, 16.1.2023 כבר 2023
    assert ptax(2_141_605, "single", "2023-01-15") == pytest.approx((2_141_605 - 1_805_545) * 0.035)   # עמודת 2022
    assert ptax(2_141_605, "single", "2023-01-16") == pytest.approx((2_141_605 - 1_919_155) * 0.035)   # עמודת 2023 = 7,785.75


def test_single_apt_date_format_dmy_equals_iso():
    assert ptax(3_000_000, "single", "01.06.2026") == ptax(3_000_000, "single", "2026-06-01")


# ───────────────────────── דירה נוספת — 9(ג1ו) מול 9(ג1ג)(1) ─────────────────────────
def test_additional_apt_temporary_scale_until_2026_12_31():
    # 9(ג1ו)(1): 8% עד 6,055,070 ו-10% מעל (הוארכה עד 31.12.2026)
    assert ptax(3_000_000, "additional", "2026-12-31") == pytest.approx(240_000)
    assert ptax(7_000_000, "additional", "2026-12-31") == pytest.approx(6_055_070 * 0.08 + 944_930 * 0.10)  # 578,898.6


def test_additional_apt_permanent_scale_from_2027_01_01():
    # 9(ג1ג)(1): 5% עד 1,465,800; 6% עד 4,397,380 (ללא צו הארכה)
    assert ptax(3_000_000, "additional", "2027-01-01") == pytest.approx(1_465_800 * 0.05 + 1_534_200 * 0.06)  # 165,342
    # 9(ג1ו)(2) + --assume-extended: נשארים ב-8%
    assert ptax(3_000_000, "additional", "2027-01-01", "--assume-extended") == pytest.approx(240_000)


def test_additional_apt_permanent_scale_upper_brackets():
    # 9(ג1ג)(1)(א)-(ה) על 25,000,000 ללא הארכה
    exp = (1_465_800 * 0.05 + (4_397_380 - 1_465_800) * 0.06 + (6_055_070 - 4_397_380) * 0.07
           + (20_183_565 - 6_055_070) * 0.08 + (25_000_000 - 20_183_565) * 0.10)
    assert ptax(25_000_000, "additional", "2027-03-01") == pytest.approx(exp)


# ───────────────────────── תקנות מס רכישה — 2, 12, 12א, 20, 21 ─────────────────────────
def test_reg2_non_residential_6pct_and_land_refund_sixth():
    # תקנה 2(1): 6%; 2(1א): החזר שישית מותנה
    out = run("purchase-tax-special", "--kind", "non-residential", "--price", "1000000", "--date", "2026-06-01", "--land-with-plan")
    assert out["tax"] == pytest.approx(60_000)
    assert out["refund_if_conditions"] == pytest.approx(10_000)
    assert out["net_after_refund"] == pytest.approx(50_000)


def test_reg12_oleh_business_threshold_2026_and_2023():
    # תקנה 12(ב): 0.5% עד הסכום, 5% מעל; 2024–2027 — 1,988,090; 2023 — 1,928,220
    assert special("oleh-business", 1_988_090, "2026-06-01", "--entry-date", "2025-06-01")["tax"] == pytest.approx(9_940.45)
    assert special("oleh-business", 3_000_000, "2026-06-01", "--entry-date", "2025-06-01")["tax"] == pytest.approx(9_940.45 + 1_011_910 * 0.05)  # 60,535.95
    assert special("oleh-business", 2_000_000, "2023-06-01", "--entry-date", "2023-01-01")["tax"] == pytest.approx(1_928_220 * 0.005 + 71_780 * 0.05)  # 13,230.1


def test_reg12b_window_boundaries_one_year_before_to_seven_years_after():
    # 12(ב): "מתחילה שנה אחת לפני שנכנס לישראל לראשונה ומסתיימת שבע שנים לאחר כניסתו"
    ok = lambda d, e: special("oleh-business", 1_000_000, d, "--entry-date", e)["eligible"]
    assert ok("2025-06-01", "2026-06-01") is True      # בדיוק שנה לפני
    assert ok("2025-05-31", "2026-06-01") is False     # יום לפני החלון
    assert ok("2026-06-01", "2019-06-01") is True      # בדיוק 7 שנים אחרי
    assert ok("2026-06-02", "2019-06-01") is False     # יום אחרי


def test_reg12a_oleh_apartment_tiers():
    # תקנה 12א(א): 0% עד 1,978,745; 0.5% עד 6,055,070; מעל — לפי 9(ג1ג)(3)
    e = ("--entry-date", "2026-01-01")
    assert special("oleh-apartment", 1_978_745, "2026-06-01", *e)["tax"] == 0
    assert special("oleh-apartment", 3_000_000, "2026-06-01", *e)["tax"] == pytest.approx(1_021_255 * 0.005)  # 5,106.275
    assert special("oleh-apartment", 7_000_000, "2026-06-01", *e)["tax"] == pytest.approx(4_076_325 * 0.005 + 944_930 * 0.08)  # 95,976.025


def test_reg12a_c_no_benefit_above_20_183_565():
    # תקנה 12א(ג): שווי מעל הסכום ב-9(ג1ג)(3)(ה) — אין הטבה; מס רגיל
    r = special("oleh-apartment", 21_000_000, "2026-06-01", "--entry-date", "2026-01-01")
    assert r["eligible"] is False
    assert r["tax"] == pytest.approx(1_328_571.425 + 816_435 * 0.10)           # 1,410,214.925


def test_reg20_gift_third_and_reg21_spouse_exempt():
    # תקנה 20: שליש ממס הרכישה הרגיל; תקנה 21: דירת מגורים לבן זוג המתגורר עמו — פטור
    assert special("gift", 3_000_000, "2026-06-01", "--apt-type", "single")["tax"] == pytest.approx((12_890.325 + 652_960 * 0.05) / 3)  # 15,179.44
    assert special("gift", 3_000_000, "2026-06-01", "--apt-type", "single", "--spouse-cohabiting")["tax"] == 0
    # תקנה 21 מוגבלת לדירת מגורים — בנכס שאינו דירה נשאר שליש מ-6%
    assert special("gift", 1_000_000, "2026-06-01", "--apt-type", "non-residential", "--spouse-cohabiting")["tax"] == pytest.approx(20_000)


# ───────────────────────── מס שבח — חישוב לינארי, 47, 48א ─────────────────────────
def test_shevach_post_2012_purchase_flat_25pct():
    # 48א(ב)(1): 25%. שבח נומינלי = 3,000,000−1,200,000−100,000 = 1,700,000; ריאלי = 1,700,000−300,000 = 1,400,000
    r = shevach("--deductions", "100000", "--inflation-amount", "300000", sale=3_000_000, buy=1_200_000, pd="2015-01-01", sd="2020-01-01")
    assert r["nominal"] == pytest.approx(1_700_000)
    assert r["real"] == pytest.approx(1_400_000)
    assert r["tax"] == pytest.approx(350_000)


def test_shevach_linear_three_periods_pre2001_47_20_25():
    # 48א(ב1)(1): רכישה 1.1.2000, מכירה 1.1.2020 — ימים: סה"כ 7,305; עד 7.11.2001: 676; עד 1.1.2012: 3,707; יתרה: 2,922
    # שבח ריאלי 4,000,000: 47% / 20% / 25%
    r = shevach("--inflation-amount", "1000000", sale=5_000_000, buy=0, pd="2000-01-01", sd="2020-01-01")
    exp = 4_000_000 * (676 / 7305 * 0.47 + 3707 / 7305 * 0.20 + 2922 / 7305 * 0.25)
    assert r["real"] == pytest.approx(4_000_000)
    assert r["tax"] == pytest.approx(exp)                                        # 979,942.51
    assert [p["days"] for p in r["periods"]] == [676, 3707, 2922]


def test_shevach_loss_zero_gain_and_inflation_exceeding_gain():
    # 47: "שבח ריאלי" = שבח − סכום אינפלציוני; הפסד נומינלי — אין מס
    loss = shevach(sale=900_000, buy=1_000_000, pd="2015-01-01", sd="2020-01-01")
    assert loss["tax"] == 0 and loss["loss"] == pytest.approx(100_000)
    zero = shevach(sale=1_000_000, buy=1_000_000, pd="2015-01-01", sd="2020-01-01")
    assert zero["tax"] == 0 and zero["real"] == 0
    infl = shevach("--inflation-amount", "500000", sale=1_200_000, buy=1_000_000, pd="2015-01-01", sd="2020-01-01")
    assert infl["real"] == 0 and infl["tax"] == 0                               # הסכום האינפלציוני אינו יוצר הפסד


def test_shevach_linear_exempt_48a_b2_days():
    # 48א(ב2)(1): רכישה 1.1.2010, מכירה 1.1.2020: 3,652 ימים, עד יום המעבר (1.1.2014) 1,461 → חלק חייב 2,191 ב-25%
    r = shevach("--linear-exempt", sale=3_000_000, buy=1_000_000, pd="2010-01-01", sd="2020-01-01")
    assert r["tax"] == pytest.approx(2_000_000 * 2191 / 3652 * 0.25)             # 299,972.62


def test_shevach_linear_exempt_by_months_47():
    # --by-months: רכישה 15.1.2010, מכירה 15.1.2020: 120 חודשים; עד 1.1.2014: 48 חודשים (הפרש מספרי החודשים) → 72/120
    r = shevach("--linear-exempt", "--by-months", sale=3_000_000, buy=1_000_000, pd="2010-01-15", sd="2020-01-15")
    assert r["tax"] == pytest.approx(2_000_000 * 72 / 120 * 0.25)               # 300,000


def test_shevach_linear_exempt_purchase_after_transition_no_exemption():
    # 48א(ב2)(1): חל רק על דירה "שיום רכישתה היה לפני יום המעבר" — רכישה 1.1.2014 (יום המעבר עצמו) → הכול ב-25%
    r = shevach("--linear-exempt", sale=3_000_000, buy=1_000_000, pd="2014-01-01", sd="2020-01-01")
    assert r["tax"] == pytest.approx(2_000_000 * 0.25)


def test_shevach_negative_input_rejected():
    r = run_raw("shevach", "--sale-price", "-5", "--purchase-price", "1", "--purchase-date", "2015-01-01", "--sale-date", "2020-01-01")
    assert r.returncode != 0


def test_shevach_linear_exempt_sale_before_transition_not_exempt():
    # 47 "שבח ריאלי עד יום המעבר" — לעניין מכירה "לאחר יום המעבר" בלבד; מכירה 1.6.2013 → אין פטור לפי (ב2), חישוב לינארי רגיל (ללא פטור (ב2)), זהה לריצה בלי --linear-exempt
    r = shevach("--linear-exempt", sale=3_000_000, buy=1_000_000, pd="2010-01-01", sd="2013-06-01")
    r0 = shevach(sale=3_000_000, buy=1_000_000, pd="2010-01-01", sd="2013-06-01")
    assert r["tax"] == pytest.approx(r0["tax"]) and r["tax"] > 0


# ───────────────────────── השגה וערר — 87, 88 ─────────────────────────
def test_objection_deadline_30_days_and_saturday_roll():
    # 87(א): 30 יום מהמצאת השומה (יום ההמצאה לא נמנה): 1.3.2026 → 31.3.2026; 1.1.2026 → 31.1 (שבת) → ראשון 1.2.2026
    assert run("re-objection", "--served", "2026-03-01")["objection_deadline"] == "2026-03-31"
    assert run("re-objection", "--served", "2026-01-01")["objection_deadline"] == "2026-02-01"


def test_objection_late_filing_flag_boundary():
    # 87(א): הגשה ביום ה-30 — במועד; ביום ה-31 — באיחור
    assert run("re-objection", "--served", "2026-03-01", "--filed", "2026-03-31")["objection_late"] is False
    assert run("re-objection", "--served", "2026-03-01", "--filed", "2026-04-01")["objection_late"] is True


def test_decision_deadline_87d_8_months_vs_30_days_after_docs():
    # 87(ד): המאוחר מבין 8 חודשים מההשגה (31.8.2025 → 30.4.2026) ל-30 יום מאישור מסמכים
    base = run("re-objection", "--served", "2025-08-01", "--filed", "2025-08-31")
    assert base["decision_due"] == "2026-04-30"
    assert base["deemed_accepted_from"] == "2026-05-01"                          # 87(ו)
    assert base["decision_due_extended_max"] == "2026-08-31"                     # הארכה עד תום שנה
    late_docs = run("re-objection", "--served", "2025-08-01", "--filed", "2025-08-31", "--docs-complete", "2026-04-15")
    assert late_docs["decision_due"] == "2026-05-15"                             # 15.4 + 30 יום
    early_docs = run("re-objection", "--served", "2025-08-01", "--filed", "2025-08-31", "--docs-complete", "2025-10-01")
    assert early_docs["decision_due"] == "2026-04-30"


def test_sec82_decision_12_months_and_appeal_88():
    # 87(ה): 12 חודשים מקבלת ההצהרה המפורטת (31.3.2025 → 31.3.2026); 88: ערר 30 יום מהמצאת ההחלטה (15.5.2026 → 14.6.2026)
    r = run("re-objection", "--served", "2025-03-01", "--sec82", "--declaration", "2025-03-31", "--decision-served", "2026-05-15")
    assert r["decision_due"] == "2026-03-31"
    assert r["appeal_deadline"] == "2026-06-14"
