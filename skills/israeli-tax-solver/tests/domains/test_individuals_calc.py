"""
D01-F06 — מבקר מחשבונים: מס הכנסה ליחיד — מדרגות (121), מס יסף (121ב), נקודות זיכוי (33א–45, 66), תרומות (46, 46א).

כל ערך צפוי חושב ידנית מנוסח החוק (lookup.py ordinance <סעיף>) ונכתב כאן כביטוי חשבוני — לא נשלף מ-calc.py.
מקורות המספרים:
  121(א),(ב)(1) — טבלאות מדרגות: 2023 [81,480/116,760/187,440/260,520/542,160], 2024–2025 [84,120/120,720/193,800/269,280/560,280],
                 2026–2027 [84,120/120,720/228,000/301,200/560,280]; שיעורים 10/14/20/31/35/47.
  121(א)(1) — הכנסה שאינה מיגיעה אישית: 31% עד 301,200 (2026–2027), 35% עד 560,280, 47% מעל.
  33א — נקודת זיכוי: 2,820 (2023); 2,904 (2024–2027).
  121ב(א) — סף מס יסף: 698,280 (2023); 721,560 (2024–2027), 3%; 121ב(א1) — 2% נוספים על הכנסה הונית (מ-1.1.2025, ס"ח 3342).
  46(א) — תרומה "העולה על" 207 ₪ (200 ב-2023), זיכוי 35%, תקרה: הנמוך מ-30% מההכנסה החייבת ו-10,354,816 (10,019,808 ב-2023); 46א — 50%.
הרצה:  python3 -m pytest skills/israeli-tax-solver/tests/domains/test_individuals_calc.py -q
"""
import json
import sys
import types
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import calc  # noqa: E402

# ── קבועי חוק (מנוסח הסעיפים, לא מ-tax_data.json) ─────────────────────
CP_2026 = 2904          # 33א: 2024–2027
CP_2023 = 2820          # 33א: 2023
SURTAX_2026 = 721560    # 121ב(א): 2024–2027
SURTAX_2023 = 698280    # 121ב(א): 2023


def tax2026_labor(x):
    """121(ב)(1) 2026–2027, חישוב ידני לפי טבלה."""
    parts = [(84120, .10), (120720, .14), (228000, .20), (301200, .31), (560280, .35), (float("inf"), .47)]
    t, prev = 0.0, 0.0
    for top, r in parts:
        if x > prev:
            t += (min(x, top) - prev) * r
        prev = top
    return t


def cp_total(**kw):
    return calc.credit_points_profile(**kw)["total_points"]


# ═══ 121 — מדרגות ═════════════════════════════════════════════════════
@pytest.mark.parametrize("income, expected", [
    (84120, 8412.0),                                   # סוף מדרגת 10%: 84,120 × 10%
    (120720, 8412 + 36600 * .14),                      # סוף 14%: 8,412 + 5,124 = 13,536
    (228000, 13536 + 107280 * .20),                    # סוף 20% (2026): 13,536 + 21,456 = 34,992
    (301200, 34992 + 73200 * .31),                     # סוף 31% (2026): 34,992 + 22,692 = 57,684
    (560280, 57684 + 259080 * .35),                    # סוף 35%: 57,684 + 90,678 = 148,362
    (600000, 148362 + 39720 * .47),                    # 47% על העודף: 148,362 + 18,668.4
])
def test_121_bracket_edges_2026(income, expected):
    # סעיף 121(ב)(1) — גבולות מדרגה 2026 (ללא נקודות זיכוי)
    assert expected == pytest.approx(tax2026_labor(income))   # בדיקת עקביות החישוב הידני עצמו
    assert calc.income_tax_calc(income, 0)["gross_tax"] == pytest.approx(expected)


def test_121_2025_brackets_differ_from_2026():
    # סעיף 121 טבלת 2024–2025: 20% עד 193,800 ו-31% עד 269,280 (ולא 228,000/301,200 כמו ב-2026)
    exp = 84120 * .1 + 36600 * .14 + (193800 - 120720) * .20 + (269280 - 193800) * .31 + (300000 - 269280) * .35
    assert exp == pytest.approx(62302.8)
    assert calc.income_tax_calc(300000, 0, year=2025)["gross_tax"] == pytest.approx(62302.8)
    assert calc.income_tax_calc(300000, 0, year=2024)["gross_tax"] == pytest.approx(62302.8)  # 2024 זהה ל-2025
    assert calc.income_tax_calc(300000, 0, year=2026)["gross_tax"] == pytest.approx(57312.0)  # 2026 — הרחבת מדרגות
    assert calc.income_tax_calc(300000, 0, year=2027)["gross_tax"] == pytest.approx(57312.0)  # 2027 זהה ל-2026


