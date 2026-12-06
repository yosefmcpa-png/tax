"""
D24-F06 — מבקר מחשבונים: עידוד השקעות, מו"פ ומשקיעים מלאכים.
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py angels_law 2,3; ordinance 91, 121ב), ולא דרך calc.py.
חוק לעידוד תעשייה עתירת ידע (הוראת שעה): 2(ג) זיכוי = min(מזכה, 4,000,000 פחות קודמות) × שיעור רווח הון (25% / 30% מהותי);
2(ו) הפחתת סכומים שהתקבלו; 2(ד) העברה; 3(ב) חלון 4 חודשים לפני – 12 אחרי; 3(ג) תקרה 5.5 מ' ועד הרווח הריאלי.
הערה: בתחום 'encouragement' (51, 51ג) אין פקודת calc — אין מה לבדוק מספרית.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
A = pytest.approx


def _run(*args, check=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "angels", *args],
                       capture_output=True, text=True, timeout=30)
    if not check:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    out = r.stdout
    return json.loads(out.split("```json", 1)[1].split("```", 1)[0]), out


def credit(*args):
    return _run("--mode", "credit", *args)[0]


def roll(*args):
    return _run("--mode", "rollover", *args)[0]


def test_s2c_basic_credit_regular_25pct():
    # 2(ג) + 91(ב)(1): 1,000,000 × 25% = 250,000
    r = credit("--inv", "1000000:2025-06-01")
    assert r["rate"] == 0.25 and r["credit_total"] == A(250000)


def test_s2c_significant_shareholder_30pct():
    # 2(ג) + 91(ב)(2): בעל מניות מהותי 30% → 300,000
    r = credit("--inv", "1000000:2025-06-01", "--significant")
    assert r["credit_total"] == A(300000)


def test_s2c_cap_4m_binds():
    # 2(ג) "סכום ההשקעה המרבי" 4,000,000: השקעה 5M → בסיס 4M × 25% = 1,000,000
    r = credit("--inv", "5000000:2025-06-01")
    assert r["credit_total"] == A(1000000)


def test_s2c_cap_exactly_at_limit():
    # גבול: 4,000,000 בדיוק → 1,000,000
    assert credit("--inv", "4000000:2025-06-01")["credit_total"] == A(1000000)


def test_s2c_prior_investments_reduce_cap():
    # 2(ג): מרבי = 4M − 1.5M קודמות = 2.5M; השקעה 3M → בסיס 2.5M × 25% = 625,000
    assert credit("--inv", "3000000:2025-06-01:1500000")["credit_total"] == A(625000)


def test_s2c_prior_exhausts_or_exceeds_cap_gives_zero():
    # 2(ג): קודמות 4M ומעלה → מרבי 0 (לא שלילי) → זיכוי 0
    assert credit("--inv", "1000000:2025-06-01:4000000")["credit_total"] == 0
    assert credit("--inv", "1000000:2025-06-01:5000000")["credit_total"] == 0


def test_s2f_received_amounts_reduce_qualifying():
    # 2(ו): 1,000,000 − 300,000 שהתקבלו = 700,000 × 25% = 175,000
    r = credit("--inv", "1000000:2025-06-01", "--received", "300000")
    assert r["qualifying"] == A(700000) and r["credit_total"] == A(175000)


def test_s2f_received_exceeds_investment_gives_zero():
    # 2(ו): קיבל יותר מההשקעה → מזכה 0, לא שלילי
    r = credit("--inv", "1000000:2025-06-01", "--received", "2000000")
    assert r["qualifying"] == 0 and r["credit_total"] == 0


def test_s2d_carryforward_of_unused_credit():
    # 2(ד): זיכוי 250,000; מס זמין 100,000 → מנוצל 100,000, מועבר 150,000
    r = credit("--inv", "1000000:2025-06-01", "--tax-available", "100000")
    assert r["used"] == A(100000) and r["carried_forward"] == A(150000)


def test_s2d_zero_tax_available_carries_everything():
    # 2(ד): אין מס — הכול מועבר (אין החזר)
    r = credit("--inv", "1000000:2025-06-01", "--tax-available", "0")
    assert r["used"] == 0 and r["carried_forward"] == A(250000)


def test_s2c_surtax_addition_from_taxable_income_2025():
    # 2(ג) סיפא + 121ב(א): הכנסה חייבת 1,000,000, סף 721,560 → מס יסף 3% × 278,440 = 8,353.20
    # תוספת = min(1,000,000×25% = 250,000 ; 8,353.20) = 8,353.20; סה"כ 258,353.20
    r = credit("--inv", "1000000:2025-06-01", "--taxable-income", "1000000")
    assert r["surtax_addition"] == A(8353.2) and r["credit_total"] == A(258353.2)


def test_s2c_surtax_addition_includes_capital_2pct_2025():
    # 121ב(א1): הכנסה הונית 900,000 → 2% × (900,000 − 721,560 = 178,440) = 3,568.80; בנוסף 8,353.20 → 11,922
    r = credit("--inv", "1000000:2025-06-01", "--taxable-income", "1000000", "--capital-income", "900000")
    assert r["surtax_addition"] == A(11922.0)


def test_s2c_surtax_addition_capped_by_investment_times_rate():
    # 2(ג) סיפא: מס יסף בפועל 500,000 > 250,000 → התוספת 250,000; סה"כ 500,000
    r = credit("--inv", "1000000:2025-06-01", "--surtax-paid", "500000")
    assert r["surtax_addition"] == A(250000) and r["credit_total"] == A(500000)


def test_s2c_no_surtax_below_threshold():
    # 121ב(א): הכנסה חייבת 700,000 < 721,560 → אין מס יסף → אין תוספת
    r = credit("--inv", "1000000:2025-06-01", "--taxable-income", "700000")
    assert r["surtax_addition"] == 0 and r["credit_total"] == A(250000)


def test_s2a_benefit_period_and_notice_year():
    # 2(א): תקופת ההטבה מתחילת שנת ההשקעה עד תום 3 שנים; 2(ב)(7): הודעה בדוח השנה שלאחר ההשקעה
    inv = credit("--inv", "1000000:2025-06-01")["investments"][0]
    assert inv["hold_from"] == "2025-01-01" and inv["hold_to"] == "2028-06-01" and inv["notice_year"] == 2026


@pytest.mark.parametrize("d,out", [("2023-07-30", True), ("2023-07-31", False),
                                    ("2026-12-31", False), ("2027-01-01", True)])
def test_s1a_temporary_period_boundaries_warn(d, out):
    # 1(א)/2(ב)(1): תקופת הוראת השעה 31.7.2023–31.12.2026 (כולל) — מחוץ לה אזהרה
    _, md = _run("--mode", "credit", "--inv", f"1000000:{d}")
    assert ("מחוץ לתקופת הוראת השעה" in md) is out


def test_s2_zero_investment_gives_zero():
    # 2(ג): השקעה 0 → זיכוי 0
    assert credit("--inv", "0:2025-06-01")["credit_total"] == 0


def test_negative_inputs_rejected():
    # קלט שלילי נדחה
    assert _run("--mode", "credit", "--inv", "-1000:2025-06-01", check=False).returncode != 0
    assert _run("--mode", "credit", "--inv", "1000:2025-06-01", "--received", "-5", check=False).returncode != 0
    assert _run("--mode", "credit", "--inv", "1000:2025-06-01:-5", check=False).returncode != 0


def test_s3b_window_boundaries_inclusive():
    # 3(ב): חתימה 1.5.2025 → חלון 1.1.2025 (4 חודשים לפני) עד 1.5.2026 (12 אחרי)
    r = roll("--inv", "100000:2025-01-01", "--inv", "100000:2026-05-01", "--signing-date", "2025-05-01", "--real-gain", "1000000")
    assert r["window_from"] == "2025-01-01" and r["window_to"] == "2026-05-01"
    assert [i["in_window"] for i in r["investments"]] == [True, True] and r["deduction_total"] == A(200000)


def test_s3b_one_day_outside_window_no_deduction():
    # 3(ב): יום לפני החלון / יום אחריו — אין ניכוי
    r = roll("--inv", "100000:2024-12-31", "--inv", "100000:2026-05-02", "--signing-date", "2025-05-01", "--real-gain", "1000000")
    assert [i["in_window"] for i in r["investments"]] == [False, False] and r["deduction_total"] == 0


def test_s3b_month_end_signing_window():
    # 3(ב): חתימה 31.3.2025 → 4 חודשים לפני = 30.11.2024 (אין 31.11); 12 אחרי = 31.3.2026
    r = roll("--inv", "1:2025-06-01", "--signing-date", "2025-03-31", "--real-gain", "1")
    assert r["window_from"] == "2024-11-30" and r["window_to"] == "2026-03-31"


def test_s3c_total_limited_by_real_gain():
    # 3(ג): סך הניכוי ≤ רווח הון ריאלי: השקעות 600k+600k, רווח 1,000,000 → 1,000,000; מס שנדחה 25% = 250,000
    r = roll("--inv", "600000:2025-06-01", "--inv", "600000:2025-07-01", "--signing-date", "2025-05-01", "--real-gain", "1000000")
    assert r["deduction_total"] == A(1000000) and r["tax_deferred_estimate"] == A(250000) and r["taxable_now"] == 0


def test_s3c_per_investment_cap_5_5m():
    # 3(ג)(2): 6M → 5.5M (רווח 10M); עם קודמות 1M → 4.5M
    kw = ("--signing-date", "2025-05-01", "--real-gain", "10000000")
    assert roll("--inv", "6000000:2025-06-01", *kw)["deduction_total"] == A(5500000)
    assert roll("--inv", "6000000:2025-06-01:1000000", *kw)["deduction_total"] == A(4500000)


def test_s3c_zero_gain_zero_deduction_and_significant_rate():
    # 3(ג): רווח 0 → ניכוי 0; 3 + 91(ב)(2): מהותי 30% → דחיית מס 300,000 על ניכוי 1,000,000
    assert roll("--inv", "100000:2025-06-01", "--signing-date", "2025-05-01", "--real-gain", "0")["deduction_total"] == 0
    r = roll("--inv", "1000000:2025-06-01", "--signing-date", "2025-05-01", "--real-gain", "1000000", "--significant")
    assert r["tax_deferred_estimate"] == A(300000)


def test_s3b_out_of_window_investment_does_not_consume_gain_pool():
    # 3(ב),(ג): השקעה מחוץ לחלון אינה מנצלת את מאגר הרווח; השנייה בחלון מנוכה במלואה (500,000)
    r = roll("--inv", "800000:2023-09-01", "--inv", "500000:2025-06-01", "--signing-date", "2025-05-01", "--real-gain", "600000")
    assert r["deduction_total"] == A(500000)


def test_s3b_min_holding_6_months():
    # 3(ב): החזקה מינימלית 6 חודשים ממועד ההשקעה: 15.1.2025 → 15.7.2025
    r = roll("--inv", "100:2025-01-15", "--signing-date", "2025-05-01", "--real-gain", "100")
    assert r["investments"][0]["min_hold_until"] == "2025-07-15"


def test_s3a_signing_outside_period_warns():
    # 3(א): יום חתימה אחרי 31.12.2026 אינו מכירה מזכה — אזהרה
    _, md = _run("--mode", "rollover", "--inv", "100:2027-02-01", "--signing-date", "2027-01-01", "--real-gain", "100")
    assert "אינה 'מכירה מזכה'" in md


def test_s3_rollover_requires_signing_date_and_gain():
    assert _run("--mode", "rollover", "--inv", "1:2025-06-01", "--real-gain", "1", check=False).returncode != 0
    assert _run("--mode", "rollover", "--inv", "1:2025-06-01", "--signing-date", "2025-05-01", check=False).returncode != 0


# ── ממצאי ביקורת (באגים אפשריים) — xfail עד להחלטה/תיקון; ראו agents/out/D24/F06-report.md ──
@pytest.mark.xfail(reason="F06-1: תקרת 4M ב-2(ג) אינה מצטברת בין השקעות באותה קריאה (כל --inv נבדקת לבד)", strict=True)
def test_s2c_cap_cumulative_across_investments_same_company():
    # 2(ג): "בהפחתת השקעות אחרות ... באותה חברת מו"פ שניתן בשלהן זיכוי" — 3M+3M → בסיס מקסימלי 4M → 1,000,000
    assert credit("--inv", "3000000:2025-06-01", "--inv", "3000000:2025-07-01")["credit_total"] == A(1000000)


@pytest.mark.xfail(reason="F06-2: השקעה מחוץ לתקופת הוראת השעה מקבלת זיכוי אף שהאזהרה אומרת 'אינה מזכה'", strict=True)
def test_s2b1_investment_outside_temporary_period_gets_no_credit():
    # 2(ב)(1): השקעה "בתקופת הוראת השעה" בלבד — 1.1.2027 אינה מזכה → זיכוי 0
    assert credit("--inv", "1000000:2027-01-01")["credit_total"] == 0
