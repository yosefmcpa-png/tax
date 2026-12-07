"""
D13-F06 — ביקורת עצמאית של calc.py residency-days ו-olim (סעיפים 1, 14, 97(ב), 91(ב), ביטוח לאומי 350א).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 1|14|97|91, lookup.py ni 350א), לא דרך calc.py.
עובדות מהחוק:
  1 "תושב ישראל" (א)(2): חזקה — 183 ימים בשנת המס; או 30 ימים בשנת המס וסך 425 ימים בשנת המס+שנתיים שקדמו.
  1 "תושב חוץ": 183 ימים לפחות מחוץ לישראל בכל אחת משנת המס והשנה שאחריה + מרכז חיים לא בישראל בשתי השנים הבאות.
  14(א): עולה/ותיק — פטור 10 שנים; 14(ג): תושב חוזר (6 שנים כתושב חוץ) — 5 שנים; ותיק: 10 שנים (5 למי שהיה תושב 2007–2009).
  14(ב)(1): שנת הסתגלות — הודעה בתוך 90 ימים מיום ההגעה.
  97(ב)(3): פטור לינארי אחרי 10 שנים; 91(ב): 25% (30% בעל מניות מהותי).
  350א: הוראת שעה 1.1.2026–31.12.2035, חמש שנים מאשרת/תעודת עולה.
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"


def _run(cmd, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", cmd, *args],
                          capture_output=True, text=True, timeout=30)


def run(cmd, *args):
    r = _run(cmd, *args)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def res(*args):
    return run("residency-days", *args)


def olim(*args):
    return run("olim", *args)


# ── סעיף 1: חזקת 183 ימים ────────────────────────────────────────────────────
@pytest.mark.parametrize("days,expected", [(182, False), (183, True), (184, True), (366, True)])
def test_s1_183_day_threshold(days, expected):
    # סעיף 1 "תושב ישראל" (א)(2)(א): 183 ימים או יותר — גבול 182/183
    r = res("--days-year", str(days), "--days-prev1", "0", "--days-prev2", "0")
    assert r["presumption_183"] is expected
    assert r["presumed_resident"] is expected  # עם 0 בשנים הקודמות, 425 לא מתקיים


def test_s1_zero_days_no_presumption():
    # סעיף 1 (א)(2): 0 ימים — אין חזקה (בדיקת קלט אפס)
    r = res("--days-year", "0")
    assert r["presumed_resident"] is False and r["presumption_30_425"] is False


# ── סעיף 1: חזקת 30 ימים + 425 ───────────────────────────────────────────────
def test_s1_425_exact_boundary_true():
    # (א)(2)(ב): 100+200+125 = 425 → חזקה
    r = res("--days-year", "100", "--days-prev1", "200", "--days-prev2", "125")
    assert r["days_3y_total"] == 425 and r["presumption_30_425"] is True and r["presumed_resident"] is True


def test_s1_424_just_below():
    # (א)(2)(ב): 100+200+124 = 424 → אין חזקה
    r = res("--days-year", "100", "--days-prev1", "200", "--days-prev2", "124")
    assert r["days_3y_total"] == 424 and r["presumption_30_425"] is False and r["presumed_resident"] is False


def test_s1_30_days_minimum_in_tax_year():
    # (א)(2)(ב): 30 ימים בשנת המס — 30+200+195=425 → חזקה; 29 ימים עם סך 761 → אין (תנאי 30 לא מתקיים)
    assert res("--days-year", "30", "--days-prev1", "200", "--days-prev2", "195")["presumed_resident"] is True
    r29 = res("--days-year", "29", "--days-prev1", "366", "--days-prev2", "366")
    assert r29["presumption_30_425"] is False and r29["presumed_resident"] is False


def test_s1_182_plus_prior_years_reaches_425():
    # 182 ימים (אין 183) + 243 + 0 = 425 → חזקה מכוח (ב)
    r = res("--days-year", "182", "--days-prev1", "243", "--days-prev2", "0")
    assert r["presumption_183"] is False and r["presumption_30_425"] is True and r["presumed_resident"] is True


def test_s1_missing_prior_years_undetermined():
    # 182 ימים ללא נתוני שנים קודמות — לא ניתן לקבוע (None) ויש עובדה חסרה
    r = res("--days-year", "182")
    assert r["presumed_resident"] is None and r["missing_facts"]


def test_s1_183_overrides_missing_prior_years():
    # 183 ימים מספיקים לחזקה גם בלי נתוני עבר
    assert res("--days-year", "183")["presumed_resident"] is True


# ── סעיף 1 "תושב חוץ" ────────────────────────────────────────────────────────
@pytest.mark.parametrize("ay,an,center,expected", [
    (183, 183, True, True),     # שתי השנים בגבול + מרכז חיים מחוץ לישראל
    (183, 182, True, False),    # שנה אחת מתחת ל-183
    (182, 300, True, False),    # שנת המס מתחת ל-183
    (366, 366, False, False),   # מרכז חיים בישראל — לא תושב חוץ
])
def test_s1_toshav_hutz_conditions(ay, an, center, expected):
    # סעיף 1 "תושב חוץ" (א)+(ב)
    args = ["--days-year", "0", "--abroad-year", str(ay), "--abroad-next", str(an)]
    args.append("--center-abroad-two-after" if center else "--no-center-abroad-two-after")
    assert res(*args)["toshav_hutz_conditions_met"] is expected


def test_s1_toshav_hutz_center_unknown():
    # (ב) — אם אין נתון על מרכז חיים אי אפשר לקבוע
    r = res("--days-year", "0", "--abroad-year", "200", "--abroad-next", "200")
    assert r["toshav_hutz_conditions_met"] is None and r["missing_facts"]


def test_s1_input_validation_negative_and_over_366():
    # קלט שלילי / מעל 366 ימים נדחה
    assert _run("residency-days", "--days-year", "-1").returncode != 0
    assert _run("residency-days", "--days-year", "367").returncode != 0


# ── סעיף 14: תקופות פטור ─────────────────────────────────────────────────────
def test_s14a_oleh_ten_years_through_day_before_anniversary():
    # 14(א): 10 שנים מ-15.3.2026 → עד 14.3.2036 (הנחת "עד היום שלפני יום השנה")
    r = olim("--status", "oleh", "--arrival-date", "2026-03-15")
    assert r["category"] == "oleh" and r["income_exempt_years"] == 10
    assert r["income_exempt_through"] == "2036-03-14"


@pytest.mark.parametrize("deadline_gap,in_time", [(0, True), (1, False)])
def test_s14b1_adaptation_notice_90_days(deadline_gap, in_time):
    # 14(ב)(1): הודעה בתוך 90 ימים מההגעה. 15.3.2026 + 90 = 13.6.2026 (ידני: 16 מרץ + 30 אפר + 31 מאי + 13 יוני)
    r = olim("--status", "oleh", "--arrival-date", "2026-03-15")
    assert r["adaptation_notice_deadline"] == "2026-06-13"
    assert r["adaptation_year_through"] == "2027-03-14"
    notice = "2026-06-13" if deadline_gap == 0 else "2026-06-14"
    r = olim("--status", "oleh", "--arrival-date", "2026-03-15", "--adaptation-notice-date", notice)
    assert r["adaptation_notice_in_time"] is in_time


def test_s14b_adaptation_across_leap_year():
    # 14(ב)(1): הגעה 1.1.2028 (שנה מעוברת): 1.1 + 90 יום = 31 (ינואר) + 29 (פברואר) + 30 = 31.3.2028
    r = olim("--status", "oleh", "--arrival-date", "2028-01-01")
    assert r["adaptation_notice_deadline"] == "2028-03-31"
    assert r["adaptation_year_through"] == "2028-12-31"


def test_s14c_returning_6_years_gets_5_year_exemption_no_adaptation():
    # 14(ג): תושב חוזר (6 שנים לפחות כתושב חוץ) — 5 שנים; שנת הסתגלות 14(ב) אינה חלה (עולה/ותיק בלבד)
    r = olim("--status", "returning", "--arrival-date", "2026-01-01", "--years-abroad", "6", "--no-resident-2007-2009")
    assert r["category"] == "returning" and r["income_exempt_years"] == 5
    assert r["income_exempt_through"] == "2030-12-31"
    assert "adaptation_notice_deadline" not in r


def test_s14_returning_below_6_years_none():
    # 14(ג): פחות מ-6 שנים (ו-14(א) דורש 10) — אין מעמד
    r = olim("--status", "returning", "--arrival-date", "2026-01-01", "--years-abroad", "5.99", "--no-resident-2007-2009")
    assert r["category"] == "none" and "income_exempt_years" not in r


def test_s14a_veteran_returning_boundaries_10_and_5_for_2007_2009():
    # 14(א) "תושב חוזר ותיק": 10 שנים רצופות; 5 למי שהיה לתושב בשנות המס 2007–2009
    r10 = olim("--status", "returning", "--arrival-date", "2026-01-01", "--years-abroad", "10", "--no-resident-2007-2009")
    assert r10["category"] == "veteran-returning" and r10["income_exempt_years"] == 10
    r9 = olim("--status", "returning", "--arrival-date", "2026-01-01", "--years-abroad", "9.99", "--no-resident-2007-2009")
    assert r9["category"] == "returning"
    r5 = olim("--status", "returning", "--arrival-date", "2026-01-01", "--years-abroad", "5", "--resident-2007-2009")
    assert r5["category"] == "veteran-returning" and r5["income_exempt_years"] == 10


# ── סעיף 97(ב): רווח הון ──────────────────────────────────────────────────────


def gain_args(sale, gain, extra=()):
    base = ["--status", "oleh", "--arrival-date", "2024-01-01", "--purchase-date", "2020-01-01",
            "--no-gift-exempt", "--sale-date", sale, "--real-gain", str(gain)]
    return base + list(extra)


def test_s97b1_sale_within_10_years_fully_exempt():
    # 97(ב)(1): מכירה בתוך 10 שנים מ-1.1.2024 (עד 31.12.2033) — פטור מלא
    r = olim(*gain_args("2033-12-31", 1_000_000))
    assert r["gain_exempt"] == 1_000_000 and r["gain_taxable"] == 0 and r["gain_tax"] == 0


def test_s97b3_sale_on_ten_year_boundary_no_tax():
    # 97(ב)(3): מכירה ב-1.1.2034 (תום 10 שנים) — היחס 1, אין חלק חייב
    r = olim(*gain_args("2034-01-01", 1_000_000))
    assert r["gain_taxable"] == pytest.approx(0, abs=1e-6)


def test_s97b3_linear_exemption_after_10_years_25_percent():
    # 97(ב)(3): רכישה 1.1.2020, תום 10 שנים 1.1.2034, מכירה 1.1.2039.
    # ימים רכישה→תום: 14 שנים = 14*365 + 4 מעוברות (2020,24,28,32) = 5114; רכישה→מכירה: 19 שנים = 19*365 + 5 (…2036) = 6940
    # חייב = 1,000,000 × (1 − 5114/6940) = 263,112.4; מס 25% (91(ב)(1)) = 65,778.1
    r = olim(*gain_args("2039-01-01", 1_000_000))
    assert r["linear_ratio"] == pytest.approx(5114 / 6940)
    assert r["gain_taxable"] == pytest.approx(1_000_000 * (6940 - 5114) / 6940)
    assert r["gain_rate"] == 0.25
    assert r["gain_tax"] == pytest.approx(1_000_000 * 1826 / 6940 * 0.25)


def test_s97b3_linear_significant_shareholder_30_percent():
    # 97(ב)(3)+91(ב)(2): בעל מניות מהותי — 30% על אותו חלק חייב (263,112.4 × 30% = 78,933.7)
    r = olim(*gain_args("2039-01-01", 1_000_000, ["--significant"]))
    assert r["gain_rate"] == 0.30
    assert r["gain_tax"] == pytest.approx(1_000_000 * 1826 / 6940 * 0.30)


@pytest.mark.parametrize("gain", [0, -50_000])
def test_s97b_zero_or_negative_gain_no_tax(gain):
    # 97(ב): אפס / הפסד — אין מס (קלט אפס/שלילי)
    r = olim(*gain_args("2039-01-01", gain))
    assert r["gain_tax"] == 0 and r["gain_taxable"] == 0


def test_s97b_asset_bought_after_arrival_not_covered():
    # 97(ב)(1): "נכס שהיה לו מחוץ לישראל" — נרכש אחרי ההגעה (2025 > 1.1.2024) — אין פטור לפי 97(ב)
    r = olim("--status", "oleh", "--arrival-date", "2024-01-01", "--purchase-date", "2025-01-01", "--no-gift-exempt",
             "--sale-date", "2026-01-01", "--real-gain", "100000")
    assert "gain_tax" not in r and "gain_exempt" not in r


def test_s97b1_exempt_gift_asset_excluded():
    # 97(ב)(1) "נכס" — למעט נכס שהגיע במתנה פטורה לפי 97(א)(5) מ-1.1.2007: אין פטור
    r = olim("--status", "oleh", "--arrival-date", "2024-01-01", "--purchase-date", "2020-01-01", "--gift-exempt",
             "--sale-date", "2025-01-01", "--real-gain", "100000")
    assert r["gain_exempt"] == 0 and "gain_tax" not in r


def test_s97b2_returning_israel_linked_asset_not_exempt():
    # 97(ב)(2): זכות (במישרין/בעקיפין) בנכס בישראל — הפטור אינו חל על תושב חוזר
    r = olim("--status", "returning", "--arrival-date", "2024-01-01", "--years-abroad", "7", "--no-resident-2007-2009",
             "--purchase-date", "2020-01-01", "--no-gift-exempt", "--israel-linked",
             "--sale-date", "2025-01-01", "--real-gain", "100000")
    assert "gain_tax" not in r


def test_s97b2_returning_not_linked_exempt_within_10_years():
    # 97(ב)(2): תושב חוזר, נכס זר שאינו קשור לישראל, נמכר בתוך 10 שנים — פטור מלא
    r = olim("--status", "returning", "--arrival-date", "2024-01-01", "--years-abroad", "7", "--no-resident-2007-2009",
             "--purchase-date", "2020-01-01", "--no-gift-exempt", "--no-israel-linked",
             "--sale-date", "2025-01-01", "--real-gain", "100000")
    assert r["gain_exempt"] == 100000 and r["gain_tax"] == 0


# ── ביטוח לאומי 350א ─────────────────────────────────────────────────────────
def test_ni350a_window_five_years_inside_temporary_provision():
    # 350א(א): חמש שנים מאשרת עולה; הוראת שעה מ-1.1.2026. אשרה 1.6.2024 → עד 31.5.2029
    r = olim("--status", "oleh", "--arrival-date", "2024-06-01", "--certificate-date", "2024-06-01", "--country-in-schedule")
    assert r["ni_350a_window_through"] == "2029-05-31"


def test_ni350a_window_ended_before_2026_no_exemption():
    # אשרה 1.6.2020 → החלון הסתיים 31.5.2025, לפני תחילת ההוראה (1.1.2026) — אין פטור
    r = olim("--status", "oleh", "--arrival-date", "2020-06-01", "--certificate-date", "2020-06-01", "--country-in-schedule")
    assert r["ni_350a_window_through"] is None


def test_ni350a_window_capped_at_end_of_2035():
    # הוראת שעה עד 31.12.2035: אשרה 1.1.2032 → חמש שנים עד 31.12.2036, מוגבל ל-31.12.2035
    r = olim("--status", "oleh", "--arrival-date", "2032-01-01", "--certificate-date", "2032-01-01", "--country-in-schedule")
    assert r["ni_350a_window_through"] == "2035-12-31"


def test_ni350a_country_not_in_schedule():
    # 350א(א): מדינה שאינה בלוח ט"ז1 — אין פטור
    r = olim("--status", "oleh", "--arrival-date", "2026-03-15", "--certificate-date", "2026-03-15", "--no-country-in-schedule")
    assert r["ni_350a_country_in_schedule"] is False
    assert any("אין פטור" in n for n in r["notes"])


def test_ni350a_boundary_certificate_2021_01_02():
    # 350א(א): "טרם חלפו חמש שנים" — אשרה 2.1.2021: החמש שנים נגמרות 1.1.2026, יום תחילת ההוראה → חלון קיים (עד 1.1.2026)
    r = olim("--status", "oleh", "--arrival-date", "2026-03-15", "--certificate-date", "2021-01-02", "--country-in-schedule")
    assert r["ni_350a_window_through"] == "2026-01-01"
