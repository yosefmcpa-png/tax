import subprocess, sys, pathlib
CALC = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "calc.py"
def run(*a):
    return subprocess.run([sys.executable, str(CALC), *a], capture_output=True, text=True).stdout

def test_default_warns_labor_only():
    assert "אזהרה" in run("income-tax", "--income", "200000")

def test_nonlabor_higher_than_labor_only():
    a = run("income-tax", "--income", "0", "--non-labor-income", "400000", "--credit-points", "0")
    b = run("income-tax", "--income", "400000", "--credit-points", "0")
    import re
    f = lambda s: int(re.search(r"סה\"כ מס הכנסה[^|]*\| \*\*([\d,]+)", s).group(1).replace(",", ""))
    assert f(a) > f(b)

def test_no_valid_books_equals_nonlabor():
    import re
    f = lambda s: int(re.search(r"סה\"כ מס הכנסה[^|]*\| \*\*([\d,]+)", s).group(1).replace(",", ""))
    a = run("income-tax", "--income", "400000", "--no-valid-books", "--credit-points", "0")
    b = run("income-tax", "--income", "0", "--non-labor-income", "400000", "--credit-points", "0")
    assert f(a) == f(b)
