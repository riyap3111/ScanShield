"""Re-typeset the hand-edited final report for readability, without touching its content.

The build script is not used here on purpose: the document has been edited by hand - sections
removed, tables dropped - and regenerating it would undo that. This only changes presentation:
type sizes, spacing, margins, figure width, heading styles, and any cross-reference left
pointing at something the edit removed.

Usage:  python reports/restyle_final.py [path.docx]
"""
import re
import sys
from pathlib import Path

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / "reports" / "Deliverable4_Final" / \
    "NetSentries_Deliverable4_Final_Project_Report.docx"

BODY_PT, TABLE_PT, CAPTION_PT, HEADING_PT = 11, 10, 10, 14
FIGURE_IN = 6.0
INK = RGBColor(0x11, 0x18, 0x27)
MUTED = RGBColor(0x66, 0x70, 0x85)

# Headings that lost their style during hand-editing and read as body text.
LOST_HEADINGS = {"Model Card Summary", "Appendix D. What We Promised Against What We Delivered"}
# A reference left dangling when an appendix was removed by hand.
DANGLING = {"(Appendix C, Table C2)": "(the operating curve is committed as "
                                      "outputs/tables/ensemble_operating_curve.csv)"}


def set_runs(para, size, *, italic=None, bold=None, color=INK):
    for run in para.runs:
        run.font.size = Pt(size)
        if italic is not None:
            run.italic = italic
        if bold is not None:
            run.bold = bold
        if color is not None:
            run.font.color.rgb = color


def is_caption(text):
    return bool(re.match(r"^(Figure|Table)\s+[A-Z]?\d+\.", text.strip())) or \
        text.strip().startswith("Every commitment made in the proposal")


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    doc = docx.Document(path)

    # ---- page geometry: back to conventional margins, which also shortens the line ------
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Inches(1.0)
        sec.top_margin = sec.bottom_margin = Inches(0.9)

    headings = captions = body = fixed = 0
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        if text in LOST_HEADINGS:
            para.style = doc.styles["Heading 1"]

        style = para.style.name
        if style.startswith("Heading"):
            set_runs(para, HEADING_PT, bold=True, color=None)
            para.paragraph_format.space_before = Pt(12)
            para.paragraph_format.space_after = Pt(5)
            headings += 1
            continue

        if para.runs and para.runs[0].font.size and para.runs[0].font.size.pt >= 16:
            continue                                   # the title block, left alone

        for bad, good in DANGLING.items():
            if bad in text:
                for run in para.runs:
                    if bad in run.text:
                        run.text = run.text.replace(bad, good)
                        fixed += 1

        if is_caption(text):
            set_runs(para, CAPTION_PT, italic=True, color=MUTED)
            if text.startswith("Figure"):
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_after = Pt(10)
            para.paragraph_format.line_spacing = 1.0
            captions += 1
            continue

        set_runs(para, BODY_PT)
        para.paragraph_format.line_spacing = 1.18
        para.paragraph_format.space_after = Pt(7)
        body += 1

    # ---- tables -------------------------------------------------------------------------
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                for para in cell.paragraphs:
                    set_runs(para, TABLE_PT)
                    para.paragraph_format.line_spacing = 1.0
                    para.paragraph_format.space_before = Pt(2)
                    para.paragraph_format.space_after = Pt(2)

    # ---- figures: large enough to actually read ------------------------------------------
    for shape in doc.inline_shapes:
        ratio = shape.height / shape.width
        shape.width = Inches(FIGURE_IN)
        shape.height = Inches(FIGURE_IN * ratio)

    doc.save(path)
    print(f"restyled {path.name}")
    print(f"  body paragraphs {body} at {BODY_PT}pt, captions {captions} at {CAPTION_PT}pt, "
          f"headings {headings} at {HEADING_PT}pt")
    print(f"  tables {len(doc.tables)} at {TABLE_PT}pt, figures {len(doc.inline_shapes)} "
          f"at {FIGURE_IN}in wide, margins 1.0in")
    print(f"  dangling cross-references repaired: {fixed}")


if __name__ == "__main__":
    main()
