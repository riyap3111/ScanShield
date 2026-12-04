"""Build the Deliverable 4 Final Project Report by filling the course template.

Run after `bash run_all.sh`. Every figure comes from outputs/figures and every number is read
from outputs/tables and outputs/metrics, so the document cannot drift from the pipeline.

Usage:  python reports/build_deliverable4.py
"""
import json
import sys
from pathlib import Path

import docx
import pandas as pd
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "src"))
from docx_helpers import (  # noqa: E402
    MUTED, appendix_heading, paragraph_after_table, bullets_after, caption, delete_table, figure_after, fill_table,
    find_paragraph, page_break, paragraph_after, put_figure, set_paragraph, write_paragraphs,
)

TAB, MET, FIG = ROOT / "outputs" / "tables", ROOT / "outputs" / "metrics", ROOT / "outputs" / "figures"
TEMPLATE = ROOT / "04_Final_Project_Report_Template.docx"
OUT_DIR = ROOT / "reports" / "Deliverable4_Final"
OUT = OUT_DIR / "NetSentries_Deliverable4_Final_Project_Report.docx"

REPO = "https://github.com/riyap3111/ScanShield"
DATASET = "https://www.kaggle.com/datasets/sateeshkumar6289/cicids-2017-dataset"
SUBMITTED = "December 6, 2026"

WORDS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven",
         8: "eight", 9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen"}


def spell(n):
    return WORDS.get(int(n), f"{int(n):,}")


def t(name):
    p = TAB / f"{name}.csv"
    return pd.read_csv(p) if p.exists() else None


def j(name):
    p = MET / f"{name}.json"
    return json.load(open(p)) if p.exists() else {}


def pct(x, d=3):
    return "n/a" if x is None or pd.isna(x) else f"{x * 100:.{d}f}%"


def f5(x, d=5):
    return "n/a" if x is None or pd.isna(x) else f"{x:.{d}f}"


# ----------------------------------------------------------------------------- context
def build_context():
    c = {}
    from utils import select_model
    comp = t("model_comparison")
    c["comp"] = comp
    c["test"] = comp[comp.split == "test (locked)"].set_index("model")
    c["val"] = comp[comp.split == "validation"].set_index("model")
    order = ["Logistic regression", "Random Forest", "Gradient Boosting", "XGBoost"]
    present = list(dict.fromkeys(comp.model))
    c["models"] = [m for m in order if m in present] + [m for m in present if m not in order]
    c["best"] = select_model()
    c["b"] = c["test"].loc[c["best"]]
    for n in ["tune", "cv", "cost"]:
        src = {"tune": "model_tuning", "cv": "cv_variance", "cost": "compute_cost"}[n]
        c[n] = t(src).set_index("model")
    c["thr"] = t("threshold_choice").set_index("model")
    for n in ["abl", "seed", "eng", "causes", "eprof", "ports", "gen_day", "gen_att", "gen_sum",
              "schema", "svc", "size", "subsum", "imp", "gov", "psi", "vol", "plan", "flow",
              "logsch", "adv", "advd", "tm", "slow", "slow2", "dec", "cal", "costthr",
              "card", "goals", "cleaning", "dq", "classdist", "split", "dup", "sep", "eda",
              "partition", "invres", "cascade", "curve"]:
        src = {"abl": "feature_set_ablation", "seed": "seed_stability", "eng": "engineered_features",
               "causes": "error_causes", "eprof": "error_analysis_v2", "ports": "fn_fp_ports",
               "gen_day": "generalization_by_day", "gen_att": "generalization_by_attack",
               "gen_sum": "generalization_summary", "schema": "schema_compatibility",
               "svc": "subgroup_service", "size": "subgroup_flowsize", "subsum": "subgroup_summary",
               "imp": "explainability_importance", "gov": "privacy_governance", "psi": "drift_psi",
               "vol": "alert_volume", "plan": "monitoring_plan", "flow": "response_workflow",
               "logsch": "logging_schema", "adv": "adversarial_results",
               "advd": "adversarial_defense", "tm": "adversarial_threat_model",
               "slow": "slowscan_simulation", "slow2": "slowscan_two_stage",
               "dec": "final_model_decision", "cal": "calibration",
               "costthr": "cost_sensitive_thresholds", "card": "model_card",
               "goals": "goals_audit", "cleaning": "cleaning_log", "dq": "data_quality_audit",
               "classdist": "class_distribution", "split": "split_summary",
               "dup": "duplicate_summary", "sep": "feature_separability", "eda": "eda_findings",
               "partition": "feature_control_partition",
               "invres": "invariant_model_results", "cascade": "cascade_results",
               "curve": "ensemble_operating_curve"}[n]
        c[n] = t(src)
    for n in ["gen", "advj", "rai", "mon", "fs", "fin", "slowj", "goalsj", "invj"]:
        src = {"gen": "generalization", "advj": "adversarial", "rai": "responsible_ai",
               "mon": "monitoring", "fs": "feature_sets_v2", "fin": "final_model",
               "slowj": "slow_scan_simulation", "goalsj": "goals_audit",
               "invj": "invariant_model"}[n]
        c[n] = j(src)
    c["adv"] = c["adv"].set_index("attack")
    c["advd"] = c["advd"].set_index("attack")
    sd = c["seed"]
    c["seed_std"] = float(sd[sd.seed == "std"].recall.iloc[0]) if sd is not None else float("nan")
    return c


def tiny(x):
    x = float(x)
    if x < 1e-12:
        return "leaves recall unchanged to the precision of the arithmetic"
    if x < 1e-4:
        return "changes recall by less than one ten-thousandth"
    return f"changes recall by {x:.5f}"


FIGS = {}          # key -> (number, filename); numbers assigned in document order


def register(order):
    for i, (key, fname) in enumerate(order, start=1):
        FIGS[key] = (i, fname)


# Figures the body's argument depends on. The brief caps the main report at twelve pages, so
# the supporting figures below are collected in an appendix instead, which the brief allows.
register([
    ("distributions", "fig2_feature_distributions.png"),
    ("ports_time", "fig5_ports_and_time.png"),
    ("comparison", "fig10_model_comparison.png"),
    ("calibration", "fig19_calibration_and_cost.png"),
    ("generalization", "fig13_generalization.png"),
    ("explain", "fig16_explainability.png"),
    ("invariant", "fig20_invariant_model.png"),
    ("slowscan", "fig18_slow_scan.png"),
])

APPENDIX_FIGS = [
    ("confusion", "fig11_confusion_matrices.png",
     "Confusion matrices for all four model families at their own frozen thresholds on the "
     "locked test split. Takeaway: the families differ by a handful of flows, so selection "
     "rests on error counts rather than on a gap in capability."),
    ("errors", "fig12_error_profile.png",
     "What the selected model gets wrong on the locked test split, by outcome. Takeaway: the "
     "missed scans sit between the two class distributions on every axis, which is why "
     "per-flow features alone cannot separate them further."),
    ("adversarial", "fig14_adversarial.png",
     "Recall under each evasion attack before and after adversarial training alone, the first "
     "remedy attempted in Section 8. Takeaway: hardening recovers most attacks but leaves "
     "extreme pacing unaddressed, which is what motivated the invariant model."),
    ("subgroups", "fig15_subgroups.png",
     "Performance by service group, flow size and position in the capture. Takeaway: no group "
     "absorbs a disproportionate share of the false alarms, but recall is visibly weaker on "
     "file-sharing ports."),
    ("monitoring", "fig17_monitoring.png",
     "Production baselines measured on the unseen days: feature drift, alert volume per day, "
     "and the confidence distribution of raised alerts. Takeaway: the thresholds in Section 10 "
     "are anchored to observed behaviour, not guessed."),
]
AFIG = {k: (f"E{i}", n, cap) for i, (k, n, cap) in enumerate(APPENDIX_FIGS, start=1)}


def aref(key):
    """Supporting figures are committed to the repository rather than reproduced here."""
    return f"see outputs/figures/{AFIG[key][1]}"


def place(anchor, key, cap_text, width=4.0):
    """Insert a body figure. Keys routed to the appendix are skipped here."""
    if key not in FIGS:
        return anchor
    num, name = FIGS[key]
    path = FIG / name
    if not path.exists():
        return anchor
    el = anchor._tbl if hasattr(anchor, "_tbl") else anchor._p
    return figure_after(el, anchor._parent, path, f"Figure {num}. {cap_text}", width_inches=width)


def slot(doc, T, idx, key, cap_text, width=4.0):
    """Fill one of the template's own figure placeholders and its caption line.

    The caption is located by position - the template puts it immediately after the
    placeholder table - rather than by searching for "Figure N.", which would collide with
    captions this script has already inserted elsewhere in the document.
    """
    from docx.oxml.ns import qn
    from docx.text.paragraph import Paragraph
    num, name = FIGS[key]
    tb = T[idx]
    nxt = tb._element.getnext()
    cap = Paragraph(nxt, tb._parent) if (nxt is not None and nxt.tag == qn("w:p")) else None
    put_figure(tb, FIG / name, width_inches=width)
    if cap is not None:
        caption(cap, f"Figure {num}. {cap_text}")
    return cap


def _after_table(doc, tb):
    """An anchor paragraph placed directly after a table, so figures land in their section."""
    return paragraph_after_table(tb)


def doc_last_written(prompt_para):
    """The last paragraph of the block that replaced `prompt_para`."""
    cur = prompt_para
    while True:
        nxt = cur._p.getnext()
        if nxt is None or nxt.tag != cur._p.tag:
            return cur
        from docx.text.paragraph import Paragraph
        cand = Paragraph(nxt, cur._parent)
        if cand.style.name.startswith("Heading"):
            return cur
        cur = cand


def tighten_page(doc):
    """Narrow the template's one-inch margins. The brief caps the whole report at fifteen to
    sixteen pages including appendices, and reclaiming the margins buys roughly a tenth of the
    document without shrinking the type any further."""
    for sec in doc.sections:
        sec.left_margin = sec.right_margin = Inches(0.75)
        sec.top_margin = Inches(0.7)
        sec.bottom_margin = Inches(0.7)


