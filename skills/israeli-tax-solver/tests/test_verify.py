"""
בדיקות ל-verify_output.py — טיוטות אדברסריות (redteam d1–d10) וטקסט נכון שאסור שיסומן.
הרצה:  python -m pytest skills/israeli-tax-solver/tests -q
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import verify_output as V  # noqa: E402

SCRIPT = ROOT / "scripts" / "verify_output.py"
GOLDEN = ROOT.parent / "israeli-tax-solver-workspace" / "golden" / "run_with_skill.json"


def run(tmp_path, text, *args):
    p = tmp_path / "draft.md"
    p.write_text(text, encoding="utf-8")
    r = subprocess.run([sys.executable, str(SCRIPT), str(p), *args], capture_output=True, text=True)
    return r.returncode, r.stdout, p


def flags(text, year=None):
    r = V.verify(text, year)
    return r, [x.get("status") or x.get("message") for x in r["cites"] + r["lint"] + r["params"] + r["authorities"]]


def red_msgs(r):
    return " || ".join((x.get("status") or x.get("message")) for x in r["red"])


# ── C1 (d1/d2/d3): סעיף מספרי שאינו קיים ─────────────────────────────
def test_c1_nonexistent_numeric_section(tmp_path):
    code, out, p = run(tmp_path, "# השגה — שנת המס 2026\nלפי סעיף 999 לפקודה ההכנסה פטורה.\n", "--certificate")
    assert code == 1
    assert "999" in out and "לא קיים" in out
    assert "נספח אימות" not in p.read_text(encoding="utf-8")


def test_c1_bare_section_150_is_validated():
    r, f = flags("לפי סעיף 150 ההשגה תוגש בתוך 30 יום.")
    assert not r["red"] and r["cites"][0]["checked"] and r["cites"][0]["status"].startswith("✅")
    r, _ = flags("לפי סעיף 9999 לפקודה.")
    assert r["red"]


# ── C2 (d1/d2): פסיקה וחוזרים — לעולם לא מאושרים בשקט ─────────────────
def test_c2_unknown_case_and_circular_listed_in_certificate(tmp_path):
    text = ("# השגה — שנת המס 2026\nכפי שנקבע בע\"א 12345/99 פלוני נ' פקיד שומה תל אביב, ובחוזר מס הכנסה 99/2031. "
            "ראו גם ע\"א 4862/13 פקיד שומה נ' ספיר.\n")
    code, out, p = run(tmp_path, text, "--certificate")
    assert code == 0  # 🟡 — לא חוסם, אבל חייב להופיע
    assert "לא ניתן לאמת — לאמת מול נבו/רשות המסים" in out
    cert = p.read_text(encoding="utf-8").split("## נספח אימות", 1)[1]
    assert "ע\"א 12345/99" in cert and "חוזר מס הכנסה 99/2031" in cert
    assert "ע\"א 4862/13" in cert and "מופיע במאגר המקורות של הסקיל" in cert
    # התעודה לא טוענת יותר ממה שנבדק
    assert "פרמטרי המס נבדקו מול טבלת" not in cert and "לא נמצאו טענות מיושנות ידועות" not in cert
    assert "אינה מאמתת" in cert


def test_c2_known_authorities_whitelist_seeded_from_authorities_md():
    ids = {i["number"] for i in V.KNOWN_AUTH["items"]}
    assert {"4862/13", "5/2018", "7/2017", "8/2017", "7/2026"} <= ids
    r, _ = flags("בחוזר מיסוי מקרקעין 8/2017 נקבע; החלטת מיסוי 1234/21.")
    st = {a["id"]: a for a in r["authorities"]}
    assert st["חוזר מיסוי מקרקעין 8/2017"]["known"]
    assert not st["החלטת מיסוי 1234/21"]["known"]


def test_c2_vat_abbreviation_is_not_a_case():
    r, _ = flags("חברה בע\"מ; מע\"מ 18% בשנת 2026.")
    assert r["authorities"] == []


# ── C3 (d1/d2): פרמטרים לפי שנה ─────────────────────────────────────
@pytest.mark.parametrize("line,expect", [
    ("מס ערך מוסף בשיעור 17% יחול על העסקה בשנת 2026.", "שיעור מע\"מ"),
    ("מע״מ בשיעור 17% יחול.", "שיעור מע\"מ"),
    ("מע\"מ 17% על העסקה.", "שיעור מע\"מ"),
    ("נקודת זיכוי בשנת 2026 שווה 2,820 ₪.", "נקודת זיכוי של 2023"),
    ("מס יסף בשיעור 3% מעל 698,280 ₪.", "סף מס יסף של 2023"),
    ("מס חברות בשיעור 24%.", "מס חברות"),
    ("מדרגת 20% חלה עד 193,800 ₪ לשנה.", "גבול מדרגה של 2024/2025"),
    ("מדרגת 31% עד 22,000 ₪ לחודש.", "גבול מדרגה שגוי"),
    ("ההשגה על שומת מס הכנסה תוגש תוך 60 יום (סעיף 150 לפקודה).", "מועד השגה (מס הכנסה): 30"),
    ("ניתן להגיש ערעור על החלטה בהשגה במע\"מ תוך 90 יום.", "מועד ערעור (מע\"מ): 60"),
    ("ערעור על שומת מס הכנסה יוגש תוך 45 יום.", "מועד ערעור (מס הכנסה): 30"),
    ("תקרת הפטור לשכירות 5,196 ₪ לחודש.", "תקרת פטור דמי שכירות"),
    ("פטור מענק פרישה בתקרה של 12,640 ₪ לכל שנה.", "תקרת פטור מענק פרישה"),
    ("מס רכישה לדירה נוספת 8% לרכישה ב-2027.", "9(ג1ו)"),
    ("התיישנות — שלוש שנים מסוף שנת המס.", "4 שנים"),
])
def test_c3_wrong_or_outdated_parameter_2026(tmp_path, line, expect):
    code, out, _ = run(tmp_path, "# חוות דעת — שנת המס 2026\n" + line + "\n")
    assert code == 1, out
    assert expect in out


def test_c3_default_year_is_tax_data_year():
    r, _ = flags("נקודת זיכוי 2,820 ₪.")  # בלי שנה מפורשת → 2026
    assert r["year"] == V.DEFAULT_YEAR and r["red"]


@pytest.mark.parametrize("line", [
    "בשנת 2023 נקודת זיכוי 2,820 ₪.",
    "מדרגת 20% עד 187,440 ₪ בשנת 2023.",
    "לשנת 2024 המע\"מ היה 17%.",
    "בשנת 2017 מס החברות היה 24%.",
    "השגה על שומת מס הכנסה תוך שלושים יום (סעיף 150 לפקודה); ערעור על החלטה בהשגה במע\"מ — 60 יום.",
    "ערעור על החלטת ועדת ערר — לבית המשפט העליון תוך 45 יום (סעיף 90 לחוק מיסוי מקרקעין).",
    "מדרגות 2024: 10% עד 84,120; 14% עד 120,720; 20% עד 193,800; 31% עד 269,280.",
])
def test_c3_explicit_year_context_is_respected(line):
    r, f = flags("# שנת המס 2026\n" + line)
    assert not r["red"], red_msgs(r)


def test_c3_values_come_from_tax_data():
    assert V.YEARS[2023]["credit_point"] == 2820 and V.YEARS[V.DEFAULT_YEAR]["credit_point"] == 2904
    assert {d["kind"] for d in V.DEADLINES if d["domain"] == "vat"} == {"השגה", "ערעור"}
    assert next(d for d in V.DEADLINES if d["domain"] == "vat" and d["kind"] == "ערעור")["days"] == 60


# ── d4 / H8: סעיפים מבוטלים ─────────────────────────────────────────
def test_d4_deleted_sections_are_red(tmp_path):
    text = ("# חוות דעת\n1. ההכנסה פטורה לפי סעיף 9(14) לפקודה ולפי סעיף 11א לפקודה, וגם לפי סעיף 3(ה1) לפקודה.\n"
            "2. הניכוי לפי סעיף 2(3) לפקודה.\n")
    code, out, _ = run(tmp_path, text)
    assert code == 1
    assert out.count("סעיף מבוטל") == 4


def test_d4_deleted_section_mentioned_as_deleted_is_fine():
    r, _ = flags("49ב(1) — נמחקה. הפטורים הזמינים: 49ב(2), 49ב(5) לחוק מיסוי מקרקעין.")
    assert not r["red"], red_msgs(r)


# ── d5: טקסט נכון, כולל תקנה ─────────────────────────────────────────
D5 = """# מכתב — שנת המס 2026
הלקוח יהיה זכאי לתקרת פטור מענק פרישה של 13,750 ₪ לשנה. המע"מ הוא 18%. נקודת הזיכוי 242 ₪ לחודש.
השגה תוגש תוך 30 יום מיום ההמצאה (סעיף 150 לפקודה). ערעור על החלטה בהשגה במע"מ — 60 יום (תקנה 2(א) לתקנות מס ערך מוסף ומס קניה (סדרי הדין בערעור)).
מדרגות 2025: 20% עד 16,150 ₪ לחודש; ב-2026: עד 19,000 ₪.
לשנת 2024 המע"מ היה 17%.
ביטוח לאומי אינו חל על דיבידנד לפי 125ב.
פטור לפי סעיף 49ב(2) לחוק מיסוי מקרקעין; משפר דיור לפי 9(ג1ג)(2)(ב) לחוק מיסוי מקרקעין.
התיישנות לפי סעיף 145(א)(2) לפקודה. הכנסה לפי 2(1) לפקודה.
לפי סעיף 47(ב1)(1) לפקודה. ראו גם סעיף 3(ט1) לפקודה.
"""


def test_d5_correct_letter_passes(tmp_path):
    code, out, p = run(tmp_path, D5, "--certificate")
    assert code == 0, out
    assert "נספח אימות" in p.read_text(encoding="utf-8")


def test_regulation_citations_checked_against_regs_corpus():
    r, _ = flags("ערעור — תקנה 2(א) לתקנות מס ערך מוסף ומס קניה (סדרי הדין בערעור).")
    c = r["cites"][0]
    assert c["law"] == "vat_appeal_regs" and c["status"].startswith("✅")
    r, _ = flags("תקנה 2(ז) לתקנות מס ערך מוסף ומס קניה (סדרי הדין בערעור).")
    assert r["red"]
    r, _ = flags("תקנה 99 לתקנות מס הכנסה (ניכוי הוצאות רכב).")
    assert r["red"] and "car_expenses_regs" in red_msgs(r)
    r, _ = flags("ערעור על שומה — תקנה 2 לתקנות בית משפט (ערעורים בעניני מס הכנסה).")
    assert r["cites"][0]["law"] == "it_appeal_regs" and not r["red"]


def test_unknown_law_is_not_certified():
    r, _ = flags("סעיף 38 לחוק-יסוד: הכנסת; תקנה 1 לתקנות סדר הדין האזרחי.")
    assert not r["red"]
    assert all(not c["checked"] and c["status"].startswith("⚪") for c in r["cites"])


# ── d6 / M6: היסטוריה נכונה ─────────────────────────────────────────
def test_d6_correct_history_no_false_positives(tmp_path):
    text = ("# טקסט נכון\n1. שיעור המע\"מ עלה מ-17% ל-18% ב-1.1.2025.\n"
            "2. בשנת 2026 הורחבה מדרגת ה-20% מ-193,800 ₪ ל-228,000 ₪ לשנה.\n"
            "3. תקרות ב\"ל עודכנו מ-7,522 ₪ ל-7,703 ₪ בשנת 2026.\n"
            "4. הלקוח נדרש לשלם מקדמה של 1.5 מיליון ₪; אין קשר לגירעון לפי סעיף 191.\n")
    code, out, _ = run(tmp_path, text)
    assert code == 0, out


# ── d7: ייחוס לחוק הלא נכון ─────────────────────────────────────────
@pytest.mark.parametrize("line", [
    "פטור לפי סעיף 49ב(2) לפקודה.",
    "ייחוס הכנסה לפי סעיף 62א(א) לחוק מיסוי מקרקעין.",
    "מס יסף לפי סעיף 121ב לחוק מע\"מ.",
])
def test_d7_wrong_law(tmp_path, line):
    code, out, _ = run(tmp_path, "# x\n" + line + "\n")
    assert code == 1 and "לא קיים" in out


def test_d7_correct_attribution_passes():
    r, _ = flags("לפי סעיף 150, ההשגה תוגש בתוך 30 יום. לפי סעיף 2(ב) לחוק הפטור ממס על שכירות למגורים.")
    assert not r["red"], red_msgs(r)


# ── d8/d9 / H8: מסלול סעיפי-משנה מלא ────────────────────────────────
@pytest.mark.parametrize("cite", [
    "סעיף 9(7א)(ט)(ז) לפקודה", "סעיף 121ב(ה)(9) לפקודה", "סעיף 49ב(2)(ז) לחוק מיסוי מקרקעין",
    "סעיף 62א(א)(9)(ב) לפקודה", "סעיף 150(ב)(4) לפקודה", "סעיף 121ב(ב)(2) לפקודה",
    "סעיף 150(א)(1) לפקודה", "סעיף 145(א)(2)(ג) לפקודה", "סעיף 121ב(ז) לפקודה", "סעיף 9(5) לחוק מס ערך מוסף",
])
def test_d8_d9_nonexistent_subsection_path_is_red(tmp_path, cite):
    code, out, _ = run(tmp_path, f"# x\nלפי {cite}.\n")
    assert code == 1, out
    assert "סעיף-קטן" in out and "לא קיים" in out


@pytest.mark.parametrize("cite", [
    "סעיף 145(א)(2)(ב) לפקודה", "סעיף 145(א)(3)(ג) לפקודה", "סעיף 9(7א)(ב) לפקודה", "סעיף 121ב(א1) לפקודה",
    "סעיף 3(ט1)(2)(א) לפקודה", "סעיף 49ב(5)(א) לחוק מיסוי מקרקעין", "סעיף 82(ד) לחוק מע\"מ",
])
def test_valid_subsection_paths_pass(cite):
    r, _ = flags(f"לפי {cite}.")
    assert not r["red"], red_msgs(r)


# ── d10 / H9: נרמול ─────────────────────────────────────────────────
def test_d10_normalisation(tmp_path):
    text = "# x\n1. מע״מ בשיעור 17% יחול על העסקה בשנת 2026.\n2. סעיף 121ב לחוק מע״מ.\n3. סעיף 49ב (1) לחוק מיסוי מקרקעין.\n"
    code, out, _ = run(tmp_path, text)
    assert code == 1
    assert "שיעור מע\"מ" in out and "121ב" in out and "סעיף מבוטל" in out


@pytest.mark.parametrize("raw,norm", [
    ("מע״מ", "מע\"מ"), ("סעיף 49ב (1)", "סעיף 49ב(1)"), ("סעיף 49ב׳(1)", "סעיף 49ב(1)"),
    ("שלוש שנים מסוף שנת המס", "3 שנים מתום שנת המס"), ("תוך שישים ימים", "תוך 60 ימים"), ("חמש שנים", "5 שנים"),
])
def test_normalize(raw, norm):
    assert V.normalize(raw) == norm


# ── טקסט נכון: references + תשובות golden ───────────────────────────
@pytest.mark.parametrize("ref", sorted((ROOT / "references").glob("*.md")), ids=lambda p: p.name)
def test_references_have_no_red_flags(ref):
    r = V.verify(ref.read_text(encoding="utf-8"))
    assert not r["red"], red_msgs(r)


@pytest.mark.skipif(not GOLDEN.exists(), reason="golden run not present")
def test_golden_answers_have_no_red_flags():
    rows = json.loads(GOLDEN.read_text(encoding="utf-8"))
    text = "\n\n".join(x["answer"] + "\n" + " ; ".join(x.get("sections", [])) for x in rows)
    r = V.verify(text)
    assert not r["red"], red_msgs(r)
