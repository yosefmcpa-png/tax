"""
בדיקות דיוק למנוע החישוב. כל ערך צפוי מחושב כאן ידנית (לא דרך calc.py), כדי שהבדיקה תתפוס טעות במנוע.
הרצה:  python -m pytest skills/israeli-tax-solver/tests -q
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import calc  # noqa: E402


def run(*args) -> dict:
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "calc.py"), "--json", *args],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out.split("```json", 1)[1].split("```", 1)[0])


# ── מס הכנסה 2026 ─────────────────────────────────────────────────────
def test_income_tax_300k_2026():
    gross = 84120 * .10 + (120720 - 84120) * .14 + (228000 - 120720) * .20 + (300000 - 228000) * .31
    assert gross == pytest.approx(57312)
    r = calc.income_tax_calc(300000, 2.25)
    assert r["gross_tax"] == pytest.approx(gross)
    assert r["tax_after_credits"] == pytest.approx(gross - 2.25 * 2904)


def test_income_tax_top_bracket_and_surtax():
    inc = 1_000_000
    gross = (84120 * .10 + 36600 * .14 + 107280 * .20 + 73200 * .31 + 259080 * .35 + (inc - 560280) * .47)
    r = calc.income_tax_calc(inc, 2.25)
    assert r["gross_tax"] == pytest.approx(gross)
    assert r["surtax"]["general"] == pytest.approx((inc - 721560) * .03)
    assert r["surtax"]["capital_extra"] == 0


def test_surtax_capital_extra_2pct():
    st = calc.surtax(900_000, 300_000)
    assert st["general"] == pytest.approx((900000 - 721560) * .03)
    assert st["capital_extra"] == 0          # 121ב(א1): ההכנסה ההונית לבדה (300K) אינה עולה על הסף
    st = calc.surtax(1_000_000, 900_000)
    assert st["capital_extra"] == pytest.approx((900000 - 721560) * .02)


def test_year_2023_brackets():
    r = calc.income_tax_calc(312000, 2.25, year=2023)
    gross = 81480 * .10 + (116760 - 81480) * .14 + (187440 - 116760) * .20 + (260520 - 187440) * .31 + (312000 - 260520) * .35
    assert r["gross_tax"] == pytest.approx(gross)
    assert r["tax_after_credits"] == pytest.approx(gross - 2.25 * 2820)


def test_year_2024_differs_from_2026():
    a = calc.income_tax_calc(250000, 2.25, year=2024)["gross_tax"]
    b = calc.income_tax_calc(250000, 2.25, year=2026)["gross_tax"]
    assert a > b  # ריווח מדרגות 2026 מוזיל


def test_zero_income():
    assert calc.income_tax_calc(0, 2.25)["total_tax"] == 0


# ── ביטוח לאומי ───────────────────────────────────────────────────────
def test_ni_employee_below_threshold():
    r = calc.ni_calc(6000, "employee")
    assert r["total"] == pytest.approx(6000 * (0.0104 + 0.0323))


def test_ni_self_employed_mid():
    r = calc.ni_calc(25000, "self-employed")
    exp_ni = 7703 * .0447 + (25000 - 7703) * .1283
    assert r["ni"] == pytest.approx(exp_ni)
    assert r["deductible_52pct_of_ni"] == pytest.approx(exp_ni * .52)


def test_ni_capped():
    assert calc.ni_calc(80000, "employee")["total"] == pytest.approx(calc.ni_calc(51910, "employee")["total"])


# ── מס רכישה ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("price,expected", [
    (1_900_000, 0),
    (2_500_000, (2347040 - 1978745) * .035 + (2500000 - 2347040) * .05),
    (7_000_000, (2347040 - 1978745) * .035 + (6055070 - 2347040) * .05 + (7000000 - 6055070) * .08),
])
def test_purchase_tax_single(price, expected):
    tax, _ = calc.bracketed(price, calc.RE["purchase_tax_single_apartment"])
    assert tax == pytest.approx(expected)


def test_purchase_tax_additional():
    tax, _ = calc.bracketed(2_000_000, calc.RE["purchase_tax_additional_apartment"])
    assert tax == pytest.approx(160_000)


# ── מדד ושבח ──────────────────────────────────────────────────────────
def test_known_cpi_rule():
    from datetime import date
    assert calc.known_cpi(date(2026, 6, 1))[0] == "2026-04"   # לפני ה-15 → חודשיים אחורה
    assert calc.known_cpi(date(2026, 6, 15))[0] == "2026-05"  # מה-15 → חודש קודם


def test_cpi_matches_cbs_official_calculator():
    # מחשבון ההצמדה של הלמ"ס: 850,000 מ-1.2.2009 ל-1.5.2026 = 1,131,737.47 (שינוי 33.1%)
    r = run("cpi", "--amount", "850000", "--from-date", "2009-02-01", "--to-date", "2026-05-01")
    assert r["linked"] == pytest.approx(1_131_737.47, rel=2e-4)


def test_shevach_linear_exempt_split():
    r = run("shevach", "--sale-price", "2400000", "--purchase-price", "850000", "--deductions", "60000",
            "--purchase-date", "2009-03-01", "--sale-date", "2026-06-01", "--linear-exempt", "--no-auto-cpi")
    total_days = 6301; taxed_days = 6301 - 1767
    assert r["tax"] == pytest.approx(1_490_000 * taxed_days / total_days * .25, rel=1e-6)


def test_shevach_regular_three_periods():
    r = run("shevach", "--sale-price", "2000000", "--purchase-price", "1000000",
            "--purchase-date", "2000-01-01", "--sale-date", "2020-01-01", "--no-auto-cpi")
    from datetime import date
    T = (date(2020, 1, 1) - date(2000, 1, 1)).days
    d1 = (date(2001, 11, 7) - date(2000, 1, 1)).days
    d2 = (date(2012, 1, 1) - date(2001, 11, 7)).days
    d3 = T - d1 - d2
    exp = 1_000_000 * (d1 * .47 + d2 * .20 + d3 * .25) / T
    assert r["tax"] == pytest.approx(exp, rel=1e-6)


# ── פרישה ─────────────────────────────────────────────────────────────
def test_severance_caps():
    r = run("severance", "--grant", "400000", "--years", "12", "--last-salary", "22000")
    assert r["exempt"] == pytest.approx(13750 * 12)
    r = run("severance", "--grant", "100000", "--years", "10", "--last-salary", "6000")
    assert r["exempt"] == pytest.approx(min(100000, 6000 * 10))   # משכורת חודש לשנה (9(7א)(א)(1)) נמוכה מהתקרה


def test_fixation_basket_2026():
    r = run("fixation", "--fixation-date", "2026-12-01")
    assert r["basket"] == pytest.approx(9430 * .575 * 180)   # 976,005
    assert r["monthly_exempt"] == pytest.approx(9430 * .575)


def test_fixation_grant_older_than_32_years_ignored():
    r = run("fixation", "--fixation-date", "2026-12-01", "--eligibility-date", "2026-10-01", "--grant", "1990-01-15:200000")
    assert r["reduction"] == 0


# ── בעל שליטה ─────────────────────────────────────────────────────────
def test_dividend_path():
    r = run("salary-vs-dividend", "--profit", "600000")
    d = r["dividend"]
    assert d["corp_tax"] == pytest.approx(138000)
    assert d["div_tax"] == pytest.approx(462000 * .30)


def test_optimizer_not_worse_than_extremes():
    best = run("optimize", "--profit", "900000")["best_total_net"]
    allsal = run("salary-vs-dividend", "--profit", "900000")
    assert best >= allsal["salary"]["net"] - 1
    assert best >= allsal["dividend"]["net"] - 1


# ── מועדים ────────────────────────────────────────────────────────────
def test_deadlines_runs():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "calc.py"), "deadlines", "--type", "income-assessment",
                          "--served", "2026-11-29", "--document-date", "2026-11-10"], capture_output=True, text=True).stdout
    assert "29.12.2026" in out and "10.12.2026" in out


# ── נתונים ────────────────────────────────────────────────────────────
def test_data_sanity():
    b = calc.IT["brackets_annual"]
    assert [x["rate"] for x in b] == sorted(x["rate"] for x in b)
    assert all(b[i]["up_to"] < b[i + 1]["up_to"] for i in range(len(b) - 2))
    assert calc.DATA["vat"]["rate"] == 0.18
    assert len(calc.CPI) > 400


# ── מחשבונים נוספים (גרסה 3) ───────────────────────────────────────────
def test_rent_adjusted_ceiling():
    r = run("rent", "--monthly-rent", "7000")
    # 5,654 - (7,000 - 5,654) = 4,308 פטור; מסלול 10% = 8,400
    assert r["ten"] == pytest.approx(8400)


def test_rent_fully_exempt_below_ceiling():
    assert run("rent", "--monthly-rent", "5000")["exempt"] == 0


def test_rent_no_exemption_above_double():
    r = run("rent", "--monthly-rent", "12000", "--other-income", "0")
    assert r["exempt"] == pytest.approx(max(12000 * 12 * 0.31, calc.income_tax_calc(144000, 0)["gross_tax"]))


def test_car_benefit():
    assert run("car", "--price", "250000", "--type", "electric")["monthly_value"] == pytest.approx(6200 - 1380)
    assert run("car", "--price", "900000")["monthly_value"] == pytest.approx(round(596860 * .0248 / 10) * 10)


def test_retained_profits_2pct():
    r = run("retained", "--accumulated", "3000000", "--expenses", "400000", "--net-assets", "500000")
    assert r["excess"] == pytest.approx(2_250_000) and r["tax"] == pytest.approx(45_000)


def test_retained_profits_exempt_by_6pct_dividend():
    r = run("retained", "--accumulated", "3000000", "--dividends", "180000")
    assert r["tax"] == 0 and r["exempt"]


def test_exit_tax_linear():
    from datetime import date
    r = run("exit-tax", "--cost", "100000", "--sale-price", "1100000", "--purchase-date", "2016-01-01",
            "--departure-date", "2022-01-01", "--sale-date", "2026-01-01")
    share = (date(2022, 1, 1) - date(2016, 1, 1)).days / (date(2026, 1, 1) - date(2016, 1, 1)).days
    assert r["israeli_gain"] == pytest.approx(1_000_000 * share)


def test_ftc_caps_at_israeli_tax():
    r = run("ftc", "--foreign-income", "100000", "--foreign-tax", "30000", "--israeli-rate", "0.25")
    assert r["credit"] == 25000 and r["net_il_tax"] == 0


def test_options102_split():
    r = run("options102", "--shares", "1000", "--sale-price", "200", "--exercise-price", "10",
            "--avg-30d-before-grant", "50", "--public")
    assert r["work"] == 40000 and r["capital"] == 150000
    assert r["tax"] == pytest.approx(40000 * .47 + 150000 * .25)


def test_pension_self_employed_optimal():
    r = run("pension", "--income", "300000", "--deposit", "38412")
    assert r["optimal_deposit"] == pytest.approx(232800 * .165)
    assert r["saving"] > 0


# ── ספריית מקורות ──────────────────────────────────────────────────────
def test_corpus_key_sections_present():
    o = json.loads((ROOT / "sources" / "laws" / "ordinance.json").read_text(encoding="utf-8"))["sections"]
    assert "62א" in o and "81ב" in o and "121ב" in o
    assert "22 חודשים" in o["62א"]["text"]           # תיקון 277
    assert "2%" in o["81ב"]["text"] and "750" in o["81ג"]["text"]
    re_ = json.loads((ROOT / "sources" / "laws" / "realestate.json").read_text(encoding="utf-8"))["sections"]
    assert "במתנה" in re_["49ו"]["title"]            # צינון מתנה = 49ו


def test_treaty_table():
    d = json.loads((ROOT / "sources" / "treaties_wht.json").read_text(encoding="utf-8"))
    assert len(d["rows"]) >= 60
    assert any(r["recipient"] == "United Kingdom" for r in d["rows"])


def test_purchase_tax_additional_after_temp_rule():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "calc.py"), "--json", "purchase-tax", "--price", "2000000",
                          "--type", "additional", "--date", "2027-02-01"], capture_output=True, text=True, check=True).stdout
    r = json.loads(out.split("```json", 1)[1].split("```", 1)[0])
    assert r["tax"] == pytest.approx(1465800 * .05 + (2000000 - 1465800) * .06)   # 9(ג1ג)(1)


def test_treaty_notes_aligned():
    d = json.loads((ROOT / "sources" / "treaties_wht.json").read_text(encoding="utf-8"))
    assert "interest" in d["notes"]["87"].lower()      # UK interest note (not a royalties note)
    assert "10%" in d["notes"]["86"]                    # UK dividends: 10% holding


# ── תעודת אימות ומנוע הזדמנויות ───────────────────────────────────────
def _verify(text, tmp_path):
    f = tmp_path / "d.md"; f.write_text(text, encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "verify_output.py"), str(f)], capture_output=True, text=True)
    return r.returncode, r.stdout


def test_verify_blocks_stale_brackets(tmp_path):
    code, out = _verify("מדרגת 20% עד 16,150 ₪ לחודש בשנת 2026.", tmp_path)
    assert code == 1 and "16,150" in out


def test_verify_blocks_deleted_section(tmp_path):
    code, _ = _verify("הפטור לפי סעיף 49ב(1) לחוק מיסוי מקרקעין.", tmp_path)
    assert code == 1


def test_verify_flags_nonexistent_section(tmp_path):
    code, out = _verify("לפי סעיף 999ט לפקודה.", tmp_path)
    assert code == 1 and "לא קיים" in out


def test_verify_passes_correct_text(tmp_path):
    code, out = _verify("לפי סעיף 62א(א1) לפקודה ולפי סעיף 49ו לחוק מיסוי מקרקעין; מע\"מ 18%.", tmp_path)
    assert code == 0, out


def test_opportunities_sample():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "opportunities.py"), "--input",
                          str(ROOT / "tests" / "sample_client.json"), "--today", "2026-11-29"],
                         capture_output=True, text=True, check=True).stdout
    assert "54,658" in out          # הוראת שעה מס רכישה
    assert "45,000" in out          # 81ב (תוספת לאיפוס)
    assert "14,322" in out          # פיצול מימוש מעל סף מס יסף


def test_verify_no_false_positive_on_historic_vat(tmp_path):
    code, _ = _verify('שיעור המע"מ ב-2023 הוא 17%.', tmp_path)
    assert code == 0


def test_retained_min_dividend_rules():
    low = calc.retained_calc(5_000_000, 600_000, 0, 900_000)
    assert low["min_dividend"] == pytest.approx(300_000)            # 6% < 50% of excess
    high = calc.retained_calc(10_000_000, 600_000, 0, 9_000_000)
    assert high["min_dividend"] == pytest.approx(500_001)           # 50%+ of excess < 6%


def test_retained_waivers_and_exempt_profits():
    a = calc.retained_calc(1_500_000, 300_000, 0, 200_000, companies=3)
    b = calc.retained_calc(1_500_000, 300_000, 0, 200_000, companies=3, waivers=2)
    assert a["tax"] == pytest.approx(24_000) and b["tax"] == pytest.approx(15_000)
    c = calc.retained_calc(5_000_000, 600_000, 0, 0, exempt_profits=2_000_000)
    assert c["tax"] == pytest.approx(45_000)


def test_retained_loss_exemption():
    r = calc.retained_calc(5_000_000, 600_000, 0, 900_000, losses=600_000)
    assert r["tax"] == 0 and r["exempt"]


# ── v6: gaps found by the independent exam ───────────────────────────────
def _run(*args):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / args[0]), *args[1:]],
                          capture_output=True, text=True)


def test_top_level_help_does_not_crash():
    r = _run("calc.py", "-h")
    assert r.returncode == 0 and "capital-gain" in r.stdout


def test_unlinked_bond_15_percent_91b3():
    # 91(ב)(3)(א): 15% (20% מהותי), כל הרווח ריאלי
    for sig, rate in ((False, 0.15), (True, 0.20)):
        a = type("A", (), {"gain": 40000.0, "significant": sig, "other_income": 0.0, "unlinked_bond": True})
        assert calc.cmd_capital_gain(a)["result"]["tax"] == pytest.approx(40000 * rate)


def test_regular_capital_gain_unchanged():
    a = type("A", (), {"gain": 40000.0, "significant": False, "other_income": 0.0, "unlinked_bond": False})
    assert calc.cmd_capital_gain(a)["result"]["tax"] == pytest.approx(10000)


@pytest.mark.parametrize("law,sec,needle", [
    ("ordinance", "91(ב)(3)", "15%"),
    ("ni", "348(א1)", "25%"),
    ("realestate", "9(ג1ג)(2)", "24 החודשים"),
    ("ordinance", "62א(א)(5)", "ארבעה מועסקים"),
])
def test_lookup_subsections(law, sec, needle):
    r = _run("lookup.py", law, sec, "--max", "4000")
    assert r.returncode == 0 and needle in r.stdout


def test_lookup_subsection_does_not_bleed_into_next():
    r = _run("lookup.py", "realestate", "9(ג1ג)(2)", "--max", "20000")
    assert "(ג1ו)" not in r.stdout.split("_מקור")[0]


def test_independent_exam_keys_well_formed():
    cases = json.loads((ROOT / "tests" / "golden_independent.json").read_text())
    assert len(cases) == 40
    for c in cases:
        assert c["sections"] and c["quote"] and c["expected"]
        if c["check"] == "numeric":
            assert isinstance(c["numeric_answer"], (int, float)) and c["tolerance"] is not None


def test_independent_exam2_keys_well_formed():
    cases = json.loads((ROOT / "tests" / "golden_independent2.json").read_text())
    assert len(cases) == 40
    for c in cases:
        assert c["sections"] and c["quote"] and c["expected"]
        if c["check"] == "numeric":
            assert isinstance(c["numeric_answer"], (int, float)) and c["tolerance"] is not None


def test_retained_81g_g_option1_drops_asset_floor():
    """81ג(ג): בחירה בחלופה (1) של 'רווחים נצברים פטורים' — רצפה רק מ-(1) ו-(2) של 81ג(א)."""
    base = calc.retained_calc(10_000_000, 600_000, 0, 6_000_000, exempt_profits=2_000_000)
    opt1 = calc.retained_calc(10_000_000, 600_000, 0, 6_000_000, exempt_profits=2_000_000, exempt_option1=True)
    assert base["floor"] == 6_000_000 and base["excess"] == 2_000_000
    assert "עלות נכסים נטו (81ג(א)(3))" not in opt1["floors"]
    assert opt1["floor"] == 750_000 and opt1["excess"] == 7_250_000


@pytest.mark.parametrize("sec,needle", [
    ("9(7א)(ב)", "מענק הון שנתקבל עקב מוות"),          # פסקת משנה (ב) — לא פרט-המשנה (ב) שבתוך (א)(4)
    ("9(7א)(א)(4)(ב)", "נתקיים האמור בפרט־משנה (א)"),
    ("9(7א)(א)(5)", "על אף האמור בסעיף 164"),
    ("91(ב2)", "על אף הוראות סעיפים קטנים (א), (ב)"),       # (ב1)→(ב2) — לא ילד של (ב1)(2)
    ("91(ד)(1)", "נמכר נכס, יגיש המוכר"),
    ("91(ד)(2ג)(ב)", "לא נוכה המס"),
])
def test_lookup_subsection_tree_disambiguates_flat_nesting(sec, needle):
    out = _run("lookup.py", "ordinance", sec).stdout
    assert needle in out.split("\n", 3)[1]


def test_capital_gain_age60_low_income_below_cap():
    """91(ב)(1): בן 60+ בלי הכנסה אחרת — רווח הון קטן ממוסה במדרגות 121(ב)(1) (10%), לא 25%."""
    assert abs(run("capital-gain", "--gain", "50000", "--age60")["tax"] - 5000) < 1
    assert abs(run("capital-gain", "--gain", "50000")["tax"] - 12500) < 1


def test_car_hybrid_warns_about_registration_date():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "calc.py"), "car", "--price", "250000", "--type", "hybrid"],
                       capture_output=True, text=True).stdout
    assert "1.1.2010" in r and "1(ג1)" in r
