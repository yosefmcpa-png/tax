#!/usr/bin/env python3
"""
ציינון תשובות מול סט הזהב (golden_cases.json).

קלט: קובץ JSON של תשובות: [{"id": "g01", "final_number": 50778, "answer": "טקסט התשובה"}, ...]
  - בשאלות numeric: final_number נבדק מול numeric_answer בטולרנס.
  - בשאלות keypoints: נכתב קובץ לבדיקה ידנית/ע"י בודק (keypoints_review.md) — הציון נקבע שם.
שימוש:
  python score_golden.py answers.json [--keypoints-grades grades.json] [--out report.md]
grades.json (אופציונלי): {"g09": true, "g10": false, ...} — ציוני keypoints.
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("answers"); ap.add_argument("--keypoints-grades"); ap.add_argument("--out"); ap.add_argument("--cases", default="golden_cases.json")
    a = ap.parse_args()
    cases = {c["id"]: c for c in json.loads((HERE / a.cases).read_text(encoding="utf-8"))}
    answers = {x["id"]: x for x in json.loads(Path(a.answers).read_text(encoding="utf-8"))}
    grades = json.loads(Path(a.keypoints_grades).read_text(encoding="utf-8")) if a.keypoints_grades else {}

    rows, num_ok, num_n, kp_ok, kp_n = [], 0, 0, 0, 0
    for cid, c in cases.items():
        ans = answers.get(cid, {})
        if c["check"] == "numeric":
            num_n += 1
            got = ans.get("final_number")
            try:
                targets = [c["numeric_answer"], *c.get("alt_answers", [])]
                ok = got is not None and any(abs(float(got) - t) <= max(c["tolerance"], 1e-9) for t in targets)
            except (TypeError, ValueError):
                ok = False
            num_ok += ok
            rows.append((cid, c["domain"], "מספרי", "✅" if ok else "❌", f"צפוי {c['numeric_answer']:,} · התקבל {got}"))
        else:
            kp_n += 1
            g = grades.get(cid)
            kp_ok += bool(g)
            rows.append((cid, c["domain"], "נקודות", "✅" if g else ("❌" if g is False else "⏳"), c["expected"][:70]))

    md = [f"# ציון סט הזהב — {Path(a.answers).name}", "",
          f"- **שאלות מספריות: {num_ok}/{num_n}** ({num_ok / num_n:.0%})",
          f"- שאלות עקרוניות: {kp_ok}/{kp_n}" + ("" if grades else " (לא צוינו — ראו grades)"), "",
          "| # | תחום | סוג | תוצאה | פירוט |", "|---|---|---|---|---|"]
    md += [f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} |" for r in rows]
    text = "\n".join(md)
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
    print(text)
    print(json.dumps({"numeric_correct": num_ok, "numeric_total": num_n, "keypoints_correct": kp_ok, "keypoints_total": kp_n}))


if __name__ == "__main__":
    main()
