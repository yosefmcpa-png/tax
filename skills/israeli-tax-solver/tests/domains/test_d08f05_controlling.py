"""
D08-F05 — בעלי שליטה: withdrawal-3t1 (3(ט1)), loan-3i (3(י) + תקנות 2–3), pc-62a (62א(א)(3),(5),(א1)).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 3(ט1) / 62א; interest_3i_regs 2–3), לא דרך calc.py.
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


# מדרגות 121(א)/(ב) לשנת 2026 (tax_data.json; F01 §11.4–11.5): 10% עד 84,120; 14% עד 120,720; 20% עד 228,000;
# 31% עד 301,200; 35% עד 560,280; 47% מעבר. מס יסף 121ב(א): 3% מעל 721,560.


def test_3t1_de_minimis_both_years_under_100k():
    # 3(ט1)(1): משיכה מצטברת שלא עלתה על 100,000 ביום כלשהו בשנה ובשנה שלפניה — אינה משיכה
    r = run("withdrawal-3t1", "--amount", "90000")["cash"]
    assert r["de_minimis"] is True and r["base"] == 0


def test_3t1_de_minimis_lost_if_prior_year_peak_over_threshold():
    # שיא שנה קודמת 120,000 → הסף נחצה; הסכום כולו (לא רק העודף) נספר: 90,000
    r = run("withdrawal-3t1", "--amount", "90000", "--peak-prior", "120000")["cash"]
    assert r["de_minimis"] is False and r["base"] == 90000


def test_3t1_base_and_dividend_split():
    # בסיס = 400,000 − 100,000 (יתרת זכות, (6)(א)(1)) = 300,000; רווחים 200,000 × חלק 100% → דיבידנד 200,000
    # מס דיבידנד 125ב(2): 200,000 × 30% = 60,000 (מתחת לסף יסף); יתרה 100,000 לפי 2(1): 8,412 + 15,880×14% = 10,635.2
    r = run("withdrawal-3t1", "--amount", "400000", "--credit-balance", "100000", "--profits", "yes",
            "--distributable-profits", "200000")["cash"]
    assert r["base"] == 300000 and r["charge_year"] == 2027
    assert r["dividend_part"] == 200000 and r["other_part"] == 100000
    assert r["dividend_tax"]["total"] == pytest.approx(60000)
    assert r["other_tax"]["total"] == pytest.approx(84120 * .10 + (100000 - 84120) * .14)


def test_3t1_no_profits_taxed_at_121_with_surtax():
    # אין רווחים → הכול הכנסה לפי 121: x=1,200,000 → 8,412 + 5,124 + 21,456 + 22,692 + 90,678 + 640,000−? (ראו חישוב)
    x = 1_200_000
    expected = (84120 * .10 + 36600 * .14 + 107280 * .20 + 73200 * .31 + 259080 * .35 + (x - 560280) * .47
                + (x - 721560) * .03)   # 121ב(א): 3% על העודף מעל 721,560
    r = run("withdrawal-3t1", "--amount", "1200000", "--profits", "no")["cash"]
    assert r["other_tax"]["total"] == pytest.approx(expected)
    assert expected == pytest.approx(449030.4 + 14353.2)


def test_3t1_bank_loan_and_unknown_profits_two_scenarios():
    r = run("withdrawal-3t1", "--amount", "500000", "--bank-loan", "200000")
    assert r["cash"]["base"] == 300000
    assert r["cash"]["scenario_all_dividend"]["total"] == pytest.approx(300000 * .30)
    assert any("302(ב)" in m for m in r["missing_facts"])


def test_3t1_asset_apartment_base_and_use_value():
    # (6)(ב): 2,000,000 − 300,000 (יתרת זכות) − 500,000 (הלוואה על דירה) = 1,200,000
    # (7): הגבוה מ-שווי שוק 100,000 ל-6.53% × 2,000,000 = 130,600 (שיעור הערת עורך 3(ט) ל-2026) ; פחות תשלומים 30,600 = 100,000
    r = run("withdrawal-3t1", "--asset-cost", "2000000", "--asset-credit", "300000", "--apartment", "--apartment-loan", "500000",
            "--market-use-value", "100000", "--use-payments", "30600")["asset"]
    assert r["charge_base"] == 1200000
    assert r["annual_use_value"] == pytest.approx(100000)
    assert r["use_tax"] == pytest.approx(84120 * .10 + (100000 - 84120) * .14)


def test_3t1_apartment_loan_ignored_for_non_apartment():
    r = run("withdrawal-3t1", "--asset-cost", "1000000", "--apartment-loan", "400000")["asset"]
    assert r["charge_base"] == 1000000


def test_3t1_interim_3t_interest():
    # 3(ט1)(8): 400,000 × 6.53% × 73/365 = 5,224; פחות ריבית ששולמה 1,000 = 4,224
    r = run("withdrawal-3t1", "--amount", "400000", "--interim-days", "73", "--interest-paid", "1000")["cash"]
    assert r["interim_3t"]["difference"] == pytest.approx(400000 * .0653 * 73 / 365 - 1000)


def test_3i_difference_full_year_and_company_tax():
    # תקנה 2(א): 4.90% (2026); תקנה 3: 1,000,000 × 4.9% − 10,000 = 39,000; 126(א) 23% → 8,970
    r = run("loan-3i", "--principal", "1000000", "--interest-accrued", "10000")
    assert r["difference"] == pytest.approx(39000) and r["tax_if_company"] == pytest.approx(8970)


def test_3i_partial_year_and_back_to_back():
    # 180 ימים: 1,000,000 × 4.9% × 180/365 ; גב-אל-גב (תקנה 2(ב)): שיעור ההלוואה שנתקבלה 3% × 180/365
    assert run("loan-3i", "--principal", "1000000", "--days", "180")["difference"] == pytest.approx(1_000_000 * .049 * 180 / 365)
    assert run("loan-3i", "--principal", "1000000", "--days", "180", "--actual-rate", "0.03")["imputed_interest"] == pytest.approx(1_000_000 * .03 * 180 / 365)


def test_3i_no_negative_difference_and_missing_year_refused():
    assert run("loan-3i", "--principal", "100000", "--interest-accrued", "9000")["difference"] == 0
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "loan-3i", "--principal", "1", "--year", "2027"], capture_output=True, text=True)
    assert r.returncode != 0


def test_62a_presumption_all_conditions():
    # (א)(3): 800,000/1,000,000 = 80% ≥ 70%; 24 ≥ 22 חודשים; (א)(5): 2 מועסקים < 4
    p = run("pc-62a", "--total-income", "1000000", "--service-income", "800000", "--months", "24", "--employees", "2")["presumption"]
    assert p["ratio"] == pytest.approx(.8) and p["applies"] is True


@pytest.mark.parametrize("kw", [("--service-income", "600000"), ("--months", "21"), ("--employees", "4")])
def test_62a_presumption_each_condition_breaks_it(kw):
    base = {"--total-income": "1000000", "--service-income": "800000", "--months": "24", "--employees": "2"}
    base[kw[0]] = kw[1]
    args = [x for k, v in base.items() for x in (k, v)]
    assert run("pc-62a", *args)["presumption"]["applies"] is False


def test_62a_a1_attribution_and_related_payments():
    # (א1)(1): הכנסה 1,000,000; חייבת 400,000; תשלומים לקשורה 200,000
    # רווחיות = (400,000+200,000)/1,000,000 = 60% > 25%; ייחוס = 400,000 − 25% × (1,000,000 − 200,000) = 200,000; חלק 50% → 100,000
    q = run("pc-62a", "--activity-income", "1000000", "--activity-taxable", "400000", "--related-payments", "200000",
            "--profit-share", "0.5")["a1"]
    assert q["profitability"] == pytest.approx(.6) and q["attribution_before_share"] == pytest.approx(200000)
    assert q["attributed"] == pytest.approx(100000)


def test_62a_a1_thresholds_and_exemption():
    # רווחיות 25% בדיוק — "עלה על 25%" לא מתקיים → אין ייחוס
    q = run("pc-62a", "--activity-income", "1000000", "--activity-taxable", "250000")["a1"]
    assert q["profitability_gt_25"] is False and q["attributed"] == 0
    # תקרה 30 מ' לבעל שליטה אחד: הכנסה 30,000,000 בדיוק — "נמוכה מ" לא מתקיים
    q = run("pc-62a", "--activity-income", "30000000", "--activity-taxable", "15000000")["a1"]
    assert q["income_below_cap"] is False and q["attributed"] == 0
    # פטור (א1)(2)(ג): מחזיק מהותי, נצברים 750,000 (≤750 אלף), אין חברה אחרת → פטור
    q = run("pc-62a", "--activity-income", "1000000", "--activity-taxable", "400000", "--material-holder",
            "--prev-accumulated", "750000", "--no-other-company")["a1"]
    assert q["exempt_2c"] is True and q["attributed"] == 0
