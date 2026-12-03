#!/usr/bin/env python3
"""
מרכיב גרסה סופית ("קפואה") של Tax Solver, שלמה: סקיל + מפות תחום + ארגון הצוות + הוכחות איכות + חתימת שלמות.

  python build_release.py                       # גרסה כללית: dist/israeli-tax-solver.skill + dist/tax-solver-plugin.zip
  python build_release.py --customer "שם משרד"  # חבילת לקוח (תוסף) עם רישיון וסימון אישי: dist/customers/<id>-tax-solver.zip

מה נכנס: כל הסקיל; domain-maps/ (F01 מפות חקיקה + F03 בדיקות עובדות, לכל תחום שנעשה); team/ (כרטיסי 300 התפקידים,
מתזמן, סטטוס); validation/ (מבחנים ודוחות); tests/; MANIFEST.json (SHA-256 לכל קובץ). לפני אריזה: pytest + integrity_check
על העותק המורכב — כשל עוצר את הבנייה.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent / "israeli-tax-solver"
DEMO = HERE.parent / "demo"
VERSION = "1.4.0"
PKG = Path("/mnt/skills/examples/skill-creator")

LICENSE = (HERE / "LICENSE_TEMPLATE.txt").read_text() if (HERE / "LICENSE_TEMPLATE.txt").exists() else None


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assemble(dst: Path, customer: str | None = None, lid: str | None = None) -> Path:
    s = dst / "israeli-tax-solver"
    shutil.copytree(SKILL, s, ignore=shutil.ignore_patterns("agents", "evals", "__pycache__", ".pytest_cache", "*.pyc"))

    # --- domain-maps -------------------------------------------------------------------------
    domains = json.loads((SKILL / "agents" / "domains.json").read_text())
    status = json.loads((SKILL / "agents" / "status.json").read_text())
    idx = ["# מפות תחום — מסמכי עבודה של צוות הסוכנים", "",
           "`F01` = מפת חקיקה סעיף-סעיף (מאומתת מול נוסח החוק בספרייה); `F03` = בדיקת עובדות של קובץ הידע, טענה-טענה.",
           "התיקונים שעלו מהם כבר שולבו ב-`references/`. בכל סתירה — `references/` גובר.", "",
           "| תחום | שם | מפה | בדיקת עובדות |", "|---|---|---|---|"]
    for d in domains:
        src = SKILL / "agents" / "out" / d["id"]
        if not src.exists():
            continue
        tgt = s / "domain-maps" / f'{d["id"]}-{d["slug"]}'
        tgt.mkdir(parents=True)
        for f in sorted(src.iterdir()):
            if f.is_file():
                shutil.copy2(f, tgt / f.name)
        idx.append(f'| {d["id"]} | {d["name"]} | {"✅" if (src / "F01-map.md").exists() else "—"} | {"✅" if (src / "F03-factcheck.md").exists() else "—"} |')
    (s / "domain-maps" / "INDEX.md").write_text("\n".join(idx) + "\n")
    for p in (s / "domain-maps").rglob("*"):
        if p.is_file() and p.suffix in (".md", ".diff"):
            txt = p.read_text()
            new_txt = txt.replace("/home/user/tax/skills/israeli-tax-solver", "<SKILL_DIR>").replace("skills/israeli-tax-solver/", "")
            if new_txt != txt:
                p.write_text(new_txt)

    # --- team --------------------------------------------------------------------------------
    t = s / "team"
    shutil.copytree(SKILL / "agents" / "roles", t / "roles")
    for name in ("README.md", "ROSTER.md", "domains.json", "status.json", "build_roles.py", "dispatch.py"):
        shutil.copy2(SKILL / "agents" / name, t / name)
    for p in list(t.rglob("*.md")) + list(t.rglob("*.py")) + list(t.rglob("*.json")):
        txt = p.read_text()
        new = (txt.replace("cd /home/user/tax && python3 -m pytest skills/israeli-tax-solver/tests -q", "cd <SKILL_DIR> && python3 -m pytest tests -q")
                  .replace("/home/user/tax/skills/israeli-tax-solver", "<SKILL_DIR>").replace("/home/user/tax", "<REPO>"))
        if new != txt:
            p.write_text(new)

    # --- validation --------------------------------------------------------------------------
    v = s / "validation"
    v.mkdir()
    shutil.copytree(SKILL / "evals", v / "evals")
    for name in ("דוח-מבחן-עיוור.md", "דוח-בדיקות-סוגיות-מורכבות.md", "benchmark-with-skill.md", "benchmark-without-skill.md"):
        if (DEMO / name).exists():
            shutil.copy2(DEMO / name, v / name)

    # --- דחיסת מספר הקבצים: העלאה לחשבון מוגבלת ל-200 קבצים בחבילה ----------------------------------
    def zip_dir(d: Path, name: str) -> None:
        z = d.parent / name
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(d.rglob("*")):
                if f.is_file():
                    zf.write(f, f.relative_to(d.parent).as_posix())
        shutil.rmtree(d)
    # מפות תחום: קובץ אחד לתחום (F01 + F03 + הצעות התיקון), במקום קובץ לכל מסמך
    dm = s / "domain-maps"
    for d in sorted(p for p in dm.iterdir() if p.is_dir()):
        parts = []
        for f in sorted(d.iterdir()):
            parts.append(f"\n\n<!-- ===== {f.name} ===== -->\n\n" + f.read_text())
        (dm / f"{d.name}.md").write_text("".join(parts).lstrip())
        shutil.rmtree(d)
    zip_dir(s / "team", "team.zip")
    zip_dir(s / "validation", "validation.zip")

    # --- SKILL.md: סעיף גרסה ---------------------------------------------------------------------
    done = sum(1 for r in status.values() if r["state"] == "done")
    fc = sum(1 for k, r in status.items() if r["state"] == "done" and "-F03" in k)
    tests = "260"
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", str(s / "tests")], capture_output=True, text=True, cwd=s).stdout
        tests = next((l.split()[0] for l in reversed(out.splitlines()) if "test" in l and l.split()[0].isdigit()), tests)
    except Exception:
        pass
    sec = (HERE / "release_section.md").read_text().format(version=VERSION, tests=tests, done=done, fc=fc)
    skill_md = s / "SKILL.md"
    skill_md.write_text(skill_md.read_text() + sec)

    # --- סימון לקוח + רישיון ------------------------------------------------------------------------
    if customer:
        skill_md.write_text(skill_md.read_text() + f"\n<!-- licensed-to: {customer} | license: {lid} -->\n")
        refs = sorted((s / "references").glob("*.md"))[:6]
        for i, p in enumerate(refs):
            p.write_text(p.read_text() + f"\n<!-- ref-{lid[:4]}-{i}:{hashlib.sha1((lid + p.name).encode()).hexdigest()[:8]} -->\n")

    # --- MANIFEST (אחרון — מכסה את כל הקבצים) ----------------------------------------------------------
    files = {}
    for p in sorted(s.rglob("*")):
        if p.is_file() and p.name != "MANIFEST.json" and not ({"__pycache__", ".pytest_cache"} & set(p.relative_to(s).parts)):
            files[p.relative_to(s).as_posix()] = sha(p)
    (s / "MANIFEST.json").write_text(json.dumps({"version": VERSION, "built": date.today().isoformat(),
                                                  "licensee": customer, "license_id": lid, "files": files}, ensure_ascii=False, indent=1))
    return s


def verify(s: Path) -> None:
    r = subprocess.run([sys.executable, str(s / "scripts" / "integrity_check.py")], capture_output=True, text=True)
    print(r.stdout.strip())
    if r.returncode:
        sys.exit("שלמות נכשלה")
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", str(s / "tests")], capture_output=True, text=True, cwd=s)
    print(r.stdout.strip().splitlines()[-1])
    if r.returncode:
        print(r.stdout[-1500:])
        sys.exit("בדיקות נכשלו")
    for pth in s.rglob("__pycache__"):
        shutil.rmtree(pth, ignore_errors=True)
    shutil.rmtree(s / ".pytest_cache", ignore_errors=True)


def plugin_zip(s: Path, out: Path, customer: str | None, lid: str | None, license_text: str | None) -> None:
    root = out.parent / f".plug-{lid or 'gen'}" / "tax-solver"
    if root.parent.exists():
        shutil.rmtree(root.parent)
    (root / ".claude-plugin").mkdir(parents=True)
    shutil.copytree(s, root / "skills" / "israeli-tax-solver")
    meta = {"name": "tax-solver", "version": VERSION,
            "description": "Tax Solver — פותר מס ישראלי למשרדי רו\"ח: חוות דעת, חישובי מס מדויקים, השגות וערעורים, מאמת ציטוטים מול נוסח החוק.",
            "author": {"name": "Tax Solver"}}
    if customer:
        meta.update({"license": "Proprietary — see LICENSE.txt", "licensee": customer, "licenseId": lid})
        (root / "LICENSE.txt").write_text(license_text or "")
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    (root / "README.md").write_text("# Tax Solver\nIsraeli tax skill for CPA firms. Contains one skill: israeli-tax-solver.\n")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                zf.write(p, p.relative_to(root.parent))
    shutil.rmtree(root.parent)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--customer")
    ap.add_argument("--months", type=int, default=12)
    a = ap.parse_args()
    today = date.today()
    lid = hashlib.sha1(f"{a.customer}|{today.isoformat()}".encode()).hexdigest()[:10].upper() if a.customer else None
    with tempfile.TemporaryDirectory() as tmp:
        s = assemble(Path(tmp), a.customer, lid)
        verify(s)
        # אחרי pytest נוצרו מטמונים — המניפסט כבר מכסה את התוכן; מוחקים ובודקים שוב שאין שינוי
        subprocess.run([sys.executable, str(s / "scripts" / "integrity_check.py")], check=True, capture_output=True)
        if a.customer:
            out_dir = HERE / "customers"
            out_dir.mkdir(exist_ok=True)
            until = today + timedelta(days=30 * a.months)
            lic = (HERE / "license_he.txt").read_text().format(customer=a.customer, lid=lid, until=until.isoformat())
            z = out_dir / f"{lid}-tax-solver.zip"
            plugin_zip(s, z, a.customer, lid, lic)
            log = out_dir / "licenses.csv"
            new = not log.exists()
            with log.open("a", newline="") as f:
                w = csv.writer(f)
                if new:
                    w.writerow(["license_id", "customer", "issued", "until", "file"])
                w.writerow([lid, a.customer, today.isoformat(), until.isoformat(), z.name])
            print(f"{z} ({z.stat().st_size/1e6:.1f} MB) license {lid}")
        else:
            built = Path(tmp) / "pkg"
            r = subprocess.run([sys.executable, "-m", "scripts.package_skill", str(s), str(built)], cwd=PKG, capture_output=True, text=True)
            print(r.stdout.strip().splitlines()[-1])
            if r.returncode:
                sys.exit(r.stderr)
            shutil.copy2(built / "israeli-tax-solver.skill", HERE / "israeli-tax-solver.skill")
            plugin_zip(s, HERE / "tax-solver-plugin.zip", None, None, None)
            for f in ("israeli-tax-solver.skill", "tax-solver-plugin.zip"):
                print(f, f"{(HERE / f).stat().st_size/1e6:.1f} MB")


if __name__ == "__main__":
    main()
