"""
D05-F06 — מבקר מחשבונים · פרישה: מענקי פרישה/מוות (9(7א)), פריסה (8(ג)(3)), מס יסף (121ב), קיבוע זכויות (9א).
כל הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 9(7א) / 9א / 9א(ז) / 8(ג) / 121 / 121ב), לא דרך calc.py.
מדרגות 121(ב)(1) (הכנסה מיגיעה אישית), מקודדות כאן מהטבלה שבנוסח:
  2023: 81,480 / 116,760 / 187,440 / 260,520 / 542,160;  2024–2025: 84,120 / 120,720 / 193,800 / 269,280 / 560,280;
  2026–2027: 84,120 / 120,720 / 228,000 / 301,200 / 560,280;  שיעורים 10/14/20/31/35/47.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"

RATES = [0.10, 0.14, 0.20, 0.31, 0.35, 0.47]
TOPS = {
    2023: [81480, 116760, 187440, 260520, 542160],
    2024: [84120, 120720, 193800, 269280, 560280],
    2025: [84120, 120720, 193800, 269280, 560280],
    2026: [84120, 120720, 228000, 301200, 560280],
    2027: [84120, 120720, 228000, 301200, 560280],
}


def tax121(income: float, year: int) -> float:
    """מס לפי 121(ב)(1) בלי נקודות זיכוי, חישוב עצמאי."""
    tops, tax, lo = TOPS[year], 0.0, 0.0
    for r, hi in zip(RATES, tops + [float("inf")]):
        if income > lo:
            tax += (min(income, hi) - lo) * r
        lo = hi
    return tax


def raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def grant(*extra, year="2025", cp="0"):
    return run("retirement-grant", "--credit-points", cp, "--year", year, *extra)


# ── 9(7א)(א): פטור מענק פרישה ───────────────────────────────────────────
def test_retirement_exempt_salary_below_cap():
    # 9(7א)(א)(1): משכורת חודש לכל שנת עבודה; משכורת 10,000 < תקרה 13,750 → 4 × 10,000 = 40,000
    r = grant("--grant", "100000", "--years", "4", "--last-salary", "10000")
    assert r["exempt"] == 40000 and r["taxable"] == 60000 and r["per_year_exempt"] == 10000


@pytest.mark.parametrize("year,cap", [("2023", 13310), ("2024", 13750), ("2027", 13750)])
def test_retirement_exempt_cap_by_year(year, cap):
    # 9(7א)(א)(2): תקרה לשנת עבודה — 2023: 13,310; 2024–2027: 13,750. משכורת 20,000 → התקרה קובעת. 10 שנים.
    r = grant("--grant", "500000", "--years", "10", "--last-salary", "20000", year=year)
    assert r["per_year_exempt"] == cap and r["exempt"] == cap * 10 and r["taxable"] == 500000 - cap * 10


@pytest.mark.parametrize("salary,expected", [(13749, 13749), (13750, 13750), (13751, 13750)])
def test_retirement_cap_boundary(salary, expected):
    # 9(7א)(א)(1)-(2): גבול התקרה 13,750 (2025) — הנמוך מבין משכורת לתקרה
    r = grant("--grant", "1000000", "--years", "1", "--last-salary", str(salary))
    assert r["per_year_exempt"] == expected


def test_retirement_exempt_never_exceeds_grant():
    # 9(7א)(א)(1): "מענק הון ... עד סכום" — הפטור לא עולה על המענק: מענק 30,000, 5 × 10,000 = 50,000 → פטור 30,000
    r = grant("--grant", "30000", "--years", "5", "--last-salary", "10000")
    assert r["exempt"] == 30000 and r["taxable"] == 0 and r["tax_no_spread"] == 0


def test_retirement_partial_year_proportional():
    # 9(7א)(א)(2): "וחלק יחסי מסכום זה בשל עבודה בחלק משנה" — 2.5 שנים × 10,000 = 25,000
    r = grant("--grant", "100000", "--years", "2.5", "--last-salary", "10000")
    assert r["exempt"] == 25000 and r["taxable"] == 75000


def test_retirement_zero_inputs():
    # קלט אפס: 0 שנות עבודה / 0 משכורת → אין פטור סטטוטורי (9(7א)(א)(1)); המענק כולו חייב; מענק 0 → אין מס
    a = grant("--grant", "100000", "--years", "0", "--last-salary", "10000")
    b = grant("--grant", "100000", "--years", "5", "--last-salary", "0")
    c = grant("--grant", "0", "--years", "5", "--last-salary", "10000")
    assert a["exempt"] == 0 and a["taxable"] == 100000
    assert b["exempt"] == 0 and b["taxable"] == 100000
    assert c["taxable"] == 0 and c["tax_no_spread"] == 0 and c["tax_spread"] == 0


def test_retirement_negative_input_rejected():
    # קלט שלילי נדחה בשורת הפקודה (לא מחזיר תוצאה שקטה)
    for flag in ("--grant", "--years", "--last-salary"):
        args = {"--grant": "100000", "--years": "5", "--last-salary": "10000"}
        args[flag] = "-1"
        r = raw("retirement-grant", *sum(([k, v] for k, v in args.items()), []))
        assert r.returncode != 0, flag


def test_retirement_discretionary_exempt_capped_at_remainder():
    # 9(7א)(א)(1) סיפא: פטור עודף בשיקול דעת המנהל — לא יותר מהיתרה: מענק 100,000, סטטוטורי 40,000, קלט 500,000 → 60,000
    r = grant("--grant", "100000", "--years", "4", "--last-salary", "10000", "--discretionary-exempt", "500000")
    assert r["exempt_statutory"] == 40000 and r["exempt_discretionary"] == 60000 and r["taxable"] == 0


# ── 9(7א)(ב): מענק מוות ─────────────────────────────────────────────────
@pytest.mark.parametrize("year,salary,per_year", [
    ("2025", 10000, 20000),    # שתי משכורות 20,000 < 27,520
    ("2025", 20000, 27520),    # שתי משכורות 40,000 → תקרה 27,520 (2024–2027)
    ("2023", 20000, 26620),    # 2023: 26,620
    ("2025", 13760, 27520),    # גבול: 2 × 13,760 = 27,520 בדיוק
])
def test_death_grant_two_salaries_and_cap(year, salary, per_year):
    # 9(7א)(ב)(1)-(2): שתי משכורות לשנת עבודה, ובכל מקרה עד 27,520 (2024–2027) / 26,620 (2023)
    r = grant("--type", "death", "--grant", "1000000", "--years", "10", "--last-salary", str(salary), year=year)
    assert r["per_year_exempt"] == per_year and r["exempt"] == per_year * 10 and r["months_multiplier"] == 2


# ── 8(ג)(3): פריסה ───────────────────────────────────────────────────────
def test_spread_tax_matches_manual_brackets_2025():
    # 8(ג)(3): חלקים שנתיים שווים. חייב 162,500 (מענק 300,000, פטור 10×13,750), בלי נקודות זיכוי, שנת 2025
    r = grant("--grant", "300000", "--years", "10", "--last-salary", "20000")
    assert r["taxable"] == 162500
    by_n = {row["years"]: row["tax"] for row in r["table"]}
    for n in range(1, 7):
        assert by_n[n] == pytest.approx(n * tax121(162500 / n, 2025), abs=0.01)
    assert by_n[1] == pytest.approx(21892.0)      # 8,412 + 5,124 + 8,356 — חישוב ידני
    assert by_n[2] == pytest.approx(16250.0)      # 2 × (81,250 × 10%)


def test_spread_max_years_follows_work_years_capped_at_six():
    # 8(ג)(3): "בחלקים שנתיים שווים בשנות העבודה ... בלא יותר משש שנות המס" → min(6, ceil(שנות עבודה))
    for years, expected in [(0.5, 1), (1, 1), (2.2, 3), (3, 3), (6, 6), (7.2, 6), (30, 6)]:
        r = grant("--grant", "1000000", "--years", str(years), "--last-salary", "10000")
        assert r["max_spread_years"] == expected, years
        assert len(r["table"]) == expected


def test_spread_beyond_work_years_or_six_is_rejected():
    # 8(ג)(3) סיפא: מעבר ל-6 שנים/לשנות העבודה — רק בהיתר המנהל; פריסה לא שלמה אינה חוקית
    assert raw("retirement-grant", "--grant", "100000", "--years", "3", "--last-salary", "10000", "--spread-years", "4").returncode != 0
    assert raw("retirement-grant", "--grant", "100000", "--years", "10", "--last-salary", "10000", "--spread-years", "7").returncode != 0
    assert raw("retirement-grant", "--grant", "100000", "--years", "10", "--last-salary", "10000", "--spread-years", "2.5").returncode != 0


def test_spread_bracket_edge_2025_vs_2026():
    # 121(ב)(1): גבול מדרגת 20%/31% — 193,800 (2024–2025) מול 228,000 (2026–2027). חייב 250,000, בלי פריסה
    a = grant("--grant", "250000", "--years", "0", "--last-salary", "0", year="2025")
    b = grant("--grant", "250000", "--years", "0", "--last-salary", "0", year="2026")
    assert a["tax_no_spread"] == pytest.approx(45574.0)    # 8,412 + 5,124 + 14,616 + 17,422
    assert b["tax_no_spread"] == pytest.approx(41812.0)    # 8,412 + 5,124 + 21,456 + 6,820


def test_surtax_applies_without_spread_and_vanishes_with_spread():
    # 121ב(א),(ד): מס יסף 3% מעל 721,560 (2024–2027); 8(ג) חל על חישוב ההכנסה לעניין היסף → בפריסה ל-6 שנים אין יסף
    r = grant("--grant", "800000", "--years", "0", "--last-salary", "0", "--spread-years", "1")
    assert r["tax_no_spread"] == pytest.approx(tax121(800000, 2025) + 0.03 * (800000 - 721560))   # 266,069.2 + 2,353.2
    six = grant("--grant", "800000", "--years", "6", "--last-salary", "0")
    assert six["tax_spread"] == pytest.approx(6 * tax121(800000 / 6, 2025), abs=0.01)             # כל חלק 133,333 < סף היסף


# ── 9א: קיבוע זכויות ─────────────────────────────────────────────────────
@pytest.mark.parametrize("fix_date,year,ceiling,rate", [
    ("2012-06-01", 2012, 8190, 0.435),   # 9א(ז)(1)
    ("2024-06-01", 2024, 9430, 0.52),    # 9א(ז)(3) — 2020–2024
    ("2025-06-01", 2025, 9430, 0.57),     # 9א(ז)(4)
    ("2026-06-01", 2026, 9430, 0.575),    # 9א(ז)(5)
    ("2027-06-01", 2027, 9430, 0.625),    # 9א(ז)(6)
])
def test_fixation_basket_by_year(fix_date, year, ceiling, rate):
    # 9א(ג)(1)(א): סל = תקרת הקצבה המזכה × שיעור השנה × מכפיל 180; פטור חודשי = תקרה × שיעור
    r = run("fixation", "--fixation-date", fix_date)
    assert r["year"] == year
    assert r["basket"] == pytest.approx(ceiling * rate * 180)
    assert r["monthly_exempt"] == pytest.approx(ceiling * rate)


@pytest.mark.parametrize("year,rate", [(2015, 0.435), (2016, 0.49), (2019, 0.49), (2020, 0.52), (2028, 0.67), (2030, 0.67)])
def test_fixation_rate_transition_years(year, rate):
    # 9א(ז)(1)-(3) גבולות תחולה (2015|2016, 2019|2020) ו-67% מ-2028 (9א(ב)); תקרה מוזנת ידנית (שנים שאינן בנוסח)
    r = run("fixation", "--fixation-date", f"{year}-06-01", "--ceiling", "10000")
    assert r["rate"] == rate and r["basket"] == pytest.approx(10000 * rate * 180)


def test_fixation_before_2012_and_missing_ceiling_fail_loudly():
    # 9א(ז) מתחיל ב-2012; תקרה לשנה שאינה בנוסח (2022) — אין ברירת מחדל שקטה
    assert raw("fixation", "--fixation-date", "2011-06-01", "--ceiling", "8000").returncode != 0
    assert raw("fixation", "--fixation-date", "2022-06-01").returncode != 0


def test_fixation_grant_reduction_factor_2026():
    # 9א(ג)(1)(ב): מקדם = 35% × 9,430 × 180 ÷ (13,750 × 32) = 594,090 / 440,000; מענק 100,000 (ללא הצמדה — אחרי 1.1 שנת הזכאות)
    f = 0.35 * 9430 * 180 / (13750 * 32)
    r = run("fixation", "--fixation-date", "2026-06-01", "--grant", "2026-03-01:100000")
    assert r["factor"] == pytest.approx(f) and f == pytest.approx(1.35020, abs=1e-5)
    assert r["reduction"] == pytest.approx(100000 * f)
    assert r["remaining"] == pytest.approx(9430 * 0.575 * 180 - 100000 * f)


def test_fixation_grant_older_than_32_years_ignored():
    # 9א(ג)(1) "מענקים פטורים": לא יותר מ-32 שנות עבודה; מענק שהתקבל לפני ה-32 שנה שלפני הזכאות (1994-06-01) — לא מקטין
    r = run("fixation", "--fixation-date", "2026-06-01", "--grant", "1994-05-31:500000")
    assert r["reduction"] == 0 and r["remaining"] == pytest.approx(9430 * 0.575 * 180)


def test_fixation_reduction_floor_zero_and_negative_grant():
    # סל לא יורד מתחת לאפס (9א(ג)(2): הפטור לא עולה על היתרה); מענק שלילי נדחה
    r = run("fixation", "--fixation-date", "2026-06-01", "--grant", "2026-03-01:5000000", "--monthly-pension", "6000")
    assert r["remaining"] == 0 and r["monthly_exempt"] == 0
    assert raw("fixation", "--fixation-date", "2026-06-01", "--grant", "2026-03-01:-100").returncode != 0


def test_fixation_capital_exemption_capped_and_reduces_monthly():
    # 9א(ה)(2): פטור הוני מקטין את הפטור החודשי ב-סכום÷180; מבוקש מעל היתרה — מוגבל ליתרה
    basket = 9430 * 0.575 * 180
    a = run("fixation", "--fixation-date", "2026-06-01", "--capital-exemption", "180000")
    assert a["capital"] == 180000 and a["monthly_exempt"] == pytest.approx((basket - 180000) / 180)
    b = run("fixation", "--fixation-date", "2026-06-01", "--capital-exemption", "99999999")
    assert b["capital"] == pytest.approx(basket) and b["monthly_exempt"] == 0


def test_fixation_prior_commutation_reduces_basket():
    # 9א(ה)(2): היוון פטור קודם מופחת מהפטור (÷180): 90,000 → פטור חודשי מופחת ב-500, אך מוגבל לתקרה×שיעור (5,422.25)
    r = run("fixation", "--fixation-date", "2026-06-01", "--prior-commutation", "180000")
    assert r["remaining"] == pytest.approx(9430 * 0.575 * 180 - 180000)
    assert r["monthly_exempt"] == pytest.approx(9430 * 0.575 - 1000)


# ── 9(7א) × 9א: עקביות בין פקודות ─────────────────────────────────────
def test_severance_and_retirement_grant_agree_on_exempt_and_back_years():
    # אותו פטור 9(7א)(א) ואותו מספר שנות פריסה אחורה 8(ג)(3) בשתי הפקודות
    s = run("severance", "--grant", "400000", "--years", "7.5", "--last-salary", "18000", "--year", "2025")
    g = grant("--grant", "400000", "--years", "7.5", "--last-salary", "18000")
    assert s["exempt"] == g["exempt"] == 13750 * 7.5
    assert s["spread_years_back"] == g["max_spread_years"] == 6