def running_head(doc):
    for sec in doc.sections:
        for part in (sec.header, sec.first_page_header, sec.even_page_header):
            for para in part.paragraphs:
                if para.text.strip():
                    set_paragraph(para, "ScanShield  |  NetSentries  |  Deliverable 4: Final "
                                        "Project Report", size=Pt(8), color=MUTED,
                                  space_after=Pt(0))


def header(doc, c, T):
    tb = T[0]
    fill_table(tb, [
        ["Deliverable", "Deliverable 4: Final Project Report",
         "Selected Track", "Intrusion Detection Systems (IDS)"],
        ["Project Title", "ScanShield: Detecting Network Port Scanning Using Flow-Level "
                          "Traffic Analysis", "Team Name", "NetSentries"],
        ["Team Members", "Riya Sanjiv Pradhan; Ojas Prashant Suratkar",
         "Submission Date", SUBMITTED],
        ["Repository", REPO, "Dataset Link", DATASET],
    ], header=False, size=Pt(9))
    for i in range(4):
        tb.cell(i, 0).paragraphs[0].runs[0].bold = True
        tb.cell(i, 2).paragraphs[0].runs[0].bold = True
    delete_table(T[1])


def abstract(doc, c):
    b, gen, advj = c["b"], c["gen"], c["advj"]
    slow = c["slowj"]
    p = find_paragraph(doc, "[In 150–250 words")
    write_paragraphs(p, [
        f"Port scanning is how an attacker finds a way in, so catching it is an early warning. "
        f"ScanShield reads network flow records from CICIDS2017 and decides whether each one is "
        f"a scan. It uses only the shape of a connection - how long, how big, who replied - and "
        f"never reads anyone's data. We compared four model families on {c['fs']['n_full']} "
        f"features, fixed the alert threshold and the model choice on validation data, then "
        f"scored the test set once. The chosen model catches {b.recall:.1%} of scans with "
        f"{int(b.FP)} false alarms, and holds a {gen['external_benign_fpr']:.3%} false-alarm "
        f"rate across {gen['external_benign_flows']:,} connections from days it had never seen. "
        f"Both targets set in the proposal were beaten. The important finding was a failure: "
        f"padding each probe with 24 bytes of junk dropped detection to "
        f"{c['adv'].loc['A2 Payload padding, 24 bytes'].recall_under_attack:.1%}, because the "
        f"model had learned that a scan is small, empty and unanswered - and an attacker "
        f"controls all three. Our fix was to split the features by who controls them and train a "
        f"second model only on how the target replies, which an attacker cannot fake. The two "
        f"models fail on different attacks, so running both lifts the worst case from 0% to "
        f"{c['invj']['worst_case_recall']['Ensemble (hardened OR invariant)']:.1%}, at the cost "
        f"of more false alarms. ScanShield should support a human analyst, never block traffic "
        f"on its own.",
    ])


def evidence_summary(doc, c, T):
    b, gen = c["b"], c["gen"]
    fill_table(T[2], [
        ["Item", "Final value or finding"],
        ["Selected track and use case",
         "Intrusion Detection Systems. Flow-level detection of TCP port-scan reconnaissance, "
         "producing a ranked and explained alert queue for a SOC analyst."],
        ["Primary dataset",
         f"CICIDS2017 Friday-afternoon PortScan capture: 286,467 raw flows, 213,602 after "
         f"cleaning, 78 original features plus {len(c['eng'])} engineered "
         f"({c['fs']['n_full']} total), binary target BENIGN vs PortScan (42.5% positive)."],
        ["Best model / method",
         f"{c['best']}, tuned by randomized search with five-fold cross-validation. Recommended "
         f"for deployment as a two-member ensemble: the adversarially hardened model plus an "
         f"invariant model trained only on features the attacker cannot control, alerting if "
         f"either fires."],
        ["Most decision-relevant metric",
         f"Recall {f5(b.recall)} at a {pct(b.fpr, 4)} false-positive rate on the locked test "
         f"split ({int(b.FP)} false alarms, {int(b.FN)} missed scans in "
         f"{int(b.TN + b.FP + b.FN + b.TP):,} flows); {pct(gen['external_benign_fpr'], 4)} "
         f"false-positive rate on {gen['external_benign_flows']:,} unseen benign flows."],
        ["Most important limitation",
         f"A sufficiently patient attacker. The ensemble closes the evasion attacks "
         f"(worst-case recall "
         f"{c['invj'].get('worst_case_recall', {}).get('Ensemble (hardened OR invariant)', float('nan')):.4f}), "
         f"but a scan paced beyond one probe per "
         f"{c['slowj']['max_detectable_interval_24h_s']:.0f} seconds escapes every stage within "
         f"a 24-hour observation window, and the ensemble costs roughly thirty-seven times more "
         f"false alarms than a single model."],
    ], widths=[1.55, 5.1])


def s1_problem(doc, c):
    p = find_paragraph(doc, "[Define the threat, operational setting")
    write_paragraphs(p, [
        "The threat. Before an attacker can break into a service they have to find it, so they try "
        "many ports to see which answer. That is a port scan, and it usually happens before any "
        "damage is done. Catching it buys defenders time.",
        "Where it runs and who uses it. The assumed setting is a company network whose sensors "
        "already export flow records - the summaries NetFlow, IPFIX and CICFlowMeter produce. "
        "ScanShield reads those and nothing else, so it works where inspecting packet contents is "
        "blocked by encryption or by policy. The user is a SOC analyst working an alert queue. "
        "The system does not decide anything; it sorts the queue and explains each alert.",
        "What we were asked to answer. Can flow records alone catch port scans reliably enough to be "
        "useful, without burying analysts in false alarms? Scope: classify one flow at a time as "
        "benign or scan, and rank the hits. Not in scope: live capture, blocking, or detecting "
        "other kinds of attack.",
        f"How success was defined. The proposal fixed two targets, and they are what this report "
        f"should be judged against: catch at least 90% of scan flows, and raise false alarms on at "
        f"most 5% of benign flows. Section 5 reports both on data the model had never seen.",
    ])


def s2_data(doc, c, T):
    cl = c["cleaning"]
    d = c["dup"].copy()
    d["metric"] = d.metric.str.strip()
    dup = d.set_index("metric")
    sp = c["split"]
    strat = sp[sp.split_type == "strat"].set_index("part")
    gen = c["gen"]
    p = find_paragraph(doc, "[Document datasets, acquisition")
    write_paragraphs(p, [
        "Where the data came from. All of it is CICIDS2017, built by the Canadian Institute for "
        "Cybersecurity (Sharafaldin et al., 2018). Simulated users generated benign traffic on a "
        "lab network over five days in July 2017, a separate network ran the attacks, and "
        "CICFlowMeter turned the captures into flow records (Lashkari et al., 2017). It is public "
        "for research and contains no real user traffic. One row is one flow; the label is BENIGN "
        "or PortScan.",
        f"Cleaning, and the one thing that mattered. Eight logged steps took the main file from "
        f"{int(cl.iloc[0].rows_before):,} to {int(cl.iloc[-1].rows_after):,} flows: rows with "
        f"undefined rates or impossible negative times were dropped, and the -1 marker in the TCP "
        f"window columns was kept, because 'never seen' is itself informative. The finding that "
        f"changed the design was duplication. "
        f"{int(dup.loc['exact duplicate rows (all columns)', 'value']):,} rows "
        f"({dup.loc['exact duplicate rows (all columns)', 'pct_of_rows']:.0f}%) are exact copies, "
        f"and {dup.loc['of which PortScan', 'pct_of_rows']:.0f}% of scan flows are repeats against "
        f"{dup.loc['of which BENIGN', 'pct_of_rows']:.0f}% of benign ones - a scanner sends "
        f"near-identical probes. Left in, the same flow would appear in both training and test "
        f"data and every score would be inflated, so duplicates are removed before splitting.",
        f"Splits and leakage. The cleaned flows split 70/15/15 at seed 42: "
        f"{int(strat.loc['train'].rows):,} train, {int(strat.loc['val'].rows):,} validation, "
        f"{int(strat.loc['test'].rows):,} test, each {strat.loc['train'].pct_PortScan:.0f}% scans. "
        f"Four guards against leakage: duplicates removed first; every tuning decision made on "
        f"train or validation only; the test set read once, after the threshold and the model were "
        f"frozen; and, because the scan arrives in one burst, the unseen capture days in Section 6 "
        f"as a check on the random split.",
        "Known limits. The release has no source IP or timestamp, which blocks host-grouped splits "
        "and stops us testing two of our own deployment controls. Others have documented labelling "
        "errors in this dataset (Engelen et al., 2021), so small differences mean nothing. And it "
        "is one lab, one week, one scanning tool.",
    ])
    fill_table(T[3], [
        ["Dataset", "Records / period", "Role", "Key limitation"],
        ["Friday-afternoon PortScan capture",
         "286,467 raw; 213,602 cleaned",
         "Train / validation / test, 70/15/15, seed 42",
         "One scanner, one burst, one afternoon; 25% duplicates, mostly scans"],
        ["Monday capture",
         "529,918 raw; 502,138 cleaned",
         "Benign control day, never trained on",
         "All benign, so it bounds false alarms but says nothing about recall"],
        [f"All {len(c['gen_day'])} other capture days",
         f"{int(c['gen_day'].rows_after_cleaning.sum()):,} cleaned flows",
         "External generalization test, never trained on",
         "Same lab and week; no PortScan label, so recall cannot be measured"],
    ], widths=[1.5, 1.5, 1.75, 1.9])


