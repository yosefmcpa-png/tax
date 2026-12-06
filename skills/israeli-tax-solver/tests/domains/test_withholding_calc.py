"""
D16-F06 — מבקר מחשבונים: ניכוי במקור (wht-payment).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py: services_wht_regs 2, interest_dividend_wht_regs 2,
foreign_resident_wht_regs 2, ordinance 164/170/191א/126), ולא דרך calc.py.
שיעורים: שירותים 20% (2(א)) / 30% (2(ב)); דיבידנד לתושב חוץ 30% מהותי (2(ב)(1)) / 25% (2(ב)(2)) / 25% חברת רישומים (2(ג));
170(א) יחיד 25%, חבר בני אדם 126(א)=23%; 191א קנס 15% מהסכומים שלא נוכו.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
A = pytest.approx


def _run(*args, check=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "wht-payment", *args],
                       capture_output=True, text=True, timeout=30)
    if not check:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def test_services_books_ok_20pct():
    # תקנה 2(א) שירותים/נכסים: 20% → 100,000×0.2 = 20,000; נטו 80,000
    r = _run("--kind", "services", "--amount", "100000", "--books-ok")
    assert r["rate"] == A(0.20) and r["withholding"] == A(20000) and r["net_paid_to_recipient"] == A(80000)


def test_services_no_books_30pct():
    # תקנה 2(ב) שירותים: לא הוכח ניהול פנקסים ואין אישור → 30%: 50,000×0.3 = 15,000
    r = _run("--kind", "services", "--amount", "50000", "--no-books-ok")
    assert r["rate"] == A(0.30) and r["withholding"] == A(15000)


def test_services_unknown_books_gives_both_scenarios_no_guess():
    # תקנה 2(א)/(ב): בלי עובדת הפנקסים אין לנחש — שני תרחישים 20,000 / 30,000, withholding=None
    r = _run("--kind", "services", "--amount", "100000")
    assert r["withholding"] is None
    assert sorted(r["scenarios"].values()) == A([20000, 30000])


def test_services_in_kind_added_to_base():
    # תקנה 2(ג): שווה כסף — הבסיס כולל את מה שעלה למשלם: (80,000+20,000)×20% = 20,000
    r = _run("--kind", "services", "--amount", "80000", "--in-kind-cost", "20000", "--books-ok")
    assert r["base"] == A(100000) and r["withholding"] == A(20000)


def test_services_below_threshold_zero():
    # תקנה 2(א) סיפא: תשלום שאינו עולה על הסכום בסעיף 2(ב) לחוק עסקאות גופים ציבוריים — אין ניכוי
    r = _run("--kind", "services", "--amount", "1000", "--below-threshold")
    assert r["withholding"] == 0


def test_services_approved_rate_only_reduces():
    # תקנה 3 (הקטנה בלבד): אישור 5% מוריד מ-20% → 5,000; אישור 40% לא מעלה מעבר ל-20% → 20,000
    low = _run("--kind", "services", "--amount", "100000", "--books-ok", "--approved-rate", "0.05")
    high = _run("--kind", "services", "--amount", "100000", "--books-ok", "--approved-rate", "0.4")
    assert low["withholding"] == A(5000)
    assert high["withholding"] == A(20000)


def test_services_zero_amount():
    # קלט אפס: ניכוי 0 בכל שיעור (2(א))
    r = _run("--kind", "services", "--amount", "0", "--books-ok")
    assert r["withholding"] == 0 and r["net_paid_to_recipient"] == 0


def test_negative_amount_rejected():
    # קלט שלילי נדחה (NONNEG) — לא מחזיר ניכוי שלילי
    r = _run("--kind", "services", "--amount", "-100", "--books-ok", check=False)
    assert r.returncode != 0


def test_services_net_agreed_grossup():
    # גילום (אריתמטיקה): נטו 80,000 ב-20% → ברוטו 80,000/0.8 = 100,000, ניכוי 20,000 (תקנה 2(א))
    r = _run("--kind", "services", "--amount", "80000", "--books-ok", "--net-agreed")
    assert r["gross_up"] == A(100000) and r["withholding"] == A(20000)


def test_foreign_individual_25pct():
    # 170(א): 25 אגורות לכל לירה ליחיד תושב חוץ: 200,000×0.25 = 50,000
    r = _run("--kind", "foreign", "--amount", "200000", "--recipient", "individual", "--no-self-liable")
    assert r["rate"] == A(0.25) and r["withholding"] == A(50000)


def test_foreign_company_126a_23pct():
    # 170(א) + 126(א): חבר בני אדם — 23% (127 בוטל): 100,000×0.23 = 23,000
    r = _run("--kind", "foreign", "--amount", "100000", "--recipient", "company", "--no-self-liable")
    assert r["rate"] == A(0.23) and r["withholding"] == A(23000)


def test_foreign_self_liable_170b_exempt():
    # 170(ב): משלם האחראי בעצמו לפי 108–115 — 170(א) אינו חל → 0
    r = _run("--kind", "foreign", "--amount", "100000", "--recipient", "individual", "--self-liable")
    assert r["withholding"] == 0


def test_foreign_certificate_exempt():
    # תקנה 2(1)–(2) לתקנות תושב חוץ: אישור בכתב על פטור/מס ששולם → 0
    r = _run("--kind", "foreign", "--amount", "100000", "--recipient", "individual", "--no-self-liable", "--certificate", "exempt")
    assert r["withholding"] == 0


def test_foreign_unknown_recipient_no_guess():
    # 170(א): יחיד/חבר בני אדם קובע שיעור — בלי זה אין חישוב
    r = _run("--kind", "foreign", "--amount", "100000", "--no-self-liable")
    assert r["withholding"] is None


def test_foreign_dividend_significant_30pct():
    # תקנה 2(ב)(1) דיבידנד: בעל מניות מהותי ב-12 החודשים שקדמו → 30%: 100,000×0.3 = 30,000
    r = _run("--kind", "foreign-dividend", "--amount", "100000", "--significant-12m")
    assert r["rate"] == A(0.30) and r["withholding"] == A(30000)


def test_foreign_dividend_regular_25pct():
    # תקנה 2(ב)(2): לא מהותי → 25%: 100,000×0.25 = 25,000
    r = _run("--kind", "foreign-dividend", "--amount", "100000", "--no-significant-12m")
    assert r["rate"] == A(0.25) and r["withholding"] == A(25000)


def test_foreign_dividend_nominee_listed_25pct():
    # תקנה 2(ג): מהותי, חברה בבורסה, מניות בחברת רישומים → 25% (במקום 30%): 40,000×0.25 = 10,000
    r = _run("--kind", "foreign-dividend", "--amount", "40000", "--significant-12m", "--nominee-listed")
    assert r["rate"] == A(0.25) and r["withholding"] == A(10000)


def test_foreign_dividend_unknown_significance_scenarios():
    # תקנה 2(ב): בלי עובדת מהותיות — תרחישים 30,000 / 25,000, אין ניכוי יחיד
    r = _run("--kind", "foreign-dividend", "--amount", "100000")
    assert r["withholding"] is None and sorted(r["scenarios"].values()) == A([25000, 30000])


def test_fine_191a_15pct_of_unwithheld_tax():
    # 191א: קנס 15% מהסכומים שלא נוכו (פירוש: המס): מס 20,000 → קנס 3,000
    r = _run("--kind", "services", "--amount", "100000", "--books-ok", "--not-withheld", "--no-reasonable-excuse")
    assert r["fine_191a"]["applies"] is True and r["fine_191a"]["amount"] == A(3000)


def test_fine_191a_reasonable_excuse_zero():
    # 191א: "בלי הצדק סביר" — עם צדק סביר אין קנס
    r = _run("--kind", "services", "--amount", "100000", "--books-ok", "--not-withheld", "--reasonable-excuse")
    assert r["fine_191a"]["applies"] is False and r["fine_191a"]["amount"] == 0


def test_fine_191a_excuse_unknown_asks():
    # 191א: אם לא ידוע צדק סביר — לא מחליטים; מבקשים עובדה
    r = _run("--kind", "services", "--amount", "100000", "--books-ok", "--not-withheld")
    assert r["fine_191a"]["applies"] is None and r["fine_191a"]["amount_if_no_excuse"] == A(3000)


def test_fine_191a_applies_to_foreign_170():
    # 191א מנוסח במפורש גם ל-170: יחיד תושב חוץ 100,000 → מס 25,000 → קנס 3,750
    r = _run("--kind", "foreign", "--amount", "100000", "--recipient", "individual", "--no-self-liable",
             "--not-withheld", "--no-reasonable-excuse")
    assert r["fine_191a"]["amount"] == A(3750)


def test_fine_191a_on_grossed_up_tax():
    # 2(א)+191א: נטו 80,000 → ברוטו 100,000, מס 20,000, קנס 15%×20,000 = 3,000
    r = _run("--kind", "services", "--amount", "80000", "--books-ok", "--net-agreed", "--not-withheld", "--no-reasonable-excuse")
    assert r["withholding"] == A(20000) and r["fine_191a"]["amount"] == A(3000)