def test_121_2023_brackets_and_credit_point_value():
    # סעיף 121 טבלת 2023 + 33א (נקודה 2,820 ב-2023)
    gross = 81480 * .1 + (116760 - 81480) * .14 + (187440 - 116760) * .20 + (260520 - 187440) * .31 + (300000 - 260520) * .35
    assert gross == pytest.approx(63696.0)
    r = calc.income_tax_calc(300000, 2.25, year=2023)
    assert r["gross_tax"] == pytest.approx(63696.0)
    assert r["tax_after_credits"] == pytest.approx(63696.0 - 2.25 * CP_2023)    # 57,351
    assert r["credit_point_annual"] == CP_2023


def test_121_marginal_rate_at_boundaries():
    # 121(ב)(1): "עד 84,120" — 10%; השקל ה-84,121 כבר ב-14%. כך גם 560,280 → 35%, 560,281 → 47%
    assert calc.income_tax_calc(84120, 0)["marginal_rate"] == .10
    assert calc.income_tax_calc(84121, 0)["marginal_rate"] == .14
    assert calc.income_tax_calc(560280, 0)["marginal_rate"] == .35
    assert calc.income_tax_calc(560281, 0)["marginal_rate"] == .47
    # שקל אחד מעל גבול מדרגה מוסיף בדיוק את השיעור הבא
    d = calc.income_tax_calc(228001, 0)["gross_tax"] - calc.income_tax_calc(228000, 0)["gross_tax"]
    assert d == pytest.approx(.31)


def test_121_zero_and_credits_not_refundable():
    # 33א: נקודת זיכוי "המקוזזת כנגד המס" — אין החזר מעבר למס. הכנסה 20,000: מס 2,000 < זיכוי 2.25×2,904
    r = calc.income_tax_calc(20000, 2.25)
    assert r["gross_tax"] == pytest.approx(2000.0)
    assert r["tax_after_credits"] == 0.0 and r["total_tax"] == 0.0
    z = calc.income_tax_calc(0, 2.25)
    assert z["total_tax"] == 0.0 and z["effective_rate"] == 0.0 and z["brackets"] == []


def test_121_negative_income_gives_zero_tax():
    # קלט שלילי (הפסד) — אין מס שלילי ואין קריסה
    r = calc.income_tax_calc(-50000, 2.25)
    assert r["gross_tax"] == 0.0 and r["total_tax"] == 0.0


def test_121_unknown_year_rejected():
    # אין טבלת מדרגות לשנה שלפני 2023 במאגר — חייבת להיות עצירה ולא ברירת מחדל שקטה
    with pytest.raises(SystemExit):
        calc.income_tax_calc(100000, 2.25, year=2022)


# ═══ 121(א) — הכנסה שאינה מיגיעה אישית, 121(ב)(1) — גיל 60 ═══════════
def test_121a_nonlabor_31pct_from_first_shekel():
    # 121(א)(1): 31% על 301,200 הראשונים (2026) — גם בלי הכנסת יגיעה; 100,000 × 31%
    assert calc.nonlabor_tax_fn(0, 100000, calc.IT["brackets_annual"]) == pytest.approx(31000.0)
    # שקל מעל 301,200: 35%
    exp = 301200 * .31 + 98800 * .35
    assert calc.nonlabor_tax_fn(0, 400000, calc.IT["brackets_annual"]) == pytest.approx(exp)  # 93,372 + 34,580


def test_121b1_age60_reduced_rates_on_all_income():
    # 121(ב)(1): "ולגבי הכנסה חייבת ... של יחיד שמלאו לו 60" — מדרגות מופחתות גם להכנסה שאינה מיגיעה אישית
    exp = 84120 * .10 + (100000 - 84120) * .14      # 8,412 + 2,223.2
    assert calc.nonlabor_tax_fn(0, 100000, calc.IT["brackets_annual"], age60=True) == pytest.approx(exp)


def _annual(tmp_path, data, year=None):
    p = tmp_path / "in.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return calc.cmd_annual(types.SimpleNamespace(input=str(p), year=year))["result"]


