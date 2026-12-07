"""
D09-F06 — מבקר מחשבונים, רווחים כלואים 81א–81ו ו-62א(א1).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 81א/81ב/81ג/81ד/81ו/62א), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def ret(acc, *extra, prev=None):
    a = ["retained", "--accumulated", str(acc)]
    if prev is not None:
        a += ["--prev-excess", str(prev)]
    return run(*a, *extra)


# ── 81ג(א)(1) + 81ב(א): רצפה 750K, שיעור 2% ────────────────────────────────
def test_basic_excess_and_2pct():
    # 81ג(א): 2,000,000 - 750,000 = 1,250,000; 81ב(א): 2% = 25,000
    r = ret(2_000_000, prev=1_250_000)
    assert r["excess"] == 1_250_000 and r["tax"] == pytest.approx(25_000)


def test_accumulated_at_threshold_and_below_zero_tax():
    # 81ג(א)(1): נצברים = 750,000 בדיוק -> עודפים 0; מתחת -> לא שלילי
    assert ret(750_000, prev=0)["tax"] == 0
    r = ret(500_000, prev=0)
    assert r["excess"] == 0 and r["tax"] == 0


def test_zero_accumulated():
    # 81ג(א): אפס רווחים נצברים — אין תוספת, ואין חלוקה באפס
    r = ret(0, "--dividends", "100000", prev=0)
    assert r["tax"] == 0 and r["excess"] == 0


# ── 81ב(א): ניכוי דיבידנד שחולק ──────────────────────────────────────────
def test_dividend_deducted_from_excess_base():
    # 81ב(א): (1,250,000 - 100,000) * 2% = 23,000 (taxed=0 כדי לא להפעיל פטורי (ב))
    r = ret(2_000_000, "--dividends", "100000", "--taxed-dividends", "0", prev=1_250_000)
    assert r["tax"] == pytest.approx(23_000)


def test_dividend_larger_than_excess_no_negative_tax():
    # 81ב(א): דיבידנד 2,000,000 > עודפים; לא שלילי
    r = ret(2_000_000, "--dividends", "2000000", "--taxed-dividends", "0", prev=1_250_000)
    assert r["tax"] == 0


# ── 81ב(ב)(3): דיבידנד ששולם מס ≥ 6% מהנצברים ─────────────────────────────
def test_b3_exactly_6pct_exempt():
    # 6% * 2,000,000 = 120,000 -> "6% או יותר" -> פטור
    r = ret(2_000_000, "--dividends", "120000", prev=1_250_000)
    assert r["tax"] == 0 and r["exempt"]


def test_b3_just_below_6pct_not_exempt():
    # 119,999 < 120,000 וגם < 50% מ-1,250,000 -> חייב: (1,250,000-119,999)*2% = 22,600.02
    r = ret(2_000_000, "--dividends", "119999", prev=1_250_000)
    assert not r["exempt"] and r["tax"] == pytest.approx(22_600.02)


def test_b3_untaxed_dividend_does_not_count():
    # 81ב(ב)(3) סיפא: דיבידנד שלא שולם מס בשלו אינו נספר לפטור (אך מנוכה לפי (א))
    r = ret(2_000_000, "--dividends", "200000", "--taxed-dividends", "0", prev=1_250_000)
    assert not r["exempt"] and r["tax"] == pytest.approx((1_250_000 - 200_000) * 0.02)


# ── 81ב(ב)(2): מעל 50% מהעודפים בתום השנה הקודמת ───────────────────────────
def test_b2_exactly_50pct_not_exempt_and_above_exempt():
    # נצברים 10,000,000 (6% = 600,000); עודפים 9,250,000; prev=1,000,000 -> 50% = 500,000
    r = ret(10_000_000, "--dividends", "500000", prev=1_000_000)
    assert not r["exempt"] and r["tax"] == pytest.approx((9_250_000 - 500_000) * 0.02)
    r = ret(10_000_000, "--dividends", "500001", prev=1_000_000)
    assert r["exempt"] and r["tax"] == 0


# ── 81ב(ב)(1): הפסד > 10% מהנצברים ─────────────────────────────────────────
def test_b1_loss_boundary():
    # 10% * 2,000,000 = 200,000: שווה -> לא פטור; מעל -> פטור
    assert ret(2_000_000, "--losses", "200000", prev=1_250_000)["tax"] == pytest.approx(25_000)
    assert ret(2_000_000, "--losses", "200001", prev=1_250_000)["tax"] == 0


# ── 81ג(א)(2): רצפת הוצאות — הגבוה מבין השנה לממוצע ───────────────────────
def test_expense_floor_uses_higher_of_year_and_average():
    # רצפה = max(1,000,000; 1,200,000) = 1,200,000; עודפים 1,800,000; מס 36,000
    r = ret(3_000_000, "--expenses", "1000000", "--avg-expenses", "1200000", prev=1_800_000)
    assert r["floor"] == 1_200_000 and r["tax"] == pytest.approx(36_000)


# ── 81ג(א)(3): רצפת נכסים ───────────────────────────────────────────────
def test_asset_floor_dominates():
    # רצפה 2,500,000 -> עודפים 500,000 -> 10,000
    r = ret(3_000_000, "--net-assets", "2500000", prev=500_000)
    assert r["floor"] == 2_500_000 and r["tax"] == pytest.approx(10_000)


# ── 81ג(א)(1): חלוקת 750K בין חברות בשליטה, ויתור ───────────────────────────
def test_threshold_split_among_companies_and_waivers():
    # 3 חברות: 250,000 -> עודפים 750,000 -> 15,000
    assert ret(1_000_000, "--companies", "3", prev=750_000)["tax"] == pytest.approx(15_000)
    # 3 חברות, ויתור אחת: 750,000/2 = 375,000 -> עודפים 625,000 -> 12,500
    assert ret(1_000_000, "--companies", "3", "--waivers", "1", prev=625_000)["tax"] == pytest.approx(12_500)


# ── 81א: רווחים נצברים חייבים = נצברים - פטורים; 81ג(ג) ───────────────────
def test_exempt_profits_reduce_taxable_accumulated():
    # 2,000,000 - 800,000 = 1,200,000; עודפים 450,000; מס 9,000
    r = ret(2_000_000, "--exempt-profits", "800000", prev=450_000)
    assert r["taxable_accumulated"] == 1_200_000 and r["tax"] == pytest.approx(9_000)


def test_exempt_exceeding_accumulated_clamped():
    r = ret(1_000_000, "--exempt-profits", "5000000", prev=0)
    assert r["taxable_accumulated"] == 0 and r["tax"] == 0


def test_81g_c_option1_removes_asset_floor_only_when_chosen():
    # 81ג(ג): בחלופה (1) הרצפה = max((1),(2)) בלבד
    with_opt = ret(2_000_000, "--exempt-profits", "800000", "--net-assets", "1500000", "--exempt-option1", prev=450_000)
    assert with_opt["floor"] == 750_000 and with_opt["tax"] == pytest.approx(9_000)
    without = ret(2_000_000, "--exempt-profits", "800000", "--net-assets", "1500000", prev=0)
    assert without["floor"] == 1_500_000 and without["tax"] == 0


# ── retained-assets: 81ג(א)(3) ──────────────────────────────────────────
def test_assets_formula_and_negative():
    r = run("retained-assets", "--assets-cost", "4000000", "--special-assets", "1000000", "--equity", "500000",
            "--related-loan", "250000", "--held-cost", "100000")
    assert r["net_assets"] == 2_350_000
    r = run("retained-assets", "--assets-cost", "100000", "--equity", "300000")
    assert r["net_assets"] == -200_000 and r["negative"] is True


# ── retained-exempt: 81א חלופות (1)/(2) ──────────────────────────────────
def test_exempt_compare_picks_best():
    # ללא: 1,250,000 עודפים. (1): פטור 1,000,000-400,000=600,000 -> 1,400,000-750,000=650,000.
    # (2): פטור 1,500,000 -> 500,000 < 750,000 -> 0
    r = run("retained-exempt", "--accumulated", "2000000", "--opt1-profits", "1000000", "--special-assets", "400000",
            "--opt2-profits", "1500000", "--prev-excess", "0")
    assert r["runs"]["ללא פטור"]["excess"] == 1_250_000
    assert r["runs"]["חלופה (1)"]["excess"] == 650_000
    assert r["runs"]["חלופה (2)"]["excess"] == 0
    assert r["best"] == "חלופה (2)"


# ── קלט שלילי ───────────────────────────────────────────────────────────
@pytest.mark.parametrize("cmd", [["retained", "--accumulated", "-1"], ["retained-assets", "--assets-cost", "-5"],
                                 ["pc-62a", "--total-income", "-1"]])
def test_negative_input_rejected(cmd):
    assert raw(*cmd).returncode != 0


# ── 62א(א)(3),(5): חזקת עובד ────────────────────────────────────────────
def pres(**kw):
    a = ["pc-62a", "--total-income", str(kw.get("total", 1000)), "--service-income", str(kw.get("svc", 700)),
         "--months", str(kw.get("months", 22)), "--employees", str(kw.get("emp", 0))]
    return run(*a)["presumption"]


def test_62a3_boundaries_apply():
    # 70% בדיוק, 22 חודשים בדיוק, 3 מועסקים -> חלה
    assert pres(emp=3)["applies"] is True


def test_62a3_just_below_70pct_or_21_months_not_apply():
    assert pres(svc=699)["applies"] is False
    assert pres(months=21)["applies"] is False


def test_62a5_four_employees_blocks_presumption_half_counts():
    # (א)(5): 4 מועסקים -> לא חל; 3.5 (חצי משרה) -> חל
    assert pres(emp=4)["applies"] is False
    assert pres(emp=3.5)["applies"] is True


# ── 62א(א1)(1): ייחוס עתירת יגיעה ───────────────────────────────────────
def a1(income, taxable, *extra):
    return run("pc-62a", "--activity-income", str(income), "--activity-taxable", str(taxable), *extra)["a1"]


def test_a1_basic_attribution_and_share():
    # 400,000 - 25%*(1,000,000-0) = 150,000; רווחיות 40% > 25%; חלק 50% -> 75,000
    q = a1(1_000_000, 400_000, "--profit-share", "0.5")
    assert q["attribution_before_share"] == 150_000 and q["attributed"] == 75_000


def test_a1_related_payments_reduce_base_and_raise_profitability():
    # related 200,000: base = 400,000 - 25%*(1,000,000-200,000) = 200,000; רווחיות (400+200)/1000 = 60%
    q = a1(1_000_000, 400_000, "--related-payments", "200000")
    assert q["attribution_before_share"] == 200_000 and q["profitability"] == pytest.approx(0.6)


def test_a1_profitability_exactly_25pct_not_attributed():
    # (א1)(1)(ב): "עלה על 25%" -> 25% בדיוק אינו מספיק
    assert a1(1_000_000, 250_000)["attributed"] == 0
    assert a1(1_000_000, 250_001)["attributed"] > 0


def test_a1_income_cap_30m_per_controller():
    # (א1)(1)(א): "נמוכה מ-30 מיליון" — בדיוק 30M לא מספיק; שני בעלי שליטה -> 60M
    assert a1(30_000_000, 15_000_000)["attributed"] == 0
    assert a1(30_000_000, 15_000_000, "--controllers", "2")["attributed"] > 0


def test_a1_loss_no_attribution():
    q = a1(1_000_000, -100_000)
    assert q["attributed"] == 0 and q["attribution_before_share"] == 0


def test_a1_2a_no_double_counting():
    # (א1)(2)(א): 150,000 - 100,000 שיוחס לפי (א) = 50,000
    q = a1(1_000_000, 400_000, "--already-attributed-a", "100000")
    assert q["attribution_before_share"] == 50_000


def test_a1_2b2_partnership_below_10pct_excluded():
    # (א1)(2)(ב)(2): חלק <10% -> (א1)(1) לא חל; 10% בדיוק -> חל
    assert a1(1_000_000, 400_000, "--partnership-share", "0.0999")["attributed"] == 0
    assert a1(1_000_000, 400_000, "--partnership-share", "0.10")["attributed"] == 150_000


def test_a1_2c_exemption_material_holder():
    # (א1)(2)(ג): מחזיק מהותי, אין שליטה בחברה אחרת, נצברים ≤ 750,000 -> פטור
    ok = a1(1_000_000, 400_000, "--material-holder", "--no-other-company", "--prev-accumulated", "750000")
    assert ok["exempt_2c"] is True and ok["attributed"] == 0
    over = a1(1_000_000, 400_000, "--material-holder", "--no-other-company", "--prev-accumulated", "750001")
    assert over["exempt_2c"] is False and over["attributed"] == 150_000
    other = a1(1_000_000, 400_000, "--material-holder", "--other-company", "--prev-accumulated", "0")
    assert other["exempt_2c"] is False
