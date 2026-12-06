"""
D11-F05 — calc.py transparent-sale: 64(ג)(5) חברת בית, 64א(א)(7) חברה משפחתית, 64א1(ב)(8) חברה שקופה.
הערכים הצפויים חושבו ידנית מנוסח הסעיפים (lookup.py ordinance 64 / 64א / 64א1), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "transparent-sale", *args],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_house_reduction_only():
    # 64(ג)(5)(א): הפחתה = 300,000 × 0.25 = 75,000 → תמורה 925,000; רווח 925,000 − 400,000 = 525,000
    r = run("--regime", "house", "--proceeds", "1000000", "--cost", "400000", "--undistributed", "300000",
            "--share-fraction", "0.25", "--net-attributed", "100000", "--index-ratio", "1")
    assert r["reduction"] == pytest.approx(75000) and r["adjusted_proceeds"] == pytest.approx(925000)
    assert r["gain"] == pytest.approx(525000) and r["real_gain"] == pytest.approx(525000)
    assert r["buyer_cost_reduction"] == pytest.approx(75000) and r["section_94b_applies"] is False


def test_house_losses_added_to_proceeds_and_offset():
    # 64(ג)(5)(ג): הפסד נטו 200,000 מתווסף לתמורה: 1,000,000 − 75,000 + 200,000 = 1,125,000; רווח 725,000
    # 88: סכום אינפלציוני = 400,000 × 0.2 = 80,000 → ריאלי 645,000; (ג)(2): קיזוז min(150,000, 200,000) = 150,000
    r = run("--regime", "house", "--proceeds", "1000000", "--cost", "400000", "--undistributed", "300000",
            "--share-fraction", "0.25", "--net-attributed", "-200000", "--unoffset-losses", "150000", "--index-ratio", "1.2")
    assert r["adjusted_proceeds"] == pytest.approx(1125000) and r["gain"] == pytest.approx(725000)
    assert r["inflationary"] == pytest.approx(80000) and r["real_gain"] == pytest.approx(645000)
    assert r["offsettable_loss"] == pytest.approx(150000)


def test_family_owner_died_no_loss_addition():
    # 64א(א)(7)(א): 100,000 × 0.5 = 50,000 → 450,000; (ג)(1): נישום נפטר — ההפסד (80,000) לא מתווסף; רווח 450,000 − 300,000 = 150,000
    r = run("--regime", "family", "--proceeds", "500000", "--cost", "300000", "--undistributed", "100000",
            "--share-fraction", "0.5", "--net-attributed", "-80000", "--owner-died", "--index-ratio", "1")
    assert r["adjusted_proceeds"] == pytest.approx(450000) and r["losses_used"] == 0
    assert r["gain"] == pytest.approx(150000)


def test_family_loss_added_when_alive():
    # אותו מקרה בלי פטירה: 450,000 + 80,000 = 530,000; רווח 230,000
    r = run("--regime", "family", "--proceeds", "500000", "--cost", "300000", "--undistributed", "100000",
            "--share-fraction", "0.5", "--net-attributed", "-80000", "--index-ratio", "1")
    assert r["adjusted_proceeds"] == pytest.approx(530000) and r["gain"] == pytest.approx(230000)


def test_transparent_loss_reduces_cost_capped():
    # 64א1(ב)(8)(א): 200,000 × 0.1 = 20,000 → תמורה 780,000; (ג): הפסד 120,000 מופחת ממחיר 100,000 — מוגבל ל-100,000 → מחיר 0
    r = run("--regime", "transparent", "--proceeds", "800000", "--cost", "100000", "--undistributed", "200000",
            "--share-fraction", "0.1", "--net-attributed", "-120000", "--index-ratio", "1")
    assert r["adjusted_cost"] == pytest.approx(0) and r["adjusted_proceeds"] == pytest.approx(780000)
    assert r["gain"] == pytest.approx(780000) and r["losses_used"] == pytest.approx(100000)
    assert r["offsettable_loss"] is None


def test_missing_facts_asked_not_guessed():
    r = run("--regime", "house", "--proceeds", "1000", "--cost", "500")
    assert r["reduction"] == 0 and len(r["missing_facts"]) >= 3


def test_buyer_cost_and_existing_command_intact():
    r = run("--regime", "transparent", "--proceeds", "100", "--cost", "50", "--undistributed", "40",
            "--share-fraction", "0.5", "--net-attributed", "10", "--buyer-cost", "100", "--index-ratio", "1")
    assert r["buyer_cost_after"] == pytest.approx(80)   # 100 − 40×0.5
    p = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "pc-62a", "--total-income", "100", "--service-income", "80",
                        "--months", "30"], capture_output=True, text=True, timeout=30)
    assert p.returncode == 0
