#!/usr/bin/env python3
"""
המרת תוצר Markdown (חוות דעת / השגה / מכתב) למסמך Word בעברית מימין לשמאל, בפורמט משרד.

שימוש:
  python make_docx.py --input opinion.md --output opinion.docx \
      [--firm "כהן ושות' רואי חשבון"] [--firm-details "רח' הרצל 1, תל אביב | 03-0000000 | office@x.co.il"] \
      [--logo logo.png] [--confidential] [--pdf]

נתמך: כותרות #/##/###, פסקאות, **מודגש**, *נטוי*, רשימות (- / 1.), טבלאות Markdown, ציטוט (>), קו מפריד (---),
בלוק קוד (``` ... ``` — לתבניות). כותרת עליונה עם שם המשרד/לוגו, כותרת תחתונה עם מספור עמודים.
--pdf ממיר גם ל-PDF באמצעות LibreOffice אם מותקן.
"""
from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = "David"          # גופן עברי מקובל במסמכים משפטיים; Word יחליף ל-Arial אם חסר
ACCENT = RGBColor(0x0F, 0x4C, 0x5C)


# ── RTL helpers ──────────────────────────────────────────────────────────
def rtl_paragraph(p, align=WD_ALIGN_PARAGRAPH.RIGHT):
    pPr = p._p.get_or_add_pPr()
    if pPr.find(qn("w:bidi")) is None:
        bidi = OxmlElement("w:bidi"); bidi.set(qn("w:val"), "1"); pPr.append(bidi)
    p.alignment = align


def rtl_run(run, size=11, bold=None, italic=None, color=None):
    rPr = run._r.get_or_add_rPr()
    if rPr.find(qn("w:rtl")) is None:
        r = OxmlElement("w:rtl"); r.set(qn("w:val"), "1"); rPr.append(r)
    fonts = rPr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts"); rPr.append(fonts)
    for k in ("w:ascii", "w:hAnsi", "w:cs"):
        fonts.set(qn(k), FONT)
    szcs = OxmlElement("w:szCs"); szcs.set(qn("w:val"), str(int(size * 2))); rPr.append(szcs)
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
        if bold:
            b = OxmlElement("w:bCs"); rPr.append(b)
    if italic is not None:
        run.italic = italic
    if color is not None:
        run.font.color.rgb = color


INLINE = re.compile(r"(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)")


def add_inline(p, text: str, size=11, bold=False, color=None):
    for part in INLINE.split(text):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            rtl_run(p.add_run(part[2:-2]), size, bold=True, color=color)
        elif part.startswith("*") and part.endswith("*") and len(part) > 2:
            rtl_run(p.add_run(part[1:-1]), size, bold=bold, italic=True, color=color)
        elif part.startswith("`") and part.endswith("`"):
            rtl_run(p.add_run(part[1:-1]), size, bold=bold, color=color)
        else:
            rtl_run(p.add_run(part), size, bold=bold, color=color)


def table_rtl(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:bidiVisual"); b.set(qn("w:val"), "1"); tblPr.append(b)
    tbl.alignment = WD_TABLE_ALIGNMENT.RIGHT


def shade(cell, hex_color="E6F0F2"):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hex_color)
    tcPr.append(sh)


def page_number_field(p):
    for code in ("PAGE",):
        r = p.add_run(); rtl_run(r, 9)
        f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
        it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = code
        f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
        r._r.append(f1); r._r.append(it); r._r.append(f2)


