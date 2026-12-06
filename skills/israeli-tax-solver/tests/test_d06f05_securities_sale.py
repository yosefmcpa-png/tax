"""
D06-F05 — calc.py securities-sale: 88 (סכום אינפלציוני), 91(ב),(ב1),(ג), 92, 121ב, תקנה 2 (ניכוי במקור).
הערכים הצפויים חושבו ידנית מנוסח הסעיפים (lookup.py ordinance 88/91/92, securities_wht_regs 2), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "securities-sale", *args],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_inflationary_amount_and_flat_25():
    # 88: מתואם = 100,000×1.10 = 110,000 → סכום אינפלציוני 10,000; ריווח 50,000 → ריאלי 40,000; 91(ב)(1): 25% = 10,000
    r = run("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10",
            "--purchase-date", "2020-01-01", "--sale-date", "2025-01-01")
    assert r["inflationary_amount"] == pytest.approx(10000) and r["real_gain"] == pytest.approx(40000)
    assert r["tax"] == pytest.approx(10000) and r["statutory_withholding"] == pytest.approx(10000)
    assert r["linear"] is False


def test_significant_shareholder_30_but_withholding_stays_25():
    # 91(ב)(2): 30%×40,000 = 12,000; תקנה 2(א): ניכוי 25%×40,000 = 10,000
    r = run("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10", "--significant",
            "--purchase-date", "2020-01-01", "--sale-date", "2025-01-01", "--withheld", "10000")
    assert r["tax"] == pytest.approx(12000) and r["statutory_withholding"] == pytest.approx(10000)
    assert r["balance_vs_withheld"] == pytest.approx(2000)


def test_unlinked_bond_15_and_20_all_gain_real():
    # 91(ב)(3)(א): כל הרווח ריאלי; 15% × 20,000 = 3,000; מהותי 20% = 4,000; תקנה 2(ב): ניכוי 15% מרווח ההון = 3,000
    r = run("--proceeds", "120000", "--cost", "100000", "--unlinked-bond", "--index-ratio", "1.5")
    assert r["inflationary_amount"] == 0 and r["real_gain"] == pytest.approx(20000)
    assert r["tax"] == pytest.approx(3000) and r["statutory_withholding"] == pytest.approx(3000)
    r = run("--proceeds", "120000", "--cost", "100000", "--unlinked-bond", "--significant")
    assert r["tax"] == pytest.approx(4000)


def test_loss_has_no_tax_and_is_carried():
    r = run("--proceeds", "80000", "--cost", "100000", "--index-ratio", "1.2")
    assert r["total_tax"] == 0 and r["loss_nominal"] == pytest.approx(20000) and r["loss_carried_forward"] == pytest.approx(20000)


def test_loss_offset_current_then_carry():
    # 92(א)(1),(ב): ריאלי 40,000 − 15,000 שוטף − 10,000 מועבר = 15,000 → 25% = 3,750
    r = run("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10", "--current-loss", "15000", "--carry-loss", "10000")
    assert r["taxable_real_gain"] == pytest.approx(15000) and r["tax"] == pytest.approx(3750) and r["loss_carried_forward"] == 0
    # הפסדים עולים על הרווח: 40,000 מול 50,000 שוטף + 10,000 מועבר → חייב 0, נשארים 20,000 להעברה
    r = run("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10", "--current-loss", "50000", "--carry-loss", "10000")
    assert r["taxable_real_gain"] == 0 and r["loss_carried_forward"] == pytest.approx(20000)


def test_missing_index_ratio_is_asked_not_guessed():
    r = run("--proceeds", "150000", "--cost", "100000")
    assert any("יחס המדד" in m for m in r["missing_facts"]) and r["inflationary_amount"] == 0


def test_linear_split_2011_to_2013():
    # 88/91(ב1): החזקה 1.1.2011–1.1.2013 = 731 ימים; עד 31.12.2011 = 365 ימים; ריאלי 83,100−10,000 = 73,100 (=731×100)
    # חלק ראשון 36,500 × 20% = 7,300; יתרה 36,600 × 25% = 9,150; סה"כ 16,450
    args = ("--proceeds", "183100", "--cost", "100000", "--index-ratio", "1.10",
            "--purchase-date", "2011-01-01", "--sale-date", "2013-01-01")
    r = run(*args)
    assert r["linear"] is True and r["linear_days"] == {"days_total": 731, "days_pre2003": 0, "days_2003_2011": 365, "days_from_2012": 366}
    assert r["tax"] == pytest.approx(16450)


def test_linear_exception_listed_before_2012():
    # 91(ב1)(1ב): ני"ע רשום שנרשם לפני 2012 — אין חלוקה: 25% × 73,100 = 18,275
    r = run("--proceeds", "183100", "--cost", "100000", "--index-ratio", "1.10",
            "--purchase-date", "2011-01-01", "--sale-date", "2013-01-01", "--listed-pre2012")
    assert r["linear"] is False and r["tax"] == pytest.approx(18275)


def test_linear_pre2003_uses_section_121():
    # רכישה 1.1.2002, מכירה 1.1.2004: 730 ימים; עד 2003 = 365; 2003–2011 = 365. ריאלי 73,000 → 36,500 לכל תקופה.
    # עד 2003: 121 (31% להכנסה שאינה מיגיעה) = 11,315; 2003–2011: 20% = 7,300; סה"כ 18,615
    r = run("--proceeds", "183000", "--cost", "100000", "--index-ratio", "1.10",
            "--purchase-date", "2002-01-01", "--sale-date", "2004-01-01")
    assert r["tax"] == pytest.approx(18615)
    assert any("94ב" in m for m in r["missing_facts"])


def test_surtax_on_high_other_income():
    # ריאלי 100,000 × 25% = 25,000; מס יסף 3% × (700,000+100,000−721,560) = 2,353.2; ההון לבדו מתחת לסף → אין 2%
    r = run("--proceeds", "200000", "--cost", "100000", "--index-ratio", "1.0", "--other-income", "700000",
            "--purchase-date", "2020-01-01", "--sale-date", "2025-01-01")
    assert r["tax"] == pytest.approx(25000) and r["surtax"]["total"] == pytest.approx(2353.2)


def test_withholding_refund():
    r = run("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10", "--withheld", "12000",
            "--purchase-date", "2020-01-01", "--sale-date", "2025-01-01")
    assert r["balance_vs_withheld"] == pytest.approx(-2000)