def test_121_annual_nonlabor_vs_age60(tmp_path):
    # אותה הכנסה שאינה מיגיעה (100,000): 31,000 לגיל <60; 10,635.2 לבן 60 (121(א)(1) מול 121(ב)(1))
    base = {"other_non_labor": 100000, "credit_points": 0, "year": 2026}
    assert _annual(tmp_path, base)["total_tax"] == pytest.approx(31000.0)
    assert _annual(tmp_path, {**base, "age60": True})["total_tax"] == pytest.approx(10635.2)


# ═══ 121ב — מס יסף ═════════════════════════════════════════════════════
def test_121b_threshold_edges():
    # 121ב(א): "הכנסתו החייבת עלתה על" 721,560 — בסף עצמו אין מס; מעליו 3% על העודף בלבד
    assert calc.surtax(721560, 0)["total"] == 0.0
    assert calc.surtax(721561, 0)["total"] == pytest.approx(0.03)
    assert calc.surtax(1000000, 0)["total"] == pytest.approx((1000000 - 721560) * .03)   # 8,353.2
    assert calc.surtax(500000, 0)["total"] == 0.0


def test_121b_full_income_tax_with_surtax_2026():
    # הכנסה 1,000,000 מיגיעה, 2.25 נק': 148,362 + 439,720×47% = 355,030.4; − 6,534; + מס יסף 8,353.2
    exp = 148362 + (1000000 - 560280) * .47 - 2.25 * CP_2026 + (1000000 - SURTAX_2026) * .03
    assert exp == pytest.approx(356849.6)
    r = calc.income_tax_calc(1000000, 2.25)
    assert r["total_tax"] == pytest.approx(356849.6)
    assert r["surtax"]["capital_extra"] == 0.0     # אין הכנסה הונית — אין 121ב(א1)


def test_121b_a1_capital_surtax_from_2025():
    # 121ב(א1): 2% נוספים על ההכנסה ההונית העולה על הסף; כאן הכנסה הונית בלבד 800,000
    #   (א): (800,000 − 721,560) × 3% = 2,353.2 ; (א1): 78,440 × 2% = 1,568.8 ; סה"כ 3,922
    r = calc.income_tax_calc(0, 0, capital_income=800000, year=2026)
    assert r["surtax"]["general"] == pytest.approx(78440 * .03)
    assert r["surtax"]["capital_extra"] == pytest.approx(78440 * .02)
    assert r["total_tax"] == pytest.approx(3922.0)
    assert calc.income_tax_calc(0, 0, capital_income=800000, year=2025)["total_tax"] == pytest.approx(3922.0)


def test_121b_a1_not_applicable_before_2025():
    # (א1) חל על הכנסה מ-1.1.2025 (ס"ח 3342) — ב-2024 רק 3%
    r = calc.income_tax_calc(0, 0, capital_income=800000, year=2024)
    assert r["surtax"]["capital_extra"] == 0.0
    assert r["total_tax"] == pytest.approx(78440 * .03)


def test_121b_a1_capital_below_threshold_while_total_above():
    # (א1) — רק כשההכנסה ההונית *לבדה* עולה על הסף. יגיעה 700,000 + הון 100,000: סה"כ 800,000 → 3% על 78,440, ללא 2%
    r = calc.income_tax_calc(700000, 0, capital_income=100000, year=2026)
    assert r["surtax"]["general"] == pytest.approx(78440 * .03)
    assert r["surtax"]["capital_extra"] == 0.0


def test_121b_2023_threshold():
    # 121ב(א): 698,280 בשנת 2023 — הכנסה 800,000 → (800,000 − 698,280) × 3% = 3,051.6
    r = calc.income_tax_calc(800000, 0, year=2023)
    assert r["surtax"]["total"] == pytest.approx(101720 * .03)
    assert calc.income_tax_calc(698280, 0, year=2023)["surtax"]["total"] == 0.0
    assert calc.income_tax_calc(698281, 0, year=2023)["surtax"]["total"] == pytest.approx(0.03)


def test_121b_annual_salary_and_dividend(tmp_path):
    # שכר 800,000 (נק' 0): 148,362 + 239,720×47% = 261,030.4 + יסף 78,440×3% = 2,353.2 → 263,383.6
    assert _annual(tmp_path, {"salary": 800000, "credit_points": 0, "year": 2026})["total_tax"] == pytest.approx(263383.6)
    # דיבידנד 1,000,000 בלבד (25%): 250,000 + יסף (א) 8,353.2 + (א1) 278,440×2% = 5,568.8 → 263,922
    r = _annual(tmp_path, {"dividend": 1000000, "credit_points": 0, "year": 2026})
    assert r["total_tax"] == pytest.approx(250000 + 278440 * .03 + 278440 * .02)
    # שכר 700,000 + דיבידנד 100,000: סך 800,000 — 3% על 78,440; ההון לבדו מתחת לסף → אין 2%
    exp = tax2026_labor(700000) + 100000 * .25 + 78440 * .03
    assert _annual(tmp_path, {"salary": 700000, "dividend": 100000, "credit_points": 0, "year": 2026})["total_tax"] == pytest.approx(exp)