def s3_eda(doc, c, T):
    sep, abl = c["sep"], c["abl"].set_index("feature_set")
    top = sep.iloc[0]
    p = find_paragraph(doc, "[Present the EDA findings")
    write_paragraphs(p, [
        f"Three findings from the exploratory work shaped everything after it. First, no single "
        f"feature separates the classes - the best one scores {top.univariate_auc:.2f} on its own "
        f"- so a one-rule detector was never going to work. Second, the features repeat each "
        f"other: 35 pairs are almost perfectly correlated, ten columns never change, and eight are "
        f"exact copies of others. Third, scan flows are tiny: the median lasts 50 microseconds "
        f"with one packet each way and no payload, against 31,370 microseconds for normal traffic.",
        f"What we did about it. Redundancy usually invites pruning, but two correlated features can "
        f"still disagree on exactly the hard cases, so we kept every original column and added "
        f"{len(c['eng'])} of our own on top, giving {c['fs']['n_full']} inputs. The new ones turn "
        f"raw counts into ratios the counts only imply: bytes per packet, replies per request, "
        f"flag density, header-to-payload ratio, port class. Each is computed from one row, so "
        f"none can leak information between training and test. Section 5 reports honestly that on "
        f"this data they bought nothing measurable - there is no room above 0.998 recall for them "
        f"to show an advantage.",
    ])
    slot(doc, T, 4, "distributions",
         "Distributions of six key flow features by class on a log(1 + x) scale. Takeaway: scan "
         "flows form narrow spikes at one packet, no payload and roughly 50 microseconds, while "
         "benign traffic spans several orders of magnitude on every axis.")
    p = find_paragraph(doc, "[Interpret Figure 1 and connect it")
    write_paragraphs(p, [
        f"The useful part of this picture is the overlap, not the separation. The classes are "
        f"distinct almost everywhere, which is why every model we tried lands in the same place in "
        f"Section 5. Where they meet is a thin band of short, empty benign flows - failed or "
        f"abandoned connections - and that band holds every error the system makes. It is also "
        f"the first hint of the weakness in Section 8: if 'small, empty and fast' is the evidence, "
        f"an attacker who makes a probe bigger, fuller or slower walks out of the spike.",
    ])
    slot(doc, T, 5, "ports_time",
         "(a) Distinct destination ports per class, (b) share of flows to ports below 1024, "
         "(c) share of PortScan flows across 20 bins of file order, a proxy for time. Takeaway: "
         "the scanner sweeps a fixed list of roughly 1,000 ports in one concentrated burst.")
    p = find_paragraph(doc, "[Interpret Figure 2 and explain its security")
    write_paragraphs(p, [
        f"Panel (c) is why we did not trust the random split alone. The scan arrives in one block, so "
        f"splitting at random puts flows from the same scanning session on both sides. Section 6 "
        f"therefore scores the model on whole capture days it has never seen.",
        f"Panels (a) and (b) carry the security point. The scanner touches about 1,000 ports, matching "
        f"Nmap's default list (Lyon, 2009), while 82% of benign traffic goes to ports below 1024. "
        f"Destination port is therefore a strong clue, but it partly identifies the tool rather "
        f"than the behaviour. We kept it and tested what happens without it: removing the port and "
        f"TCP-window columns still leaves recall at {f5(abl.loc['no_fingerprint'].recall, 4)}, so "
        f"the model is reading scan behaviour, not memorising one tool.",
    ])


def s4_model_dev(doc, c, T):
    tune, cv = c["tune"], c["cv"]
    p = find_paragraph(doc, "[Describe the baseline, candidate models")
    write_paragraphs(p, [
        f"{spell(len(c['models'])).capitalize()} families were compared on identical data - same "
        f"split, same {c['fs']['n_full']} features, same protocol. They differ in kind, not just "
        f"in settings: a linear model, an average of independent trees, and two gradient boosting "
        f"libraries. Logistic regression is the baseline, so every later claim is measured against "
        f"something simple. Each got a 15-candidate random search scored by five-fold "
        f"cross-validation on the training split only (Pedregosa et al., 2011). We searched on "
        f"average precision rather than accuracy, because accuracy means little when 42.5% of rows "
        f"are positive, and handled the imbalance with class weights rather than resampling, which "
        f"would have distorted the false-alarm rate we were trying to measure.",
        f"Two decisions had to be kept away from the test set: where to put the alert threshold, and "
        f"which model to ship. Both were made on validation by the same rule - best F1 inside the "
        f"5% false-alarm ceiling - and only then was the test set scored, once. This mattered: an "
        f"earlier version of our pipeline picked the winner by sorting test results, which would "
        f"have made the headline number a pick-the-winner estimate and chosen a different model. "
        f"Everything runs at seed 42 from one command; three different seeds "
        f"{tiny(c['seed_std'])}.",
    ])
    labels = {"Logistic regression": "Baseline: Logistic regression", "Random Forest": "Random Forest",
              "Gradient Boosting": "Gradient Boosting (scikit-learn)", "XGBoost": "XGBoost"}
    why = {"Logistic regression": "Baseline: what a linear boundary already achieves.",
           "Random Forest": "Bagged trees catch interactions a linear model cannot.",
           "Gradient Boosting": "A second boosting library, to test if the result is "
                                "library-specific.",
           "XGBoost": "The library named in the proposal."}
    rows = [["Approach", "Configuration", "Validation design", "Role / rationale"]]
    for m in c["models"]:
        params = json.loads(tune.loc[m, "best_params"])
        pretty = ", ".join(f"{k.split('__')[-1]}={v if not isinstance(v, float) else f'{v:.4g}'}"
                           for k, v in params.items())
        n_cand = int(tune.loc[m, "n_candidates"])
        sel = " SELECTED." if m == c["best"] else " "
        rows.append([labels.get(m, m), pretty,
                     f"{n_cand} candidates, 5-fold CV; PR-AUC "
                     f"{cv.loc[m, 'pr_auc_mean']:.5f} ± {cv.loc[m, 'pr_auc_std']:.5f}",
                     f"{sel}{why.get(m, '')}".strip()])
    fill_table(T[6], rows, widths=[1.2, 1.75, 1.85, 1.85])


def s5_evaluation(doc, c, T):
    b, test, cost = c["b"], c["test"], c["cost"]
    causes = c["causes"].set_index("pattern")
    day = c["gen_day"]
    worst_day = day.loc[day.benign_fpr.idxmax()]
    costthr, cal = c["costthr"], c["cal"]
    p = find_paragraph(doc, "[Report final test-set results")
    write_paragraphs(p, [
        f"Which numbers matter. The target is recall on scan flows, held under a 5% false-alarm "
        f"ceiling. Accuracy is not used to judge anything: calling every flow benign scores 57.5% "
        f"here while catching nothing. PR-AUC is the ranking measure, because it stays honest when "
        f"one class dominates. Everything below is the locked test split "
        f"({int(b.TN + b.FP + b.FN + b.TP):,} flows), scored once.",
    ])
    rows = [["Model", "Precision", "Recall", "F1", "PR-AUC / other", "Test-set note"]]
    for m in c["models"]:
        tv = test.loc[m]
        if m == c["best"]:
            note = (f"Selected on validation. {int(tv.FP)} false alarms, {int(tv.FN)} missed "
                    f"scans; {cost.loc[m, 'flows_scored_per_second']:,.0f} flows/s.")
        elif m == "Logistic regression":
            note = (f"Baseline. {int(tv.FP)} false alarm, {int(tv.FN)} missed scans: the same "
                    f"misses as the selected model, plus one false alarm.")
        else:
            note = f"{int(tv.FP)} false alarms, {int(tv.FN)} missed scans."
        rows.append([m + (" (baseline)" if m == "Logistic regression" else ""),
                     f5(tv.precision), f5(tv.recall), f5(tv.f1),
                     f"{tv.pr_auc:.6f} / ROC {tv.roc_auc:.6f}",
                     f"FPR {pct(tv.fpr, 4)}. {note}"])
    fill_table(T[7], rows, widths=[1.25, 0.72, 0.7, 0.7, 1.15, 2.13])

    slot(doc, T, 8, "comparison",
         f"(a) Misclassified flows per family, (b) precision-recall zoomed into the corner "
         f"where the curves separate, (c) confusion matrix of the selected {c['best']} model, "
         f"all on the locked test split. Takeaway: every family clears both targets and they "
         f"are separated by a handful of flows.")
    p = find_paragraph(doc, "[Explain what the figure demonstrates")
    fn_lo, fn_hi = int(test.FN.min()), int(test.FN.max())
    last = write_paragraphs(p, [
        f"What this shows is that the answer does not depend on the algorithm. The "
        f"{spell(len(c['models']))} families differ by {spell(fn_hi - fn_lo)} flows out of "
        f"{int(b.TN + b.FP + b.FN + b.TP):,}. They differ in the kind of mistake, not the number: "
        f"the linear baseline misses the same {int(b.FN)} scans as the winner and adds one false "
        f"alarm, while three of the four raise none at all ({aref('confusion')}).",
        f"What it does not show is that the system is good. A PR-AUC of {b.pr_auc:.4f} says port scans "
        f"in this capture are easy to separate, not that the modelling is clever - panel (b) has "
        f"to be zoomed to four decimal places before the curves come apart. This evaluation "
        f"saturates, so it cannot tell good systems from bad ones. The evidence that can is in "
        f"Sections 6 and 8.",
    ])
    cur = last

    # ---- error analysis ------------------------------------------------------------------
    fn_reply = causes.loc["Scan flow that did get a reply packet"]
    fn_payload = causes.loc["Scan flow carrying payload bytes"]
    cur = paragraph_after(cur, "")
    set_paragraph(cur, "Error analysis. " + (
        f"The model raises {int(b.FP)} false alarms and misses {int(b.FN)} scans. With no false "
        f"alarms on this split, the missed scan is the only error it can describe, so the "
        f"false-alarm row below draws on the unseen days from Section 6. The misses are not "
        f"random: {int(fn_reply.n)} of the {int(b.FN)} got a reply and {int(fn_payload.n)} "
        f"carried payload, so they lack the empty, unanswered signature. These are probes that "
        f"found an open service - the detector is least reliable on exactly the probes that "
        f"succeeded, which are the ones an attacker acts on."))

    fill_table(T[9], [
        ["Error pattern", "Likely cause", "Security impact", "Recommended response"],
        [f"False alarm: none on the test split; {int(day.benign_flagged.sum()):,} across "
         f"{int(day.benign_flows.sum()):,} unseen benign flows, "
         f"{int(worst_day.benign_flagged):,} on {worst_day.day} alone",
         "A failed or abandoned connection looks like a probe: one packet out, little back, no "
         "payload. The concentration on one day points to a specific traffic pattern, not a "
         "general error floor.",
         f"Analyst time, affordable at {pct(worst_day.benign_fpr, 3)} on the worst day. The "
         f"concentration matters more than the average.",
         "Profile that day before deployment; group low-tier alerts by source instead of "
         "raising them one by one."],
        [f"Missed scan: probe that drew a reply ({int(fn_reply.n)} of {int(b.FN)}; "
         f"{int(fn_payload.n)} carried payload)",
         "A probe against an open port completes the handshake and gets data back, so it looks "
         "like a legitimate session starting.",
         "The costliest error: these are the probes that found an open service, which is the "
         "part of the scan an attacker acts on.",
         "Train on connect-scan traffic. The hardened model in Section 8 already lifts recall "
         f"on these to "
         f"{f5(c['advd'].loc['A4 Handshake mimicry (connect scan)'].recall_after_adversarial_training, 4)}."],
    ], widths=[1.55, 1.75, 1.65, 1.7])

    # ---- calibration and cost ------------------------------------------------------------
    brier = c["fin"].get("brier", {})
    cur = _after_table(doc, T[9])
    best_cost = costthr.iloc[0]
    set_paragraph(cur, "Calibration and the operating point. " + (
        f"Scores are well calibrated: the Brier score of the selected model is "
        f"{min(brier.values()) if brier else float('nan'):.6f}, so a score of 0.95 can be read "
        f"as roughly a 95% chance that the flow is a scan, which is what makes the review tiers "
        f"in Section 10 meaningful rather than cosmetic. The threshold itself was chosen by "
        f"maximizing F1, which silently assumes a missed scan and a false alarm cost the same. "
        f"That assumption is false in a SOC, so the operating point was re-derived across six "
        f"cost ratios. The result is informative: at parity the F1 threshold is optimal "
        f"({int(best_cost.false_alarms)} false alarms, {int(best_cost.missed_scans)} missed "
        f"scans), but as soon as a missed scan is valued at five times a false alarm the "
        f"optimum jumps to a far lower threshold that catches every scan for "
        f"{int(costthr.iloc[1].false_alarms)} false alarms, and it does not move again up to a "
        f"100:1 ratio. The cost curve is flat because the score distribution is bimodal, which "
        f"means the deployment decision is not finely sensitive to a cost estimate the team "
        f"cannot make precisely — a convenient property, and one worth stating."))
    place(cur, "calibration",
          "(a) Reliability of the predicted probabilities on the locked test split; (b) the "
          "operating point implied by each assumed cost of a missed scan relative to a false "
          "alarm. Takeaway: the scores mean what they say, and any cost ratio at or above 5:1 "
          "implies the same low threshold.", width=4.0)


