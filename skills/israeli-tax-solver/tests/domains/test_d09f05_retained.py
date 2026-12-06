"""
D09-F05 — רווחים כלואים: retained-assets (81ג(א)(3)), retained-exempt (81א, 81ג(ג)), pc-62a (62א(א1)(2)(א),(ב)(2)).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 81א / 81ג / 62א), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_assets_floor_81g_a3():
    # 81ג(א)(3): 5,000,000 - 1,200,000 (מיוחדים) - 100,000 (הון עצמי) - 300,000 (קשור) + 400,000 (מוחזק) = 3,800,000
    r = run("retained-assets", "--assets-cost", "5000000", "--special-assets", "1200000", "--equity", "100000",
            "--related-loan", "300000", "--held-cost", "400000")
    assert r["net_assets"] == 3_800_000 and r["negative"] is False


def test_assets_floor_negative_flagged():
    # 1,000,000 - 900,000 - 300,000 = -200,000 — שלילי, הרצפה אינה מכריעה
    r = run("retained-assets", "--assets-cost", "1000000", "--special-assets", "900000", "--equity", "300000")
    assert r["net_assets"] == -200_000 and r["negative"] is True


def test_exempt_alternatives_compare():
    # נצברים 10M; הוצאות 600K; נכסים נטו 6M. חלופה (1): פטור 4M-1M=3M, אין רצפת נכסים (81ג(ג)) — נחשב 7M-750K=6.25M עודפים -> 125,000.
    # חלופה (2): פטור 2.5M; חייבים 7.5M; רצפה 6M -> עודפים 1.5M -> 30,000. ללא פטור: 10M-6M=4M -> 80,000.
    r = run("retained-exempt", "--accumulated", "10000000", "--opt1-profits", "4000000", "--special-assets", "1000000",
            "--opt2-profits", "2500000", "--expenses", "600000", "--net-assets", "6000000")
    runs = r["runs"]
    assert runs["ללא פטור"]["tax"] == 80_000
    assert runs["חלופה (1)"]["excess"] == 6_250_000 and runs["חלופה (1)"]["tax"] == 125_000
    assert runs["חלופה (2)"]["excess"] == 1_500_000 and runs["חלופה (2)"]["tax"] == 30_000
    assert r["best"] == "חלופה (2)"


def test_exempt_option1_special_assets_exceed_profits():
    # עלות נכסים מיוחדים גבוהה מהרווחים — הפטור לא שלילי (0)
    r = run("retained-exempt", "--accumulated", "3000000", "--opt1-profits", "500000", "--special-assets", "800000")
    assert r["exempt_option1"] == 0


def test_62a_a1_double_count_reduction():
    # 62א(א1)(1): 900,000 - 25%*2,000,000 = 400,000; (א1)(2)(א): פחות 100,000 = 300,000; חלק 50% = 150,000. רווחיות 45% > 25%
    r = run("pc-62a", "--activity-income", "2000000", "--activity-taxable", "900000", "--already-attributed-a", "100000",
            "--profit-share", "0.5")["a1"]
    assert r["attributed"] == 150_000


def test_62a_a1_default_unchanged():
    r = run("pc-62a", "--activity-income", "2000000", "--activity-taxable", "900000", "--profit-share", "0.5")["a1"]
    assert r["attributed"] == 200_000


def test_62a_a1_partnership_below_10pct_not_applicable():
    # (א1)(2)(ב)(2): חלק שותפות 8% < 10% — (א1)(1) לא חל
    r = run("pc-62a", "--activity-income", "2000000", "--activity-taxable", "900000", "--partnership-share", "0.08")["a1"]
    assert r["attributed"] == 0 and r["partnership_lt_10"] is True
