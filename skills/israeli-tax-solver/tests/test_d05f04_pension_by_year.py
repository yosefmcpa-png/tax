"""
D05-F04 — פנסיית עצמאי לפי שנה: 47(א)(1) ו-45א(ד)(1) מתואמים בנוסח ("בשנת 2023, … ; בשנים 2024–2027, …").
הערכים הצפויים מחושבים כאן ידנית מנוסח הסעיפים (lookup.py ordinance 47 / 45א), לא דרך calc.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args) -> dict:
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


def step(res: dict, prefix: str):
    return next(s for s in res["steps"] if s[0].startswith(prefix))


def test_pension_mutav_layer1_base_by_year():
    # 47(ב1)(1): 11% מ"הכנסה לעמית עצמאי" (עד הכנסה מזכה לשנה): 2023 — 112,800; 2024 ואילך — 116,400
    a23 = run("pension", "--income", "200000", "--deposit", "30000", "--year", "2023")
    a24 = run("pension", "--income", "200000", "--deposit", "30000", "--year", "2024")
    assert step(a23, "47(ב1)(1)")[2] == pytest.approx(0.11 * 112800)
    assert step(a24, "47(ב1)(1)")[2] == pytest.approx(0.11 * 116400)


def test_pension_not_mutav_credit_floor_by_year():
    # 45א(ד)(1): רצפת זיכוי — 2023: 2,196; 2024–2027: 2,268 (הכנסה 20,000, הפקדה 5,000 — לא עמית מוטב)
    a23 = run("pension", "--income", "20000", "--deposit", "5000", "--year", "2023")
    a25 = run("pension", "--income", "20000", "--deposit", "5000", "--year", "2025")
    assert step(a23, "45א(ב),(ד)")[2] == 2196
    assert step(a25, "45א(ב),(ד)")[2] == 2268
