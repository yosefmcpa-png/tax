"""
D21-F05 — calc.py ni-nonworker: ב"ל ובריאות למי שאינו עובד ואינו עובד עצמאי.
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ni 345|348|351 ; lookup.py health_insurance 14 ; לוח י' ולוח י"א), לא דרך calc.py.
פרמטרים 2026: סף מופחת 7,703; תקרה 51,910; שכר ממוצע 13,769 (הערת עורך לסעיף 47) →
  צוק 348(א1) = 25% = 3,442.25 ; הכנסה מזערית (לוח י"א פרט 4) = 15% = 2,065.35.
שיעורי לוח י' (שאינו עובד): 6.92% על החלק עד 7,703 ; 7.00% מעליו. בריאות 14(ג)(2): 5.17%, לא פחות מ-123.
  1. הכנסה 0 → הכנסה מזערית 2,065.35: ב"ל 2,065.35×0.0692 = 142.92222 ; בריאות max(106.78, 123) = 123 ; סה"כ 265.92222.
  2. הכנסה 3,000 (≤ 3,442.25) → 348(א1): לא באה בחשבון → כמו 1.
  3. הכנסה 3,500 (> צוק) → כולה נכללת: ב"ל 3,500×0.0692 = 242.20 ; בריאות 3,500×0.0517 = 180.95 ; סה"כ 423.15.
  4. הכנסה 10,000: ב"ל 7,703×0.0692 + 2,297×0.07 = 533.0476 + 160.79 = 693.8376 ; בריאות 517 ; סה"כ 1,210.8376.
  5. הכנסה 60,000 → תקרה 51,910: ב"ל 533.0476 + 44,207×0.07 (=3,094.49) = 3,627.5376 ; בריאות 51,910×0.0517 = 2,683.747 ; סה"כ 6,311.2846.
  6. שנתי 120,000 = חודשי 10,000 → כמו 4.
  7. הכנסה מעבודה 3,000 (348(א1) לא חל): ב"ל 3,000×0.0692 = 207.60 ; בריאות 155.10 ; סה"כ 362.70.
  8. קצבת אזרח ותיק (351(ב)), הכנסה 10,000: נותר ענף תאונות 0.06% / 0.07% (335(ד)):
     7,703×0.0006 + 2,297×0.0007 = 4.6218 + 1.6079 = 6.2297 ; בריאות 14(ה)(2): 237 (340 עם בן זוג ; 123 עם השלמת הכנסה 14(ה)(1)).
  9. גיל פרישה בלי קצבה (351(ג)) — ב"ל כמו 8, בריאות רגילה 517.
  10. שורות הענפים ב-tax_data מסתכמות ל-6.92% / 7.00% (סך הכל בלוח י').
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "ni-nonworker", *args], capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


@pytest.mark.parametrize("args,ni,health,total", [
    (["--income", "0"], 142.92222, 123, 265.92222),
    (["--income", "3000"], 142.92222, 123, 265.92222),
    (["--income", "3442.25"], 142.92222, 123, 265.92222),
    (["--income", "3500"], 242.2, 180.95, 423.15),
    (["--income", "10000"], 693.8376, 517.0, 1210.8376),
    (["--income", "60000"], 3627.5376, 2683.747, 6311.2846),
    (["--income", "120000", "--annual"], 693.8376, 517.0, 1210.8376),
    (["--income", "3000", "--income-from-work"], 207.6, 155.1, 362.7),
    (["--income", "10000", "--status", "old-age-pension"], 6.2297, 237, 243.2297),
    (["--income", "10000", "--status", "old-age-pension", "--spouse-pension"], 6.2297, 340, 346.2297),
    (["--income", "10000", "--status", "old-age-pension-supplement"], 6.2297, 123, 129.2297),
    (["--income", "10000", "--status", "retirement-age"], 6.2297, 517.0, 523.2297),
])
def test_values(args, ni, health, total):
    r = run(*args)
    assert r["ni"] == pytest.approx(ni, abs=1e-3)
    assert r["health"] == pytest.approx(health, abs=1e-3)
    assert r["total"] == pytest.approx(total, abs=1e-3)


def test_cliff_flag_and_missing_facts():
    r = run("--income", "3000")
    assert r["cliff_applied"] is True and run("--income", "3500")["cliff_applied"] is False
    assert len(r["missing_facts"]) >= 4


def test_average_wage_override():
    r = run("--income", "0", "--average-wage", "10000")      # מזערית 15% × 10,000 = 1,500 → 1,500×0.0692 = 103.8
    assert r["insurable"] == pytest.approx(1500) and r["ni"] == pytest.approx(103.8)


def test_branches_sum_to_table_total():
    d = json.loads((SCRIPTS / "tax_data.json").read_text(encoding="utf-8"))["national_insurance"]["non_worker"]
    assert sum(b["reduced"] for b in d["branches"].values()) == pytest.approx(d["reduced_ni"])
    assert sum(b["full"] for b in d["branches"].values()) == pytest.approx(d["full_ni"])


def test_existing_ni_unchanged():
    r = json.loads(subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "ni", "--income", "10000"],
                                  capture_output=True, text=True, timeout=30).stdout.split("```json", 1)[1].split("```", 1)[0])
    # שכיר 10,000: ב"ל 7,703×0.0104 + 2,297×0.07 = 80.1112 + 160.79 = 240.9012 ; בריאות 7,703×0.0323 + 2,297×0.0517 = 248.8069 + 118.7549 = 367.5618
    assert r["ni"] == pytest.approx(240.9012, abs=1e-3) and r["health"] == pytest.approx(367.5618, abs=1e-3)


def test_2027_requires_no_branch_detail():
    assert run("--income", "10000", "--year", "2027")["ni_rate_reduced"] == pytest.approx(0.0461)
    assert run("--income", "10000", "--status", "old-age-pension", "--year", "2027", ok=False).returncode != 0
