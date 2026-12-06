"""
D12-F06 — ביקורת עצמאית של calc.py trust-income (75ג, 75ו, 75ז, 75ח).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 75ו|75ז|121|121ב), לא דרך calc.py.
נתוני 121(א): 2026–2027: 31% עד 301,200 | 35% עד 560,280 | 47% מעל (הכנסה שאינה מיגיעה אישית);
              2024–2025: 31% עד 269,280 | 35% עד 560,280 | 47% מעל.
מס יסף 121ב(א): 3% על חלק מעל 721,560 (2024–2027), מעל 698,280 (2023).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
RES = ["--creator-resident-creation", "--beneficiary-resident-creation", "--creator-resident-year", "--beneficiary-resident-year"]
IRREV = ["--revocable-clauses", "none", "--affidavit", *RES]
DIST_OK = ["--reported-both", "--distribution-beneficiary-resident"]


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "trust-income", *args],
                       capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# --- 75ו(ד): שיעור מרבי על הכנסת הנאמן ---------------------------------------
def test_75vav_d_zero_income_zero_tax():
    # 75ו(ד): 0 × 47% = 0
    r = run("--year", "2026", *IRREV)
    assert r["mode"] == "trustee-75o" and r["total_tax"] == 0


@pytest.mark.parametrize("year", ["2024", "2025", "2026", "2027"])
def test_75vav_d_max_rate_47_all_years_no_surtax_no_brackets(year):
    # 75ו(ד): כל ההכנסה ב-47% (השיעור המרבי בסעיף 121(א)(3)) — 1,000,000 × 47% = 470,000, ללא מדרגות נמוכות
    r = run("--year", year, "--ordinary-income", "1000000", *IRREV)
    assert r["trustee_tax"] == pytest.approx(470000)
    assert r["max_rate"] == pytest.approx(0.47)


def test_75vav_h_special_only_taxed_at_own_rate():
    # 75ו(ה): הכנסה בשיעור מיוחד בלבד: 100,000 × 30% = 30,000 (ללא 47%)
    r = run("--year", "2026", "--special", "100000:0.30", *IRREV)
    assert r["trustee_tax"] == pytest.approx(30000)


def test_75vav_h_two_special_rates_plus_ordinary():
    # 75ו(ד)+(ה): 10,000×47% + 20,000×15% + 40,000×25% = 4,700 + 3,000 + 10,000 = 17,700
    r = run("--year", "2026", "--ordinary-income", "10000", "--special", "20000:0.15", "--special", "40000:0.25", *IRREV)
    assert r["trustee_tax"] == pytest.approx(17700)


# --- 75ז(ז): חלוקה — מועדים וגבולות ---------------------------------------------
def _dist(date, *extra, year="2026", ordinary="100000"):
    return run("--year", year, "--ordinary-income", ordinary, "--distributed", ordinary, "--distribution-date", date, *DIST_OK, *IRREV, *extra)


def test_75zayin_g1_day_before_deadline_attributed_to_beneficiary():
    # 75ז(ז)(1): שנת 2026 → 30.6.2027. חלוקה ב-29.6.2027 בזמן: הכל לנהנה: 100,000×31% = 31,000; הנאמן 0
    r = _dist("2027-06-29")
    assert r["distribution"]["deadline"] == "2027-06-30" and r["distribution"]["eligible"] is True
    assert r["trustee_tax"] == pytest.approx(0) and r["beneficiary_tax"] == pytest.approx(31000)


def test_75zayin_g1_day_after_deadline_stays_with_trustee():
    # 75ז(ז)(1): 1.7.2027 מאוחר: הכל אצל הנאמן 100,000×47% = 47,000
    r = _dist("2027-07-01")
    assert r["distribution"]["eligible"] is False
    assert r["total_tax"] == pytest.approx(47000) and r.get("beneficiary_tax") is None


def test_75zayin_g1_deadline_year_2027_is_30_6_2028():
    # 75ז(ז)(1): שנת 2027 → 30.6.2028 (שנה מאוחרת יותר, שנה מעוברת); 29.6.2028 בזמן
    r = _dist("2028-06-29", year="2027")
    assert r["distribution"]["deadline"] == "2028-06-30" and r["distribution"]["eligible"] is True


def test_75zayin_g1_report_filed_after_six_months_does_not_extend():
    # 75ז(ז)(1) "המוקדם": דוח הוגש 1.9.2027 (אחרי 30.6) — המועד נשאר 30.6.2027; חלוקה 15.7.2027 לא בזמן
    r = _dist("2027-07-15", "--report-date", "2027-09-01")
    assert r["distribution"]["deadline"] == "2027-06-30" and r["distribution"]["eligible"] is False


def test_75zayin_g1_report_filed_early_shortens_deadline():
    # 75ז(ז)(1) "המוקדם": דוח הוגש 1.2.2027; חלוקה 2.2.2027 (אחרי הדוח) לא בזמן; 31.1.2027 בזמן
    late = _dist("2027-02-02", "--report-date", "2027-02-01")
    early = _dist("2027-01-31", "--report-date", "2027-02-01")
    assert late["distribution"]["eligible"] is False
    assert early["distribution"]["eligible"] is True


@pytest.mark.parametrize("flag", ["--no-reported-both", "--no-distribution-beneficiary-resident"])
def test_75zayin_g_2_4_missing_condition_blocks_attribution(flag):
    # 75ז(ז)(2)–(4) / נהנה תושב ישראל: אי-קיום תנאי אחד שולל ייחוס → 47,000 אצל הנאמן
    r = run("--year", "2026", "--ordinary-income", "100000", "--distributed", "100000", "--distribution-date", "2027-03-01",
            "--reported-both", "--distribution-beneficiary-resident", flag, *IRREV)
    assert r["distribution"]["eligible"] is False
    assert r["total_tax"] == pytest.approx(47000)


def test_75zayin_g5_distribution_above_income_capped_at_income():
    # 75ז(ז): חולקו 250,000 מהכנסה של 100,000 → ייחוס עד 100,000 בלבד: נהנה 100,000×31% = 31,000, נאמן 0
    r = run("--year", "2026", "--ordinary-income", "100000", "--distributed", "250000", "--distribution-date", "2027-03-01", *DIST_OK, *IRREV)
    assert r["beneficiary_attributed"] == pytest.approx(100000)
    assert r["trustee_tax"] == pytest.approx(0) and r["total_tax"] == pytest.approx(31000)


def test_75zayin_g5_proportional_split_by_source():
    # 75ז(ז)(5): רגילה 300,000 + מיוחדת 100,000@25%; חולקו 100,000 = 25% מכל מקור
    # נהנה: 75,000×31% + 25,000×25% = 23,250 + 6,250 = 29,500 ; נאמן: 225,000×47% + 75,000×25% = 105,750 + 18,750 = 124,500
    r = run("--year", "2026", "--ordinary-income", "300000", "--special", "100000:0.25", "--distributed", "100000",
            "--distribution-date", "2027-03-01", *DIST_OK, *IRREV)
    assert r["beneficiary_tax"] == pytest.approx(29500)
    assert r["trustee_tax"] == pytest.approx(124500)
    assert r["total_tax"] == pytest.approx(154000)


# --- הנהנה: גבולות מדרגה 121(א) ושנים -------------------------------------------
def _benef(other, attrib, year="2026"):
    r = run("--year", year, "--ordinary-income", str(attrib), "--distributed", str(attrib), "--distribution-date", f"{int(year)+1}-03-01",
            "--beneficiary-other-income", str(other), *DIST_OK, *IRREV)
    return r["beneficiary_tax"]


def test_121a_beneficiary_straddles_31_35_boundary_2026():
    # 121(א)(1)-(2) 2026: הכנסה אחרת 301,199 + 10 מיוחסות: 1×31% + 9×35% = 0.31 + 3.15 = 3.46
    assert _benef(301199, 10) == pytest.approx(3.46)


def test_121a_bracket_boundary_differs_between_2025_and_2026():
    # הכנסה אחרת 269,280 + 1,000: 2025 (35% מעל 269,280) = 350 ; 2026 (31% עד 301,200) = 310
    assert _benef(269280, 1000, "2025") == pytest.approx(350)
    assert _benef(269280, 1000, "2026") == pytest.approx(310)


def test_121a_beneficiary_straddles_35_47_boundary():
    # 121(א)(2)-(3) 2026: אחרת 560,000 + 1,000: 280×35% + 720×47% = 98 + 338.4 = 436.4
    assert _benef(560000, 1000) == pytest.approx(436.4)


def test_121b_surtax_on_beneficiary_stacked_over_threshold():
    # 121ב(א) 2026: אחרת 700,000 + 100,000 מיוחסות: 100,000×47% = 47,000 ; מס יסף (800,000−721,560)×3% = 2,353.20 → 49,353.20
    assert _benef(700000, 100000) == pytest.approx(49353.20)


def test_121b_surtax_2023_threshold_698280():
    # 121ב(א) 2023: סף 698,280. אחרת 698,280 + 10,000: 10,000×47% = 4,700 ; יסף 10,000×3% = 300 → 5,000
    assert _benef(698280, 10000, "2023") == pytest.approx(5000)


# --- 75ז(ח): יוצר כבר שומה ---------------------------------------------------------
def _creator(ordinary, other=0, year="2026"):
    r = run("--year", year, "--ordinary-income", str(ordinary), "--creator-other-income", str(other), "--election-75z8",
            "--single-creator-resident", "--revocable-clauses", "2", *RES)
    return r["total_tax"]


def test_75zayin_h_creator_at_560280_boundary():
    # 75ז(ח)+121(א): 301,200×31% + 259,080×35% = 93,372 + 90,678 = 184,050
    assert _creator(560280) == pytest.approx(184050)


def test_75zayin_h_creator_one_shekel_into_surtax():
    # 75ז(ח)+121ב: 721,561: 184,050 + (721,560−560,280)×47% + 1×47% + 1×3%
    # = 184,050 + 161,280×0.47 (75,801.60) + 0.47 + 0.03 = 259,852.10
    assert _creator(721561) == pytest.approx(259852.10)


def test_75zayin_h_no_trustee_max_rate_applied_to_creator():
    # 75ז(ח): היוצר הוא בר החיוב — לא 47% מרבי: 100,000×31% = 31,000 (ולא 47,000)
    assert _creator(100000) == pytest.approx(31000)


# --- 75ג/75ז(א): סיווג ותושבות --------------------------------------------------
def test_75g_clause10_no_affidavit_is_revocable_even_without_clauses():
    # 75ג פסקה (10): אי-מסירת תצהיר = הדירה
    r = run("--year", "2026", "--revocable-clauses", "none", "--no-affidavit", *RES)
    assert r["revocable"] is True


def test_75g_any_single_clause_makes_revocable_despite_affidavit():
    # 75ג "נאמנות הדירה": אחת מהפסקאות די (פסקה 9: חילופי נהנים) גם עם תצהיר
    r = run("--year", "2026", "--revocable-clauses", "9", "--affidavit", *RES)
    assert r["revocable"] is True and r["revocable_clauses"][0]["n"] == 9


@pytest.mark.parametrize("cc,bc,cy,by,expected", [
    (True, True, True, False, True),     # יוצר תושב בשנה
    (True, True, False, True, True),     # נהנה תושב בשנה
    (True, True, False, False, False),   # אף אחד בשנה
    (False, True, True, True, False),    # יוצר לא תושב ביצירה
    (True, False, True, True, False),    # נהנה לא תושב ביצירה
])
def test_75zayin_a1_residency_matrix(cc, bc, cy, by, expected):
    # 75ז(א)(1): במועד היצירה גם יוצר וגם נהנה תושבים, ובשנת המס אחד לפחות תושב
    def f(name, v): return [f"--{'' if v else 'no-'}{name}"]
    r = run("--year", "2026", "--revocable-clauses", "none", "--affidavit", *f("creator-resident-creation", cc),
            *f("beneficiary-resident-creation", bc), *f("creator-resident-year", cy), *f("beneficiary-resident-year", by))
    assert r["resident_trust"] is expected


def test_75zayin_a1_all_creators_deceased_needs_resident_beneficiary():
    # 75ז(א)(1) סיפא: יוצרים נפטרו — מספיק נהנה תושב בשנה
    yes = run("--year", "2026", "--revocable-clauses", "none", "--affidavit", "--all-creators-deceased", "--beneficiary-resident-year")
    no = run("--year", "2026", "--revocable-clauses", "none", "--affidavit", "--all-creators-deceased", "--no-beneficiary-resident-year")
    assert yes["resident_trust"] is True and no["resident_trust"] is False and no["mode"] == "no-calc"


@pytest.mark.parametrize("c,sec", [("foreign-beneficiary", "75ח(ב)"), ("foreign-creator", "75ח(ג)"),
                                   ("creator-died-foreign-beneficiaries", "75ח(ד)")])
def test_75het_cessation_sections(c, sec):
    # 75ח(ב),(ג),(ד): מפנה לסעיף הנכון ואינו ממציא מס יציאה
    r = run("--year", "2026", "--cessation", c)
    assert r["cessation"]["section"] == sec and r["mode"] == "no-calc" and "total_tax" not in r


# --- קלט שלילי / לא תקין ------------------------------------------------------------
@pytest.mark.parametrize("args", [
    ["--ordinary-income", "-1"],
    ["--distributed", "-5"],
    ["--special", "-100:0.25"],
    ["--special", "100:1.5"],
    ["--special", "100"],
    ["--revocable-clauses", "10"],
    ["--cessation", "nonsense"],
])
def test_invalid_input_rejected(args):
    r = run("--year", "2026", *args, ok=False)
    assert r.returncode != 0


# --- באג שנמצא (xfail עד תיקון) ---------------------------------------------------------
def test_121b_surtax_includes_special_rate_income_of_beneficiary():
    # 121ב(א): "הכנסתו החייבת" כוללת גם הכנסה בשיעור מיוחד (הגדרה בסעיף 1, 121ב(ה)).
    # אחרת 700,000 + 100,000 מיוחסת בשיעור 25%: מס 25,000 ; יסף (800,000−721,560)×3% = 2,353.20 → 27,353.20 (calc נותן 25,000)
    r = run("--year", "2026", "--special", "100000:0.25", "--distributed", "100000", "--distribution-date", "2027-03-01",
            "--beneficiary-other-income", "700000", *DIST_OK, *IRREV)
    assert r["beneficiary_tax"] == pytest.approx(27353.20)
