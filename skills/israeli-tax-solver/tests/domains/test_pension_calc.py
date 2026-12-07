"""
D04-F06 — פנסיה, קופות גמל וקרנות השתלמות: בדיקות מבקר.
כל ערך צפוי מחושב ידנית מנוסח החוק (lookup.py ordinance 47 / 45א / 9(7א) / 9א / 8(ג)), לא דרך calc.py.
כיסוי: pension (47, 45א), severance (9(7א), 8(ג)(3)), fixation (9א). לחוק הפיקוח על קופות גמל 23, לתקנות כללים תקנה 1
ולפקודה 87 אין חישוב ב-calc.py — ראו הדוח agents/out/D04/F06-report.md.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = _raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def pension(income, deposit, year=2025, *extra):
    return run("pension", "--income", str(income), "--deposit", str(deposit), "--year", str(year), *extra)


def step(res, prefix):
    return next(s for s in res["steps"] if s[0].startswith(prefix))


# ── 47(א)(7) עמית מוטב — סף 16% מהשכר הממוצע (2025: 24,069) ─────────────────────
def test_mutav_threshold_boundary_47a7():
    # 47(א)(7): "לא פחת מ־16%" — בדיוק 24,069 = עמית מוטב; 24,068 = לא
    assert pension(200000, 24069)["mutav"] is True
    assert pension(200000, 24068)["mutav"] is False


def test_mutav_employer_deposits_count_47a7():
    # 47(א)(7): "סכומים ששולמו בעדו" — הפקדות מעסיק נספרות: 10,000 + 14,069 = 24,069
    assert pension(200000, 10000, 2025, "--employer-deposits", "14069")["mutav"] is True
    assert pension(200000, 10000, 2025, "--employer-deposits", "14068")["mutav"] is False


def test_layer2_not_allowed_at_exact_threshold_47b1_2():
    # 47(ב1)(2) סיפא: אין ניכוי כשהסכומים "אינם עולים על 16%" — בדיוק 24,069: רק שכבה 1 = 11%×116,400 = 12,804
    r = pension(200000, 24069)
    assert step(r, "47(ב1)(1)")[2] == pytest.approx(12804)
    assert step(r, "47(ב1)(2)")[2] == 0
    assert r["deduction"] == pytest.approx(12804)


# ── 47(ב1)+45א(ה),(ו): שכבות מלאות ───────────────────────────────────────────
def test_full_layers_income_200k_2025():
    # הכנסה 200,000, הפקדה 60,000 (מעבר לכל השכבות): ניכוי 11%×116,400 + 11%×(200,000-116,400) = 22,000 (47(ב1)(1)+(2));
    # זיכוי: 5%×200,000 + 0.5%×200,000 = 11,000 (45א(ה)(2)(ב)(1),(ו)) → 35% = 3,850
    r = pension(200000, 60000)
    assert r["deduction"] == pytest.approx(22000)
    assert r["credit"] == pytest.approx(0.35 * 11000)
    assert r["optimal_deposit"] == pytest.approx(33000)
    assert 60000 - r["deduction"] - r["credit"] / 0.35 == pytest.approx(60000 - 33000)


def test_caps_at_double_qualifying_income_2025():
    # הכנסה 232,800 (=2×116,400) ו-400,000 נותנות אותו תקרה: ניכוי 11%×232,800 = 25,608; זיכוי 5.5%×232,800 = 12,804
    # (47(ב1)(1)+(2): "הכנסה נוספת" נעצרת ב-116,400 גם מעל 2.5×; 45א(ה)(2)(ב)(1),(ו): עד פעמיים 116,400)
    for inc in (232800, 400000):
        r = pension(inc, 80000)
        assert r["deduction"] == pytest.approx(25608), inc
        assert r["credit"] == pytest.approx(0.35 * 12804), inc


def test_income_below_qualifying_has_no_additional_income_47a5():
    # הכנסה 100,000 (<116,400): "הכנסה נוספת" = 0 (47(א)(5)(2)); ניכוי 11%×100,000 = 11,000; זיכוי 5%+0.5% = 5,500
    r = pension(100000, 30000)
    assert step(r, "47(ב1)(2)")[2] == 0
    assert r["deduction"] == pytest.approx(11000)
    assert r["credit"] == pytest.approx(0.35 * 5500)
    assert 30000 - r["deduction"] - r["credit"] / 0.35 == pytest.approx(30000 - 11000 - 5500)


def test_disability_insurance_deducted_removes_half_percent_45f():
    # 45א(ו): 0.5% רק ליחיד שלא נוכה לו ביטוח אובדן כושר לפי 32(14)(ב) → זיכוי 5% בלבד = 10,000 → 3,500
    r = pension(200000, 60000, 2025, "--disability-deducted")
    assert r["credit"] == pytest.approx(0.35 * 10000)
    assert r["deduction"] == pytest.approx(22000)


def test_insured_income_split_47_45a():
    # הכנסה 150,000 מזה מבוטחת 100,000 (הפקדות מעסיק), הפקדה עצמית 40,000 (2025):
    # הכנסה לעמית עצמאי = 116,400-100,000 = 16,400 → 11% = 1,804 (47(א)(3),(ב1)(1));
    # הכנסה נוספת = min(50,000 ; 150,000-116,400=33,600) = 33,600 → 11% = 3,696 (47(א)(5),(ב1)(2)) ⇒ ניכוי 5,500;
    # זיכוי 5%×(150,000-100,000) = 2,500 (45א(ה)(2)(ב)(2)(ב)) + 0.5%×50,000 = 250 (45א(ו)) ⇒ 2,750
    r = pension(150000, 40000, 2025, "--insured-income", "100000")
    assert step(r, "47(ב1)(1)")[2] == pytest.approx(1804)
    assert r["deduction"] == pytest.approx(5500)
    assert r["credit"] == pytest.approx(0.35 * 2750)


def test_year_2023_uses_2023_amounts():
    # 2023: הכנסה מזכה 112,800 (47(א)(1)(1)); סף מוטב 22,790. הכנסה 200,000, הפקדה 60,000:
    # ניכוי 11%×112,800 + 11%×(200,000-112,800) = 11%×200,000 = 22,000; זיכוי 5.5%×200,000 = 11,000
    r = pension(200000, 60000, 2023)
    assert pension(200000, 22790, 2023)["mutav"] is True and pension(200000, 22789, 2023)["mutav"] is False
    assert step(r, "47(ב1)(1)")[1] == 112800
    assert r["deduction"] == pytest.approx(22000)
    assert r["credit"] == pytest.approx(0.35 * 11000)


# ── לא עמית מוטב: 47(ב), 45א(ד) ─────────────────────────────────────────────
def test_not_mutav_full_benefit_47b_45a_d():
    # הכנסה שאינה מעבודה 100,000 (<164,400), הפקדה 16,500 (<24,069 → לא מוטב):
    # ניכוי 7% = 7,000 + 4% מ-100,000 = 4,000 (הפקדה עולה על 12% — 47(ב)(1)); זיכוי 5% = 5,000 + 0.5% = 500 (45א(ד),(ו))
    r = pension(100000, 16500)
    assert r["mutav"] is False
    assert r["deduction"] == pytest.approx(11000)
    assert r["credit"] == pytest.approx(0.35 * 5500)
    assert r["optimal_deposit"] == pytest.approx(16500)


def test_not_mutav_credit_floor_zero_income_45a_d1():
    # 45א(ד)(1): הגבוה מבין 2,268 לבין min(ההפקדה, 5% מההכנסה) — בהכנסה 0 ובהפקדה 5,000: בסיס זיכוי 2,268 → 793.8
    # (הניכוי 47(ב)(1) = 7%×0 = 0)
    r = pension(0, 5000, 2025)
    assert r["deduction"] == 0
    assert r["credit"] == pytest.approx(0.35 * 2268)


def test_zero_deposit_gives_no_benefit():
    # הפקדה 0 → אין ניכוי ואין זיכוי (45א(ב),47(ב1): רק על סכומים ששולמו)
    r = pension(200000, 0)
    assert r["deduction"] == 0 and r["credit"] == 0 and r["mutav"] is False


def test_no_double_dip_47c():
    # 47(ג),(ב2): סכום שנוכה לא יזכה גם בזיכוי ⇒ ניכוי + בסיס זיכוי ≤ ההפקדה. הפקדה 30,000 על הכנסה 200,000:
    # 12,804 + 6,196 = 19,000 ניכוי; 11,000 בסיס זיכוי; סה"כ 30,000 = ההפקדה
    r = pension(200000, 30000)
    assert r["deduction"] + r["credit"] / 0.35 <= 30000 + 1e-6
    assert r["deduction"] + r["credit"] / 0.35 == pytest.approx(30000)


def test_negative_input_rejected():
    # קלט שלילי נדחה בשכבת ה-CLI
    assert _raw("pension", "--income", "100000", "--deposit", "-5").returncode != 0
    assert _raw("pension", "--income", "-1", "--deposit", "5000").returncode != 0


def test_year_without_threshold_fails_loudly_47a7():
    # 47(א)(7) מפרסם סף רק ל-2023–2026 — ל-2027 נכשל במפורש (לא ממציא), ו---mutav-threshold מאפשר עקיפה
    r = _raw("pension", "--income", "200000", "--deposit", "30000", "--year", "2027")
    assert r.returncode != 0 and "סף עמית מוטב" in (r.stderr + r.stdout)
    r2 = run("pension", "--income", "200000", "--deposit", "30000", "--year", "2027", "--mutav-threshold", "26436")
    assert r2["mutav"] is True


# ── 9(7א)(א) פטור מענק פרישה + 8(ג)(3) פריסה ─────────────────────────────────
def sev(grant, years, salary, year=2025):
    return run("severance", "--grant", str(grant), "--years", str(years), "--last-salary", str(salary), "--year", str(year))


def test_severance_cap_binds_9_7a():
    # 9(7א)(א)(1)-(2): הנמוך מבין משכורת חודש ל-13,750 (2024–2027) × שנים: 10×13,750 = 137,500 → חייב 162,500
    r = sev(300000, 10, 20000)
    assert r["exempt"] == 137500 and r["taxable"] == 162500


def test_severance_salary_below_cap_and_part_year_9_7a():
    # משכורת 10,000 < תקרה; 5.5 שנים ("חלק יחסי"): 55,000 פטור; חייב 45,000
    r = sev(100000, 5.5, 10000)
    assert r["exempt"] == pytest.approx(55000) and r["taxable"] == pytest.approx(45000)


def test_severance_grant_below_exemption_9_7a():
    # מענק 50,000 < 10×12,000: הכל פטור
    r = sev(50000, 10, 12000)
    assert r["exempt"] == 50000 and r["taxable"] == 0


def test_severance_cap_by_year_2023_vs_2024_9_7a2():
    # 9(7א)(א)(2): 2023 — 13,310; 2024 — 13,750
    assert sev(100000, 1, 20000, 2023)["exempt"] == 13310
    assert sev(100000, 1, 20000, 2024)["exempt"] == 13750


def test_severance_zero_years_and_spread_8c3():
    # 0 שנות עבודה → אין פטור ואין פריסה; 8(ג)(3): עד שש שנות מס המסתיימות בשנת הקבלה — 7.2 שנים → 6; 0.5 → 1; 3.2 → 4
    r0 = sev(100, 0, 100)
    assert r0["exempt"] == 0 and r0["taxable"] == 100 and r0["spread_years_back"] == 0
    assert sev(500000, 7.2, 20000)["spread_years_back"] == 6
    assert sev(500000, 0.5, 20000)["spread_years_back"] == 1
    assert sev(500000, 3.2, 20000)["spread_years_back"] == 4


def test_severance_negative_rejected():
    assert _raw("severance", "--grant", "-1", "--years", "5", "--last-salary", "10000").returncode != 0


# ── 9א קיבוע זכויות: סל פטור = תקרה × שיעור × 180 ─────────────────────────────
def fix(date, *extra):
    return run("fixation", "--fixation-date", date, *extra)


@pytest.mark.parametrize("date,ceiling,rate", [
    ("2023-06-01", 9120, 0.52),    # 9א(א) תקרה 2023: 9,120; 9א(ז) 2020–2024: 52%
    ("2024-06-01", 9430, 0.52),
    ("2025-06-01", 9430, 0.57),    # 9א(ב): 2025: 57%
    ("2026-06-01", 9430, 0.575),   # 2026: 57.5%
    ("2027-06-01", 9430, 0.625),   # 2027: 62.5%
])
def test_fixation_basket_by_year_9a(date, ceiling, rate):
    r = fix(date)
    assert r["ceiling"] == ceiling and r["rate"] == rate
    assert r["basket"] == pytest.approx(ceiling * rate * 180)
    assert r["monthly_exempt"] == pytest.approx(ceiling * rate)


def test_fixation_2026_basket_value_9a():
    # 9,430 × 57.5% × 180 = 976,005
    assert fix("2026-06-01")["basket"] == pytest.approx(976005)


def test_fixation_grant_reduction_factor_9a_c1b():
    # 9א(ג)(1)(ב): מקדם = 35%×9,430×180 ÷ (13,750×32) = 594,090/440,000 = 1.350204…; מענק 100,000 שהתקבל ב-2026
    # (אחרי 1.1.2026 → ללא הצמדה) מקטין 135,020.45; יתרה 976,005 - 135,020.45
    r = fix("2026-06-01", "--grant", "2026-02-01:100000")
    f = 0.35 * 9430 * 180 / (13750 * 32)
    assert r["factor"] == pytest.approx(f)
    assert r["reduction"] == pytest.approx(100000 * f)
    assert r["remaining"] == pytest.approx(976005 - 100000 * f)
    assert r["monthly_exempt"] == pytest.approx((976005 - 100000 * f) / 180)


def test_fixation_grant_older_than_32_years_ignored_9a():
    # 9א(א) "מענקים פטורים": לא יותר מ-32 שנות עבודה — מענק מלפני 1.6.1994 (יום הזכאות 1.6.2026) אינו מקטין
    r = fix("2026-06-01", "--grant", "1993-01-01:100000")
    assert r["reduction"] == 0 and r["remaining"] == pytest.approx(976005)


def test_fixation_prior_commutation_exceeds_basket_clamps_zero_9a():
    r = fix("2026-06-01", "--prior-commutation", "2000000")
    assert r["remaining"] == 0 and r["monthly_exempt"] == 0


def test_fixation_capital_exemption_capped_by_remaining_9a():
    # בקשת פטור הוני 2,000,000 > סל 976,005 → מוגבלת ליתרה; נותר 0 לקצבה
    r = fix("2026-06-01", "--capital-exemption", "2000000")
    assert r["capital"] == pytest.approx(976005) and r["monthly_exempt"] == 0


def test_fixation_unlisted_year_requires_ceiling_9a():
    # 9א(א): תקרה רק ל-2012, 2023–2027 בנוסח; 2028 — נכשל עד שמזינים --ceiling; אז שיעור 67% (9א(ב))
    assert _raw("fixation", "--fixation-date", "2028-06-01").returncode != 0
    r = fix("2028-06-01", "--ceiling", "9500")
    assert r["basket"] == pytest.approx(9500 * 0.67 * 180)
    # לפני 2012 אין שיעור (9א(ז) מתחיל ב-2012)
    assert _raw("fixation", "--fixation-date", "2011-06-01").returncode != 0
