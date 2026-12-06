"""
D19-F05 — calc.py purchase-tax-special (תקנות 2, 12, 12א, 20, 21) ו-re-objection (87, 88).
הערכים הצפויים חושבו ידנית מנוסח החוק/התקנות (lookup.py), לא דרך calc.py.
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


def test_non_residential_6pct_and_one_sixth_refund():
    # תקנה 2(1): 2,000,000 × 6% = 120,000; 2(1א): שישית = 20,000
    r = run("purchase-tax-special", "--kind", "non-residential", "--price", "2000000", "--date", "2026-06-01", "--land-with-plan")
    assert r["tax"] == pytest.approx(120_000) and r["refund_if_conditions"] == pytest.approx(20_000)
    assert r["net_after_refund"] == pytest.approx(100_000)


def test_oleh_business_2026():
    # 12(ב): 1,988,090 × 0.5% = 9,940.45; (3,000,000 − 1,988,090) × 5% = 50,595.5 → 60,535.95
    r = run("purchase-tax-special", "--kind", "oleh-business", "--price", "3000000", "--date", "2026-06-01", "--entry-date", "2025-03-01")
    assert r["tax"] == pytest.approx(60_535.95) and r["eligible"] is True


def test_oleh_business_2022_threshold_and_window():
    # תקופת סכומים 2022 (16.1.2022–15.1.2023): 1,902,945 × 0.5% + (2,500,000 − 1,902,945) × 5% = 9,514.725 + 29,852.75
    r = run("purchase-tax-special", "--kind", "oleh-business", "--price", "2500000", "--date", "2022-06-01", "--entry-date", "2021-01-01")
    assert r["tax"] == pytest.approx(39_367.475)
    # מחוץ לחלון 7 שנים (כניסה 2010) — לא זכאי, אזהרה
    r2 = run("purchase-tax-special", "--kind", "oleh-business", "--price", "2500000", "--date", "2022-06-01", "--entry-date", "2010-01-01")
    assert r2["eligible"] is False and r2["warnings"]


def test_oleh_apartment_above_minimum_amount():
    # 12א: 0 עד 1,978,745; 0.5% עד 6,055,070 = 4,076,325 × 0.005 = 20,381.625; 8% על (8,000,000 − 6,055,070) = 155,594.4
    r = run("purchase-tax-special", "--kind", "oleh-apartment", "--price", "8000000", "--date", "2026-06-01", "--entry-date", "2025-01-01")
    assert r["tax"] == pytest.approx(175_976.025)


def test_oleh_apartment_between_thresholds():
    # 3,000,000: (3,000,000 − 1,978,745) × 0.5% = 5,106.275
    r = run("purchase-tax-special", "--kind", "oleh-apartment", "--price", "3000000", "--date", "2026-06-01", "--entry-date", "2025-01-01")
    assert r["tax"] == pytest.approx(5_106.275)


def test_oleh_apartment_above_ceiling_12a_c():
    # 25,000,000 > 20,183,565 → 12א(ג): ללא הטבה. מס רגיל: 368,295×3.5% + 3,708,030×5% + 14,128,495×8% + 4,816,435×10%
    exp = 368_295 * .035 + 3_708_030 * .05 + 14_128_495 * .08 + 4_816_435 * .10
    r = run("purchase-tax-special", "--kind", "oleh-apartment", "--price", "25000000", "--date", "2026-06-01", "--entry-date", "2025-01-01")
    assert r["eligible"] is False and r["tax"] == pytest.approx(exp)


def test_gift_one_third_and_spouse_exempt():
    # 2,500,000 דירה יחידה: 368,295 × 3.5% + 152,960 × 5% = 12,890.325 + 7,648 = 20,538.325; שליש = 6,846.108333
    r = run("purchase-tax-special", "--kind", "gift", "--apt-type", "single", "--price", "2500000", "--date", "2026-06-01")
    assert r["tax"] == pytest.approx(20_538.325 / 3)
    # תקנה 21: דירת מגורים לבן זוג המתגורר עמו — פטור
    r2 = run("purchase-tax-special", "--kind", "gift", "--apt-type", "single", "--price", "2500000", "--date", "2026-06-01", "--spouse-cohabiting")
    assert r2["tax"] == 0
    # נכס שאינו דירה: 6% / 3 — בן זוג אינו פטור (תקנה 21 לדירה בלבד)
    r3 = run("purchase-tax-special", "--kind", "gift", "--apt-type", "non-residential", "--price", "1500000", "--date", "2026-06-01", "--spouse-cohabiting")
    assert r3["tax"] == pytest.approx(30_000)


def test_gift_without_apt_type_refuses_to_guess():
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "purchase-tax-special", "--kind", "gift", "--price", "1000000", "--date", "2026-06-01"],
                       capture_output=True, text=True)
    assert r.returncode != 0 and "apt-type" in (r.stderr + r.stdout)


def test_existing_purchase_tax_unchanged():
    r = run("purchase-tax", "--price", "2500000", "--type", "single", "--date", "2026-06-01")
    assert r["tax"] == pytest.approx(20_538.325)


def test_objection_timeline_regular():
    # שומה הומצאה 1.3.2026 → השגה עד 31.3.2026 (יום שלישי; יום ההמצאה לא נמנה, 10(א)).
    # השגה 20.3.2026 → 8 חודשים = 20.11.2026 (שישי); עם הארכה — 20.3.2027 (שבת) → 21.3.2027.
    # החלטה הומצאה 1.12.2026 → ערר עד 31.12.2026 (חמישי).
    r = run("re-objection", "--served", "2026-03-01", "--filed", "2026-03-20", "--decision-served", "2026-12-01")
    assert r["objection_deadline"] == "2026-03-31" and r["decision_due"] == "2026-11-20"
    assert r["decision_due_extended_max"] == "2027-03-21" and r["appeal_deadline"] == "2026-12-31"
    assert r["decision_after_due"] is True


def test_objection_docs_confirmation_extends_30_days():
    # אישור השלמת מסמכים 15.10.2026 → +30 יום = 14.11.2026 (שבת); 8 חודשים = 20.11.2026 → המאוחר: 20.11.2026
    r = run("re-objection", "--served", "2026-03-01", "--filed", "2026-03-20", "--docs-complete", "2026-10-15")
    assert r["docs_30d"] == "2026-11-14" and r["decision_due"] == "2026-11-20"
    # אישור 1.11.2026 → 1.12.2026 מאוחר מ-20.11 → 1.12.2026 (שלישי)
    r2 = run("re-objection", "--served", "2026-03-01", "--filed", "2026-03-20", "--docs-complete", "2026-11-01")
    assert r2["decision_due"] == "2026-12-01"


def test_objection_sec82_twelve_months():
    # 87(ה): הצהרה מפורטת התקבלה 10.2.2026 → 12 חודשים = 10.2.2027 (רביעי)
    r = run("re-objection", "--served", "2026-01-05", "--sec82", "--declaration", "2026-02-10")
    assert r["decision_due"] == "2027-02-10"
