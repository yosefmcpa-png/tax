"""
D10-F05 — calc.py dividend-rate (125ב, 126, חוק החברות 302) ו-restructure (104א, 104ד(4), 104ז(א), 104ח).
הערכים הצפויים חושבו ידנית מנוסח הסעיפים (lookup.py ordinance 125ב/126/104א/104ד/104ז/104ח; companies_law 302), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(cmd, *args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", cmd, *args],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_individual_material_30pct_and_burden():
    # 125ב(2): 100,000 × 30% = 30,000; נטל: 23% + 77%×30% = 46.1% (126(א))
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "individual", "--material", "yes")
    assert r["rate"] == pytest.approx(0.30) and r["tax"] == pytest.approx(30000)
    assert r["burden_on_pretax_profit"] == pytest.approx(0.461)


def test_individual_regular_25pct():
    # 125ב(1): 25% → 25,000; נטל 23% + 77%×25% = 42.25%
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "individual", "--material", "no")
    assert r["tax"] == pytest.approx(25000) and r["burden_on_pretax_profit"] == pytest.approx(0.4225)


def test_unknown_material_asks_instead_of_guessing():
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "individual")
    assert r["tax"] is None and r["tax_if_regular"] == pytest.approx(25000) and r["tax_if_material"] == pytest.approx(30000)
    assert any("בעל מניות מהותי" in m for m in r["missing_facts"])


def test_intercompany_israel_excluded_126b():
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "israeli-company", "--source", "israel", "--payer-taxed", "yes")
    assert r["tax"] == 0


def test_foreign_dividend_gross_up_and_credit_cap():
    # 126(ג): מגולם = 100,000+10,000 = 110,000; מס 23% = 25,300; זיכוי 10,000+2,000 = 12,000 (≤ המס, 126(ה)) → 13,300
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "israeli-company", "--source", "abroad",
            "--holding-pct", "0.25", "--underlying-tax", "10000", "--withholding-tax", "2000")
    assert r["grossed_up_income"] == pytest.approx(110000) and r["tax"] == pytest.approx(13300)
    # מגולם 130,000; מס 29,900; זיכוי 35,000 מוגבל ל-29,900 → מס 0, עודף 5,100 אובד (126(ה); אין 205א)
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "israeli-company", "--source", "abroad",
            "--holding-pct", "0.30", "--underlying-tax", "30000", "--withholding-tax", "5000")
    assert r["tax"] == pytest.approx(0) and r["lost_excess_credit"] == pytest.approx(5100)


def test_foreign_dividend_below_25pct_no_gross_up():
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "israeli-company", "--source", "abroad",
            "--holding-pct", "0.10", "--underlying-tax", "10000")
    assert r["tax"] == pytest.approx(23000)


def test_302_profit_and_financials_freshness():
    # רווחים 80,000 < דיבידנד 100,000 → חוסר 20,000; דוחות 2026-01-31 מול חלוקה 2026-08-01 → רף 2026-02-01 → ישנים
    r = run("dividend-rate", "--dividend", "100000", "--recipient", "individual", "--material", "no", "--profits", "80000",
            "--financials-date", "2026-01-31", "--distribution-date", "2026-08-01")
    c = r["distribution_check"]
    assert c["profit_test"] is False and c["profit_headroom"] == pytest.approx(-20000)
    assert c["financials_cutoff"] == "2026-02-01" and c["financials_fresh"] is False


def test_104a_all_conditions_and_dates():
    # העברה 2026-03-15: הודעה עד 2026-04-14 (30 ימים); תקופה נדרשת עד 2028-03-15; מס רכישה 600,000×0.5% = 3,000
    r = run("restructure", "--type", "104a", "--date", "2026-03-15", "--holding-after", "1", "--rights-value", "600000",
            "--total-rights-value", "600000", "--asset-value", "600000", "--company-value-after", "600000",
            "--full-rights", "--asset-kind", "other", "--notice-date", "2026-04-14")
    assert r["notice_deadline"] == "2026-04-14" and r["required_period_end"] == "2028-03-15"
    assert r["purchase_tax_05"] == pytest.approx(3000) and r["all_met"] is True


def test_104a_failures():
    # 89% < 90%; יחס 500/1000 = 50% מול 600/1000 = 60% → לא שווה; הודעה באיחור (2026-04-15)
    r = run("restructure", "--type", "104a", "--date", "2026-03-15", "--holding-after", "0.89", "--rights-value", "500000",
            "--total-rights-value", "1000000", "--asset-value", "600000", "--company-value-after", "1000000",
            "--full-rights", "--asset-kind", "other", "--notice-date", "2026-04-15")
    ok = {c[0]: c[2] for c in r["conditions"]}
    assert ok["104א(א)(1)(א)"] is False and ok["104א(א)(3)"] is False and ok["104ז(א)"] is False
    assert r["all_met"] is False


def test_104a_inventory_not_an_asset_and_missing_facts():
    r = run("restructure", "--type", "104a", "--date", "2026-03-15", "--asset-kind", "inventory")
    assert any(c[0] == "104" and c[2] is False for c in r["conditions"]) and r["missing_facts"]


def test_104h_dates():
    # 2026-08-31: בקשה עד 2026-08-01; 24 חודשים = 2028-08-31; 48 = 2030-08-31; חסימה עד 2029-01-31 → +6 חודשים = 2029-07-31 (המאוחר)
    r = run("restructure", "--type", "104h", "--date", "2026-08-31", "--request-date", "2026-07-20", "--blocked-end", "2029-01-31")
    assert r["request_deadline"] == "2026-08-01" and r["half_deadline"] == "2028-08-31" and r["rest_deadline"] == "2030-08-31"
    assert r["half_deadline_blocked"] == "2029-07-31" and r["rest_deadline_blocked"] == "2030-08-31"
    assert r["conditions"][0][2] is True


def test_104h_month_end_clamp():
    # 2026-02-28 + 24 חודשים = 2028-02-28 (לא 02-29); 2025-08-31 + 6 חודשים אינו נבדק כאן
    r = run("restructure", "--type", "104h", "--date", "2026-02-28", "--request-date", "2026-02-01")
    assert r["half_deadline"] == "2028-02-28" and r["rest_deadline"] == "2030-02-28"
    r = run("restructure", "--type", "104h", "--date", "2026-02-28", "--request-date", "2026-01-29")
    assert r["conditions"][0][2] is True      # 30 יום לפני 2026-02-28 = 2026-01-29
