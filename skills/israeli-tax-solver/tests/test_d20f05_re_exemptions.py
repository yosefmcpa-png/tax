"""
D20-F05 — calc.py re-exemption: פטורי מקרקעין (49א, 49ב(2),(5),(6), 49ה, 49ו, 49ז).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py realestate 49א/49ב/49ה/49ו/49ז), לא דרך calc.py.
תקרות: 49א(א1) 5,008,000; 49ה(א)(3) 2,252,000; 49ה(א1) 3,746,000; 49ז(א)(2) 2,428,100; 49ז(א)(3) 607,000.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
GEN = ["--resident", "--all-rights", "--request-in-declaration", "--qualifying", "--no-received-by-gift"]


def run_raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "re-exemption", *args], capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = run_raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def single(value="2000000", sale="2026-06-01", since="2020-01-01", other="none", last="none", *extra_pos, extra=()):
    return run("--route", "single", "--sale-value", value, "--sale-date", sale, "--dwelling-since", since,
               "--other-dwellings", other, "--last-exempt-sale", last, *GEN, *extra_pos, *extra)


def test_single_full_exempt_below_ceiling():
    r = single()
    assert r["eligible"] is True and r["exempt_value"] == 2_000_000 and r["taxable_value"] == 0 and r["missing_facts"] == []


def test_single_above_ceiling_49a_a1_prorata():
    # 49א(א1): 6,000,000 − 5,008,000 = 992,000 חייב; יחס 992,000/6,000,000; שבח 1,200,000 × יחס = 198,400
    r = single("6000000", "2026-06-01", "2020-01-01", "none", "none", "--gain", "1200000")
    assert r["exempt_value"] == 5_008_000 and r["taxable_value"] == 992_000
    assert r["taxable_fraction_if_eligible"] == pytest.approx(992_000 / 6_000_000)
    assert r["taxable_gain"] == pytest.approx(198_400)


def test_single_18_months_boundary():
    # 49ב(2): מ-1.1.2025 — 18 חודשים מלאים ב-1.7.2026
    assert single(since="2025-01-01", sale="2026-06-30")["eligible"] is False
    assert single(since="2025-01-01", sale="2026-07-01")["eligible"] is True


def test_single_cooling_18_months():
    # מכירה מ-1.6.2026; חלון 18 חודשים מ-1.12.2024. מכירה קודמת 1.3.2025 — בתוך החלון; 30.11.2024 — מחוץ
    assert single(last="2025-03-01")["eligible"] is False
    assert single(last="2024-11-30")["eligible"] is True


def test_single_49g_presumptions():
    # 49ג(3): חלק 0.3 ≤ שליש — אינו נספר, אך נדרש לברר 49ב(2) סיפה → לא נקבע
    r = single(other="share=0.3")
    assert r["eligible"] is None and any("49ג" in m for m in r["missing_facts"])
    assert single(other="share=0.3", extra=["--no-prior-49g-applied"])["eligible"] is True
    assert single(other="share=0.3", extra=["--prior-49g-applied"])["eligible"] is False
    # חלק 0.4 > שליש — נספר; בירושה 0.4 ≤ מחצית — אינו נספר
    assert single(other="share=0.4")["eligible"] is False
    assert single(other="inh-share=0.4", extra=["--no-prior-49g-applied"])["eligible"] is True
    # 49ג(1): חלופית שנרכשה 1.8.2025 (בתוך 24 חודשים לפני 1.6.2026) — לא נספרת; שנרכשה 1.1.2023 — נספרת
    assert single(other="replacement=2025-08-01")["eligible"] is True
    assert single(other="replacement=2023-01-01")["eligible"] is False
    # 49ד: איגוד 0.5 > שליש — נספרת; 0.3 — לא
    assert single(other="assoc=0.5")["eligible"] is False
    assert single(other="assoc=0.3")["eligible"] is True


def test_missing_facts_not_guessed():
    r = run("--route", "single", "--sale-value", "2000000")
    assert r["eligible"] is None and r["exempt_value"] is None and len(r["missing_facts"]) >= 6


def test_building_rights_49z():
    # 49ז(א)(1)+(2): V0=2,000,000 → (1) 2,000,000; (2) הנמוך מבין 2,000,000 ל-(2,428,100−2,000,000)=428,100 → סה"כ 2,428,100; חייב 571,900
    r = single("3000000", "2026-06-01", "2020-01-01", "none", "none", "--value-without-rights", "2000000", "--no-pre1997")
    assert r["exempt_value"] == pytest.approx(2_428_100) and r["taxable_value"] == pytest.approx(571_900)
    # 49ז(א)(3): V0=100,000: (1) 100,000 + (2) 100,000 = 200,000 → רצפה 607,000; חייב 800,000 − 607,000 = 193,000
    r = single("800000", "2026-06-01", "2020-01-01", "none", "none", "--value-without-rights", "100000", "--pre1997")
    assert r["exempt_value"] == pytest.approx(607_000) and r["taxable_value"] == pytest.approx(193_000)
    # 49ז(א1): חלק 0.5 — רצפה 303,500; (2) מוגבל ב-(1,214,050−100,000) אך הנמוך הוא 100,000 → 200,000 → רצפה 303,500
    r = single("800000", "2026-06-01", "2020-01-01", "none", "none", "--value-without-rights", "100000", "--pre1997", "--seller-share", "0.5")
    assert r["exempt_value"] == pytest.approx(303_500)


def onetime(first="2000000", add="1500000", **kw):
    args = ["--route", "onetime", "--sale-value", first, "--additional-value", add, "--sale-date", "2026-03-01",
            "--additional-sale-date", kw.get("asd", "2026-09-01"), "--additional-count", "1", "--additional-exempt", "--no-used-before",
            "--replacement-price", kw.get("rp", "2700000"), "--replacement-date", kw.get("rd", "2026-12-01"), *GEN]
    return run(*args)


def test_onetime_49e_partial_exemption():
    # 49ה(א1): שווי משותף 3,500,000 (בין 2,252,000 ל-3,746,000): פטור = 2,252,000 − 1,500,000 = 752,000; חייב 1,248,000
    # חלופית: 3/4 × 3,500,000 = 2,625,000 ≤ 2,700,000 ✓
    r = onetime()
    assert r["eligible"] is True and r["exempt_value"] == 752_000 and r["taxable_value"] == 1_248_000
    assert r["taxable_fraction_if_eligible"] == pytest.approx(0.624)


def test_onetime_49e_full_and_failures():
    # שווי משותף 2,000,000 ≤ 2,252,000 → פטור מלא; חלופית נדרשת ≥ 1,500,000
    r = onetime("1000000", "1000000", rp="1500000")
    assert r["eligible"] is True and r["exempt_value"] == 1_000_000
    assert onetime("1000000", "1000000", rp="1499999")["eligible"] is False
    # שווי משותף 4,000,000 > 3,746,000 → אין פטור
    r = onetime("2500000", "1500000", rp="3000000")
    assert r["eligible"] is False and r["exempt_value"] == 0
    # הנוספת נמכרה אחרי 12 חודשים (1.3.2027 הוא היום האחרון; 2.3.2027 — מאוחר מדי)
    assert onetime(asd="2027-03-01")["eligible"] is True
    assert onetime(asd="2027-03-02", rd="2027-06-01")["eligible"] is False
    # חלופית נרכשה יותר משנה אחרי מכירת הנוספת
    assert onetime(rd="2027-09-02")["eligible"] is False


def test_inherit_49b5():
    base = ["--route", "inherit", "--sale-value", "2000000", *GEN]
    ok = run(*base, "--heir-relation", "descendant", "--decedent-dwellings", "1", "--decedent-exempt")
    assert ok["eligible"] is True and ok["exempt_value"] == 2_000_000
    assert run(*base, "--heir-relation", "descendant", "--decedent-dwellings", "2", "--decedent-exempt")["eligible"] is False
    assert run(*base, "--heir-relation", "other", "--decedent-dwellings", "1", "--decedent-exempt")["eligible"] is False
    r = run(*base, "--heir-relation", "spouse", "--decedent-dwellings", "1")
    assert r["eligible"] is None and any("49ב(5)" in m for m in r["missing_facts"])
    # 26(א)(1): פטירה לפני 1.4.1981
    r = run(*base, "--heir-relation", "spouse", "--decedent-dwellings", "1", "--decedent-exempt", "--death-date", "1980-12-31")
    assert any("26(א)(1)" in n for n in r["notes"])


def test_inherit_public_49b6():
    base = ["--route", "inherit-public", "--sale-value", "2000000", *GEN, "--public-institution", "--pi-annual-report", "--pi-proceeds-used",
            "--pi-will-specified", "--decedent-dwellings", "1", "--decedent-exempt"]
    assert run(*base)["eligible"] is True
    assert run(*[x for x in base if x != "--pi-will-specified"], "--no-pi-will-specified")["eligible"] is False


def test_gift_49v():
    def g(sale, *extra):
        return run("--route", "single", "--sale-value", "2000000", "--sale-date", sale, "--dwelling-since", "2020-01-01", "--other-dwellings", "none",
                   "--last-exempt-sale", "none", "--resident", "--all-rights", "--request-in-declaration", "--qualifying",
                   "--received-by-gift", "--owner-since", "2023-01-10", *extra)
    # לא התגורר: 4 שנים מ-10.1.2023 → 10.1.2027
    assert g("2026-12-01", "--no-lived-regularly")["eligible"] is False
    assert g("2027-01-11", "--no-lived-regularly")["eligible"] is True
    assert g("2027-01-10", "--no-lived-regularly")["eligible"] is None     # יום גבול — לא נקבע
    # התגורר דרך קבע מ-1.6.2023: 3 שנים → 1.6.2026
    assert g("2026-07-01", "--lived-regularly", "--lived-since", "2023-06-01")["eligible"] is True
    assert g("2026-05-31", "--lived-regularly", "--lived-since", "2023-06-01")["eligible"] is False
    # 49ו(ב): קבלה לפני גיל 18 (נולד 5.5.2010 → 18 ב-5.5.2028) — 4 שנים מ-5.5.2028 → 5.5.2032
    assert g("2030-01-01", "--no-lived-regularly", "--birth-date", "2010-05-05")["eligible"] is False
    # 49ו(ג)(2): בני זוג — המבוגר קובע (נולד 1990) → אין השפעת קטין
    assert g("2027-01-11", "--no-lived-regularly", "--birth-date", "2010-05-05", "--spouse-birth-date", "1990-01-01")["eligible"] is True


def test_non_resident_needs_certificate():
    args = ["--route", "single", "--sale-value", "2000000", "--sale-date", "2026-06-01", "--dwelling-since", "2020-01-01",
            "--other-dwellings", "none", "--last-exempt-sale", "none", "--all-rights", "--request-in-declaration", "--qualifying", "--no-received-by-gift"]
    assert run(*args, "--no-resident")["eligible"] is None
    assert run(*args, "--no-resident", "--no-foreign-cert")["eligible"] is False
    assert run(*args, "--no-resident", "--foreign-cert")["eligible"] is True


def test_bad_token_rejected():
    r = run_raw("--route", "single", "--sale-value", "1", "--other-dwellings", "bogus")
    assert r.returncode != 0