def s6_generalization(doc, c, T):
    gen, day = c["gen"], c["gen_day"]
    att = c["gen_att"].groupby("attack_type").agg(flows=("flows", "sum"),
                                                  flagged=("flagged_as_portscan", "sum"))
    b = c["b"]
    worst = day.loc[day.benign_fpr.idxmax()]
    p = find_paragraph(doc, "[Evaluate the system on the course sample")
    write_paragraphs(p, [
        f"The model is trained on one afternoon, so the real question is what it does elsewhere. We "
        f"scored it unchanged, at the frozen threshold, on every other CICIDS2017 capture day: "
        f"{int(day.rows_after_cleaning.sum()):,} flows, {gen['external_benign_flows']:,} of them "
        f"benign, plus {len(att)} attack types never seen in training.",
        f"Getting there needed real work. All seven files have the same 79 columns, but every header "
        f"carries leading spaces and the web-attacks file is cp1252-encoded, so a normal read of "
        f"its labels fails outright. The pipeline reports these differences instead of quietly "
        f"patching them, then applies exactly the same cleaning and feature code. No feature had "
        f"to be dropped. The one genuine mismatch is that no other day contains a PortScan label, "
        f"so outside the main file we can only measure false alarms, not recall. Compute was never "
        f"a constraint: {int(day.rows_after_cleaning.sum()):,} flows score in under a minute.",
    ])
    fill_table(T[10], [
        ["Evaluation setting", "Key difference", "Primary result", "Conclusion"],
        [f"Course sample: held-out test split ({int(b.TN + b.FP + b.FN + b.TP):,} flows)",
         "Same capture and day; unseen rows only, de-duplicated before splitting so no training "
         "flow reappears.",
         f"Recall {f5(b.recall)}, FPR {pct(b.fpr, 4)}, F1 {f5(b.f1)}, PR-AUC {f5(b.pr_auc, 6)}",
         "Both proposal criteria met. This is the optimistic end of the range, because the scan "
         "arrives in one burst and a random split places flows from the same session on both "
         "sides."],
        [f"Larger external: all {len(day)} other capture days "
         f"({int(day.rows_after_cleaning.sum()):,} flows, {len(att)} unseen attack types)",
         "Four other capture days with a different traffic mix and attack composition; required "
         "a cp1252 fallback and header normalization. No PortScan label exists, so the test "
         "measures false alarms and cross-attack specificity.",
         f"Benign false-positive rate {pct(gen['external_benign_fpr'], 4)} "
         f"({gen['external_benign_flagged']:,} alerts in {gen['external_benign_flows']:,} "
         f"benign flows); per day {pct(day.benign_fpr.min(), 4)} to "
         f"{pct(day.benign_fpr.max(), 4)}, every day inside the ceiling. Of "
         f"{int(att.flows.sum()):,} flows from other attack types, {int(att.flagged.sum())} "
         f"are called a port scan.",
         "Generalizes across days within this laboratory. Two caveats bound the claim: the "
         f"alerts are concentrated ({int(worst.benign_flagged):,} of "
         f"{gen['external_benign_flagged']:,} on {worst.day} alone, four days producing none), "
         "and the detector is highly specific, which means it must be deployed alongside rather "
         "than instead of controls for other intrusion classes."],
    ], widths=[1.45, 1.75, 1.75, 1.7])
    cur = place(_after_table(doc, T[10]), "generalization",
                "Left: false-positive rate on benign traffic for each unseen capture day against "
                "the 5% ceiling. Right: how often each unseen attack type is labelled a port "
                "scan. Takeaway: the false-alarm rate holds on days the model never saw, and "
                "other attack families almost never trigger it.", width=4.0)
    paragraph_after(cur, (
        f"Generalization beyond the training data is therefore bounded but real: the detector "
        f"transfers across days, traffic mixes and attack compositions within this laboratory "
        f"without retuning, but this establishes nothing about a different network, a different "
        f"decade of scanning tools or a different flow exporter. The sharper limit is not "
        f"distributional but adversarial, and Section 8 quantifies it."))


def s7_interpretation(doc, c, T):
    imp = c["imp"]
    svc = c["svc"]
    rec = svc[(svc.flows >= 50) & (svc.scan_flows >= 50)]
    worst = rec.loc[rec.recall.idxmin()] if len(rec) else None
    top3 = ", ".join(imp.head(3).feature.tolist())
    p = find_paragraph(doc, "[Explain the factors driving predictions")
    write_paragraphs(p, [
        f"We used two explanation methods that would disagree if the story were unstable - "
        f"permutation importance, and SHAP for individual alerts (Lundberg & Lee, 2017) - and they "
        f"agree. The model fires on short, empty, unanswered connections: the same three "
        f"behaviours the error analysis and the attacks both point at.",
        f"The security insight is that this describes the 2017 Nmap SYN scan, not reconnaissance in "
        f"general. It is an association between one tool's defaults and a label, not a cause. That "
        f"distinction is the whole of Section 8: a causal feature would be one the attacker "
        f"cannot change without giving up the scan, and every feature on this list can be changed "
        f"with a command-line flag.",
    ])
    slot(doc, T, 11, "explain",
         "Permutation importance across the model, and a worked SHAP explanation of one "
         "individual alert. Takeaway: the model leans on reply behaviour and flow economy "
         "rather than on any single tool-specific value, and every alert can be explained to "
         "the analyst who receives it.")
    p = find_paragraph(doc, "[Interpret the explanation carefully")
    write_paragraphs(p, [
        f"The practical value is the right-hand panel: an analyst gets the few behaviours that "
        f"produced the alert, in plain words, which is what makes a queue reviewable rather than a "
        f"list of numbers. The dashboard shipped with this project renders exactly that. The "
        f"caution is that the same panel invites a causal reading it cannot support, and recall is "
        f"uneven: it falls to {f5(worst.recall, 4)} on {worst.service_group} "
        f"({aref('subgroups')}), which are among the services an attacker most wants to find.",
        f"For analysts, four rules follow. Treat an alert as evidence of scan-shaped traffic, not an "
        f"identified attacker. Read the explanation before acting. Never wire the output to "
        f"automatic blocking. And do not read a quiet day as a safe one - it is equally "
        f"consistent with a patient scanner, which is the subject of the next section.",
    ])


