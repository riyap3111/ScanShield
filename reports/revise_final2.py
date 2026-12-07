"""Second revision pass on the final report: reviewer round two.

Round one moved the recommendation to the tightened operating point but left several
places still describing the looser one, so the document recommended one detector and
reported another. This pass makes every claim name the point it belongs to, numbers every
table, and closes the smaller review items.

Usage:  python reports/revise_final2.py [path.docx]
"""
import json
import re
import sys
from pathlib import Path

import docx
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
MET = ROOT / "outputs" / "metrics"
CAPTION_PT, TABLE_PT = 10, 10
CHANGES = []

LOOSE = "Ensemble, as shipped by step 18"
TIGHT = "Ensemble, tightened (recommended)"

# Captions for the tables that had none, keyed by the text of their first header cell.
# Numbers are assigned in document order at the end, so this list only supplies wording.
# Keyed on the first two header cells: "Item" alone collides between the executive
# summary and the reproducibility guide.
CAPTIONS = {
    ("Item", "Final value or finding"):
        "Executive evidence summary: the five things a reader needs before anything else.",
    ("Item", "Location / instruction"):
        "Where every artifact lives and how to regenerate it.",
    ("Dataset", None): "The capture files used, what each is for, and the limitation each carries.",
    ("Approach", None): "The four model families, how each was tuned, and why it is in the comparison.",
    ("Model", None): "Model comparison on the locked test split, scored once. The two ensemble rows "
             "are the same two members at different invariant thresholds.",
    ("Error pattern", None): "The two error patterns that remain, their causes and the response each needs.",
    ("Evaluation setting", None): "The two evaluation settings and what each one can and cannot show.",
    ("Scenario", None): "Adversarial threat model: what the attacker can do, what it costs us, and "
                "what is left over.",
    ("Area", None): "Responsible-AI review: what was checked, what was found and what we recommend.",
    ("Monitored signal", None): "The monitoring plan, with every baseline measured on the recommended "
                        "ensemble rather than the single model.",
    ("Field", None): "Model card summary; the full card is MODEL_CARD.md in the repository.",
    ("Team member", None): "Team contribution statement.",
    ("Tool", None): "AI-use disclosure.",
}


