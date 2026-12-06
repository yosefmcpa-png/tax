"""
D10-F06 — מבקר מחשבונים: חברות (מס חברות, דיבידנד, שינויי מבנה 103–105).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py: ordinance 88/104/104א/104ז/104ח/104ד/125ב/126, companies_law 302),
ולא דרך calc.py. 126(א): 23%; 125ב: 25%/30%; 104א(א)(1)(א): 90%; 104ז(א): 30 יום; 104ד(4): 0.5%; 104ח: 24/48 חודשים.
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


def div(*args):
    return _run("dividend-rate", *args)


def rs(*args):
    return _run("restructure", *args)


A104 = ["--type", "104a", "--holding-after", "0.9", "--rights-value", "500000", "--total-rights-value", "1000000",
        "--asset-value", "500000", "--company-value-after", "1000000", "--full-rights", "--asset-kind", "other"]


def cond(r, key):
    return [c[2] for c in r["conditions"] if c[0] == key][0]


# ---------- 125ב / 126 ----------

def test_individual_regular_25():
    # 125ב(1): יחיד — 25%; 100,000×25% = 25,000. נטל על רווח לפני מס: 1−(1−0.23)(1−0.25)=0.4225 (126(א)+125ב(1))
    r = div("--dividend", "100000", "--recipient", "individual", "--material", "no")
    assert r["rate"] == A(0.25) and r["tax"] == A(25000)
    assert r["burden_on_pretax_profit"] == A(0.4225)


def test_individual_material_30_and_burden():
    # 125ב(2): בעל מניות מהותי (88: ≥10%) — 30%; נטל 1−0.77×0.70 = 0.461
    r = div("--dividend", "100000", "--recipient", "individual", "--material", "yes")
    assert r["rate"] == A(0.30) and r["tax"] == A(30000)
    assert r["burden_on_pretax_profit"] == A(0.461)


def test_material_unknown_returns_both_branches_no_guess():
    # 125ב(1)/(2): מהותיות לא ידועה — אין לנחש; שני תרחישים 25,000 / 30,000, ושאלה בעובדות חסרות
    r = div("--dividend", "100000", "--recipient", "individual", "--material", "unknown")
    assert r["tax"] is None and r["rate"] is None
    assert r["tax_if_regular"] == A(25000) and r["tax_if_material"] == A(30000)
    assert any("מהותי" in m for m in r["missing_facts"])


def test_family_company_dividend_rates():
    # 125ב(3): חברה משפחתית — 25%, ואם הנישום בעל מניות מהותי בחברה המחלקת — 30%
    r = div("--dividend", "100000", "--recipient", "family-company", "--material", "yes")
    assert r["rate"] == A(0.30) and r["tax"] == A(30000) and r["basis"].startswith("125ב(3)")
    r = div("--dividend", "100000", "--recipient", "family-company", "--material", "no")
    assert r["rate"] == A(0.25) and r["tax"] == A(25000)


def test_foreign_resident_and_public_institution_25():
    # 125ב(5): תושב חוץ — 25% (מהותי 30%); 125ב(4): מוסד ציבורי/קופת גמל — 25%
    r = div("--dividend", "100000", "--recipient", "foreign-corp", "--material", "no")
    assert r["rate"] == A(0.25) and r["tax"] == A(25000)
    r = div("--dividend", "100000", "--recipient", "foreign-corp", "--material", "yes")
    assert r["rate"] == A(0.30) and r["tax"] == A(30000)
    r = div("--dividend", "100000", "--recipient", "public-inst")
    assert r["rate"] == A(0.25) and r["tax"] == A(25000)


def test_zero_dividend_zero_tax_and_negative_rejected():
    # 125ב: 0×25% = 0; קלט שלילי נדחה (אין דיבידנד שלילי)
    assert div("--dividend", "0", "--recipient", "individual", "--material", "no")["tax"] == 0
    assert _run("dividend-rate", "--dividend", "-5", "--recipient", "individual", "--material", "no",
                check=False).returncode != 0


def test_israeli_company_domestic_dividend_excluded():
    # 126(ב): דיבידנד מחברה חייבת במס מישראל — לא נכלל בהכנסה החייבת → מס 0
    r = div("--dividend", "100000", "--recipient", "israeli-company", "--source", "israel", "--payer-taxed", "yes")
    assert r["tax"] == 0 and r["rate"] == 0


def test_foreign_dividend_grossup_and_credit_126c_d():
    # 126(ג): החזקה 25% + מס חברות זר 20,000 → דיבידנד מגולם 100,000+20,000=120,000; מס 23% = 27,600
    # 126(ד): זיכוי בגובה מס החברות (20,000) → מס 7,600
    r = div("--dividend", "100000", "--recipient", "israeli-company", "--source", "abroad",
            "--holding-pct", "0.25", "--underlying-tax", "20000")
    assert r["grossed_up_income"] == A(120000) and r["tax_before_credit"] == A(27600)
    assert r["credit_allowed"] == A(20000) and r["tax"] == A(7600)


def test_foreign_dividend_credit_capped_126e():
    # 126(ה): זיכוי לא יעלה על המס על ההכנסה מדיבידנד. מס חברות זר 40,000 + ניכוי במקור 5,000 = זיכוי 45,000;
    # מגולם 140,000 (לפי הסכם) ×23% = 32,200 → זיכוי מוגבל ל-32,200 → מס 0, עודף 12,800 אובד
    r = div("--dividend", "100000", "--recipient", "israeli-company", "--source", "abroad", "--holding-pct", "0.25",
            "--underlying-tax", "40000", "--withholding-tax", "5000", "--treaty")
    assert r["tax_before_credit"] == A(32200) and r["credit_allowed"] == A(32200) and r["tax"] == 0
    assert r["lost_excess_credit"] == A(12800)


def test_holding_threshold_25pct_boundary_126c():
    # 126(ג) "החברה הנישומה": החזקה ב-25% או יותר. 24.99% — אין גילום (מס 23%×100,000=23,000); 25% — גילום
    low = div("--dividend", "100000", "--recipient", "israeli-company", "--source", "abroad",
              "--holding-pct", "0.2499", "--underlying-tax", "20000")
    assert low["grossed_up_income"] == A(100000) and low["tax"] == A(23000) and low["credit_allowed"] == 0
    hit = div("--dividend", "100000", "--recipient", "israeli-company", "--source", "abroad",
              "--holding-pct", "0.25", "--underlying-tax", "20000")
    assert hit["grossed_up_income"] == A(120000)


# ---------- 302 לחוק החברות ----------

def test_302_profit_test_boundary():
    # 302(ב): מבחן הרווח — חלוקה ≤ רווחים. 100,000 מול 100,000 → עובר (מרווח 0); מול 99,999 → נכשל
    ok = div("--dividend", "100000", "--recipient", "individual", "--material", "no", "--profits", "100000",
             "--financials-date", "2026-06-30", "--distribution-date", "2026-12-30", "--solvency", "yes")
    assert ok["distribution_check"]["profit_test"] is True and ok["distribution_check"]["profit_headroom"] == 0
    bad = div("--dividend", "100000", "--recipient", "individual", "--material", "no", "--profits", "99999",
              "--financials-date", "2026-06-30", "--distribution-date", "2026-12-30", "--solvency", "yes")
    assert bad["distribution_check"]["profit_test"] is False


def test_302_financials_six_month_boundary():
    # 302(ב) "רווחים": מועד הדוחות לא מוקדם ביותר מ-6 חודשים ממועד החלוקה.
    # דוחות 30.6.2026: חלוקה ב-31.12.2026 (6 חודשים בדיוק) — עדכני; ב-1.1.2027 (6 חודשים ויום) — מיושן
    base = ["--dividend", "100000", "--recipient", "individual", "--material", "no", "--profits", "100000",
            "--financials-date", "2026-06-30", "--solvency", "yes"]
    assert div(*base, "--distribution-date", "2026-12-31")["distribution_check"]["financials_fresh"] is True
    assert div(*base, "--distribution-date", "2027-01-01")["distribution_check"]["financials_fresh"] is False


# ---------- 104א / 104ז / 104ד ----------

def test_104a_all_conditions_met_and_dates():
    # 104א(א)(1)(א) 90%; (3) יחס 500/1000 = 500/1000; 104ז(א): 1.3.2026+30 = 31.3.2026; 103: שנתיים → 1.3.2028;
    # 104ד(4): 0.5%×500,000 = 2,500
    r = rs(*A104, "--date", "2026-03-01", "--notice-date", "2026-03-31")
    assert r["all_met"] is True
    assert r["notice_deadline"] == "2026-03-31" and r["required_period_end"] == "2028-03-01"
    assert r["purchase_tax_05"] == A(2500)


def test_104a_notice_30_days_boundary():
    # 104ז(א): "תוך 30 ימים" — יום 30 (31.3) תקין; יום 31 (1.4) מאוחר → הפטור נשלל
    ok = rs(*A104, "--date", "2026-03-01", "--notice-date", "2026-03-31")
    late = rs(*A104, "--date", "2026-03-01", "--notice-date", "2026-04-01")
    assert cond(ok, "104ז(א)") is True and cond(late, "104ז(א)") is False and late["all_met"] is False


def test_104a_notice_deadline_crosses_month_end():
    # 104ז(א): העברה 31.1.2026 + 30 ימים = 2.3.2026 (28 ימים עד 28.2, ועוד 2)
    r = rs(*A104, "--date", "2026-01-31", "--notice-date", "2026-03-02")
    assert r["notice_deadline"] == "2026-03-02" and cond(r, "104ז(א)") is True


def test_104a_90pct_holding_boundary():
    # 104א(א)(1)(א): "לפחות 90%" — 0.90 עומד; 0.8999 לא
    ok = rs(*A104, "--date", "2026-03-01", "--notice-date", "2026-03-31")
    args = [a if a != "0.9" else "0.8999" for a in A104]
    bad = rs(*args, "--date", "2026-03-01", "--notice-date", "2026-03-31")
    assert cond(ok, "104א(א)(1)(א)") is True and cond(bad, "104א(א)(1)(א)") is False and bad["all_met"] is False


def test_104a_value_ratio_mismatch_fails():
    # 104א(א)(3): הוקצו זכויות בשווי 600,000 מתוך 1,000,000 (60%) מול נכס 500,000/1,000,000 (50%) → היחס נכשל
    r = rs("--type", "104a", "--date", "2026-03-01", "--holding-after", "0.9", "--rights-value", "600000",
           "--total-rights-value", "1000000", "--asset-value", "500000", "--company-value-after", "1000000",
           "--full-rights", "--notice-date", "2026-03-31")
    assert cond(r, "104א(א)(3)") is False and r["all_met"] is False


def test_104a_inventory_is_not_asset():
    # 104 "נכס" אינו כולל מלאי עסקי → 104א לא חל גם כשכל שאר התנאים מתקיימים
    r = rs(*A104[:-2], "--asset-kind", "inventory", "--date", "2026-03-01", "--notice-date", "2026-03-31")
    assert r["all_met"] is False and cond(r, "104") is False


def test_104a_partial_rights_transfer_fails():
    # 104א(א) רישא: חובה להעביר מלוא זכויות המעביר בנכס
    args = [a for a in A104 if a != "--full-rights"] + ["--no-full-rights"]
    r = rs(*args, "--date", "2026-03-01", "--notice-date", "2026-03-31")
    assert r["all_met"] is False and cond(r, "104א(א) רישא; (ב1)") is False


def test_104a_negative_value_rejected():
    # קלט שלילי לשווי נכס אינו תקף
    r = _run("restructure", "--type", "104a", "--date", "2026-03-01", "--asset-value", "-1", check=False)
    assert r.returncode != 0


# ---------- 104ח ----------

def test_104h_request_30_days_before():
    # 104ח(ב)(1)(ה): בקשה לפחות 30 יום לפני ההחלפה. החלפה 15.1.2026 → מועד אחרון 16.12.2025 (15 ימים בינואר + 15 בדצמבר)
    ok = rs("--type", "104h", "--date", "2026-01-15", "--request-date", "2025-12-16")
    late = rs("--type", "104h", "--date", "2026-01-15", "--request-date", "2025-12-17")
    assert ok["request_deadline"] == "2025-12-16" and ok["all_met"] is True and late["all_met"] is False


def test_104h_deferral_dates_24_48_months():
    # 104ח(א) "מועד תום תקופת הדחיה" (1): מחצית — 24 חודשים, יתרה — 48 חודשים מיום ההחלפה
    r = rs("--type", "104h", "--date", "2026-01-15")
    assert r["half_deadline"] == "2028-01-15" and r["rest_deadline"] == "2030-01-15"


def test_104h_blocked_shares_later_of():
    # 104ח(א)(2): מניות חסומות — המאוחר מבין 24/48 חודשים לבין 6 חודשים מתום החסימה.
    # חסימה עד 31.1.2028 → מחצית: max(15.1.2028, 31.7.2028) = 31.7.2028; יתרה: max(15.1.2030, 31.7.2028) = 15.1.2030
    r = rs("--type", "104h", "--date", "2026-01-15", "--blocked-end", "2028-01-31")
    assert r["half_deadline_blocked"] == "2028-07-31" and r["rest_deadline_blocked"] == "2030-01-15"
    # חסימה עד 31.3.2030 → שניהם 30.9.2030
    r = rs("--type", "104h", "--date", "2026-01-15", "--blocked-end", "2030-03-31")
    assert r["half_deadline_blocked"] == "2030-09-30" and r["rest_deadline_blocked"] == "2030-09-30"
