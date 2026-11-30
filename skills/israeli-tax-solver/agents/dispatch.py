#!/usr/bin/env python3
"""
מתזמן 300 התפקידים — מחלק לגלים לפי תלות, ומנהל מצב ב-status.json.

  python agents/dispatch.py next [--n 4] [--domain D05]   # התפקידים הבאים שמוכנים לריצה + הנחיה מוכנה לסוכן
  python agents/dispatch.py start D01-F01 D02-F01          # סימון כרץ
  python agents/dispatch.py done D01-F01 [--note "..."]    # סימון כהושלם
  python agents/dispatch.py fail D01-F01 --note "..."      # סימון ככשל (ירוץ שוב)
  python agents/dispatch.py report                          # מצב כללי לפי גל ותחום

כלל תלות: תפקיד בתחום D מוכן כשכל תפקידי D בגלים קודמים הושלמו.
מגבלת מקביליות מומלצת: 4 — מגבלת השימוש של החשבון נשברה כבר ב-3–4 סוכנים במקביל.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATUS = HERE / "status.json"

PROMPT = """אתה תפקיד {rid} בצוות של 300 סוכנים שבונה את סקיל המס הישראלי.
קרא את כרטיס התפקיד שלך ופעל לפיו בדיוק — הוא מגדיר משימה, היקף, קבצים מותרים וקריטריוני קבלה:
  {card}
כתוב רק לקבצים שבסעיף "פלט" בכרטיס. סיים בדוח קצר לפי סעיף "דוח סיום"."""


def load() -> dict:
    return json.loads(STATUS.read_text())


def save(st: dict) -> None:
    STATUS.write_text(json.dumps(st, ensure_ascii=False, indent=1))


def ready(st: dict, domain: str | None = None) -> list[str]:
    out = []
    for rid, r in st.items():
        if r["state"] not in ("pending", "failed"):
            continue
        d = rid.split("-")[0]
        if domain and d != domain:
            continue
        earlier = [x for x, y in st.items() if x.startswith(d + "-") and y["wave"] < r["wave"]]
        if all(st[x]["state"] == "done" for x in earlier):
            out.append(rid)
    return sorted(out, key=lambda x: (st[x]["wave"], x))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["next", "start", "done", "fail", "report"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--domain")
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    st = load()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.cmd == "next":
        for rid in ready(st, a.domain)[: a.n]:
            card = HERE / st[rid]["card"]
            print(f"### {rid}\n{PROMPT.format(rid=rid, card=card)}\n")
    elif a.cmd in ("start", "done", "fail"):
        state = {"start": "running", "done": "done", "fail": "failed"}[a.cmd]
        for rid in a.ids:
            st[rid]["state"] = state
            st[rid][f"{state}_at"] = now
            if a.note:
                st[rid]["note"] = a.note
        save(st)
        print(f"{len(a.ids)} → {state}")
    else:
        c = Counter(r["state"] for r in st.values())
        print(f"סה\"כ {len(st)}: " + ", ".join(f"{k} {v}" for k, v in sorted(c.items())))
        for w in sorted({r["wave"] for r in st.values()}):
            cw = Counter(r["state"] for r in st.values() if r["wave"] == w)
            print(f"  גל {w}: " + ", ".join(f"{k} {v}" for k, v in sorted(cw.items())))
        nxt = ready(st)
        print(f"מוכנים לריצה עכשיו: {len(nxt)} — {', '.join(nxt[:8])}{'…' if len(nxt) > 8 else ''}")


if __name__ == "__main__":
    main()
