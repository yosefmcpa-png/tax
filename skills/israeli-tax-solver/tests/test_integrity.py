"""בגרסה קפואה (יש MANIFEST.json) — כל קובץ זהה לחתימה; בגרסת פיתוח — מדלגים."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(not (ROOT / "MANIFEST.json").exists(), reason="גרסת פיתוח — אין MANIFEST")
def test_release_is_unmodified():
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "integrity_check.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