# ── builder ──────────────────────────────────────────────────────────────
def build(md: str, out: Path, firm: str | None, details: str | None, logo: str | None, confidential: bool):
    doc = Document()
    sec = doc.sections[0]
    sec.right_margin = sec.left_margin = Cm(2.2)
    sec.top_margin = Cm(2.0); sec.bottom_margin = Cm(2.0)
    sPr = sec._sectPr
    bidi = OxmlElement("w:bidi"); sPr.append(bidi)

    st = doc.styles["Normal"]
    st.font.name = FONT; st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn("w:cs"), FONT)

    # header
    hp = sec.header.paragraphs[0]
    rtl_paragraph(hp)
    if logo and Path(logo).exists():
        hp.add_run().add_picture(logo, height=Cm(1.4))
        hp = sec.header.add_paragraph(); rtl_paragraph(hp)
    if firm:
        add_inline(hp, firm, 13, bold=True, color=ACCENT)
    if details:
        dp = sec.header.add_paragraph(); rtl_paragraph(dp); add_inline(dp, details, 8.5, color=RGBColor(0x55, 0x55, 0x55))
    if confidential:
        cp = sec.header.add_paragraph(); rtl_paragraph(cp, WD_ALIGN_PARAGRAPH.LEFT)
        add_inline(cp, "חסוי — נכתב לצורך מתן ייעוץ מקצועי", 8.5, bold=True, color=RGBColor(0xA0, 0x1C, 0x1C))
    # footer
    fp = sec.footer.paragraphs[0]; rtl_paragraph(fp, WD_ALIGN_PARAGRAPH.CENTER)
    rtl_run(fp.add_run("עמוד "), 9); page_number_field(fp)

    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1; continue
        # code block → monospace-ish plain block (templates)
        if line.strip().startswith("```"):
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                p = doc.add_paragraph(); rtl_paragraph(p); add_inline(p, lines[i], 10.5)
                p.paragraph_format.space_after = Pt(0)
                i += 1
            i += 1; continue
        # table
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?\s*:?-{2,}", lines[i + 1]):
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                if not re.match(r"^\s*\|?\s*:?-{2,}", lines[i]):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ncol = max(len(r) for r in rows)
            tbl = doc.add_table(rows=len(rows), cols=ncol); tbl.style = "Table Grid"; table_rtl(tbl)
            for ri, r in enumerate(rows):
                for ci in range(ncol):
                    cell = tbl.cell(ri, ci); cell.text = ""
                    p = cell.paragraphs[0]; rtl_paragraph(p)
                    add_inline(p, r[ci] if ci < len(r) else "", 10, bold=(ri == 0))
                    if ri == 0:
                        shade(cell)
            doc.add_paragraph()
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            level = len(m.group(1))
            p = doc.add_paragraph(); rtl_paragraph(p)
            size = {1: 17, 2: 14, 3: 12.5}.get(level, 11.5)
            add_inline(p, m.group(2), size, bold=True, color=ACCENT if level <= 2 else None)
            p.paragraph_format.space_before = Pt(12 if level <= 2 else 8)
            p.paragraph_format.keep_with_next = True
            if level == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1; continue
        if re.match(r"^\s*(---|\*\*\*|___)\s*$", line):
            p = doc.add_paragraph(); rtl_paragraph(p); add_inline(p, "─" * 40, 8, color=RGBColor(0xAA, 0xAA, 0xAA))
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            i += 1; continue
        if line.startswith(">"):
            p = doc.add_paragraph(); rtl_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.paragraph_format.right_indent = Cm(0.8)
            add_inline(p, line.lstrip("> "), 10, color=RGBColor(0x44, 0x44, 0x44))
            i += 1; continue
        m = re.match(r"^(\s*)([-*•]|\d+[.)]|[א-ת][.)])\s+(.*)", line)
        if m:
            indent = len(m.group(1)) // 2
            p = doc.add_paragraph(); rtl_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY)
            p.paragraph_format.right_indent = Cm(0.6 + 0.6 * indent)
            p.paragraph_format.first_line_indent = Cm(-0.5)
            p.paragraph_format.space_after = Pt(3)
            marker = "•" if m.group(2) in "-*•" else m.group(2)
            rtl_run(p.add_run(f"{marker} "), 11)
            add_inline(p, m.group(3))
            i += 1; continue
        # checkbox list
        line = line.replace("- [ ]", "☐").replace("- [x]", "☑")
        p = doc.add_paragraph(); rtl_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY)
        p.paragraph_format.space_after = Pt(6); p.paragraph_format.line_spacing = 1.15
        add_inline(p, line.strip())
        i += 1
    doc.save(out)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True); ap.add_argument("--output", required=True)
    ap.add_argument("--firm"); ap.add_argument("--firm-details"); ap.add_argument("--logo")
    ap.add_argument("--confidential", action="store_true"); ap.add_argument("--pdf", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.output)
    build(Path(a.input).read_text(encoding="utf-8"), out, a.firm, a.firm_details, a.logo, a.confidential)
    print(f"נוצר: {out}")
    if a.pdf:
        exe = shutil.which("soffice") or shutil.which("libreoffice")
        if not exe:
            print("LibreOffice לא מותקן — דילוג על PDF"); return
        subprocess.run([exe, "--headless", "--convert-to", "pdf", "--outdir", str(out.parent), str(out)],
                       check=False, capture_output=True)
        print(f"נוצר: {out.with_suffix('.pdf')}")


if __name__ == "__main__":
    main(sys.argv[1:])
