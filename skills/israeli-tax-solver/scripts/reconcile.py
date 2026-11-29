#!/usr/bin/env python3
"""
התאמת הפקדות בנק מול הכנסות רשומות — הכלי המרכזי בהתמודדות עם שומה לפי "תנועות בבנק".

שימוש:
  python reconcile.py --bank bank.xlsx [--books receipts.csv] [--year 2023] [--out recon.xlsx]
                      [--date-col תאריך] [--amount-col זכות] [--desc-col תיאור] [--window 5]

קלט:
  --bank   קובץ CSV/XLSX של דפי בנק. העמודות מזוהות אוטומטית (תאריך / זכות|הפקדה|סכום / תיאור|פרטים);
           אפשר לציין במפורש. רק תנועות זכות (חיוביות) נבדקות.
  --books  (אופציונלי) קובץ הכנסות רשומות בספרים (קבלות/חשבוניות) עם תאריך וסכום.

פלט: טבלת Markdown + קובץ Excel עם גיליונות: סיכום, הפקדות מותאמות, הפקדות לא מוסברות לפי סיווג.
הסיווג לפי מילות מפתח הוא הצעה בלבד — כל שורה דורשת ראיה (הסכם הלוואה, אסמכתת העברה, תצהיר).
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd

CATEGORIES = [  # הסדר חשוב: ההתאמה הראשונה קובעת
    ("החזר מס / קצבה / ביטוח לאומי", r"מס הכנסה|החזר מס|ביטוח לאומי|בטוח לאומי|קצבה|מענק|רשות המסים"),
    ("ביטול / זיכוי / החזר רכישה", r"ביטול|החזר עסקה|refund|reversal"),
    ("משיכה מקופה / פנסיה / השתלמות", r"קרן השתלמות|גמל|פנסיה|פוליסה"),
    ("העברה בין חשבונות", r"העברה מחשבון|בין חשבונות|העברה עצמית|חסכון|פיקדון|פקדון|פדיון"),
    ("הלוואה / החזר הלוואה", r"הלוואה|הלואה|loan"),
    ("מתנה / משפחה", r"מתנה|חתונה|אבא|אמא|הורים|אחי|אחות|gift"),
    ("מזומן", r"מזומן|cash|מכונה"),
    ("העברה מלקוח (לבדוק מול חשבונית)", r"העברה|bit|ביט|פייבוקס|paybox|העב'|זיכוי מ"),
]

DATE_CANDS = ["תאריך", "תאריך ערך", "date", "Date"]
AMT_CANDS = ["זכות", "הפקדה", "בזכות", "credit", "Credit", "סכום", "amount", "Amount"]
DESC_CANDS = ["תיאור", "פרטים", "תאור", "אסמכתא", "description", "Description", "details"]


def load(path: str) -> pd.DataFrame:
    p = Path(path)
    if p.suffix.lower() in (".xlsx", ".xls"):
        return pd.read_excel(p)
    for enc in ("utf-8-sig", "cp1255", "utf-8"):
        try:
            return pd.read_csv(p, encoding=enc)
        except UnicodeDecodeError:
            continue
    raise SystemExit(f"לא ניתן לקרוא את {path}")


def pick(df: pd.DataFrame, explicit: str | None, cands: list[str], what: str) -> str:
    if explicit:
        if explicit not in df.columns:
            raise SystemExit(f"העמודה '{explicit}' לא נמצאה. עמודות: {list(df.columns)}")
        return explicit
    for c in cands:
        for col in df.columns:
            if str(col).strip() == c or c in str(col):
                return col
    raise SystemExit(f"לא זוהתה עמודת {what}. עמודות בקובץ: {list(df.columns)} — ציין במפורש.")


def classify(desc: str) -> str:
    for name, pat in CATEGORIES:
        if re.search(pat, desc or "", re.IGNORECASE):
            return name
    return "לא מסווג — דורש הסבר"


def ils(x: float) -> str:
    return f"{x:,.0f} ₪"


def main(argv: list[str]) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True); ap.add_argument("--books")
    ap.add_argument("--year", type=int); ap.add_argument("--out", default="reconciliation.xlsx")
    ap.add_argument("--date-col"); ap.add_argument("--amount-col"); ap.add_argument("--desc-col")
    ap.add_argument("--books-date-col"); ap.add_argument("--books-amount-col")
    ap.add_argument("--window", type=int, default=5, help="חלון ימים להתאמת הפקדה לקבלה")
    ap.add_argument("--vat", type=float, default=None, help="אם הספרים רשומים לפני מע\"מ — שיעור להגדלה (למשל 0.17)")
    a = ap.parse_args(argv)

    bank = load(a.bank)
    dc = pick(bank, a.date_col, DATE_CANDS, "תאריך")
    ac = pick(bank, a.amount_col, AMT_CANDS, "סכום/זכות")
    try:
        sc = pick(bank, a.desc_col, DESC_CANDS, "תיאור")
    except SystemExit:
        sc = None
    df = pd.DataFrame({
        "date": pd.to_datetime(bank[dc], dayfirst=True, errors="coerce"),
        "amount": pd.to_numeric(bank[ac].astype(str).str.replace(r"[,₪\s]", "", regex=True), errors="coerce"),
        "desc": bank[sc].astype(str) if sc else "",
    }).dropna(subset=["date", "amount"])
    df = df[df["amount"] > 0]
    if a.year:
        df = df[df["date"].dt.year == a.year]
    df = df.sort_values("date").reset_index(drop=True)
    df["matched_receipt"] = ""

    if a.books:
        books = load(a.books)
        bd = pick(books, a.books_date_col, DATE_CANDS, "תאריך (ספרים)")
        ba = pick(books, a.books_amount_col, AMT_CANDS, "סכום (ספרים)")
        bk = pd.DataFrame({"date": pd.to_datetime(books[bd], dayfirst=True, errors="coerce"),
                           "amount": pd.to_numeric(books[ba].astype(str).str.replace(r"[,₪\s]", "", regex=True),
                                                   errors="coerce")}).dropna()
        if a.vat:
            bk["amount"] = bk["amount"] * (1 + a.vat)
        used = set()
        for i, r in df.iterrows():
            cand = bk[(abs(bk["amount"] - r["amount"]) <= 1) &
                      (abs(bk["date"] - r["date"]) <= timedelta(days=a.window)) &
                      (~bk.index.isin(used))]
            if not cand.empty:
                j = cand.index[0]; used.add(j)
                df.at[i, "matched_receipt"] = f"קבלה {bk.at[j, 'date'].date()} {bk.at[j, 'amount']:,.0f}"

    un = df[df["matched_receipt"] == ""].copy()
    un["category"] = un["desc"].map(classify)
    summary = un.groupby("category")["amount"].agg(["count", "sum"]).sort_values("sum", ascending=False)

    md = ["### התאמת הפקדות בנק", "",
          f"- סה\"כ הפקדות: {len(df)} בסך {ils(df['amount'].sum())}",
          f"- מותאמות לקבלות בספרים: {len(df) - len(un)} בסך {ils(df['amount'].sum() - un['amount'].sum())}",
          f"- **לא מותאמות: {len(un)} בסך {ils(un['amount'].sum())}**", "",
          "| סיווג מוצע | מספר | סכום | ראיה נדרשת |", "|---|---|---|---|"]
    evidence = {
        "הלוואה / החזר הלוואה": "הסכם הלוואה, אסמכתת העברת הקרן המקורית, תצהיר המלווה/הלווה",
        "מתנה / משפחה": "תצהיר הנותן, משיכה תואמת מחשבון הנותן, אירוע (הזמנה לחתונה)",
        "העברה בין חשבונות": "דף החשבון השני המראה את החיוב המקביל",
        "החזר מס / קצבה / ביטוח לאומי": "אישור הגוף המשלם",
        "ביטול / זיכוי / החזר רכישה": "החשבונית המקורית והזיכוי",
        "משיכה מקופה / פנסיה / השתלמות": "אישור הקופה",
        "מזומן": "מקור המזומן (משיכה קודמת, מתנה) — סיכון גבוה בתיק שספריו נפסלו בגלל מזומן",
    }
    for cat, row in summary.iterrows():
        md.append(f"| {cat} | {int(row['count'])} | {ils(row['sum'])} | {evidence.get(cat, 'הסבר + אסמכתא; אחרת ייחשב הכנסה')} |")
    md += ["", "_הסיווג לפי מילות מפתח בתיאור התנועה הוא הצעה בלבד. הפקדה ללא ראיה — פקיד השומה יראה בה הכנסה._"]

    with pd.ExcelWriter(a.out) as w:
        summary.rename(columns={"count": "מספר", "sum": "סכום"}).to_excel(w, sheet_name="סיכום")
        df.rename(columns={"date": "תאריך", "amount": "סכום", "desc": "תיאור", "matched_receipt": "התאמה"}).to_excel(
            w, sheet_name="כל ההפקדות", index=False)
        un.rename(columns={"date": "תאריך", "amount": "סכום", "desc": "תיאור", "category": "סיווג"}).drop(
            columns=["matched_receipt"]).to_excel(w, sheet_name="לא מותאמות", index=False)
    md.append(f"\nקובץ Excel מפורט: `{a.out}`")
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1:])
