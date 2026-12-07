"""
v7 — בדיקות רגרסיה לממצאי ה-red-team (redteam_report.md). כל ערך צפוי מחושב כאן ידנית מנוסח החוק
(לא דרך calc.py). הרצה:  python -m pytest skills/israeli-tax-solver/tests -q
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import calc  # noqa: E402
import opportunities  # noqa: E402

CPI = json.loads((SCRIPTS / "cpi_series.json").read_text(encoding="utf-8"))["monthly"]


def raw(*args, timeout=20):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), *args], capture_output=True, text=True,
                          timeout=timeout)


def run(*args) -> dict:
    r = raw("--json", *args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def out(*args) -> str:
    r = raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return r.stdout


def write(tmp_path, obj, name="p.json"):
    f = tmp_path / name
    f.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    return str(f)


# ── H1: תאריכים מפוענחים כתאריך (9(ג1ו)(1) עד 31.12.2026) ─────────────────
PERM_3M = 1_465_800 * .05 + (3_000_000 - 1_465_800) * .06      # 9(ג1ג)(1) = 165,342


@pytest.mark.parametrize("d", ["31.12.2026", "2026-12-31", "31/12/2026"])
def test_h1_last_day_of_temp_rule(d):
    assert run("purchase-tax", "--price", "3000000", "--type", "additional", "--date", d)["tax"] == pytest.approx(240_000)


@pytest.mark.parametrize("d", ["1.1.2027", "2027-01-01"])
def test_h1_first_day_after_temp_rule(d):
    assert run("purchase-tax", "--price", "3000000", "--type", "additional", "--date", d)["tax"] == pytest.approx(PERM_3M)


def test_h1_bad_date_rejected():
    assert raw("purchase-tax", "--price", "3000000", "--type", "additional", "--date", "2026/31/12").returncode != 0
    assert raw("purchase-tax", "--price", "3000000", "--type", "additional", "--date", "2026-13-01").returncode != 0


def test_h1_opportunities_ddmmyyyy_date_kept():
    p = {"planned_purchase": {"type": "additional", "price": 3_000_000, "date": "31.12.2026"}}
    O = opportunities.scan(p, date(2026, 11, 29))
    item = [o for o in O if o["key"] == "purchase_delay"]
    assert item and item[0]["value"] == round(240_000 - PERM_3M)      # 74,658


# ── H2: ללא --date — הנחת היום + שורת כלל מפורשת ופקיעה 31.12.2026 ────────
def test_h2_no_date_prints_rule_and_expiry():
    r = run("purchase-tax", "--price", "3000000", "--type", "additional")
    assert r["date_assumed"] is True and r["date"] == date.today().isoformat()
    s = out("purchase-tax", "--price", "3000000", "--type", "additional")
    assert "לא הוזן --date" in s and "הכלל שהוחל" in s and "31.12.2026" in s
    assert ("9(ג1ו)" in r["rule"]) or ("9(ג1ג)(1)" in r["rule"])


# ── H3: ערעור מע"מ — 60 יום (תקנה 2(א) לתקנות סדרי הדין בערעור) ─────────
def test_h3_vat_appeal_60_days():
    r = run("deadlines", "--type", "vat-objection-decision", "--served", "2026-11-01")
    assert r["deadlines"][0]["days"] == 60
    assert r["deadlines"][0]["deadline"] == "2026-12-31"     # 1.11 + 60 יום (נובמבר 30 יום)


# ── H4: שיעור ותקרה לפי שנה (9א(ז), הגדרת "תקרת הקצבה המזכה"); שנה מתאריך הקיבוע ──
def test_h4_fixation_2023_rate_52_and_ceiling_9120():
    r = run("fixation", "--fixation-date", "2023-06-01")
    assert r["rate"] == 0.52 and r["ceiling"] == 9120
    assert r["basket"] == pytest.approx(9120 * .52 * 180)          # 853,632


def test_h4_fixation_2024_is_52_percent():
    assert run("fixation", "--fixation-date", "2024-06-01")["basket"] == pytest.approx(9430 * .52 * 180)


def test_h4_fixation_year_defaults_to_fixation_date():
    assert run("fixation", "--fixation-date", "2027-03-01")["basket"] == pytest.approx(9430 * .625 * 180)


def test_h4_fixation_unknown_ceiling_requires_override():
    assert raw("fixation", "--year", "2020", "--fixation-date", "2020-06-01").returncode != 0
    r = run("fixation", "--year", "2020", "--fixation-date", "2020-06-01", "--ceiling", "9000")
    assert r["basket"] == pytest.approx(9000 * .52 * 180)          # 9א(ז)(3): 2020–2024 → 52%


# ── H5: הצמדת מענקים עד 1 בינואר בשנת גיל הזכאות (9א(ג)(1)(ב)) ───────────
def test_h5_grant_indexed_to_jan1_of_eligibility_year():
    r = run("fixation", "--fixation-date", "2026-06-01", "--eligibility-date", "2024-02-29",
            "--grant", "1993-01-01:100000")
    # מדד ידוע ב-1.1.1993 = נובמבר 1992; ב-1.1.2024 = נובמבר 2023 (פרסום ב-15 לחודש)
    ratio = CPI["2023-11"] / CPI["1992-11"]
    mekadem = 0.35 * 9430 * 180 / (13750 * 32)                      # 1.3502
    assert r["reduction"] == pytest.approx(100_000 * ratio * mekadem, rel=1e-9)


# ── H6: שכירות — השוואה אחרי נקודות זיכוי ────────────────────────────────
def test_h6_rent_credit_points_age60():
    r = run("rent", "--monthly-rent", "12000", "--credit-points", "2.25", "--age60")
    gross = 84120 * .10 + (120720 - 84120) * .14 + (144000 - 120720) * .20     # 18,192 (121(ב)(1), בן 60+)
    assert r["regular"] == pytest.approx(gross - 2.25 * 2904)                  # 11,658
    assert r["ten"] == pytest.approx(14_400)
    assert "10%" not in r["best"]


# ── H11: הכנסה שאינה מיגיעה אישית — לוח 121(א) מעל הכנסת היגיעה ──────────
def test_h11_annual_nonlabor_brackets(tmp_path):
    f = write(tmp_path, {"year": 2026, "salary": 200000, "other_non_labor": 200000, "credit_points": 0})
    labor = 84120 * .10 + 36600 * .14 + (200000 - 120720) * .20                # 29,392
    nonlabor = (301200 - 200000) * .31 + (400000 - 301200) * .35               # 31% עד 301,200, אחר כך 35%
    assert run("annual", "--input", f)["total_tax"] == pytest.approx(labor + nonlabor)   # 95,344


def test_h11_rent_regular_stacks_on_other_income():
    r = run("rent", "--monthly-rent", "12000", "--other-income", "200000")
    assert r["regular"] == pytest.approx((301200 - 200000) * .31 + (344000 - 301200) * .35)   # 46,352


# ── H12: --year / אזהרת "נתוני 2026 בלבד" ───────────────────────────────
def test_h12_income_tax_2027_from_statute():
    gross = 84120 * .10 + 36600 * .14 + (228000 - 120720) * .20 + (300000 - 228000) * .31
    assert run("income-tax", "--income", "300000", "--year", "2027")["total_tax"] == pytest.approx(gross - 2.25 * 2904)


@pytest.mark.parametrize("args", [("ni", "--income", "20000", "--year", "2025"),
                                  ("car", "--price", "200000", "--year", "2027"),
                                  ("retained", "--accumulated", "3000000", "--year", "2025"),
                                  ("optimize", "--profit", "300000", "--step", "5000", "--year", "2025")])
def test_h12_warning_when_no_history(args):
    assert "נתוני 2026 בלבד" in out(*args)


def test_h12_annual_without_year_warns(tmp_path):
    f = write(tmp_path, {"salary": 100000})
    assert "לא צוינה שנת מס" in out("annual", "--input", f)


def test_h12_rent_2023_ceiling_5470():
    r = run("rent", "--monthly-rent", "7000", "--year", "2023")
    assert r["exempt"] == pytest.approx((7000 - (5470 - (7000 - 5470))) * 12 * .31)    # 36,720 × 31%


def test_h12_severance_2023_cap_13310():
    assert run("severance", "--grant", "400000", "--years", "3", "--last-salary", "22000",
               "--year", "2023")["exempt"] == pytest.approx(13310 * 3)


# ── H13: 102(ב)(3) — רכיב העבודה עד שווי ההטבה במימוש ──────────────────
def test_h13_options102_work_capped():
    r = run("options102", "--shares", "1000", "--sale-price", "50", "--avg-30d-before-grant", "80", "--public")
    assert r["work"] == 50_000 and r["capital"] == 0
    assert r["tax"] == pytest.approx(50_000 * .47)                 # 23,500


# ── M1: שבח — הסכום האינפלציוני חלק מהשבח (47), לא יוצר הפסד ריאלי ──────
def test_m1_shevach_loss_is_nominal():
    r = run("shevach", "--sale-price", "1000000", "--purchase-price", "3000000",
            "--purchase-date", "2005-01-01", "--sale-date", "2026-06-01")
    assert r["loss"] == pytest.approx(2_000_000) and r["real"] == 0 and r["tax"] == 0


def test_m1_shevach_inflation_capped_at_gain():
    r = run("shevach", "--sale-price", "3100000", "--purchase-price", "3000000", "--inflation-amount", "5000000",
            "--purchase-date", "2005-01-01", "--sale-date", "2026-06-01")
    assert r["inflation_amount"] == pytest.approx(100_000) and r["real"] == 0 and r["tax"] == 0


# ── M2: הפסד → מס 0 ───────────────────────────────────────────────────────
def test_m2_losses_zero_tax():
    r = run("capital-gain", "--gain", "-50000")
    assert r["tax"] == 0 and r["total"] == 0 and r["loss"] == 50_000
    assert run("options102", "--shares", "1000", "--sale-price", "100", "--exercise-price", "120")["tax"] == 0
    r = run("exit-tax", "--cost", "1000", "--sale-price", "100", "--purchase-date", "2015-01-01",
            "--departure-date", "2020-01-01", "--sale-date", "2022-01-01")
    assert r["tax"] == 0 and r["loss"] == 900


# ── M3: מס יציאה — רכישה < ניתוק < מכירה ───────────────────────────────
def test_m3_exit_tax_dates_validated():
    assert raw("exit-tax", "--cost", "100", "--sale-price", "1100", "--purchase-date", "2015-01-01",
               "--departure-date", "2020-01-01", "--sale-date", "2018-01-01").returncode != 0


# ── M4: פריסה אחורה לפי 8(ג)(3) — עד 6 שנות מס, לא "שנה לכל 4" ─────────
@pytest.mark.parametrize("years,expected", [(12, 6), (3, 3), (2.5, 3), (6, 6)])
def test_m4_severance_backward_spread(years, expected):
    r = run("severance", "--grant", "400000", "--years", str(years), "--last-salary", "22000")
    assert r["spread_years_back"] == expected and r["spread_forward"] == "discretionary"


# ── L3 / L1: קלט ─────────────────────────────────────────────────────────
def test_l3_optimize_step_zero_errors_fast():
    assert raw("optimize", "--profit", "1000000", "--step", "0", timeout=10).returncode != 0


@pytest.mark.parametrize("args", [("income-tax", "--income", "100000", "--credit-points", "-5"),
                                  ("severance", "--grant", "1000", "--years", "-2", "--last-salary", "1000"),
                                  ("rent", "--monthly-rent", "-500"),
                                  ("car", "--price", "200000", "--marginal-rate", "4.7")])
def test_l1_invalid_inputs_rejected(args):
    assert raw(*args).returncode != 0


def test_l1_annual_negative_withheld_rejected(tmp_path):
    f = write(tmp_path, {"year": 2026, "salary": 100000, "withheld": -5000})
    assert raw("annual", "--input", f).returncode != 0


# ── M12: 81ב(ב)(2) בלי --prev-excess — מסומן כהנחה ──────────────────────
def test_m12_prev_excess_assumption_flagged():
    assert "הנחה: לא הוזן --prev-excess" in out("retained", "--accumulated", "5000000", "--dividends", "2200000")
    assert "הנחה: לא הוזן --prev-excess" not in out("retained", "--accumulated", "5000000", "--dividends", "2200000",
                                                    "--prev-excess", "4000000")
    r = calc.retained_calc(5_000_000, dividends=2_200_000, prev_excess=4_000_000)
    assert r["prev_excess_assumed"] is False and r["prev_excess"] == 4_000_000


# ── M9: מנוע ההזדמנויות מחשב שכירות מעל הכנסה עסקית ───────────────────
def test_m9_rent_track_stacks_on_business_income():
    p = {"self_employed": True, "business_income": 400000, "rent_monthly_residential": 9000, "rent_track": "regular"}
    O = opportunities.scan(p, date(2026, 11, 29))
    rent = [o for o in O if "שכירות" in o["title"]][0]
    # 108,000 במדרגת 35% (מעל 400K ועד 560,280) מול 10%
    assert rent["value"] == round(108_000 * .35 - 108_000 * .10)        # 27,000


# ── M10: 81ב — אזהרת סעיף 86 ────────────────────────────────────────────
def test_m10_retained_advice_has_section_86_caveat():
    p = json.loads((ROOT / "tests" / "sample_client.json").read_text(encoding="utf-8"))
    r81 = [o for o in opportunities.scan(p, date(2026, 11, 29)) if o["key"] == "retained_2pct"][0]
    assert "86" in r81["action"] and r81["certainty"] != "גבוהה"


# ── H10: סך בר-השגה עקבי, חלופות בלעדיות, 62א לפני אופטימיזציה ──────────
COUNTED_SAMPLE = (160_000 - (1_465_800 * .05 + (2_000_000 - 1_465_800) * .06)    # דחיית רכישה 54,658
                  + (1_080_000 - 721_560) * .03 + (900_000 - 721_560) * .02          # פיצול מימוש 14,322
                  + 2 * 2904                                                          # תואר 2025–2026
                  + 4800 * 12 * .10                                                   # 10% → פטור
                  + .35 * 8000)                                                       # תרומות


def test_h10_total_is_consistent_set_and_62a_suspends(tmp_path):
    p = json.loads((ROOT / "tests" / "sample_client.json").read_text(encoding="utf-8"))
    O = opportunities.scan(p, date(2026, 11, 29))
    total, chosen = opportunities.best_consistent(O)
    assert total == pytest.approx(round(COUNTED_SAMPLE), abs=3)          # 83,348
    assert "salary_opt" not in chosen and "retained_2pct" not in chosen  # מושהים — 62א סביר (90%, מועסק 1)
    assert O[0]["key"] == "62a"                                          # החשיפה מוצגת ראשונה
    s = subprocess.run([sys.executable, str(SCRIPTS / "opportunities.py"), "--input", str(ROOT / "tests" / "sample_client.json"),
                        "--today", "2026-11-29"], capture_output=True, text=True, check=True).stdout
    assert "חיסכון מרבי בר-השגה" in s and "מתנגש" in s


def test_h10_62a_exposure_quantified():
    p = json.loads((ROOT / "tests" / "sample_client.json").read_text(encoding="utf-8"))
    ex = [o for o in opportunities.scan(p, date(2026, 11, 29)) if o["key"] == "62a"][0]
    # בעל שליטה — שיעורי מעסיק לפי טור 2 בלוח הרשמי של ב"ל (4.46% / 7.38%), לא שיעורי שכיר רגיל
    emp = (7703 * .0446 + (15000 - 7703) * .0738) * 12
    residual = 900_000 - 180_000 - emp

    def tax(x):   # 2026, 2.25 נקודות, כולל מס יסף 3%
        b = [(84120, .10), (120720, .14), (228000, .20), (301200, .31), (560280, .35), (float("inf"), .47)]
        t, prev = 0.0, 0.0
        for top, r in b:
            if x > prev:
                t += (min(x, top) - prev) * r
            prev = top
        return max(0.0, t - 2.25 * 2904) + max(0.0, x - 721_560) * .03
    attributed = tax(180_000 + residual) - tax(180_000)
    assert ex["value"] == round(attributed - residual * .23)            # ≈119,534 (שיעורי בעל שליטה)
    assert not ex["counted"] and ex["risk"]


def test_h10_exclusive_salary_vs_retained_when_62a_unlikely():
    p = json.loads((ROOT / "tests" / "sample_client.json").read_text(encoding="utf-8"))
    p["controlling_shareholder"]["employees"] = 5                         # 62א(א)(5) — לא חל
    O = opportunities.scan(p, date(2026, 11, 29))
    total, chosen = opportunities.best_consistent(O)
    assert "retained_2pct" in chosen and "salary_opt" not in chosen
    assert total == pytest.approx(round(COUNTED_SAMPLE) + 0.02 * (3_000_000 - 750_000), abs=3)   # + 45,000 בלבד
