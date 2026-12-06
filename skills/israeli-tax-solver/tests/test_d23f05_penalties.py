"""
D23-F05 — calc.py penalties (159א(א),(ב),(ג); 160(א); 187(א)(1),(ג)(1); 188; 190(א)(1); 191; 195ב).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance), לא דרך calc.py. רוב הבדיקות עם --index-ratio מפורש כדי שהחישוב
יהיה בר-אימות ידני; בדיקה אחת ובדיקת ירידת מדד נשענות על cpi_series.json (מדדים מצוטטים בהערות).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "penalties", *args],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# ── 159א(א) + 187(א)(1): הפרשי הצמדה וריבית על מס שלא שולם ────────────────────────────────
def test_unpaid_tax_full_year():
    # 100,000; 31.12.2024→31.12.2025 = 365 יום; עליית מדד 3%: הצמדה 3,000; מוצמד 103,000; ריבית 4% × 103,000 = 4,120; סה"כ 7,120
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "100000", "--tax-year", "2024",
            "--paid-date", "2025-12-31", "--index-ratio", "1.03")
    lk = r["linkage"]
    assert lk["days"] == 365
    assert lk["linkage"] == pytest.approx(3000.0)
    assert lk["interest"] == pytest.approx(4120.0)
    assert r["total_addition"] == pytest.approx(7120.0)
    assert r["grand_total"] == pytest.approx(107120.0)
    assert r["rule"] == "187(א)(1)"


def test_unpaid_tax_partial_year_181_days():
    # 31.12.2024→30.6.2025: ינואר 31+פברואר 28+מרץ 31+אפריל 30+מאי 31+יוני 30 = 181. 50,000; מדד +2%: הצמדה 1,000; מוצמד 51,000;
    # ריבית 51,000 × 4% × 181/365 = 2,040 × 181/365 = 1,011.62; סה"כ 2,011.62
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "50000", "--tax-year", "2024",
            "--paid-date", "2025-06-30", "--index-ratio", "1.02")
    assert r["linkage"]["days"] == 181
    assert r["linkage"]["interest"] == pytest.approx(1011.62, abs=0.01)
    assert r["total_addition"] == pytest.approx(2011.62, abs=0.01)


def test_unpaid_tax_from_cpi_series():
    # מדד ידוע 31.12.2024 (יום ≥15 → נובמבר 2024) = 101.2075; ידוע 30.6.2026 → מאי 2026 = 104.801 → מקדם 104.801/101.2075 = 1.035506
    # הצמדה 100,000 × 0.035506 = 3,550.63; מוצמד 103,550.63; 546 ימים (365 + 181): ריבית 103,550.63 × 0.04 × 546/365 = 6,196.02
    r = run("--mode", "interest", "--kind", "unpaid-tax", "--amount", "100000", "--tax-year", "2024", "--paid-date", "2026-06-30")
    lk = r["linkage"]
    assert (lk["index_from"], lk["index_to"]) == ("2024-11", "2026-05")
    assert lk["days"] == 546
    assert lk["linkage"] == pytest.approx(3550.63, abs=0.01)
    assert lk["interest"] == pytest.approx(6196.02, abs=0.01)


def test_index_decline_floors_linkage_at_zero_with_warning():
    # ידוע 20.10.2026 → ספטמבר 2026 = 105.301; ידוע 20.11.2026 → אוקטובר 2026 = 105.201 (ירידה). הצמדה 0; ריבית 100,000 × 4% × 31/365 = 339.73
    r = run("--mode", "interest", "--kind", "generic", "--amount", "100000", "--from-date", "2026-10-20", "--to-date", "2026-11-20")
    assert r["linkage"]["linkage"] == 0.0
    assert r["linkage"]["interest"] == pytest.approx(339.73, abs=0.01)
    assert any("המדד ירד" in w for w in r["warnings"])


def test_missing_facts_not_guessed():
    r = run("--mode", "interest", "--kind", "unpaid-tax")
    assert r["rows"] == []
    assert any("סכום הבסיס" in m for m in r["missing_facts"])
    assert any("שנת המס" in m for m in r["missing_facts"])
    assert any("יום התשלום" in m for m in r["missing_facts"])


# ── 190(א)(1): קנס פיגור במקדמה — 'יותר משבעה ימים' ────────────────────────────────────
@pytest.mark.parametrize("paid,expect_fine", [("2025-03-21", False), ("2025-03-22", False), ("2025-03-23", True)])
def test_advance_late_seven_day_threshold(paid, expect_fine):
    # מועד 15.3.2025: 6 ימים (21.3) ו-7 ימים (22.3) — אין קנס; 8 ימים (23.3) — יש.
    # 20,000; מדד +1%: הצמדה 200; מוצמד 20,200; ריבית 20,200 × 4% × 8/365 = 17.71; קנס 217.71
    r = run("--mode", "interest", "--kind", "advance-late", "--amount", "20000", "--tax-year", "2025",
            "--due-date", "2025-03-15", "--paid-date", paid, "--index-ratio", "1.01")
    if expect_fine:
        assert r["days_late"] == 8
        assert r["fine_190"] == pytest.approx(217.71, abs=0.01)
    else:
        assert r["fine_190"] == 0.0
        assert "linkage" not in r


def test_advance_late_penalty_period_capped_at_year_end_and_fine_on_fine():
    # מקדמה שמועדה 15.9.2025 שולמה 1.2.2026: הקנס מסתיים בתום שנת המס 31.12.2025 (190(א)(1)(א) 'לפי המוקדם').
    # 15.9→31.12 = 15+31+30+31 = 107 ימים; 10,000 ללא עליית מדד: 10,000 × 4% × 107/365 = 117.26
    # (ב) על הקנס מ-31.12.2025 עד 31.12.2026 (365 יום), מקדם 1.02: 117.26 × 0.02 = 2.35 הצמדה; מוצמד 119.61; ריבית 4.78; סה"כ 7.13
    r = run("--mode", "interest", "--kind", "advance-late", "--amount", "10000", "--tax-year", "2025", "--due-date", "2025-09-15",
            "--paid-date", "2026-02-01", "--index-ratio", "1.0", "--fine-paid-date", "2026-12-31")
    assert r["penalty_period_end"] == "2025-12-31"
    assert r["linkage"]["days"] == 107
    assert r["fine_190"] == pytest.approx(117.26, abs=0.01)
    r2 = run("--mode", "interest", "--kind", "advance-late", "--amount", "10000", "--tax-year", "2025", "--due-date", "2025-09-15",
             "--paid-date", "2026-02-01", "--index-ratio", "1.02", "--fine-paid-date", "2026-12-31")
    # באותו מקדם 1.02 גם לתקופה הראשונה: קנס = 10,000×0.02 + 10,200×4%×107/365 = 200 + 119.61 = 319.61; על הקנס: 319.61 × 0.02 + 326.00 × 0.04 = 6.39 + 13.04 = 19.43
    assert r2["fine_190"] == pytest.approx(319.61, abs=0.01)
    assert r2["fine_on_fine"] == pytest.approx(19.43, abs=0.01)


# ── 187(ג)(1): ניכויים — מהיום ה-14 בחודש שקדם למועד ההעברה ─────────────────────────────
def test_withholding_start_14th_of_prior_month():
    # מועד העברה 15.3.2025 → תחילה 14.2.2025; העברה בפועל 15.5.2025: 14.2→14.5 = 28+31+30 = 89, +1 = 90 ימים; 8,000 × 4% × 90/365 = 78.90
    r = run("--mode", "interest", "--kind", "withholding", "--amount", "8000", "--due-date", "2025-03-15", "--paid-date", "2025-05-15",
            "--index-ratio", "1.0")
    assert r["linkage"]["from"] == "2025-02-14"
    assert r["linkage"]["days"] == 90
    assert r["linkage"]["interest"] == pytest.approx(78.90, abs=0.01)
    assert any("187(ג)(2)" in m for m in r["missing_facts"])      # הקלת מנכה — נשאל, לא מנוחש


def test_withholding_january_rolls_to_previous_december():
    r = run("--mode", "interest", "--kind", "withholding", "--amount", "1000", "--due-date", "2025-01-15", "--paid-date", "2025-02-14",
            "--index-ratio", "1.0")
    assert r["linkage"]["from"] == "2024-12-14"


# ── 159א(ב) + 160(א): מועדי החזר ─────────────────────────────────────────────────────
def test_refund_deadline_90_days_vs_31_july():
    # דוח לשנת 2024 הוגש 10.5.2025: +90 יום = 8.8.2025 (מאי נותרו 21, יוני 30 → 51, יולי 31 → 82, +8); 31.7.2025 — המאוחר 8.8.2025
    r = run("--mode", "interest", "--kind", "refund", "--tax-year", "2024", "--report-date", "2025-05-10")
    assert r["refund_due_159a_b"] == "2025-08-08"
    assert r["refund_hold_until_159a_b1"] == "2025-08-08"
    # דוח שהוגש 1.2.2025: +90 = 2.5.2025; 31.7.2025 מאוחר ממנו
    r = run("--mode", "interest", "--kind", "refund", "--tax-year", "2024", "--report-date", "2025-02-01")
    assert r["refund_due_159a_b"] == "2025-07-31"


def test_refund_interest_from_later_of_year_end_and_payment():
    # שולם 1.3.2025 למס שנת 2024 → ההפרשים מ-1.3.2025 (המאוחר מתום 2024); החזר 1.3.2026 = 365 יום; 10,000 ללא מדד: 400
    r = run("--mode", "interest", "--kind", "refund", "--amount", "10000", "--tax-year", "2024", "--payment-date", "2025-03-01",
            "--refund-date", "2026-03-01", "--index-ratio", "1.0")
    assert r["linkage"]["from"] == "2025-03-01"
    assert r["linkage"]["interest"] == pytest.approx(400.0)
    # שולם בתוך שנת המס (ניכוי) 15.6.2024 → מתום השנה 31.12.2024 עד 31.12.2025 = 365 → 400
    r = run("--mode", "interest", "--kind", "refund", "--amount", "10000", "--tax-year", "2024", "--payment-date", "2024-06-15",
            "--refund-date", "2025-12-31", "--index-ratio", "1.0")
    assert r["linkage"]["from"] == "2024-12-31"
    assert r["linkage"]["interest"] == pytest.approx(400.0)


def test_refund_160a_later_of_year_from_assessment_and_two_years_from_year_end():
    # שומה 20.10.2025 (שנת מס 2024, שולם 2024): שנה = 20.10.2026; שנתיים מתום 2024 = 31.12.2026 — המאוחר 31.12.2026
    r = run("--mode", "interest", "--kind", "refund", "--tax-year", "2024", "--assessment-date", "2025-10-20")
    assert r["refund_due_160a"] == "2026-12-31"
    # שומה 10.3.2027: שנה = 10.3.2028 מאוחר מ-31.12.2026
    r = run("--mode", "interest", "--kind", "refund", "--tax-year", "2024", "--assessment-date", "2027-03-10")
    assert r["refund_due_160a"] == "2028-03-10"


def test_refund_160a_six_year_report_condition():
    # שנת מס 2024: תום 6 שנים = 31.12.2030. דוח שהוגש 10.1.2031 — אחרי המועד
    r = run("--mode", "interest", "--kind", "refund", "--tax-year", "2024", "--report-date", "2031-01-10")
    assert any("6 שנים" in w for w in r["warnings"])
    r = run("--mode", "interest", "--kind", "refund", "--tax-year", "2024", "--report-date", "2030-12-31")
    assert not any("6 שנים" in w for w in r["warnings"])


# ── 188 / 195ב: חודשים מלאים × סכום חודשי ──────────────────────────────────────────────
def test_online_sanction_195b_2026_amount_600():
    # מועד 30.4.2026, הגשה 15.8.2026: 30.5, 30.6, 30.7 עברו; 30.8 לא → 3 חודשים מלאים × 600 (195ב(א), הערת עורך 2026) = 1,800
    r = run("--mode", "late-filing", "--kind", "195b-online", "--due-date", "2026-04-30", "--filed-date", "2026-08-15", "--year", "2026")
    assert r["months"] == 3
    assert r["monthly_amount"] == 600
    assert r["total"] == 1800


def test_sanction_195b_amounts_by_year_and_exchanger():
    # 4 חודשים × 560 (2024) = 2,240; חלפן 195ב(ב): 2 חודשים × 5,870 (2025) = 11,740
    r = run("--mode", "late-filing", "--kind", "195b-online", "--months", "4", "--year", "2024")
    assert r["total"] == 2240
    r = run("--mode", "late-filing", "--kind", "195b-exchanger", "--months", "2", "--year", "2025")
    assert r["total"] == 11740


def test_sanction_2027_not_in_statute_asks_instead_of_guessing():
    r = run("--mode", "late-filing", "--kind", "195b-online", "--months", "2", "--year", "2027")
    assert "total" not in r
    assert any("2027" in m for m in r["missing_facts"])


def test_full_month_convention_month_end_clamp():
    # 31.1 + חודש = 28.2.2026 (היום האחרון בחודש הקצר): הגשה 28.2 = חודש מלא אחד; 27.2 — אפס
    r = run("--mode", "late-filing", "--kind", "195b-online", "--due-date", "2026-01-31", "--filed-date", "2026-02-28", "--year", "2026")
    assert r["months"] == 1 and r["total"] == 600
    r = run("--mode", "late-filing", "--kind", "195b-online", "--due-date", "2026-01-31", "--filed-date", "2026-02-27", "--year", "2026")
    assert r["months"] == 0 and r["total"] == 0


def test_188a_coordinated_amount_supplied_vs_nominal_2016():
    # 30.4.2025→29.10.2025: 30.9 עבר (5 חודשים), 30.10 לא → 5 חודשים. סכום מתואם שסופק 620 → 3,100
    r = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-10-29", "--monthly-amount", "620")
    assert r["months"] == 5 and r["total"] == 3100
    assert "amount_is_nominal_2016" not in r
    # בלי סכום מתואם: מהנקוב 500 × 5 = 2,500 — עם אזהרה ושאלה (הסכום המתואם אינו בנוסח)
    r = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2025-04-30", "--filed-date", "2025-10-29")
    assert r["total"] == 2500 and r["amount_is_nominal_2016"] is True
    assert any("188(ח)" in w for w in r["warnings"])
    assert any("המתואם" in m for m in r["missing_facts"])


def test_188_other_subsections_nominal_amounts():
    # 188(ד): 200 × 3 = 600; 188(ז) סיפא: 400 × 2 = 800; 188(א1): 500 × 4 = 2,000 (נקוב 2016)
    assert run("--mode", "late-filing", "--kind", "188d", "--months", "3")["total"] == 600
    assert run("--mode", "late-filing", "--kind", "188g-late", "--months", "2")["total"] == 800
    assert run("--mode", "late-filing", "--kind", "188a1", "--months", "4")["total"] == 2000


def test_filed_on_time_no_fine():
    r = run("--mode", "late-filing", "--kind", "188a", "--due-date", "2026-04-30", "--filed-date", "2026-04-30")
    assert r["months"] == 0 and r["total"] == 0


# ── 191: קנס גירעון ───────────────────────────────────────────────────────────────────
def test_deficit_fine_b_15pct_over_50pct():
    # גירעון 60,000 על מס 100,000 (60% > 50%): 15% = 9,000
    r = run("--mode", "deficit-fine", "--deficit", "60000", "--tax-due", "100000", "--no-proved-no-negligence", "--no-intentional", "--no-indicted")
    assert r["fine"] == pytest.approx(9000.0) and r["basis"] == "191(ב)"


def test_deficit_fine_exactly_50pct_is_not_over():
    # 50,000/100,000 = 50% בדיוק — 'העולה על 50%' — אין קנס
    r = run("--mode", "deficit-fine", "--deficit", "50000", "--tax-due", "100000", "--no-indicted")
    assert r["fine"] == 0.0 and r["over_50pct"] is False


def test_deficit_fine_no_negligence_proved_means_no_b_fine():
    r = run("--mode", "deficit-fine", "--deficit", "60000", "--tax-due", "100000", "--proved-no-negligence", "--no-intentional", "--no-indicted")
    assert r["fine"] == 0.0


def test_deficit_fine_intentional_double():
    # 191(ג): כפל 15% = 30% × 60,000 = 18,000 (עם אזהרת אי-בהירות: 30% או 45%)
    r = run("--mode", "deficit-fine", "--deficit", "60000", "--tax-due", "100000", "--no-proved-no-negligence", "--intentional", "--no-indicted")
    assert r["fine"] == pytest.approx(18000.0) and r["basis"] == "191(ג)"
    assert any("45%" in w for w in r["warnings"])


def test_deficit_fine_g1_threshold_and_exclusivity():
    # גירעון 600,000 על מס 1,000,000 (60%): (ג1) 30% = 180,000 אם הוטל; (ב) 15% = 90,000 (191(ג2): אין כפל)
    base = ["--mode", "deficit-fine", "--deficit", "600000", "--tax-due", "1000000", "--no-proved-no-negligence", "--no-intentional",
            "--g1-grounds", "--no-indicted"]
    r = run(*base, "--g1-imposed")
    assert r["fine"] == pytest.approx(180000.0) and r["basis"] == "191(ג1)"
    r = run(*base)
    assert r["fine"] == pytest.approx(90000.0) and r["candidates"]["g1"] == pytest.approx(180000.0)
    # גירעון בדיוק 500,000 (אינו 'עולה על'): (ג1) לא חל גם אם יש עילה; נשאר (ב) 15% × 500,000 = 75,000
    r = run("--mode", "deficit-fine", "--deficit", "500000", "--tax-due", "800000", "--no-proved-no-negligence", "--no-intentional",
            "--g1-grounds", "--g1-imposed", "--no-indicted")
    assert "g1" not in r["candidates"] and r["fine"] == pytest.approx(75000.0)


def test_deficit_fine_indicted_no_fine():
    r = run("--mode", "deficit-fine", "--deficit", "60000", "--tax-due", "100000", "--indicted")
    assert r["fine"] == 0.0 and r["basis"] == "191(ג3)"


def test_deficit_fine_interest_191e():
    # קנס 9,000; שנת מס 2023, תשלום 31.12.2024: 366 יום (2024 מעוברת); מדד +5%: הצמדה 450; מוצמד 9,450; ריבית 9,450 × 4% × 366/365 = 379.04; סה"כ 829.04
    r = run("--mode", "deficit-fine", "--deficit", "60000", "--tax-due", "100000", "--no-proved-no-negligence", "--no-intentional",
            "--no-indicted", "--tax-year", "2023", "--fine-paid-date", "2024-12-31", "--index-ratio", "1.05")
    assert r["interest_on_fine"] == pytest.approx(829.04, abs=0.01)


def test_deficit_fine_asks_missing_facts():
    r = run("--mode", "deficit-fine", "--deficit", "60000", "--tax-due", "100000")
    assert any("התרשל" in m for m in r["missing_facts"])
    assert any("במזיד" in m for m in r["missing_facts"])
    assert any("כתב אישום" in m for m in r["missing_facts"])
