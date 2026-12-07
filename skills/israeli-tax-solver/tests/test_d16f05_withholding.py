"""
D16-F05 — calc.py wht-payment: ניכוי במקור (164, 170, 191א; תקנות שירותים/נכסים 2–3; תקנות ריבית/דיבידנד 2(ב),(ג)).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py), לא דרך calc.py:
  S1: שירותים 100,000, פנקסים תקינים → 2(א) 20% = 20,000; נטו 80,000
  S2: אותו תשלום, ללא פנקסים/אישור → 2(ב) 30% = 30,000
  S3: 100,000 + שווה כסף שעלה 40,000 (2(ג)) → בסיס 140,000 × 20% = 28,000
  S4: אישור הקטנה (תקנה 3) 10% על 100,000 (ללא פנקסים, 30% בדין) → 10,000; אישור 40% (גבוה מהדין) → 30%
  S5: תושב חוץ יחיד 100,000 → 170(א) 25 אגורות לכל לירה = 25,000
  S6: תושב חוץ חבר בני אדם 100,000 → 126(א) 23% = 23,000
  S7: דיבידנד לתושב חוץ 200,000: מהותי 30% = 60,000; אחר 25% = 50,000; מהותי+חברת רישומים 25% = 50,000
  S8: גילום: נטו 200,000 בשיעור 30% → ברוטו 200,000/0.7 = 285,714.29; מס 85,714.29
  S9: קנס 191א: מס שלא נוכה 20,000 × 15% = 3,000; עם צדק סביר — 0
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "wht-payment", *args],
                       capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_services_with_books_20pct():
    r = run("--kind", "services", "--amount", "100000", "--books-ok")
    assert r["rate"] == pytest.approx(0.20) and r["withholding"] == pytest.approx(20000)
    assert r["net_paid_to_recipient"] == pytest.approx(80000)


def test_services_no_books_30pct():
    r = run("--kind", "services", "--amount", "100000", "--no-books-ok")
    assert r["rate"] == pytest.approx(0.30) and r["withholding"] == pytest.approx(30000)


def test_services_books_unknown_asks_instead_of_guessing():
    r = run("--kind", "services", "--amount", "100000")
    assert r["withholding"] is None and r["rate"] is None
    assert r["scenarios"] == {"20%": pytest.approx(20000), "30%": pytest.approx(30000)}
    assert any("פנקסים קבילים" in m for m in r["missing_facts"])


def test_services_in_kind_added_to_base():
    r = run("--kind", "services", "--amount", "100000", "--in-kind-cost", "40000", "--books-ok")
    assert r["base"] == pytest.approx(140000) and r["withholding"] == pytest.approx(28000)


def test_services_approved_rate_only_reduces():
    r = run("--kind", "services", "--amount", "100000", "--no-books-ok", "--approved-rate", "0.1")
    assert r["withholding"] == pytest.approx(10000) and r["statutory_rate"] == pytest.approx(0.30)
    r = run("--kind", "services", "--amount", "100000", "--no-books-ok", "--approved-rate", "0.4")
    assert r["rate"] == pytest.approx(0.30)


def test_services_below_threshold_exempt_and_unknown_flagged():
    r = run("--kind", "services", "--amount", "1000", "--below-threshold")
    assert r["withholding"] == 0
    assert any("עסקאות גופים ציבוריים" in m for m in run("--kind", "services", "--amount", "1000", "--books-ok")["missing_facts"])


def test_foreign_individual_25pct():
    r = run("--kind", "foreign", "--amount", "100000", "--recipient", "individual", "--no-self-liable")
    assert r["withholding"] == pytest.approx(25000) and r["missing_facts"] == []


def test_foreign_company_uses_126a():
    r = run("--kind", "foreign", "--amount", "100000", "--recipient", "company", "--no-self-liable")
    assert r["rate"] == pytest.approx(0.23) and r["withholding"] == pytest.approx(23000)


def test_foreign_self_liable_170b_and_certificate_exempt():
    assert run("--kind", "foreign", "--amount", "100000", "--self-liable")["withholding"] == 0
    assert run("--kind", "foreign", "--amount", "100000", "--certificate", "exempt")["withholding"] == 0


def test_foreign_recipient_unknown_not_guessed():
    r = run("--kind", "foreign", "--amount", "100000", "--no-self-liable")
    assert r["withholding"] is None and any("יחיד או חבר בני אדם" in m for m in r["missing_facts"])


def test_foreign_dividend_rates():
    assert run("--kind", "foreign-dividend", "--amount", "200000", "--significant-12m")["withholding"] == pytest.approx(60000)
    assert run("--kind", "foreign-dividend", "--amount", "200000", "--no-significant-12m")["withholding"] == pytest.approx(50000)
    assert run("--kind", "foreign-dividend", "--amount", "200000", "--significant-12m", "--nominee-listed")["withholding"] == pytest.approx(50000)


def test_foreign_dividend_unknown_status_gives_both_scenarios():
    r = run("--kind", "foreign-dividend", "--amount", "200000")
    assert r["withholding"] is None
    assert r["scenarios"] == {"30%": pytest.approx(60000), "25%": pytest.approx(50000)}


def test_net_agreed_gross_up():
    r = run("--kind", "foreign-dividend", "--amount", "200000", "--significant-12m", "--net-agreed")
    assert r["gross_up"] == pytest.approx(200000 / 0.7)
    assert r["withholding"] == pytest.approx(200000 / 0.7 * 0.3)
    assert r["net_paid_to_recipient"] == pytest.approx(200000)


def test_fine_191a():
    r = run("--kind", "services", "--amount", "100000", "--books-ok", "--not-withheld", "--no-reasonable-excuse")
    assert r["fine_191a"]["amount"] == pytest.approx(3000)
    r = run("--kind", "services", "--amount", "100000", "--books-ok", "--not-withheld", "--reasonable-excuse")
    assert r["fine_191a"]["amount"] == 0
    r = run("--kind", "services", "--amount", "100000", "--books-ok", "--not-withheld")
    assert r["fine_191a"]["applies"] is None and any("צדק סביר" in m for m in r["missing_facts"])


def test_invalid_rate_rejected():
    assert run("--kind", "services", "--amount", "1", "--approved-rate", "1.5", ok=False).returncode != 0
