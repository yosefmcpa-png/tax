"""
D06-F06 — מבקר מחשבונים: שוק ההון (רווח הון, ני"ע, ריבית, דיבידנד).
כל הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py: ordinance 88/91/92/121/121ב/125ב/125ג, securities_wht_regs 2),
ולא דרך calc.py. מדרגות 2026: 301,200 / 560,280 (121(א)); סף מס יסף 721,560 (121ב(א)).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _run(*args, check=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                       capture_output=True, text=True, timeout=30)
    if not check:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def sale(*args):
    return _run("securities-sale", *args)


def cg(*args):
    return _run("capital-gain", *args)


A = pytest.approx


def test_inflationary_amount_capped_by_gain():
    # 88 "סכום אינפלציוני" = חלק ריווח ההון השווה לעודף המתואם: מתואם 100,000×1.5=150,000 (עודף 50,000)
    # אך הריווח רק 5,000 → סכום אינפלציוני 5,000, ריאלי 0, מס 0 (91(ב)(1)), ניכוי במקור 0 (תקנה 2(א))
    r = sale("--proceeds", "105000", "--cost", "100000", "--index-ratio", "1.5")
    assert r["inflationary_amount"] == A(5000) and r["real_gain"] == 0
    assert r["tax"] == 0 and r["total_tax"] == 0 and r["statutory_withholding"] == 0


def test_negative_index_does_not_reduce_cost():
    # 88: הסכום האינפלציוני הוא רק עודף המתואם על המקורי; מדד יורד (0.95) → 0. ריאלי 50,000 → 25% = 12,500 (91(ב)(1))
    r = sale("--proceeds", "150000", "--cost", "100000", "--index-ratio", "0.95")
    assert r["inflationary_amount"] == 0 and r["real_gain"] == A(50000)
    assert r["tax"] == A(12500) and r["statutory_withholding"] == A(12500)


def test_zero_gain_all_zero():
    # 88: ריווח הון = תמורה − מחיר מקורי = 0 → אין מס ואין הפסד
    r = sale("--proceeds", "100000", "--cost", "100000", "--index-ratio", "1.2")
    assert r["gain_nominal"] == 0 and r["loss_nominal"] == 0 and r["total_tax"] == 0 and r["loss_carried_forward"] == 0


def test_loss_offset_order_current_before_carry_92():
    # 92(א)(1),(ב): ריאלי 40,000 (50,000 − אינפלציוני 10,000); שוטף 30,000 תחילה, מועבר 20,000 → ינוצלו 10,000; יישארו 10,000
    r = sale("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10",
             "--current-loss", "30000", "--carry-loss", "20000")
    assert r["offset_current_loss"] == A(30000) and r["offset_carry_loss"] == A(10000)
    assert r["taxable_real_gain"] == 0 and r["tax"] == 0 and r["loss_carried_forward"] == A(10000)


def test_loss_offsets_real_not_nominal_gain_92():
    # 92(א)(1): הפסד מקוזז כנגד הריווח הריאלי (40,000), לא הנומינלי (50,000) → הפסד 40,000 מאפס את החבות
    r = sale("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10", "--current-loss", "40000")
    assert r["taxable_real_gain"] == 0 and r["tax"] == 0
    # הפסד 25,000 → חייב 15,000 → 25% = 3,750 ; ניכוי במקור תקנה 2(א) נשאר על הריאלי המלא (40,000×25% = 10,000)
    r = sale("--proceeds", "150000", "--cost", "100000", "--index-ratio", "1.10", "--current-loss", "25000")
    assert r["taxable_real_gain"] == A(15000) and r["tax"] == A(3750) and r["statutory_withholding"] == A(10000)


def test_loss_sale_adds_to_carryforward_92b():
    # 88 "הפסד" 20,000 + הפסד מועבר קיים 5,000 → 25,000 לקיזוז בשנים הבאות (92(ב)); אין מס, אין ניכוי במקור
    r = sale("--proceeds", "80000", "--cost", "100000", "--index-ratio", "1.2", "--carry-loss", "5000")
    assert r["total_tax"] == 0 and r["loss_carried_forward"] == A(25000) and r["statutory_withholding"] == 0


def test_unlinked_bond_withholding_on_nominal_gain_reg2b():
    # 91(ב)(3)(א): כל הרווח ריאלי; 15% × 20,000 = 3,000. תקנה 2(ב): ניכוי 15% מרווח ההון (גם אם --index-ratio הוזן)
    r = sale("--proceeds", "120000", "--cost", "100000", "--unlinked-bond", "--index-ratio", "2.0")
    assert r["inflationary_amount"] == 0 and r["tax"] == A(3000) and r["statutory_withholding"] == A(3000)
    # בעל מניות מהותי באג"ח לא צמודה: 20% = 4,000 ; הניכוי במקור נשאר 15% = 3,000
    r = sale("--proceeds", "120000", "--cost", "100000", "--unlinked-bond", "--significant")
    assert r["tax"] == A(4000) and r["statutory_withholding"] == A(3000)


def test_surtax_threshold_boundary_121b():
    # 121ב(א): 3% רק על העולה על 721,560. רווח ריאלי = 721,560 בדיוק → אין מס יסף; מס 25% = 180,390
    r = sale("--proceeds", "821560", "--cost", "100000", "--year", "2026")
    assert r["surtax"]["total"] == 0 and r["tax"] == A(180390) and r["total_tax"] == A(180390)
    # שקל אחד מעל: 3% + 2% (121ב(א1), 2025+) = 0.05 ₪
    r = sale("--proceeds", "821561", "--cost", "100000", "--year", "2026")
    assert r["surtax"]["total"] == A(0.05)


def test_surtax_by_year_121b():
    # רווח ריאלי 1,000,000; מס 25% = 250,000. עודף על הסף = 278,440 (סף 721,560 לשנים 2024–2027)
    # 2026/2025: 3% (8,353.2) + 2% (5,568.8) = 13,922 → 263,922 ; 2024: 3% בלבד (תיקון 276 — מ-1.1.2025) → 258,353.2
    for y, tot in (("2026", 263922), ("2025", 263922), ("2024", 258353.2)):
        r = sale("--proceeds", "1100000", "--cost", "100000", "--year", y)
        assert r["tax"] == A(250000) and r["total_tax"] == A(tot), y
    # 2023: סף 698,280 (121ב(א)); עודף 301,720 × 3% = 9,051.6 ; ללא 2% → 259,051.6
    r = sale("--proceeds", "1100000", "--cost", "100000", "--year", "2023")
    assert r["total_tax"] == A(259051.6)


def test_surtax_on_other_income_only_3pct_121b():
    # 121ב(א): הכנסה חייבת כוללת 700,000 (אחרת) + 100,000 = 800,000 → עודף 78,440 × 3% = 2,353.2 ;
    # 121ב(א1): הכנסה הונית 100,000 < הסף → אין 2%. מס 25% = 25,000
    r = sale("--proceeds", "200000", "--cost", "100000", "--other-income", "700000", "--year", "2026")
    assert r["surtax"]["general"] == A(2353.2) and r["surtax"]["capital_extra"] == 0
    assert r["total_tax"] == A(27353.2)


def test_linear_division_across_2012_91b1():
    # 91(ב1)(1)(ב)/88: רכישה 1.1.2011 (אחרי המועד הקובע), מכירה 1.1.2013; ימי החזקה 731, מהם עד 31.12.2011: 365
    # ריאלי 73,100 → עד מועד השינוי 36,500 × 20% = 7,300 ; יתרה 36,600 × 25% = 9,150 ; סה"כ 16,450
    r = sale("--proceeds", "173100", "--cost", "100000",
             "--purchase-date", "2011-01-01", "--sale-date", "2013-01-01", "--not-listed-pre2012", "--year", "2026")
    assert r["linear"] is True and r["linear_days"]["days_total"] == 731 and r["linear_days"]["days_2003_2011"] == 365
    assert r["tax"] == A(16450)


def test_linear_whole_period_before_2012_is_20pct():
    # 91(ב1)(1)(א)(2): מכירה לפני 1.1.2012 של נכס שנרכש אחרי 2003 — כל הרווח "עד 20%": 100,000 → 20,000
    r = sale("--proceeds", "200000", "--cost", "100000", "--purchase-date", "2005-01-01", "--sale-date", "2011-06-01",
             "--not-listed-pre2012", "--year", "2026")
    assert r["linear"] is True and r["tax"] == A(20000)


def test_purchase_on_change_date_no_linear_91b1():
    # 91(ב1)(1): חל רק על נכס שיום רכישתו לפני מועד השינוי (1.1.2012) — רכישה ב-1.1.2012 → 25% מלא
    r = sale("--proceeds", "200000", "--cost", "100000", "--purchase-date", "2012-01-01", "--sale-date", "2020-01-01")
    assert r["linear"] is False and r["tax"] == A(25000)
    # רכישה יום לפני (31.12.2011) → חלוקה לינארית
    r = sale("--proceeds", "200000", "--cost", "100000", "--purchase-date", "2011-12-31", "--sale-date", "2020-01-01",
             "--not-listed-pre2012")
    assert r["linear"] is True


def test_listed_pre2012_and_exempt_fund_no_linear_91b1_1b():
    # 91(ב1)(1ב): ני"ע רשום שנרשם לפני 2012 / קרן נאמנות פטורה — אין חלוקה: 25% על כל 100,000
    for flag in ("--listed-pre2012", "--exempt-fund"):
        r = sale("--proceeds", "200000", "--cost", "100000", "--purchase-date", "2005-01-01",
                 "--sale-date", "2020-01-01", flag)
        assert r["linear"] is False and r["tax"] == A(25000), flag


def test_linear_with_pre_2003_period_121_rates():
    # 88/91(ב1)(1)(א): רכישה 1.1.2002, מכירה 1.1.2012 → 3,652 ימים: עד 31.12.2002 = 365; 1.1.2003–31.12.2011 = 3,287
    # ריאלי 365,200 → 36,500 לפי 121(א) הלא-יגיעה (31%) = 11,315 ; 328,700 × 20% = 65,740 ; סה"כ 77,055
    r = sale("--proceeds", "465200", "--cost", "100000", "--purchase-date", "2002-01-01", "--sale-date", "2012-01-01",
             "--not-listed-pre2012", "--year", "2026")
    assert r["linear_days"]["days_pre2003"] == 365 and r["linear_days"]["days_2003_2011"] == 3287
    assert r["tax"] == A(77055)


def test_sale_before_purchase_rejected():
    # תאריך מכירה מוקדם מרכישה — קלט לא חוקי, אסור לחשב
    r = _run("securities-sale", "--proceeds", "1", "--cost", "1", "--purchase-date", "2020-02-01",
             "--sale-date", "2020-01-01", check=False)
    assert r.returncode != 0


def test_missing_ratio_and_listing_facts_are_flagged():
    # עובדות חסרות נשאלות ולא מנוחשות: יחס מדד חסר; רכישה לפני 2012 בלי מידע על רישום (91(ב1)(1ב))
    r = sale("--proceeds", "150000", "--cost", "100000", "--purchase-date", "2005-01-01", "--sale-date", "2020-01-01")
    assert len(r["missing_facts"]) >= 2


def test_capital_gain_loss_input_no_tax_92():
    # 91(ב): הפסד אינו חייב; 92 — הפסד 30,000 לקיזוז
    r = cg("--gain", "-30000")
    assert r["total"] == 0 and r["loss"] == A(30000)


def test_capital_gain_age60_brackets_capped_91b1():
    # 91(ב)(1) + 121(ב)(1): בן 60+ — כשלב הגבוה, "בשיעור שלא יעלה על 25%". רווח 100,000 מהשקל הראשון:
    # 84,120×10% = 8,412 ; 15,880×14% = 2,223.2 → 10,635.2
    r = cg("--gain", "100000", "--age60", "--year", "2026")
    assert r["tax"] == A(10635.2)
    # רווח 400,000: 8,412 + 36,600×14% (5,124) + 107,280×20% (21,456) + 73,200×min(31%,25%) (18,300) + 98,800×25% (24,700) = 77,992
    r = cg("--gain", "400000", "--age60", "--year", "2026")
    assert r["tax"] == A(77992)


def test_capital_gain_unlinked_bond_age60_stays_15pct():
    # 91(ב)(3)(א): שיעור קבוע 15% (אין מדרגות) גם לבן 60+ → 15% × 100,000
    r = cg("--gain", "100000", "--unlinked-bond", "--age60", "--year", "2026")
    assert r["tax"] == A(15000)


def test_passive_income_rate_constants_vs_statute():
    # 125ב(1),(2): דיבידנד 25%/30% ; 125ג(ב),(ג)(1): ריבית 25% / 15% לא צמוד ; 91(ב)(1)-(3): 25/30/15/20
    d = json.loads((SCRIPTS / "tax_data.json").read_text(encoding="utf-8"))["income_tax"]["passive_income_rates"]
    assert (d["dividend_regular"], d["dividend_significant_shareholder"]) == (0.25, 0.30)
    assert (d["interest_regular"], d["interest_unlinked_deposits"]) == (0.25, 0.15)
    assert (d["capital_gain_real_regular"], d["capital_gain_real_significant_shareholder"]) == (0.25, 0.30)
    assert (d["capital_gain_unlinked_bond_regular"], d["capital_gain_unlinked_bond_significant_shareholder"]) == (0.15, 0.20)
    assert d["inflationary_amount_91c"] == 0.10 and d["significant_shareholder_threshold"] == 0.10  # 91(ג); 88 "בעל מניות מהותי"
    assert d["significant_shareholder_lookback_months"] == 12                                          # 91(ב)(2), 125ב(2)


def test_dividend_significant_30pct_plus_surtax_125b2():
    # 125ב(2) 30% + 121ב: רווח 1,000,000 → חברה 23% (230,000) → דיבידנד 770,000 × 30% = 231,000 ;
    # עודף על 721,560 = 48,440 × (3% + 2%) = 2,422
    r = _run("salary-vs-dividend", "--profit", "1000000")["dividend"]
    assert r["gross"] == A(770000) and r["div_tax"] == A(231000) and r["surtax"]["total"] == A(2422)
