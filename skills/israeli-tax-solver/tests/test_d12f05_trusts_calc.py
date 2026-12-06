"""
D12-F05 — calc.py trust-income: הכנסת נאמנות (75ג, 75ו, 75ז, 75ח).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 75ו|75ז|121), לא דרך calc.py:
  שיעור מרבי 75ו(ד) = 47% (121(א)(3)); הכנסה שאינה מיגיעה אישית: 31% עד 301,200, 35% עד 560,280, 47% מעל (121(א)); מס יסף מ-721,560.
  1. נאמן, רגילה 100,000 + מיוחדת 20,000 ב-25%: 100,000×47% + 20,000×25% = 47,000 + 5,000 = 52,000
  2. בלתי הדירה, רגילה 200,000 + מיוחדת 50,000 ב-25% (סה"כ 250,000), חולקו 100,000 (40%) בזמן ועם דיווח, נהנה תושב בלי הכנסה אחרת:
     יחוס יחסי 75ז(ז)(5): רגילה 80,000, מיוחדת 20,000. נאמן: 120,000×47% + 30,000×25% = 56,400 + 7,500 = 63,900
     נהנה: 80,000×31% + 20,000×25% = 24,800 + 5,000 = 29,800 ; סה"כ 93,700
  3. אותה חלוקה ב-1.7.2027 (אחרי 30.6.2027): הכל אצל הנאמן: 200,000×47% + 50,000×25% = 94,000 + 12,500 = 106,500
  4. 75ז(ח): הדירה, יוצר יחיד תושב; הכנסה אחרת 500,000, רגילה 100,000: 60,280×35% + 39,720×47% = 21,098 + 18,668.40 = 39,766.40
  5. מועד אחרון: דוח הוגש 31.3.2027 (מוקדם מ-30.6) — חלוקה 15.4.2027 אינה בזמן.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
BASE = ["trust-income", "--year", "2026"]
RES = ["--creator-resident-creation", "--beneficiary-resident-creation", "--creator-resident-year", "--beneficiary-resident-year"]


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


IRREV = ["--revocable-clauses", "none", "--affidavit", *RES]


def test_trustee_tax_max_rate_plus_special():
    r = run(*BASE, "--ordinary-income", "100000", "--special", "20000:0.25", *IRREV)
    assert r["mode"] == "trustee-75o" and r["resident_trust"] is True and r["revocable"] is False
    assert r["total_tax"] == pytest.approx(52000)


def test_distribution_75z7_proportional():
    r = run(*BASE, "--ordinary-income", "200000", "--special", "50000:0.25", *IRREV, "--distributed", "100000",
            "--distribution-date", "2027-03-31", "--reported-both", "--distribution-beneficiary-resident")
    assert r["trustee_tax"] == pytest.approx(63900)
    assert r["beneficiary_tax"] == pytest.approx(29800)
    assert r["total_tax"] == pytest.approx(93700)


def test_distribution_late_not_attributed():
    r = run(*BASE, "--ordinary-income", "200000", "--special", "50000:0.25", *IRREV, "--distributed", "100000",
            "--distribution-date", "2027-07-01", "--reported-both", "--distribution-beneficiary-resident")
    assert r["distribution"]["eligible"] is False
    assert r["total_tax"] == pytest.approx(106500)


def test_distribution_deadline_is_earlier_of_report():
    r = run(*BASE, "--ordinary-income", "200000", *IRREV, "--distributed", "100000", "--distribution-date", "2027-04-15",
            "--report-date", "2027-03-31", "--reported-both", "--distribution-beneficiary-resident")
    assert r["distribution"]["deadline"] == "2027-03-31" and r["distribution"]["eligible"] is False


def test_revocable_cannot_use_75z7():
    r = run(*BASE, "--ordinary-income", "100000", "--revocable-clauses", "2", *RES, "--distributed", "50000",
            "--distribution-date", "2027-03-01", "--reported-both", "--distribution-beneficiary-resident")
    assert r["revocable"] is True and r["distribution"]["eligible"] is False
    assert r["total_tax"] == pytest.approx(47000)


def test_election_75z8_creator_assessee():
    r = run(*BASE, "--ordinary-income", "100000", "--revocable-clauses", "1,7", *RES, "--election-75z8",
            "--single-creator-resident", "--creator-other-income", "500000")
    assert r["mode"] == "creator-assessee-75z8"
    assert r["total_tax"] == pytest.approx(39766.40)


def test_election_75z8_rejects_irrevocable():
    r = run(*BASE, "--ordinary-income", "1", *IRREV, "--election-75z8", ok=False)
    assert r.returncode != 0 and "75ז(ח)" in (r.stderr + r.stdout)


def test_missing_facts_instead_of_guessing():
    r = run(*BASE, "--ordinary-income", "100000")
    assert r["revocable"] is None and r["resident_trust"] is None and r["mode"] == "no-calc"
    assert any("75ג" in m for m in r["missing_facts"]) and any("75ז(א)(1)" in m for m in r["missing_facts"])


def test_affidavit_missing_is_revocable_clause_10():
    r = run(*BASE, "--ordinary-income", "10", "--revocable-clauses", "none", "--no-affidavit", *RES)
    assert r["revocable"] is True


def test_testamentary_not_resident_trust():
    r = run(*BASE, "--ordinary-income", "10", "--testamentary", "--revocable-clauses", "none", "--affidavit")
    assert r["resident_trust"] is False and r["mode"] == "no-calc"


def test_cessation_75h():
    r = run(*BASE, "--revocable-clauses", "none", "--affidavit", *RES, "--cessation", "foreign-beneficiary")
    assert r["cessation"]["section"] == "75ח(ב)"
    r = run(*BASE, "--testamentary", "--revocable-clauses", "none", "--affidavit", "--cessation", "foreign-creator")
    assert r["cessation"]["section"] == "75ח(ג)"


def test_bad_args_rejected():
    assert run("trust-income", "--special", "100:1.5", ok=False).returncode != 0
    assert run("trust-income", "--revocable-clauses", "12", ok=False).returncode != 0
