"""
D07-F06 — מבקר מחשבונים: נכסים דיגיטליים וקריפטו (`calc.py crypto-gain`).
כל הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py: ordinance 88, 91, 92, 121ב) ומסדרת המדד
`cpi_series.json` (קריאת ערכים בלבד) — לא דרך calc.py.

נתוני בסיס (לפי הנוסח):
  88  "ריווח הון" = תמורה − יתרת מחיר מקורי ; "סכום אינפלציוני" = חלק הריווח השווה לעודף יתרת המחיר המקורי המתואם
      (מחיר × מדד מכירה / מדד רכישה) על המחיר המקורי ; "ריווח הון ריאלי" = ריווח − אינפלציוני.
  88  "מועד השינוי" 1.1.2012 ; "מועד קובע" 1.1.2003 ; "רווח הון ריאלי לאחר המועד הקובע ועד למועד השינוי" =
      ריאלי × (תקופה מהרכישה עד היום שקדם למועד השינוי) ÷ (תקופה מהרכישה עד המכירה).
  91(ב)(1) עד 25% ; 91(ב1)(1)(א)(2),(ב) עד 20% לחלק עד מועד השינוי ; 91(ד)(1) דוח+מקדמה תוך 30 יום.
  92(א)(1) קיזוז הפסד הון נגד ריווח הון ריאלי ; 92(ב) העברה לשנים הבאות.
  121ב(א) 3% מעל 721,560 ₪ (2024–2027 ; 698,280 ב-2023) ; 121ב(א1) 2% נוספים על הכנסה הונית מעל הסף (מ-2025);
  121ב(ה) "הכנסה חייבת" למעט סכום אינפלציוני.
  מדד ידוע: יום >= 15 → מדד החודש הקודם ; יום < 15 → מדד חודשיים אחורה.
  מדדים בשימוש: 2025-01 101.5009 | 2025-02 101.5009 | 2025-04 103.1009 | 2025-05 102.8009 |
                2025-10 104.1009 | 2025-11 103.6009 | 2026-02 103.5009
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"

THRESH = 721_560  # 121ב(א) 2024–2027


def _raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                          capture_output=True, text=True, timeout=30)


def crypto(*args):
    r = _raw("crypto-gain", *args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def crypto_md(*args):
    r = _raw("crypto-gain", *args)
    assert r.returncode == 0, r.stderr + r.stdout
    return r.stdout


def crypto_fails(*args):
    r = _raw("crypto-gain", *args)
    assert r.returncode != 0, r.stdout
    assert "Traceback" not in r.stderr, r.stderr   # שגיאת קלט — הודעה, לא קריסה
    return r.stderr + r.stdout


A = pytest.approx


# ───────────────────────── 88 — חישוב רווח ריאלי / סכום אינפלציוני ─────────────────────────
def test_zero_gain_no_tax():
    # 88: ריווח הון = תמורה − מחיר = 0 → אין מס ואין הפסד
    r = crypto("--lot", "50000:50000:2024-01-10:2026-06-10")
    assert r["net_real_gain"] == 0 and r["tax"] == 0 and r["total"] == 0 and r["losses_current"] == 0


def test_zero_cost_airdrop_whole_proceeds_is_real_gain():
    # 88 "מחיר מקורי" (6): נכס שהגיע בדרך אחרת — מה שהוציא (0) ; אינפלציוני = 0×יחס = 0 → ריאלי = 100,000 ; 91(ב)(1) 25% = 25,000
    r = crypto("--lot", "0:100000:2024-01-10:2026-06-10")
    assert r["lots"][0]["inflationary"] == 0
    assert r["net_real_gain"] == 100_000 and r["tax"] == 25_000


def test_total_loss_zero_proceeds_creates_carryable_loss():
    # 88 "הפסד הון"; 92(א)(1): אין רווח לקזז → 10,000 נשארים להעברה (92(ב), בכפוף לדוח)
    r = crypto("--lot", "10000:0:2024-01-10:2026-06-10")
    assert r["losses_current"] == 10_000 and r["tax"] == 0 and r["loss_remaining"] == 10_000


def test_inflationary_amount_exact_cpi_formula():
    # 88: רכישה 20.3.2025 → מדד 2025-02 = 101.5009 ; מכירה 20.3.2026 → 2026-02 = 103.5009
    # אינפלציוני = 200,000 × (103.5009−101.5009)/101.5009 ; ריווח 60,000 ; ריאלי = 60,000 − אינפלציוני ; מס 25%
    infl = 200_000 * (103.5009 - 101.5009) / 101.5009
    r = crypto("--lot", "200000:260000:2025-03-20:2026-03-20")
    assert r["lots"][0]["inflationary"] == A(infl, abs=0.5)
    assert r["net_real_gain"] == A(60_000 - infl, abs=0.5)
    assert r["tax"] == A(0.25 * (60_000 - infl), abs=0.5)


def test_cpi_known_index_day_14_vs_16_of_month():
    # 88 "מדד": המדד שפורסם לאחרונה לפני היום. רכישה 14.6.2025 → 2025-04 (103.1009) ; 16.6.2025 → 2025-05 (102.8009)
    # מכירה 20.3.2026 → 103.5009 ; עלות 1,000,000 ; תמורה 1,100,000
    i14 = 1_000_000 * (103.5009 - 103.1009) / 103.1009
    i16 = 1_000_000 * (103.5009 - 102.8009) / 102.8009
    r14 = crypto("--lot", "1000000:1100000:2025-06-14:2026-03-20")
    r16 = crypto("--lot", "1000000:1100000:2025-06-16:2026-03-20")
    assert r14["lots"][0]["inflationary"] == A(i14, abs=0.5)
    assert r16["lots"][0]["inflationary"] == A(i16, abs=0.5)
    assert r14["net_real_gain"] > r16["net_real_gain"]


def test_inflationary_capped_by_gain_and_remainder_is_real():
    # 88 "סכום אינפלציוני" = *חלק הריווח* — לא יותר מהריווח. עלות 100,000 → אינפלציוני מלא 100,000×2/101.5009
    # תמורה 103,000 → ריווח 3,000 > אינפלציוני (~1,970.4) → ריאלי = 3,000 − אינפלציוני
    infl = 100_000 * (103.5009 - 101.5009) / 101.5009
    r = crypto("--lot", "100000:103000:2025-03-20:2026-03-20")
    assert r["net_real_gain"] == A(3_000 - infl, abs=0.5) and r["tax"] == A(0.25 * (3_000 - infl), abs=0.5)


def test_deflation_gives_no_negative_inflationary_amount():
    # 88: "הסכום שבו עולה" יתרת המחיר המתואם על המקורי — במדד יורד אין סכום אינפלציוני (לא שלילי).
    # רכישה 20.11.2025 → 2025-10 = 104.1009 ; מכירה 20.12.2025 → 2025-11 = 103.6009 (ירידה) ; ריווח 10,000 כולו ריאלי
    r = crypto("--lot", "100000:110000:2025-11-20:2025-12-20", "--year", "2025")
    assert r["lots"][0]["inflationary"] == 0
    assert r["net_real_gain"] == 10_000 and r["tax"] == 2_500


def test_same_day_buy_and_sell_no_division_by_zero():
    # 88: מכירה ביום הרכישה — תקופה 0 ; נכס שנרכש אחרי מועד השינוי → הכל 25% ; ללא קריסה
    r = crypto("--lot", "0:1000:2026-03-20:2026-03-20")
    assert r["net_real_gain"] == 1_000 and r["real_pre_2012"] == 0 and r["tax"] == 250


# ───────────────────────── 91(ב1) — חלוקה לפי ימי החזקה סביב 1.1.2012 ─────────────────────────
def test_pre_2012_linear_split_by_holding_days_zero_cost():
    # 91(ב1)(1)(ב) + 88: רכישה 1.6.2005 (אחרי המועד הקובע) ; מכירה 1.6.2026 ; עלות 0 → אין אינפלציוני ; ריאלי 1,000,000
    # ימי החזקה עד 31.12.2011 = (2012-01-01 − 2005-06-01) ; סה"כ = (2026-06-01 − 2005-06-01)
    pre = (date(2012, 1, 1) - date(2005, 6, 1)).days
    tot = (date(2026, 6, 1) - date(2005, 6, 1)).days
    B = 1_000_000 * pre / tot
    r = crypto("--lot", "0:1000000:2005-06-01:2026-06-01")
    assert r["real_pre_2012"] == A(B, abs=1) and r["real_post_2012"] == A(1_000_000 - B, abs=1)
    assert r["tax"] == A(0.20 * B + 0.25 * (1_000_000 - B), abs=1)


def test_purchase_on_change_date_is_all_25pct():
    # 88 "מועד השינוי" 1.1.2012 — נכס שיום רכישתו אינו "לפני מועד השינוי" (91(ב1)(1) רישא) → הכל 25%
    r = crypto("--lot", "0:1000000:2012-01-01:2026-06-01")
    assert r["real_pre_2012"] == 0 and r["tax"] == 250_000


def test_purchase_day_before_change_date_only_one_day_pre_2012():
    # רכישה 31.12.2011 (יום אחד לפני מועד השינוי) ; מכירה 10.12.2026 (שנת 2012 אינה נתמכת במחשבון)
    # ספירה: מיום הרכישה עד 31.12.2011 = יום אחד ; חלק יחסי 1/סה"כ ימים (88 — כללי עיגול תקופות בידי שר האוצר; לאמת)
    tot = (date(2026, 12, 10) - date(2011, 12, 31)).days
    B = 1_000_000 * 1 / tot
    r = crypto("--lot", "0:1000000:2011-12-31:2026-12-10")
    assert r["real_pre_2012"] == A(B, abs=1)
    assert r["tax"] == A(0.20 * B + 0.25 * (1_000_000 - B), abs=1)


def test_determining_date_boundary_2003_01_01_accepted_and_before_rejected():
    # 88 "מועד קובע" 1.1.2003: נכס שנרכש *בו* אינו "לפני" → 91(ב1)(1)(ב) (עד 20%+25%) ; מחושב.
    pre = (date(2012, 1, 1) - date(2003, 1, 1)).days
    tot = (date(2026, 1, 1) - date(2003, 1, 1)).days
    B = 1_000_000 * pre / tot
    r = crypto("--lot", "0:1000000:2003-01-01:2026-01-01")
    assert r["real_pre_2012"] == A(B, abs=1)
    # 31.12.2002 — לפני המועד הקובע: 91(ב1)(1)(א) (שלוש תקופות, סולם 121) — המחשבון מסרב במפורש במקום לנחש
    out = crypto_fails("--lot", "0:1000000:2002-12-31:2026-01-01")
    assert "2003" in out and "```json" not in out


# ───────────────────────── 92 — קיזוז הפסדים ─────────────────────────
def test_multi_lot_loss_and_carry_offset():
    # 92(א)(1): רווח 400,000 (עלות 0) ; הפסד 100,000 (150,000→50,000) ; הפסד מועבר 50,000 → חייב 250,000 ; מס 62,500
    r = crypto("--lot", "0:400000:2024-01-10:2026-06-10", "--lot", "150000:50000:2024-02-10:2026-06-11",
               "--carry-loss", "50000")
    assert r["losses_current"] == 100_000 and r["net_real_gain"] == 250_000 and r["tax"] == 62_500
    assert r["loss_remaining"] == 0


def test_loss_larger_than_gain_leaves_remainder_to_carry():
    # 92(א)(1),(ב): רווח 100,000 ; הפסד מועבר 300,000 → חייב 0 ; יתרה 200,000
    r = crypto("--lot", "0:100000:2024-01-10:2026-06-10", "--carry-loss", "300000")
    assert r["net_real_gain"] == 0 and r["tax"] == 0 and r["loss_remaining"] == 200_000


def test_loss_only_accumulates_current_and_carried():
    # 92(ב): הפסד השנה 30,000 + מועבר 5,000 → 35,000 להעברה
    r = crypto("--lot", "40000:10000:2024-01-10:2026-06-10", "--carry-loss", "5000")
    assert r["loss_remaining"] == 35_000 and r["tax"] == 0


def test_loss_covers_both_pre_and_post_2012_portions():
    # 92(א)(1): הפסד שווה לכל הרווח הריאלי (מפוצל 20%/25%) → מס 0 ללא תלות בסדר הקיזוז (הסדר אינו מוגדר בחוק)
    r = crypto("--lot", "0:100000:2005-06-01:2026-06-01", "--carry-loss", "100000")
    assert r["net_real_gain"] == A(0, abs=1e-6) and r["tax"] == A(0, abs=1e-6) and r["loss_remaining"] == A(0, abs=1e-6)


def test_gain_lots_are_additive_and_losses_net_against_total():
    # אין קיזוז "לוט מול לוט" מוקדם: שני רווחים (0→30,000, 0→70,000) = 100,000 ; מס 25,000
    r = crypto("--lot", "0:30000:2024-01-10:2026-06-10", "--lot", "0:70000:2023-05-10:2026-06-11")
    assert r["net_real_gain"] == 100_000 and r["tax"] == 25_000


# ───────────────────────── 121ב — מס יסף על רווח הון ─────────────────────────
def test_surtax_2026_large_capital_gain_3pct_plus_2pct():
    # רווח 2,000,000 (עלות 0) ; מס 25% = 500,000 ; 121ב(א): 3%×(2,000,000−721,560) = 38,353.20 ;
    # 121ב(א1): 2%×(2,000,000−721,560) = 25,568.80 (הכנסה הונית לבדה מעל הסף) ; סה"כ 563,922
    r = crypto("--lot", "0:2000000:2024-01-10:2026-06-10")
    assert r["tax"] == 500_000
    assert r["surtax"]["general"] == A(38_353.20, abs=0.01) and r["surtax"]["capital_extra"] == A(25_568.80, abs=0.01)
    assert r["total"] == A(563_922.00, abs=0.01)


def test_surtax_2pct_not_triggered_when_capital_alone_below_threshold():
    # 121ב(א1): 2% רק אם ההכנסה ההונית *לבדה* מעל הסף. הכנסה אחרת 800,000 + רווח 100,000 = 900,000
    # 3%×(900,000−721,560) = 5,353.20 ; 2% = 0 ; מס 25,000
    r = crypto("--lot", "0:100000:2024-01-10:2026-06-10", "--other-income", "800000")
    assert r["surtax"]["general"] == A(5_353.20, abs=0.01) and r["surtax"]["capital_extra"] == 0
    assert r["total"] == A(25_000 + 5_353.20, abs=0.01)


def test_surtax_exact_threshold_boundary():
    # 121ב(א): "עלתה על" — בדיוק על הסף: 0 ; שקל מעל → 3% × 1 = 0.03
    at = crypto("--lot", "0:100000:2024-01-10:2026-06-10", "--other-income", str(THRESH - 100_000))
    assert at["surtax"]["total"] == 0
    over = crypto("--lot", "0:100001:2024-01-10:2026-06-10", "--other-income", str(THRESH - 100_000))
    assert over["surtax"]["general"] == A(0.03, abs=1e-6)


def test_surtax_by_year_2025_has_2pct_2024_does_not_2023_lower_threshold():
    # רווח 1,000,000 (עלות 0). 121ב(א1) מתווסף להכנסה מ-1.1.2025 (תיקון 276).
    # 2024: 3%×278,440 = 8,353.20 ; 2%=0 ; מס 250,000 → 258,353.20
    # 2025: 8,353.20 + 2%×278,440 = 5,568.80 → 263,922.00
    # 2023: סף 698,280 → 3%×301,720 = 9,051.60 ; 2%=0 → 259,051.60
    r24 = crypto("--lot", "0:1000000:2020-01-10:2024-06-10", "--year", "2024")
    r25 = crypto("--lot", "0:1000000:2020-01-10:2025-06-10", "--year", "2025")
    r23 = crypto("--lot", "0:1000000:2020-01-10:2023-06-10", "--year", "2023")
    assert r24["total"] == A(258_353.20, abs=0.01) and r24["surtax"]["capital_extra"] == 0
    assert r25["total"] == A(263_922.00, abs=0.01)
    assert r23["total"] == A(259_051.60, abs=0.01) and r23["surtax"]["threshold"] == 698_280


def test_surtax_base_excludes_inflationary_amount():
    # 121ב(ה): "הכנסה חייבת" למעט סכום אינפלציוני. עלות 1,000,000, תמורה 1,010,000 (ריווח 10,000 < אינפלציוני ~19,704)
    # → ריאלי 0 ; הכנסה אחרת בדיוק על הסף → מס יסף 0 (אילו נכלל הריווח — 300 ₪)
    r = crypto("--lot", "1000000:1010000:2025-03-20:2026-03-20", "--other-income", str(THRESH))
    assert r["net_real_gain"] == 0 and r["surtax"]["total"] == 0 and r["total"] == 0


# ───────────────────────── 91(ד)(1) — מועד דוח ומקדמה ─────────────────────────
@pytest.mark.parametrize("sell, due", [
    ("2026-03-20", "2026-04-19"),   # מרץ 31 ימים: 20.3 + 30
    ("2026-12-10", "2027-01-09"),   # חציית שנה
    ("2024-02-10", "2024-03-11"),   # פברואר 29 בשנה מעוברת
])
def test_report_due_30_days_from_sale(sell, due):
    year = sell[:4]
    r = crypto("--lot", f"0:1000:2020-01-10:{sell}", "--year", year)
    assert r["lots"][0]["report_due"] == due


# ───────────────────────── קלט שלילי / לא תקין / שנה ─────────────────────────
@pytest.mark.parametrize("lot", [
    "-1:1000:2024-01-10:2026-06-10",         # עלות שלילית
    "1000:-1:2024-01-10:2026-06-10",         # תמורה שלילית
    "100:200:2026-06-10:2024-01-10",         # מכירה לפני רכישה
    "100:200:2024-01-10",                    # פורמט חסר
    "abc:200:2024-01-10:2026-06-10",         # לא מספר
    "100:200:2024-13-45:2026-06-10",         # תאריך לא חוקי
])
def test_invalid_lot_rejected_cleanly(lot):
    crypto_fails("--lot", lot)


def test_negative_carry_loss_and_missing_lot_rejected():
    crypto_fails("--lot", "0:1000:2024-01-10:2026-06-10", "--carry-loss", "-5")
    r = _raw("crypto-gain")
    assert r.returncode != 0


def test_sale_outside_tax_year_warns_and_unsupported_year_fails():
    # 92(א): קיזוז רק בתוך שנת המס — מכירה 2026 מול --year 2025 → אזהרה ; שנה ללא נתונים → שגיאה מסודרת
    md = crypto_md("--lot", "0:1000:2024-01-10:2026-03-20", "--year", "2025")
    assert "אינה בשנת המס 2025" in md
    crypto_fails("--lot", "0:1000:2024-01-10:2026-03-20", "--year", "2011")
