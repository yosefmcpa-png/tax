"""
D07-F05 — calc.py crypto-gain: רווח הון ריאלי בנכס דיגיטלי (88, 91(ב),(ב1),(ד), 92, 121ב).
הערכים הצפויים חושבו ידנית מהנוסחאות שבחוק ומסדרת המדד שב-cpi_series.json (לא דרך calc.py):
  מדד 2020-02 = 87.9229 ; 2026-02 = 103.5009 ; 2010-05 = 81.3956 ; 2026-05 = 104.801 ; סף מס יסף 2026 = 721,560.
  מכירה 1: עלות 100,000, תמורה 250,000, רכישה 20.3.2020, מכירה 20.3.2026 (מדד ידוע: יום >= 15 → חודש קודם).
    סכום אינפלציוני = 100,000 × (103.5009 − 87.9229) / 87.9229 = 17,717.80 ; ריאלי = 150,000 − 17,717.80 = 132,282.20 ; מס 25% = 33,070.55
  מכירה 2: עלות 50,000, תמורה 200,000, רכישה 1.7.2010 (יום < 15 → חודשיים אחורה: 2010-05), מכירה 30.6.2026 (→ 2026-05).
    אינפלציוני = 50,000 × (104.801 − 81.3956) / 81.3956 = 14,377.56 ; ריאלי = 135,622.44
    ימי החזקה 5,843 ; עד 1.1.2012 : 549 ימים → 135,622.44 × 549/5,843 = 12,742.89 (20%) ; היתרה 122,879.55 (25%) ; מס 33,268.47
"""
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def run(*args, ok=True):
    r = subprocess.run([sys.executable, str(SCRIPTS / "calc.py"), "--json", *args], capture_output=True, text=True, timeout=30)
    if not ok:
        return r
    assert r.returncode == 0, r.stderr + r.stdout
    return json.loads(r.stdout.split("```json", 1)[1].split("```", 1)[0])


LOT1 = "100000:250000:2020-03-20:2026-03-20"
LOT2 = "50000:200000:2010-07-01:2026-06-30"


def test_post_2012_lot_real_gain_and_25pct():
    r = run("crypto-gain", "--lot", LOT1)
    assert r["lots"][0]["inflationary"] == pytest.approx(17717.80, abs=0.5)
    assert r["net_real_gain"] == pytest.approx(132282.20, abs=0.5)
    assert r["tax"] == pytest.approx(33070.55, abs=0.5)
    assert r["real_pre_2012"] == 0 and r["total"] == pytest.approx(33070.55, abs=0.5)


def test_pre_2012_lot_linear_split_20_25():
    r = run("crypto-gain", "--lot", LOT2)
    assert r["real_pre_2012"] == pytest.approx(12742.89, abs=0.5)
    assert r["real_post_2012"] == pytest.approx(122879.55, abs=0.5)
    assert r["tax"] == pytest.approx(33268.47, abs=0.5)


def test_inflationary_capped_at_gain():
    # רווח 5,000 < הפרשי מדד 17,718 → כל הרווח אינפלציוני (פטור), רווח ריאלי 0
    r = run("crypto-gain", "--lot", "100000:105000:2020-03-20:2026-03-20")
    assert r["net_real_gain"] == 0 and r["tax"] == 0


def test_loss_offsets_real_gain_and_carry():
    # הפסד 40,000 (140,000→100,000) + הפסד מועבר 10,000 → רווח חייב 132,282.20 − 50,000 = 82,282.20 ; מס 20,570.55
    r = run("crypto-gain", "--lot", LOT1, "--lot", "140000:100000:2021-01-20:2026-02-20", "--carry-loss", "10000")
    assert r["losses_current"] == 40000
    assert r["net_real_gain"] == pytest.approx(82282.20, abs=0.5)
    assert r["tax"] == pytest.approx(20570.55, abs=0.5) and r["loss_remaining"] == 0


def test_excess_loss_carried_forward():
    r = run("crypto-gain", "--lot", "100000:60000:2021-01-20:2026-02-20")
    assert r["tax"] == 0 and r["loss_remaining"] == 40000


def test_surtax_3pct_on_income_above_threshold():
    # (700,000 + 132,282.20) − 721,560 = 110,722.20 × 3% = 3,321.67 ; הון בלבד 132,282 < סף → ללא 2% ; סה"כ 36,392.22
    r = run("crypto-gain", "--lot", LOT1, "--other-income", "700000")
    assert r["surtax"]["general"] == pytest.approx(3321.67, abs=0.5)
    assert r["surtax"]["capital_extra"] == 0
    assert r["total"] == pytest.approx(36392.22, abs=0.5)


def test_report_due_30_days_after_sale():
    # 91(ד)(1): 30 ימים מיום המכירה — 20.3.2026 + 30 = 19.4.2026
    r = run("crypto-gain", "--lot", LOT1)
    assert r["lots"][0]["report_due"] == str(date(2026, 3, 20) + timedelta(days=30)) == "2026-04-19"


@pytest.mark.parametrize("lot", ["1:2:1999-01-01:2026-01-01", "1:2:2001-01-01:2026-01-01", "1:2:2026-05-01:2026-01-01", "bad"])
def test_unsupported_or_invalid_lots_refuse(lot):
    r = run("crypto-gain", "--lot", lot, ok=False)
    assert r.returncode != 0


def test_existing_capital_gain_unchanged():
    # 100,000 × 25% = 25,000 (91(ב)(1)) — הפקודה הקיימת לא נשברה
    r = run("capital-gain", "--gain", "100000")
    assert r["tax"] == 25000 and r["total"] == 25000
