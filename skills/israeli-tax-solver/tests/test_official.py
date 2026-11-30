"""
בדיקות למעקב הרשמי (official_watch) ולבדיקת מקור הפרמטרים (param_check) — ללא רשת.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import official_watch as ow  # noqa: E402
import param_check as pc  # noqa: E402


def box(ref, name, pages):
    return {"ref": ref, "name": name, "pages": pages, "url": ""}


BOXES = [
    box("346", "תיקון מס׳ 285", [346]),
    box("1490", "תיקון מס׳ 13 לחוק הגנת הפרטיות", [1490]),
    box("154", "חוק ההתייעלות הכלכלית (תיקוני חקיקה להשגת יעדי התקציב לשנת התקציב 2025) (מיסוי רווחים)", [154]),
    box("415, 415, 416", "חוק ההתייעלות הכלכלית (תיקוני חקיקה להשגת יעדי התקציב לשנת התקציב 2026)", [415, 416]),
]


def am(name, pages):
    return {"name": name, "pages": pages, "page": pages[0], "published": "2026-03-31"}


def test_direct_numbered_amendment():
    assert ow.in_corpus(am("חוק לתיקון פקודת מס הכנסה (מס' 285), התשפ\"ו-2026", [346]), BOXES)


def test_indirect_numbered_amendment_other_law():
    assert ow.in_corpus(am("חוק הגנת הפרטיות (תיקון מס' 13), התשפ\"ד-2024", [1430, 1490]), BOXES)


def test_binding_page_not_start_page():
    # עמוד הפתיחה של החוק המתקן 414, אך הפקודה מתוקנת בעמודים 415–416
    assert ow.in_corpus(am("חוק ההתייעלות הכלכלית (תיקוני חקיקה להשגת יעדי התקציב לשנת התקציב 2026), התשפ\"ו-2026", [414, 415, 416]), BOXES)


def test_name_variant_same_page():
    assert ow.in_corpus(am("חוק ההתייעלות הכלכלית (תיקוני חקיקה להשגת יעדי התקציב לשנת 2025) (מיסוי רווחים לא מחולקים), התשפ\"ה-2024", [154]), BOXES)


def test_missing_amendment_is_not_matched():
    assert ow.in_corpus(am("חוק לתיקון פקודת מס הכנסה (מס' 286), התשפ\"ז-2027", [99]), BOXES) is None
    # אותו מספר תיקון בעמוד אחר — לא התאמה
    assert ow.in_corpus(am("חוק לתיקון פקודת מס הכנסה (מס' 285), התשפ\"ו-2026", [999]), BOXES) is None


def test_corpus_has_amendment_lists_for_tracked_laws():
    for key in ("ordinance", "realestate", "vat", "ni"):
        meta = json.loads((ROOT / "sources" / "laws" / f"{key}.json").read_text())["_meta"]
        assert len(meta.get("amendment_boxes", [])) > 50, key
        assert meta.get("source_revision"), key


def test_every_statute_parameter_found_in_its_section():
    r = pc.run()
    bad = [p for p in r["params"] if p["found"] is False]
    assert not bad, bad
    assert sum(1 for p in r["params"] if p["found"]) >= 20


# ── amendment_check: אימות ברמת הסעיף ────────────────────────────────────
import amendment_check as ac  # noqa: E402

SECS = {"64א2": {}, "64א3": {}, "64א7א": {}, "121": {}, "9ג": {}, "9ד": {}, "283": {}, "283#2": {}}


def test_hebrew_year_tag():
    assert ac.hebrew_year('חוק לתיקון פקודת מס הכנסה (מס\' 285), התשפ"ו-2026') == "תשפ״ו"
    assert ac.hebrew_year("חוק הביטוח הלאומי (תיקון מס' 258), התשפ״ה–2025") == "תשפ״ה"


def test_direct_amendment_detection():
    assert ac.is_direct("חוק לתיקון פקודת מס הכנסה (מס' 285), התשפ\"ו-2026", "ordinance")
    assert ac.is_direct("חוק הביטוח הלאומי (תיקון מס' 265), התשפ\"ו-2026", "ni")
    assert not ac.is_direct("חוק ההתייעלות הכלכלית (תיקוני חקיקה להשגת יעדי התקציב לשנת התקציב 2026)", "ordinance")


def test_marginal_notes_extraction_and_resolution():
    text = "תיקון סעיף 64א2\n.1\nתיקון סעיף 64א3\nהוספת סעיפים 9ג ו־9ד\nתיקון סעיף 121לפקודה"
    assert ac.sections_for(text, SECS) == ["121", "64א2", "64א3", "9ג", "9ד"]


def test_resolve_split_section():
    assert ac.resolve("283", SECS) == "283"
    assert ac.resolve("999", SECS) is None
