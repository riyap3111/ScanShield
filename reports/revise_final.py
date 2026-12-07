"""Apply the reviewer's revisions to the final report, in place.

Works on the hand-edited .docx rather than regenerating it, so earlier manual edits
survive. Every number inserted here is read from outputs/, mostly from the tables written
by src/19_report_additions.py and src/20_ensemble_monitoring.py.

Anchors are located by the opening words of a paragraph rather than by index, so the
script stays correct as paragraphs are added above them. Figure captions are written
"Figure 0." and renumbered from scratch at the end, because three new figures land in the
middle of the existing sequence.

Usage:  python reports/revise_final.py [path.docx]
"""
import json
import re
import sys
from pathlib import Path

import docx
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
TAB = ROOT / "outputs" / "tables"
MET = ROOT / "outputs" / "metrics"
FIG = ROOT / "outputs" / "figures"

BODY_PT, TABLE_PT, CAPTION_PT = 11, 10, 10
LINE_SPACING, SPACE_AFTER_PT = 1.08, 2
TIGHT_SPACING = 1.0   # the body ran at 1.08; single spacing at 11pt is still ordinary
MARGIN_IN = 0.8       # was 0.9 all round
DIAGRAM_IN = 6.3          # the text column: wide, short diagrams render 1:1 and cost
PLOT_IN = 4.5             # little height
CHANGES = []


