#!/usr/bin/env python3
"""
בדיקת מקור לכל פרמטר מס בשנה השוטפת: האם הערך ב-tax_data.json מופיע בנוסח הסעיף שממנו הוא נלקח.

ספריית החקיקה עוקבת אחר התיקונים הרשמיים (official_watch.py ← מאגר החקיקה הלאומי של הכנסת). לכן:
חוק שתוקן → הספרייה נבנית מחדש → הערך כבר לא נמצא בסעיף → הבדיקה נכשלת → tax_data מסומן לעדכון.

סוגי מקור:
  statute  — הערך מופיע בנוסח הסעיף (נבדק אוטומטית)
  derived  — נגזר מערכים בחוק לפי נוסחה שבסעיף (נבדקים רכיבי הנוסחה)
  official — לוח רשמי שנשלף מאתר הרשות (ביטוח לאומי) — נבדק אוטומטית מול הערך שנשמר עם תאריך השליפה
  external — מקור רשמי שאינו בספרייה (חוק/צו/לוח אחר) — מסומן לאימות ידני, עם הפניה

  python param_check.py              # דוח + sources/param_provenance.json; קוד יציאה 1 אם ערך לא נמצא בסעיפו
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "scripts" / "tax_data.json").read_text())
LAWS = ROOT / "sources" / "laws"
OUT = ROOT / "sources" / "param_provenance.json"
_cache: dict[str, dict] = {}


def law(key: str) -> dict:
    if key not in _cache:
        _cache[key] = json.loads((LAWS / f"{key}.json").read_text())["sections"]
    return _cache[key]


def official_table(name: str) -> dict | None:
    f = ROOT / "sources" / "official_tables" / {"btl": "btl_employees.json"}[name]
    return json.loads(f.read_text()) if f.exists() else None


def get(path: str):
    cur = DATA
    for part in path.replace("]", "").replace("[", ".").split("."):
        cur = cur[int(part)] if isinstance(cur, list) else cur[part]
    return cur


def amount(v) -> list[str]:
    return [f"{int(v):,}"]


def pct(v) -> list[str]:
    p = round(v * 100, 2)
    s = f"{p:g}"
    return [f"{s}%", f"{s} %", f"{s}"]


# (נתיב ב-tax_data, תיאור, סוג, חוק, סעיף, מעצב)
CHECKS = [
    ("income_tax.brackets_annual[0].up_to", "מדרגת 10%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[1].up_to", "מדרגת 14%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[2].up_to", "מדרגת 20%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[3].up_to", "מדרגת 31%", "statute", "ordinance", "121", amount),
    ("income_tax.brackets_annual[4].up_to", "מדרגת 35%", "statute", "ordinance", "121", amount),
    ("income_tax.credit_point_annual", "נקודת זיכוי שנתית", "statute", "ordinance", "33א", amount),
    ("income_tax.surtax.threshold_annual", "סף מס יסף", "statute", "ordinance", "121ב", amount),
    ("income_tax.severance_exemption_per_year", "פטור מענק פרישה לשנה", "statute", "ordinance", "9(7א)", amount),
    ("corporate.corporate_tax_rate", "מס חברות", "statute", "ordinance", "126", pct),
    ("corporate.retained_profits_tax.rate", "תוספת רווחים כלואים", "statute", "ordinance", "81ב", pct),
    ("corporate.retained_profits_tax.base_threshold", "רצפת 750 אלף", "statute", "ordinance", "81ג", lambda v: ["750 אלף", f"{int(v):,}"]),
    ("retirement.qualifying_pension_ceiling_monthly", "תקרת קצבה מזכה", "statute", "ordinance", "9א", amount),
    ("pension.employee_insured_salary_cap_monthly", "הכנסה מזכה (47) — חודשי", "derived", "ordinance", "47",
     lambda v: [f"{int(v * 12):,}"]),
    ("pension.self_employed_qualifying_income_cap_annual", "תקרת הכנסה לעמית עצמאי", "derived", "ordinance", "47",
     lambda v: [f"{int(v / 2):,}"]),
    ("national_insurance.reduced_threshold_monthly", "סף השיעור המופחת", "statute", "ni", "334", amount),
    ("national_insurance.self_employed.full.ni", "עצמאי — שיעור מלא", "statute", "ni", "?#8", pct),
    ("national_insurance.self_employed.reduced.ni", "עצמאי — שיעור מופחת", "statute", "ni", "?#8", pct),
    ("national_insurance.employee.reduced.ni", "שכיר — שיעור מופחת", "statute", "ni", "?#8", pct),
    ("vat.rate", "שיעור מע\"מ", "statute", "vat", "2", pct),
    ("national_insurance.history.2027.employee.reduced.ni", "2027 — ניכוי עובד מופחת (נוסח קבוע)", "statute", "ni", "?#8", pct),
    ("national_insurance.history.2027.self_employed.reduced.ni", "2027 — עצמאי מופחת (נוסח קבוע)", "statute", "ni", "?#8", pct),
    ("vat.exempt_dealer_ceiling_annual", "תקרת עוסק פטור", "statute", "vat", "1", amount),
    ("real_estate.shevach_single_apartment_exemption_ceiling", "תקרת פטור דירה יחידה", "statute", "realestate", "49א", amount),
    ("real_estate.purchase_tax_single_apartment[0].up_to", "מס רכישה — דירה יחידה 0%", "statute", "realestate", "9", amount),
    ("real_estate.purchase_tax_additional_apartment[0].up_to", "מס רכישה — דירה נוספת 8%", "statute", "realestate", "9", amount),
    ("real_estate.purchase_tax_additional_apartment_permanent[0].up_to", "מס רכישה — סקאלה קבועה 5%", "statute", "realestate", "9", amount),
    ("real_estate.rent_residential_exemption_ceiling_monthly.value", "תקרת פטור שכירות", "statute", "rent_exemption", "2", amount),
    # ── לוח רשמי של המוסד לביטוח לאומי (official_tables.py → sources/official_tables/btl_employees.json)
    ("national_insurance.max_insurable_monthly", "תקרת ההכנסה המבוטחת", "official", "btl", "max_insurable_monthly", None),
    ("national_insurance.reduced_threshold_monthly", "סף השיעור המופחת (ב\"ל)", "official", "btl", "reduced_threshold_monthly", None),
    ("national_insurance.employee.reduced.health", "בריאות — שיעור מופחת", "official", "btl", "health.reduced.employee", None),
    ("national_insurance.employee.full.health", "בריאות — שיעור מלא", "official", "btl", "health.full.employee", None),
    ("national_insurance.employee.full.ni", "שכיר — שיעור מלא", "official", "btl", "ni.full.employee", None),
    ("national_insurance.employer.reduced", "מעסיק — שיעור מופחת", "official", "btl", "ni.reduced.employer", None),
    ("national_insurance.employer.full", "מעסיק — שיעור מלא", "official", "btl", "ni.full.employer", None),
    ("national_insurance.controlling_shareholder.employer.full", "בעל שליטה — מעסיק מלא", "official", "btl", "columns.controlling_shareholder.full_employer", None),
    ("national_insurance.controlling_shareholder.employer.reduced", "בעל שליטה — מעסיק מופחת", "official", "btl", "columns.controlling_shareholder.reduced_employer", None),
    ("car_benefit.price_cap_2026", "תקרת מחיר לשווי רכב", "statute", "car_benefit_regs", "1", amount),
    ("car_benefit.monthly_reduction_2026.electric", "הפחתת שווי — רכב חשמלי", "statute", "car_benefit_temp_regs", "1", amount),
    ("car_benefit.monthly_reduction_2026.plugin", "הפחתת שווי — פלאג-אין", "statute", "car_benefit_temp_regs", "1", amount),
    ("car_benefit.monthly_reduction_2026.hybrid", "הפחתת שווי — היברידי", "statute", "car_benefit_temp_regs", "1", amount),
]


def run() -> dict:
    rows = []
    for path, label, kind, key, section, fmt in CHECKS:
        v = get(path)
        rec = {"path": path, "label": label, "value": v, "kind": kind, "law": key, "section": section}
        if kind == "official":
            tbl = official_table(key)
            if tbl is None:
                rec.update(found=None, status="🟡 הלוח הרשמי לא נשלף (הרץ official_tables.py)")
            else:
                ov = tbl["data"]
                for part in section.split("."):
                    ov = ov.get(part) if isinstance(ov, dict) else None
                ok = ov is not None and abs(float(ov) - float(v)) < 1e-6
                rec.update(found=ok, official_value=ov, fetched_at=tbl["fetched_at"], source_url=tbl["url"],
                           section_display="לוח רשמי — ביטוח לאומי",
                           status=(f"✅ תואם ללוח הרשמי של ביטוח לאומי (נשלף {tbl['fetched_at'][:10]})" if ok
                                   else f"🔴 בלוח הרשמי: {ov} — לעדכן את tax_data.json"))
        elif kind == "external":
            rec.update(found=None, status="🟡 מקור רשמי מחוץ לספרייה — לאמת ידנית")
        else:
            secs = law(key)
            text = "\n".join(t["text"] for k, t in secs.items() if k == section or k.startswith(section + "("))
            needles = fmt(v)
            hit = next((n for n in needles if n in text), None)
            shown = "טבלת השיעורים שבחוק (לוח)" if section.startswith("?#") else f"סעיף {section}"
            rec["section_display"] = shown
            rec.update(found=bool(hit), needle=hit or needles[0],
                       status=(f"✅ מופיע ב{shown}" + (" (רכיב הנוסחה)" if kind == "derived" else "")) if hit
                       else f"🔴 לא נמצא ב{shown} — ייתכן שהחוק תוקן; לעדכן את tax_data.json")
        rows.append(rec)
    status = {}
    sp = ROOT / "sources" / "official_status.json"
    if sp.exists():
        st = json.loads(sp.read_text())
        status = {k: {"checked_at": st.get("checked_at"), "status": r.get("status"),
                      "official_latest_publication": r.get("official_latest_publication")}
                  for k, r in st["laws"].items()}
    return {"checked_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "tax_year": DATA["_meta"]["tax_year"], "params": rows, "laws_official_status": status}


def report(r: dict) -> str:
    ok = sum(1 for p in r["params"] if p["found"])
    bad = [p for p in r["params"] if p["found"] is False]
    ext = [p for p in r["params"] if p["found"] is None]
    lines = [f"# מקור לכל פרמטר — שנת המס {r['tax_year']}", "",
             f"נבדק {r['checked_at']}: {ok} ערכים נמצאו בנוסח הסעיף, {len(bad)} לא נמצאו, {len(ext)} ממקור רשמי מחוץ לספרייה.", "",
             "| פרמטר | ערך | מקור | מצב |", "|---|---|---|---|"]
    for p in r["params"]:
        src = ("ביטוח לאומי — לוח רשמי" if p["kind"] == "official" else f"{p['law']} {p['section']}") if p["law"] else p["section"]
        lines.append(f"| {p['label']} | {p['value']} | {src} | {p['status']} |")
    return "\n".join(lines)


def main() -> None:
    r = run()
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=1))
    print(report(r))
    sys.exit(1 if any(p["found"] is False for p in r["params"]) else 0)


if __name__ == "__main__":
    main()