# ═══ 33א, 34, 36, 36א — נקודות בסיס ═══════════════════════════════════
def test_34_36_36a_base_points_and_value():
    # 34: 2 נק' לתושב; 36: ¼ נסיעה → גבר 2.25; 36א: ½ לאישה → 2.75. שווי נקודה 2,904 (33א)
    man = calc.credit_points_profile(year=2026, resident=True)
    woman = calc.credit_points_profile(year=2026, resident=True, woman=True)
    assert man["total_points"] == pytest.approx(2.25) and man["total_value"] == pytest.approx(2.25 * CP_2026)   # 6,534
    assert woman["total_points"] == pytest.approx(2.75) and woman["total_value"] == pytest.approx(7986.0)


def test_34_non_resident_gets_no_base_points():
    # 34, 36 — "תושב ישראל" בלבד; ללא --resident אין נקודות (ויש שאלה פתוחה)
    r = calc.credit_points_profile(year=2026)
    assert r["total_points"] == 0 and r["questions"]


def test_33a_point_value_2023():
    # 33א: 2,820 בשנת 2023 → 2.25 נק' = 6,345
    assert calc.credit_points_profile(year=2023, resident=True)["total_value"] == pytest.approx(2.25 * CP_2023)


# ═══ 66(ג)(4),(5) / 40(ב) — ילדים ═════════════════════════════════════
@pytest.mark.parametrize("born, mother, father", [
    (2026, 2.5, 2.5),     # שנת לידה: 2½
    (2025, 4.5, 4.5),     # שנה שלאחר הלידה: 4½
    (2024, 4.5, 4.5),     # גיל 2: עדיין 4½ ("עד לשנת המס שבה מלאו לו שנתיים")
    (2023, 3.5, 3.5),     # גיל 3: 3½
    (2022, 2.5, 2.5),     # גיל 4: 2½
    (2021, 2.5, 2.5),     # גיל 5: 2½
    (2020, 2.0, 1.0),     # גיל 6: אם 2 / אב 1
    (2009, 2.0, 1.0),     # גיל 17: אחרון לפני שנת הבגרות
    (2008, 0.5, 0.0),     # גיל 18 = שנת בגרות: אם ½, אב — אין (66(ג)(5) מסתיים "לשנת המס שקדמה לשנת בגרותו")
    (2007, 0.0, 0.0),     # גיל 19 — אין
])
def test_66c_child_points_by_age_2026(born, mother, father):
    # סעיף 66(ג)(4)(א) לאם, 66(ג)(5) לאב; שנת לידה/בגרות — 40(ב)(3)
    assert cp_total(year=2026, parent="mother", child=[born]) == pytest.approx(mother)
    assert cp_total(year=2026, parent="father", child=[born]) == pytest.approx(father)


def test_66c_children_are_labor_only_and_summed():
    # שני ילדים (2025 ו-2020), אם: 4.5 + 2 = 6.5; נקודות הילדים — כנגד הכנסה מיגיעה אישית בלבד
    r = calc.credit_points_profile(year=2026, parent="mother", child=[2025, 2020])
    assert r["total_points"] == pytest.approx(6.5)
    assert r["labor_only_points"] == pytest.approx(6.5)
    assert r["total_value"] == pytest.approx(6.5 * CP_2026)


def test_66c_year_shift_same_child():
    # אותו ילד (נולד 2026): 2027 → גיל 1 → 4.5; ילד שנולד 2024 ב-2027 → גיל 3 → 3.5
    assert cp_total(year=2027, parent="mother", child=[2026]) == pytest.approx(4.5)
    assert cp_total(year=2027, parent="mother", child=[2024]) == pytest.approx(3.5)


def test_66c4_a1_mother_may_defer_birth_year_point():
    # 66(ג)(4)(א1): האם רשאית לדחות נקודה אחת משנת הלידה לשנה שלאחריה: 2026 → 1.5 ; 2027 → 4.5 + 1 = 5.5
    assert cp_total(year=2026, parent="mother", child=[2026], defer_birth_point=[2026]) == pytest.approx(1.5)
    assert cp_total(year=2027, parent="mother", child=[2026], defer_birth_point=[2026]) == pytest.approx(5.5)


