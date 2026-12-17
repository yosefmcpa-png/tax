"""D14-F06 — חברה נשלטת זרה (75ב) וחברת משלח יד זרה (75ב1). כל ערך צפוי חושב ביד מנוסח הסעיף (lookup.py), לא דרך calc.py."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "foreign-entities", *args],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])



def cfc_status(**over):
    d = {"--public-pct": "0", "--passive-foreign-rate": "0.10", "--il-holding": "0.60"}
    d.update(over)
    args = ["--mode", "cfc", "--passive-majority", "--control-moment"]
    for k, v in d.items():
        args += [k, v]
    return run(*args)["cfc_status"]


def test_cfc_undistributed_profit_and_notional_dividend():
    # 75ב(א)(12): 1,000,000-100,000-50,000-150,000=700,000; פחות 100,000 ששולמו = 600,000
    # 75ב(ב)(1): ×60% = 360,000
    r = run("--mode", "cfc", "--passive-profit", "1000000", "--foreign-tax", "100000", "--current-loss", "50000",
            "--carried-loss", "150000", "--distributed", "100000", "--share", "0.6")
    assert r["profits_base"] == 700000 and r["undistributed"] == 600000
    assert r["notional_dividend"] == pytest.approx(360000)


def test_cfc_acquired_mid_year_prorated():
    # 75ב(ב)(2): 600,000 × 60% × 0.5 = 180,000; שיעור שהוזן 25% → 45,000 (75ב אינו קובע שיעור)
    r = run("--mode", "cfc", "--passive-profit", "700000", "--distributed", "100000", "--share", "0.6",
            "--held-fraction", "0.5", "--rate", "0.25")
    assert r["notional_dividend"] == pytest.approx(180000) and r["tax"] == pytest.approx(45000)


def test_cfc_distribution_exceeds_profit_no_negative_notional():
    # 75ב(א)(12): רווחים שלא שולמו אינם שליליים; חולק 900,000 מתוך 500,000 → 0
    r = run("--mode", "cfc", "--passive-profit", "500000", "--distributed", "900000", "--share", "1")
    assert r["undistributed"] == 0 and r["notional_dividend"] == 0


def test_cfc_loss_year_zero_notional():
    # 75ב(א)(12): הפסדים מועברים גדולים מהרווח → בסיס שלילי → אין רווחים שלא שולמו
    r = run("--mode", "cfc", "--passive-profit", "100000", "--carried-loss", "300000", "--share", "0.5")
    assert r["undistributed"] == 0 and r["notional_dividend"] == 0


def test_cfc_zero_input_no_crash():
    # 75ב(ב)(1): כל הקלט אפס
    r = run("--mode", "cfc", "--share", "0.5")
    assert r["notional_dividend"] == 0


def test_cfc_missing_share_not_guessed():
    # 75ב(א)(8): שיעור הזכות ביום האחרון חסר → לא מנחשים
    r = run("--mode", "cfc", "--passive-profit", "100000")
    assert r["notional_dividend"] is None and any("75ב(א)(8)" in m for m in r["missing_facts"])


def test_cfc_olim_10y_not_controller():
    # 75ב(א)(15): תושב חדש בתוך 10 שנים אינו תושב ישראל → אין דיבידנד רעיוני
    r = run("--mode", "cfc", "--passive-profit", "1000000", "--share", "1", "--oleh-10y")
    assert r["notional_dividend"] == 0


def test_cfc_public_threshold_30pct():
    # 75ב(א)(1)(א): "פחות מ־30%" — בדיוק 30% אינו עומד בתנאי
    assert cfc_status(**{"--public-pct": "0.2999"}) is True
    assert cfc_status(**{"--public-pct": "0.30"}) is False


def test_cfc_foreign_tax_threshold_15pct():
    # 75ב(א)(1)(ג): "אינו עולה על 15%" — בדיוק 15% עומד בתנאי, 15.01% לא
    assert cfc_status(**{"--passive-foreign-rate": "0.15"}) is True
    assert cfc_status(**{"--passive-foreign-rate": "0.1501"}) is False


def test_cfc_control_threshold_over_50pct():
    # 75ב(א)(1)(ד)(1): "למעלה מ־50%" — בדיוק 50% לא מספיק; 50.01% כן
    assert cfc_status(**{"--il-holding": "0.5001"}) is True
    assert cfc_status(**{"--il-holding": "0.50"}) is not True


def test_cfc_control_veto_right():
    # 75ב(א)(1)(ד)(1): זכות מניעה של תושב ישראל מספיקה גם בהחזקה נמוכה
    assert run("--mode", "cfc", "--public-pct", "0", "--passive-majority", "--passive-foreign-rate", "0.1",
               "--il-holding", "0.20", "--veto", "--control-moment")["cfc_status"] is True


def test_cfc_control_40pct_with_relatives():
    # 75ב(א)(1)(ד)(1): למעלה מ-40% ויחד עם קרובים למעלה מ-50% → שליטה; בדיוק 40% → לא
    base = ["--mode", "cfc", "--public-pct", "0", "--passive-majority", "--passive-foreign-rate", "0.1", "--control-moment",
            "--no-veto"]
    assert run(*base, "--il-holding", "0.41", "--il-with-relatives", "0.51")["cfc_status"] is True
    assert run(*base, "--il-holding", "0.41", "--il-with-relatives", "0.50")["cfc_status"] is False
    assert run(*base, "--il-holding", "0.40", "--il-with-relatives", "0.90")["cfc_status"] is False


def test_cfc_controller_10pct_threshold():
    # 75ב(א)(3): "ב־10% לפחות" — 10% כן, 9.99% לא
    assert run("--mode", "cfc", "--controller-holding", "0.10")["controller"] is True
    assert run("--mode", "cfc", "--controller-holding", "0.0999")["controller"] is False


def test_cfc_actual_dividend_offset_indexed():
    # 75ב(ד)(1): 360,000×1.05=378,000; דיבידנד 400,000 → הפחתה 378,000, חייב 22,000
    r = run("--mode", "cfc", "--actual-dividend", "400000", "--prior-notional", "360000", "--prior-tax-paid", "--index-ratio", "1.05")
    d = r["actual_dividend"]
    assert d["indexed_notional"] == pytest.approx(378000) and d["offset"] == pytest.approx(378000) and d["taxable_actual"] == pytest.approx(22000)


def test_cfc_actual_dividend_capped_at_dividend():
    # 75ב(ד)(1): "אך לא יותר מסכום הדיבידנד בפועל" — דיבידנד 300,000 < 378,000
    r = run("--mode", "cfc", "--actual-dividend", "300000", "--prior-notional", "360000", "--prior-tax-paid", "--index-ratio", "1.05")
    assert r["actual_dividend"]["offset"] == 300000 and r["actual_dividend"]["taxable_actual"] == 0


def test_cfc_actual_dividend_no_offset_if_tax_not_paid():
    # 75ב(ד)(1): "ובלבד ששולם המס" — לא שולם → אין הפחתה
    r = run("--mode", "cfc", "--actual-dividend", "100000", "--prior-notional", "360000", "--no-prior-tax-paid")
    assert r["actual_dividend"]["offset"] == 0 and r["actual_dividend"]["taxable_actual"] == 100000


def test_cfc_sale_reduces_proceeds():
    # 75ב(ה)(1): 200,000×1.1=220,000; תמורה 1,000,000 → 780,000
    r = run("--mode", "cfc", "--sale-proceeds", "1000000", "--prior-notional", "200000", "--prior-tax-paid", "--index-ratio", "1.1")
    assert r["sale"]["reduction"] == pytest.approx(220000) and r["sale"]["taxable_proceeds"] == pytest.approx(780000)


def test_cfc_foreign_credit_ordering_and_caps():
    # 75ב(ד1)(4): תקרה = min(50,000; 40,000; 30,000)=30,000
    # (1) כנגד הכנסות חוץ: min(30,000;10,000)=10,000; (2) כנגד ישראל: min(20,000;15,000)=15,000
    # (3) משולם: 5,000; יתרה לחלק י' (5): 50,000-30,000=20,000
    r = run("--mode", "cfc", "--foreign-tax-on-div", "50000", "--credit-cap-126", "40000", "--notional-tax-paid", "30000",
            "--tax-on-foreign-income", "10000", "--tax-on-il-income", "15000")
    f = r["foreign_credit"]
    assert (f["cap"], f["against_foreign_income"], f["against_il_income"], f["paid_to_shareholder"], f["residual_part_J"]) == (30000, 10000, 15000, 5000, 20000)
    assert f["upper_bound"] is False


def test_cfc_foreign_credit_without_caps_is_upper_bound():
    # 75ב(ד1)(4): בלי תקרות — חסם עליון בלבד, ומדווח כעובדות חסרות
    r = run("--mode", "cfc", "--foreign-tax-on-div", "50000")
    assert r["foreign_credit"]["upper_bound"] is True and len(r["missing_facts"]) >= 2


# ── FPC 75ב1 ────────────────────────────────────────────────────────────
def test_fpc_notional_dividend_126a_rate():
    # 75ב1(ד)(1): 1,000,000×50%=500,000; ×23% (126(א))=115,000
    r = run("--mode", "fpc", "--profit", "1000000", "--share", "0.5", "--controlling")
    assert r["rate_126a"] == 0.23 and r["notional_dividend"] == 500000 and r["tax_before_credit"] == pytest.approx(115000)
    assert r["net_tax"] == pytest.approx(115000)


def test_fpc_foreign_credit_partial():
    # 75ב1(ה)(1): מס זר 200,000×50%=100,000; מס 115,000 → לתשלום 15,000
    r = run("--mode", "fpc", "--profit", "1000000", "--share", "0.5", "--controlling", "--foreign-tax", "200000")
    assert r["foreign_credit"] == pytest.approx(100000) and r["net_tax"] == pytest.approx(15000) and r["excess_foreign_tax"] == 0


def test_fpc_foreign_credit_capped_by_israeli_tax():
    # 75ב1(ה)(2): זיכוי 200,000 > מס 115,000 → מוגבל ל-115,000; עודף 85,000; מס 0
    r = run("--mode", "fpc", "--profit", "1000000", "--share", "0.5", "--controlling", "--foreign-tax", "400000")
    assert r["foreign_credit"] == pytest.approx(115000) and r["net_tax"] == 0 and r["excess_foreign_tax"] == pytest.approx(85000)


def test_fpc_addbacks_only_reciprocal():
    # 75ב1(ג): תוספות רק למדינה גומלת: (1,000,000+200,000)×50%=600,000; בלי הצהרה — 500,000
    a = run("--mode", "fpc", "--profit", "1000000", "--addbacks", "200000", "--share", "0.5", "--controlling", "--reciprocal")
    b = run("--mode", "fpc", "--profit", "1000000", "--addbacks", "200000", "--share", "0.5", "--controlling", "--no-reciprocal")
    assert a["notional_dividend"] == 600000 and b["notional_dividend"] == 500000


def test_fpc_zero_profit_and_negative_rejected():
    # 75ב1(א): "רווחים" — אפס רווח → אפס דיבידנד רעיוני; קלט שלילי נדחה בשורת הפקודה (לא מחושב בשקט)
    r = run("--mode", "fpc", "--profit", "0", "--share", "0.5", "--controlling")
    assert r["notional_dividend"] == 0 and r["net_tax"] == 0
    p = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "foreign-entities", "--mode", "fpc", "--profit", "-100000"],
                       capture_output=True, text=True, timeout=30)
    assert p.returncode != 0


def test_fpc_non_controlling_taxed_only_on_payment():
    # 75ב1(ד)(3): לא בעל שליטה — חיוב רק בתשלום בפועל
    r = run("--mode", "fpc", "--profit", "1000000", "--share", "0.05", "--no-controlling")
    assert r["net_tax"] == 0


def test_fpc_oleh_10y_zero():
    # 75ב1(ד)(4): תושב חדש בתוך 10 שנים — מאופס
    r = run("--mode", "fpc", "--profit", "1000000", "--share", "0.5", "--controlling", "--oleh-10y")
    assert r["notional_dividend"] == 0 and r["net_tax"] == 0


def test_fpc_ownership_threshold_75pct():
    # 75ב1(א)(2): "75% או יותר" — בדיוק 75% עומד, 74.99% לא
    ok = ["--mode", "fpc", "--few-owners", "--controllers-engaged", "--majority-special", "--in-decree"]
    assert run(*ok, "--il-individuals", "0.75")["fpc_status"] is True
    assert run(*ok, "--il-individuals", "0.7499")["fpc_status"] is False


def test_fpc_not_few_owners_fails():
    # 75ב1(א)(1): חייבת להיות חברת מעטים
    r = run("--mode", "fpc", "--no-few-owners", "--il-individuals", "0.9", "--controllers-engaged", "--majority-special", "--in-decree")
    assert r["fpc_status"] is False


def test_fpc_actual_dividend_individual_reduction_and_125b():
    # 75ב1(ו)(2): מס ששולם 115,000-100,000=15,000 מופחת מדיבידנד 100,000 → 85,000; 125ב(1): 25% = 21,250; מהותי 125ב(2): 30% = 25,500
    base = ["--mode", "fpc", "--profit", "1000000", "--share", "0.5", "--controlling", "--foreign-tax", "200000",
            "--actual-dividend", "100000", "--recipient", "individual"]
    a = run(*base, "--no-material")["actual_dividend"]
    b = run(*base, "--material")["actual_dividend"]
    # D14-F09: בעל שליטה (10%+) הוא בהכרח מהותי — --controlling עם --no-material חושב כמהותי (30%), עם אזהרה על הסתירה
    assert a["reduction"] == pytest.approx(15000) and a["remaining"] == pytest.approx(85000) and a["tax_125b"] == pytest.approx(25500)
    assert b["tax_125b"] == pytest.approx(25500)


def test_fpc_actual_dividend_smaller_than_tax_paid():
    # 75ב1(ו)(2): ההפחתה אינה עולה על הדיבידנד: דיבידנד 10,000 < מס 115,000 → יתרה 0
    r = run("--mode", "fpc", "--profit", "1000000", "--share", "0.5", "--controlling", "--actual-dividend", "10000",
            "--recipient", "individual", "--no-material")
    assert r["actual_dividend"]["remaining"] == 0 and r["actual_dividend"]["tax_125b"] == 0


def test_fpc_missing_facts_not_guessed():
    # 75ב1(א): בלי נתונים — לא מנחשים
    r = run("--mode", "fpc")
    assert r["notional_dividend"] is None and len(r["missing_facts"]) >= 5
