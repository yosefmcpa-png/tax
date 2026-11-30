"""
v10 — נקודות זיכוי, תרומות (46), זיכוי עקיף (126(ג)–(ה)), שבח לינארי לפי חודשים, זכאות פנסיה (47/45א),
והזדמנויות ילדים/תרומות. כל ערך צפוי מחושב כאן ביד מנוסח הסעיף (lookup.py), לא דרך calc.py.
הרצה:  python -m pytest skills/israeli-tax-solver/tests -q
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import opportunities  # noqa: E402

CP = 2904   # 33א: "בשנים 2024–2027, 2,904 ש״ח"


def raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), *args], capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = raw("--json", *args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def out(*args) -> str:
    r = raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return r.stdout


def tax2026(x, points=2.25):
    """121 (מדרגות 2026) פחות נקודות זיכוי — חישוב ידני."""
    b = [(84120, .10), (120720, .14), (228000, .20), (301200, .31), (560280, .35), (float("inf"), .47)]
    t, prev = 0.0, 0.0
    for top, r in b:
        if x > prev:
            t += (min(x, top) - prev) * r
        prev = top
    return max(0.0, t - points * CP)


# ── 1. נקודות זיכוי ─────────────────────────────────────────────────────
def test_cp_mother_children_degree():
    # 34 (2) + 36 (1/4) + 36א (1/2) + 66(ג)(4)(א): גיל 0 → 2.5, גיל 2 → 4.5, גיל 6 → 2, גיל 18 → 0.5
    # + 40ג(א)–(ג): תואר ראשון שהסתיים 2024, 3 שנות לימוד → נקודה ב-2025–2027
    r = run("credit-points", "--resident", "--woman", "--parent", "mother", "--child", "2026", "--child", "2024",
            "--child", "2020", "--child", "2008", "--degree", "first", "--degree-end-year", "2024", "--study-years", "3")
    expected = 2 + .25 + .5 + 2.5 + 4.5 + 2 + .5 + 1          # 13.25
    assert r["total_points"] == pytest.approx(expected)
    assert r["total_value"] == pytest.approx(expected * CP)  # 38,478
    assert r["labor_only_points"] == pytest.approx(9.5)      # 66(ג)(4): כנגד יגיעה אישית בלבד


def test_cp_father_scale():
    # 66(ג)(5): גיל 0 → 2.5; 1 → 4.5; 3 → 3.5; 4 → 2.5; 6 → 1; 17 → 1; 18 → אין
    r = run("credit-points", "--resident", "--parent", "father",
            *sum([["--child", str(y)] for y in (2026, 2025, 2023, 2022, 2020, 2009, 2008)], []))
    assert r["total_points"] == pytest.approx(2.25 + 2.5 + 4.5 + 3.5 + 2.5 + 1 + 1 + 0)


def test_cp_single_parent_separated_and_one_parent_child():
    # 40(ב)(1): ילד בן 11 → 2; 40(ב)(2) הורים החיים בנפרד → +1
    r = run("credit-points", "--resident", "--parent", "father", "--family", "single-custodial", "--child", "2015", "--separated")
    assert r["total_points"] == pytest.approx(2.25 + 2 + 1)
    # 40(ב)(1ב): ילד להורה אחד → +1
    r = run("credit-points", "--resident", "--parent", "mother", "--woman", "--family", "single-custodial", "--child", "2015",
            "--one-parent-child")
    assert r["total_points"] == pytest.approx(2.75 + 2 + 1)
    assert raw("credit-points", "--resident", "--parent", "mother", "--family", "single-custodial", "--child", "2015",
               "--one-parent-child", "--separated").returncode != 0


def test_cp_single_parent_asks_when_status_missing():
    s = out("credit-points", "--resident", "--parent", "mother", "--family", "single-custodial", "--child", "2015")
    assert "--one-parent-child" in s and "--separated" in s


def test_cp_noncustodial_support_share():
    # 40(ב)(1א) לוח האב: גיל 11 → 1; 40(ב)(2): חלק 50% בכלכלה → 0.5
    r = run("credit-points", "--resident", "--parent", "father", "--family", "single-noncustodial", "--child", "2015",
            "--support-share", "0.5")
    assert r["total_points"] == pytest.approx(2.25 + 1 + .5)


def test_cp_oleh_from_2022_schedule():
    # 35(א)(1),(1א): עלה 10.3.2025 (חודש העלייה = חודש 1). 2026: ינואר–פברואר = חודשים 11–12 (1/12),
    # מרץ–דצמבר = חודשים 13–22 (1/4)
    r = run("credit-points", "--resident", "--aliyah-date", "2025-03-10")
    assert r["total_points"] == pytest.approx(2.25 + 2 / 12 + 10 / 4)


def test_cp_oleh_before_2022_schedule():
    # 35(א)(1)–(3) לעולה לפני 2022: עלה 1.5.2020; 2021: ינואר–אוקטובר = חודשים 9–18 (1/4), נובמבר–דצמבר = 19–20 (1/6)
    r = run("credit-points", "--year", "2025", "--aliyah-date", "2020-05-01")
    # 2025: חודשים 57–68 — אחרי 42 החודשים → 0
    assert r["total_points"] == 0
    import calc  # noqa: E402
    pts, _ = calc.oleh_points(date(2020, 5, 1), 2021)
    assert pts == pytest.approx(10 / 4 + 2 / 6)


def test_cp_returning_resident_outside_definition():
    # 35(ד) "תושב חוזר" — רק מי ששב 16.5.2010–30.9.2012
    r = run("credit-points", "--resident", "--returning-date", "2019-01-01")
    assert r["total_points"] == pytest.approx(2.25)
    assert any("16.5.2010" in q for q in r["questions"])


def test_cp_discharged_soldier():
    # 39א: 36 החודשים שאחרי חודש השחרור (אוגוסט 2024) = ספטמבר 2024–אוגוסט 2027
    r = run("credit-points", "--discharge-date", "2024-08-15", "--service-months", "32")
    assert r["total_points"] == pytest.approx(12 / 6)                       # 23+ חודשים (גבר) → 1/6 לחודש
    r = run("credit-points", "--year", "2027", "--discharge-date", "2024-08-15", "--service-months", "32")
    assert r["total_points"] == pytest.approx(8 / 6)                        # ינואר–אוגוסט 2027
    r = run("credit-points", "--woman", "--discharge-date", "2024-08-15", "--service-months", "21")
    assert r["total_points"] == pytest.approx(.5 + 12 / 12)                 # אישה < 22 חודשים → 1/12
    assert raw("credit-points", "--discharge-date", "2024-08-15").returncode != 0   # חובה --service-months


def test_cp_reservist():
    # 39ב(א) הוראת שעה 2026–2027: 50+ ימים → 1, ועוד 1/4 לכל 5 ימים מעבר ל-50: 57 → 1.25
    assert run("credit-points", "--reserve-days", "57")["total_points"] == pytest.approx(1.25)
    assert run("credit-points", "--reserve-days", "35")["total_points"] == pytest.approx(.5)
    # קבוע (שנת 2025): 20+ → 3/4 + 1/4 לכל 5 ימים: 25 → 1.0
    assert run("credit-points", "--year", "2025", "--reserve-days", "25")["total_points"] == pytest.approx(1.0)


def test_cp_spouse_support_requires_calc_mode():
    # 37 — נקודה; בחישוב נפרד 1/2 בלבד (66(ג)(2))
    assert raw("credit-points", "--spouse-support").returncode != 0
    assert run("credit-points", "--spouse-support", "--calc", "separate")["total_points"] == pytest.approx(.5)
    assert run("credit-points", "--spouse-support", "--calc", "joint")["total_points"] == pytest.approx(1)


def test_cp_disabled_child_and_degree_2014_2022():
    # 45(א): 2 נקודות לילד; 40ג(ב) נוסח 2014–2022: שנה אחת (השנה שלאחר הסיום)
    assert run("credit-points", "--disabled-children", "1")["total_points"] == pytest.approx(2)
    assert run("credit-points", "--year", "2023", "--degree", "first", "--degree-end-year", "2022")["total_points"] == 1
    assert run("credit-points", "--year", "2024", "--degree", "first", "--degree-end-year", "2022")["total_points"] == 0


# ── 2. תרומות (46) ──────────────────────────────────────────────────────
def test_donation_cap_30pct_and_tax_limit():
    # 46(א): תקרה = הנמוך מ-30% × 100,000 ו-10,354,816 → 30,000; זיכוי 35% = 10,500; עודף 20,000 ל-3 שנים
    r = run("donation", "--donations", "50000", "--taxable-income", "100000", "--credit-points", "2.25")
    assert r["cap"] == pytest.approx(30000) and r["credit"] == pytest.approx(10500)
    assert r["carryforward"] == pytest.approx(20000)
    assert r["credit_used"] == pytest.approx(tax2026(100000))              # 4,101.2 — אין החזר מעבר למס


def test_donation_minimum_207():
    # 46(א): "סכום העולה על ... 207 ש״ח" (2024–2027)
    assert run("donation", "--donations", "207", "--taxable-income", "100000")["credit"] == 0
    assert run("donation", "--donations", "208", "--taxable-income", "100000")["credit"] == pytest.approx(208 * .35)
    # 2023: 200
    assert run("donation", "--year", "2023", "--donations", "201", "--taxable-income", "100000")["credit"] == pytest.approx(201 * .35)


def test_donation_company_rate_and_carry():
    # 46(א): חבר בני אדם — בשיעור 126(א) = 23%
    assert run("donation", "--company", "--donations", "10000", "--taxable-income", "1000000")["credit"] == pytest.approx(2300)
    # עודף מועבר בתוך התקרה: 10,000 השנה + 20,000 מהעודף (תקרה 30,000) → 30,000 × 35%
    r = run("donation", "--donations", "10000", "--carried", "30000", "--taxable-income", "100000")
    assert r["credit"] == pytest.approx(10500) and r["carried_unused"] == pytest.approx(10000)


def test_annual_applies_donation_cap(tmp_path):
    # L8: annual — תרומות 120,000 על הכנסה 300,000 → מוכרות 90,000 (30%) → זיכוי 31,500 (לא 42,000)
    f = tmp_path / "a.json"
    f.write_text(json.dumps({"year": 2026, "salary": 300000, "donations": 120000, "credit_points": 2.25}))
    r = run("annual", "--input", str(f))
    assert r["total_tax"] == pytest.approx(tax2026(300000) - 31500)        # 50,778 − 31,500 = 19,278


# ── 3. זיכוי עקיף 126(ג)–(ה) ────────────────────────────────────────────
def test_ftc_indirect_golden_i12():
    # 126(ג): דיבידנד מגולם 100,000 + 20,000 = 120,000 × 23% = 27,600; 126(ד) זיכוי 20,000 → 7,600
    r = run("ftc", "--mode", "company-indirect", "--dividend", "100000", "--underlying-tax", "20000", "--holding", "0.3")
    assert r["indirect"]["net_il_tax"] == pytest.approx(7600)
    assert r["direct"]["net_il_tax"] == pytest.approx(23000) and r["best"] == "indirect"
    s = out("ftc", "--mode", "company-indirect", "--dividend", "100000", "--underlying-tax", "20000", "--holding", "0.3")
    assert "דוגמה מחושבת" in s and "7,600" in s


def test_ftc_indirect_prorata_and_withholding():
    # ייחוס יחסי: רווח 200,000, מס 40,000, אחרי מס 160,000; דיבידנד 80,000 → מס מיוחס 20,000
    r = run("ftc", "--mode", "company-indirect", "--dividend", "80000", "--sub-profit", "200000", "--sub-tax", "40000",
            "--holding", "0.5")
    assert r["underlying_tax"] == pytest.approx(20000)
    assert r["indirect"]["net_il_tax"] == pytest.approx(100000 * .23 - 20000)   # 3,000
    # עם ניכוי במקור: 850,000 + 150,000 = 1,000,000 × 23% = 230,000 − (150,000 + 42,500) = 37,500
    r = run("ftc", "--mode", "company-indirect", "--dividend", "850000", "--underlying-tax", "150000",
            "--withholding", "42500", "--holding", "1")
    assert r["indirect"]["net_il_tax"] == pytest.approx(37500)
    assert r["direct"]["net_il_tax"] == pytest.approx(850000 * .23 - 42500)     # 153,000


def test_ftc_indirect_cap_no_carryforward_and_holding_test():
    # 126(ה): הזיכוי לא יעלה על המס (150,000 × 23% = 34,500); העודף 25,500 אובד (205א אינו חל)
    r = run("ftc", "--mode", "company-indirect", "--dividend", "100000", "--underlying-tax", "50000",
            "--withholding", "10000", "--holding", "0.25")
    assert r["indirect"]["net_il_tax"] == 0 and r["indirect"]["lost_credit"] == pytest.approx(25500)
    # "החברה הנישומה" — 25% לפחות
    assert raw("ftc", "--mode", "company-indirect", "--dividend", "100000", "--underlying-tax", "1", "--holding", "0.2").returncode != 0


# ── 4. שבח — לינארי מוטב לפי חודשים / ימים ──────────────────────────────
SHEVACH = ["shevach", "--sale-price", "2500000", "--purchase-price", "1600000", "--purchase-date", "2008-01-01",
           "--sale-date", "2026-01-01", "--linear-exempt", "--no-auto-cpi"]


def test_shevach_linear_exempt_by_months_golden_i16():
    # 47 "שבח ריאלי עד יום המעבר": 72/216 פטור; 48א(ב2)(1)(ב): 900,000 × 144/216 × 25% = 150,000
    r = run(*SHEVACH, "--by-months")
    assert r["tax"] == pytest.approx(150000) and r["unit"] == "months"
    assert [p["days"] for p in r["periods"]] == [72, 144]


def test_shevach_linear_exempt_by_days_consistent():
    # ימים: 1.1.2008→1.1.2014 = 2,192; 1.1.2008→1.1.2026 = 6,575; החלקים מסתכמים לכלל התקופה
    r = run(*SHEVACH)
    assert sum(p["days"] for p in r["periods"]) == 6575
    assert r["tax"] == pytest.approx(900000 * (6575 - 2192) / 6575 * .25)
    assert "שיטת החלוקה: לפי ימים" in out(*SHEVACH)


def test_shevach_regular_by_months():
    # 47/48א(ב1): 1.1.2000→7.11.2001 = 22 חודשים (47%), →1.1.2012 = 122 (20%), →1.1.2020 = 96 (25%); סה"כ 240
    r = run("shevach", "--sale-price", "2000000", "--purchase-price", "1000000", "--purchase-date", "2000-01-01",
            "--sale-date", "2020-01-01", "--no-auto-cpi", "--by-months")
    assert r["tax"] == pytest.approx(1e6 * (22 / 240 * .47 + 122 / 240 * .20 + 96 / 240 * .25))


def test_shevach_linear_exempt_purchase_after_cutoff_warns():
    # 48א(ב2) — רק לדירה "שיום רכישתה היה לפני יום המעבר"
    s = out("shevach", "--sale-price", "2000000", "--purchase-price", "1500000", "--purchase-date", "2015-01-01",
            "--sale-date", "2026-01-01", "--linear-exempt", "--no-auto-cpi")
    assert "לפני יום המעבר" in s


# ── 5. פנסיה — עמית מוטב (47(א)(7)) ושכבות ──────────────────────────────
def test_pension_not_mutav():
    # M5: 5,000 < 26,436 (16% מהשכר הממוצע 2026) → לא עמית מוטב: 47(ב)(1) 7% ניכוי / 45א(ד) 5% זיכוי.
    # הסדר המיטיב: זיכוי 35% × 5,000 = 1,750 (5% × 100,000 = 5,000 ≥ ההפקדה)
    r = run("pension", "--income", "100000", "--deposit", "5000")
    assert r["mutav"] is False
    assert r["saving"] == pytest.approx(1750)


def test_pension_mutav_full():
    # 47(ב1)(1) 11% × 116,400 = 12,804; 47(ב1)(2) 7%+4% × 116,400 = 12,804; 45א(ה)(2)(ב)(1) 5% × 232,800 = 11,640;
    # 45א(ו) 0.5% × 232,800 = 1,164 → ניכוי 25,608, זיכוי 35% × 12,804 = 4,481.4
    r = run("pension", "--income", "300000", "--deposit", "38412")
    assert r["mutav"] is True and r["deduction"] == pytest.approx(25608) and r["credit"] == pytest.approx(4481.4)
    assert r["saving"] == pytest.approx(tax2026(300000) - (tax2026(300000 - 25608) - 4481.4))


def test_pension_layer2_requires_deposit_above_16pct():
    # 47(ב1)(2): "לא יינתן ניכוי לפי פסקה זו בשל סכומים ... שסכומם אינו עולה על 16% מהשכר הממוצע" (26,436)
    r = run("pension", "--income", "300000", "--deposit", "26436")      # = הסף: עמית מוטב, אבל אין שכבה 2
    assert r["mutav"] is True and r["deduction"] == pytest.approx(12804)
    r = run("pension", "--income", "300000", "--deposit", "26437")      # מעל הסף: היתרה 829 → 7%
    assert r["deduction"] == pytest.approx(12804 + 829)


def test_pension_disability_flag_removes_45f():
    # 45א(ו): רק למי שלא נוכה לו ביטוח אובדן כושר לפי 32(14)(ב)
    r = run("pension", "--income", "300000", "--deposit", "38412", "--disability-deducted")
    assert r["credit"] == pytest.approx(11640 * .35)


# ── 6. מנוע ההזדמנויות — ילדים ותרומות ─────────────────────────────────
def test_opportunities_child_points_and_donations_share_tax_room():
    # אם, שכר 150,000: מס אחרי 2.25 נקודות = 12,858. ילדים 2025 (גיל 1 → 4.5) ו-2020 (גיל 6 → 2) = 6.5 × 2,904
    # = 18,876 → מוגבל ל-12,858; התרומות (35% × 20,000) — אין מס שנותר → 0
    p = {"gender": "f", "salary_annual": 150000, "children_birth_years": [2025, 2020], "child_points_claimed": False,
         "donations_annual": 20000}
    O = opportunities.scan(p, date(2026, 11, 29))
    kids = [o for o in O if o["key"] == "child_points"][0]
    don = [o for o in O if o["key"] == "donations"][0]
    assert kids["value"] == round(tax2026(150000)) == 12858
    assert don["value"] == 0
    total, _ = opportunities.best_consistent(O)
    assert total <= tax2026(150000) + 1


def test_opportunities_child_points_only_when_fields_present():
    base = {"salary_annual": 400000, "children_birth_years": [2020]}
    assert not [o for o in opportunities.scan(base, date(2026, 11, 29)) if o["key"] == "child_points"]   # לא צוין claimed
    no_gender = [o for o in opportunities.scan({**base, "child_points_claimed": False}, date(2026, 11, 29))
                 if o["key"] == "child_points"]
    assert no_gender and no_gender[0]["value"] == 0                        # שואל על מין ההורה, לא מנחש
    father = [o for o in opportunities.scan({**base, "child_points_claimed": False, "gender": "m"}, date(2026, 11, 29))
              if o["key"] == "child_points"][0]
    assert father["value"] == 1 * CP                                       # 66(ג)(5)(ג): גיל 6 → 1


def test_opportunities_donation_cap_applied():
    # 46(א): תרומות 50,000 על הכנסה 100,000 → מוכרות 30,000 → 10,500, ומוגבל במס 4,101
    p = {"salary_annual": 100000, "donations_annual": 50000}
    don = [o for o in opportunities.scan(p, date(2026, 11, 29)) if o["key"] == "donations"][0]
    assert don["value"] == round(tax2026(100000))