@pytest.mark.xfail(strict=True, reason="באג D01-F06-1: דחיית נקודת שנת לידה (66(ג)(4)(א1)/40(ב)(1א1)) נתונה ל'אמו של ילד' בלבד; "
                                       "calc.py מחיל אותה גם על אב (parent='father') — ראה דוח")
def test_66c5_father_has_no_birth_point_deferral():
    # 66(ג)(5) אינו כולל (א1): אב אינו רשאי לדחות — בשנת הלידה נשארות 2.5 נקודות
    assert cp_total(year=2026, parent="father", child=[2026], defer_birth_point=[2026]) == pytest.approx(2.5)


def test_40b1_single_custodial_parent_table_and_boundary():
    # 40(ב)(1): הורה במשפחה חד-הורית — ילדים שטרם מלאו להם 19: שנת בגרות (גיל 18) ½, גיל 19 — אין; גיל 6–17 — 2
    assert cp_total(year=2026, parent="mother", family="single-custodial", child=[2008]) == pytest.approx(0.5)
    assert cp_total(year=2026, parent="mother", family="single-custodial", child=[2007]) == 0.0
    assert cp_total(year=2026, parent="father", family="single-custodial", child=[2020]) == pytest.approx(2.0)   # לא 1 כמו בזוג
    assert cp_total(year=2026, parent="father", family="single-custodial", child=[2026]) == pytest.approx(2.5)


def test_40b1b_and_40b2_extra_point():
    # 40(ב)(1ב): ילד להורה אחד — נקודה נוספת; 40(ב)(2): הורים החיים בנפרד — נקודה נוספת להורה הזכאי
    assert cp_total(year=2026, parent="mother", family="single-custodial", child=[2020], one_parent_child=True) == pytest.approx(3.0)
    assert cp_total(year=2026, parent="mother", family="single-custodial", child=[2020], separated=True) == pytest.approx(3.0)
    # מצבים סותרים — אין לצבור
    with pytest.raises(SystemExit):
        cp_total(year=2026, parent="mother", family="single-custodial", child=[2020], one_parent_child=True, separated=True)


def test_40b1a_noncustodial_father_and_40b2_share():
    # 40(ב)(1א): אב שאינו משמורן — לוח האב (גיל 2 → 4.5); 40(ב)(2): חלקו בהוצאות — נקודה × חלק (0.5 → 0.5)
    assert cp_total(year=2026, parent="father", family="single-noncustodial", child=[2024], support_share=0.5) == pytest.approx(5.0)
    # חלק מעל 100% נחתך ל-1
    assert cp_total(year=2026, parent="father", family="single-noncustodial", child=[2024], support_share=1.7) == pytest.approx(5.5)
    # ללא חלק מוצהר — רק לוח האב
    assert cp_total(year=2026, parent="father", family="single-noncustodial", child=[2024]) == pytest.approx(4.5)


def test_66_children_require_parent_flag():
    # אי אפשר לקבוע לוח (אם/אב) בלי הצהרה — חייב להיעצר
    with pytest.raises(SystemExit):
        cp_total(year=2026, child=[2020])


# ═══ 37, 66(ג)(2), 40א, 40ב, 45 ═══════════════════════════════════════
def test_37_spouse_support_joint_vs_separate():
    # 37: נקודה אחת; 66(ג)(2): בחישוב נפרד — ½ בלבד
    assert cp_total(year=2026, spouse_support=True, calc="joint") == pytest.approx(1.0)
    assert cp_total(year=2026, spouse_support=True, calc="separate") == pytest.approx(0.5)
    with pytest.raises(SystemExit):
        cp_total(year=2026, spouse_support=True)


def test_40a_40b_45_flat_points():
    assert cp_total(year=2026, remarried_alimony=True) == pytest.approx(1.0)     # 40א — נקודה אחת
    assert cp_total(year=2026, teen=True) == pytest.approx(1.0)                  # 40ב — נקודה אחת (16–17)
    assert cp_total(year=2026, disabled_children=2) == pytest.approx(4.0)        # 45(א) — 2 נק' לכל ילד
    assert cp_total(year=2026, disabled_children=0) == 0.0


# ═══ 35 — עולה ════════════════════════════════════════════════════════
def _oleh_sum(d, years):
    return sum(calc.oleh_points(d, y)[0] for y in years)