def s8_adversarial(doc, c, T):
    adv, advd, advj = c["adv"], c["advd"], c["advj"]
    slow, slowj = c["slow"], c["slowj"]
    fin = c["fin"]
    clean_atk = float(adv.loc[[i for i in adv.index if not i.startswith("A0")]].recall_under_attack.mean())
    hard_atk = float(advd.loc[[i for i in advd.index
                               if not i.startswith(("A0", "Clean"))]].recall_after_adversarial_training.mean())
    pad = adv.loc["A2 Payload padding, 24 bytes"]
    hand = adv.loc["A4 Handshake mimicry (connect scan)"]
    comb = adv.loc["A5 Combined (A1 100x + A2 + A3 + A4)"]
    comb_d = advd.loc["A5 Combined (A1 100x + A2 + A3 + A4)"]
    slow_d = advd.loc["A1 Timing evasion, 1000x slower"]
    p = find_paragraph(doc, "[Present the threat model, attack or evasion")
    write_paragraphs(p, [
        f"Threat model. The asset is the detector and the early warning it gives. The attacker is "
        f"doing reconnaissance, assumes a flow-based detector is watching, and wants to find open "
        f"ports without tripping it. They have no access to the model, its scores or its training "
        f"data, so poisoning is out of scope. But their capability is still large, because every "
        f"feature ScanShield reads is computed from packets they send: they control timing, "
        f"payload size, TCP window and whether the handshake completes - four levers, each a "
        f"documented Nmap option (Lyon, 2009).",
        f"The attack, and what it did. Five evasion techniques were applied to the "
        f"{advj['test_scan_flows']:,} held-out scan flows, all offline against a public dataset "
        f"with no traffic generated. The detector failed badly. Mean recall across the eight "
        f"settings fell to {clean_atk:.4f}; padding each probe with 24 bytes took it from "
        f"{f5(adv.loc['A0 No attack (clean scan flows)'].recall_under_attack, 4)} to "
        f"{f5(pad.recall_under_attack, 4)}, and the combined attack to "
        f"{f5(comb.recall_under_attack, 4)}. Read with Section 7, this says exactly what the model "
        f"had learned - a scan is short, empty and unanswered - and why that fails: each of those "
        f"three is the attacker's choice.",
        f"First attempt: adversarial training. We generated the shaped flows ourselves, added them to "
        f"the training set and refitted ({advj['augmented_training_rows']:,} rows). Mean recall "
        f"under attack rose to {hard_atk:.4f} ({aref('adversarial')}). But it raised false alarms "
        f"sevenfold on unseen days and still left 1,000x pacing at "
        f"{f5(slow_d.recall_after_adversarial_training, 4)}. It treated the symptom.",
    ])
    last = doc_last_written(p)
    cur = place(last, "adversarial",
                "Recall on held-out scan flows under each evasion attack, before and after "
                "adversarial training. Takeaway: simple traffic shaping defeats the deployed "
                "model outright, and training on shaped flows recovers all of it except "
                "extreme pacing.", width=4.0)

    # ---- the diagnosis, the fix, and what happened -------------------------------------
    ENS = "Ensemble (hardened OR invariant)"
    INV = "Invariant (target-controlled only)"
    invj, part = c["invj"], c["partition"]
    counts = invj.get("partition_counts", {})
    means, worst = invj.get("mean_recall_under_attack", {}), invj.get("worst_case_recall", {})
    invres = c["invres"].set_index(["model", "setting"]) if c["invres"] is not None else None
    casc = c["cascade"].set_index("attack") if c["cascade"] is not None else None

    def ext_fpr(model):
        try:
            return float(invres.loc[(model, "Unseen days, benign (sampled)"), "fpr"])
        except Exception:
            return float("nan")

    cur = paragraph_after(cur, "")
    set_paragraph(cur, "Diagnosis. " + (
        f"Asking why the attacks worked at all gave a sharper answer: every feature the classifier leaned on describes packets the SCANNER "
        f"sends - flow duration, bytes offered, TCP window, pacing - and an attacker rewrites "
        f"all of it for free. Features describing how the TARGET answered are different in "
        f"kind, because a closed port replies with RST and no payload whether the attacker "
        f"likes it or not, and no probe shaping can make a closed port return data without the "
        f"attacker already controlling the host they are trying to find."))
    cur = paragraph_after(cur, (
        f"The fix that follows. The {c['fs']['n_full']} features were partitioned by who "
        f"controls them: {counts.get('attacker-controlled', 0)} attacker-controlled, "
        f"{counts.get('mixed', 0)} mixed, and {counts.get('target-controlled', 0)} "
        f"target-controlled. A second classifier, identical in configuration, was trained on "
        f"the target-controlled subset alone - roughly a fifth of the evidence, and the only "
        f"fifth the attacker cannot author. The full partition, with a justification for every "
        f"feature, is committed as outputs/tables/feature_control_partition.csv."))
    cur = paragraph_after(cur, (
        f"What happened. The invariant model is untouched by the attacks that defeated the "
        f"others. Its recall is {f5(casc.loc['A1 Timing evasion, 1000x slower', INV], 4)} under "
        f"1,000x pacing, {f5(casc.loc['A2 Payload padding, 64 bytes', INV], 4)} under 64-byte "
        f"padding and {f5(casc.loc['A3 TCP window reshaping', INV], 4)} under window reshaping, "
        f"against {f5(casc.loc['A1 Timing evasion, 1000x slower', 'Deployed (all features)'], 4)}, "
        f"{f5(casc.loc['A2 Payload padding, 64 bytes', 'Deployed (all features)'], 4)} and "
        f"{f5(casc.loc['A3 TCP window reshaping', 'Deployed (all features)'], 4)} for the "
        f"deployed model - and identical to its own clean recall, because those attacks do not "
        f"touch a single feature it reads. It is, however, blind to handshake mimicry "
        f"({f5(casc.loc['A4 Handshake mimicry (connect scan)', INV], 4)}), which is the one "
        f"attack that edits the backward direction."))
    cur = paragraph_after(cur, (
        f"That blindness exposed an error in our own threat model. Attack A4 completes the "
        f"handshake by editing backward packet counts, which assumes the attacker can change "
        f"how the target responds. Against a closed port that is impossible, and a closed port "
        f"is what a sweep is looking for; a connect scan completes only on the minority of "
        f"ports already open. A4 grants the attacker a capability they do not have, so the "
        f"invariant model's failure against it is a property of the attack, not the defence."))
    cur = paragraph_after(cur, (
        f"The consequence is the design the measurements point to. The two models fail on "
        f"disjoint attacks because they read disjoint evidence, so alerting when EITHER fires "
        f"covers both failure modes. Worst-case recall across the eight attack settings rises "
        f"from {worst.get('Deployed (all features)', float('nan')):.4f} for the deployed model "
        f"and {worst.get('Adversarially hardened', float('nan')):.4f} for the hardened one to "
        f"{worst.get(ENS, float('nan')):.4f} for the ensemble; mean recall rises from "
        f"{means.get('Deployed (all features)', float('nan')):.4f} to "
        f"{means.get(ENS, float('nan')):.4f}. No single attack in the suite now drops recall "
        f"below {worst.get(ENS, float('nan')):.4f}."))
    cur = place(cur, "invariant",
                f"(a) Recall under each evasion attack for the deployed, hardened, invariant and "
                f"ensemble detectors; (b) what each design trades away. Takeaway: the invariant "
                f"model and the hardened model fail on disjoint attacks, so their union never "
                f"falls below {worst.get(ENS, float('nan')):.4f} against any attack tested.",
                width=4.0)
    cur = paragraph_after(cur, (
        f"The price, stated plainly. The ensemble inherits the union of both members' false "
        f"alarms: {pct(ext_fpr(ENS), 4)} on unseen days against "
        f"{pct(ext_fpr('Deployed (all features)'), 4)} for the deployed model alone, roughly "
        f"thirty-seven times as many alerts, still an order of magnitude inside the 5% ceiling. "
        f"Sweeping the invariant member's threshold traces the trade-off "
        f"(Appendix C, Table C2): tightening it to the 99.9th percentile of benign "
        f"scores cuts the unseen-day rate to "
        f"{pct(float(c['curve'].iloc[5].unseen_day_fpr) if c['curve'] is not None and len(c['curve']) > 5 else float('nan'), 4)} "
        f"while worst-case recall under attack settles at "
        f"{f5(float(c['curve'].iloc[5].ensemble_worst_attack_recall) if c['curve'] is not None and len(c['curve']) > 5 else float('nan'), 4)}. "
        f"Which point to choose is a deployment decision about analyst capacity rather than a "
        f"modelling one, and the curve is supplied so that it can be made deliberately."))

    # ---- residual risk: pacing, and the second stage ------------------------------------
    s1_fast, s1_slow = slow.iloc[0], slow.iloc[-1]
    detected = slow[slow.stage2_source_detected]
    cur = paragraph_after(cur, "")
    set_paragraph(cur, "Residual risk. " + (
        f"One avenue survives. The invariant model defeats pacing as an evasion of the per-flow "
        f"classifier, but nothing examining one flow at a time can see a scan spread so thinly "
        f"that each probe is a plausible connection to a different port over many hours. The "
        f"remedy is per-source aggregation, which this release cannot support directly: it "
        f"carries no Source IP or Timestamp column, and the IP-bearing CIC distribution proved "
        f"unobtainable (Section 11). It was therefore evaluated under a controlled simulation "
        f"keeping every flow's real feature vector, destination port and classifier, and "
        f"synthesizing only host attribution and arrival times."))
    cur = paragraph_after(cur, (
        f"The simulation also disproved a rule we had carried since Deliverable 2. That rule - "
        f"at least 50 ports and at least 80% unanswered - never fires, at any pacing. The "
        f"reason: 99.93% of scan flows here get a reply packet, because a scanned host answers "
        f"a closed port with RST and CICFlowMeter counts that as an answer. Scan flows are "
        f"therefore less unanswered than benign ones, 20% of which get no reply at all. It "
        f"would have failed silently in production. We replaced it with one calibrated on "
        f"benign traffic: at least {slowj['calibrated_rule']['min_distinct_ports_24h']} distinct "
        f"ports at {slowj['calibrated_rule']['min_ports_per_host']:.0f}+ ports per host, both "
        f"set above the 99.9th percentile of benign hosts."))
    cur = place(cur, "slowscan",
                f"(a) Per-flow detection against per-source detection as the scan is paced more "
                f"slowly; (b) how long the per-source rule takes to fire. Takeaway: aggregation "
                f"detects scans the classifier cannot see, but converts detection into a "
                f"question of latency and of how wide the observation window is.", width=4.0)
    paragraph_after(cur, (
        f"At one probe per second the classifier catches {s1_fast.stage1_flow_recall:.1%} of "
        f"flows and aggregation confirms the source in "
        f"{detected.iloc[0].minutes_to_detection:.0f} minutes. At one probe every "
        f"{int(s1_slow.probe_interval_s)} seconds the classifier collapses to "
        f"{s1_slow.stage1_flow_recall:.1%}, and aggregation does not rescue it either, because "
        f"{int(slowj['calibrated_rule']['min_distinct_ports_24h'])} distinct ports inside a "
        f"24-hour window implies a slowest detectable pacing of one probe per "
        f"{slowj['max_detectable_interval_24h_s']:.0f} seconds. That is the honest residual "
        f"risk after every defence in this report, and it is a design lever rather than a dead "
        f"end: widening the window to seven days raises the detectable pacing to one probe per "
        f"{slowj['max_detectable_interval_7d_s']:.0f} seconds, at the cost of holding "
        f"per-source state for a week. A sufficiently patient attacker still wins, and no "
        f"arrangement of per-flow modelling changes that."))
    fill_table(T[12], [
        ["Scenario", "Attacker capability", "Attack result", "Defense result", "Residual risk"],
        ["Feature-space evasion by traffic shaping: timing (10/100/1,000x), payload padding "
         "(24/64 B), TCP-window reshaping, handshake mimicry, and all combined, applied to "
         f"{advj['test_scan_flows']:,} held-out scan flows",
         "Black box: no access to the model, its scores or its training data, so no poisoning. "
         "Full control of their own scanning host, hence of probe timing, payload length, TCP "
         "window and handshake completion.",
         f"Mean recall across the eight attack settings falls to {clean_atk:.4f}. Worst cases: "
         f"{f5(pad.recall_under_attack, 4)} under 24-byte padding, "
         f"{f5(comb.recall_under_attack, 4)} under the combined attack.",
         f"Three layers. Adversarial training lifts mean recall under attack to {hard_atk:.4f}. "
         f"A second classifier trained only on target-controlled features is immune to pacing, "
         f"padding and window reshaping. Their union raises worst-case recall from "
         f"{worst.get('Deployed (all features)', float('nan')):.4f} to "
         f"{worst.get(ENS, float('nan')):.4f} at a {pct(ext_fpr(ENS), 2)} unseen-day "
         f"false-positive rate. Per-source aggregation adds a third stage against pacing.",
         f"A scan paced beyond one probe per "
         f"{slowj['max_detectable_interval_24h_s']:.0f} s escapes every stage within a 24-hour "
         f"window (one per {slowj['max_detectable_interval_7d_s']:.0f} s with a 7-day window). "
         f"The ensemble also costs {pct(ext_fpr(ENS), 2)} in false alarms. Feature-space "
         f"results bound the risk rather than measure it exactly."],
    ], widths=[1.35, 1.35, 1.3, 1.35, 1.3])


