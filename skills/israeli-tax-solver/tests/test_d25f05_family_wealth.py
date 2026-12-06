"""
D25-F05 — calc.py family-transfer: מתנות וירושות במשפחה.
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 88/97; realestate 1/4א/9(ג1ג)(3)/26/29/37/49ו/62; purchase_tax_regs 1/20/21), לא דרך calc.py.

חישובי מס רכישה ידניים (תקופת הסכומים 2026 = 16.1.2026–15.1.2027, יום 2026-06-01):
  דירה יחידה, שווי 3,000,000: עד 1,978,745 — 0; 1,978,745→2,347,040 (368,295) × 3.5% = 12,890.325;
      2,347,040→3,000,000 (652,960) × 5% = 32,648; סה"כ 45,538.325; שליש (תקנה 20) = 15,179.4417
  דירה נוספת, שווי 5,000,000 (הוראת שעה 9(ג1ו)(1) עד 31.12.2026): 8% × 5,000,000 = 400,000
  שאינו דירה, שווי 2,000,000: 6% = 120,000; שליש = 40,000;  שווי 1,000,000 במס רגיל = 60,000
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run_raw(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "family-transfer", *args], capture_output=True, text=True, timeout=30)


def run(*args) -> dict:
    r = run_raw(*args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


RE_GIFT = ["--asset", "real-estate", "--mode", "gift", "--date", "2026-06-01", "--donor-individual", "--no-consideration", "--no-divorce-judgment"]
OTHER_GIFT = ["--asset", "other", "--mode", "gift", "--date", "2026-06-01", "--no-consideration"]


def test_child_single_apartment_full_picture():
    r = run(*RE_GIFT, "--relation", "child", "--value", "3000000", "--apt-type", "single", "--donor-cost", "800000", "--donor-acq-date", "2005-03-01")
    assert r["shevach_exempt"] is True                                   # 62(א)
    assert r["purchase_tax"] == pytest.approx(45538.325 / 3)             # תקנה 20 — שליש
    assert r["recipient_cost"] == 800_000 and r["recipient_acq_date"] == "2005-03-01"   # 29 + 37(1)(א)
    assert all(("מתגורר" in m or "תאריך לידה" in m) for m in r["missing_facts"])        # רק שאלות 49ו נותרו


def test_spouse_cohabiting_dwelling_exempt_reg21():
    r = run(*RE_GIFT, "--relation", "spouse", "--value", "3000000", "--apt-type", "single", "--spouse-cohabiting")
    assert r["purchase_tax"] == 0 and "21" in r["purchase_tax_basis"] and r["shevach_exempt"] is True


def test_spouse_non_dwelling_reg21_not_applied_third():
    r = run(*RE_GIFT, "--relation", "spouse", "--value", "2000000", "--apt-type", "non-residential", "--spouse-cohabiting")
    assert r["purchase_tax"] == pytest.approx(40_000)                    # תקנה 21 — דירת מגורים בלבד; כאן שליש מ-120,000


def test_grandparent_recipient_shevach_exempt_but_full_purchase_tax():
    # הורי הורה: קרוב ל-62 (1(2)) אך לא לתקנה 1 → מס רכישה מלא על דירה נוספת 8% × 5,000,000
    r = run(*RE_GIFT, "--relation", "grandparent", "--value", "5000000", "--apt-type", "additional")
    assert r["kin_land_62"] is True and r["kin_purchase_tax_regs"] is False
    assert r["shevach_exempt"] is True and r["purchase_tax"] == pytest.approx(400_000)
    assert any("הורי הורה" in n for n in r["notes"])


def test_grandchild_is_descendant_in_all_three():
    r = run(*RE_GIFT, "--relation", "descendant", "--value", "2000000", "--apt-type", "non-residential")
    assert r["kin_ordinance_97"] and r["kin_land_62"] and r["kin_purchase_tax_regs"] and r["purchase_tax"] == pytest.approx(40_000)


def test_sibling_condition_unknown_then_known():
    r = run(*RE_GIFT, "--relation", "sibling", "--value", "2000000", "--apt-type", "non-residential")
    assert r["kin_land_62"] is None and r["shevach_exempt"] is None
    assert any("מהורה או מהורי הורה" in m for m in r["missing_facts"])
    ok = run(*RE_GIFT, "--relation", "sibling", "--sibling-source", "--value", "2000000", "--apt-type", "non-residential")
    assert ok["shevach_exempt"] is True and ok["purchase_tax"] == pytest.approx(40_000)
    no = run(*RE_GIFT, "--relation", "sibling", "--no-sibling-source", "--value", "2000000", "--apt-type", "non-residential")
    assert no["shevach_exempt"] is False and no["purchase_tax"] == pytest.approx(40_000)   # תקנה 1: אח/אחות ללא תנאי מקור


def test_nephew_and_sibling_spouse_not_kin_for_land():
    n = run(*RE_GIFT, "--relation", "nephew", "--value", "1000000", "--apt-type", "non-residential")
    assert n["kin_ordinance_97"] is True and n["kin_land_62"] is False and n["shevach_exempt"] is False
    assert n["purchase_tax"] == pytest.approx(60_000) and n["recipient_cost"] == 1_000_000     # 29 רישא: שווי ביום קבלה
    s = run(*RE_GIFT, "--relation", "sibling-spouse", "--value", "1000000", "--apt-type", "non-residential")
    assert s["kin_land_62"] is False


def test_ex_spouse_six_months_needs_fact():
    r = run(*RE_GIFT, "--relation", "ex-spouse", "--value", "2000000", "--apt-type", "non-residential")
    assert r["kin_purchase_tax_regs"] is None and r["purchase_tax"] is None
    assert any("ששת החודשים" in m for m in r["missing_facts"])
    y = run(*RE_GIFT, "--relation", "ex-spouse", "--former-spouse-6m", "--value", "2000000", "--apt-type", "non-residential")
    assert y["kin_land_62"] is False and y["purchase_tax"] == pytest.approx(40_000)             # תקנה 1 כן; 62 לא (גרוש אינו בן זוג)


def test_donor_not_individual_no_exemption():
    r = run("--asset", "real-estate", "--mode", "gift", "--date", "2026-06-01", "--no-donor-individual", "--no-consideration",
            "--relation", "child", "--value", "1000000", "--apt-type", "non-residential")
    assert r["shevach_exempt"] is False


def test_divorce_judgment_not_a_sale_4a():
    r = run("--asset", "real-estate", "--mode", "gift", "--relation", "spouse", "--date", "2026-06-01", "--divorce-judgment",
            "--donor-cost", "500000", "--donor-acq-date", "2001-01-01")
    assert r["purchase_tax"] == 0 and r["shevach_exempt"] is True
    assert r["recipient_cost"] == 500_000 and r["recipient_acq_date"] == "2001-01-01"


def test_49u_dates():
    # מבוגר, לא התגורר: 4 שנים מ-2026-01-10 → 2030-01-10; התגורר מ-2026-02-01 → 3 שנים → 2029-02-01
    base = ["--asset", "real-estate", "--mode", "gift", "--relation", "child", "--date", "2026-01-10", "--donor-individual", "--no-consideration",
            "--no-divorce-judgment", "--value", "2000000", "--apt-type", "single", "--recipient-birth", "1990-05-05"]
    assert run(*base)["earliest_49u_date"] == "2030-01-10"
    assert run(*base, "--lived-since", "2026-02-01")["earliest_49u_date"] == "2029-02-01"
    # קטין (נולד 2010-01-01): הספירה מגיל 18 = 2028-01-01 → +4 = 2032-01-01
    minor = [*base[:-1], "2010-01-01"]
    assert run(*minor)["earliest_49u_date"] == "2032-01-01"


def test_other_asset_gift_to_resident_kin_exempt_with_continuity():
    r = run(*OTHER_GIFT, "--relation", "child", "--no-recipient-nonresident", "--donor-cost", "100000", "--donor-acq-date", "2010-05-05", "--value", "400000")
    assert r["income_tax_exempt"] is True and r["recipient_cost"] == 100_000 and r["recipient_acq_date"] == "2010-05-05"
    assert any("97(ב)(1)" in n for n in r["notes"])


def test_other_asset_gift_to_nonresident_taxable_even_if_kin():
    r = run(*OTHER_GIFT, "--relation", "child", "--recipient-nonresident", "--value", "400000")
    assert r["income_tax_exempt"] is False and r["recipient_cost"] == 400_000


def test_other_asset_nonkin_needs_good_faith():
    r = run(*OTHER_GIFT, "--relation", "other", "--no-recipient-nonresident", "--value", "400000")
    assert r["income_tax_exempt"] is None and any("תום לב" in m for m in r["missing_facts"])
    ok = run(*OTHER_GIFT, "--relation", "other", "--no-recipient-nonresident", "--good-faith", "--donor-cost", "1", "--donor-acq-date", "2012-01-01")
    assert ok["income_tax_exempt"] is True
    bad = run(*OTHER_GIFT, "--relation", "other", "--no-recipient-nonresident", "--no-good-faith", "--value", "400000")
    assert bad["income_tax_exempt"] is False


def test_other_asset_nephew_is_kin_for_97_but_great_grandparent_is_not():
    assert run(*OTHER_GIFT, "--relation", "nephew", "--no-recipient-nonresident")["income_tax_exempt"] is True
    g = run(*OTHER_GIFT, "--relation", "great-grandparent", "--no-recipient-nonresident")
    assert g["kin_ordinance_97"] is False and g["income_tax_exempt"] is None


def test_inheritance_after_1981_continuity_and_before():
    after = run("--asset", "other", "--mode", "inherit", "--relation", "other", "--date", "2020-03-01", "--donor-cost", "50000", "--donor-acq-date", "1999-09-09")
    assert after["recipient_cost"] == 50_000 and after["recipient_acq_date"] == "1999-09-09" and after["income_tax_exempt"] is True
    before = run("--asset", "real-estate", "--mode", "inherit", "--relation", "child", "--date", "1981-03-31", "--value", "70000")
    assert before["recipient_cost"] == 70_000 and before["recipient_acq_date"] == "1981-03-31" and before["purchase_tax"] == 0
    edge = run("--asset", "real-estate", "--mode", "inherit", "--relation", "child", "--date", "1981-04-01", "--donor-cost", "9", "--donor-acq-date", "1970-01-01")
    assert edge["recipient_cost"] == 9                                    # 26(א)(2): 1.4.1981 או לאחר מכן


def test_consideration_warns_and_unknown_asks():
    w = run(*RE_GIFT[:-3], "--donor-individual", "--consideration", "--relation", "child", "--value", "1", "--apt-type", "non-residential")
    assert any("בתמורה" in x for x in w["warnings"])
    u = run("--asset", "other", "--mode", "gift", "--relation", "child", "--date", "2026-06-01")
    assert any("תמורה" in m for m in u["missing_facts"])


def test_pre_1968_gift_warns():
    r = run("--asset", "other", "--mode", "gift", "--relation", "child", "--date", "1960-01-01", "--no-recipient-nonresident")
    assert any("1968" in w for w in r["warnings"])


def test_unit_function_import():
    sys.path.insert(0, str(SCRIPTS))
    import calc
    r = calc.family_transfer_calc("real-estate", "gift", "parent", date(2026, 6, 1), 2_000_000, None, None, True, None, None, None, None, False, False, "non-residential")
    assert r["purchase_tax"] == pytest.approx(40_000)
