"""
D18-F05 — calc.py vat-special: מע"מ חייב/אפס/פטור, שיעור אפס לשירות לתושב חוץ, אילת, פינוי-בינוי.
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py vat 2|30|31|31א|41 ; vat_regs 12א ; eilat_law 5|11 ; realestate 49כב), לא דרך calc.py:
  T1 מחיר 100,000, תשומות 10,000, שיעור 18%: חייב 18,000−10,000 = 8,000 ; אפס 0−10,000 = −10,000 (30(ב)) ; פטור 0−0 = 0 (41) ; עלות הפטור 10,000
  Z  30(א)(5): הכול נקי → אפס ; מוטב כפול ללא ערך מכס → לא ; מוטב כפול וערך מכס לא ידוע → לא ידוע ;
     נכס בישראל + חריג 12א(ב) → אפס ; נכס בישראל בלי חריג ובלי ערך מכס → לא ; הלקוח אינו מחוץ לישראל → לא (גם כשחסר השאר) ; הכול לא ידוע → 7 עובדות חסרות
  E  אילת 5: יבוא לצריכה → פטור ; תוספת שנייה → אין ; מכר לעוסק תושב → אפס ; תוספת שנייה + מונית → אפס ; מכר באילת → פטור ;
     מקרקעין באילת → פטור ; איגוד שלא כל מקרקעיו באילת → אין ; שירות לאירוע באילת → פטור ; שירות לעסקת מכר כשהנכס מחוץ לאילת → אין
  C  11(א) 2026: הכנסה 100,000 → 10% = 10,000 ; תקרת מס = 84,120×10% + (100,000−84,120)×14% = 8,412 + 2,223.2 = 10,635.2 → זיכוי 10,000
     הכנסה 300,000 > תקרה 268,560 → 26,856
     2022: אין תקרה בנתונים → שגיאה ; 6 חודשים בלי עובדת 12 חודשים רצופים → לא ידוע ; עם 12 רצופים → 10% מההכנסה (תקרה מלאה), חלופה יחסית: תקרה 134,280
  R  31א(ב): מחיר 2,000,000, תקרה: max(1.5×(1,000,000−100,000)=1,350,000 ; 1,200,000 ; 1,400,000) = 1,400,000, +50,000 = 1,450,000
     חלק אפס 1,450,000 ; חייב 550,000 ; מע"מ 18% = 99,000 ; מחיר מתחת לתקרה → מע"מ 0
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "vat-special", *args],
                       capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_treatment():
    r = run("--mode", "treatment", "--net", "100000", "--input-vat", "10000")["cats"]
    assert r["taxable"]["net_vat"] == 8000 and r["zero"]["net_vat"] == -10000 and r["exempt"]["net_vat"] == 0
    assert r["cost_of_exempt_vs_zero"] == 10000


ZS_CLEAN = ["--mode", "zero-service", "--recipient-nonresident", "--recipient-abroad", "--no-recipient-il-activity", "--no-dual-beneficiary",
            "--no-il-property", "--no-visiting-nonresident", "--no-excluded-service"]


def test_zero_service():
    assert run(*ZS_CLEAN)["status"] == "yes"
    base = [x for x in ZS_CLEAN if x not in ("--no-dual-beneficiary",)]
    assert run(*base, "--dual-beneficiary", "--no-customs-value")["status"] == "no"
    r = run(*base, "--dual-beneficiary")
    assert r["status"] == "unknown" and any("--customs-value" in m for m in r["missing"])
    assert run(*base, "--dual-beneficiary", "--customs-value")["status"] == "yes"
    base2 = [x for x in ZS_CLEAN if x != "--no-il-property"]
    assert run(*base2, "--il-property", "--reg12a-b-exception")["status"] == "yes"
    assert run(*base2, "--il-property", "--customs-value")["status"] == "yes"
    assert run(*base2, "--il-property", "--no-reg12a-b-exception", "--no-customs-value")["status"] == "no"
    assert run(*base2, "--il-property")["status"] == "unknown"


def test_zero_service_fail_beats_missing_and_all_unknown():
    r = run("--mode", "zero-service", "--no-recipient-abroad")
    assert r["status"] == "no" and len(r["fails"]) == 1
    r = run("--mode", "zero-service")
    assert r["status"] == "unknown" and len(r["missing"]) == 7 and not r["fails"]


@pytest.mark.parametrize("args,status,result", [
    (["--kind", "import", "--for-eilat-use", "--no-second-schedule"], "yes", "exempt"),
    (["--kind", "import", "--for-eilat-use", "--second-schedule"], "no", None),
    (["--kind", "sale-to-eilat", "--no-seller-resident", "--buyer-resident", "--for-eilat-business", "--no-zero-invoice-misuse", "--no-second-schedule"], "yes", "zero"),
    (["--kind", "sale-to-eilat", "--no-seller-resident", "--buyer-resident", "--for-eilat-business", "--no-zero-invoice-misuse", "--second-schedule", "--taxi"], "yes", "zero"),
    (["--kind", "sale-to-eilat", "--no-seller-resident", "--buyer-resident", "--for-eilat-business", "--no-zero-invoice-misuse", "--second-schedule", "--no-taxi"], "no", None),
    (["--kind", "sale-in-eilat", "--seller-resident", "--goods-in-eilat", "--for-eilat-use", "--no-second-schedule"], "yes", "exempt"),
    (["--kind", "real-estate", "--property-in-eilat", "--no-association"], "yes", "exempt"),
    (["--kind", "real-estate", "--property-in-eilat", "--association", "--no-all-association-in-eilat"], "no", None),
    (["--kind", "real-estate", "--property-in-eilat"], "unknown", None),
    (["--kind", "service", "--provider-resident", "--service-in-eilat", "--relates-to", "event", "--subject-in-eilat"], "yes", "exempt"),
    (["--kind", "service", "--provider-resident", "--service-in-eilat", "--relates-to", "sale", "--no-subject-in-eilat"], "no", None),
    (["--kind", "service", "--provider-resident", "--service-in-eilat"], "yes", "exempt"),
])
def test_eilat_vat(args, status, result):
    r = run("--mode", "eilat-vat", *args)
    assert r["status"] == status and r["result"] == result


def test_eilat_credit():
    r = run("--mode", "eilat-credit", "--eilat-income", "100000", "--year", "2026")
    assert r["credit"] == pytest.approx(10000) and r["cap_tax_top_layer"] == pytest.approx(10635.2)
    r = run("--mode", "eilat-credit", "--eilat-income", "300000", "--year", "2026")
    assert r["credit"] == pytest.approx(26856) and r["eligible_income"] == 268560


def test_eilat_credit_partial_year_and_missing_year():
    r = run("--mode", "eilat-credit", "--eilat-income", "100000", "--year", "2026", "--months", "6")
    assert r["eligible"] is None and r["credit"] == 0 and r["missing"]
    r = run("--mode", "eilat-credit", "--eilat-income", "100000", "--year", "2026", "--months", "6", "--consecutive-12")
    assert r["credit"] == pytest.approx(10000) and r["credit_prorated_ceiling"] == pytest.approx(10000)
    r = run("--mode", "eilat-credit", "--eilat-income", "200000", "--year", "2026", "--months", "6", "--consecutive-12")
    assert r["credit"] == pytest.approx(20000) and r["credit_prorated_ceiling"] == pytest.approx(13428)
    assert run("--mode", "eilat-credit", "--eilat-income", "1", "--year", "2022", ok=False).returncode != 0


def test_redevelopment():
    r = run("--mode", "redevelopment", "--price", "2000000", "--sold-unit-value", "1000000", "--added-rights-value", "100000",
            "--unit120-value", "1200000", "--unit150-value", "1400000", "--ceiling-additions", "50000")
    assert r["ceiling"] == 1450000 and r["zero_part"] == 1450000 and r["taxable_part"] == 550000 and r["vat"] == pytest.approx(99000)
    r = run("--mode", "redevelopment", "--price", "1000000", "--value-ceiling", "1450000")
    assert r["vat"] == 0 and r["zero_part"] == 1000000