def test_35_new_schedule_year_by_year():
    # 35(א)(1),(1א),(2),(3) לעולה מ-2022: 12×1/12, 18×¼, 12×1/6, 12×1/12 (54 חודשים). עלייה 15.3.2022:
    d = date(2022, 3, 15)
    assert calc.oleh_points(d, 2021)[0] == 0.0
    assert calc.oleh_points(d, 2022)[0] == pytest.approx(10 / 12)                 # מרץ–דצמבר, חודש ראשון = חודש העלייה (הנחת המנוע)
    assert calc.oleh_points(d, 2023)[0] == pytest.approx(2 / 12 + 10 * .25)       # ינו'–פבר' 1/12; מרץ–דצמבר ¼
    assert _oleh_sum(d, range(2021, 2032)) == pytest.approx(12 / 12 + 18 * .25 + 12 / 6 + 12 / 12)   # 1 + 4.5 + 2 + 1 = 8.5


def test_35_old_schedule_before_2022_total_and_cutoff():
    # עלייה לפני 2022: 18×¼, 12×1/6, 12×1/12 = 4.5 + 2 + 1 = 7.5 (42 חודשים) — 35(ג)
    d = date(2021, 12, 10)
    assert _oleh_sum(d, range(2021, 2032)) == pytest.approx(7.5)
    assert calc.oleh_points(d, 2021)[0] == pytest.approx(0.25)                    # חודש אחד בלבד ב-2021
    assert calc.oleh_points(d, 2022)[0] == pytest.approx(12 * .25)                # 12 חודשים ב-¼
    # גבול 1.1.2022: עלייה ב-1.1.2022 → לוח חדש (1/12 בשנה הראשונה)
    assert calc.oleh_points(date(2022, 1, 1), 2022)[0] == pytest.approx(1.0)
    # עלייה ב-31.12.2021 → לוח ישן
    assert calc.oleh_points(date(2021, 12, 31), 2022)[0] == pytest.approx(3.0)


def test_35_returning_resident_window_boundaries():
    # 35(ד) "תושב חוזר" — שב 16.5.2010–30.9.2012 בלבד; מחוץ לחלון — אין נקודות
    def pts(ret, year):
        return calc.credit_points_profile(year=year, returning_date=ret)["total_points"]
    assert pts("2013-01-01", 2026) == 0.0
    assert pts("2010-05-15", 2026) == 0.0


# ═══ 39א — חייל משוחרר ════════════════════════════════════════════════
def test_39a_man_full_service_months_by_year():
    # 39א: ⅙ לכל חודש מ-36 החודשים שלאחר חודש השחרור (גבר ≥ 23 חודשי שירות). שחרור 15.6.2024 → יולי 2024–יוני 2027
    d = date(2024, 6, 15)
    assert calc.soldier_points(d, 24, False, 2024)[0] == pytest.approx(6 / 6)     # יולי–דצמבר 2024
    assert calc.soldier_points(d, 24, False, 2025)[0] == pytest.approx(12 / 6)
    assert calc.soldier_points(d, 24, False, 2026)[0] == pytest.approx(12 / 6)
    assert calc.soldier_points(d, 24, False, 2027)[0] == pytest.approx(6 / 6)     # ינואר–יוני 2027
    assert calc.soldier_points(d, 24, False, 2028)[0] == 0.0
    assert calc.soldier_points(d, 24, False, 2023)[0] == 0.0                      # חודש השחרור עצמו לא נספר


def test_39a_service_length_thresholds_man_vs_woman():
    # 39א(1)-(2): גבר 23 חודשים מלאים (22.99 — לא), אישה 22 חודשים מלאים
    d = date(2024, 6, 15)
    assert calc.soldier_points(d, 23, False, 2025)[0] == pytest.approx(2.0)       # ⅙ × 12
    assert calc.soldier_points(d, 22.99, False, 2025)[0] == pytest.approx(1.0)    # 1/12 × 12
    assert calc.soldier_points(d, 22, True, 2025)[0] == pytest.approx(2.0)        # אישה 22 → ⅙
    assert calc.soldier_points(d, 21.5, True, 2025)[0] == pytest.approx(1.0)