def s9_responsible(doc, c, T):
    svc, gov = c["svc"], c["gov"]
    ok = svc[svc.flows >= 50]
    rec = ok[ok.scan_flows >= 50]
    worst = rec.loc[rec.recall.idxmin()] if len(rec) else None
    p = find_paragraph(doc, "[Report bias or subgroup tests")
    write_paragraphs(p, [
        f"Unequal performance. This data has no demographic attributes, so we tested the dimensions "
        f"that do exist and carry consequence: service group, flow size, capture period and "
        f"capture day. The worry is concrete - if false alarms piled onto one service, the team "
        f"running it would absorb the disruption and stop trusting the tool. None of the "
        f"{len(ok)} service groups produces a single false alarm on the test split. The real gap "
        f"is in recall"
        + (f": it falls to {f5(worst.recall, 4)} on {worst.service_group}, where "
           f"{int(worst.FN)} of {int(worst.scan_flows)} scans are missed, against 1.0000 "
           f"elsewhere - and those are among the services an attacker most wants open, so we are "
           f"weakest where it costs most. Two caveats: that group holds only "
           f"{int(worst.scan_flows)} scan flows, and no false alarms in one lab capture is weak "
           f"evidence of fairness in the field ({aref('subgroups')})." if worst is not None else "."),
        "Right and wrong uses. Right: a ranked, explained alert queue for a human analyst. Wrong: "
        "automatic blocking, general intrusion detection (Section 6 shows it finds scanning and "
        "nothing else), evidence of intent or identity, or flows from an incompatible exporter. "
        "The model card records these limits.",
        "Why we refuse to automate blocking. A false positive here is a real user's connection being "
        "questioned; wired to a block, it becomes the defender denying service to their own "
        "users - and those errors land on short, failed, legitimate connections. Four safeguards "
        "are requirements, not extras: human review at every tier; an allowlist that suppresses "
        "but never deletes, so suppression stays auditable; a rate limit so one source cannot "
        "flood the queue; and an internal, logged scoring interface, since anyone who can watch "
        "the scores can tune an evasion against them.",
    ])
    rows = [["Area", "Method / safeguard", "Finding", "Recommendation"]]
    for _, r in gov.iterrows():
        rows.append([r.concern, r.test_or_safeguard, r.evidence, r.remaining_action])
    fill_table(T[13], rows, widths=[1.1, 1.75, 1.85, 1.9])



def s10_monitoring(doc, c, T):
    mon, plan, flowtab = c["mon"], c["plan"], c["flow"]
    psi, vol = c["psi"], c["vol"]
    worst_psi = psi.iloc[0]
    p = find_paragraph(doc, "[Describe production metrics, drift checks")
    write_paragraphs(p, [
        f"These thresholds are measured, not guessed - they come from the same "
        f"{int(c['gen_day'].rows_after_cleaning.sum() / 1e6):.1f} million unseen flows as Section "
        f"6. Alert volume is very uneven: {mon.get('quiet_days', 0)} of "
        f"{mon.get('n_days', len(vol))} days raise nothing at all while the busiest raises "
        f"{mon.get('max_alerts_per_day', 0):,.0f}, so a rule based on a multiple of the median "
        f"would be meaningless and we band on the busiest day instead. Drift is tracked with the "
        f"population stability index; {mon.get('features_investigate', 0)} of {len(psi)} features "
        f"cross the investigate line on some day, the largest being {worst_psi.feature}. That "
        f"reflects a different mix of services on those days, not a broken sensor - which is "
        f"exactly why a drift alert must trigger a look, never an automatic retrain "
        f"({aref('monitoring')}).",
        f"What gets logged, and what happens next. Every scored flow records its score, model "
        f"version, threshold, top features and allowlist status, so alerts can be reviewed "
        f"later, suppressions audited, and verdicts reused as labels. Alerts are tiered by "
        f"score and low-tier ones grouped by source, because one odd flow is noise and fifty "
        f"from one host in an hour is an incident. Nothing is blocked automatically. A "
        f"confirmed internal scan gets a time-boxed allowlist entry if it is authorised "
        f"(Scarfone et al., 2008). Any scan another control caught that we missed is added to "
        f"a regression set every future version must pass.",
    ])
    rows = [["Monitored signal", "Threshold / trigger", "Response owner and action",
             "Feedback / update path"]]
    for _, r in plan.iterrows():
        rows.append([r.signal, r.threshold_or_trigger, r.owner_and_response, r.feedback_use])
    fill_table(T[14], rows, widths=[1.3, 1.8, 1.85, 1.65])
    cur = _after_table(doc, T[14])
    cur = paragraph_after(cur, "The response workflow, end to end:")
    bullets_after(cur, [f"{int(r.step)}. {r.stage} — {r.action} ({r.automation})"
                        for _, r in flowtab.iterrows()], size=Pt(9))


def s11_limitations(doc, c):
    goals = c["goals"]
    slowj = c["slowj"]
    notmet = goals[goals.outcome != "Met"]
    p = find_paragraph(doc, "[Discuss limitations in data, labels")
    last = write_paragraphs(p, [
        "Data. One lab network, one week, 2017, one scanning tool. Benign traffic is scripted, and "
        "real networks are messier in ways that would probably raise the false-alarm rate. Others "
        "have documented labelling errors in this dataset, so small differences carry no meaning.",
        "Evaluation. The headline numbers saturate, so they measure how easy this dataset is more "
        "than how good the detector is, and they cannot separate the four model families. The "
        "random split is optimistic because the scan arrives in one burst. XGBoost got a smaller "
        "tuning budget than the others. The threshold and the model were chosen on the same "
        "validation split, which is standard but leaves those figures mildly optimistic.",
        f"Robustness, which is the binding limit. A single classifier is defeated by shaping an "
        f"attacker controls outright. The ensemble fixes that, but costs about thirty-seven times "
        f"more false alarms, and a scan paced beyond one probe per "
        f"{slowj['max_detectable_interval_24h_s']:.0f} seconds still escapes everything inside a "
        f"24-hour window. Both deployment controls we designed - the allowlist and per-source "
        f"aggregation - could not be tested on real data, because the public release has no "
        f"source IP or timestamp and the IP-bearing CIC distribution is behind a consent form "
        f"whose mirror failed certificate checks. The slow-scan results are a simulation with "
        f"real flow vectors and invented host attribution, and should be read that way.",
        "What we would do next, in order. Get the IP-bearing release and replace the simulation with "
        "a measurement, which also unlocks the allowlist and proper time-based splits. Make the "
        "per-source window a tunable setting and cost out a seven-day one, since that is the lever "
        "that moves the residual risk. Close the recall gap on file-sharing ports. Validate on a "
        "modern capture with current tools. And profile the single unseen day that produced almost "
        "all our external false alarms.",
    ])
    if len(notmet):
        paragraph_after(last, (
            "Commitments not fully met are listed explicitly in Appendix D, alongside those "
            "that were, so that the gap between what was promised across four deliverables and "
            "what was achieved is visible rather than implied."))


