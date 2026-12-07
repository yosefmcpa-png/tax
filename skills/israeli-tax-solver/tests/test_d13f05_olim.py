"""
D13-F05 — calc.py residency-days / olim: תושבות (סעיף 1), עולים ותושבים חוזרים (14, 97(ב), 350א לב"ל).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 1|14|97 ; lookup.py ni 350א), לא דרך calc.py:
  1. חזקות: 183 ימים → חזקה. 100+200+150=450 (>=425, ו-100>=30) → חזקה. 100+150+150=400 → אין. 29 ימים → אין (גם אם 425+).
  2. תושב חוץ: 200 ו-190 ימים בחו"ל (>=183 בכל אחת) + מרכז חיים בחו"ל → כן; 200 ו-150 → לא.
  3. עולה 1.1.2021 → פטור עד וכולל 31.12.2030 (10 שנים); הודעת הסתגלות עד 1.4.2021 (1.1.2021 + 90 ימים: ינואר 30 + פברואר 28 + מרץ 31 = 89 → 1.4.2021 הוא יום 90).
  4. 97(ב)(3): עלה 1.1.2021 → תום 10 שנים 1.1.2031. נכס נרכש 1.1.2011, נמכר 1.1.2041, רווח ריאלי 600,000.
     ימים 2011-01-01→2031-01-01 = 20×365 + 5 ימים מעוברים (2012,16,20,24,28) = 7,305.
     ימים 2011-01-01→2041-01-01 = 30×365 + 8 (2012,16,20,24,28,32,36,40) = 10,958.
     פטור = 600,000 × 7,305/10,958 = 399,981.75 ; חייב = 200,018.25 ; מס 25% = 50,004.56
     בעל מניות מהותי 30%: 60,005.47
  5. נמכר בתוך 10 שנים (30.12.2030): פטור מלא. מתנה פטורה 97(א)(5): אין פטור. נרכש אחרי ההגעה: אין חישוב.
  6. תושב חוזר: 7 שנים בחו"ל → 14(ג): 5 שנים, עד 31.12.2025 למי ששב 1.1.2021. 10 שנים → ותיק. 5 שנים ללא 2007–2009 → לא תושב חוזר; עם 2007–2009 → ותיק (5).
  7. 350א: אשרה 10.2.2026 → חלון עד 9.2.2031; אשרה 1.1.2020 → הסתיים 31.12.2024 → אין חלון.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


# ── residency-days ───────────────────────────────────────────────
def test_presumption_183():
    assert run("residency-days", "--days-year", "183")["presumed_resident"] is True


def test_presumption_425():
    r = run("residency-days", "--days-year", "100", "--days-prev1", "200", "--days-prev2", "150")
    assert r["presumed_resident"] is True and r["days_3y_total"] == 450


def test_no_presumption_400():
    r = run("residency-days", "--days-year", "100", "--days-prev1", "150", "--days-prev2", "150")
    assert r["presumed_resident"] is False and r["missing_facts"]  # שואל על מרכז חיים


def test_under_30_days_no_presumption_even_if_425():
    r = run("residency-days", "--days-year", "29", "--days-prev1", "366", "--days-prev2", "366")
    assert r["presumed_resident"] is False


def test_missing_previous_years_asks():
    r = run("residency-days", "--days-year", "100")
    assert r["presumed_resident"] is None and any("425" in m for m in r["missing_facts"])


def test_toshav_hutz():
    base = ["residency-days", "--days-year", "10"]
    assert run(*base, "--abroad-year", "200", "--abroad-next", "190", "--center-abroad-two-after")["toshav_hutz_conditions_met"] is True
    assert run(*base, "--abroad-year", "200", "--abroad-next", "150", "--center-abroad-two-after")["toshav_hutz_conditions_met"] is False
    assert run(*base, "--abroad-year", "200", "--abroad-next", "190")["toshav_hutz_conditions_met"] is None


def test_days_over_366_rejected():
    assert run("residency-days", "--days-year", "400", ok=False).returncode != 0


# ── olim ─────────────────────────────────────────────────────────
OL = ["olim", "--status", "oleh", "--arrival-date", "2021-01-01"]


def test_oleh_periods_and_adaptation():
    r = run(*OL, "--adaptation-notice-date", "2021-04-01")
    assert r["category"] == "oleh" and r["income_exempt_through"] == "2030-12-31"
    assert r["adaptation_notice_deadline"] == "2021-04-01" and r["adaptation_notice_in_time"] is True
    assert run(*OL, "--adaptation-notice-date", "2021-04-02")["adaptation_notice_in_time"] is False


def test_linear_exemption_after_10_years():
    sale = ["--purchase-date", "2011-01-01", "--sale-date", "2041-01-01", "--real-gain", "600000", "--no-gift-exempt"]
    r = run(*OL, *sale)
    assert r["gain_exempt"] == pytest.approx(399981.75, abs=0.01)
    assert r["gain_taxable"] == pytest.approx(200018.25, abs=0.01)
    assert r["gain_tax"] == pytest.approx(50004.56, abs=0.01)
    assert run(*OL, *sale, "--significant")["gain_tax"] == pytest.approx(60005.47, abs=0.01)


def test_sale_within_10_years_fully_exempt():
    r = run(*OL, "--purchase-date", "2011-01-01", "--sale-date", "2030-12-31", "--real-gain", "600000", "--no-gift-exempt")
    assert r["gain_exempt"] == 600000 and r["gain_tax"] == 0


def test_gift_asset_and_post_arrival_purchase_not_exempt():
    r = run(*OL, "--purchase-date", "2011-01-01", "--sale-date", "2025-01-01", "--real-gain", "100000", "--gift-exempt")
    assert r["gain_exempt"] == 0.0 and "gain_tax" not in r
    r = run(*OL, "--purchase-date", "2022-01-01", "--sale-date", "2025-01-01", "--real-gain", "100000", "--no-gift-exempt")
    assert "gain_exempt" not in r and any("לא" in n or "אינו" in n for n in r["notes"])


def test_missing_gift_fact_is_asked_not_guessed():
    r = run(*OL, "--purchase-date", "2011-01-01", "--sale-date", "2025-01-01", "--real-gain", "100000")
    assert any("97(א)(5)" in m for m in r["missing_facts"])


def test_returning_categories():
    def cat(years, *extra):
        return run("olim", "--status", "returning", "--arrival-date", "2021-01-01", "--years-abroad", years, *extra)
    r = cat("7", "--no-resident-2007-2009")
    assert r["category"] == "returning" and r["income_exempt_years"] == 5 and r["income_exempt_through"] == "2025-12-31"
    assert cat("10", "--no-resident-2007-2009")["category"] == "veteran-returning"
    assert cat("5", "--no-resident-2007-2009")["category"] == "none"
    assert cat("5", "--resident-2007-2009")["category"] == "veteran-returning"
    assert "adaptation_year_through" not in r                      # 14(ב) — לא לתושב חוזר רגיל


def test_returning_without_years_asks():
    r = run("olim", "--status", "returning", "--arrival-date", "2021-01-01")
    assert r["category"] == "unknown" and r["missing_facts"]


def test_ni_350a_window():
    r = run("olim", "--status", "oleh", "--arrival-date", "2026-02-10", "--certificate-date", "2026-02-10", "--country-in-schedule")
    assert r["ni_350a_window_through"] == "2031-02-09"
    r = run("olim", "--status", "oleh", "--arrival-date", "2020-01-01", "--certificate-date", "2020-01-01", "--country-in-schedule")
    assert r["ni_350a_window_through"] is None
    r = run("olim", "--status", "oleh", "--arrival-date", "2026-02-10", "--certificate-date", "2026-02-10")
    assert any("ט\"ז1" in m for m in r["missing_facts"])


def test_existing_commands_unchanged():
    assert run("exit-tax", "--cost", "100000", "--sale-price", "300000", "--purchase-date", "2015-01-01",
               "--departure-date", "2020-01-01", "--sale-date", "2025-01-01")["tax"] > 0
