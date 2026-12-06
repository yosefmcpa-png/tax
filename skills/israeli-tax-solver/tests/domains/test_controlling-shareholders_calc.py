"""
D08-F06 — מבקר מחשבונים: בעלי שליטה (withdrawal-3t1, loan-3i, pc-62a). מקרי קצה וגבולות.
כל ערך צפוי חושב ביד מנוסח החוק (lookup.py ordinance 3(ט1) / 3(י) / 62א / 121 / 121ב / 125ב; interest_3i_regs 2-3), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# ───────────── 3(ט1) משיכות ─────────────

def test_3t1_de_minimis_exactly_100k_is_exempt():
    # 3(ט1)(1): "שלא עלה ... על מאה אלף" — בדיוק 100,000 בשתי השנים אינו משיכה; בסיס 0
    c = run("withdrawal-3t1", "--amount", "100000", "--peak-current", "100000", "--peak-prior", "100000")["cash"]
    assert c["de_minimis"] is True and c["base"] == 0


def test_3t1_de_minimis_lost_at_100001_current_year():
    # 3(ט1)(1): 100,001 > 100,000 ביום כלשהו בשנת המס → כל הסכום נספר (לא רק העודף)
    c = run("withdrawal-3t1", "--amount", "100001")["cash"]
    assert c["de_minimis"] is False and c["base"] == 100001


def test_3t1_de_minimis_lost_by_prior_year_peak_only():
    # 3(ט1)(1): "ביום כלשהו בשנת המס שלפניה" — שיא 100,001 בשנה קודמת מבטל את הפטור גם אם השנה 50,000
    c = run("withdrawal-3t1", "--amount", "50000", "--peak-current", "50000", "--peak-prior", "100001")["cash"]
    assert c["de_minimis"] is False and c["base"] == 50000


def test_3t1_credit_balance_exceeding_withdrawal_gives_zero_base_not_negative():
    # 3(ט1)(6)(א): 300,000 − יתרת זכות 450,000 → אין הכנסה (לא שלילית)
    c = run("withdrawal-3t1", "--amount", "300000", "--credit-balance", "450000")["cash"]
    assert c["base"] == 0


def test_3t1_credit_and_bank_loan_both_deducted():
    # 3(ט1)(6)(א)(1)+(2): 500,000 − 100,000 − 200,000 = 200,000
    c = run("withdrawal-3t1", "--amount", "500000", "--credit-balance", "100000", "--bank-loan", "200000")["cash"]
    assert c["base"] == 200000


def test_3t1_dividend_limited_to_share_of_profits_rest_is_business():
    # 3(ט1)(2)(א): דיבידנד "בהתאם לחלקו" ברווחים: 300,000 × 50% = 150,000; היתרה 250,000 לפי (ג) עסק
    c = run("withdrawal-3t1", "--amount", "400000", "--profits", "yes", "--distributable-profits", "300000",
            "--profit-share", "0.5")["cash"]
    assert c["dividend_part"] == 150000 and c["other_part"] == 250000


def test_3t1_no_profits_employment_vs_business_label():
    # 3(ט1)(2)(ב) עובד-מעביד → 2(2); אחרת (ג) → 2(1). הבסיס זהה
    a = run("withdrawal-3t1", "--amount", "200000", "--profits", "no", "--employment")["cash"]
    b = run("withdrawal-3t1", "--amount", "200000", "--profits", "no")["cash"]
    assert "2(2)" in a["other_kind"] and "2(1)" in b["other_kind"] and a["other_part"] == b["other_part"] == 200000


def test_3t1_charge_year_is_end_of_year_after_withdrawal():
    # 3(ט1)(1) "מועד החיוב" (1): תום שנת המס שלאחר שנת המשיכה
    assert run("withdrawal-3t1", "--amount", "200000", "--year", "2025")["cash"]["charge_year"] == 2026
    assert run("withdrawal-3t1", "--amount", "200000", "--year", "2024")["cash"]["charge_year"] == 2025


def test_3t1_dividend_rate_30pct_no_surtax_below_threshold():
    # 125ב(2): 30% על 200,000 = 60,000; הכנסה כוללת < 721,560 (121ב(א)) → יסף 0
    d = run("withdrawal-3t1", "--amount", "200000", "--profits", "yes")["cash"]["dividend_tax"]
    assert d["tax"] == pytest.approx(60000) and d["surtax"] == 0 and d["total"] == pytest.approx(60000)


def test_3t1_dividend_surtax_straddling_threshold():
    # 121ב(א): הכנסה אחרת 650,000 + דיבידנד 100,000 = 750,000; יסף 3% × (750,000−721,560)=853.2 (2% של (א1) לא חל: הוני 100,000 < סף)
    d = run("withdrawal-3t1", "--amount", "100000", "--peak-current", "100001", "--profits", "yes",
            "--other-income", "650000")["cash"]["dividend_tax"]
    assert d["surtax"] == pytest.approx(853.2) and d["tax"] == pytest.approx(30000)


def test_3t1_dividend_surtax_capital_2pct_121b_a1():
    # 121ב(א)+(א1): דיבידנד 1,000,000 בלבד: 3%×278,440 + 2%×278,440 = 8,353.2 + 5,568.8 = 13,922
    d = run("withdrawal-3t1", "--amount", "1000000", "--profits", "yes")["cash"]["dividend_tax"]
    assert d["surtax"] == pytest.approx(13922)


def test_3t1_business_part_above_47_bracket_start():
    # 121(א)(3): כל 100,000 מעל 560,280 → 47%; הכנסה אחרת 600,000 → סה"כ 700,000 < סף יסף → 47,000
    o = run("withdrawal-3t1", "--amount", "100001", "--peak-current", "100001", "--profits", "no",
            "--other-income", "600000")["cash"]["other_tax"]
    assert o["total"] == pytest.approx(100001 * 0.47)


def test_3t1_asset_use_value_floor_and_payments():
    # 3(ט1)(7): הגבוה משווי שוק/שיעור×עלות; 1,000,000 × 6.53% (3(ט), 2026) = 65,300; בניכוי תשלומים 5,300 = 60,000
    a = run("withdrawal-3t1", "--asset-cost", "1000000", "--use-payments", "5300", "--market-use-value", "0")["asset"]
    assert a["annual_use_value"] == pytest.approx(60000)


def test_3t1_asset_market_value_higher_than_floor_and_partial_year():
    # 3(ט1)(7): שווי שוק 80,000 > 65,300; 73 ימים → 80,000×73/365 = 16,000
    a = run("withdrawal-3t1", "--asset-cost", "1000000", "--market-use-value", "80000", "--use-days", "73")["asset"]
    assert a["annual_use_value"] == pytest.approx(16000)


def test_3t1_asset_credit_exceeds_cost_gives_zero_charge():
    # 3(ט1)(6)(ב): עלות 500,000 − יתרת זכות 700,000 → 0
    a = run("withdrawal-3t1", "--asset-cost", "500000", "--asset-credit", "700000")["asset"]
    assert a["charge_base"] == 0


def test_3t1_apartment_loan_deducted_only_for_apartment_and_floored():
    # 3(ט1)(6)(ב)(2): דירה 2,000,000 − הלוואה 2,500,000 → 0; לא-דירה: ללא ניכוי
    assert run("withdrawal-3t1", "--asset-cost", "2000000", "--apartment", "--apartment-loan", "2500000")["asset"]["charge_base"] == 0
    assert run("withdrawal-3t1", "--asset-cost", "2000000", "--apartment-loan", "2500000")["asset"]["charge_base"] == 2000000


def test_3t1_interim_3t_interest_fully_paid_is_zero():
    # 3(ט1)(8)+3(ט): ריבית רעיונית 400,000×6.53%×365/365=26,120; שולמה 30,000 → הפרש 0 (לא שלילי)
    c = run("withdrawal-3t1", "--amount", "400000", "--interim-days", "365", "--interest-paid", "30000")["cash"]
    assert c["interim_3t"]["difference"] == 0


def test_3t1_interim_3t_interest_full_year():
    # 400,000 × 6.53% = 26,120 ; בניכוי ריבית ששולמה 20,000 = 6,120
    c = run("withdrawal-3t1", "--amount", "400000", "--interim-days", "365", "--interest-paid", "20000")["cash"]
    assert c["interim_3t"]["difference"] == pytest.approx(6120)


def test_3t1_zero_input_is_noop():
    # קלט אפס: אין משיכה ואין נכס
    r = run("withdrawal-3t1")
    assert r["cash"] == {"amount": 0} and r["asset"] == {"cost": 0}


def test_3t1_negative_amount_rejected():
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "withdrawal-3t1", "--amount", "-1"], capture_output=True, text=True)
    assert r.returncode != 0


# ───────────── 3(י) + תקנות 2–3 ─────────────

@pytest.mark.parametrize("year,rate", [(2023, 0.029), (2024, 0.0518), (2025, 0.0502), (2026, 0.049)])
def test_3i_rate_by_year_full_year(year, rate):
    # תקנה 2(א): שיעור שנתי לפי שנה (נוסח: 2023 2.9%, 2024 5.18%, 2025 5.02%, 2026 4.90%); 1,000,000 × שיעור × 365/365
    r = run("loan-3i", "--principal", "1000000", "--year", str(year))
    assert r["rate"] == pytest.approx(rate) and r["difference"] == pytest.approx(1_000_000 * rate)


def test_3i_leap_year_366_days_over_365():
    # תקנה 2(א): ימים/365 גם בשנה מעוברת — 366 ימים ב-2024: 1,000,000×5.18%×366/365 = 51,941.92
    r = run("loan-3i", "--principal", "1000000", "--days", "366", "--year", "2024")
    assert r["difference"] == pytest.approx(51941.92, abs=0.01)


def test_3i_accrued_equal_to_imputed_gives_zero():
    # תקנה 3: בדיוק שוויון → הפרש 0 (49,000 − 49,000)
    assert run("loan-3i", "--principal", "1000000", "--interest-accrued", "49000")["difference"] == pytest.approx(0)


def test_3i_zero_principal_and_zero_days():
    # קלט אפס
    assert run("loan-3i", "--principal", "0")["difference"] == 0
    assert run("loan-3i", "--principal", "1000000", "--days", "0")["difference"] == 0


def test_3i_corporate_tax_23pct_and_individual_lender_none():
    # 3(י)(1) הכנסה לפי 2(4); 126(א) 23%: 49,000 × 23% = 11,270. מלווה יחיד — ללא מס חברות
    assert run("loan-3i", "--principal", "1000000")["tax_if_company"] == pytest.approx(11270)
    assert run("loan-3i", "--principal", "1000000", "--lender-individual")["tax_if_company"] is None


def test_3i_back_to_back_rate_zero_gives_zero():
    # תקנה 2(ב): גב-אל-גב עם שיעור 0 → ריבית רעיונית 0
    assert run("loan-3i", "--principal", "1000000", "--actual-rate", "0")["difference"] == 0


def test_3i_year_without_data_refused_not_guessed():
    # תקנה 2(א)/5א: שנה ללא שיעור בנוסח — סירוב (לא ניחוש)
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "loan-3i", "--principal", "1", "--year", "2027"], capture_output=True, text=True)
    assert r.returncode != 0


# ───────────── 62א ─────────────

def _pres(total="1000000", service="700000", months="22", employees="3.5"):
    return run("pc-62a", "--total-income", total, "--service-income", service, "--months", months, "--employees", employees)["presumption"]


def test_62a3_exact_boundaries_all_hold():
    # 62א(א)(3): "70% או יותר", "22 חודשים לפחות"; (א)(5): פחות מארבעה מועסקים (3.5) → חזקה חלה
    assert _pres()["applies"] is True


def test_62a3_just_below_70pct():
    # 699,999/1,000,000 < 70% → לא חלה
    assert _pres(service="699999")["applies"] is False


def test_62a3_21_months_not_enough():
    # (א)(3): 21 < 22
    assert _pres(months="21")["applies"] is False


def test_62a5_four_employees_exempts():
    # (א)(5): "ארבעה מועסקים או יותר" — 4 מוציא את החזקה; 3.99 לא
    assert _pres(employees="4")["applies"] is False
    assert _pres(employees="3.99")["applies"] is True


def test_62a3_zero_total_income_no_presumption():
    # קלט אפס: אין הכנסה → אין בדיקת חזקה (ולא חלוקה באפס)
    assert "presumption" not in run("pc-62a", "--total-income", "0", "--service-income", "0")


def test_62a_a1_profitability_exactly_25pct_not_enough():
    # (א1)(1)(ב): "עלה על 25%" — בדיוק 25% (250,000/1,000,000) אינו מספיק → אין ייחוס
    q = run("pc-62a", "--activity-income", "1000000", "--activity-taxable", "250000")["a1"]
    assert q["profitability_gt_25"] is False and q["attributed"] == 0


def test_62a_a1_attribution_formula_and_profit_share():
    # (א1)(1): 400,000 − 25%×(1,000,000−200,000) = 200,000; חלק 50% ברווחים → 100,000
    q = run("pc-62a", "--activity-income", "1000000", "--activity-taxable", "400000", "--related-payments", "200000",
            "--profit-share", "0.5")["a1"]
    assert q["attribution_before_share"] == pytest.approx(200000) and q["attributed"] == pytest.approx(100000)


def test_62a_a1_cap_30m_per_controller_boundary():
    # (א1)(1)(א): "נמוכה מ-30 מיליון × מספר בעלי השליטה" — בדיוק 30M לבעל שליטה אחד: לא נמוכה; לשניים: נמוכה
    one = run("pc-62a", "--activity-income", "30000000", "--activity-taxable", "15000000")["a1"]
    two = run("pc-62a", "--activity-income", "30000000", "--activity-taxable", "15000000", "--controllers", "2")["a1"]
    assert one["income_below_cap"] is False and one["attributed"] == 0
    assert two["income_below_cap"] is True and two["attributed"] > 0


def test_62a_a1_negative_taxable_no_attribution():
    # הפסד (הכנסה חייבת שלילית): רווחיות < 25% ואין בסיס שלילי
    q = run("pc-62a", "--activity-income", "1000000", "--activity-taxable", "-100000")["a1"]
    assert q["attributed"] == 0 and q["attribution_before_share"] == 0


def test_62a_a1_exemption_750k_boundary():
    # (א1)(2)(ג)(2): "לא עלה על 750 אלף" — 750,000 פטור; 750,001 לא. (ג)(1): אין בעל שליטה בחברה אחרת
    base = ["pc-62a", "--activity-income", "1000000", "--activity-taxable", "400000", "--material-holder", "--no-other-company"]
    assert run(*base, "--prev-accumulated", "750000")["a1"]["exempt_2c"] is True
    assert run(*base, "--prev-accumulated", "750001")["a1"]["exempt_2c"] is False


def test_62a_a1_exemption_denied_if_controller_in_other_company():
    # (א1)(2)(ג)(1): בעל שליטה בחברה אחרת — אין פטור גם אם הרווחים הנצברים נמוכים
    q = run("pc-62a", "--activity-income", "1000000", "--activity-taxable", "400000", "--material-holder",
            "--other-company", "--prev-accumulated", "0")["a1"]
    assert q["exempt_2c"] is False and q["attributed"] > 0
