#!/usr/bin/env python3
"""
לוחות רשמיים מאתרי הרשויות — נשמרים ב-sources/official_tables/*.json עם תאריך שליפה וכתובת.

כרגע: המוסד לביטוח לאומי — "עובדים שכירים: שיעורי דמי ביטוח" (btl.gov.il, מקור רשמי):
  סף השיעור המופחת, ההכנסה המרבית החייבת, שיעורי עובד/מעסיק/בריאות לכל טור (כולל בעל שליטה בחברת מעטים).

  python official_tables.py            # שליפה ועדכון
  python official_tables.py --offline  # הצגת הלוח השמור

רשת: www.btl.gov.il. אתר רשות המסים (gov.il) חוסם כלים אוטומטיים — לא נעקף; לוחות העזר שלה נבדקים ידנית.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sources" / "official_tables"
UA = "TaxSolverResearch/1.0 (legal research tool)"
BTL_EMPLOYEES = "https://www.btl.gov.il/Insurance/Rates/Pages/%d7%9c%d7%a2%d7%95%d7%91%d7%93%d7%99%d7%9d%20%d7%a9%d7%9b%d7%99%d7%a8%d7%99%d7%9d.aspx"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", errors="ignore")


def _cells(row: str) -> list[str]:
    out = []
    for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, flags=re.S):
        t = html.unescape(re.sub(r"<[^>]+>", " ", c))
        t = re.sub(r"\(החל ב-\s*[^)]*\)", "", t)
        out.append(re.sub(r"[\s​]+", " ", t).strip())
    return out


def _pct(s: str) -> float | None:
    m = re.search(r"(\d+(?:\.\d+)?)\s*%", s)
    return round(float(m.group(1)) / 100, 6) if m else None


def _amount(s: str) -> int | None:
    m = re.search(r"(\d{1,3}(?:,\d{3})+)", s)
    return int(m.group(1).replace(",", "")) if m else None


def parse_btl_employees(page: str) -> dict:
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", page, flags=re.S)
    rows = [_cells(r) for r in re.findall(r"<tr[^>]*>(.*?)</tr>", body, flags=re.S)]
    rows = [r for r in rows if any(r)]
    res: dict = {"columns": {}}
    for r in rows:
        joined = " ".join(r)
        if "שיעור מופחת" in joined and "שיעור מלא" in joined:
            res["reduced_threshold_monthly"] = _amount(r[1]) if len(r) > 1 else None
            res["max_insurable_monthly"] = _amount(r[2]) if len(r) > 2 else None
        elif r[0] == "דמי ביטוח לאומי" and len(r) >= 7:
            res["ni"] = {"reduced": {"employer": _pct(r[1]), "employee": _pct(r[2])},
                         "full": {"employer": _pct(r[4]), "employee": _pct(r[5])}}
        elif r[0] == "דמי ביטוח בריאות" and len(r) >= 7:
            res["health"] = {"reduced": {"employee": _pct(r[2])}, "full": {"employee": _pct(r[5])}}
        elif r[0].startswith("טור 1") and len(r) >= 7:
            # סדר העמודות בטבלת הטורים: מופחת [סה"כ, עובד, מעסיק] | מלא [סה"כ, עובד, מעסיק]
            res["columns"]["resident_employee"] = {"reduced_total_employee": _pct(r[2]), "reduced_employer": _pct(r[3]),
                                                    "full_total_employee": _pct(r[5]), "full_employer": _pct(r[6])}
        elif r[0].startswith("טור 2") and len(r) >= 7:
            res["columns"]["controlling_shareholder"] = {"reduced_total_employee": _pct(r[2]), "reduced_employer": _pct(r[3]),
                                                         "full_total_employee": _pct(r[5]), "full_employer": _pct(r[6])}
    need = ["reduced_threshold_monthly", "max_insurable_monthly", "ni", "health"]
    missing = [k for k in need if not res.get(k)]
    if missing:
        raise ValueError(f"מבנה הדף השתנה — לא נמצאו: {missing}")
    return res


def refresh() -> dict:
    page = fetch(BTL_EMPLOYEES)
    data = parse_btl_employees(page)
    rec = {"source": "המוסד לביטוח לאומי — עובדים שכירים: שיעורי דמי ביטוח (מקור רשמי)", "url": BTL_EMPLOYEES,
           "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "data": data}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "btl_employees.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    return rec


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    rec = json.loads((OUT / "btl_employees.json").read_text()) if a.offline else refresh()
    print(json.dumps(rec, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"✗ {e}", file=sys.stderr)
        sys.exit(1)
