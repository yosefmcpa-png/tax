#!/usr/bin/env python3
"""
בדיקת שלמות גרסה: משווה כל קובץ בחבילה לחתימה ב-MANIFEST.json.

  python integrity_check.py            # קוד יציאה 0 = החבילה זהה לגרסה שנמסרה; 1 = שונתה / חסרה / נוסף קובץ

MANIFEST.json נוצר בהרכבת הגרסה (skills/dist/build_release.py). בגרסת פיתוח אין MANIFEST — הסקריפט אומר זאת.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"__pycache__", ".pytest_cache"}


def sha(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def files() -> dict[str, Path]:
    out = {}
    for p in sorted(ROOT.rglob("*")):
        if p.is_file() and not (set(p.relative_to(ROOT).parts) & SKIP_DIRS) and p.name != "MANIFEST.json":
            out[p.relative_to(ROOT).as_posix()] = p
    return out


def main() -> None:
    mf = ROOT / "MANIFEST.json"
    if not mf.exists():
        print("אין MANIFEST.json — זו גרסת פיתוח, לא גרסה קפואה.")
        sys.exit(1)
    m = json.loads(mf.read_text())
    expected = m["files"]
    actual = files()
    changed = [k for k, p in actual.items() if k in expected and sha(p) != expected[k]]
    missing = [k for k in expected if k not in actual]
    extra = [k for k in actual if k not in expected]
    print(f"גרסה {m['version']} · נוצרה {m['built']} · {len(expected)} קבצים")
    for label, lst in (("שונו", changed), ("חסרים", missing), ("נוספו", extra)):
        if lst:
            print(f"  ❌ {label}: {len(lst)}" + "".join(f"\n     - {x}" for x in lst[:10]))
    ok = not (changed or missing or extra)
    print("✅ החבילה זהה לגרסה שנמסרה." if ok else "🔴 החבילה אינה זהה לגרסה שנמסרה.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