def find_para(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise LookupError(prefix)


def rewrite(p, text):
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    if not p.runs:
        p.add_run("")
    p.runs[0].text = text
    return p


def set_cell(cell, text, bold=False):
    cell.text = ""
    para = cell.paragraphs[0]
    run = para.add_run(str(text))
    run.font.size = Pt(TABLE_PT)
    run.bold = bold
    para.paragraph_format.line_spacing = 1.0
    para.paragraph_format.space_after = Pt(0)


def sub(holder, old, new, label=None):
    text = holder.text
    if old not in text:
        return False
    if hasattr(holder, "runs"):
        rewrite(holder, text.replace(old, new))
    else:
        set_cell(holder, text.replace(old, new))
    if label:
        CHANGES.append(label)
    return True


def insert_caption_before(table, doc, text):
    el = OxmlElement("w:p")
    table._tbl.addprevious(el)
    p = Paragraph(el, table._parent)
    run = p.add_run(text)
    run.font.size = Pt(CAPTION_PT)
    run.italic = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.line_spacing = 1.0
    pf.space_after = Pt(1)
    pf.space_before = Pt(2)
    return p


def add_row_after(table, after_idx, values):
    row = table.add_row()
    for cell, val in zip(row.cells, values):
        set_cell(cell, val)
    table.rows[after_idx]._tr.addnext(row._tr)
    return row


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        ROOT / "reports" / "Deliverable4_Final" /
        "NetSentries_Deliverable4_Final_Project_Report.docx")
    doc = docx.Document(path)
    tables = list(doc.tables)

    met = pd.read_csv(TAB / "ensemble_test_metrics.csv").set_index("model")
    t = met.loc[TIGHT]
    lo = met.loc[LOOSE]
    xgb = met.loc["XGBoost"]
    mon = json.load(open(MET / "ensemble_monitoring.json"))
    curve = pd.read_csv(TAB / "ensemble_operating_curve.csv")
    q = curve["invariant_threshold_quantile"].round(4)
    dflt, tight = curve[q == 0.9975].iloc[0], curve[q == 0.9990].iloc[0]
    av = pd.read_csv(TAB / "ensemble_alert_volume.csv")
    busiest = int(av.tightened_alerts_all_traffic.max())

    # ---- 1. one recommended detector, reported as such -------------------------------
    res = tables[6]
    for row in res.rows[1:]:
        if row.cells[0].text.startswith("Ensemble"):
            set_cell(row.cells[0], "Ensemble, as shipped (invariant threshold 0.6252)")
            set_cell(row.cells[5],
                     f"FPR {lo.fpr*100:.4f}%. Not recommended: breaches the 5% ceiling on "
                     f"one unseen day. {int(lo.FP)} false alarms, {int(lo.FN)} missed scan.")
            last = row
    add_row_after(res, len(res.rows) - 1, [
        "Ensemble, tightened (recommended) (invariant threshold 0.9981)",
        f"{t.precision:.5f}", f"{t.recall:.5f}", f"{t.f1:.5f}", "n/a (OR of two decisions)",
        f"FPR {t.fpr*100:.4f}%. Recommended for deployment: {int(t.FP)} false alarms, "
        f"{int(t.FN)} missed scans, and every unseen day inside the ceiling."])
    CHANGES.append(
        f"Section 5: the ensemble row relabelled as the untightened point and a recommended "
        f"tightened row added - precision {t.precision:.5f}, recall {t.recall:.5f}, F1 "
        f"{t.f1:.5f}, FPR {t.fpr*100:.4f}%, {int(t.FP)} false alarms, {int(t.FN)} misses")

    sub(find_para(doc, "How much of that is signal."),
        f"the ensemble's recall is {lo.recall:.5f} [{lo.recall_ci_low:.5f}, "
        f"{lo.recall_ci_high:.5f}] at {lo.fpr*100:.4f}% [{lo.fpr_ci_low*100:.4f}%, "
        f"{lo.fpr_ci_high*100:.4f}%]",
        f"the recommended ensemble's recall is {t.recall:.5f} [{t.recall_ci_low:.5f}, "
        f"{t.recall_ci_high:.5f}] at {t.fpr*100:.4f}% [{t.fpr_ci_low*100:.4f}%, "
        f"{t.fpr_ci_high*100:.4f}%], against {lo.recall:.5f} at {lo.fpr*100:.4f}% "
        f"untightened",
        "Section 5: the bootstrap intervals now lead with the recommended operating point")

    sub(find_para(doc, "Figure 5."),
        f"(b) the recommended ensemble. Takeaway: the ensemble turns {int(xgb.FN)} missed "
        f"scans into {int(lo.FN)}, and pays {int(lo.FP)} false alarms where the single model "
        f"raised {int(xgb.FP)}.",
        f"(b) the ensemble at the recommended tightened point. Takeaway: it turns "
        f"{int(xgb.FN)} missed scans into {int(t.FN)}, and pays {int(t.FP)} false alarms "
        f"where the single model raised {int(xgb.FP)}.",
        "Figure 5 regenerated at the recommended operating point, caption follows")

    for row in tables[8].rows[1:]:
        sub(row.cells[0], "Ensemble (hardened OR invariant)",
            "Ensemble (both members; threshold does not change cost)")
    CHANGES.append("Section 5: the cost table's ensemble row labelled, since inference cost "
                   "is the same at either threshold")

    # ---- 2. the stale worst-case-recall claims ---------------------------------------
    sub(doc.paragraphs[4],
        "running both lifts worst-case recall from 0% to 100.0%, at more false alarms.",
        f"running both lifts worst-case recall from 0% to "
        f"{tight.ensemble_worst_attack_recall*100:.1f}% at the operating point we recommend "
        f"({dflt.ensemble_worst_attack_recall*100:.2f}% at a looser one that costs more "
        f"false alarms than the 5% ceiling allows).",
        f"Abstract: worst-case recall corrected from 100.0% to "
        f"{tight.ensemble_worst_attack_recall*100:.1f}% at the recommended point")

    sub(find_para(doc, "Figure 9."),
        "so their union never falls below 0.9996.",
        f"so their union never falls below {dflt.ensemble_worst_attack_recall:.4f}, or "
        f"{tight.ensemble_worst_attack_recall:.4f} at the recommended tightened point.",
        "Figure 9 caption: worst-case recall given at both points")

    sub(find_para(doc, "What happened."),
        "so alerting when either fires covers both: worst-case recall rises from 0.0000 and "
        "0.0526 to 0.9996, mean recall from 0.2573 to 0.9998.",
        f"so alerting when either fires covers both: worst-case recall rises from 0.0000 and "
        f"0.0526 to {dflt.ensemble_worst_attack_recall:.4f}, mean recall from 0.2573 to "
        f"{dflt.ensemble_mean_attack_recall:.4f}. Tightening the invariant member to the "
        f"point Section 10 recommends gives up some of that - "
        f"{tight.ensemble_worst_attack_recall:.4f} worst case, "
        f"{tight.ensemble_mean_attack_recall:.4f} mean - and the next paragraph says why "
        f"that is not optional.",
        "Section 8: the 'What happened' result now names both operating points")

    for row in tables[11].rows[1:]:
        if row.cells[0].text.startswith("Harm from false alerts"):
            set_cell(row.cells[2],
                     f"Held-out false-alarm rate {t.fpr*100:.4f}% for the recommended "
                     f"ensemble ({mon['tightened_benign_fpr']*100:.4f}% on unseen days); "
                     f"0.0000% for the single model")
            CHANGES.append(f"Section 9: the governance table's false-alarm rate changed from "
                           f"the single model's 0.0000% to the recommended ensemble's "
                           f"{t.fpr*100:.4f}%")

    sub(find_para(doc, "The question was whether flow records alone"),
        "99.9% of scans caught with 0 false alarms on a test set scored once",
        f"99.9% of scans caught with 0 false alarms on a test set scored once by the single "
        f"model, {t.recall*100:.2f}% at {int(t.FP)} false alarms by the ensemble we actually "
        f"recommend",
        "Section 12: the conclusion no longer quotes the single model's 0 false alarms as "
        "the headline for what we recommend deploying")

    # ---- 3. the alert queue, and the same-lab caveat ---------------------------------
    s10 = find_para(doc, "These thresholds are measured, not guessed")
    rewrite(s10, s10.text.rstrip() +
            f" A busiest day of {busiest:,} alerts is only workable because the queue is not "
            f"{busiest:,} items: alerts are grouped by source before an analyst sees them, "
            f"and on that day they come from a handful of scanning hosts, so the tiering of "
            f"Section 10 turns the volume into a small number of per-source cases. Only the "
            f"high tier is reviewed flow by flow; the rest is read as a per-source summary, "
            f"and an allowlisted scanner collapses to nothing.")
    CHANGES.append(f"Section 10: added how grouping and tiering keep a {busiest:,}-alert day "
                   f"reviewable by a person")

    s6 = find_para(doc, "Why these days count as a larger, unfamiliar dataset")
    rewrite(s6, s6.text.rstrip() +
            " The honest limit of this test is that all seven days come from the same lab "
            "network in the same week, so it measures transfer across days and traffic "
            "mixes, not across organisations.")
    CHANGES.append("Section 6: added the caveat that all seven days are one lab, one week")

    # ---- 4. the smaller items --------------------------------------------------------
    for p in doc.paragraphs:
        sub(p, "Appendix A. Tuned Settings and Feature Sets", "Appendix A. Feature Sets")
    for tb in doc.tables:
        for r in tb.rows:
            for c in r.cells:
                sub(c, "Tuned settings in outputs/tables/model_tuning.csv and Appendix A.",
                    "Tuned settings in outputs/tables/model_tuning.csv; the three feature "
                    "sets are in Appendix A.")
    CHANGES.append("Appendix A retitled 'Feature Sets', and the pointer for tuned settings "
                   "now goes to outputs/tables/model_tuning.csv")

    sub(find_para(doc, "The threat and the setting."),
        "(NetFlow, IPFIX, CICFlowMeter)",
        "(NetFlow, IPFIX, CICFlowMeter; Lashkari et al., 2017)",
        "Section 1: Lashkari et al. (2017) cited at the first mention of CICFlowMeter")

    sub(find_para(doc, "Source, cleaning and splits."),
        "distributed by the Canadian Institute for Cybersecurity (n.d.)",
        "distributed by the Canadian Institute for Cybersecurity (n.d.) and mirrored on "
        "Kaggle (sateeshkumar6289, n.d.)",
        "Section 2: the Kaggle mirror cited in text")

    for row in tables[13].rows[1:]:
        if row.cells[0].text.startswith("Repository URL"):
            set_cell(row.cells[1],
                     "https://github.com/riyap3111/ScanShield (NetSentries, 2026)")
            CHANGES.append("Reproducibility table: the repository reference cited in text")

    # ---- 5. number every table -------------------------------------------------------
    for tb in doc.tables:
        cells = [c.text.strip() for c in tb.rows[0].cells]
        head = next((k for k in CAPTIONS
                     if k[0] == cells[0] and (k[1] is None or k[1] in cells)), None)
        if head:
            prev = tb._tbl.getprevious()
            text = prev is not None and "".join(prev.itertext()).strip() or ""
            if not re.match(r"^Table [A-Z]?\d*\.?", text):
                insert_caption_before(tb, doc, "Table 0. " + CAPTIONS[head])
    n = 0
    for p in doc.paragraphs:
        txt = p.text.strip()
        if re.match(r"^Table \d+\.", txt):
            n += 1
            rewrite(p, re.sub(r"^Table \d+\.", f"Table {n}.", txt))
    CHANGES.append(f"Tables numbered 1-{n} in document order, plus Table A1 in Appendix A")

    doc.save(path)
    print(f"revised {path.name}\n")
    for c in CHANGES:
        print(f"  - {c}")


if __name__ == "__main__":
    main()