# --------------------------------------------------------------------------- helpers
def find_para(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    raise LookupError(f"no paragraph starting {prefix!r}")


def style_body(p, size=BODY_PT, italic=None, align=None):
    pf = p.paragraph_format
    pf.line_spacing = LINE_SPACING
    pf.space_after = Pt(SPACE_AFTER_PT)
    pf.space_before = Pt(0)
    if align is not None:
        p.alignment = align
    for r in p.runs:
        r.font.size = Pt(size)
        if italic is not None:
            r.italic = italic
    return p


def insert_para_after(anchor, text, size=BODY_PT, italic=None, align=None):
    el = OxmlElement("w:p")
    anchor._p.addnext(el)
    p = Paragraph(el, anchor._parent)
    p.add_run(text)
    return style_body(p, size, italic, align)


def insert_figure_after(anchor, image, caption, width_in):
    holder = insert_para_after(anchor, "")
    holder.alignment = WD_ALIGN_PARAGRAPH.CENTER
    holder.paragraph_format.line_spacing = 1.0
    holder.runs[0].add_picture(str(image), width=Inches(width_in))
    return insert_para_after(holder, caption, CAPTION_PT, italic=True,
                             align=WD_ALIGN_PARAGRAPH.CENTER)


def set_cell(cell, text, bold=False):
    cell.text = ""
    para = cell.paragraphs[0]
    run = para.add_run(str(text))
    run.font.size = Pt(TABLE_PT)
    run.bold = bold
    para.paragraph_format.line_spacing = 1.0
    para.paragraph_format.space_after = Pt(0)


def insert_table_after(anchor, rows, widths=None):
    # _Body.add_table wants an explicit width; the table is positioned below, not appended
    table = anchor._parent.add_table(len(rows), len(rows[0]), Inches(6.3))
    table.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            set_cell(table.rows[i].cells[j], val, bold=(i == 0))
    if widths:
        table.autofit = False
        for j, w in enumerate(widths):
            for r in table.rows:
                r.cells[j].width = Inches(w)
    anchor._p.addnext(table._tbl)
    return table


def add_row(table, values, bold=False):
    row = table.add_row()
    for cell, val in zip(row.cells, values):
        set_cell(cell, val, bold)
    return row


def rewrite(p, text):
    """Replace a paragraph's whole text, keeping its first run's formatting."""
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    if not p.runs:
        p.add_run("")
    p.runs[0].text = text
    return p


def sub(holder, old, new, label=None):
    """Substring replacement in a paragraph or a cell, across runs that split it."""
    text = holder.text
    if old not in text:
        return False
    if hasattr(holder, "runs"):
        rewrite(holder, text.replace(old, new))
    else:                                    # a table cell
        set_cell(holder, text.replace(old, new))
    if label:
        CHANGES.append(label)
    return True


# --------------------------------------------------------------------------- data
def load():
    d = {}
    d["ens"] = pd.read_csv(TAB / "ensemble_test_metrics.csv").set_index("model")
    d["speed"] = pd.read_csv(TAB / "speed_complexity.csv").set_index("model")
    d["sig"] = pd.read_csv(TAB / "miss_significance.csv")
    d["clean"] = pd.read_csv(TAB / "cleaning_log.csv")
    d["recon"] = pd.read_csv(TAB / "cleaning_reconciliation.csv").set_index("quantity")["rows"]
    d["av"] = pd.read_csv(TAB / "ensemble_alert_volume.csv")
    d["plan"] = pd.read_csv(TAB / "monitoring_plan_ensemble.csv")
    d["limits"] = pd.read_csv(TAB / "compute_limits.csv").set_index("quantity")["value"]
    d["mon"] = json.load(open(MET / "ensemble_monitoring.json"))
    curve = pd.read_csv(TAB / "ensemble_operating_curve.csv")
    q = curve["invariant_threshold_quantile"].round(4)
    d["default_pt"] = curve[q == 0.9975].iloc[0]      # the threshold step 18 shipped
    d["tight_pt"] = curve[q == 0.9990].iloc[0]        # the one the 5% ceiling forces
    return d


# the 28 engineered features, grouped so the table costs ten rows instead of twenty-nine
ENG_GROUPS = [
    ("Flow volume (6)",
     "total_packets, total_bytes, bytes_per_fwd_packet, bytes_per_bwd_packet, "
     "fwd_bwd_packet_ratio, download_ratio",
     "Size and direction balance, one number each instead of a dozen raw counters"),
    ("Emptiness and reply (4)",
     "no_response, is_empty_payload, single_fwd_packet, is_short_flow",
     "A probe is small, empty and often unanswered; these say so directly"),
    ("TCP flags (4)", "flag_total, flags_per_packet, syn_only, rst_present",
     "A SYN scan is flag-dense per packet; a closed port answers with RST"),
    ("Timing (3)", "duration_per_packet, iat_burstiness, active_idle_ratio",
     "Pacing, the first thing an evading scanner changes"),
    ("Packet-length shape (3)", "pkt_len_cv, fwd_pkt_len_range, bwd_pkt_len_range",
     "Probes are uniform in size; real sessions are not"),
    ("Destination port (3)", "port_class, is_well_known_port, is_common_service_port",
     "Which service class is touched, without memorising a port number"),
    ("Header economy (2)", "header_bytes_per_fwd_packet, header_to_payload_ratio",
     "A probe is almost all header; a real request is not"),
    ("TCP window (2)", "win_ratio, fwd_win_is_1024",
     "Nmap's default initial window is 1024, a tool fingerprint"),
    ("Rate (1)", "pkts_per_sec_ratio",
     "Forward-to-backward packet rate: a one-sided conversation"),
]

CLEAN_RULES = {
    1: "Strip whitespace from column names",
    2: "Replace inf with NaN, drop rows with any NaN",
    3: "Drop negative Flow Duration or Flow IAT Min",
    4: "Flag Init_Win_bytes_* == -1, keep the values",
    5: "Flag 18 redundant columns, keep all of them",
    6: "Remove exact duplicate rows, before splitting",
    7: "Drop feature vectors carrying both labels",
    8: "Encode the target is_scan",
}


# --------------------------------------------------------------------------- sections
def exec_summary(doc, d):
    ratio = d["mon"]["tightened_benign_fpr"] / d["mon"]["deployed_benign_fpr"]
    for row in d["tables"][1].rows:
        if row.cells[0].text.startswith("Primary dataset"):
            set_cell(row.cells[1],
                     "CICIDS2017 Friday-afternoon PortScan capture: 286,467 raw flows, "
                     "213,602 cleaned. 78 original columns + 28 engineered features + 2 "
                     "sentinel flags for the -1 TCP-window marker = 108 inputs. Target "
                     "BENIGN vs PortScan (42.5% positive).")
            CHANGES.append("Executive summary: feature count broken out as 78 + 28 + 2 = 108")
        if row.cells[0].text.startswith("Most important limitation"):
            set_cell(row.cells[1],
                     f"A sufficiently patient attacker. The ensemble closes the evasion "
                     f"attacks (worst-case recall "
                     f"{d['tight_pt'].ensemble_worst_attack_recall:.4f} at the operating "
                     f"point the 5% ceiling forces, "
                     f"{d['default_pt'].ensemble_worst_attack_recall:.4f} untightened), but "
                     f"a scan paced beyond one probe per 91 s escapes every stage inside a "
                     f"24-hour window, and costs about {ratio:.0f} times more false alarms.")
            CHANGES.append(f"Executive summary: ensemble false-alarm cost corrected from 37x "
                           f"to {ratio:.0f}x and worst-case recall given at both operating "
                           f"points")


def section1(doc, d):
    s1 = find_para(doc, "The threat and the setting.")
    rq = insert_para_after(
        s1,
        "Research questions. RQ1: can flow metadata alone separate port-scan "
        "reconnaissance from benign traffic at a recall of at least 0.90 while holding "
        "false alarms at or below 5%? RQ2: does that performance survive on capture days "
        "the model never saw, with a different traffic mix and unseen attack types? RQ3: "
        "does it survive an adversary who shapes the probes they send, and if not, what "
        "design does? Sections 5, 6 and 8 answer them in turn.")
    insert_figure_after(
        rq, FIG / "fig21_pipeline.png",
        "Figure 0. ScanShield end to end. Flow records are cleaned, turned into 108 "
        "features and scored by two models that read deliberately different evidence; an "
        "alert is raised if either fires, and per-source aggregation runs alongside over "
        "hours. Takeaway: every stage is metadata-only and the last decision is a person's.",
        DIAGRAM_IN)
    CHANGES.append("Section 1: added three research questions and a pipeline diagram")


def section2(doc, d):
    recon = d["recon"]
    r2 = int(recon["Rows dropped for inf/NaN rates (step 2)"])
    r3 = int(recon["Rows dropped for negative duration or IAT (step 3)"])
    tot = int(recon["Total rows removed"])
    dup = int(recon["Exact duplicate rows in the raw file"])
    gap = int(recon["Gap between rows removed and raw duplicates"])
    both = int(recon["Of those, rows that were also duplicates"])
    left = int(recon["Duplicates still left to remove at step 6"])

    s2 = find_para(doc, "Source, cleaning and splits.")
    note = insert_para_after(
        s2,
        f"Unit of analysis and data quality. One row is one bidirectional flow as "
        f"CICFlowMeter aggregates it, so every count in this report is a flow, not a packet "
        f"and not a connection attempt. Infinite and undefined rates come from zero-duration "
        f"flows and are dropped with the row ({r2}); impossible negative durations go the "
        f"same way ({r3}). Outliers are kept, because a scan is an outlier and winsorising "
        f"would erase the signal. The 42.5% / 57.5% imbalance is handled with balanced class "
        f"weights rather than resampling, which would have distorted the false-alarm rate we "
        f"were trying to measure. The -1 TCP-window marker is flagged rather than treated as "
        f"missing, which is where the two sentinel inputs in the 108 come from.")
    recon_p = insert_para_after(
        note,
        f"Why {tot:,} rows went and not {dup:,}. The raw file holds {dup:,} exact "
        f"duplicates, but {tot:,} rows were removed. The {gap} extra are the rows dropped "
        f"for undefined rates or negative times before de-duplication ran: {r2 + r3} such "
        f"rows, of which {both} were themselves duplicates and so already counted. That "
        f"leaves {left:,} duplicates for step 6, and the arithmetic closes exactly "
        f"(outputs/tables/cleaning_reconciliation.csv).")

    rows = [["Step", "Rule", "Rows removed", "Rows left"]]
    for _, r in d["clean"].iterrows():
        rows.append([int(r.step), CLEAN_RULES[int(r.step)],
                     f"{int(r.rows_removed):,}", f"{int(r.rows_after):,}"])
    rows.append(["", "Total removed", f"{tot:,}", "213,602"])
    cap = insert_para_after(
        recon_p,
        "Table 1. The eight cleaning steps and what each removed. Only steps 2, 3 and 6 "
        "drop rows; steps 4 and 5 add flags and keep every original column.",
        CAPTION_PT, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    insert_table_after(cap, rows, widths=[0.45, 3.35, 1.15, 1.15])
    CHANGES.append("Section 2: added the unit of analysis, a NaN/outlier/imbalance note, the "
                   f"{gap}-row reconciliation and an 8-step cleaning table")

    sub(s2, "a public lab capture with no real user traffic",
        "a public lab capture with no real user traffic, distributed by the Canadian "
        "Institute for Cybersecurity (n.d.)",
        "Section 2: added the in-text citation for the CIC dataset page")


def section3(doc, d):
    s3 = find_para(doc, "Three findings shaped everything after.")
    sub(s3, "giving 108 inputs",
        "giving 108 inputs (78 original + 28 engineered + 2 sentinel flags for the -1 "
        "TCP-window marker)")
    rows = [["Group", "Features", "What the group captures"]] + \
        [[g, f, w] for g, f, w in ENG_GROUPS]
    cap = insert_para_after(
        s3,
        "Table 2. All 28 engineered features, grouped by what they measure. Each is computed "
        "from a single row, so none can leak between training and test; per-feature "
        "definitions and class medians are in outputs/tables/engineered_features.csv.",
        CAPTION_PT, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    insert_table_after(cap, rows, widths=[1.15, 3.05, 1.9])
    CHANGES.append("Section 3: added a table covering all 28 engineered features and named "
                   "the 2 sentinel flags")


def section4(doc, d):
    sub(find_para(doc, "Four families were compared on identical data"),
        "two gradient boosting libraries",
        "two gradient boosting libraries, the second of them XGBoost (Chen & Guestrin, 2016)",
        "Section 4: added the in-text citation for Chen & Guestrin (2016)")


def section5(doc, d):
    ens, xgb = d["ens"].loc["Ensemble (hardened OR invariant)"], d["ens"].loc["XGBoost"]

    # the ensemble row, and column widths that stop "Recall" wrapping
    t = d["tables"][4]
    add_row(t, ["Ensemble (hardened OR invariant)",
                f"{ens.precision:.5f}", f"{ens.recall:.5f}", f"{ens.f1:.5f}",
                "n/a (OR of two decisions)",
                f"FPR {ens.fpr * 100:.4f}%. Recommended for deployment: "
                f"{int(ens.FP)} false alarms, {int(ens.FN)} missed scan."])
    t.autofit = False
    for r in t.rows:
        for cell, w in zip(r.cells, (1.26, 0.78, 0.78, 0.78, 1.04, 1.66)):
            cell.width = Inches(w)
    CHANGES.append(f"Section 5: added the ensemble row - precision {ens.precision:.5f}, "
                   f"recall {ens.recall:.5f}, F1 {ens.f1:.5f}, FPR {ens.fpr*100:.4f}%, "
                   f"{int(ens.FP)} false alarms and {int(ens.FN)} miss - and widened the "
                   f"numeric columns so Recall no longer wraps")

    # Figure 3 loses its cramped third panel; the matrices get a figure of their own
    cap3 = find_para(doc, "Figure 3.")
    holder = Paragraph(cap3._p.getprevious(), cap3._parent)
    for drawing in holder._p.findall(".//" + qn("w:drawing")):
        drawing.getparent().remove(drawing)
    holder.runs[0].add_picture(str(FIG / "fig10b_model_comparison.png"), width=Inches(PLOT_IN))
    rewrite(cap3,
            "Figure 0. (a) Misclassified flows per family and (b) precision-recall, zoomed "
            "into the corner where the curves separate, on the locked test split. Takeaway: "
            "every family clears both targets and they are separated by a handful of flows.")
    insert_figure_after(
        cap3, FIG / "fig23_confusion_pair.png",
        f"Figure 0. Confusion matrices on the locked test split: (a) the selected single "
        f"model, (b) the recommended ensemble. Takeaway: the ensemble turns {int(xgb.FN)} "
        f"missed scans into {int(ens.FN)}, and pays {int(ens.FP)} false alarms where the "
        f"single model raised {int(xgb.FP)}.", DIAGRAM_IN)
    CHANGES.append("Section 5: Figure 3 rebuilt without its cramped third panel; the "
                   "confusion matrices moved into a figure of their own")

    # bootstrap intervals and the McNemar result
    sig = d["sig"]
    n_sig = int(sig["distinguishable_at_0.05"].sum())
    p_min = float(sig["mcnemar_exact_p"].min())
    pair = sig.loc[sig["mcnemar_exact_p"].idxmin()]
    found = (f"one pair of six separated at the 5% level ({pair.model_a} against "
             f"{pair.model_b}, {int(pair.misses_a)} misses against "
             f"{int(pair.misses_b)}, p = {p_min:.3f}), which does not survive correction for "
             f"six comparisons (Holm-adjusted {min(1.0, p_min * 6):.2f})") if n_sig else \
            f"no pair separated at the 5% level (smallest p = {p_min:.3f})"
    insert_para_after(
        find_para(doc, "The answer does not depend on the algorithm"),
        f"How much of that is signal. A bootstrap over the test split (2,000 resamples, scan "
        f"and benign flows resampled separately, because recall is a proportion over one "
        f"stratum and the false-alarm rate over the other) puts the selected model's recall "
        f"at {xgb.recall:.5f}, 95% interval [{xgb.recall_ci_low:.5f}, "
        f"{xgb.recall_ci_high:.5f}], and its false-alarm rate at {xgb.fpr*100:.4f}% "
        f"[{xgb.fpr_ci_low*100:.4f}%, {xgb.fpr_ci_high*100:.4f}%]; the ensemble's recall is "
        f"{ens.recall:.5f} [{ens.recall_ci_low:.5f}, {ens.recall_ci_high:.5f}] at "
        f"{ens.fpr*100:.4f}% [{ens.fpr_ci_low*100:.4f}%, {ens.fpr_ci_high*100:.4f}%]. The "
        f"four single models' recall intervals overlap almost entirely, and exact McNemar "
        f"tests on the flows only one model misses find {found}. The 14, 19 and 22 missed "
        f"scans are therefore not evidence that one family detects better than another "
        f"(outputs/tables/bootstrap_ci.csv, miss_significance.csv).")
    CHANGES.append("Section 5: added bootstrap 95% intervals for recall and FPR and the "
                   "exact McNemar comparison of the missed scans")

    # speed and size, at the end of the section
    sp = d["speed"]
    rows = [["Model", "Train (s)", "Inference (s / 1,000 flows)", "Size (MB)"]]
    for name, r in sp.iterrows():
        rows.append([name, f"{r.train_seconds_149k_rows:.2f}",
                     f"{r.inference_seconds_per_1k_flows:.4f}", f"{r.model_size_mb:.3f}"])
    lr, e = sp.loc["Logistic regression"], sp.loc["Ensemble (hardened OR invariant)"]
    cap = insert_para_after(
        find_para(doc, "Figure 4."),
        "Table 3. What each model costs: training on the 149,521-row training split, "
        "inference per 1,000 flows and size on disk, measured on one laptop CPU with no GPU.",
        CAPTION_PT, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    disc = insert_para_after(
        cap,
        f"Cost is not a binding constraint here. The slowest model still scores a thousand "
        f"flows in {sp.inference_seconds_per_1k_flows.max():.4f} s, and the ensemble, which "
        f"runs two models, needs {e.inference_seconds_per_1k_flows:.4f} s - fast enough on "
        f"one core for a link producing millions of flows a day - while the largest model on "
        f"disk is {sp.model_size_mb.max():.1f} MB. What differs is training: "
        f"{sp.train_seconds_149k_rows.max():.0f} s at the slowest against "
        f"{lr.train_seconds_149k_rows:.2f} s for the linear baseline, which bears on how "
        f"often the model can be refreshed, not on whether it can run.")
    insert_table_after(cap, rows, widths=[2.25, 0.95, 1.95, 0.95])   # caption, table, prose
    CHANGES.append("Section 5: added the speed, inference and model-size table with a "
                   "trade-off note")
    return disc


def section6(doc, d):
    lim = d["limits"]
    insert_para_after(
        find_para(doc, "The model is trained on one afternoon"),
        f"Why these days count as a larger, unfamiliar dataset, and what scoring them cost. "
        f"The seven held-out days are {lim['Flows scored in one pass']} flows against the "
        f"32,041 of the test split - about seventy times larger - and they are not a "
        f"resample of the training distribution: they are different calendar days with a "
        f"different service mix, and they carry 13 attack types the model never saw, none of "
        f"them a port scan. Neither the rows nor the attack classes appear in training, which "
        f"is what makes the false-alarm rate measured on them a generalisation result rather "
        f"than a restatement of the test split. The whole pass took "
        f"{lim['Wall time, load + clean + engineer + score both members']} and peaked at "
        f"{lim['Peak resident memory']} of resident memory on one laptop "
        f"({lim['Throughput']}), with {lim['Limiting factor'].lower()}; nothing here needed a "
        f"GPU, and memory rather than time is what would force a chunked reader on a larger "
        f"capture. We did not score a second public corpus such as UNSW-NB15: its flows come "
        f"from a different exporter whose columns are not the same measurements under "
        f"different names, so a mapping onto these 108 features would be an approximation we "
        f"could not validate, and an unvalidated cross-corpus number is worse than none.")
    CHANGES.append("Section 6: justified the unseen days as a larger unfamiliar dataset, "
                   "added wall time, throughput and peak memory, and stated why UNSW-NB15 "
                   "was not attempted")


def section8(doc, d):
    mon, av = d["mon"], d["av"]
    tight, dflt = d["tight_pt"], d["default_pt"]
    worst = av.loc[av.ensemble_benign_fpr.idxmax()]
    rewrite(
        find_para(doc, "The price."),
        f"The price, and a ceiling breach the sampled estimate hid. Rescoring every flow of "
        f"all seven unseen days rather than a cached sample puts the ensemble's false-alarm "
        f"rate at {mon['ensemble_benign_fpr']*100:.4f}% of {mon['benign_flows']:,} benign "
        f"flows against {mon['deployed_benign_fpr']*100:.4f}% for the deployed model alone, "
        f"about {mon['ensemble_benign_fpr']/mon['deployed_benign_fpr']:.0f} times the alerts. "
        f"The day-by-day figures carry a finding the sample missed: on {worst.day} the "
        f"ensemble flags {worst.ensemble_benign_fpr*100:.3f}% of benign flows, which breaches "
        f"the 5% ceiling the proposal committed to. Tightening the invariant member to the "
        f"99.9th percentile of benign scores (threshold {tight.threshold:.4f}, "
        f"outputs/tables/ensemble_operating_curve.csv) brings every day inside it: "
        f"{mon['tightened_benign_fpr']*100:.4f}% overall and "
        f"{av.tightened_benign_fpr.max()*100:.3f}% on the worst day, for worst-case recall "
        f"under attack of {tight.ensemble_worst_attack_recall:.4f} instead of "
        f"{dflt.ensemble_worst_attack_recall:.4f} and test-split recall of "
        f"{tight.clean_test_recall:.5f} instead of {dflt.clean_test_recall:.5f}. That is the "
        f"point we recommend, and the ceiling now forces the choice rather than leaving it to "
        f"analyst capacity.")
    CHANGES.append(
        f"Section 8: replaced the sampled 2.4772% and 0.0666% with the exact whole-day "
        f"{mon['ensemble_benign_fpr']*100:.4f}% and {mon['deployed_benign_fpr']*100:.4f}%, "
        f"reported the {worst.day} ceiling breach at "
        f"{worst.ensemble_benign_fpr*100:.3f}%, and moved the recommendation to the tightened "
        f"operating point ({mon['tightened_benign_fpr']*100:.4f}%, worst day "
        f"{av.tightened_benign_fpr.max()*100:.3f}%)")

    t = d["tables"][7]
    sub(t.rows[1].cells[3],
        "their union raises worst-case recall to 0.9996 at 2.48% FPR",
        f"their union raises worst-case recall to {dflt.ensemble_worst_attack_recall:.4f}, or "
        f"{tight.ensemble_worst_attack_recall:.4f} at the tightened operating point that "
        f"keeps every unseen day inside the 5% ceiling")
    sub(t.rows[1].cells[4], "The ensemble costs 2.48% FPR.",
        f"The ensemble costs {mon['tightened_benign_fpr']*100:.4f}% FPR tightened, and "
        f"breaches the ceiling on one unseen day if it is not.",
        "Section 8: threat-model table updated to the exact ensemble false-alarm rates")


def section10(doc, d):
    mon, av, plan = d["mon"], d["av"], d["plan"]
    busiest = av.loc[av.tightened_alerts_all_traffic.idxmax()]
    lo = int(av.tightened_alerts_all_traffic.min())
    hi = int(busiest.tightened_alerts_all_traffic)
    rewrite(
        find_para(doc, "These thresholds are measured, not guessed"),
        f"These thresholds are measured, not guessed, and they are now measured on the "
        f"detector we actually recommend. The baselines carried over from Deliverable 3 came "
        f"from the single model; rescoring all {mon['flows_scored']:,} unseen flows with the "
        f"ensemble at its tightened operating point gives {lo} to {hi:,} alerts a day, "
        f"busiest on {busiest.day}, so the volume trigger is {hi * 3:,} a day - three times "
        f"the busiest day observed. Volume is very uneven, which is why the anchor is the "
        f"busiest day and not a multiple of the median. One inconsistency is resolved here: "
        f"Sections 5 and 6 quoted 1,022 alerts on the busiest day and this section quoted "
        f"1,006. The 1,022 is the exact count of flagged benign flows across all 252,402 "
        f"benign flows on Thursday PM; the 1,006 was an estimate of that day's total alerts "
        f"scaled up from a 150,000-flow cached sample. Every figure in this section is now an "
        f"exact whole-day count (outputs/tables/ensemble_alert_volume.csv). Drift is tracked "
        f"with the population stability index; 37 of 108 features cross the investigate line "
        f"on some day, the largest being fwd_bwd_packet_ratio, which reflects a different mix "
        f"of services rather than a broken sensor - so a drift alert must trigger a look and "
        f"never an automatic retrain. Every scored flow logs its score, model version, "
        f"threshold, top features and allowlist status, so verdicts can be reused as labels "
        f"and suppressions audited (Scarfone et al., 2008).")
    CHANGES.append(f"Section 10: alert-volume baseline recalibrated on the ensemble "
                   f"({lo}-{hi:,} alerts/day, trigger {hi*3:,}), the 1,022 against 1,006 "
                   f"discrepancy reconciled, and the Scarfone citation restored")

    # the plan table: the volume row was the single model's, and the ceiling row was missing
    t = d["tables"][9]
    target = None
    for row in t.rows[1:]:
        if row.cells[0].text.startswith("Alert volume"):
            set_cell(row.cells[1], plan.iloc[0].trigger)
            set_cell(row.cells[2], "SOC analyst triages: a volume spike is either a real "
                                   "campaign or a broken sensor, and both need answering "
                                   "that day")
            set_cell(row.cells[3], f"Baseline recomputed monthly; measured "
                                   f"{plan.iloc[0].baseline_measured}")
            target = row
    newrow = add_row(t, ["Benign false-alarm rate", plan.iloc[1].trigger,
                         "ML owner re-derives the operating point from the supplied curve; "
                         "the 5% ceiling is a commitment, not a guideline",
                         f"Measured {plan.iloc[1].baseline_measured}"])
    target._tr.addnext(newrow._tr)
    CHANGES.append(f"Section 10: added a benign false-alarm-rate row to the monitoring plan "
                   f"({plan.iloc[1].baseline_measured})")

    # the seven numbered steps become one diagram
    first = find_para(doc, "The response workflow, end to end:")
    # Paragraph wrappers are rebuilt on every doc.paragraphs call and have no __eq__, so
    # the anchor is located by the identity of its underlying element.
    paras = doc.paragraphs
    start = next(i for i, p in enumerate(paras) if p._p is first._p)
    victims = []
    for p in paras[start + 1:]:
        if re.match(r"^\d\.\s", p.text.strip()):
            victims.append(p)
        elif p.text.strip():
            break
    insert_figure_after(
        first, FIG / "fig22_response_workflow.png",
        "Figure 0. The response workflow end to end. Stages 1-4 and 7 are automatic, 5 and 6 "
        "are human. Takeaway: an alert can be suppressed, grouped or escalated automatically, "
        "but nothing is blocked without a person, and every verdict returns as a training "
        "label.", DIAGRAM_IN)
    for p in [first] + victims:
        p._p.getparent().remove(p._p)
    CHANGES.append(f"Section 10: the {len(victims)} numbered workflow steps replaced by a "
                   f"workflow diagram")


def sections_11_12(doc, d):
    mon, tight, dflt = d["mon"], d["tight_pt"], d["default_pt"]
    ratio = mon["tightened_benign_fpr"] / mon["deployed_benign_fpr"]

    sub(find_para(doc, "The question was whether flow records alone"),
        "beaten by about an order of magnitude", "beaten by about two orders of magnitude",
        "Section 12: 'about an order of magnitude' corrected to 'about two orders of "
        "magnitude' - the 90% recall target against 99.897% achieved and the 5% FPR ceiling "
        "against 0.0514% measured are both roughly 100x")

    sub(find_para(doc, "The second half had to be earned"),
        "which holds worst-case recall at 0.9996 against every attack we could build",
        f"which holds worst-case recall at {dflt.ensemble_worst_attack_recall:.4f} against "
        f"every attack we could build, or {tight.ensemble_worst_attack_recall:.4f} at the "
        f"tightened operating point one unseen day forces",
        "Section 12: ensemble worst-case recall now quoted at both operating points")

    sub(find_para(doc, "What decision-makers should do."),
        "Pick the threshold from the supplied operating curve according to how many alerts "
        "your analysts can handle.",
        "Run the invariant member at the 99.9th percentile of benign scores: one unseen day "
        "breaches the 5% ceiling at the looser setting, so the ceiling picks the threshold "
        "and analyst capacity only chooses where to draw the review tiers.",
        "Section 12: the deployment recommendation now names the tightened operating point")

    sub(find_para(doc, "Robustness, the binding limit."),
        "The ensemble fixes that but costs about thirty-seven times more false alarms",
        f"The ensemble fixes that but costs about {ratio:.0f} times more false alarms",
        f"Section 11: ensemble false-alarm cost corrected from 37x to {ratio:.0f}x")


def model_card_and_repro(doc, d):
    mon, tight, dflt = d["mon"], d["tight_pt"], d["default_pt"]
    ratio = mon["tightened_benign_fpr"] / mon["deployed_benign_fpr"]
    for row in d["tables"][11].rows[1:]:
        if row.cells[0].text.startswith("Metrics"):
            set_cell(row.cells[1],
                     f"Single model, test split: recall 0.99897, precision 1.00000, F1 "
                     f"0.99949, false-alarm rate 0.0000%. Unseen days: "
                     f"{mon['deployed_benign_fpr']*100:.4f}%. Ensemble at the recommended "
                     f"tightened point: worst-case recall "
                     f"{tight.ensemble_worst_attack_recall:.4f} across eight evasion attacks "
                     f"at {mon['tightened_benign_fpr']*100:.4f}% on unseen days "
                     f"({dflt.ensemble_worst_attack_recall:.4f} at "
                     f"{mon['ensemble_benign_fpr']*100:.4f}% untightened, which breaches the "
                     f"5% ceiling on one day).")
        if row.cells[0].text.startswith("Limitations"):
            sub(row.cells[1], "the ensemble fixes that at roughly 37x the false alarms",
                f"the ensemble fixes that at roughly {ratio:.0f}x the false alarms")
    CHANGES.append(f"Model card: ensemble metrics restated at the recommended operating point "
                   f"and the 37x cost corrected to {ratio:.0f}x")

    for row in d["tables"][10].rows[1:]:
        sub(row.cells[1], "runs steps 01-18 from the raw CSVs",
            "runs steps 01-21 from the raw CSVs")
        sub(row.cells[1],
            "16 (final model), 18 (invariant model and ensemble).",
            "16 (final model), 18 (invariant model and ensemble), 19 (intervals, "
            "significance, cost), 20 (whole-day ensemble monitoring).")
    CHANGES.append("Reproducibility table: entry points updated to steps 01-21 and the new "
                   "evaluation scripts named")


def contributions(doc, d):
    """Figure lists and script ranges in the contribution table follow the renumbering."""
    t = d["tables"][12]
    sub(t.rows[1].cells[2], "src/01-03, 07, 10, 12, 13, 15",
        "src/01-03, 07, 10, 12, 13, 15, 20, 21")
    sub(t.rows[1].cells[2], "Figures 1, 2, 5, 8", "Figures 1, 2, 3, 7, 10, 11")
    sub(t.rows[2].cells[2], "src/04-06, 08, 08b, 09, 11, 14, 16, 17, 18",
        "src/04-06, 08, 08b, 09, 11, 14, 16, 17, 18, 19")
    sub(t.rows[2].cells[2], "Figures 3, 4, 6, 7", "Figures 4, 5, 6, 8, 9")
    CHANGES.append("Team contribution table: the new scripts 19-21 and the renumbered figure "
                   "lists assigned")


def appendices_and_refs(doc, d):
    for p in doc.paragraphs:
        sub(p, "Appendix D. What We Promised", "Appendix B. What We Promised")
    for t in doc.tables:
        for r in t.rows:
            for c in r.cells:
                sub(c, "Appendix D", "Appendix B")
    CHANGES.append("Appendices renumbered A and B, and the in-text reference follows")

    for p in doc.paragraphs:
        if p.text.strip().startswith("Ke, G., Meng, Q."):
            p._p.getparent().remove(p._p)
            CHANGES.append("References: deleted Ke et al. (2017) on LightGBM, which the "
                           "project does not use")
            break


def compact(doc):
    """Re-minimise table and spacer heights after the insertions.

    The new tables, and the results table whose columns were re-widened above, carry
    hand-picked widths. Re-running the height search from trim_to_15 over every table
    recovers the page the additions cost, because a row is as tall as its tallest cell and
    the search moves width to whichever column is forcing the wrap.
    """
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from trim_to_15 import balance_columns, set_mark_size

    # The additions need room: 0.8in margins and single-spaced body text are both ordinary
    # academic settings, and buy it back without touching the 11pt floor on body text.
    for sec in doc.sections:
        sec.top_margin = sec.bottom_margin = Inches(MARGIN_IN)
        sec.left_margin = sec.right_margin = Inches(MARGIN_IN)
    for p in doc.paragraphs:
        if p.paragraph_format.line_spacing and p.paragraph_format.line_spacing > TIGHT_SPACING:
            p.paragraph_format.line_spacing = TIGHT_SPACING

    sec = doc.sections[0]
    tw = (sec.page_width - sec.left_margin - sec.right_margin) / 914400
    for t in doc.tables:
        balance_columns(t, tw)
    blanks = 0
    for p in doc.paragraphs:
        if not p.text.strip() and not p._p.findall(".//" + qn("w:drawing")):
            set_mark_size(p, 4)
            blanks += 1
    CHANGES.append(f"Layout: margins {MARGIN_IN}in, body line spacing {TIGHT_SPACING}, column "
                   f"widths re-optimised across {len(doc.tables)} tables and {blanks} spacer "
                   f"paragraphs held at 4pt - body text stays at 11pt")


def renumber_figures(doc):
    """Captions are written 'Figure 0.' and numbered here, in document order."""
    n = 0
    for p in doc.paragraphs:
        if re.match(r"^Figure \d+\.", p.text.strip()):
            n += 1
            rewrite(p, re.sub(r"^Figure \d+\.", f"Figure {n}.", p.text.strip()))
            style_body(p, CAPTION_PT, italic=True, align=WD_ALIGN_PARAGRAPH.CENTER)
    CHANGES.append(f"Figures renumbered 1-{n} in document order after the three insertions")
    return n


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else (
        ROOT / "reports" / "Deliverable4_Final" /
        "NetSentries_Deliverable4_Final_Project_Report.docx")
    doc = docx.Document(path)
    d = load()
    # Snapshot the tables: three new ones are inserted below, which would shift the indices
    # of every table after them.
    d["tables"] = list(doc.tables)

    exec_summary(doc, d)
    section1(doc, d)
    section2(doc, d)
    section3(doc, d)
    section4(doc, d)
    section5(doc, d)
    section6(doc, d)
    section8(doc, d)
    section10(doc, d)
    sections_11_12(doc, d)
    model_card_and_repro(doc, d)
    contributions(doc, d)
    appendices_and_refs(doc, d)
    renumber_figures(doc)
    compact(doc)

    doc.save(path)
    print(f"revised {path.name}\n")
    for c in CHANGES:
        print(f"  - {c}")


if __name__ == "__main__":
    main()
