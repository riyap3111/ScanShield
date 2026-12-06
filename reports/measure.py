"""Estimate the page count of a built report, calibrated against Word's own pagination.

The geometric estimate below under-counts, because it cannot see Word's real font metrics,
table row padding, or the page breaks forced when a figure will not fit in the remaining
space. Measuring one build in Word (34 pages against an estimate of 27.2) gives the
correction factor applied here. Treat the output as +/- one page.

Usage:  python reports/measure.py [path.docx]
"""
import math
import sys
from pathlib import Path

import docx
from docx.oxml.ns import qn

CALIBRATION = 34.0 / 27.2          # measured in Word on the 2026-12-03 build


def estimate(path):
    d = docx.Document(path)
    sec = d.sections[0]
    tw = (sec.page_width - sec.left_margin - sec.right_margin) / 914400
    page = ((sec.page_height - sec.top_margin - sec.bottom_margin) / 914400) * 72

    def para_pts(p):
        size = 11
        for r in p.runs:
            if r.font.size:
                size = r.font.size.pt
                break
        else:
            # No sized run: an empty paragraph's height is its paragraph mark's size.
            sz = p._p.find(qn("w:pPr") + "/" + qn("w:rPr") + "/" + qn("w:sz"))
            if sz is not None:
                size = int(sz.get(qn("w:val"))) / 2
        if p.style.name.startswith("Heading"):
            size = 14
        cpl = max(10, int(tw * 72 / (size * 0.47)))
        lines = max(1, math.ceil(len(p.text) / cpl)) if p.text.strip() else 1
        after = p.paragraph_format.space_after.pt if p.paragraph_format.space_after else 4
        pf, sf = p.paragraph_format, p.style.paragraph_format
        before = (pf.space_before or sf.space_before)
        before = before.pt if before else 0
        spacing = p.paragraph_format.line_spacing or 1.18
        return lines * size * spacing + after + before

    def table_pts(tb):
        total = 0
        for row in tb.rows:
            h = 0
            for cell in row.cells:
                size = 10
                for para in cell.paragraphs:
                    for r in para.runs:
                        if r.font.size:
                            size = r.font.size.pt
                            break
                    break
                w = (cell.width / 914400 if cell.width else tw / len(row.cells)) - 0.16
                cpl = max(6, int(w * 72 / (size * 0.47)))
                h = max(h, math.ceil(max(1, len(cell.text)) / cpl) * size * 1.15 + 4)
            total += h
        return total

    # Real rendered height of each image, so changing a figure's width is reflected.
    heights = {}
    for sh in d.inline_shapes:
        # wp:inline -> w:drawing -> w:r -> w:p
        anc = sh._inline.getparent().getparent().getparent()
        heights[anc] = sh.height.pt

    paras = {p._p: p for p in d.paragraphs}
    tbls = {t._tbl: t for t in d.tables}
    pts, marks = 0, {}
    for el in d.element.body.iterchildren():
        if el.tag == qn("w:p"):
            p = paras.get(el)
            if p is None:
                continue
            if p.text.strip():
                marks.setdefault(p.text.strip()[:40], pts / page * CALIBRATION + 1)
            pts += para_pts(p)
            if p._p.findall(".//" + qn("w:drawing")):
                pts += heights.get(p._p, 145)
        elif el.tag == qn("w:tbl"):
            pts += table_pts(tbls[el])
    return marks, pts / page * CALIBRATION


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(
        Path("reports").glob("Deliverable4_Final/*.docx"))[0]
    marks, total = estimate(path)

    def at(prefix):
        return next((v for m, v in marks.items() if m.startswith(prefix)), None)

    body_end = at("Reproducibility") or total
    appa = at("Appendix A.") or body_end
    print(f"  body (Abstract + Sections 1-12) : {body_end - 1:5.1f} pages")
    print(f"  back matter                     : {appa - body_end:5.1f}")
    print(f"  appendices                      : {total - appa + 1:5.1f}")
    print(f"  TOTAL                           : {total:5.1f} pages   [target 15-16]")
    for k in ["1. Problem", "2. Data", "3. Explor", "4. Model", "5. Model Eval", "6. Deep",
              "7. Interpret", "8. Advers", "9. Respons", "10. Monitor", "11. Limit",
              "12. Conclu"]:
        v = at(k)
        if v:
            print(f"     {k:14s} starts p{v:.1f}")


if __name__ == "__main__":
    main()