def test_39a_december_discharge_shifts_to_next_year_and_total_36_months():
    # שחרור 31.12.2024 → החודש הראשון ינואר 2025; סה"כ 36 חודשים × ⅙ = 6 נק' על פני 2025–2027
    d = date(2024, 12, 31)
    assert calc.soldier_points(d, 30, False, 2024)[0] == 0.0
    assert [calc.soldier_points(d, 30, False, y)[0] for y in (2025, 2026, 2027, 2028)] == pytest.approx([2.0, 2.0, 2.0, 0.0])
    # והזיכוי מסומן כנגד הכנסה מיגיעה אישית בלבד (39א)
    r = calc.credit_points_profile(year=2025, discharge_date="2024-12-31", service_months=30)
    assert r["labor_only_points"] == pytest.approx(2.0)


# ═══ 39ב — מילואים ════════════════════════════════════════════════════
@pytest.mark.parametrize("days, expected", [
    (19, 0.0), (20, 0.75), (24, 0.75), (25, 1.0), (29, 1.0), (30, 1.25),
    (100, 4.0),         # 0.75 + (80/5)×¼ = 4.75 → תקרה 4
    (80, 0.75 + 12 * .25),   # 3.75 — מתחת לתקרה
])
def test_39b_permanent_schedule_2025(days, expected):
    # 39ב(א)(1)-(2): ¾ ל-20 ימים ומעלה + ¼ לכל 5 ימים נוספים, עד 4 נק' (שנת 2025)
    assert calc.reservist_points(days, 2025)[0] == pytest.approx(expected)


@pytest.mark.parametrize("days, expected", [
    (29, 0.0), (30, 0.5), (39, 0.5), (40, 0.75), (49, 0.75), (50, 1.0), (54, 1.0), (55, 1.25), (200, 4.0),
])
def test_39b_temporary_provision_2026_2027(days, expected):
    # 39ב הוראת שעה 2026–2027: 30–39 → ½; 40–49 → ¾; 50+ → 1 + ¼ לכל 5 ימים מעבר ל-50; תקרה 4
    assert calc.reservist_points(days, 2026)[0] == pytest.approx(expected)
    assert calc.reservist_points(days, 2027)[0] == pytest.approx(expected)


def test_39b_year_switch_2025_to_2026():
    # אותם 25 ימי מילואים: 2025 → 1.0 (קבוע); 2026 → 0 (הוראת שעה — מינימום 30). גבול שנתי
    assert calc.reservist_points(25, 2025)[0] == pytest.approx(1.0)
    assert calc.reservist_points(25, 2026)[0] == 0.0
    assert calc.reservist_points(25, 2028)[0] == pytest.approx(1.0)               # אחרי הוראת השעה — הנוסח הקבוע


# ═══ 40ג — תואר אקדמי ═════════════════════════════════════════════════
def test_40c_first_degree_spans_study_years_from_year_after_end():
    # 40ג(ב),(ג): נקודה לתואר ראשון במספר שנות הלימוד (עד 3), החל בשנה שלאחר הסיום. סיום 2023, 3 שנות לימוד → 2024–2026
    assert [calc.degree_points("first", 2023, 3, y)[0] for y in (2023, 2024, 2025, 2026, 2027)] == [0.0, 1.0, 1.0, 1.0, 0.0]
    # שנת לימוד אחת — רק 2024
    assert [calc.degree_points("first", 2023, 1, y)[0] for y in (2024, 2025)] == [1.0, 0.0]
    # יותר מ-3 שנות לימוד — נחתך ל-3 ("בלא יותר משלוש שנות מס")
    assert [calc.degree_points("first", 2023, 5, y)[0] for y in (2026, 2027)] == [1.0, 0.0]


def test_40c_second_degree_half_point_max_two_years():
    # 40ג(א),(ב): מחצית נקודה, עד שתי שנות מס. סיום 2023, 3 שנות לימוד → 2024–2025 בלבד
    assert [calc.degree_points("second", 2023, 3, y)[0] for y in (2024, 2025, 2026)] == [0.5, 0.5, 0.0]


def test_40c_transition_2022_vs_2023():
    # 40ג(ב),(ג) — נוסח 2014–2022: שנת מס אחת בלבד. סיום 2022 (3 שנות לימוד) → 2023 בלבד; סיום 2023 → 2024–2026
    assert [calc.degree_points("first", 2022, 3, y)[0] for y in (2023, 2024)] == [1.0, 0.0]
    assert [calc.degree_points("first", 2023, 3, y)[0] for y in (2024, 2025)] == [1.0, 1.0]
    # גבול תחתון של הנוסח המעבר (2014): שנה אחת; 2013 — נוסח חדש (לפי קוד: כמספר שנות הלימוד) — לא נבדק כאן
    assert [calc.degree_points("first", 2014, 3, y)[0] for y in (2015, 2016)] == [1.0, 0.0]


