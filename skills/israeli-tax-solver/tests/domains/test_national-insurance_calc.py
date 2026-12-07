"""D21-F06 — ביקורת מחשבונים: ביטוח לאומי ובריאות (ni, ni-nonworker).
כל ערך צפוי חושב ביד מנוסח החוק (lookup.py ni 334/335/337/341/345/348/350/351; lookup.py health_insurance 14;
לוחות י' ו-י"א), לא דרך calc.py. xfail(strict) = חריגה מדווחת ב-agents/out/D21/F06-report.md.
קבועים (2026, מהנוסח): מדרגה מופחתת 7,703 (334(א)); תקרה 5×10,382 = 51,910 (348(א), לוח י"א פרט 1);
השכר הממוצע 13,769 — הערת עורך (לאמת)."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
APPROX = dict(abs=1e-6)


def _proc(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = _proc(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def md(*args) -> str:
    r = _proc(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return r.stdout


# ── ni: שכיר (לוח י', הוראת שעה 2025–2026: 1.04% / 7%; בריאות 14(ב)(1), 14(ו1): 3.23% / 5.17%) ──
def test_employee_exactly_at_reduced_threshold():
    # 334(א): מדרגה מופחתת 7,703. כל ההכנסה במדרגה המופחתת: 7,703×1.04% = 80.1112; בריאות 7,703×3.23% = 248.8069
    r = run("ni", "--income", "7703")
    assert r["ni"] == pytest.approx(80.1112, **APPROX)
    assert r["health"] == pytest.approx(248.8069, **APPROX)


def test_employee_one_shekel_above_threshold():
    # 334(א) + לוח י': השקל ה-7,704 במדרגה העליונה: 80.1112 + 1×7% = 80.1812; בריאות 248.8069 + 5.17% = 248.8586
    r = run("ni", "--income", "7704")
    assert r["ni"] == pytest.approx(80.1812, **APPROX)
    assert r["health"] == pytest.approx(248.8586, **APPROX)


def test_employee_typical_10000():
    # לוח י' + 14(ב)(1),(ו1): 7,703×1.04% + 2,297×7% = 80.1112 + 160.79 = 240.9012; בריאות 248.8069 + 2,297×5.17% = 367.5618
    r = run("ni", "--income", "10000")
    assert r["ni"] == pytest.approx(240.9012, **APPROX)
    assert r["health"] == pytest.approx(367.5618, **APPROX)
    assert r["total"] == pytest.approx(608.463, **APPROX)
    # חלק מעסיק (לוח י', שורת סך הכל): 7,703×4.51% + 2,297×7.6% = 521.9773
    assert r["employer"] == pytest.approx(521.9773, **APPROX)


def test_employee_at_ceiling_and_above_is_capped():
    # 348(א) + לוח י"א פרט 1: תקרה 5×10,382 = 51,910. ב"ל: 80.1112 + 44,207×7% = 3,174.6012; בריאות: 248.8069 + 44,207×5.17% = 2,534.3088
    at = run("ni", "--income", "51910")
    assert at["ni"] == pytest.approx(3174.6012, **APPROX)
    assert at["health"] == pytest.approx(2534.3088, **APPROX)
    # מעל התקרה — אין תוספת
    above = run("ni", "--income", "100000")
    assert above["ni"] == pytest.approx(3174.6012, **APPROX)
    assert above["health"] == pytest.approx(2534.3088, **APPROX)
    assert above["insurable"] == 51910


def test_employee_zero_income_pays_nothing():
    # 337(א)(1): אחוזים מהכנסה — הכנסה אפס → אפס (ללא מינימום לשכיר שמעבידו משלם; 348(ב) פרט 1 — שכר מינימום, נגבה מהמעסיק)
    r = run("ni", "--income", "0")
    assert r["ni"] == 0 and r["health"] == 0 and r["total"] == 0


def test_negative_income_rejected():
    # קלט שלילי — דחייה בשורת הפקודה (לא תוצאה שלילית)
    p = _proc("ni", "--income", "-5")
    assert p.returncode != 0
    p = _proc("ni-nonworker", "--income", "-1")
    assert p.returncode != 0


def test_annual_flag_divides_by_twelve():
    # 337(א)(2) / סעיף 345: --annual 120,000 = 10,000 לחודש
    a = run("ni", "--income", "120000", "--annual")
    m = run("ni", "--income", "10000")
    assert a["ni"] == pytest.approx(m["ni"], **APPROX) and a["health"] == pytest.approx(m["health"], **APPROX)


# ── ni: עצמאי (לוח י' עמודת עובד עצמאי: 4.47% / 12.83%) ──
def test_self_employed_10000_and_47a_deduction():
    # לוח י': 7,703×4.47% + 2,297×12.83% = 344.3241 + 294.7051 = 639.0292; בריאות כשכיר 367.5618 (14(ג)(1),(ו1))
    r = run("ni", "--income", "10000", "--type", "self-employed")
    assert r["ni"] == pytest.approx(639.0292, **APPROX)
    assert r["health"] == pytest.approx(367.5618, **APPROX)
    # 47א(א) לפקודה: ניכוי 52% מדמי הביטוח (לא בריאות) = 332.295184
    assert r["deductible_52pct_of_ni"] == pytest.approx(332.295184, **APPROX)


def test_self_employed_ceiling():
    # 348(א) פרט 2: תקרה 51,910; ב"ל = 7,703×4.47% + 44,207×12.83% = 344.3241 + 5,671.7581 = 6,016.0822
    r = run("ni", "--income", "99999", "--type", "self-employed")
    assert r["ni"] == pytest.approx(6016.0822, **APPROX)


@pytest.mark.xfail(strict=True, reason="באג: 348(ב) + לוח י\"א פרט 2 — עצמאי בהכנסה נמוכה משלם כאילו הכנסתו 25% מהשכר הממוצע "
                   "(3,442.25); `ni --type self-employed` מחשב על ההכנסה בפועל. ראו F06-report.md ממצא 1")
def test_self_employed_low_income_pays_on_minimum_income():
    # 348(ב): "כאילו הכנסתו היתה הסכום המזערי"; פרט 2: 25%×13,769 = 3,442.25 → ב"ל 3,442.25×4.47% = 153.868575
    r = run("ni", "--income", "1000", "--type", "self-employed")
    assert r["ni"] == pytest.approx(153.868575, **APPROX)


# ── ni: בעל שליטה בחברת מעטים (טור 2 בלוח ב"ל: עובד 1.02% / 6.79%, מעסיק 4.46% / 7.38%) ──
def test_controlling_shareholder_10000():
    # 335(ה),(ו), 6ב: בלי אבטלה/חדלות פירעון → שיעורים נמוכים. ב"ל: 7,703×1.02% + 2,297×6.79% = 78.5706 + 155.9663 = 234.5369
    r = run("ni", "--income", "10000", "--type", "controlling")
    assert r["ni"] == pytest.approx(234.5369, **APPROX)
    assert r["health"] == pytest.approx(367.5618, **APPROX)
    # מעסיק: 7,703×4.46% + 2,297×7.38% = 343.5538 + 169.5186 = 513.0724
    assert r["employer"] == pytest.approx(513.0724, **APPROX)


# ── ni: שנים ──
def test_year_2027_permanent_text_employee_and_self_employed():
    # לוח י' "הנוסח הקבוע" (עמודות 2027): שכיר — ניכוי 0.40% על המופחת, 7% על העליון: 7,703×0.4% + 2,297×7% = 30.812 + 160.79 = 191.602
    e = run("ni", "--income", "10000", "--year", "2027")
    assert e["ni"] == pytest.approx(191.602, **APPROX)
    # מעסיק 2027: מופחת 3.85%+0.10% (הוראת שעה נפגעי עבודה) − 0.40% = 3.55%; עליון 14.60−7.00 = 7.60%
    assert e["employer"] == pytest.approx(7703 * 0.0355 + 2297 * 0.076, **APPROX)
    # עצמאי: 2.87% / 12.83%: 7,703×2.87% + 2,297×12.83% = 221.0761 + 294.7051 = 515.7812
    s = run("ni", "--income", "10000", "--type", "self-employed", "--year", "2027")
    assert s["ni"] == pytest.approx(515.7812, **APPROX)
    # בריאות לא משתנה בין השנים (14(ב),(ו1))
    assert e["health"] == pytest.approx(367.5618, **APPROX)


def test_year_without_data_warns_not_silent():
    # שנה שאינה בנתונים (2025) — הפלט חייב להזהיר שהחישוב לפי ערכי 2026
    assert "2025" in md("ni", "--income", "10000", "--year", "2025")


# ── ni-nonworker: מי שאינו עובד ואינו עובד עצמאי (345(א), 348(א1),(ב), לוח י"א פרט 4, 14(ג)(2)) ──
def test_nonworker_zero_income_pays_on_minimum_income():
    # 348(ב) + לוח י"א פרט 4: מזערית 15%×13,769 = 2,065.35; ב"ל 2,065.35×6.92% = 142.92222; בריאות 14(ג)(2): 5.17%×0 < 123 → 123 (סכום המינימום)
    r = run("ni-nonworker", "--income", "0")
    assert r["insurable"] == pytest.approx(2065.35, **APPROX)
    assert r["ni"] == pytest.approx(142.92222, **APPROX)
    assert r["health"] == 123


def test_nonworker_cliff_boundary_income_at_25pct_not_counted():
    # 348(א1): "אינה עולה על 25% מהשכר הממוצע" — 25%×13,769 = 3,442.25 עצמו → לא בא בחשבון → מינימום 2,065.35 → ב"ל 142.92222
    r = run("ni-nonworker", "--income", "3442.25")
    assert r["cliff_applied"] is True
    assert r["ni"] == pytest.approx(142.92222, **APPROX)


def test_nonworker_cliff_one_agora_above_counts_entire_income():
    # 348(א1): עלתה על 25% → כל ההכנסה (לא רק העודף) נכללת: 3,442.26×6.92% = 238.204392; בריאות 3,442.26×5.17% = 177.964842
    r = run("ni-nonworker", "--income", "3442.26")
    assert r["cliff_applied"] is False
    assert r["ni"] == pytest.approx(238.204392, **APPROX)
    assert r["health"] == pytest.approx(177.964842, **APPROX)


def test_nonworker_income_from_work_cliff_does_not_apply():
    # 348(א1) חל רק על הכנסה "שאינה הכנסה מעבודתו": הכנסה מעבודה 3,000 → נכללת במלואה: 3,000×6.92% = 207.6; 3,000 > 2,065.35 (מזערית)
    r = run("ni-nonworker", "--income", "3000", "--income-from-work")
    assert r["cliff_applied"] is False
    assert r["ni"] == pytest.approx(207.6, **APPROX)


def test_nonworker_two_tiers_and_ceiling():
    # לוח י' טור "שאינו עובד": 6.92% עד 7,703; 7.00% מעל. 10,000: 533.0476 + 2,297×7% = 693.8376; בריאות 10,000×5.17% = 517
    r = run("ni-nonworker", "--income", "10000")
    assert r["ni"] == pytest.approx(693.8376, **APPROX)
    assert r["health"] == pytest.approx(517.0, **APPROX)
    # 348(א): תקרה 51,910 — ב"ל 533.0476 + 44,207×7% = 3,627.5376; בריאות 51,910×5.17% = 2,683.747 (גם בהכנסה 100,000)
    c = run("ni-nonworker", "--income", "100000")
    assert c["ni"] == pytest.approx(3627.5376, **APPROX)
    assert c["health"] == pytest.approx(2683.747, **APPROX)


def test_nonworker_health_minimum_boundary():
    # 14(ג)(2): לא פחות מ-123. הכנסה מעבודה 2,300 → 5.17% = 118.91 → 123; 2,400 → 124.08 (> מינימום)
    assert run("ni-nonworker", "--income", "2300", "--income-from-work")["health"] == 123
    assert run("ni-nonworker", "--income", "2400", "--income-from-work")["health"] == pytest.approx(124.08, **APPROX)


def test_nonworker_annual_input_uses_monthly_average():
    # 345(א) + הערת 348(א1): שנתי 60,000 = 5,000 לחודש (מעל הצוק 3,442.25): ב"ל 346.0; בריאות 258.5
    r = run("ni-nonworker", "--income", "60000", "--annual")
    assert r["ni"] == pytest.approx(346.0, **APPROX) and r["health"] == pytest.approx(258.5, **APPROX)


def test_nonworker_retirement_age_only_accident_branch():
    # 351(ג): פטור מ-335(ב),(ה),(ז),(ח),(ט); נותר 335(ד) תאונות: לוח י' שורה 5 — 0.06% / 0.07%. 10,000: 7,703×0.06% + 2,297×0.07% = 6.2297
    r = run("ni-nonworker", "--income", "10000", "--status", "retirement-age")
    assert r["ni"] == pytest.approx(6.2297, **APPROX)
    # בריאות 14(ג)(2) ללא שינוי (351(ג) אינו פוטר מבריאות)
    assert r["health"] == pytest.approx(517.0, **APPROX)


def test_nonworker_old_age_pension_health_fixed_amounts():
    # 14(ה)(2): קצבת אזרח ותיק — 237 לחודש (2026), ועם בן זוג 340; 14(ה)(4): לא לפי הכנסה
    assert run("ni-nonworker", "--income", "10000", "--status", "old-age-pension")["health"] == 237
    assert run("ni-nonworker", "--income", "10000", "--status", "old-age-pension", "--spouse-pension")["health"] == 340
    # 14(ה)(1): עם השלמת הכנסה — סכום המינימום 123
    assert run("ni-nonworker", "--income", "10000", "--status", "old-age-pension-supplement")["health"] == 123


def test_nonworker_year_2027_rates_and_branch_breakdown_refused():
    # לוח י' נוסח קבוע, עמודת שאינו עובד: 4.61% / 7.00%: 7,703×4.61% + 2,297×7% = 355.1083 + 160.79 = 515.8983
    r = run("ni-nonworker", "--income", "10000", "--year", "2027")
    assert r["ni"] == pytest.approx(515.8983, **APPROX)
    # פירוט ענפים (351) ל-2027 אינו נתמך — חייב להיכשל בבירור ולא להחזיר ערך שגוי
    assert _proc("ni-nonworker", "--income", "10000", "--year", "2027", "--status", "retirement-age").returncode != 0


def test_nonworker_average_wage_override_scales_minimum():
    # לוח י"א פרט 4: 15% מהשכר הממוצע. שכר ממוצע 20,000 → מזערית 3,000 → ב"ל 3,000×6.92% = 207.6 (הכנסה 0)
    r = run("ni-nonworker", "--income", "0", "--average-wage", "20000")
    assert r["minimum_income"] == pytest.approx(3000, **APPROX)
    assert r["ni"] == pytest.approx(207.6, **APPROX)


@pytest.mark.xfail(strict=True, reason="לאמת/החלטת רו\"ח: 348(א1) מצמצם 'דמי ביטוח המשתלמים לפי 335' (ב\"ל בלבד); 14(ג)(2) לחוק ביטוח בריאות "
                   "מחייב 5.17% 'מהכנסתו'. calc מחיל את הצוק גם על הבריאות (123 במקום 155.10). ראו F06-report.md ממצא 2")
def test_nonworker_cliff_should_not_zero_health_base():
    # הכנסה שאינה מעבודה 3,000 (מתחת ל-3,442.25): ב"ל לפי המזערית (348(א1)); בריאות לפי הקריאה המילולית של 14(ג)(2): 3,000×5.17% = 155.10 > 123
    r = run("ni-nonworker", "--income", "3000")
    assert r["health"] == pytest.approx(155.1, **APPROX)
