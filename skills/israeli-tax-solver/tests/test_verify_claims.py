"""
בדיקות ל"טענה מול נוסח" ב-verify_output.py — מספר שמצוטט לצד סעיף חייב להופיע בנוסח הסעיף שצוטט.
הרצה:  python -m pytest skills/israeli-tax-solver/tests -q
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import verify_output as V  # noqa: E402

SCRIPT = ROOT / "scripts" / "verify_output.py"
GOLDEN = ROOT.parent / "israeli-tax-solver-workspace" / "golden" / "run_with_skill.json"
DEMO = ROOT.parent / "demo" / "תכנון-מס-רווחים-כלואים.md"


def claims(text, year=None):
    r = V.verify(text, year)
    return r, r["claim_list"]


def by_value(cl, value):
    return [c for c in cl if c["value"] == value]


# ── ✅ מספר שמופיע בסעיף-המשנה שצוטט ─────────────────────────────
def test_correct_rate_found_in_narrow_subsection():
    r, cl = claims("לפי סעיף 91(ב)(3) לפקודה השיעור 15%.")
    [c] = cl
    assert c["status"] == "ok" and "91(ב)(3)" in c["note"] and "מחוץ" not in c["note"]
    assert r["claims"] == 1 and r["claims_ok"] == 1 and r["claims_unmatched"] == 0 and not r["red"]


def test_number_in_whole_section_incl_subkey_and_annotation():
    # 13,750 מופיע רק בהערת העריכה ((נקוב לשנת 1990; … בשנים 2024–2027, 13,750 ש"ח)) במפתח 9(7א)
    r, cl = claims("תקרת הפטור לפי סעיף 9(7א) לפקודה היא 13,750 ₪ לכל שנת עבודה.")
    assert by_value(cl, 13750.0)[0]["status"] == "ok"
    # ציטוט הסעיף הכללי "סעיף 9" — נבדק גם מול מפתחות-המשנה (9(7א))
    r, cl = claims("לפי סעיף 9 לפקודה הפטור הוא עד 13,750 ₪ לשנת עבודה.")
    assert by_value(cl, 13750.0)[0]["status"] == "ok"


def test_number_formats_normalised():
    r, cl = claims("לפי סעיף 121ב(א) לפקודה, הכנסה חייבת מעל 721560 ₪ חייבת במס יסף בשיעור 3 אחוזים.")
    assert {c["status"] for c in cl} == {"ok"}, cl
    r, cl = claims("סף מס יסף לפי סעיף 121ב(א) לפקודה: 721,560 ₪.")
    assert by_value(cl, 721560.0)[0]["status"] == "ok"


# ── מילות מספר בעברית ─────────────────────────────
def test_hebrew_number_words():
    assert V.heb_numbers("תוך שלושים יום") == "תוך 30 יום"
    assert V.heb_numbers("בחמש השנים הבאות") == "ב-5 השנים הבאות"
    assert V.heb_numbers("עשרים וארבעה חודשים") == "24 חודשים"
    assert V.heb_numbers("שנתיים מתום שנת המס") == "2 שנים מתום שנת המס"
    assert V.heb_numbers("חצי שנה") == "6 חודשים"
    assert V.heb_numbers("500 אלף שקלים חדשים") == "500 אלף שקלים חדשים"  # "אלף" אחרי ספרה — מכפיל, לא מילת מספר
    # טיוטה במילים מול נוסח בספרות ולהפך; שנים ↔ חודשים
    r, cl = claims("לפי סעיף 145(א)(2) לפקודה ניתן לשום תוך ארבע שנים מתום שנת המס.")
    assert cl[0]["status"] == "ok"
    r, cl = claims("לפי סעיף 150(א) לפקודה ההשגה תוגש תוך 30 יום.")  # בנוסח: "שלושים יום"
    assert cl[0]["status"] == "ok"
    r, cl = claims("ההחזקה בדירה 18 חודשים לפי סעיף 49ב(2) לחוק מיסוי מקרקעין.")
    assert cl[0]["status"] == "ok"
    r, cl = claims("לפי סעיף 152(ג) לפקודה, ההשגה מתקבלת אם לא הוחלט בה בתוך שנה מהגשתה.")  # נוסח: "בתום שנה"
    assert cl[0]["status"] == "ok"


# ── 🟡 מספר שאינו בסעיף שצוטט — לעולם לא אדום לבדו ─────────────
def test_misattributed_number_is_yellow_not_red(tmp_path):
    r, cl = claims("לפי סעיף 91(ב)(3) לפקודה השיעור 37%.")
    [c] = cl
    assert c["status"] == "unmatched" and not c["red"]
    assert "המספר 37% לא מופיע בסעיף שצוטט — ייתכן ייחוס שגוי או ערך מחושב/מתואם" in c["note"]
    assert not r["red"] and r["claims_unmatched"] == 1
    # תוצאת חישוב שאינה בנוסח — 🟡
    r, cl = claims("לפי סעיף 3(ט1) לפקודה יש לזקוף הכנסה של בעל המניות בשיעור 47%.")
    assert by_value(cl, 47.0)[0]["status"] == "unmatched" and not r["red"]


def test_wrong_deadline_is_red(tmp_path):
    text = "# השגה — שנת המס 2026\nהשגה תוך 60 יום לפי סעיף 150(א) לפקודה.\n"
    r, cl = claims(text)
    c = by_value(cl, 60.0)[0]
    assert c["status"] == "red" and c["red"] and "30" in c["note"]
    assert r["red"] and r["claims_red"] == 1
    # רק פעם אחת ברשימת האדומים (בדיקת המועדים בפרמטרים כבר מסמנת את אותו מספר באותה שורה)
    assert sum("60" in (x.get("match") or "") for x in r["red"]) == 1


def test_red_needs_confirmed_fact_and_context():
    # 60 יום מצוטט לצד 150(א) אך לא בהקשר השגה — 🟡 בלבד
    r, cl = claims("לפי סעיף 150(א) לפקודה, נוסף על כך המייצג ביקש מסמכים תוך 60 יום.")
    assert by_value(cl, 60.0)[0]["status"] == "unmatched"
    # ארכה — לא אדום
    r, cl = claims("פקיד השומה העניק ארכה להשגה תוך 60 יום לפי סעיף 150(א) לפקודה.")
    assert not by_value(cl, 60.0)[0]["red"]
    # מס חברות שגוי לפי 126(א) — 🔴; אותו מספר לשנת 2017 (לפני 23%) — לא
    r, cl = claims("לפי סעיף 126(א) לפקודה מס החברות הוא 24%.", 2026)
    assert by_value(cl, 24.0)[0]["red"] and "23" in by_value(cl, 24.0)[0]["note"]
    r, cl = claims("בשנת 2017 מס החברות לפי סעיף 126(א) לפקודה היה 24%.")
    assert not by_value(cl, 24.0)[0]["red"] and not r["red"]
    # מספר שמופיע במקום אחר בסעיף (25% ב-126) — ✅ (נמצא בנוסח), לא אדום
    r, cl = claims("לפי סעיף 126(א) לפקודה מס החברות הוא 25%.", 2026)
    assert by_value(cl, 25.0)[0]["status"] == "ok"


# ── דילוג על נתוני הלקוח / חישובים ─────────────────────────────
def test_worked_example_numbers_skipped():
    r, cl = claims("לחברה הכנסה של 300,000 ₪, ולכן לפי סעיף 126(א) לפקודה המס הוא 23%.")
    assert by_value(cl, 300000.0)[0]["status"] == "skip"
    assert by_value(cl, 23.0)[0]["status"] == "ok"
    r, cl = claims("לפי סעיף 126(א) לפקודה: 300,000 × 23% = 69,000 ₪.")
    assert all(c["status"] == "skip" for c in cl)
    r, cl = claims("לדוגמה, לקוח שמכר מניות ב-1,200,000 ₪ — רווח ההון חייב לפי סעיף 91(ב)(1) לפקודה.")
    assert all(c["status"] == "skip" for c in cl if c["kind"] == "money")
    r, cl = claims("החיסכון מוערך בכ-45,000 ₪ לפי סעיף 81ב(ב)(3) לפקודה.")
    assert all(c["status"] == "skip" for c in cl)
    # מילת סף צמודה למספר — טענה על החוק גם כשיש מילת עובדה בסביבה
    r, cl = claims("פטור על הכנסה מעבודה עד תקרה 13,750 ₪ לפי סעיף 9(7א) לפקודה.")
    assert by_value(cl, 13750.0)[0]["status"] == "ok"


def test_url_and_internal_refs_ignored():
    r, cl = claims("ראו סעיף 91(ב)(3) לפקודה [מקור](https://example.com/%D7%91%D7%99)")
    assert cl == []
    r, cl = claims("- השארת רווח בחברה — דחיית מס 30% (ראו סעיף 4).")
    assert cl == []


# ── דוח, JSON ונספח ─────────────────────────────
def test_report_json_and_certificate(tmp_path):
    text = ("# חוות דעת — שנת המס 2026\n"
            "לפי סעיף 91(ב)(3) לפקודה השיעור 15%.\n"
            "לפי סעיף 91(ב)(3) לפקודה השיעור 37%.\n")
    p = tmp_path / "draft.md"
    p.write_text(text, encoding="utf-8")
    out = subprocess.run([sys.executable, str(SCRIPT), str(p), "--json"], capture_output=True, text=True)
    j = json.loads(out.stdout)
    assert (j["claims"], j["claims_ok"], j["claims_unmatched"]) == (2, 1, 1)
    assert isinstance(j["claim_list"], list) and len(j["claim_list"]) == 2 and j["ok"]
    out = subprocess.run([sys.executable, str(SCRIPT), str(p), "--certificate"], capture_output=True, text=True)
    assert out.returncode == 0
    assert "## טענות מספריות מול נוסח הסעיף" in out.stdout and "37%" in out.stdout
    cert = p.read_text(encoding="utf-8").split("## נספח אימות", 1)[1]
    assert "1 מתוך 2 מספרים שצוטטו לצד סעיף נמצאו בנוסח הסעיף; 1 לא נמצאו — לבדיקה" in cert


# ── אפס אדומים שגויים על חומר אמיתי ─────────────────────────────
def _corpus():
    docs = [(p.name, p.read_text(encoding="utf-8")) for p in sorted((ROOT / "references").glob("*.md"))]
    if DEMO.exists():
        docs.append((DEMO.name, DEMO.read_text(encoding="utf-8")))
    if GOLDEN.exists():
        docs.append(("golden", "\n\n".join(x["answer"] for x in json.loads(GOLDEN.read_text(encoding="utf-8")))))
    return docs


def test_no_false_reds_on_references_demo_and_golden():
    total = unmatched = 0
    for name, text in _corpus():
        r = V.verify(text)
        reds = [c for c in r["claim_list"] if c["red"]]
        assert not reds, (name, reds)
        total += r["claims"]
        unmatched += r["claims_unmatched"]
    assert total > 100
    assert unmatched / total < 0.2  # שיעור 🟡 נשמר נמוך (נמדד: ~8%)
