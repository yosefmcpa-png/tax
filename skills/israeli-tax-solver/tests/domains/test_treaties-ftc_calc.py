"""
D15-F06 — מבקר מחשבונים: אמנות מס וזיכוי ממס זר (ftc-individual, ftc direct, ftc company-indirect).
כל הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py: ordinance 126, 199, 200, 201, 204, 205א, 206, 207ב, 121, 33א),
ולא דרך calc.py. פרמטרי 2026 (121(ב)(1) מדרגות יגיעה אישית): 84,120 / 120,720 / 228,000 / 301,200 → 10/14/20/31%,
מעל 301,200 — 35% עד 560,280, 47% מעל; נקודת זיכוי 2,904 (33א) × 2.25 = 6,534. 2025: מדרגה שלישית עד 193,800,
רביעית עד 269,280. מס חברות 23% (126(א)).
מס הכנסה אחרי נקודות זיכוי (חישוב ידני): 84,120→1,878 · 120,720→7,002 · 228,000→28,458 · 301,200→51,150 ·
300,000→50,778 · 560,280→141,828.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
A = pytest.approx


def _run(*args, check=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                       capture_output=True, text=True, timeout=30)
    if not check:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def ind(income, foreign, tax, *extra, year="2026"):
    return _run("ftc-individual", "--ordinary-income", str(income), "--foreign-ordinary", str(foreign),
                "--foreign-tax", str(tax), "--year", year, *extra)


def indirect(*args):
    return _run("ftc", "--mode", "company-indirect", *args)


# ── ftc-individual: תקרה לפי 204(א),(ג) ─────────────────────────────────────

def test_cap_binds_excess_carried_204c_205a():
    # 204(ג): יחס 60,000/300,000=0.2 × מס 50,778 = 10,155.6; מס זר 12,000 → זיכוי 10,155.6, עודף 1,844.4 (205א(א))
    r = ind(300000, 60000, 12000)
    assert r["il_tax_on_ordinary"] == A(50778)
    assert r["income_ratio"] == A(0.2)
    assert r["ordinary_cap"] == A(10155.6)
    assert r["total_credit"] == A(10155.6)
    assert r["ordinary_excess_new"] == A(1844.4)
    assert r["net_il_tax_ordinary"] == A(50778 - 10155.6)


def test_foreign_tax_below_cap_full_credit_no_excess_204a():
    # 204(א): מס זר 5,000 < תקרה 10,155.6 → זיכוי מלא, אין עודף
    r = ind(300000, 60000, 5000)
    assert r["total_credit"] == A(5000) and r["ordinary_excess_new"] == 0


def test_foreign_tax_equal_to_cap_exactly_no_excess_204a():
    # גבול: מס זר = התקרה בדיוק → זיכוי = התקרה, עודף 0 (205א חל רק כשמס החוץ "עלה" על הזיכוי)
    r = ind(300000, 60000, 10155.6)
    assert r["total_credit"] == A(10155.6) and r["ordinary_excess_new"] == A(0, abs=1e-6)


def test_all_income_foreign_ratio_one_204c():
    # יחס 1 → תקרה = כל המס 28,458 (228,000 אחרי 6,534 נק' זיכוי); מס זר 100,000 → עודף 71,542
    r = ind(228000, 228000, 100000)
    assert r["income_ratio"] == A(1.0)
    assert r["ordinary_cap"] == A(28458)
    assert r["ordinary_excess_new"] == A(71542)
    assert r["net_il_tax_ordinary"] == A(0, abs=1e-6)


def test_zero_foreign_income_zero_cap_all_excess_204c_205a():
    # הכנסות חוץ מהסל 0 → יחס 0 → תקרה 0; כל המס הזר הופך לעודף (205א(א))
    r = ind(300000, 0, 1000)
    assert r["income_ratio"] == 0 and r["ordinary_cap"] == 0
    assert r["total_credit"] == 0 and r["ordinary_excess_new"] == A(1000)


def test_zero_total_income_no_division_by_zero_204c():
    # כלל ההכנסה 0 → יחס לא מוגדר; אין מס ואין זיכוי, כל המס הזר עודף
    r = ind(0, 0, 500)
    assert r["il_tax_on_ordinary"] == 0 and r["ordinary_cap"] == 0
    assert r["total_credit"] == 0 and r["ordinary_excess_new"] == A(500)


def test_zero_foreign_tax_zero_credit_204a():
    r = ind(300000, 60000, 0)
    assert r["total_credit"] == 0 and r["ordinary_excess_new"] == 0
    assert r["ordinary_cap"] == A(10155.6)


def test_income_below_credit_points_tax_zero_cap_zero_204c_33a():
    # 50,000×10%=5,000 < 6,534 נקודות זיכוי → מס 0 → תקרה 0 (אין זיכוי מעבר למס)
    r = ind(50000, 50000, 3000)
    assert r["il_tax_on_ordinary"] == 0 and r["ordinary_cap"] == 0
    assert r["ordinary_excess_new"] == A(3000)


@pytest.mark.parametrize("income,expected_tax", [
    (84120, 1878),            # סוף מדרגת 10%: 8,412 − 6,534
    (84121, 1878.14),         # שקל אחד ב-14%
    (120720, 7002),           # 8,412 + 5,124 − 6,534
    (228000, 28458),          # + 107,280×20% = 21,456
    (301200, 51150),          # + 73,200×31%; סוף מדרגת 31% (121(ב)(1)(ד))
    (301201, 51150.35),       # שקל ראשון ב-35% (121(א)(2))
    (560280, 141828),         # + 259,080×35%
])
def test_bracket_boundaries_cap_equals_full_tax_when_all_foreign_121_204c(income, expected_tax):
    # כל ההכנסה זרה → תקרה = מס ההכנסה על כלל ההכנסה הרגילה (204(ג)) בגבולות המדרגות 2026
    r = ind(income, income, 0)
    assert r["il_tax_on_ordinary"] == A(expected_tax, abs=0.01)
    assert r["ordinary_cap"] == A(expected_tax, abs=0.01)


def test_top_bracket_47_percent_121a3():
    # 700,000: 148,362 (עד 560,280) + 139,720×47% = 65,668.4 → 214,030.4 − 6,534 = 207,496.4
    r = ind(700000, 700000, 0)
    assert r["il_tax_on_ordinary"] == A(207496.4)


def test_year_2025_brackets_differ_121_204c():
    # 2025: 8,412 + 5,124 + 73,080×20% (14,616) + 75,480×31% (23,398.8) + 30,720×35% (10,752) = 62,302.8 − 6,534 = 55,768.8
    r = ind(300000, 60000, 12000, year="2025")
    assert r["il_tax_on_ordinary"] == A(55768.8)
    assert r["ordinary_cap"] == A(11153.76)
    assert r["ordinary_excess_new"] == A(12000 - 11153.76)


def test_surtax_excluded_from_cap_documented_assumption_204c_121b():
    # הנחה מתועדת ב-calc: "מס הכנסה" = ללא מס יסף 121ב — האם 204(ג) כולל מס יסף: לאמת (ראו דוח).
    # 800,000: 148,362 + 239,720×47% (112,668.4) = 261,030.4 − 6,534 = 254,496.4; יחס 0.125 → 31,812.05
    r = ind(800000, 100000, 50000)
    assert r["il_tax_on_ordinary"] == A(254496.4)
    assert r["ordinary_cap"] == A(31812.05)


def test_credit_points_zero_raises_tax_and_cap_33a():
    # 0 נקודות: מס 300,000 = 57,312 (לפני נקודות); יחס 0.2 → תקרה 11,462.4
    r = ind(300000, 60000, 20000, "--credit-points", "0")
    assert r["il_tax_on_ordinary"] == A(57312)
    assert r["ordinary_cap"] == A(11462.4)


# ── עודף זיכוי מועבר — 205א(א) ──────────────────────────────────────────────

def test_carry_forward_uses_remaining_cap_after_current_205a():
    # תקרה 10,155.6; מס שוטף 4,000; נשאר 6,155.6 → ניצול עודף ישן 6,155.6 מתוך 8,000; יתרה 1,844.4
    r = ind(300000, 60000, 4000, "--carry-forward", "8000")
    assert r["ordinary_credit_current"] == A(4000)
    assert r["ordinary_credit_carry"] == A(6155.6)
    assert r["ordinary_carry_left"] == A(1844.4)
    assert r["total_credit"] == A(10155.6)
    assert r["ordinary_excess_new"] == 0


def test_carry_forward_without_current_foreign_tax_205a():
    # שנה בלי מס זר שוטף, עדיין הכנסות חוץ מאותו מקור: ניתן להפחית עודף 3,000 (בתוך התקרה)
    r = ind(300000, 60000, 0, "--carry-forward", "3000")
    assert r["ordinary_credit_carry"] == A(3000) and r["ordinary_carry_left"] == 0


def test_carry_forward_larger_than_cap_remainder_stays_205a():
    # עודף ישן 50,000 > תקרה 10,155.6 → מנוצל 10,155.6, נשאר 39,844.4
    r = ind(300000, 60000, 0, "--carry-forward", "50000")
    assert r["ordinary_credit_carry"] == A(10155.6) and r["ordinary_carry_left"] == A(39844.4)


# ── חסימות: 200(ב), 201(א), 207ב ─────────────────────────────────────────────

def test_non_resident_no_credit_200b():
    # 200(ב): לא תושב באותה שנה → אין זיכוי, גם לא מעודף קודם (העודף נשמר)
    r = ind(300000, 60000, 5000, "--non-resident", "--carry-forward", "2000")
    assert r["total_credit"] == 0 and r["blocked"]
    assert r["ordinary_carry_left"] == A(2000)


def test_exempt_foreign_income_no_credit_201a():
    # 201(א): הכנסת חוץ פטורה בישראל → מסי החוץ אינם מופחתים
    r = ind(300000, 60000, 5000, "--exempt")
    assert r["total_credit"] == 0 and r["blocked"]


def test_payment_lag_24_months_boundary_207b():
    # 207ב: "לא יאוחר מעשרים וארבעה חודשים" — בדיוק 24 → בר זיכוי; מעל 24 → לא בשנה זו
    ok = ind(300000, 60000, 5000, "--lag-months", "24")
    late = ind(300000, 60000, 5000, "--lag-months", "24.5")
    assert ok["total_credit"] == A(5000) and not ok["paid_late"]
    assert late["total_credit"] == 0 and late["paid_late"]


# ── הכנסה בשיעור מיוחד — 204(ב) ──────────────────────────────────────────────

def test_special_rate_cap_is_il_tax_on_that_income_204b():
    # 100,000 × 25% = 25,000 תקרה; מס זר 15,000 → זיכוי 15,000, אין עודף
    r = ind(300000, 60000, 0, "--special-income", "100000", "--special-rate", "0.25", "--special-foreign-tax", "15000")
    assert r["special_cap"] == A(25000) and r["special_credit_current"] == A(15000) and r["special_excess_new"] == 0


def test_special_rate_foreign_tax_above_cap_excess_204b_205a():
    # מס זר 30,000 > 25,000 → זיכוי 25,000, עודף 5,000
    r = ind(300000, 60000, 0, "--special-income", "100000", "--special-rate", "0.25", "--special-foreign-tax", "30000")
    assert r["special_credit_current"] == A(25000) and r["special_excess_new"] == A(5000)


def test_special_basket_independent_of_ordinary_basket_204a_204b():
    # סלים נפרדים: עודף בסל הרגיל אינו מנוצל כנגד תקרת הסל המיוחד
    r = ind(300000, 60000, 12000, "--special-income", "100000", "--special-rate", "0.25", "--special-foreign-tax", "10000")
    assert r["ordinary_credit_current"] == A(10155.6) and r["special_credit_current"] == A(10000)
    assert r["total_credit"] == A(20155.6)


def test_special_carry_uses_remaining_special_cap_205a():
    # תקרה 25,000; שוטף 15,000; עודף ישן 12,000 → מנוצל 10,000, נשאר 2,000
    r = ind(300000, 60000, 0, "--special-income", "100000", "--special-rate", "0.25",
            "--special-foreign-tax", "15000", "--special-carry", "12000")
    assert r["special_credit_carry"] == A(10000) and r["special_carry_left"] == A(2000)


def test_special_rate_zero_gives_zero_cap_204b():
    # הכנסה בשיעור מס 0 בישראל → המס החל 0 → אין זיכוי
    r = ind(300000, 60000, 0, "--special-income", "100000", "--special-rate", "0", "--special-foreign-tax", "5000")
    assert r["special_cap"] == 0 and r["special_credit_current"] == 0 and r["special_excess_new"] == A(5000)


# ── קלט פסול ───────────────────────────────────────────────────────────────

def test_foreign_ordinary_exceeding_total_rejected_204c():
    # 204(ג): הכנסות החוץ הן חלק מכלל ההכנסה הרגילה
    r = _run("ftc-individual", "--ordinary-income", "100000", "--foreign-ordinary", "100001", "--foreign-tax", "1", check=False)
    assert r.returncode != 0 and "Traceback" not in r.stderr


@pytest.mark.parametrize("flag", ["--ordinary-income", "--foreign-ordinary", "--foreign-tax"])
def test_negative_inputs_rejected(flag):
    base = {"--ordinary-income": "100000", "--foreign-ordinary": "10000", "--foreign-tax": "100"}
    base[flag] = "-1"
    args = [x for kv in base.items() for x in kv]
    r = _run("ftc-individual", *args, check=False)
    assert r.returncode != 0 and "Traceback" not in r.stderr


# ── ftc direct (199–201, 206) ─────────────────────────────────────────────────

def test_direct_credit_capped_at_israeli_tax_excess_foreign_200a():
    # 100,000 × 25% = 25,000; מס זר 30,000 → זיכוי 25,000, עודף 5,000, מס נטו 0
    r = _run("ftc", "--mode", "direct", "--foreign-income", "100000", "--foreign-tax", "30000", "--israeli-rate", "0.25")
    assert r["credit"] == A(25000) and r["net_il_tax"] == 0


def test_direct_foreign_tax_below_israeli_tax_200a():
    # מס זר 10,000 < 25,000 → זיכוי 10,000, נטו 15,000
    r = _run("ftc", "--mode", "direct", "--foreign-income", "100000", "--foreign-tax", "10000", "--israeli-rate", "0.25")
    assert r["credit"] == A(10000) and r["net_il_tax"] == A(15000)


def test_direct_zero_income_zero_credit_200a():
    r = _run("ftc", "--mode", "direct", "--foreign-income", "0", "--foreign-tax", "500", "--israeli-rate", "0.25")
    assert r["credit"] == 0 and r["net_il_tax"] == 0


# ── זיכוי עקיף לחברה — 126(ג)–(ה) ─────────────────────────────────────────────

def test_indirect_grossed_up_dividend_126c_126d():
    # 126(ג): מגולם = 100,000+20,000 = 120,000; מס 23% = 27,600; זיכוי עקיף 20,000 (126(ד)) → 7,600. ללא בקשה: 23,000
    r = indirect("--dividend", "100000", "--holding", "0.3", "--underlying-tax", "20000")
    assert r["indirect"]["grossed_up"] == A(120000)
    assert r["indirect"]["il_tax"] == A(27600) and r["indirect"]["net_il_tax"] == A(7600)
    assert r["direct"]["net_il_tax"] == A(23000)
    assert r["best"] == "indirect"


def test_indirect_with_withholding_126c_126d():
    # ניכוי במקור 5,000: ללא בקשה זיכוי ישיר 5,000 → 18,000; בבקשה זיכוי 25,000 מתוך 27,600 → 2,600
    r = indirect("--dividend", "100000", "--holding", "0.3", "--underlying-tax", "20000", "--withholding", "5000")
    assert r["direct"]["net_il_tax"] == A(18000)
    assert r["indirect"]["credit"] == A(25000) and r["indirect"]["net_il_tax"] == A(2600)


def test_indirect_credit_capped_at_tax_lost_not_carried_126e():
    # 126(ה): זיכוי לא יעלה על המס; לא חל 205א. מגולם 140,000×23% = 32,200; זיכויים 40,000+10,000=50,000 → 32,200; אבוד 17,800
    r = indirect("--dividend", "100000", "--holding", "0.5", "--underlying-tax", "40000", "--withholding", "10000")
    assert r["indirect"]["credit"] == A(32200) and r["indirect"]["net_il_tax"] == 0
    assert r["indirect"]["lost_credit"] == A(17800)


def test_indirect_holding_threshold_25_percent_126c():
    # 126(ג) "25% או יותר": 25% בדיוק — מותר; 24.99% — נדחה
    ok = indirect("--dividend", "100000", "--holding", "0.25", "--underlying-tax", "20000")
    assert ok["indirect"]["net_il_tax"] == A(7600)
    low = _run("ftc", "--mode", "company-indirect", "--dividend", "100000", "--holding", "0.2499",
               "--underlying-tax", "20000", check=False)
    assert low.returncode != 0 and "Traceback" not in low.stderr


def test_indirect_zero_underlying_tax_no_benefit_126c():
    # מס חברות זר 0 → מגולם = דיבידנד; שתי החלופות זהות 23,000; "best" = direct (אין חיסכון)
    r = indirect("--dividend", "100000", "--holding", "0.3", "--underlying-tax", "0")
    assert r["direct"]["net_il_tax"] == A(23000) and r["indirect"]["net_il_tax"] == A(23000)
    assert r["best"] == "direct"


def test_indirect_zero_dividend_126c():
    r = indirect("--dividend", "0", "--holding", "0.3", "--underlying-tax", "0")
    assert r["direct"]["net_il_tax"] == 0 and r["indirect"]["net_il_tax"] == 0


def test_indirect_proportional_attribution_from_subsidiary_profit_126c():
    # שיטת הייחוס (הנחת calc, לא נוסח החוק): רווח 120,000, מס 20,000, אחרי מס 100,000. דיבידנד 50,000 → מס מיוחס 10,000.
    # מגולם 60,000 × 23% = 13,800 − 10,000 = 3,800
    r = indirect("--dividend", "50000", "--holding", "0.3", "--sub-profit", "120000", "--sub-tax", "20000")
    assert r["underlying_tax"] == A(10000)
    assert r["indirect"]["net_il_tax"] == A(3800)


def test_indirect_corporate_rate_23_percent_126a():
    # 126(א): 23% — דיבידנד 200,000 בלי מס זר → מס 46,000
    r = indirect("--dividend", "200000", "--holding", "0.4", "--underlying-tax", "0")
    assert r["rate"] == A(0.23) and r["direct"]["il_tax"] == A(46000)


def test_indirect_missing_holding_clean_error_126c():
    r = _run("ftc", "--mode", "company-indirect", "--dividend", "100000", "--underlying-tax", "20000", check=False)
    assert r.returncode != 0 and "Traceback" not in r.stderr
