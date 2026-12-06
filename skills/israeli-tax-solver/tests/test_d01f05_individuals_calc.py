"""D01-F05 — surtax (121ב), institution-credit (44), spouse-helper (39). ערכים צפויים חושבו ביד מנוסח הסעיף."""
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def fail(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), *args], capture_output=True, text=True, timeout=30)


def test_surtax_general_and_capital():
    # 121ב(א): (1,000,000-721,560)*3% = 8,353.2 ; (א1): (800,000-721,560)*2% = 1,568.8
    r = run("surtax", "--taxable-income", "1000000", "--capital-income", "800000")
    assert abs(r["general"] - 8353.2) < 0.01 and abs(r["capital_extra"] - 1568.8) < 0.01 and abs(r["surtax"] - 9922.0) < 0.01


def test_surtax_capital_below_threshold_no_extra():
    # הכנסה הונית 500,000 < סף — אין 2% (121ב(א1)); 3% על (900,000-721,560)=178,440 → 5,353.2
    r = run("surtax", "--taxable-income", "900000", "--capital-income", "500000")
    assert r["capital_extra"] == 0 and abs(r["surtax"] - 5353.2) < 0.01


def test_surtax_below_threshold():
    assert run("surtax", "--taxable-income", "700000")["surtax"] == 0


def test_surtax_residential_below_value_threshold_excluded():
    # 121ב(ה): שווי 5,000,000 <= 5,385,285 — השבח 2,000,000 לא נכלל → 1,200,000 → (1,200,000-721,560)*3% = 14,353.2
    r = run("surtax", "--taxable-income", "3200000", "--capital-income", "2000000",
            "--residential-gain", "2000000", "--residential-sale-value", "5000000")
    assert abs(r["surtax"] - 14353.2) < 0.01 and r["excluded_residential"] == 2000000


def test_surtax_residential_above_threshold_included():
    # שווי 6,000,000 והמכירה לא פטורה — השבח נכלל: (3,200,000-721,560)*3% + (2,000,000-721,560)*2% = 74,353.2 + 25,568.8
    r = run("surtax", "--taxable-income", "3200000", "--capital-income", "2000000",
            "--residential-gain", "2000000", "--residential-sale-value", "6000000")
    assert abs(r["surtax"] - 99922.0) < 0.01


def test_surtax_inflationary_excluded():
    # סכום אינפלציוני 100,000 נכלל בהכנסה ובהונית ואינו נמנה: total 1,000,000-100,000=900,000 → 5,353.2 ; הוני 700,000 < סף
    r = run("surtax", "--taxable-income", "1000000", "--capital-income", "800000", "--inflationary-amount", "100000")
    assert abs(r["surtax"] - 5353.2) < 0.01


def test_surtax_rejects_capital_gt_total():
    assert fail("surtax", "--taxable-income", "100", "--capital-income", "200").returncode != 0


def test_institution_credit_basic():
    # 44: 35% * (60,000 - 12.5%*200,000=25,000) = 35% * 35,000 = 12,250
    r = run("institution-credit", "--paid", "60000", "--taxable-income", "200000")
    assert abs(r["credit"] - 12250.0) < 0.01 and r["over_income_cap"] is True and r["cap_applied"] is False


def test_institution_credit_below_floor():
    assert run("institution-credit", "--paid", "20000", "--taxable-income", "200000")["credit"] == 0


def test_institution_credit_cap_flag_and_tax_limit():
    r = run("institution-credit", "--paid", "60000", "--taxable-income", "200000", "--apply-income-cap")
    assert r["credit"] == 0
    r = run("institution-credit", "--paid", "60000", "--taxable-income", "100000", "--tax", "5000")
    # (60,000-12,500)*35% = 16,625; מוגבל למס 5,000
    assert abs(r["credit"] - 16625.0) < 0.01 and r["credit_used"] == 5000 and abs(r["credit_unused"] - 11625.0) < 0.01


def test_spouse_helper_points():
    # 39: 1.5 ללא נקודת קיצבה; 1.75 עם; +1 (37) ליחיד מוטב; נקודה 2,904 ₪ (33א, 2024–2027)
    assert run("spouse-helper", "--hours-per-week", "24", "--months", "9", "--calc", "joint")["points"] == 1.5
    r = run("spouse-helper", "--hours-per-week", "30", "--months", "9", "--calc", "joint", "--pension-point", "--eligible-37")
    assert r["points"] == 2.75 and abs(r["value"] - 2.75 * 2904) < 0.01


def test_spouse_helper_thresholds_and_separate():
    assert run("spouse-helper", "--hours-per-week", "23.9", "--months", "9", "--calc", "joint")["points"] == 0
    assert run("spouse-helper", "--hours-per-week", "30", "--months", "8", "--calc", "joint")["points"] == 0
    # 66(ג)(2): חישוב נפרד — אין זכאות לפי 39
    assert run("spouse-helper", "--hours-per-week", "30", "--months", "12", "--calc", "separate")["points"] == 0
