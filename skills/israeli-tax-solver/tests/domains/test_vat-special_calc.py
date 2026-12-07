"""
D18-F06 — מבקר מחשבונים: מע"מ — מקרקעין, יצוא, שיעור אפס ואילת (calc.py vat-special).

כל ערך צפוי חושב ידנית מנוסח החוק (lookup.py vat 2|30|31|31א|41 ; eilat_law 5|11 ; realestate 49כב ; ordinance 121) — לא נשלף מ-calc.py.
מקורות:
  סעיף 2 (מע"מ): שיעור אחד ממחיר העסקה — 18% (צו; מ-1.1.2025). --rate נבדק גם בשיעור אחר.
  סעיף 30(ב) / 41 (מע"מ): אפס = כחייב (תשומות מנוכות); פטור = אין ניכוי תשומות.
  סעיף 30(א)(5),(ג) + תקנה 12א: שיעור אפס לשירות לתושב חוץ (שחר: תושב חוץ — מחוץ לישראל ובלי עסקים/פעילות בישראל).
  סעיף 5(א)–(ה) לחוק אזור סחר חפשי באילת: יבוא/מכר/מקרקעין/שירותים.
  סעיף 11(א),(ב) לחוק אילת: זיכוי 10% מהכנסה מיגיעה אישית, תקרה: 2023 — 259,800 ; 2024–2027 — 268,560 ; 2022 — 246,840 (לא נתמכת בנתונים).
  סעיף 121(ב)(1) לפקודה (2026): 84,120 10% / 120,720 14% / 228,000 20% / 301,200 31% / 560,280 35% / 47%.
  סעיף 31א(ב) מע"מ + 49כב(א)(1) מיסוי מקרקעין: תקרת השווי = הגבוה מבין 150%×(שווי נמכרת − זכויות נוספות), דירת 120 מ"ר, דירה ב-150% משטח (עד 200 מ"ר), בתוספת שכירות/הוצאות.
הרצה:  python3 -m pytest skills/israeli-tax-solver/tests/domains/test_vat-special_calc.py -q
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import calc  # noqa: E402

CALC = ROOT / "scripts" / "calc.py"


def cli(*args):
    r = subprocess.run([sys.executable, str(CALC), "--json", "vat-special", *args], capture_output=True, text=True, timeout=30)
    return r


def cli_json(*args):
    r = cli(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# ── סעיפים 2, 30(ב), 41: חייב / אפס / פטור ─────────────────────────────
def test_treatment_rate_17_hand_calc():
    # סעיף 2 + 30(ב) + 41: מחיר 250,000, תשומות 20,000, שיעור 17%: חייב 42,500−20,000 = 22,500 ; אפס −20,000 ; פטור 0
    c = calc.vat_treatment_calc(250000, 20000, 0.17)["cats"]
    assert c["taxable"]["net_vat"] == pytest.approx(22500)
    assert c["zero"]["net_vat"] == -20000 and c["zero"]["deductible_input"] == 20000   # 30(ב)
    assert c["exempt"]["net_vat"] == 0 and c["exempt"]["deductible_input"] == 0         # 41
    assert c["exempt"]["output_vat"] == 0 and c["zero"]["output_vat"] == 0


def test_treatment_zero_inputs_all_zero():
    # סעיפים 2, 30, 41: מחיר 0 ותשומות 0 — כל הקטגוריות 0
    c = calc.vat_treatment_calc(0, 0, 0.18)
    assert all(v["net_vat"] == 0 for k, v in c["cats"].items() if k in ("taxable", "zero", "exempt"))
    assert c["cats"]["cost_of_exempt_vs_zero"] == 0


def test_treatment_refund_position_when_inputs_exceed_output():
    # סעיף 2 + 39(עודף): מחיר 10,000, תשומות 5,000, 18%: חייב 1,800−5,000 = −3,200 (עודף תשומות)
    c = calc.vat_treatment_calc(10000, 5000, 0.18)["cats"]
    assert c["taxable"]["net_vat"] == pytest.approx(-3200)
    # עלות הפטור מול אפס = התשומות שאינן מנוכות (41 מול 30(ב))
    assert calc.vat_treatment_calc(10000, 5000, 0.18)["cats"]["cost_of_exempt_vs_zero"] == 5000


def test_treatment_cli_default_rate_is_18_and_explicit_rate_overrides():
    # סעיף 2: מ-1.1.2025 — 18%: מחיר 1,000 → מס עסקאות 180 ; עם --rate 0.17 → 170
    r = cli_json("--mode", "treatment", "--net", "1000", "--input-vat", "0")["cats"]
    assert r["taxable"]["output_vat"] == pytest.approx(180)
    r = cli_json("--mode", "treatment", "--net", "1000", "--input-vat", "0", "--rate", "0.17")["cats"]
    assert r["taxable"]["output_vat"] == pytest.approx(170)


def test_treatment_cli_rejects_negative_and_missing_inputs():
    # קלט שלילי/חסר — אין לחשב (סעיף 2: מחיר העסקה אינו שלילי)
    assert cli("--mode", "treatment", "--net", "-100", "--input-vat", "0").returncode != 0
    assert cli("--mode", "treatment", "--net", "100", "--input-vat", "-1").returncode != 0
    assert cli("--mode", "treatment", "--net", "100").returncode != 0


# ── סעיף 30(א)(5),(ג) + תקנה 12א: שיעור אפס לשירות ───────────────────────
CLEAN = dict(nonres=True, abroad=True, il_activity=False, dual=False, customs_value=None, il_property=False,
             reg12a_b=None, visiting=False, excluded=False)


def zs(**kw):
    a = dict(CLEAN)
    a.update(kw)
    return calc.zero_service_calc(**a)


@pytest.mark.parametrize("field,val", [
    ("nonres", False),          # 30(א)(5): לקוח שאינו תושב חוץ
    ("abroad", False),          # 30(ג): תושב חוץ רק כשהוא נמצא מחוץ לישראל
    ("il_activity", True),      # 30(ג): ובלי עסקים/פעילות בישראל
    ("visiting", True),         # תקנה 12א(ג): שירות לתושב חוץ בשהותו בישראל
    ("excluded", True),         # 30(א)(5) רישה: שירות שהוחרג בידי שר האוצר
])
def test_zero_service_single_failed_condition_denies(field, val):
    r = zs(**{field: val})
    assert r["status"] == "no" and len(r["fails"]) == 1


def test_zero_service_dual_beneficiary_needs_customs_value():
    # 30(א)(5) סיפא: מוטב כפול — אפס רק אם התמורה חלק מערך הטובין (129–133ט לפקודת המכס)
    assert zs(dual=True, customs_value=True)["status"] == "yes"
    assert zs(dual=True, customs_value=False)["status"] == "no"
    r = zs(dual=True, customs_value=None)
    assert r["status"] == "unknown" and any("--customs-value" in m for m in r["missing"])


def test_zero_service_israeli_property_regulation_12a():
    # תקנה 12א(א),(ב): נכס בישראל — אין אפס, אלא אם ערך מכס או חריג 12א(ב)
    assert zs(il_property=True, reg12a_b=True)["status"] == "yes"
    assert zs(il_property=True, customs_value=True)["status"] == "yes"
    assert zs(il_property=True, reg12a_b=False, customs_value=False)["status"] == "no"
    assert zs(il_property=True, reg12a_b=False, customs_value=None)["status"] == "unknown"
    assert zs(il_property=False)["status"] == "yes"


def test_zero_service_failure_beats_missing_and_all_unknown():
    # עובדה שנכשלה קובעת גם כשאחרות חסרות; הכול לא ידוע — 7 שאלות ואין קביעה
    assert zs(abroad=False, dual=None, il_property=None)["status"] == "no"
    r = calc.zero_service_calc(*([None] * 9))
    assert r["status"] == "unknown" and len(r["missing"]) == 7 and not r["fails"]


# ── סעיף 5 לחוק אילת ──────────────────────────────────────────────────
def ev(kind, **f):
    return calc.eilat_vat_calc(kind, f)


def test_eilat_5a_import_is_exempt_not_zero_and_second_schedule_blocks():
    # 5(א): יבוא לצריכה באילת — פטור ; תוספת שנייה — אין ; לא לצריכה — אין
    r = ev("import", for_eilat_use=True, second_schedule=False)
    assert r["status"] == "yes" and r["result"] == "exempt" and r["ref"] == "5(א)"
    assert ev("import", for_eilat_use=True, second_schedule=True)["status"] == "no"
    assert ev("import", for_eilat_use=False, second_schedule=False)["status"] == "no"


def test_eilat_5b_sale_to_eilat_zero_conditions():
    # 5(ב): מוכר שאינו תושב, קונה עוסק תושב, לצורך עסק באילת, בלי חשבונית אפס בלי טובין → אפס (דינו כחייב — 30(ב))
    base = dict(seller_resident=False, buyer_resident=True, for_eilat_business=True, zero_invoice_misuse=False, second_schedule=False)
    assert ev("sale-to-eilat", **base)["result"] == "zero"
    for k, v in (("seller_resident", True), ("buyer_resident", False), ("for_eilat_business", False), ("zero_invoice_misuse", True)):
        assert ev("sale-to-eilat", **{**base, k: v})["status"] == "no", k


def test_eilat_5b_second_schedule_only_taxi_exception():
    # 5(ב) סיפא: תוספת שנייה מוחרגת — למעט מונית
    base = dict(seller_resident=False, buyer_resident=True, for_eilat_business=True, zero_invoice_misuse=False)
    assert ev("sale-to-eilat", **base, second_schedule=True, taxi=True)["result"] == "zero"
    assert ev("sale-to-eilat", **base, second_schedule=True, taxi=False)["status"] == "no"
    assert ev("sale-to-eilat", **base, second_schedule=None)["status"] == "unknown"
    assert ev("sale-to-eilat", **base, second_schedule=False, taxi=False)["result"] == "zero"   # מונית לא רלוונטית מחוץ לתוספת


def test_eilat_5b_taxi_unknown_should_be_unknown_not_denied():
    # 5(ב) סיפא: תוספת שנייה מוחרגת למעט מונית; כשלא ידוע אם מונית — אי אפשר לשלול אפס (חסרה עובדה)
    base = dict(seller_resident=False, buyer_resident=True, for_eilat_business=True, zero_invoice_misuse=False)
    assert ev("sale-to-eilat", **base, second_schedule=True, taxi=None)["status"] == "unknown"


def test_eilat_5c_sale_in_eilat_exempt():
    # 5(ג): מוכר עוסק תושב, הטובין באילת, לצריכה/שימוש בה, לא בתוספת שנייה → פטור
    base = dict(seller_resident=True, goods_in_eilat=True, for_eilat_use=True, second_schedule=False)
    assert ev("sale-in-eilat", **base)["result"] == "exempt"
    for k, v in (("seller_resident", False), ("goods_in_eilat", False), ("for_eilat_use", False), ("second_schedule", True)):
        assert ev("sale-in-eilat", **{**base, k: v})["status"] == "no", k


def test_eilat_5d_real_estate_and_association():
    # 5(ד): מקרקעין באילת — פטור ; איגוד — רק אם כל מקרקעיו באילת ; מקרקעין מחוץ לאילת — אין (גם כשחסרה עובדת איגוד)
    assert ev("real-estate", property_in_eilat=True, association=False)["result"] == "exempt"
    assert ev("real-estate", property_in_eilat=True, association=True, all_association_in_eilat=True)["result"] == "exempt"
    assert ev("real-estate", property_in_eilat=True, association=True, all_association_in_eilat=False)["status"] == "no"
    assert ev("real-estate", property_in_eilat=True, association=True, all_association_in_eilat=None)["status"] == "unknown"
    assert ev("real-estate", property_in_eilat=False, association=None)["status"] == "no"


def test_eilat_5e_services_event_and_sale_conditions():
    # 5(ה): נותן תושב + שירות באילת ; שירות לעסקת מכר — הנכס באילת ; לאירוע — האירוע באילת
    base = dict(provider_resident=True, service_in_eilat=True)
    assert ev("service", **base)["result"] == "exempt"
    assert ev("service", **{**base, "provider_resident": False})["status"] == "no"
    assert ev("service", **{**base, "service_in_eilat": False})["status"] == "no"
    assert ev("service", **base, relates_to="sale", subject_in_eilat=False)["status"] == "no"
    assert ev("service", **base, relates_to="event", subject_in_eilat=False)["status"] == "no"
    assert ev("service", **base, relates_to="event", subject_in_eilat=True)["result"] == "exempt"
    assert ev("service", **base, relates_to="sale", subject_in_eilat=None)["status"] == "unknown"


# ── סעיף 11 לחוק אילת: זיכוי ───────────────────────────────────────────
@pytest.mark.parametrize("year,ceiling", [(2023, 259800), (2024, 268560), (2025, 268560), (2026, 268560), (2027, 268560)])
def test_eilat_credit_ceiling_by_year(year, ceiling):
    # 11(א): הכנסה 400,000 > כל תקרה → הכנסה זכאית = התקרה, זיכוי 10% ממנה (מס על ההכנסה כשכבה עליונה גבוה מכך)
    r = calc.eilat_credit_calc(year, 400000, 0.0, 12, None, None)
    assert r["eligible_income"] == ceiling and r["credit"] == pytest.approx(ceiling * 0.10)


def test_eilat_credit_exactly_at_ceiling_and_one_shekel_over():
    # 11(א) 2026: הכנסה = 268,560 → 26,856 ; 268,561 → עדיין 26,856 (התקרה גוזרת)
    assert calc.eilat_credit_calc(2026, 268560, 0.0, 12, None, None)["credit"] == pytest.approx(26856)
    assert calc.eilat_credit_calc(2026, 268561, 0.0, 12, None, None)["credit"] == pytest.approx(26856)
    assert calc.eilat_credit_calc(2026, 268559, 0.0, 12, None, None)["credit"] == pytest.approx(26855.9)


def test_eilat_credit_zero_income_and_stacking_on_other_income():
    # 11(א): אין הכנסה מאילת → 0 ; מס על שכבה עליונה: אחרת 250,000 + אילת 100,000 → שכבה 250,000–350,000:
    #   51,200×31% + 48,800×35% = 15,872 + 17,080 = 32,952 ; הזיכוי 10,000 (10% < המס)
    assert calc.eilat_credit_calc(2026, 0, 0.0, 12, None, None)["credit"] == 0
    r = calc.eilat_credit_calc(2026, 100000, 250000, 12, None, None)
    assert r["cap_tax_top_layer"] == pytest.approx(32952) and r["credit"] == pytest.approx(10000)
    # הכנסה אחרת מעל 560,280 → כל ההכנסה מאילת ב-47%
    assert calc.eilat_credit_calc(2026, 100000, 600000, 12, None, None)["cap_tax_top_layer"] == pytest.approx(47000)


def test_eilat_credit_tax_cap_at_first_bracket():
    # 11(א) סיפא: לא יותר מהמס על ההכנסה בשכבה הגבוהה: הכנסה 10,000 → מס 10% = 1,000 = זיכוי 10% (שוויון)
    r = calc.eilat_credit_calc(2026, 10000, 0.0, 12, None, None)
    assert r["cap_tax_top_layer"] == pytest.approx(1000) and r["credit"] == pytest.approx(1000)


def test_eilat_credit_partial_year_11b():
    # 11(ב): חלק משנה — זכאי רק אם 12 חודשים רצופים: 6 חודשים בלי עובדה → לא ידוע ; לא רצופים → אין ; רצופים → 10%
    r = calc.eilat_credit_calc(2026, 100000, 0.0, 6, None, None)
    assert r["eligible"] is None and r["credit"] == 0 and r["missing"]
    r = calc.eilat_credit_calc(2026, 100000, 0.0, 6, False, None)
    assert r["eligible"] is False and r["credit"] == 0
    r = calc.eilat_credit_calc(2026, 100000, 0.0, 6, True, None)
    assert r["credit"] == pytest.approx(10000)
    # --full-year=False עם 12 חודשים נחשב חלקי
    assert calc.eilat_credit_calc(2026, 100000, 0.0, 12, None, False)["eligible"] is None
    # 12 חודשים מלאים — אין צורך בעובדת 12 רצופים
    assert calc.eilat_credit_calc(2026, 100000, 0.0, 12, None, None)["eligible"] is True


def test_eilat_credit_unsupported_years_fail_loudly():
    # אין תקרה בנתונים לשנים שמחוץ ל-2023–2027 — שגיאה ולא ניחוש
    for y in ("2022", "2028"):
        assert cli("--mode", "eilat-credit", "--eilat-income", "1", "--year", y).returncode != 0
    assert cli("--mode", "eilat-credit", "--eilat-income", "-5", "--year", "2026").returncode != 0


# ── סעיף 31א(ב) מע"מ + 49כב(א)(1) מיסוי מקרקעין ───────────────────────────
@pytest.mark.parametrize("price,ceiling,zero,taxable,vat", [
    (1_450_000, 1_450_000, 1_450_000, 0, 0),             # מחיר = תקרה → הכול אפס
    (1_450_001, 1_450_000, 1_450_000, 1, 0.18),          # שקל מעל התקרה → 1×18%
    (0, 1_450_000, 0, 0, 0),                              # מחיר 0
    (500_000, 0, 0, 500_000, 90_000),                     # תקרה 0 → הכול חייב: 500,000×18%
    (2_000_000, 1_500_000, 1_500_000, 500_000, 90_000),
])
def test_redevelopment_boundaries(price, ceiling, zero, taxable, vat):
    # 31א(ב): המס על החלק עד תקרת השווי — אפס; העודף — בשיעור 18%
    r = calc.redevelopment_zero_calc(price, ceiling, 0.18)
    assert r["zero_part"] == zero and r["taxable_part"] == taxable and r["vat"] == pytest.approx(vat)


def test_redevelopment_other_rate():
    # סעיף 2: עודף 500,000 בשיעור 17% = 85,000
    assert calc.redevelopment_zero_calc(2_000_000, 1_500_000, 0.17)["vat"] == pytest.approx(85000)


def test_redevelopment_ceiling_picks_highest_limb_plus_additions():
    # 49כב(א)(1): הגבוה מבין (1) 150%×(שווי−זכויות נוספות) (2) דירת 120 מ"ר (3) דירה ב-150% שטח; + שכירות/הוצאות
    # (1) 1.5×(2,000,000−0)=3,000,000 מול 1,000,000 ו-1,500,000 → 3,000,000
    assert calc.redevelopment_ceiling(2_000_000, 0, 1_000_000, 1_500_000, 0) == pytest.approx(3_000_000)
    # (2) 1.5×(500,000−100,000)=600,000 ; 120 מ"ר: 900,000 ; 150%: 800,000 → 900,000 + 30,000 = 930,000
    c = calc.redevelopment_ceiling(500_000, 100_000, 900_000, 800_000, 30_000)
    assert c == pytest.approx(930_000)
    # (3) 1.5×(400,000−0)=600,000 ; 700,000 ; 1,100,000 → 1,100,000
    assert calc.redevelopment_ceiling(400_000, 0, 700_000, 1_100_000, 0) == pytest.approx(1_100_000)
    # זכויות נוספות גדולות משווי הנמכרת — ענף (1) שלילי ואינו גובר: max(−150,000 ; 200,000 ; 100,000) = 200,000
    assert calc.redevelopment_ceiling(100_000, 200_000, 200_000, 100_000, 0) == pytest.approx(200_000)
    # נתון חסר → None (לא מנחשים)
    assert calc.redevelopment_ceiling(None, 0, 1, 1, 0) is None
    assert calc.redevelopment_ceiling(1, 0, None, 1, 0) is None


def test_redevelopment_cli_full_path_and_errors():
    # מחיר 1,000,000 ; תקרה 930,000 (חישוב לעיל) → עודף 70,000 × 18% = 12,600
    r = cli_json("--mode", "redevelopment", "--price", "1000000", "--sold-unit-value", "500000", "--added-rights-value", "100000",
                 "--unit120-value", "900000", "--unit150-value", "800000", "--ceiling-additions", "30000")
    assert r["ceiling"] == pytest.approx(930000) and r["taxable_part"] == pytest.approx(70000) and r["vat"] == pytest.approx(12600)
    assert cli("--mode", "redevelopment", "--price", "1000").returncode != 0               # אין תקרה
    assert cli("--mode", "redevelopment", "--value-ceiling", "1000").returncode != 0       # אין מחיר
    assert cli("--mode", "redevelopment", "--price", "-1", "--value-ceiling", "1000").returncode != 0
