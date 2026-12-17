"""תיקוני הצוות האדום D12–D14 (F09) ב-calc.py: olim, residency-days, trust-income, foreign-entities."""
import json
import subprocess
import sys
from pathlib import Path

CALC = Path(__file__).resolve().parents[1] / "scripts" / "calc.py"


def run(*args, ok=True):
    p = subprocess.run([sys.executable, str(CALC), "--json", *args], capture_output=True, text=True)
    if ok:
        assert p.returncode == 0, p.stderr
        return json.loads(p.stdout.split("```json", 1)[1].split("```", 1)[0])
    return p


def test_olim_returning_unknown_israel_link_no_exemption_computed():
    r = run("olim", "--status", "returning", "--arrival-date", "2020-01-01", "--years-abroad", "7", "--no-resident-2007-2009",
            "--purchase-date", "2015-01-01", "--sale-date", "2021-01-01", "--real-gain", "500000")
    assert "gain_tax" not in r and "gain_exempt" not in r
    assert any("לא ניתן לקבוע" in n for n in r["notes"])


def test_olim_returning_between_5_and_10_years_unknown_2007_2009_is_unknown():
    r = run("olim", "--status", "returning", "--arrival-date", "2024-01-01", "--years-abroad", "5.5")
    assert r["category"] == "unknown"


def test_residency_days_contradictory_input_warns():
    r = run("residency-days", "--days-year", "300", "--abroad-year", "266")
    assert any("סתירה" in n for n in r["notes"])


def test_trust_special_rejects_nan_inf_and_full_rate():
    for bad in ("nan:0.25", "inf:0.25", "1000:1"):
        p = run("trust-income", "--ordinary-income", "100000", "--special", bad, ok=False)
        assert p.returncode != 0


def test_cfc_controller_below_10pct_no_notional_dividend():
    r = run("foreign-entities", "--mode", "cfc", "--passive-profit", "1000000", "--share", "1",
            "--controller-holding", "0.05", "--rate", "0.25")
    assert r["notional_dividend"] is None and r["tax"] is None


def test_fpc_not_fpc_no_tax():
    r = run("foreign-entities", "--mode", "fpc", "--profit", "1000000", "--share", "1", "--controlling",
            "--no-few-owners", "--il-individuals", "0.5", "--no-in-decree")
    assert r["fpc_status"] is False and r["net_tax"] is None
