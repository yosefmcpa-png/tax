"""
D14-F05 — calc.py foreign-entities: חברה נשלטת זרה (75ב) וחברת משלח יד זרה (75ב1).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 75ב|75ב1|126(א)|125ב), לא דרך calc.py:
  CFC 1: רווח פסיבי 1,000,000 − מס זר 100,000 − הפסד 50,000 − חולק 200,000 = 650,000; חלק 40% → 260,000; בשיעור 30% (שהוזן) → 78,000
  CFC 2: אותו דבר, החזקה יחסית 0.5 → 130,000
  CFC 3: דיבידנד בפועל 300,000, רעיוני קודם 260,000 מוצמד ×1.05 = 273,000, שולם מס → הפחתה 273,000, יתרה חייבת 27,000
  CFC 4: דיבידנד בפועל 200,000 < 273,000 → הפחתה 200,000, חייב 0 ; לא שולם מס → הפחתה 0
  CFC 5: מכירה בתמורה 1,000,000: 1,000,000 − 273,000 = 727,000
  CFC 6: מס זר על דיבידנד 60,000; תקרת 126 = 50,000; מס ששולם על הרעיוני 80,000 → תקרה 50,000;
         כנגד הכנסות חוץ (מס 20,000) 20,000; כנגד ישראל (מס 25,000) 25,000; משולם 5,000; יתרה לחלק י' 10,000
  CFC 7: תנאים: ציבור 10%, רוב פסיבי, מס זר 12%, החזקה 55%, מועד נבדק → כן; מס זר 16% → לא; בלי מידע על שליטה → לא ידוע
  FPC 1: רווח 2,000,000 × 60% = 1,200,000; ×23% = 276,000; זיכוי 300,000×60% = 180,000 → מס 96,000
  FPC 2: מס זר 600,000×60% = 360,000 > 276,000 → זיכוי 276,000, מס 0, עודף 84,000
  FPC 3: מדינה גומלת + תוספות 100,000: (2,000,000+100,000)×60% = 1,260,000
  FPC 4: דיבידנד בפועל 500,000 ליחיד: הפחתה 96,000 → 404,000; ×25% = 101,000 ; מהותי ×30% = 121,200
  FPC 5: אינו בעל שליטה → אין דיבידנד רעיוני כעת (מס 0)
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "foreign-entities", *args],
                       capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


CFC = ["--mode", "cfc", "--passive-profit", "1000000", "--foreign-tax", "100000", "--current-loss", "50000",
       "--distributed", "200000", "--share", "0.4"]
FPC = ["--mode", "fpc", "--profit", "2000000", "--share", "0.6", "--controlling"]


def test_cfc_notional_dividend_and_tax():
    r = run(*CFC, "--rate", "0.3")
    assert r["undistributed"] == pytest.approx(650000)
    assert r["notional_dividend"] == pytest.approx(260000)
    assert r["tax"] == pytest.approx(78000)


def test_cfc_rate_is_not_guessed():
    r = run(*CFC)
    assert r["tax"] is None
    assert any("שיעור המס על הדיבידנד הרעיוני" in m for m in r["missing_facts"])


def test_cfc_partial_year_holding():
    assert run(*CFC, "--held-fraction", "0.5")["notional_dividend"] == pytest.approx(130000)


def test_cfc_actual_dividend_offset_indexed():
    r = run(*CFC, "--actual-dividend", "300000", "--prior-notional", "260000", "--prior-tax-paid", "--index-ratio", "1.05")
    assert r["actual_dividend"]["indexed_notional"] == pytest.approx(273000)
    assert r["actual_dividend"]["offset"] == pytest.approx(273000)
    assert r["actual_dividend"]["taxable_actual"] == pytest.approx(27000)


def test_cfc_actual_dividend_smaller_than_notional_and_unpaid_tax():
    base = ["--actual-dividend", "200000", "--prior-notional", "260000", "--index-ratio", "1.05"]
    r = run(*CFC, *base, "--prior-tax-paid")
    assert r["actual_dividend"]["offset"] == pytest.approx(200000) and r["actual_dividend"]["taxable_actual"] == 0
    r = run(*CFC, *base, "--no-prior-tax-paid")
    assert r["actual_dividend"]["offset"] == 0 and r["actual_dividend"]["taxable_actual"] == pytest.approx(200000)


def test_cfc_missing_tax_paid_fact_is_asked():
    r = run(*CFC, "--actual-dividend", "200000", "--prior-notional", "260000")
    assert r["actual_dividend"] is None and any("שולם המס" in m for m in r["missing_facts"])


def test_cfc_sale_reduces_proceeds():
    r = run(*CFC, "--sale-proceeds", "1000000", "--prior-notional", "260000", "--prior-tax-paid", "--index-ratio", "1.05")
    assert r["sale"]["taxable_proceeds"] == pytest.approx(727000)


def test_cfc_foreign_tax_on_actual_dividend_order_and_caps():
    r = run(*CFC, "--foreign-tax-on-div", "60000", "--credit-cap-126", "50000", "--notional-tax-paid", "80000",
            "--tax-on-foreign-income", "20000", "--tax-on-il-income", "25000")
    f = r["foreign_credit"]
    assert f["cap"] == pytest.approx(50000) and f["upper_bound"] is False
    assert f["against_foreign_income"] == pytest.approx(20000) and f["against_il_income"] == pytest.approx(25000)
    assert f["paid_to_shareholder"] == pytest.approx(5000) and f["residual_part_J"] == pytest.approx(10000)


def test_cfc_credit_without_cap_is_upper_bound_and_asks():
    r = run(*CFC, "--foreign-tax-on-div", "60000")
    assert r["foreign_credit"]["upper_bound"] is True and len(r["missing_facts"]) >= 2


def test_cfc_status_tests():
    ok = ["--public-pct", "0.1", "--passive-majority", "--passive-foreign-rate", "0.12", "--il-holding", "0.55", "--control-moment"]
    assert run(*CFC, *ok)["cfc_status"] is True
    bad = [x if x != "0.12" else "0.16" for x in ok]
    assert run(*CFC, *bad)["cfc_status"] is False
    assert run(*CFC)["cfc_status"] is None


def test_cfc_control_40_percent_needs_relatives_or_veto():
    base = ["--public-pct", "0", "--passive-majority", "--passive-foreign-rate", "0.1", "--control-moment"]
    assert run(*CFC, *base, "--il-holding", "0.45", "--il-with-relatives", "0.6")["cfc_status"] is True
    assert run(*CFC, *base, "--il-holding", "0.45", "--il-with-relatives", "0.5", "--no-veto")["cfc_status"] is False
    assert run(*CFC, *base, "--il-holding", "0.3", "--veto")["cfc_status"] is True


def test_cfc_oleh_within_10_years_no_notional():
    r = run(*CFC, "--oleh-10y")
    assert r["notional_dividend"] == 0


def test_fpc_notional_tax_and_credit():
    r = run(*FPC, "--foreign-tax", "300000")
    assert r["rate_126a"] == pytest.approx(0.23)
    assert r["notional_dividend"] == pytest.approx(1200000)
    assert r["tax_before_credit"] == pytest.approx(276000)
    assert r["foreign_credit"] == pytest.approx(180000) and r["net_tax"] == pytest.approx(96000)


def test_fpc_credit_capped_at_israeli_tax():
    r = run(*FPC, "--foreign-tax", "600000")
    assert r["foreign_credit"] == pytest.approx(276000) and r["net_tax"] == 0
    assert r["excess_foreign_tax"] == pytest.approx(84000)


def test_fpc_addbacks_only_for_reciprocal_country():
    assert run(*FPC, "--addbacks", "100000", "--reciprocal")["notional_dividend"] == pytest.approx(1260000)
    assert run(*FPC, "--addbacks", "100000", "--no-reciprocal")["notional_dividend"] == pytest.approx(1200000)


def test_fpc_actual_dividend_to_individual():
    a = [*FPC, "--foreign-tax", "300000", "--actual-dividend", "500000", "--recipient", "individual"]
    r = run(*a, "--no-material")["actual_dividend"]
    assert r["reduction"] == pytest.approx(96000) and r["remaining"] == pytest.approx(404000) and r["tax_125b"] == pytest.approx(121200)  # D14-F09: בעל שליטה = מהותי → 30%
    assert run(*a, "--material")["actual_dividend"]["tax_125b"] == pytest.approx(121200)


def test_fpc_non_controlling_taxed_only_on_payment():
    r = run("--mode", "fpc", "--profit", "2000000", "--share", "0.05", "--no-controlling")
    assert r["net_tax"] == 0 and r["tax_before_credit"] == 0


def test_fpc_decree_and_facts_are_asked():
    r = run("--mode", "fpc", "--profit", "1000000", "--share", "0.5")
    assert r["fpc_status"] is None and r["notional_dividend"] == pytest.approx(500000)
    assert any("צו" in m for m in r["missing_facts"]) and any("בעל שליטה" in m for m in r["missing_facts"])


def test_rejects_invalid_input():
    assert run("--mode", "cfc", "--share", "1.5", ok=False).returncode != 0