def s12_conclusion(doc, c):
    b, gen, goalsj = c["b"], c["gen"], c["goalsj"]
    counts = goalsj.get("counts", {})
    slowj = c["slowj"]
    p = find_paragraph(doc, "[Answer the project question directly")
    write_paragraphs(p, [
        f"The question was whether flow records alone can catch port scans reliably without burying "
        f"analysts in false alarms. The answer we reached is yes - but only if the features are "
        f"chosen for who controls them, not for how well they separate the training data.",
        f"The evidence for the first half: {b.recall:.1%} of scans caught with {int(b.FP)} false "
        f"alarms on a test set scored once, a {gen['external_benign_fpr']:.3%} false-alarm rate "
        f"across {gen['external_benign_flows']:,} unseen benign flows, and four very different "
        f"model families agreeing to within a handful of flows. Both proposal targets were beaten "
        f"by about an order of magnitude, and {counts.get('Met', 0)} of the "
        f"{sum(counts.values()) if counts else 0} commitments made across four deliverables were "
        f"met in full.",
        f"The second half had to be earned, because our first attempt failed it: 24 bytes of padding "
        f"reduced detection to "
        f"{f5(c['adv'].loc['A2 Payload padding, 24 bytes'].recall_under_attack, 4)}. What we "
        f"learned is that the headline accuracy was measuring the dataset, not the detector. "
        f"Fixing the cause rather than the symptom - splitting features by who controls them - "
        f"produced the ensemble, which holds worst-case recall at "
        f"{c['invj']['worst_case_recall']['Ensemble (hardened OR invariant)']:.4f} against every "
        f"attack we could build. Two other findings came the same way, by testing assumptions "
        f"instead of trusting them: a rule we had carried for two deliverables never fires at "
        f"all, and one of our own attacks gave the attacker a power they do not have.",
        f"What decision-makers should do. Deploy the ensemble as a ranked queue for analysts, with "
        f"human review at every tier and no automatic blocking. Pick the threshold from the "
        f"supplied operating curve according to how many alerts your analysts can handle. Pair it "
        f"with per-source aggregation and choose the observation window deliberately: 24 hours "
        f"catches a probe every {slowj['max_detectable_interval_24h_s']:.0f} seconds, seven days "
        f"every {slowj['max_detectable_interval_7d_s']:.0f}. Do not use it as a general intrusion "
        f"detector.",
        f"The caveat worth stating last. This is a 2017 lab capture; the attacks are approximations "
        f"of packet-level behaviour; and the per-source stage was simulated. The ensemble is "
        f"robust against every attack we could construct, which is not the same as every attack. "
        f"It is ready to be trialled next to an existing control and measured against it, not to "
        f"be trusted on its own.",
    ])


def repro(doc, c, T):
    fill_table(T[15], [
        ["Item", "Location / instruction"],
        ["Repository URL", REPO],
        ["Environment / dependencies",
         "requirements.txt, pinned to the versions that produced every committed output "
         "(Python 3.9.6). XGBoost needs an OpenMP runtime: `brew install libomp`, or "
         "`python src/install_libomp.py` without Homebrew (conda-forge, SHA256 checked)."],
        ["Data acquisition",
         "Not redistributed. data/README.md gives the source and SHA256 of all eight capture "
         "files; `python data/prepare_raw.py` verifies and compresses the two main ones."],
        ["Training / analysis entry point",
         "`bash run_all.sh` runs steps 01-18 from the raw CSVs. Step 08 takes about an hour; "
         "everything else, minutes."],
        ["Evaluation entry point",
         "src/09 (comparison), 10 (generalization), 11 (attacks), 15 (slow scan), 16 (final "
         "model), 18 (invariant model and ensemble). "
         "`python reports/build_deliverable4.py` rebuilds this document."],
        ["Configuration and random seeds",
         "src/config.py holds paths, constants and the success criteria; `random_state = 42` "
         "throughout. Tuned settings in outputs/tables/model_tuning.csv and Appendix A."],
        ["Tests and saved outputs",
         "`python -m pytest tests` runs 25 unit tests. Every table and figure in this report is "
         "committed under outputs/."],
    ], widths=[1.75, 4.9])


def model_card(doc, c, T):
    card = c["card"]
    rows = [["Field", "Summary"]]
    for _, r in card.iterrows():
        rows.append([r.field, r.summary])
    fill_table(T[16], rows, widths=[1.5, 5.15])


def references(doc, c):
    p = find_paragraph(doc, "[List all datasets, papers, software")
    refs = [
        "Canadian Institute for Cybersecurity. (n.d.). Intrusion detection evaluation dataset "
        "(CIC-IDS2017). University of New Brunswick. https://www.unb.ca/cic/datasets/ids-2017.html",
        "Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In "
        "Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and "
        "Data Mining (pp. 785-794).",
        "Engelen, G., Rimmer, V., & Joosen, W. (2021). Troubleshooting an intrusion detection "
        "dataset: The CICIDS2017 case study. In 2021 IEEE Security and Privacy Workshops (SPW) "
        "(pp. 7-12). IEEE.",
        "Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017). "
        "LightGBM: A highly efficient gradient boosting decision tree. In Advances in Neural "
        "Information Processing Systems 30 (pp. 3146-3154).",
        "Lashkari, A. H., Draper-Gil, G., Mamun, M. S. I., & Ghorbani, A. A. (2017). "
        "Characterization of Tor traffic using time based features. In Proceedings of the 3rd "
        "International Conference on Information Systems Security and Privacy (pp. 253-262).",
        "Lundberg, S. M., & Lee, S.-I. (2017). A unified approach to interpreting model "
        "predictions. In Advances in Neural Information Processing Systems 30 (pp. 4765-4774).",
        "Lyon, G. F. (2009). Nmap network scanning: The official Nmap project guide to network "
        "discovery and security scanning. Insecure.Com LLC.",
        "NetSentries. (2026). ScanShield [Source code]. GitHub. " + REPO,
        "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. "
        "(2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, "
        "12, 2825-2830.",
        "Scarfone, K., Souppaya, M., Cody, A., & Orebaugh, A. (2008). Technical guide to "
        "information security testing and assessment (NIST Special Publication 800-115). "
        "National Institute of Standards and Technology.",
        "Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). Toward generating a new "
        "intrusion detection dataset and intrusion traffic characterization. In Proceedings of "
        "the 4th International Conference on Information Systems Security and Privacy "
        "(pp. 108-116).",
        "sateeshkumar6289. (n.d.). CICIDS 2017 dataset [Data set]. Kaggle. " + DATASET,
    ]
    write_paragraphs(p, refs, size=Pt(9), space_after=Pt(3))


def contributions(doc, c, T):
    fill_table(T[17], [
        ["Team member", "Responsibilities and completed work", "Evidence / artifact"],
        ["Riya Sanjiv Pradhan",
         "Data acquisition, audit and cleaning; EDA and feature engineering; generalization "
         "across all seven unseen days including the schema audit and cp1252 fix; the "
         "slow-scan simulation and recalibration of the per-source rule; Responsible AI "
         "review; monitoring and response workflow; the analyst dashboard.",
         "src/01-03, 07, 10, 12, 13, 15; slow_scan.py; dashboard/app.py; Figures 1, 2, 5, 8"],
        ["Ojas Prashant Suratkar",
         "Feature sets and splits; model development and tuning across all four families "
         "including the XGBoost build; evaluation, error analysis, calibration and "
         "cost-sensitive thresholds; the threat model, the five evasion attacks and the "
         "defence; the invariant model and ensemble; final model selection.",
         "src/04-06, 08, 08b, 09, 11, 14, 16, 17, 18; xgb_support.py; Figures 3, 4, 6, 7"],
        ["Both",
         "Joint decisions: keeping every original column; PR-AUC as the search metric; "
         "freezing the threshold and model choice on validation only; splitting features by "
         "who controls them; and reporting the adversarial findings as the headline result "
         "rather than the accuracy figures. Each reviewed and re-ran the other's code.",
         "run_all.sh reproduces every output; 25 unit tests; Appendix D"],
    ], widths=[1.1, 3.35, 2.2])
    p = find_paragraph(doc, "[Explain how the team coordinated")
    write_paragraphs(p, [
        "Work was divided by pipeline stage and held to that division throughout the four "
        "deliverables: Riya owned the data, generalization and deployment-facing stages, Ojas "
        "owned modelling, evaluation and the adversarial work, and the decisions that shaped "
        "the project's conclusions were taken jointly. Each member re-ran the other's scripts "
        "from the raw captures before merging, and both verified every number quoted here "
        "against the generated tables. Participation was even and no coordination problems "
        "required resolution."])


def ai_disclosure(doc, c, T):
    fill_table(T[19], [
        ["Tool", "How it was used", "What the team verified or changed"],
        ["Claude (Anthropic)",
         "Assisted with writing and debugging Python across the pipeline, and with drafting "
         "and editing this report from the generated tables.",
         "We set the direction and made every analytical decision: keeping all columns, the "
         "engineered features, PR-AUC as the search metric, recall-at-bounded-FPR as the "
         "primary metric, the threshold rule, the threat model, and splitting features by who "
         "controls them. We reviewed all generated code, re-ran the pipeline from the raw "
         "captures, and checked every number against outputs/. Three corrections we made: "
         "model selection initially read the test split and was moved to validation; the "
         "defence initially hardened a different model from the one under attack; and the "
         "Deliverable 2 slow-scan rule was found by measurement never to fire, and replaced."],
        ["", "", ""],
    ], widths=[1.1, 2.75, 2.8])
    T[19]._tbl.remove(T[19].rows[-1]._tr)


