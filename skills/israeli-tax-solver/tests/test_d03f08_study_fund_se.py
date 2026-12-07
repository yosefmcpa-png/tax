import subprocess, sys, pathlib
CALC = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "calc.py"
def test_employer_salary_reduces_basis():
    out = subprocess.run([sys.executable, str(CALC), "study-fund", "--mode", "self-employed", "--business-income", "250000",
                          "--deposit", "9000", "--employer-salary", "120000"], capture_output=True, text=True).stdout
    assert "5,850" in out
