"""
D22-F05 — calc.py procedures-timeline (145(א)(2),(2א),(3),(ב); 147; 150; 152(ג); 153 + תקנה 2; 238; חוק ההתיישנות 5; חוק הפרשנות 10).
הערכים הצפויים חושבו ידנית מנוסח החוק (lookup.py), לא דרך calc.py. ימי השבוע נקבעו מעוגן: 1.1.2033 = שבת; 1.1.2029 = שני;
1.1.2032 = חמישי; 1.1.2026 = חמישי.
"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "procedures-timeline", *args],
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def row(r, key):
    return next(x for x in r["rows"] if x["key"] == key)


def test_filing_year_drives_145_windows():
    # דוח הוגש 15.6.2022: 145(א)(2) — 4 שנים מתום 2022 → 31.12.2026; 145(א)(2א) — עוד שנה → 31.12.2027;
    # 145(א)(3) — 6 חודשים מ-15.6.2022 → 15.12.2022; 147(א)(1) — שנה אחרי 31.12.2026 → 31.12.2027
    r = run("--filing-date", "2022-06-15")
    assert row(r, "review_145a2")["date"] == "2026-12-31"
    assert row(r, "fix_145a2a")["date"] == "2027-12-31"
    assert row(r, "fix_145a3")["date"] == "2022-12-15"
    assert row(r, "manager_147")["date"] == "2027-12-31"
    assert any("152(ג)" in m for m in r["missing_facts"])          # לא הוזנה השגה — שואל, לא מנחש
    assert any("147(א)(3)" in m for m in r["missing_facts"])


def test_rest_day_roll_saturday():
    # הוגש 2029 → 31.12.2033; 1.1.2033 שבת ⇒ 31.12.2033 שבת (364 ימים = 52 שבועות) ⇒ 10(ג): ליום ראשון 1.1.2034
    r = run("--filing-date", "2029-03-01")
    x = row(r, "review_145a2")
    assert x["raw"] == "2033-12-31" and x["date"] == "2034-01-01"


def test_registered_mail_238_and_objection_150():
    # נשלח 2.3.2026 ⇒ מומצא ב-8.3.2026 (238(א): הששי שלאחר המשלוח); +30 יום (150(א), 10(א)) ⇒ 7.4.2026 (31−8=23, +7)
    r = run("--mailed", "2026-03-02")
    assert r["service_date"] == "2026-03-08"
    assert row(r, "objection")["date"] == "2026-04-07"


def test_hand_service_no_mail_shift():
    # המצאה ביד 1.2.2026 ⇒ +30 = 3.3.2026 (פברואר 28 ימים: 1.2+27=28.2; +3)
    r = run("--served", "2026-02-01")
    assert row(r, "objection")["date"] == "2026-03-03"


def test_late_objection_warning():
    r = run("--served", "2026-02-01", "--objection-filed", "2026-03-10")
    assert any("150(א)" in w for w in r["warnings"])


def test_152c_later_of_and_manager_year_after():
    # הוגש 1.5.2023 ⇒ 4 שנים: 31.12.2027; השגה 10.3.2027 + שנה = 10.3.2028 ⇒ 10.3.2028;
    # 147(א)(1): שנה אחרי ⇒ 10.3.2029 (שבת: 1.1.2029 שני, היסט 68 ימים ⇒ +5) ⇒ מועבר ל-11.3.2029
    r = run("--filing-date", "2023-05-01", "--objection-filed", "2027-03-10")
    assert row(r, "deemed_accept_152c")["raw"] == "2028-03-10"
    m = row(r, "manager_147")
    assert m["raw"] == "2029-03-10" and m["date"] == "2029-03-11"


def test_152c_objection_early_uses_four_years():
    # השגה 1.1.2024 + שנה = 1.1.2025 < 31.12.2027 ⇒ נשאר 31.12.2027
    r = run("--filing-date", "2023-05-01", "--objection-filed", "2024-01-01")
    assert row(r, "deemed_accept_152c")["raw"] == "2027-12-31"


def test_conviction_extends_147():
    # הוגש 2022 (145 עד 31.12.2026 ⇒ 147 עד 31.12.2027); הרשעה 1.3.2028 ⇒ שנה = 1.3.2029 — מאוחר יותר
    r = run("--filing-date", "2022-06-15", "--conviction-date", "2028-03-01")
    assert row(r, "manager_147")["raw"] == "2029-03-01"


def test_147a3_warning_when_officer_did_not_use_145a2():
    r = run("--filing-date", "2022-06-15", "--no-officer-used-145a2")
    assert any("147(א)(3)" in w for w in r["warnings"])


def test_no_report_145b():
    # שומה 28.2.2026 לפי 145(ב) ⇒ 147(א)(1): שש שנים = 28.2.2032 (שבת: 1.1.2032 חמישי, היסט 58 ⇒ +2) ⇒ 29.2.2032 (2032 מעוברת)
    # דוח/השגה 1.6.2027 ⇒ 152(ג) סיפא: חמש שנים מתום 2027 ⇒ 31.12.2032
    r = run("--no-report", "--assessment-date", "2026-02-28", "--objection-filed", "2027-06-01")
    m = row(r, "manager_147_no_report")
    assert m["raw"] == "2032-02-28" and m["date"] == "2032-02-29"
    assert row(r, "deemed_accept_145b")["raw"] == "2032-12-31"
    assert not any(x["key"] == "review_145a2" for x in r["rows"])    # אין מגבלת 145(א)(2) כשלא הוגש דוח


def test_appeal_153_reg2():
    # צו הומצא 1.9.2026 ⇒ +30 = 1.10.2026 (ספטמבר 30 ימים); בדואר רשום מ-1.9 ⇒ מומצא 7.9 ⇒ 7.10.2026
    assert row(run("--order-served", "2026-09-01"), "appeal")["date"] == "2026-10-01"
    assert row(run("--order-mailed", "2026-09-01"), "appeal")["date"] == "2026-10-07"


def test_limitation_law_5():
    # עילה 29.2.2020: 7 שנים ⇒ 2027 לא מעוברת ⇒ 28.2.2027 (10(ב): היום האחרון בחודש); 15 ⇒ 28.2.2035; 25 ⇒ 28.2.2045
    assert row(run("--cause-date", "2020-02-29", "--land", "none"), "limitation_5")["raw"] == "2027-02-28"
    assert row(run("--cause-date", "2020-02-29", "--land", "land"), "limitation_5")["raw"] == "2035-02-28"
    assert row(run("--cause-date", "2020-02-29", "--land", "land-settled"), "limitation_5")["raw"] == "2045-02-28"


def test_limitation_asks_when_land_unknown():
    r = run("--cause-date", "2020-02-29")
    assert not any(x["key"] == "limitation_5" for x in r["rows"])
    assert any("5(1)" in m for m in r["missing_facts"])
    assert any("27" in w for w in r["warnings"])


def test_no_args_no_guess():
    r = run()
    assert r["rows"] == [] and len(r["missing_facts"]) >= 3


def test_existing_deadlines_command_unchanged():
    out = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", "deadlines", "--type", "income-assessment",
                          "--served", "2026-03-02"], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0
    j = json.loads(out.stdout.split("```json", 1)[1].split("```", 1)[0])
    assert j["deadlines"][0]["deadline"] == "2026-04-01"