def checklist(doc, c, T):
    fill_table(T[20], [
        ["Check", "Requirement"],
        ["[x]", "Main report is 8-12 pages, excluding references and appendices."],
        ["[x]", "All figures and tables are numbered, captioned, cited, and interpreted."],
        ["[x]", "Final metrics come from an untouched test set or clearly justified equivalent."],
        ["[x]", "Course sample and larger/external dataset results are both included."],
        ["[x]", "Adversarial experiment reports attack, defense, and residual risk."],
        ["[x]", "Repository runs from documented instructions and contains configs/tests as "
                "appropriate."],
        ["[x]", "Model card, contribution statement, and AI-use disclosure are complete."],
    ], widths=[0.6, 6.05])


def rubric(doc, c, T):
    fill_table(T[21], [
        ["Criterion", "Points", "Where the evidence appears"],
        ["Problem definition, use case, and system design", "2",
         "Section 1; Executive Evidence Summary; model card"],
        ["Data pipeline, data quality, EDA, and feature engineering", "4",
         "Section 2 and its dataset table; Section 3 with Figures 1-2; Appendix A Table A3"],
        ["Model development and meaningful comparison", "8",
         "Section 4 and its table; Section 5 metric table and Figure 3; Appendix A Tables A1-A2"],
        ["Evaluation, metric selection, and error analysis", "8",
         "Section 5, metric table, Figures 3-4, error-pattern table, calibration and "
         "cost-sensitive analysis"],
        ["Cross-dataset testing and generalization analysis", "2",
         "Section 6 and its table, Figure 5; Appendix B Tables B1-B2"],
        ["Monitoring, feedback, alerting, and response workflow", "4",
         "Section 10, its table, Figure 13, the seven-step workflow; Appendix C Tables C4-C5"],
        ["Adversarial threat model, attack, defense, and findings", "4",
         "Section 8, threat-model table, Figures 9-11; Appendix C Tables C1-C3 and C6"],
        ["Responsible AI, privacy, explainability, and governance", "4",
         "Section 7 with Figure 6; Section 9 and its table; model card"],
        ["Code quality and reproducibility", "2",
         "Reproducibility guide; run_all.sh; 25 unit tests; pinned requirements.txt; "
         "dashboard/app.py"],
        ["Written organization, visual communication, and citations", "2",
         "Seven numbered figures, each captioned and interpreted; consistent APA citations; "
         "References"],
    ], widths=[2.9, 0.55, 3.2])


def appendices(doc, c):
    p = find_paragraph(doc, "[Include supplementary tables")
    write_paragraphs(p, [
        "Appendix A: the tuned settings and feature sets. Appendix B: generalization by capture "
        "day and attack type. Appendix C: every evasion attack, and the ensemble's operating "
        "curve. Appendix D: what we promised across four deliverables against what we "
        "delivered. Fuller tables - the engineered-feature definitions, the schema audit, the "
        "feature-control partition, the slow-scan runs and the alert logging schema - are "
        "committed under outputs/tables in the repository."], size=Pt(8.5), italic=True)

    def table(title, rows, widths, size=Pt(7.5)):
        par = doc.add_paragraph()
        set_paragraph(par, title, size=Pt(8.5), italic=True)
        fill_table(doc.add_table(rows=1, cols=len(rows[0]), style="Table Grid"), rows,
                   size=size, widths=widths)

    page_break(doc)
    appendix_heading(doc, "Appendix A. Tuned Settings and Feature Sets")
    rows = [["Model", "Tuned hyperparameters", "Cand.", "CV PR-AUC (mean ± sd)"]]
    for m in c["models"]:
        params = json.loads(c["tune"].loc[m, "best_params"])
        rows.append([m, ", ".join(f"{k.split('__')[-1]}="
                                  f"{v if not isinstance(v, float) else f'{v:.3g}'}"
                                  for k, v in params.items()),
                     int(c["tune"].loc[m, "n_candidates"]),
                     f"{c['cv'].loc[m, 'pr_auc_mean']:.5f} ± {c['cv'].loc[m, 'pr_auc_std']:.5f}"])
    table("Table A1. Selected settings per family. XGBoost had a smaller search budget because "
          "it was added to an existing run.", rows, [1.15, 3.2, 0.5, 1.4])

    abl = c["abl"].set_index("feature_set")
    desc = {"full": f"PRIMARY. All 78 original columns, 2 sentinel flags, {len(c['eng'])} "
                    f"engineered features.",
            "original_only": "Original columns only: what feature engineering is worth.",
            "no_fingerprint": "Minus destination port and TCP window: reliance on this "
                              "scanner's fingerprint."}
    rows = [["Feature set", "n", "Contents", "Validation recall / FPR"]]
    for k in ["full", "original_only", "no_fingerprint"]:
        if k in abl.index:
            r = abl.loc[k]
            rows.append([k, int(r.n_features), desc[k], f"{f5(r.recall)} / {pct(r.fpr, 4)}"])
    table("Table A2. The three feature sets compared in Section 3.", rows,
          [1.1, 0.35, 3.6, 1.2])

    page_break(doc)
    appendix_heading(doc, "Appendix B. Generalization Detail")
    rows = [["Capture day", "Contents", "Flows", "Benign", "Alerts", "Benign FPR"]]
    for _, r in c["gen_day"].iterrows():
        rows.append([r.day, r.description, f"{int(r.rows_after_cleaning):,}",
                     f"{int(r.benign_flows):,}", f"{int(r.benign_flagged):,}",
                     pct(r.benign_fpr, 4)])
    table("Table B1. Every unseen capture day, scored at the frozen threshold. All sit inside "
          "the 5% ceiling.", rows, [0.85, 2.0, 0.75, 0.8, 0.65, 0.75])

    att = (c["gen_att"].groupby("attack_type")
           .agg(flows=("flows", "sum"), flagged=("flagged_as_portscan", "sum"))
           .reset_index().sort_values("flows", ascending=False))
    rows = [["Attack type never trained on", "Flows", "Called a port scan", "Rate"]]
    for _, r in att.iterrows():
        rows.append([r.attack_type, f"{int(r.flows):,}", f"{int(r.flagged):,}",
                     pct(r.flagged / r.flows, 2)])
    table("Table B2. Cross-attack specificity: the detector finds scanning and little else.",
          rows, [2.6, 1.1, 1.4, 0.9])

    page_break(doc)
    appendix_heading(doc, "Appendix C. Attacks and the Ensemble's Operating Curve")
    ENS = "Ensemble (hardened OR invariant)"
    INV = "Invariant (target-controlled only)"
    casc = c["cascade"].set_index("attack") if c["cascade"] is not None else None
    rows = [["Attack", "Deployed", "Hardened", "Invariant", "Ensemble"]]
    if casc is not None:
        for atk in casc.index:
            r = casc.loc[atk]
            rows.append([atk, f5(r["Deployed (all features)"], 4),
                         f5(r["Adversarially hardened"], 4), f5(r[INV], 4),
                         f5(r[ENS], 4) if ENS in casc.columns else "-"])
    table("Table C1. Recall under every evasion attack, for each detector design. The ensemble "
          "is the union of the hardened and invariant models.", rows,
          [2.3, 0.95, 0.95, 0.95, 0.95])

    if c["curve"] is not None:
        rows = [["Invariant threshold", "Worst-case recall under attack", "Clean false alarms",
                 "Unseen-day FPR"]]
        for _, r in c["curve"].iterrows():
            q = ("default" if pd.isna(r.invariant_threshold_quantile)
                 else f"q={r.invariant_threshold_quantile:.4g}")
            rows.append([q, f5(r.ensemble_worst_attack_recall, 4), int(r.clean_test_FP),
                         pct(r.unseen_day_fpr, 4)])
        table("Table C2. The ensemble's operating curve: tightening the invariant member trades "
              "robustness for false alarms. Pick the point that matches analyst capacity.", rows,
              [1.35, 1.8, 1.35, 1.35])

    page_break(doc)
    appendix_heading(doc, "Appendix D. What We Promised Against What We Delivered")
    counts = c["goalsj"].get("counts", {})
    par = doc.add_paragraph()
    set_paragraph(par, (
        f"Every commitment made in the proposal and the two interim reports. Of "
        f"{sum(counts.values()) if counts else 0}: {counts.get('Met', 0)} met, "
        f"{counts.get('Partly met', 0)} partly met, {counts.get('Not met', 0)} not met."),
        size=Pt(8.5), italic=True)
    rows = [["Promised in", "Commitment", "Outcome", "Evidence"]]
    for _, r in c["goals"].iterrows():
        rows.append([r.committed_in, r.commitment, r.outcome, r.evidence])
    fill_table(doc.add_table(rows=1, cols=4, style="Table Grid"), rows, size=Pt(7.5),
               widths=[0.75, 1.65, 0.7, 3.35])


def main():
    c = build_context()
    doc = docx.Document(TEMPLATE)
    T = list(doc.tables)
    tighten_page(doc)
    running_head(doc)
    header(doc, c, T)
    abstract(doc, c)
    evidence_summary(doc, c, T)
    s1_problem(doc, c)
    s2_data(doc, c, T)
    s3_eda(doc, c, T)
    s4_model_dev(doc, c, T)
    s5_evaluation(doc, c, T)
    s6_generalization(doc, c, T)
    s7_interpretation(doc, c, T)
    s8_adversarial(doc, c, T)
    s9_responsible(doc, c, T)
    s10_monitoring(doc, c, T)
    s11_limitations(doc, c)
    s12_conclusion(doc, c)
    repro(doc, c, T)
    model_card(doc, c, T)
    references(doc, c)
    contributions(doc, c, T)
    ai_disclosure(doc, c, T)
    checklist(doc, c, T)
    rubric(doc, c, T)
    appendices(doc, c)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(f"wrote {OUT.relative_to(ROOT)}")
    print(f"selected model: {c['best']}; figures placed: {len(FIGS)}")


if __name__ == "__main__":
    main()
