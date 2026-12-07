"""
D11-F06 — calc.py transparent-sale: מכירת מניה בחברת בית / משפחתית / שקופה.
סעיפים: 64(ג)(5) [house], 64א(א)(7) [family], 64א1(ב)(8) [transparent]; הפניה ל-88 (סכום אינפלציוני).
הערכים הצפויים חושבו ידנית מנוסח הסעיפים (lookup.py ordinance 64 / 64א / 64א1), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "transparent-sale", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = _raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# ── 64(ג)(5)(א),(ג)(1): חברת בית — הפחתה מהתמורה + הפסדים מתווספים לתמורה ──────────────────────
def test_house_reduction_and_losses_added_to_proceeds():
    # 64(ג)(5)(א): 300,000 × 0.25 = 75,000 מופחת מהתמורה → 925,000
    # 64(ג)(5)(ג)(1): הפסד נטו 200,000 מתווסף לתמורה → 1,125,000; רווח 1,125,000 − 400,000 = 725,000
    # 88: סכום אינפלציוני = 400,000 × (1.2 − 1) = 80,000; ריאלי 645,000
    r = run("--regime", "house", "--proceeds", "1000000", "--cost", "400000", "--undistributed", "300000",
            "--share-fraction", "0.25", "--net-attributed", "-200000", "--index-ratio", "1.2")
    assert r["law"] == "64(ג)(5)"
    assert r["reduction"] == pytest.approx(75000)
    assert r["adjusted_proceeds"] == pytest.approx(1125000)
    assert r["adjusted_cost"] == pytest.approx(400000)
    assert r["gain"] == pytest.approx(725000)
    assert r["inflationary"] == pytest.approx(80000)
    assert r["real_gain"] == pytest.approx(645000)
    assert r["section_94b_applies"] is False        # 64(ג)(5)(ב)


# ── 64(ג)(5)(ג)(2): קיזוז הפסד שנוסף לתמורה — מוגבל להפסד שנוסף ולרווח הריאלי ───────────────────
@pytest.mark.parametrize("unoffset,expected", [
    (150000, 150000),   # פחות מההפסד שנוסף (200,000) → כולו
    (300000, 200000),   # יותר מההפסד שנוסף → מוגבל ל-200,000
    (0, None),          # אין הפסד לא מקוזז → אין קיזוז
])
def test_house_offsettable_loss_capped_by_added_losses(unoffset, expected):
    # רווח: 500,000 − 0 + 200,000 − 450,000 = 250,000 (ללא מדד → ריאלי 250,000)
    r = run("--regime", "house", "--proceeds", "500000", "--cost", "450000", "--net-attributed", "-200000",
            "--unoffset-losses", str(unoffset))
    assert r["real_gain"] == pytest.approx(250000)
    if expected is None:
        assert r["offsettable_loss"] is None
    else:
        assert r["offsettable_loss"] == pytest.approx(expected)


def test_house_offsettable_loss_capped_by_real_gain():
    # 64(ג)(5)(ג)(2): רווח = 100,000 + 200,000 − 250,000 = 50,000 → הקיזוז לא עולה על הרווח הריאלי
    r = run("--regime", "house", "--proceeds", "100000", "--cost", "250000", "--net-attributed", "-200000",
            "--unoffset-losses", "300000")
    assert r["real_gain"] == pytest.approx(50000)
    assert r["offsettable_loss"] == pytest.approx(50000)


# ── 64א(א)(7)(ג)(1): חברה משפחתית — נפטר הנישום לפני המכירה ───────────────────────────────────
def test_family_losses_added_unless_owner_died():
    # 64א(א)(7)(א): 100,000 × 0.5 = 50,000 → תמורה 750,000
    base = ("--regime", "family", "--proceeds", "800000", "--cost", "300000", "--undistributed", "100000",
            "--share-fraction", "0.5", "--net-attributed", "-120000")
    alive = run(*base)
    assert alive["law"] == "64א(א)(7)"
    assert alive["adjusted_proceeds"] == pytest.approx(870000)   # 750,000 + 120,000
    assert alive["gain"] == pytest.approx(570000)
    died = run(*base, "--owner-died")
    assert died["adjusted_proceeds"] == pytest.approx(750000)    # ההפסדים אינם מתווספים
    assert died["losses_used"] == 0
    assert died["gain"] == pytest.approx(450000)
    assert died["offsettable_loss"] is None                      # אין הפסד שנוסף → אין קיזוז לפי (ג)(2)


# ── 64א1(ב)(8)(ג): חברה שקופה — הפסדים מופחתים מהמחיר המקורי, לא מתווספים לתמורה ─────────────────
def test_transparent_losses_reduce_cost_not_added_to_proceeds():
    # (א): 200,000 × 0.5 = 100,000 → תמורה 900,000. (ג): מחיר מקורי 400,000 − 150,000 = 250,000. רווח 650,000.
    r = run("--regime", "transparent", "--proceeds", "1000000", "--cost", "400000", "--undistributed", "200000",
            "--share-fraction", "0.5", "--net-attributed", "-150000", "--unoffset-losses", "50000")
    assert r["law"] == "64א1(ב)(8)"
    assert r["adjusted_proceeds"] == pytest.approx(900000)
    assert r["adjusted_cost"] == pytest.approx(250000)
    assert r["gain"] == pytest.approx(650000)
    assert r["offsettable_loss"] is None      # 64א1 אינו כולל מנגנון קיזוז כמו (ג)(2) בחברת בית/משפחתית


@pytest.mark.parametrize("net,expected_cost,note", [
    (-100000, 0, False),    # הפסדים = מחיר מקורי בדיוק — "עד גובה" — ללא הערת חריגה
    (-250000, 0, True),     # הפסדים > מחיר מקורי → מוגבל ל-100,000
    (-40000, 60000, False),
])
def test_transparent_loss_cap_at_cost(net, expected_cost, note):
    # 64א1(ב)(8)(ג): "עד גובה המחיר המקורי המתואם"; מחיר מקורי 100,000
    r = run("--regime", "transparent", "--proceeds", "500000", "--cost", "100000", "--net-attributed", str(net))
    assert r["adjusted_cost"] == pytest.approx(expected_cost)
    assert r["gain"] == pytest.approx(500000 - expected_cost)
    assert any("64א1(ב)(8)(ג)" in n for n in r["notes"]) is note


def test_transparent_owner_died_has_no_effect():
    # 64א1(ב)(8) אינו כולל חריג פטירה (קיים רק ב-64א(א)(7)(ג)(1))
    a = run("--regime", "transparent", "--proceeds", "500000", "--cost", "300000", "--net-attributed", "-50000")
    b = run("--regime", "transparent", "--proceeds", "500000", "--cost", "300000", "--net-attributed", "-50000",
            "--owner-died")
    assert a["adjusted_cost"] == b["adjusted_cost"] == pytest.approx(250000)


# ── הגדרת "הפסדים": רק סכום שלילי (64(ג)(5)(ג)(1); 64א1(ב)(8)(ג)) ────────────────────────────────
@pytest.mark.parametrize("regime", ["house", "family", "transparent"])
@pytest.mark.parametrize("net", ["0", "300000"])
def test_zero_or_positive_attributed_income_is_not_a_loss(regime, net):
    r = run("--regime", regime, "--proceeds", "700000", "--cost", "200000", "--net-attributed", net)
    assert r["losses_used"] == 0
    assert r["adjusted_proceeds"] == pytest.approx(700000)
    assert r["adjusted_cost"] == pytest.approx(200000)


# ── גבולות יחס הזכויות: 0 ו-1 (64א1(ב)(8)(א)) ──────────────────────────────────────────────────
@pytest.mark.parametrize("frac,reduction", [(0, 0), (1, 100000), (0.3, 30000)])
def test_share_fraction_boundaries(frac, reduction):
    r = run("--regime", "transparent", "--proceeds", "600000", "--cost", "200000", "--undistributed", "100000",
            "--share-fraction", str(frac))
    assert r["reduction"] == pytest.approx(reduction)
    assert r["adjusted_proceeds"] == pytest.approx(600000 - reduction)
    assert r["buyer_cost_reduction"] == pytest.approx(reduction)    # הרוכש: אותה הפחתה מהמחיר המקורי


def test_buyer_cost_after_reduction():
    # 64(ג)(5)(א): הפחתה = 300,000 × 0.25 = 75,000 גם מהמחיר המקורי של הרוכש: 500,000 − 75,000
    r = run("--regime", "house", "--proceeds", "1000000", "--cost", "400000", "--undistributed", "300000",
            "--share-fraction", "0.25", "--buyer-cost", "500000")
    assert r["buyer_cost_after"] == pytest.approx(425000)


# ── קלט חסר/אפס: לא מנחשים — מדווחים כעובדות לבירור ───────────────────────────────────────────
def test_missing_inputs_reported_not_guessed():
    # 64א(א)(7)(א): בלי רווחים/יחס — אין הפחתה; רווח 800,000 − 300,000 = 500,000
    r = run("--regime", "family", "--proceeds", "800000", "--cost", "300000")
    assert r["reduction"] == 0
    assert r["gain"] == pytest.approx(500000)
    assert len(r["missing_facts"]) == 4      # undistributed, share-fraction, net-attributed, index-ratio


def test_zero_proceeds_and_cost():
    r = run("--regime", "house", "--proceeds", "0", "--cost", "0", "--undistributed", "0", "--share-fraction", "0",
            "--net-attributed", "0")
    assert r["gain"] == 0
    assert r["real_gain"] is None and r["inflationary"] is None   # אין רווח → אין חלוקה ל-88


# ── 88: סכום אינפלציוני — תקרה ברווח, ללא מדד שלילי, הפסד ──────────────────────────────────────
def test_inflationary_amount_capped_at_gain():
    # עלות 400,000 × 0.5 = 200,000 > רווח 50,000 → סכום אינפלציוני = הרווח; ריאלי 0
    r = run("--regime", "house", "--proceeds", "450000", "--cost", "400000", "--index-ratio", "1.5")
    assert r["inflationary"] == pytest.approx(50000)
    assert r["real_gain"] == pytest.approx(0)


def test_index_ratio_below_one_gives_no_inflationary_amount():
    r = run("--regime", "house", "--proceeds", "600000", "--cost", "400000", "--index-ratio", "0.9")
    assert r["inflationary"] == pytest.approx(0)
    assert r["real_gain"] == pytest.approx(200000)


def test_capital_loss_has_no_real_gain():
    r = run("--regime", "transparent", "--proceeds", "100000", "--cost", "400000", "--index-ratio", "1.3")
    assert r["gain"] == pytest.approx(-300000)
    assert r["real_gain"] is None and r["inflationary"] is None


def test_negative_adjusted_proceeds_flagged():
    # 64(ג)(5)(א): הפחתה 400,000 > תמורה 50,000 → תמורה מותאמת שלילית — נדרשת אזהרה
    r = run("--regime", "house", "--proceeds", "50000", "--cost", "10000", "--undistributed", "400000",
            "--share-fraction", "1")
    assert r["adjusted_proceeds"] == pytest.approx(-350000)
    assert r["notes"], "תמורה מותאמת שלילית חייבת להניב הערה"


# ── קלט לא חוקי נדחה ב-CLI ─────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("bad", [
    ("--cost", "-1"), ("--proceeds", "-5"), ("--undistributed", "-100"), ("--share-fraction", "1.5"),
    ("--share-fraction", "-0.1"), ("--index-ratio", "0"),
])
def test_invalid_inputs_rejected(bad):
    base = {"--regime": "house", "--proceeds": "100000", "--cost": "50000"}
    base[bad[0]] = bad[1]
    args = [x for kv in base.items() for x in kv]
    assert _raw(*args).returncode != 0