# ═══ 46, 46א — תרומות ═════════════════════════════════════════════════
def test_46_minimum_is_strictly_more_than_207():
    # 46(א): "סכום העולה על 207" — בדיוק 207 אינו מזכה; 208 מזכה (35% × 208 = 72.8)
    assert calc.donation_calc(207, 500000, 2026)["credit"] == 0.0
    assert calc.donation_calc(207, 500000, 2026)["qualifies"] is False
    assert calc.donation_calc(208, 500000, 2026)["credit"] == pytest.approx(72.8)
    # 2023: סף 200
    assert calc.donation_calc(200, 500000, 2023)["credit"] == 0.0
    assert calc.donation_calc(201, 500000, 2023)["credit"] == pytest.approx(201 * .35)


def test_46_cap_30pct_of_taxable_and_carryforward():
    # הכנסה חייבת 100,000 → תקרה 30,000; תרומה 50,000 → זיכוי 30,000×35% = 10,500; עודף 20,000 לשלוש השנים הבאות
    r = calc.donation_calc(50000, 100000, 2026)
    assert r["cap"] == pytest.approx(30000) and r["credit"] == pytest.approx(10500)
    assert r["carryforward"] == pytest.approx(20000)


def test_46_absolute_cap_10_354_816():
    # הכנסה חייבת 50,000,000: 30% = 15,000,000 > 10,354,816 → התקרה הנמוכה (2024–2027)
    r = calc.donation_calc(20000000, 50000000, 2026)
    assert r["cap"] == 10354816
    assert r["credit"] == pytest.approx(10354816 * .35)
    # 2023: 10,019,808
    assert calc.donation_calc(20000000, 50000000, 2023)["cap"] == 10019808


def test_46_carried_excess_uses_remaining_room_only():
    # תרומה השנה 10,000, תקרה 30,000 → נשאר מקום ל-20,000 מעודף קודם; מעודף של 25,000 מנוצלים 20,000 ו-5,000 נשארים
    r = calc.donation_calc(10000, 100000, 2026, carried=25000)
    assert r["eligible"] == pytest.approx(30000) and r["credit"] == pytest.approx(10500)
    assert r["carried_unused"] == pytest.approx(5000)


def test_46_credit_limited_to_tax_no_refund():
    # 46(א): "יזוכה מהמס שהוא חייב בו" — מס 1,000, זיכוי 3,500 → מנוצל 1,000, 2,500 לא מנוצל (ללא החזר)
    r = calc.donation_calc(10000, 1000000, 2026, tax=1000)
    assert r["credit"] == pytest.approx(3500)
    assert r["credit_used"] == pytest.approx(1000) and r["credit_unused"] == pytest.approx(2500)


def test_46a_combined_cap_50pct_with_rnd_deduction():
    # 46א: תרומות + ניכוי מו"פ ≤ 50% מההכנסה: 50,000 − 30,000 (מו"פ) = 20,000 < תקרת 30% (30,000) → זיכוי 7,000
    r = calc.donation_calc(25000, 100000, 2026, rnd_deduction=30000)
    assert r["cap"] == pytest.approx(20000) and r["credit"] == pytest.approx(7000)
    # מו"פ שמנצל את כל ה-50% — אין מקום לתרומות
    assert calc.donation_calc(25000, 100000, 2026, rnd_deduction=50000)["credit"] == 0.0


def test_46_company_rate_is_126a_23pct():
    # 46(א): חבר בני אדם — בשיעור 126(א) = 23%
    assert calc.donation_calc(10000, 1000000, 2026, company=True)["rate"] == pytest.approx(0.23)
    assert calc.donation_calc(10000, 1000000, 2026, company=True)["credit"] == pytest.approx(2300)


def test_46_zero_taxable_income_no_credit_and_unknown_year():
    r = calc.donation_calc(5000, 0, 2026)
    assert r["credit"] == 0.0 and r["carryforward"] == pytest.approx(5000)
    with pytest.raises(SystemExit):
        calc.donation_calc(5000, 100000, 2022)

def test_46_annual_negative_taxable_income_with_donation_does_not_create_tax(tmp_path):
    # הכנסה חייבת (100,000 − 150,000 = −50,000) → מס 0; תרומה לא יכולה להגדיל מס (46(א): זיכוי מהמס שחייבים בו)
    r = _annual(tmp_path, {"salary": 100000, "deductions": 150000, "credit_points": 0, "donations": 1000, "year": 2026})
    assert r["total_tax"] == 0.0
