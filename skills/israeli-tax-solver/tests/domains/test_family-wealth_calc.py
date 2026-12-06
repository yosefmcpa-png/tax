"""
D25-F06 — מבקר מחשבונים: משפחה ועושר — מתנות, ירושות ורכוש משותף (family-transfer).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py: ordinance 97/88; realestate 4, 4א, 9(ג1ג)/(ג1ו), 26, 29, 37, 46, 49ו, 62;
purchase_tax_regs 1, 2, 20, 21), לא דרך calc.py.
מדרגות 9(ג1ג)(3) לדירה יחידה (נקוב 2025–2027): 0% עד 1,978,745 · 3.5% עד 2,347,040 · 5% עד 6,055,070 · 8% עד 20,183,565 · 10% מעל.
(ג1ו)(1) דירה נוספת (הוארך עד 31.12.2026): 8% עד 6,055,070, 10% מעל.  (ג1ג)(1) דירה נוספת מ-2027: 5% עד 1,465,800 · 6% עד 4,397,380 · 7% עד 6,055,070.
תקנה 20: שליש ממס הרכישה הרגיל.  תקנה 21: פטור לבן זוג בדירת מגורים ללא תמורה, המתגורר עמו.  תקנה 2(1): 6% שאינה דירה.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
A = pytest.approx


def _raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "family-transfer", *args],
                          capture_output=True, text=True, timeout=30)


def ft(*args):
    r = _raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def gift_re(relation, value, apt="single", date_="2026-06-01", extra=()):
    return ft("--asset", "real-estate", "--mode", "gift", "--relation", relation, "--date", date_, "--value", str(value),
              "--apt-type", apt, "--donor-individual", "--no-consideration", "--no-divorce-judgment", *extra)


def single_tax(v):
    """9(ג1ג)(3) — חישוב ידני."""
    br = [(1_978_745, 0.0), (2_347_040, 0.035), (6_055_070, 0.05), (20_183_565, 0.08), (float("inf"), 0.10)]
    t, lo = 0.0, 0.0
    for hi, rate in br:
        if v > lo:
            t += (min(v, hi) - lo) * rate
        lo = hi
    return t


# ── מס רכישה — תקנה 20 (שליש) על מדרגות 9(ג1ג)(3) ──────────────────────────
def test_child_single_apt_third_of_regular():
    # 1,978,745 פטור; 368,295×3.5%=12,890.325; 652,960×5%=32,648 → 45,538.325; שליש = 15,179.4417  [תקנה 20; 9(ג1ג)(3)]
    r = gift_re("child", 3_000_000)
    assert r["purchase_tax"] == A(45_538.325 / 3, abs=0.01)
    assert r["shevach_exempt"] is True          # 62(א)


@pytest.mark.parametrize("v,expected_regular", [
    (1_978_745, 0.0),                           # גבול מדרגה ראשונה — עדיין 0
    (1_978_746, 0.035),                         # שקל אחד מעל — 3.5% = 0.035
    (2_347_040, 368_295 * 0.035),               # 12,890.325
    (6_055_070, 368_295 * 0.035 + 3_708_030 * 0.05),   # 198,291.825
])
def test_purchase_tax_bracket_boundaries(v, expected_regular):
    # תקנה 20 + 9(ג1ג)(3)(א)-(ג)
    assert gift_re("child", v)["purchase_tax"] == A(expected_regular / 3, abs=0.01)


def test_top_brackets_8_and_10_percent():
    # 9(ג1ג)(3)(ד),(ה): 25,000,000 → רגיל 198,291.825 + 14,128,495×8% + 4,816,435×10%
    v = 25_000_000
    exp = 198_291.825 + (20_183_565 - 6_055_070) * 0.08 + (v - 20_183_565) * 0.10
    assert gift_re("child", v)["purchase_tax"] == A(exp / 3, abs=0.01)


def test_zero_value_zero_tax():
    # ערך אפס — מס אפס (תקנה 20)
    assert gift_re("child", 0)["purchase_tax"] == A(0.0)


def test_negative_value_rejected():
    # קלט שלילי — נדחה על ידי הפרסר
    r = _raw("--asset", "real-estate", "--mode", "gift", "--relation", "child", "--value", "-1")
    assert r.returncode != 0


# ── תקנה 21 — בן זוג ──────────────────────────────────────────────────────
def test_spouse_cohabiting_dwelling_exempt():
    # תקנה 21: דירת מגורים, ללא תמורה, בן זוג המתגורר עמו — פטור
    r = gift_re("spouse", 3_000_000, extra=("--spouse-cohabiting",))
    assert r["purchase_tax"] == A(0.0)


def test_spouse_not_cohabiting_one_third():
    # בן זוג שאינו מתגורר עמו — תקנה 20: שליש
    r = gift_re("spouse", 3_000_000, extra=("--no-spouse-cohabiting",))
    assert r["purchase_tax"] == A(single_tax(3_000_000) / 3, abs=0.01)


def test_spouse_non_residential_no_reg21():
    # תקנה 21 רק בדירת מגורים; לא-דירה: 6% (תקנה 2(1)) → שליש = 2%  [תקנה 20]
    r = gift_re("spouse", 2_000_000, apt="non-residential", extra=("--spouse-cohabiting",))
    assert r["purchase_tax"] == A(2_000_000 * 0.06 / 3, abs=0.01)


# ── דירה נוספת — (ג1ו) עד 31.12.2026 ו-(ג1ג)(1) מ-2027 ─────────────────────
def test_additional_apt_2026_gove_g1vav():
    # (ג1ו)(1): 8% עד 6,055,070 → 3,000,000×8%=240,000; שליש=80,000
    assert gift_re("child", 3_000_000, apt="additional")["purchase_tax"] == A(80_000, abs=0.01)


def test_additional_apt_2026_above_threshold_10pct():
    # (ג1ו)(1)(ב): 6,055,070×8% + 944,930×10% = 484,405.6 + 94,493 = 578,898.6; שליש = 192,966.2
    assert gift_re("child", 7_000_000, apt="additional")["purchase_tax"] == A(578_898.6 / 3, abs=0.01)


def test_additional_apt_from_2027_reverts_g1gimel():
    # אחרי 31.12.2026 — (ג1ג)(1): 1,465,800×5%=73,290 + 1,534,200×6%=92,052 → 165,342; שליש = 55,114
    r = gift_re("child", 3_000_000, apt="additional", date_="2027-01-01")
    assert r["purchase_tax"] == A(165_342 / 3, abs=0.01)


# ── קרבה: רשימות שונות (97/88, 62, תקנה 1) ─────────────────────────────────
def test_grandparent_shevach_exempt_but_full_purchase_tax():
    # הורה הורה: קרוב ל-62 (סעיף 1 'קרוב'(2)) אך לא בתקנה 1 → מס רכישה מלא (תקנה 20 אינה חלה)
    r = gift_re("grandparent", 3_000_000)
    assert r["shevach_exempt"] is True
    assert r["purchase_tax"] == A(single_tax(3_000_000), abs=0.01)


def test_nephew_not_exempt_for_land_but_kin_for_97():
    # סעיף 1 'קרוב'(1)-(2): אחיין אינו מנוי → אינו בסעיף 1 'קרוב'(1)-(2) ל-62 → חייב בשבח; מס רכישה מלא
    r = gift_re("nephew", 3_000_000)
    assert r["kin_land_62"] is False and r["shevach_exempt"] is False
    assert r["purchase_tax"] == A(single_tax(3_000_000), abs=0.01)


@pytest.mark.parametrize("src,exempt", [("--sibling-source", True), ("--no-sibling-source", False)])
def test_sibling_62_proviso(src, exempt):
    # 62(א) סיפא: אח/אחות — רק לגבי זכות שהנותן קיבל מהורה/מהורי הורה בלא תמורה או בירושה
    r = gift_re("sibling", 3_000_000, extra=(src,))
    assert r["kin_land_62"] is exempt and r["shevach_exempt"] is exempt


@pytest.mark.parametrize("flag,kin", [("--former-spouse-6m", True), ("--no-former-spouse-6m", False)])
def test_ex_spouse_regulation_1_six_months(flag, kin):
    # תקנה 1 'קרוב': 'לרבות מי שהיה בן זוג במשך ששה חדשים שקדמו' ; 62(א)/סעיף 1: גרוש אינו בן זוג
    r = gift_re("ex-spouse", 3_000_000, extra=(flag,))
    assert r["kin_purchase_tax_regs"] is kin
    assert r["kin_land_62"] is False and r["shevach_exempt"] is False
    exp = single_tax(3_000_000) / (3 if kin else 1)
    assert r["purchase_tax"] == A(exp, abs=0.01)


def test_great_grandparent_not_kin_ordinance_88():
    # 88 'קרוב'(2): 'הורה, הורי הורה, צאצא' — הורה של סב אינו מנוי; צאצא (נין) מנוי
    assert ft("--asset", "other", "--mode", "gift", "--relation", "great-grandparent")["kin_ordinance_97"] is False
    assert ft("--asset", "other", "--mode", "gift", "--relation", "descendant")["kin_ordinance_97"] is True


# ── רציפות מחיר ויום רכישה ─────────────────────────────────────────────────
def test_exempt_gift_continuity_real_estate():
    # 62 פטורה → 29 סיפא + 37(1)(א): שווי ויום רכישה של הנותן
    r = gift_re("child", 3_000_000, extra=("--donor-cost", "800000", "--donor-acq-date", "2005-03-10"))
    assert r["recipient_cost"] == A(800_000) and str(r["recipient_acq_date"]).startswith("2005-03-10")


def test_taxable_gift_real_estate_cost_is_market_value_on_gift_date():
    # 29 רישא: שווי ביום קבלה; 37(1)(ד): יום הרכישה = יום קבלת המתנה
    r = gift_re("nephew", 3_000_000)
    assert r["recipient_cost"] == A(3_000_000) and str(r["recipient_acq_date"]).startswith("2026-06-01")


def test_divorce_judgment_4a_no_tax_and_continuity():
    # 4א: על פי פסק דין אגב גירושין — לא מכירה; אין מס רכישה; שווי/יום רכישה של המעביר
    r = ft("--asset", "real-estate", "--mode", "gift", "--relation", "ex-spouse", "--date", "2026-06-01", "--value", "3000000",
           "--divorce-judgment", "--donor-cost", "500000", "--donor-acq-date", "2001-01-01")
    assert r["shevach_exempt"] is True and r["purchase_tax"] == A(0.0)
    assert r["recipient_cost"] == A(500_000) and str(r["recipient_acq_date"]).startswith("2001-01-01")


# ── ירושה — גבול 1.4.1981 ──────────────────────────────────────────────────
@pytest.mark.parametrize("asset", ["real-estate", "other"])
def test_inheritance_is_not_a_sale(asset):
    # 4 לחוק מיסוי מקרקעין; 88 'מכירה' (למעט הורשה) — אין מס בירושה, גם למי שאינו קרוב
    r = ft("--asset", asset, "--mode", "inherit", "--relation", "other", "--date", "2026-01-01")
    if asset == "real-estate":
        assert r["shevach_exempt"] is True and r["purchase_tax"] == A(0.0)
    else:
        assert r["income_tax_exempt"] is True


def test_inheritance_death_31_3_1981_uses_value_at_death():
    # 26(א)(1): נפטר לפני 1.4.1981 → שווי ביום הפטירה (37(1)(ו): יום הפטירה)
    r = ft("--asset", "real-estate", "--mode", "inherit", "--relation", "child", "--date", "1981-03-31", "--value", "90000",
           "--donor-cost", "1", "--donor-acq-date", "1960-01-01")
    assert r["recipient_cost"] == A(90_000) and str(r["recipient_acq_date"]).startswith("1981-03-31")


def test_inheritance_death_1_4_1981_continuity():
    # 26(א)(2): ב-1.4.1981 או אחריו → כאילו מכר המוריש; 37(1)(ז)
    r = ft("--asset", "real-estate", "--mode", "inherit", "--relation", "child", "--date", "1981-04-01", "--value", "90000",
           "--donor-cost", "40000", "--donor-acq-date", "1960-01-01")
    assert r["recipient_cost"] == A(40_000) and str(r["recipient_acq_date"]).startswith("1960-01-01")


# ── 97(א)(5) — נכס הון אחר ─────────────────────────────────────────────────
@pytest.mark.parametrize("rel,flags,exempt", [
    ("child", ("--no-recipient-nonresident",), True),       # קרוב, תושב ישראל
    ("child", ("--recipient-nonresident",), False),         # תושב חוץ — אין פטור
    ("other", ("--no-recipient-nonresident", "--good-faith"), True),      # יחיד אחר, תום לב
    ("other", ("--no-recipient-nonresident", "--no-good-faith"), False),  # יחיד אחר, ללא שכנוע
    ("other", ("--recipient-nonresident", "--good-faith"), False),        # תושב חוץ גם בתום לב
])
def test_other_asset_97a5(rel, flags, exempt):
    # 97(א)(5): 'מתנה לקרוב וכן מתנה ליחיד אחר, אם שוכנע פקיד השומה... ובלבד שמקבל המתנה אינו תושב חוץ'
    r = ft("--asset", "other", "--mode", "gift", "--relation", rel, "--date", "2026-06-01", "--value", "100000", *flags)
    assert r["income_tax_exempt"] is exempt


def test_other_asset_exempt_continuity_88_original_price():
    # 88 'מחיר מקורי'(3)(ג)(II): יתרת המחיר המקורי של הנותן; יום רכישה — של הנותן
    r = ft("--asset", "other", "--mode", "gift", "--relation", "child", "--date", "2026-06-01", "--value", "100000",
           "--no-recipient-nonresident", "--donor-cost", "30000", "--donor-acq-date", "2010-05-05")
    assert r["recipient_cost"] == A(30_000) and str(r["recipient_acq_date"]).startswith("2010-05-05")


# ── 49ו ─────────────────────────────────────────────────────────────────────
def _d(s):
    return str(s)[:10]


def test_49u_not_resident_four_years():
    # 49ו(א)(1): 4 שנים מיום שנעשה בעלה
    r = gift_re("child", 3_000_000, extra=("--recipient-birth", "1990-01-01"))
    assert _d(r["earliest_49u_date"]) == "2030-06-01"


def test_49u_resident_three_years_from_living_start():
    # 49ו(א)(2): 3 שנים מיום שהחל לגור בה בהיותו בעלה
    r = gift_re("child", 3_000_000, extra=("--recipient-birth", "1990-01-01", "--lived-since", "2026-09-15"))
    assert _d(r["earliest_49u_date"]) == "2029-09-15"


def test_49u_minor_counts_from_age_18():
    # 49ו(ב): קיבל לפני גיל 18 — המניין מיום שמלאו לו 18: נולד 10.5.2015 → 18 ב-10.5.2033 → +4 = 10.5.2037
    r = gift_re("child", 3_000_000, extra=("--recipient-birth", "2015-05-10"))
    assert _d(r["earliest_49u_date"]) == "2037-05-10"


@pytest.mark.parametrize("birth,expected", [("2008-06-01", "2030-06-01"),   # בן 18 בדיוק ביום המתנה — לא קטין
                                              ("2008-06-02", "2030-06-02")])  # יום לפני גיל 18 — המניין מתחיל ב-2.6.2026
def test_49u_age_18_boundary(birth, expected):
    # 49ו(ב)
    r = gift_re("child", 3_000_000, extra=("--recipient-birth", birth))
    assert _d(r["earliest_49u_date"]) == expected


# ── תמורה / לפני 1968 ───────────────────────────────────────────────────────
def test_consideration_gift_warns_partial_sale():
    # העברה בתמורה (כולל משכנתה) אינה מתנה מלאה — אזהרה (4 'מכירה', 62(א) 'ללא תמורה')
    r = ft("--asset", "real-estate", "--mode", "gift", "--relation", "child", "--date", "2026-06-01", "--value", "3000000",
           "--apt-type", "single", "--donor-individual", "--consideration", "--no-divorce-judgment")
    assert any("תמורה" in w for w in r["warnings"])


def test_gift_before_1_4_1968_warns():
    # 88 'מחיר מקורי'(3): גבול 1.4.1968 — מתנה ב-31.3.1968 חריגה, ב-1.4.1968 לא
    base = ("--asset", "other", "--mode", "gift", "--relation", "child", "--value", "1000", "--no-recipient-nonresident")
    assert ft(*base, "--date", "1968-03-31")["warnings"]
    assert not ft(*base, "--date", "1968-04-01")["warnings"]


@pytest.mark.parametrize("rel,k97,k62,kregs", [
    ("sibling-spouse", True, False, False),   # 88(1) 'בן זוגו של כל אחד מאלה'; סעיף 1(3) — מחוץ ל-(1)-(2); תקנה 1 — אינו ברשימה
    ("nephew", True, False, False),           # 88(2) צאצא של אח — קרוב ל-97 בלבד
    ("uncle-aunt", True, False, False),       # 88(2) אח של הורה
    ("other", False, False, False),
    ("child-spouse", True, True, True),       # 88(1) בן זוגו של צאצא; תקנה 1 'בן־זוגו של צאצא'
])
def test_kinship_matrix_three_lists(rel, k97, k62, kregs):
    # 88 'קרוב' + 97 סיפת הגדרה; חוק מיסוי מקרקעין 1 'קרוב'(1)-(2); תקנה 1
    r = ft("--asset", "real-estate", "--mode", "gift", "--relation", rel)
    assert (r["kin_ordinance_97"], r["kin_land_62"], r["kin_purchase_tax_regs"]) == (k97, k62, kregs)
