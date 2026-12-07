"""
D20-F06 — מבקר מחשבונים: פטורי מקרקעין (דירת מגורים, ירושה, 49א–49ז).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py realestate 49א/49ב/49ג/49ד/49ה/49ו/49ז), לא דרך calc.py.
סכומים (מתואמים 2025, קפואים 2025–2027): 49א(א1) 5,008,000 · 49ה(א)(3) 2,252,000 · 49ה(א1) 3,746,000
· 49ז(א)(2) 2,428,100 · 49ז(א)(3) 607,000.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
A = pytest.approx

CEIL = 5_008_000          # 49א(א1)
J1, J2 = 2_252_000, 3_746_000   # 49ה(א)(3), 49ה(א1)
C49Z, F49Z = 2_428_100, 607_000  # 49ז(א)(2),(3)

BASE = ["--resident", "--all-rights", "--request-in-declaration", "--qualifying", "--no-received-by-gift"]


def _raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "re-exemption", *args],
                          capture_output=True, text=True, timeout=30)


def run(*args):
    r = _raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def single(value, sale="2026-06-01", since="2024-12-01", last="none", other="none", extra=()):
    return run("--route", "single", "--sale-value", str(value), "--sale-date", sale, "--dwelling-since", since,
               "--last-exempt-sale", last, "--other-dwellings", other, *BASE, *extra)


def onetime(V, add, extra=()):
    base = ["--route", "onetime", "--sale-value", str(V), "--additional-value", str(add), "--additional-count", "1",
            "--no-used-before", "--sale-date", "2026-03-15", "--additional-sale-date", "2026-09-15", "--additional-exempt",
            "--replacement-price", "10000000", "--replacement-date", "2026-12-01", *BASE]
    return run(*base, *extra)


# ---------- 49א(א1): תקרת שווי מכירה ----------
def test_ceiling_exact_full_exempt():
    # 49א(א1): "עלה על" 5,008,000 — שווי השווה לתקרה אינו עולה עליה → פטור מלא
    r = single(CEIL)
    assert r["eligible"] is True and r["exempt_value"] == A(CEIL) and r["taxable_value"] == 0


def test_ceiling_one_shekel_over():
    # 49א(א1): 5,008,001 → פטור 5,008,000, ההפרש 1 ₪ = דמי מכר של זכות חייבת
    r = single(CEIL + 1)
    assert r["exempt_value"] == A(CEIL) and r["taxable_value"] == A(1)


def test_ceiling_gain_proportion():
    # 49א(א1): V=6,000,000 → חייב 992,000, יחס 992,000/6,000,000; שבח 600,000 × יחס = 99,200
    r = single(6_000_000, extra=["--gain", "600000"])
    assert r["taxable_value"] == A(992_000)
    assert r["taxable_fraction_if_eligible"] == A(992_000 / 6_000_000)
    assert r["taxable_gain"] == A(99_200)


def test_negative_gain_not_negative_taxable():
    # 49א(א1): שבח שלילי (הפסד) אינו הופך לשבח חייב שלילי
    r = single(6_000_000, extra=["--gain", "-100000"])
    assert r["taxable_gain"] == 0


def test_zero_sale_value_no_crash():
    # קלט אפס: חלק חייב 0, ללא חלוקה באפס
    r = single(0)
    assert r["exempt_value"] == 0 and r["taxable_fraction_if_eligible"] == 0


def test_negative_sale_value_rejected():
    # קלט שלילי לשווי מכירה — נדחה
    assert _raw("--route", "single", "--sale-value", "-1").returncode != 0


# ---------- 49ב(2): 18 חודשי בעלות / צינון ----------
def test_ownership_17m30d_not_eligible():
    # 49ב(2): מ-1.12.2024 18 חודשים מלאים ב-1.6.2026; מכירה ב-31.5.2026 → אין פטור
    assert single(3_000_000, sale="2026-05-31")["eligible"] is False


def test_ownership_18m_eligible():
    # 49ב(2): מכירה ב-1.6.2026 — 18 חודשים מלאים → זכאי
    assert single(3_000_000, sale="2026-06-01")["eligible"] is True


def test_cooling_window_prior_exempt_sale_inside():
    # 49ב(2): מכירה פטורה קודמת ב-1.1.2025 (17 חודשים לפני 1.6.2026) → אין פטור
    r = single(3_000_000, last="2025-01-01")
    assert r["eligible"] is False and r["exempt_value"] == 0


def test_cooling_window_prior_exempt_sale_outside():
    # 49ב(2): מכירה פטורה קודמת ב-1.11.2024 (19 חודשים לפני) → מחוץ לחלון, זכאי
    assert single(3_000_000, last="2024-11-01")["eligible"] is True


def test_cooling_window_boundary_warns():
    # 49ב(2): בדיוק 18 חודשים — יום גבול, נדרש להתריע לאימות (ולא להכריע בשקט)
    r = single(3_000_000, last="2024-12-01")
    assert r["warnings"]


def test_missing_facts_yield_unknown_not_guess():
    # עובדה שלא הוזנה → eligible None (49א(א): לא מנחשים)
    r = run("--route", "single", "--sale-value", "3000000", "--sale-date", "2026-06-01", "--dwelling-since", "2024-12-01")
    assert r["eligible"] is None and r["exempt_value"] is None and r["missing_facts"]


def test_nonresident_without_certificate_not_eligible():
    # 49א(א): תושב חוץ ללא אישור משלטונות המס — אין פטור
    r = run("--route", "single", "--sale-value", "3000000", "--sale-date", "2026-06-01", "--dwelling-since", "2024-12-01",
            "--last-exempt-sale", "none", "--other-dwellings", "none", "--no-resident", "--no-foreign-cert",
            "--all-rights", "--request-in-declaration", "--qualifying", "--no-received-by-gift")
    assert r["eligible"] is False


def test_partial_rights_sale_not_eligible():
    # 49א(א): הפטור למוכר "את כל הזכויות" — מכירת חלק בלבד → אין פטור
    r = run("--route", "single", "--sale-value", "3000000", "--sale-date", "2026-06-01", "--dwelling-since", "2024-12-01",
            "--last-exempt-sale", "none", "--other-dwellings", "none", "--resident", "--no-all-rights",
            "--request-in-declaration", "--qualifying", "--no-received-by-gift")
    assert r["eligible"] is False


# ---------- 49ג / 49ד: חזקות דירה יחידה ----------
def test_49g1_replacement_within_24m_not_counted():
    # 49ג(1): נרכשה ב-1.6.2024 (24 חודשים בדיוק לפני 1.6.2026) — בתוך ה-24 → אינה נספרת
    assert single(3_000_000, other="replacement=2024-06-01")["eligible"] is True


def test_49g1_replacement_older_than_24m_counted():
    # 49ג(1): נרכשה ב-31.5.2024 (מעל 24 חודשים) → נספרת, אין דירה יחידה
    assert single(3_000_000, other="replacement=2024-05-31")["eligible"] is False


def test_49g3_share_third_vs_over_third():
    # 49ג(3): חלק עד שליש אינו נספר; מעל שליש (0.34) נספר
    assert single(3_000_000, other="share=0.3333333333", extra=["--no-prior-49g-applied"])["eligible"] is True
    assert single(3_000_000, other="share=0.34")["eligible"] is False


def test_49g3_inherited_share_half_vs_over_half():
    # 49ג(3): בירושה — עד מחצית אינו נספר; 0.51 נספר
    assert single(3_000_000, other="inh-share=0.5", extra=["--no-prior-49g-applied"])["eligible"] is True
    assert single(3_000_000, other="inh-share=0.51")["eligible"] is False


def test_49g_second_use_of_presumption_blocks():
    # 49ב(2) סיפה: חזקת 49ג כבר הוחלה במכירה פטורה אחרת → אין פטור
    assert single(3_000_000, other="protected", extra=["--prior-49g-applied"])["eligible"] is False


def test_49d_association_share_thresholds():
    # 49ד: איגוד — מעל שליש נספר (0.34), עד שליש לא; בירושה: מעל מחצית נספר
    assert single(3_000_000, other="assoc=0.34")["eligible"] is False
    assert single(3_000_000, other="assoc=0.33")["eligible"] is True
    assert single(3_000_000, other="assoc-inh=0.51")["eligible"] is False
    assert single(3_000_000, other="assoc-inh=0.5")["eligible"] is True


# ---------- 49ו: מתנה ----------
def _gift(sale, *extra):
    return run("--route", "single", "--sale-value", "3000000", "--sale-date", sale, "--dwelling-since", "2020-01-01",
               "--last-exempt-sale", "none", "--other-dwellings", "none", "--resident", "--all-rights",
               "--request-in-declaration", "--qualifying", "--received-by-gift", "--owner-since", "2024-01-01", *extra)


def test_49f_gift_not_lived_4_years():
    # 49ו(א)(1): לא התגורר — 4 שנים מ-1.1.2024 → עד 1.1.2028; מכירה ב-1.6.2026 חסומה
    assert _gift("2026-06-01", "--no-lived-regularly")["eligible"] is False
    assert _gift("2028-01-02", "--no-lived-regularly")["eligible"] is True


def test_49f_gift_lived_3_years():
    # 49ו(א)(2): התגורר מ-1.1.2024 — 3 שנים → 1.1.2027
    assert _gift("2026-12-31", "--lived-regularly", "--lived-since", "2024-01-01")["eligible"] is False
    assert _gift("2027-01-02", "--lived-regularly", "--lived-since", "2024-01-01")["eligible"] is True


def test_49f_gift_before_age_18():
    # 49ו(ב): נולד 1.5.2010 → 18 ב-1.5.2028; לא התגורר: 4 שנים → 1.5.2032. מכירה 2031 חסומה, 2032-05-02 מותרת
    assert _gift("2031-01-01", "--no-lived-regularly", "--birth-date", "2010-05-01")["eligible"] is False
    assert _gift("2032-05-02", "--no-lived-regularly", "--birth-date", "2010-05-01")["eligible"] is True


def test_49f_couple_uses_older_age():
    # 49ו(ג)(2): בני זוג — גיל המבוגר. מבוגר נולד 1.1.2000 (18 מזמן), צעיר 2010 → המניין מ-1.1.2024: 4 שנים → 2028
    r = _gift("2028-01-02", "--no-lived-regularly", "--birth-date", "2010-05-01", "--spouse-birth-date", "2000-01-01")
    assert r["eligible"] is True


# ---------- 49ה: פטור חד-פעמי ----------
def test_49e_joint_exactly_2252000_full():
    # 49ה(א)(3): סכום עד 2,252,000 (כולל) → פטור מלא
    r = onetime(1_500_000, 752_000)
    assert r["eligible"] is True and r["exempt_value"] == A(1_500_000) and r["taxable_value"] == 0


def test_49e_joint_one_over_partial():
    # 49ה(א1): משותף 2,252,001 → פטור = 2,252,000 − 752,001 = 1,499,999
    r = onetime(1_500_000, 752_001)
    assert r["exempt_value"] == A(1_499_999) and r["taxable_value"] == A(1)


def test_49e_partial_upper_bound():
    # 49ה(א1): משותף 3,746,000 (כולל) → פטור 2,252,000 − 1,746,000 = 506,000
    r = onetime(2_000_000, 1_746_000)
    assert r["exempt_value"] == A(506_000) and r["taxable_value"] == A(1_494_000)


def test_49e_above_upper_bound_none():
    # 49ה(א1): משותף 3,746,001 → אין פטור
    r = onetime(2_000_000, 1_746_001)
    assert r["eligible"] is False and r["exempt_value"] == 0


def test_49e_additional_exceeds_j1_floor_zero():
    # 49ה(א1): הנוספת לבדה 2,300,000 > 2,252,000 → הפרש שלילי → פטור 0 (לא שלילי)
    r = onetime(1_000_000, 2_300_000)
    assert r["exempt_value_if_eligible"] == 0 and r["exempt_value"] == 0


def test_49e_replacement_three_quarters():
    # 49ה(א)(4): משותף 3,000,000 → 3/4 = 2,250,000; חלופית 2,249,999 נכשלת, 2,250,000 עוברת
    lo = onetime(1_500_000, 1_500_000, ["--replacement-price", "2249999"])
    hi = onetime(1_500_000, 1_500_000, ["--replacement-price", "2250000"])
    assert lo["eligible"] is False and hi["eligible"] is True


def test_49e_second_additional_dwelling_fails():
    # 49ה(א)(1): "דירה נוספת אחת בלבד" — שתיים → אין פטור
    assert onetime(1_000_000, 500_000, ["--additional-count", "2"])["eligible"] is False


def test_49e_used_before_fails():
    # 49ה(ב): לא יינתן יותר מפעם אחת
    assert onetime(1_000_000, 500_000, ["--used-before"])["eligible"] is False


def test_49e_additional_sale_12_months():
    # 49ה(א)(2): מכירה ראשונה 15.3.2026; נוספת עד 15.3.2027 בלבד
    ok = onetime(1_000_000, 500_000, ["--additional-sale-date", "2027-03-15", "--replacement-date", "2027-03-01"])
    late = onetime(1_000_000, 500_000, ["--additional-sale-date", "2027-03-16", "--replacement-date", "2027-03-01"])
    assert ok["eligible"] is True and late["eligible"] is False


# ---------- 49ז: זכויות בנייה ----------
def test_49z_basic_two_tier():
    # 49ז(א)(1)+(2): שווי דירה 1,000,000 → e1=1,000,000; e2=min(1,000,000, 2,428,100−1,000,000=1,428,100)=1,000,000 → 2,000,000
    r = single(3_000_000, extra=["--value-without-rights", "1000000", "--no-pre1997"])
    assert r["exempt_value"] == A(2_000_000) and r["taxable_value"] == A(1_000_000)


def test_49z_second_tier_capped_by_difference():
    # 49ז(א)(2): שווי דירה 2,000,000 → e2=min(2,000,000, 428,100)=428,100 → סה"כ 2,428,100
    r = single(3_000_000, extra=["--value-without-rights", "2000000", "--no-pre1997"])
    assert r["exempt_value"] == A(2_428_100)


def test_49z_at_threshold_no_second_tier():
    # 49ז(א)(2): "נמוך מ-2,428,100" — שווי השווה לסף → אין פטור נוסף; רק (1)
    r = single(3_000_000, extra=["--value-without-rights", str(C49Z), "--no-pre1997"])
    assert r["exempt_value"] == A(C49Z)


def test_49z_pre1997_floor():
    # 49ז(א)(3): בנייה ורכישה לפני 1.4.1997 — פטור כולל לא פחות מ-607,000 (חישוב רגיל: 100,000+100,000=200,000)
    r = single(3_000_000, extra=["--value-without-rights", "100000", "--pre1997"])
    assert r["exempt_value"] == A(F49Z)
    r2 = single(3_000_000, extra=["--value-without-rights", "100000", "--no-pre1997"])
    assert r2["exempt_value"] == A(200_000)


def test_49z_partial_sale_prorates_amounts():
    # 49ז(א1): מכירת חצי — 2,428,100/2=1,214,050; 607,000/2=303,500. שווי דירה 50,000 → 50,000+50,000=100,000 → רצפה 303,500
    r = single(3_000_000, extra=["--value-without-rights", "50000", "--pre1997", "--seller-share", "0.5"])
    assert r["exempt_value"] == A(303_500)


def test_49z_exempt_not_above_sale_value():
    # 49ז(א)(1): הפטור לא יעלה על שווי המכירה — רצפה 607,000 אך מכירה 300,000 → 300,000
    r = single(300_000, extra=["--value-without-rights", "100000", "--pre1997"])
    assert r["exempt_value"] == A(300_000)


# ---------- 49ב(5),(6): ירושה ----------
def inherit(V, *extra):
    return run("--route", "inherit", "--sale-value", str(V), *BASE, "--sale-date", "2026-06-01", "--heir-relation", "descendant",
               "--decedent-dwellings", "1", "--decedent-exempt", *extra)


def test_inherit_full_conditions():
    # 49ב(5)(א)-(ג): צאצא, מוריש בעל דירה אחת, היה פטור → זכאי; מעל התקרה חל 49א(א1)
    assert inherit(4_000_000)["exempt_value"] == A(4_000_000)
    assert inherit(CEIL + 1_000_000)["taxable_value"] == A(1_000_000)


def test_inherit_decedent_two_dwellings():
    # 49ב(5)(ב): מוריש בעל שתי דירות → אין פטור
    assert inherit(4_000_000, "--decedent-dwellings", "2")["eligible"] is False


def test_inherit_other_relative():
    # 49ב(5)(א): יורש שאינו בן זוג/צאצא/בן זוג של צאצא (אח) → אין פטור
    assert inherit(4_000_000, "--heir-relation", "other")["eligible"] is False


def test_inherit_public_institution_all_conditions():
    # 49ב(6)(ב): כל חמשת התנאים → זכאי; כשל באחד (תמורה לא שימשה) → לא
    args = ["--route", "inherit-public", "--sale-value", "2000000", *BASE, "--public-institution", "--pi-annual-report",
            "--pi-will-specified", "--decedent-dwellings", "1", "--decedent-exempt"]
    assert run(*args, "--pi-proceeds-used")["eligible"] is True
    assert run(*args, "--no-pi-proceeds-used")["eligible"] is False
