"""
D22-F06 — ביקורת עצמאית של calc.py procedures-timeline (שומות, השגות, ערעורים והתיישנות).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py ordinance 145/147/150/152/153/238; it_appeal_regs 2;
limitation_law 5; interpretation_law 10), לא דרך calc.py. ימי השבוע אומתו בנפרד (date -d), אינם נגזרים מהקוד הנבדק.
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import calc  # noqa: E402

D = date.fromisoformat


def tl(**kw):
    return calc.procedures_timeline_calc(**kw)


def row(r, key):
    return next(x for x in r["rows"] if x["key"] == key)


def keys(r):
    return {x["key"] for x in r["rows"]}


# ── 150(א) + 10 לחוק הפרשנות: 30 יום, יום ההמצאה לא נמנה, שבת → ראשון ──
def test_150a_objection_30_days_exclude_service_day():
    # 150(א) + 10(א): הומצא 2.3.2026 → 30 יום → 1.4.2026 (רביעי), ללא הזזה
    r = tl(served=D("2026-03-02"))
    x = row(r, "objection")
    assert x["date"] == "2026-04-01" and x["raw"] == "2026-04-01"


def test_150a_objection_saturday_rolls_to_sunday():
    # 150(א) + 10(ג): הומצא 1.1.2026 → 31.1.2026 (שבת) → ראשון 1.2.2026; raw נשמר
    r = tl(served=D("2026-01-01"))
    x = row(r, "objection")
    assert x["raw"] == "2026-01-31" and x["date"] == "2026-02-01"


def test_150a_objection_crosses_year_boundary():
    # 150(א): הומצא 2.12.2026 (רביעי) → 1.1.2027 (שישי)
    assert row(tl(served=D("2026-12-02")), "objection")["date"] == "2027-01-01"


def test_150a_late_objection_warning_boundary():
    # 150(א): המועד 1.4.2026; הגשה ביום האחרון — ללא אזהרה; יום אחריו — אזהרת הארכה
    ok = tl(served=D("2026-03-02"), objection_filed=D("2026-04-01"))
    late = tl(served=D("2026-03-02"), objection_filed=D("2026-04-02"))
    assert not any("הארכה" in w for w in ok["warnings"])
    assert any("הארכה" in w for w in late["warnings"])


def test_150a_late_warning_uses_rolled_deadline():
    # 150(א)+10(ג): המועד האחרון 31.1.2026 (שבת) → 1.2.2026; הגשה ב-1.2.2026 בזמן
    r = tl(served=D("2026-01-01"), objection_filed=D("2026-02-01"))
    assert not any("הארכה" in w for w in r["warnings"])


# ── 238(א): דואר רשום — יום הששי שלאחר המשלוח ──
def test_238a_registered_mail_sixth_day():
    # 238(א): נשלח 2.2.2026 → הומצא 8.2.2026 → השגה 30 יום → 10.3.2026 (שלישי)
    r = tl(mailed=D("2026-02-02"))
    assert r["service_date"] == "2026-02-08"
    assert row(r, "objection")["date"] == "2026-03-10"


def test_238a_mailed_friday_and_month_end():
    # 238(א): נשלח 6.2.2026 (שישי) → הומצא 12.2.2026; השגה: 12.2 + 30 = 14.3.2026 (שבת) → 15.3.2026
    r = tl(mailed=D("2026-02-06"))
    assert r["service_date"] == "2026-02-12"
    x = row(r, "objection")
    assert x["raw"] == "2026-03-14" and x["date"] == "2026-03-15"


def test_238a_actual_service_wins_over_mailing_with_warning():
    # 238(א): הוזנו גם המצאה בפועל וגם משלוח — לפי הבפועל, עם אזהרה
    r = tl(served=D("2026-03-02"), mailed=D("2026-02-02"))
    assert r["service_date"] == "2026-03-02"
    assert any("238" in w for w in r["warnings"])


# ── 145(א)(2), (2א): ארבע שנים מתום שנת ההגשה; גבול שנה ──
def test_145a2_year_boundary_dec31_vs_jan1():
    # 145(א)(2): הוגש 31.12.2025 → 31.12.2029; הוגש 1.1.2026 → 31.12.2030
    a = tl(filing_date=D("2025-12-31"))
    b = tl(filing_date=D("2026-01-01"))
    assert row(a, "review_145a2")["date"] == "2029-12-31"
    assert row(b, "review_145a2")["date"] == "2030-12-31"


def test_145a2_end_on_saturday_rolls():
    # 145(א)(2)+10(ג): הוגש 2018 → 31.12.2022 (שבת) → 1.1.2023; 145(א)(2א): שנה נוספת → 31.12.2023
    r = tl(filing_date=D("2018-05-01"))
    x = row(r, "review_145a2")
    assert x["raw"] == "2022-12-31" and x["date"] == "2023-01-01"
    assert row(r, "fix_145a2a")["date"] == "2023-12-31"


# ── 145(א)(3): ששה חדשים, 10(ב) סוף חודש חסר ──
def test_145a3_six_months_short_month_and_leap():
    # 145(א)(3)+10(ב): 31.8.2024 → פברואר 2025 (28 יום) → 28.2.2025 (שישי)
    assert row(tl(filing_date=D("2024-08-31")), "fix_145a3")["date"] == "2025-02-28"
    # 31.8.2023 → 29.2.2024 (שנה מעוברת, חמישי)
    assert row(tl(filing_date=D("2023-08-31")), "fix_145a3")["date"] == "2024-02-29"
    # 31.12.2023 → 30.6.2024 (יוני 30 יום; ראשון)
    assert row(tl(filing_date=D("2023-12-31")), "fix_145a3")["date"] == "2024-06-30"


# ── 152(ג): המאוחר מבין 4 שנים מתום שנת ההגשה / שנה מהשגה ──
def test_152c_objection_late_year_extends_beyond_four_years():
    # 152(ג): הוגש דוח 2020 → 31.12.2024; השגה 10.3.2025 → +שנה = 10.3.2026 (המאוחר)
    # 147(א)(1): שנה לאחר מכן → 10.3.2027 (רביעי)
    r = tl(filing_date=D("2020-03-01"), objection_filed=D("2025-03-10"))
    assert row(r, "deemed_accept_152c")["date"] == "2026-03-10"
    assert row(r, "manager_147")["date"] == "2027-03-10"


def test_152c_early_objection_four_year_window_governs():
    # 152(ג): השגה 1.6.2020 → שנה = 1.6.2021 < 31.12.2024 → 31.12.2024; 147(א)(1): 31.12.2025 (רביעי)
    r = tl(filing_date=D("2020-03-01"), objection_filed=D("2020-06-01"))
    assert row(r, "deemed_accept_152c")["date"] == "2024-12-31"
    assert row(r, "manager_147")["date"] == "2025-12-31"


def test_152c_leap_day_objection_and_147_saturday_roll():
    # 10(ב): השגה 29.2.2024 → שנה = 28.2.2025 (שישי); 4 שנים מדוח 2019 = 31.12.2023 → המאוחר 28.2.2025
    # 147(א)(1): שנה לאחר מכן = 28.2.2026 (שבת) → 1.3.2026 לפי 10(ג)
    r = tl(filing_date=D("2019-04-01"), objection_filed=D("2024-02-29"))
    assert row(r, "deemed_accept_152c")["date"] == "2025-02-28"
    x = row(r, "manager_147")
    assert x["raw"] == "2026-02-28" and x["date"] == "2026-03-01"


def test_152c_missing_objection_date_reported_not_guessed():
    # 152(ג): בלי מועד השגה — אין שורת קבלה מכוח הדין, ויש עובדה חסרה
    r = tl(filing_date=D("2020-03-01"))
    assert "deemed_accept_152c" not in keys(r)
    assert any("152(ג)" in m for m in r["missing_facts"])
    assert row(r, "manager_147")["date"] == "2025-12-31"


# ── 147(א)(2),(3): הרשעה / כופר; פקיד לא הפעיל 145(א)(2) ──
def test_147a2_conviction_extends_only_if_later():
    # 147(א)(2): בסיס 31.12.2025 (דוח 2020, ללא השגה מאוחרת); הרשעה 15.3.2026 → שנה = 15.3.2027 (המאוחר)
    r = tl(filing_date=D("2020-03-01"), objection_filed=D("2020-06-01"), conviction_date=D("2026-03-15"))
    assert row(r, "manager_147")["date"] == "2027-03-15"
    # הרשעה 10.1.2023 → 10.1.2024 < 31.12.2025 → הבסיס נשאר
    r2 = tl(filing_date=D("2020-03-01"), objection_filed=D("2020-06-01"), conviction_date=D("2023-01-10"))
    assert row(r2, "manager_147")["date"] == "2025-12-31"


def test_147a3_officer_did_not_use_145a2_warns():
    # 147(א)(3): פקיד לא הפעיל 145(א)(2) → המנהל רק בהרשעה/כופר — אזהרה
    r = tl(filing_date=D("2020-03-01"), officer_used_145a2=False)
    assert any("147(א)(3)" in w for w in r["warnings"])
    # הופעל — אין אזהרה כזו, ואין עובדה חסרה על הפעלת 145(א)(2)
    r2 = tl(filing_date=D("2020-03-01"), officer_used_145a2=True)
    assert not any("147(א)(3)" in w for w in r2["warnings"])
    assert not any("145(א)(2)" in m and "147(א)(3)" in m for m in r2["missing_facts"])


# ── 145(ב), 147(א)(1) סיפא, 152(ג) סיפא: לא הוגש דוח ──
def test_147a1_no_report_six_years_leap_day_and_roll():
    # 147(א)(1)+10(ב): שומה 29.2.2024 → שש שנים → 28.2.2030 (חמישי)
    assert row(tl(no_report=True, assessment_date=D("2024-02-29")), "manager_147_no_report")["date"] == "2030-02-28"
    # שומה 29.2.2020 → 28.2.2026 (שבת) → 1.3.2026
    x = row(tl(no_report=True, assessment_date=D("2020-02-29")), "manager_147_no_report")
    assert x["raw"] == "2026-02-28" and x["date"] == "2026-03-01"


def test_145b_no_report_has_no_145a_rows_and_asks_facts():
    # 145(ב): ללא דוח — אין מגבלת 4 שנים ואין 145(א)(3); חסרים: מועד השומה, האם הוגש דוח
    r = tl(no_report=True)
    assert not ({"review_145a2", "fix_145a2a", "fix_145a3", "manager_147"} & keys(r))
    assert len(r["missing_facts"]) >= 2


def test_152c_sub_five_years_from_end_of_year_of_filing():
    # 152(ג) סיפא: השגה על 145(ב) הוגשה 10.6.2025 → חמש שנים מתום 2025 → 31.12.2030 (שלישי)
    r = tl(no_report=True, assessment_date=D("2024-01-10"), objection_filed=D("2025-06-10"))
    assert row(r, "deemed_accept_145b")["date"] == "2030-12-31"


# ── 153(א) + תקנה 2: ערעור 30 יום מהמסירה ──
def test_153_appeal_30_days_and_saturday_roll():
    # תקנה 2: נמסר 1.5.2026 → 31.5.2026 (ראשון); נמסר 2.5.2026 → 1.6.2026
    assert row(tl(order_served=D("2026-05-01")), "appeal")["date"] == "2026-05-31"
    assert row(tl(order_served=D("2026-05-02")), "appeal")["date"] == "2026-06-01"


def test_153_appeal_registered_mail_year_end():
    # 238(א): נשלח 25.12.2026 → הומצא 31.12.2026; תקנה 2: +30 = 30.1.2027 (שבת) → 31.1.2027
    x = row(tl(order_mailed=D("2026-12-25")), "appeal")
    assert x["raw"] == "2027-01-30" and x["date"] == "2027-01-31"


# ── חוק ההתיישנות 5: 7 / 15 / 25 ──
def test_limitation_5_periods_by_land_type():
    # 5(1),(2): עילה 1.1.2020 → 1.1.2027 (שישי) / 1.1.2035 (שני) / 1.1.2045 (ראשון)
    c = D("2020-01-01")
    assert row(tl(cause_date=c, land="none"), "limitation_5")["date"] == "2027-01-01"
    assert row(tl(cause_date=c, land="land"), "limitation_5")["date"] == "2035-01-01"
    assert row(tl(cause_date=c, land="land-settled"), "limitation_5")["date"] == "2045-01-01"


def test_limitation_5_leap_day_cause_and_saturday():
    # 5(1)+10(ב): עילה 29.2.2020 → 28.2.2027 (ראשון); עילה 31.1.2019 → 31.1.2026 (שבת) → 1.2.2026
    assert row(tl(cause_date=D("2020-02-29"), land="none"), "limitation_5")["date"] == "2027-02-28"
    x = row(tl(cause_date=D("2019-01-31"), land="none"), "limitation_5")
    assert x["raw"] == "2026-01-31" and x["date"] == "2026-02-01"


def test_limitation_5_missing_facts_not_guessed():
    # 5: עילה בלי סוג נכס → שאלה, לא ברירת מחדל; סוג נכס בלי עילה → שאלה
    a = tl(cause_date=D("2020-01-01"))
    assert "limitation_5" not in keys(a) and a["missing_facts"]
    b = tl(land="none")
    assert "limitation_5" not in keys(b) and any("cause-date" in m for m in b["missing_facts"])


# ── קלט ריק / אפס ──
def test_empty_input_returns_no_rows_and_questions():
    # בלי עובדות: אין תאריכים מומצאים; יש שאלות על המצאה ועל מועד הדוח
    r = tl()
    assert r["rows"] == [] and len(r["missing_facts"]) >= 2 and r["service_date"] is None
