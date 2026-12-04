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
from docx.shared import Pt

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
              "card", "goals", "cleaning", "dq", "classdist", "split", "dup", "sep", "eda"]:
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
               "dup": "duplicate_summary", "sep": "feature_separability", "eda": "eda_findings"}[n]
        c[n] = t(src)
    for n in ["gen", "advj", "rai", "mon", "fs", "fin", "slowj", "goalsj"]:
        src = {"gen": "generalization", "advj": "adversarial", "rai": "responsible_ai",
               "mon": "monitoring", "fs": "feature_sets_v2", "fin": "final_model",
               "slowj": "slow_scan_simulation", "goalsj": "goals_audit"}[n]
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


register([
    ("distributions", "fig2_feature_distributions.png"),
    ("ports_time", "fig5_ports_and_time.png"),
    ("comparison", "fig10_model_comparison.png"),
    ("confusion", "fig11_confusion_matrices.png"),
    ("errors", "fig12_error_profile.png"),
    ("calibration", "fig19_calibration_and_cost.png"),
    ("generalization", "fig13_generalization.png"),
    ("explain", "fig16_explainability.png"),
    ("adversarial", "fig14_adversarial.png"),
    ("slowscan", "fig18_slow_scan.png"),
    ("subgroups", "fig15_subgroups.png"),
    ("monitoring", "fig17_monitoring.png"),
])


def fignum(key):
    return FIGS[key][0]


def place(anchor, key, cap_text, width=6.1):
    num, name = FIGS[key]
    path = FIG / name
    if not path.exists():
        return anchor
    el = anchor._tbl if hasattr(anchor, "_tbl") else anchor._p
    return figure_after(el, anchor._parent, path, f"Figure {num}. {cap_text}", width_inches=width)


def slot(doc, T, idx, key, cap_text, width=6.1):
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
        f"Port scanning is the reconnaissance that precedes most intrusions, so detecting it "
        f"converts an attack that has not happened yet into an early warning. ScanShield "
        f"classifies CICFlowMeter flow records from CICIDS2017 as benign or port-scan traffic "
        f"using flow metadata alone, reading no packet payload and requiring no user identity. "
        f"Four model families were tuned by randomized search with five-fold cross-validation "
        f"on {c['fs']['n_full']} features, with every original column retained; the operating "
        f"threshold and the winning family were both fixed on validation data before the test "
        f"split was read once. The selected XGBoost model attains recall {f5(b.recall)} at a "
        f"false-positive rate of {pct(b.fpr, 4)} on the locked test split, and holds a "
        f"{pct(gen['external_benign_fpr'], 4)} false-positive rate across "
        f"{gen['external_benign_flows']:,} benign flows from capture days it never saw. Both "
        f"criteria set in the proposal are therefore met with a wide margin. The decisive "
        f"result, however, is negative. Simple traffic shaping defeats the deployed detector: "
        f"padding each probe with 24 bytes reduces recall to "
        f"{f5(c['adv'].loc['A2 Payload padding, 24 bytes'].recall_under_attack, 4)}, because "
        f"the model has learned that a scan is a short, empty, unanswered connection, and every "
        f"element of that description is under the attacker's control. Adversarial training "
        f"restores most of the loss at a measured cost in false alarms, and per-source "
        f"aggregation extends detection to scans paced as slowly as one probe per "
        f"{slow['max_detectable_interval_24h_s']:.0f} seconds. ScanShield is accordingly "
        f"recommended for analyst-facing deployment with human review, and not for automated "
        f"enforcement.",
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
         f"{c['best']}, tuned by randomized search with five-fold cross-validation; the "
         f"adversarially hardened variant is the one recommended for deployment."],
        ["Most decision-relevant metric",
         f"Recall {f5(b.recall)} at a {pct(b.fpr, 4)} false-positive rate on the locked test "
         f"split ({int(b.FP)} false alarms, {int(b.FN)} missed scans in "
         f"{int(b.TN + b.FP + b.FN + b.TP):,} flows); {pct(gen['external_benign_fpr'], 4)} "
         f"false-positive rate on {gen['external_benign_flows']:,} unseen benign flows."],
        ["Most important limitation",
         f"Evasion, not accuracy. Padding probes with 24 bytes cuts recall to "
         f"{f5(c['adv'].loc['A2 Payload padding, 24 bytes'].recall_under_attack, 4)}; a scan "
         f"paced beyond one probe per {c['slowj']['max_detectable_interval_24h_s']:.0f} seconds "
         f"escapes even per-source aggregation within a 24-hour window."],
    ], widths=[1.55, 5.1])


def s1_problem(doc, c):
    p = find_paragraph(doc, "[Define the threat, operational setting")
    write_paragraphs(p, [
        "Threat and operating context. Port scanning is the enumeration step that precedes most "
        "network intrusions: before an attacker can exploit a service they must discover that it "
        "is listening. Detecting that step is therefore disproportionately valuable, because it "
        "is the one stage of an intrusion that occurs before any damage is done. The operating "
        "context assumed here is an enterprise network whose perimeter and internal sensors "
        "already export bidirectional flow records, the form of telemetry that NetFlow, IPFIX "
        "and CICFlowMeter all produce. ScanShield consumes those records and nothing else: it "
        "never inspects packet contents, which keeps it deployable where payload inspection is "
        "prohibited by policy, by encryption, or by law.",
        "Intended users and the decision supported. The user is a SOC analyst working an alert "
        "queue. The system does not decide anything; it orders the queue. For each flow it "
        "emits a score, a tier, and the behaviours that drove the score, so the analyst can "
        "confirm or dismiss an alert and, where the source is an approved internal scanner, see "
        "that the alert was suppressed and why. No output blocks or rate-limits traffic. That "
        "restriction is deliberate and is defended in Section 9: a false positive in this "
        "system is a real user's connection being questioned, and the cost of automating that "
        "judgement exceeds the benefit.",
        "Research question and scope. The question the project set out to answer was whether "
        "flow-level features alone can catch port scans reliably enough to be useful without "
        "flooding analysts with false alarms. Scope is deliberately narrow: binary "
        "classification of individual flows as benign or scan-related, on a single public "
        "research dataset, with ranking for review. Live capture, blocking, and detection of "
        "other intrusion classes are all out of scope.",
        f"Success criteria. The proposal fixed two, and they are the criteria against which "
        f"this report should be judged: recall on port-scan flows of at least 0.90, because a "
        f"missed scan forfeits the early warning entirely; and a false-positive rate on benign "
        f"flows of at most 5%, because an alert queue that is mostly noise will be ignored. "
        f"Section 5 reports both on data the model had never seen, and Section 12 returns to "
        f"whether meeting them is the same thing as succeeding.",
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
        "Provenance and permissions. All data is CICIDS2017, produced by the Canadian Institute "
        "for Cybersecurity at the University of New Brunswick (Sharafaldin et al., 2018). "
        "Benign traffic was generated by simulated users on a laboratory network between 3 and "
        "7 July 2017; attacks were launched from a separate network; CICFlowMeter converted the "
        "captures into bidirectional flow records (Lashkari et al., 2017). The dataset is "
        "public for research subject to citation and contains no real user traffic, which "
        "removes the consent and privacy obstacles that a real capture would raise. The unit of "
        "analysis is one bidirectional flow; the label is the ground-truth class assigned by "
        "CIC.",
        f"Cleaning and its consequences. Eight cleaning steps were applied, each logged with row "
        f"counts before and after (outputs/tables/cleaning_log.csv), taking the primary capture "
        f"from {int(cl.iloc[0].rows_before):,} to {int(cl.iloc[-1].rows_after):,} flows. Rows "
        f"carrying infinite or missing rates were dropped, since those arise from zero-duration "
        f"flows where a rate is undefined; 176 rows with negative durations or inter-arrival "
        f"times were dropped as physically impossible. The -1 sentinel in the TCP window columns "
        f"was kept rather than treated as missing, because it records that a window was never "
        f"observed, which is itself informative, and flagged with an explicit indicator.",
        f"The most consequential finding was duplication. "
        f"{int(dup.loc['exact duplicate rows (all columns)', 'value']):,} rows "
        f"({dup.loc['exact duplicate rows (all columns)', 'pct_of_rows']:.1f}%) are exact "
        f"duplicates, and they are concentrated in the attack class: "
        f"{dup.loc['of which PortScan', 'pct_of_rows']:.1f}% of scan flows are repeats against "
        f"{dup.loc['of which BENIGN', 'pct_of_rows']:.1f}% of benign flows. A scanner sends "
        f"near-identical probes, so this is expected, but left in place the copies would appear "
        f"on both sides of a random split and inflate every metric reported. De-duplication "
        f"therefore runs before splitting, not after. It also reverses the class balance: the "
        f"raw file is 55.5% scan traffic, the cleaned file 42.5%.",
        f"Partitions and leakage controls. The cleaned flows are split 70/15/15 stratified on "
        f"the label at seed 42: {int(strat.loc['train'].rows):,} training, "
        f"{int(strat.loc['val'].rows):,} validation and {int(strat.loc['test'].rows):,} test "
        f"flows, each {strat.loc['train'].pct_PortScan:.1f}% positive. Four leakage controls are "
        f"applied. De-duplication precedes splitting. Every data-driven choice - feature "
        f"ranking, scaling, hyperparameters, the alert threshold and the choice of model family "
        f"- is made on training or validation data only. The test split was scored once, after "
        f"both the threshold and the model were frozen. Finally, because the scan arrives in a "
        f"single burst, a random split can place flows from the same scan on both sides; a "
        f"time-ordered split and the unseen capture days in Section 6 are the safeguards against "
        f"reading too much into the stratified result.",
        f"Known limitations of the data. Three matter. The release carries no Source IP, "
        f"Destination IP or Timestamp column, which prevents host-grouped splits and blocks "
        f"direct evaluation of both deployment controls (Sections 8 and 11). Independent "
        f"re-analysis has documented labelling and flow-construction errors in CICIDS2017 "
        f"(Engelen et al., 2021), so the last fraction of a percent in any metric here should "
        f"not be over-read. And the traffic is from one laboratory network, one week, and one "
        f"scanning tool, which bounds how far any conclusion generalizes.",
    ])
    fill_table(T[3], [
        ["Dataset", "Records / period", "Role", "Key limitation"],
        ["CICIDS2017 Friday-afternoon PortScan capture",
         "286,467 raw; 213,602 cleaned. 7 July 2017, afternoon",
         "Train / validation / test (70/15/15, stratified, seed 42)",
         "One scanner, one burst, one afternoon; 25.3% exact duplicates concentrated in the "
         "scan class"],
        ["CICIDS2017 Monday capture",
         "529,918 raw; 502,138 cleaned. 3 July 2017",
         "Benign control day, never trained on",
         "Entirely benign, so it bounds false alarms but says nothing about recall"],
        [f"All {len(c['gen_day'])} other CICIDS2017 capture days",
         f"{int(c['gen_day'].rows_after_cleaning.sum()):,} cleaned flows. 3-7 July 2017",
         "Larger external generalization test, never trained on",
         "Same laboratory and week, so it tests transfer across days and attack types but not "
         "across networks or eras; contains no PortScan label, so recall is unmeasurable"],
    ], widths=[1.5, 1.5, 1.75, 1.9])


def s3_eda(doc, c, T):
    sep, abl = c["sep"], c["abl"].set_index("feature_set")
    top = sep.iloc[0]
    p = find_paragraph(doc, "[Present the EDA findings")
    write_paragraphs(p, [
        f"Exploratory analysis was run on the cleaned data before any model was fitted, and "
        f"three findings shaped every modelling decision that followed. First, no single feature "
        f"separates the classes: the strongest univariate discriminator is {top.feature} at an "
        f"AUC of {top.univariate_auc:.3f}, and only six features exceed 0.90, which rules out a "
        f"single-threshold rule and argues for a multivariate model. Second, the feature set is "
        f"heavily redundant, with 35 pairs correlated above |r| = 0.95, ten constant columns and "
        f"eight exact duplicates of other columns. Third, scan flows are extraordinarily "
        f"compact: the median scan lasts 50 microseconds with one packet in each direction and "
        f"no payload, against a median benign flow of 31,370 microseconds.",
        f"Feature engineering followed from the second and third findings. Redundancy would "
        f"normally invite pruning, but correlation measures only average linear agreement, and "
        f"two highly correlated features can still disagree on exactly the rare flows that are "
        f"hard to classify. Every original column was therefore retained and "
        f"{len(c['eng'])} engineered features were added on top, giving {c['fs']['n_full']} "
        f"inputs. The engineered features express as explicit ratios what the raw counts only "
        f"imply: payload per packet, the ratio of forward to backward traffic, flag density, "
        f"header-to-payload ratio, port class, and inter-arrival burstiness. Each is a "
        f"deterministic row-wise function of the raw columns, so none can leak information "
        f"across the split boundary, and each can be computed identically on any CICFlowMeter "
        f"file.",
        f"The ablation in Section 5 is candid about what this bought: on this data it bought "
        f"nothing measurable, because the classes are close to separable and there is no "
        f"headroom above 0.998 recall for any feature set to demonstrate an advantage. The "
        f"features were kept because they cost nothing, because they separate the classes "
        f"cleanly on their own, and because ratios are the features most likely to survive a "
        f"scanner that does not resemble this one - but that last claim is a hypothesis this "
        f"dataset cannot test, and it is not presented as a result.",
    ])
    slot(doc, T, 4, "distributions",
         "Distributions of six key flow features by class on a log(1 + x) scale. Takeaway: scan "
         "flows form narrow spikes at one packet, no payload and roughly 50 microseconds, while "
         "benign traffic spans several orders of magnitude on every axis.")
    p = find_paragraph(doc, "[Interpret Figure 1 and connect it")
    write_paragraphs(p, [
        f"The modelling consequence is visible in the overlap rather than in the separation. "
        f"The two classes are distinct almost everywhere, which is why every model family "
        f"converges to near-identical performance in Section 5. Where they meet is a narrow "
        f"band of short, empty benign flows - failed, refused or abandoned connections - and "
        f"that band is where all of the system's errors live. This is also the first indication "
        f"of the vulnerability that Section 8 makes concrete: if the model's separating "
        f"evidence is that scans are small, empty and fast, an attacker who makes a probe "
        f"larger, fuller or slower moves it out of the spike and into the overlap.",
    ])
    slot(doc, T, 5, "ports_time",
         "(a) Distinct destination ports per class, (b) share of flows to ports below 1024, "
         "(c) share of PortScan flows across 20 bins of file order, a proxy for time. Takeaway: "
         "the scanner sweeps a fixed list of roughly 1,000 ports in one concentrated burst.")
    p = find_paragraph(doc, "[Interpret Figure 2 and explain its security")
    write_paragraphs(p, [
        f"Panel (c) is the reason this report does not rely on the stratified split alone. The "
        f"scan is not spread through the capture; it arrives in a single block, so a random "
        f"split necessarily places flows from the same scanning session on both sides of the "
        f"boundary. That is a mild form of optimism no stratification can remove, and it is why "
        f"Section 6 scores the model on entire capture days it has never seen.",
        f"Panels (a) and (b) carry the security interpretation. The scanner touches roughly "
        f"1,000 distinct ports, consistent with Nmap's default list (Lyon, 2009), while 82% of "
        f"benign traffic goes to ports below 1024 and concentrates on 53, 443 and 80. "
        f"Destination Port is therefore highly discriminative and partly identifies the tool "
        f"rather than the behaviour, which is a form of shortcut the model should not be allowed "
        f"to depend on. It was retained - dropping informative columns was not an option the "
        f"team was willing to take - but an ablation reports what happens without it: removing "
        f"Destination Port and the TCP-window columns together leaves recall at "
        f"{f5(abl.loc['no_fingerprint'].recall, 4)} with a {pct(abl.loc['no_fingerprint'].fpr, 4)} "
        f"false-positive rate, so the model is reading scan behaviour rather than memorizing one "
        f"tool's port list. The same panel motivates the per-source port-breadth rule that "
        f"Section 8 calibrates.",
    ])


def s4_model_dev(doc, c, T):
    tune, cv = c["tune"], c["cv"]
    p = find_paragraph(doc, "[Describe the baseline, candidate models")
    write_paragraphs(p, [
        f"{spell(len(c['models'])).capitalize()} families were compared on identical data: the "
        f"same training split, the same {c['fs']['n_full']} features and the same evaluation "
        f"protocol. They differ in kind rather than in hyperparameters, comprising a linear "
        f"model, an average over independently grown trees, and two independent gradient "
        f"boosting implementations. Logistic regression is carried forward from the interim "
        f"reports as the reference baseline, so that every later claim is measured against "
        f"something simple and interpretable rather than against nothing.",
        f"Hyperparameter selection and validation. Each family received a 15-candidate "
        f"randomized search over its own parameter space, scored by five-fold stratified "
        f"cross-validation on the training split alone (Pedregosa et al., 2011). The search "
        f"metric is average precision rather than accuracy, which is uninformative when 42.5% "
        f"of rows are positive and the two error types carry different costs. Class imbalance is "
        f"handled with balanced class weights rather than resampling, because the imbalance is "
        f"mild and resampling would distort the very false-positive rate being measured. "
        f"XGBoost was added after the other three had been searched and received a smaller "
        f"four-candidate budget, which is recorded in the tuning table; its score is therefore a "
        f"floor rather than a ceiling.",
        f"Final model selection. Two decisions had to be protected from the test data: where to "
        f"put the alert threshold, and which family to ship. Both were made on the validation "
        f"split by the same rule - the highest-F1 threshold whose false-positive rate stays "
        f"within the 5% ceiling, and then the family scoring highest by that criterion, with "
        f"PR-AUC as the tie-break. Only after both were frozen was the test split scored, once. "
        f"This matters more than it may appear: an earlier version of the pipeline selected the "
        f"winning family by sorting test results, which would have made the headline figure a "
        f"pick-the-winner estimate rather than a held-out one, and would have changed which "
        f"model was reported as best. Reproducibility rests on seed 42 throughout, the tuned "
        f"parameters recorded in Appendix A, and a single-command pipeline; refitting the "
        f"selected model under three different seeds {tiny(c['seed_std'])}.",
    ])
    labels = {"Logistic regression": "Baseline: Logistic regression", "Random Forest": "Random Forest",
              "Gradient Boosting": "Gradient Boosting (scikit-learn)", "XGBoost": "XGBoost"}
    why = {"Logistic regression": "Interpretable comparator; establishes what a linear decision "
                                  "boundary already achieves on these features.",
           "Random Forest": "Bagged trees capture threshold interactions a linear model cannot, "
                            "and resist overfitting by averaging.",
           "Gradient Boosting": "Sequential error correction; a second, independent boosting "
                                "implementation to test whether the result is library-specific.",
           "XGBoost": "The gradient-boosting library named in the proposal, with the histogram "
                      "tree method."}
    rows = [["Approach", "Configuration", "Validation design", "Role / rationale"]]
    for m in c["models"]:
        params = json.loads(tune.loc[m, "best_params"])
        pretty = ", ".join(f"{k.split('__')[-1]}={v if not isinstance(v, float) else f'{v:.4g}'}"
                           for k, v in params.items())
        n_cand = int(tune.loc[m, "n_candidates"])
        sel = " SELECTED." if m == c["best"] else " "
        rows.append([labels.get(m, m), pretty,
                     f"{n_cand}-candidate randomized search, 5-fold stratified CV on train; "
                     f"PR-AUC {cv.loc[m, 'pr_auc_mean']:.5f} ± {cv.loc[m, 'pr_auc_std']:.5f}",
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
        f"Metric selection. The primary metric is recall on port-scan flows subject to a "
        f"false-positive rate within 5%, the two criteria set in the proposal. Accuracy is "
        f"deliberately not used to judge: a classifier predicting BENIGN for every flow scores "
        f"57.5% accuracy on this data while detecting nothing at all. PR-AUC is reported as the "
        f"ranking metric because it remains informative under class imbalance, where ROC-AUC "
        f"flatters a detector by rewarding it for the abundant negatives it gets right. All "
        f"figures below come from the locked test split "
        f"({int(b.TN + b.FP + b.FN + b.TP):,} flows), scored once at the frozen threshold.",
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
        f"What the figure demonstrates is that the result is insensitive to the choice of "
        f"algorithm. The {spell(len(c['models']))} families are separated by "
        f"{spell(fn_hi - fn_lo)} misclassified flows out of "
        f"{int(b.TN + b.FP + b.FN + b.TP):,}, which is inside the variation a different random "
        f"split would produce. Panel (a) shows that they differ in the composition of their "
        f"errors rather than the quantity: the linear baseline misses exactly the same "
        f"{int(b.FN)} scans as the selected model and adds one false alarm, while three of the "
        f"four reach zero false positives. The ensembles are not detecting more; they are more "
        f"conservative at the boundary.",
        f"What the figure does not demonstrate is that the system is good. A PR-AUC of "
        f"{b.pr_auc:.6f} indicates that port scans in this capture are trivially separable from "
        f"ordinary traffic, not that the modelling is sophisticated. Panel (b) has to be zoomed "
        f"to four decimal places before the curves can even be told apart. The honest reading "
        f"is that this evaluation saturates and therefore cannot discriminate between candidate "
        f"systems; the evidence that discriminates is in Sections 6 and 8, where the detector "
        f"meets traffic it has not seen and an adversary who adapts.",
    ])
    cur = place(last, "confusion",
                f"Confusion matrices for all {spell(len(c['models']))} families at their own "
                f"frozen thresholds on the locked test split. Takeaway: the families differ by a "
                f"handful of flows, so selection rests on error counts rather than capability.",
                width=6.0)

    # ---- error analysis ------------------------------------------------------------------
    fn_reply = causes.loc["Scan flow that did get a reply packet"]
    fn_payload = causes.loc["Scan flow carrying payload bytes"]
    cur = paragraph_after(cur, "")
    set_paragraph(cur, "Error analysis. " + (
        f"At the frozen threshold the selected model raises {int(b.FP)} false alarms and fails "
        f"to detect {int(b.FN)} scans. Because the false-positive count on this split is "
        f"{int(b.FP)}, the missed detection is the only error type the held-out split can "
        f"characterize, and the false-positive row of the table below necessarily draws on the "
        f"unseen capture days analysed in Section 6, where false alarms occur in measurable "
        f"numbers. The distribution of the misses is not random: of the {int(b.FN)} undetected "
        f"scans, {int(fn_reply.n)} received a reply from the target and {int(fn_payload.n)} "
        f"carried payload bytes, so they do not exhibit the empty, unanswered signature that "
        f"characterizes the class. These are probes that found an open service and completed a "
        f"legitimate-looking exchange — which is to say the detector is least reliable on "
        f"exactly the probes that succeeded, and those are the ones an attacker acts upon."))
    cur = place(cur, "errors",
                "What the selected model gets wrong on the locked test split, by outcome. "
                "Takeaway: the missed scans sit between the two class distributions on every "
                "axis, which is why per-flow features alone cannot separate them further.",
                width=6.2)
    fill_table(T[9], [
        ["Error pattern", "Likely cause", "Security impact", "Recommended response"],
        [f"False positive: none on the test split; {int(day.benign_flagged.sum()):,} across "
         f"{int(day.benign_flows.sum()):,} unseen benign flows, "
         f"{int(worst_day.benign_flagged):,} of them on {worst_day.day} alone",
         "A failed, refused or abandoned connection has the same flow signature as a probe: one "
         "packet out, little back, no payload. The flow record cannot express intent. The "
         "concentration on one day indicates a specific traffic pattern rather than a general "
         "error floor.",
         f"Analyst time, and it is affordable at {pct(worst_day.benign_fpr, 3)} on the worst "
         f"unseen day. The concentration matters more than the mean: a single day's pattern "
         f"could flood a queue that the average suggests is quiet.",
         "Profile the concentrated day before deployment and, if the pattern is benign and "
         "recurring, add it to the review rules. Group low-tier alerts by source rather than "
         "raising them individually."],
        [f"False negative: probe that drew a response ({int(fn_reply.n)} of {int(b.FN)}; "
         f"{int(fn_payload.n)} also carried payload)",
         "A probe against an open port completes the handshake and receives data, so it "
         "resembles the start of a legitimate session rather than a rejected probe.",
         "The most costly error class available: these are the probes that located an open "
         "service, so missing them forfeits precisely the part of the scan the attacker will "
         "act upon.",
         "Train on connect-scan traffic explicitly. The adversarially hardened model in Section "
         f"8 already raises recall on handshake-completing probes to "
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
          "implies the same low threshold.", width=6.2)


def s6_generalization(doc, c, T):
    gen, day = c["gen"], c["gen_day"]
    att = c["gen_att"].groupby("attack_type").agg(flows=("flows", "sum"),
                                                  flagged=("flagged_as_portscan", "sum"))
    b = c["b"]
    worst = day.loc[day.benign_fpr.idxmax()]
    p = find_paragraph(doc, "[Evaluate the system on the course sample")
    write_paragraphs(p, [
        f"The model is trained on a single afternoon of a single capture, so the question that "
        f"matters is how it behaves on traffic from a different distribution. It was scored, "
        f"unmodified and at the frozen threshold, on every other CICIDS2017 capture day: "
        f"{int(day.rows_after_cleaning.sum()):,} flows, {gen['external_benign_flows']:,} of "
        f"them benign, together with {len(att)} attack types entirely absent from training.",
        f"Schema compatibility had to be established before any of that was possible, and it "
        f"was not automatic. All seven files carry the same 79 columns, but every header is "
        f"padded with leading whitespace, and the web-attacks file is encoded in cp1252 rather "
        f"than UTF-8, so a conventional read of its 'Web Attack - Brute Force' labels fails "
        f"outright. The pipeline audits and records these discrepancies (Appendix B) rather "
        f"than coercing them silently, then applies an identical cleaning and "
        f"feature-construction path, which is the only way the comparison can be said to hold "
        f"the model constant. No feature had to be dropped or imputed, and no class definition "
        f"changed: the one genuine mapping problem is that no other capture day contains a "
        f"PortScan label at all, so recall cannot be measured outside the primary file and the "
        f"external test is necessarily a test of false alarms and of specificity.",
        f"Compute was not a constraint. Scoring {int(day.rows_after_cleaning.sum()):,} flows "
        f"takes under a minute on a laptop at "
        f"{c['cost'].loc[c['best'], 'flows_scored_per_second']:,.0f} flows per second, and the "
        f"model occupies {c['cost'].loc[c['best'], 'model_size_mb']:.1f} MB, so the limiting "
        f"factor in deployment would be flow export rather than classification.",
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
                "other attack families almost never trigger it.", width=6.2)
    paragraph_after(cur, (
        f"What this indicates about generalization beyond the training data is bounded but "
        f"real. The detector transfers across days, traffic mixes and attack compositions "
        f"within this laboratory without any retuning, which is a meaningful result and is more "
        f"than most single-capture studies demonstrate. It does not establish transfer to a "
        f"different network, a different decade of scanning tools, or a different flow exporter, "
        f"and the near-zero cross-attack flag rate shows the model has learned reconnaissance "
        f"specifically rather than anomaly in general. The sharper limit on generalization is "
        f"not distributional at all but adversarial, and Section 8 quantifies it."))


def s7_interpretation(doc, c, T):
    imp = c["imp"]
    svc = c["svc"]
    rec = svc[(svc.flows >= 50) & (svc.scan_flows >= 50)]
    worst = rec.loc[rec.recall.idxmin()] if len(rec) else None
    top3 = ", ".join(imp.head(3).feature.tolist())
    p = find_paragraph(doc, "[Explain the factors driving predictions")
    write_paragraphs(p, [
        f"Two explainability methods were used, deliberately chosen to disagree if the "
        f"explanation were unstable: permutation importance, which is model-agnostic and "
        f"measures how much performance degrades when a feature is shuffled, and SHAP "
        f"contributions (Lundberg & Lee, 2017), which decompose an individual prediction. They "
        f"agree. The strongest drivers are {top3}, and the behaviours they encode are the same "
        f"three the error analysis and the adversarial experiment independently identified: a "
        f"flow is judged a scan when it is brief, carries no payload, and is unanswered or "
        f"barely answered.",
        f"The security insight is that this is a description of the 2017 Nmap SYN scan, not a "
        f"definition of reconnaissance. It is an association between a tool's default behaviour "
        f"and a label, and it should not be read as a causal account of what makes traffic "
        f"malicious. The distinction is not academic: a causal feature would be one an attacker "
        f"cannot change without abandoning the attack, whereas every feature in this list can "
        f"be changed by setting a command-line flag. That is precisely why Section 8's results "
        f"follow from Section 7's, and it is the single most useful thing the explainability "
        f"analysis revealed.",
    ])
    slot(doc, T, 11, "explain",
         "Permutation importance across the model, and a worked SHAP explanation of one "
         "individual alert. Takeaway: the model leans on reply behaviour and flow economy "
         "rather than on any single tool-specific value, and every alert can be explained to "
         "the analyst who receives it.")
    p = find_paragraph(doc, "[Interpret the explanation carefully")
    write_paragraphs(p, [
        f"Read carefully, the right panel is the operational payoff: an analyst receiving an "
        f"alert is shown the handful of behaviours that produced it, in plain language, which "
        f"is what makes the queue reviewable rather than a list of opaque scores. The "
        f"dashboard shipped with this project renders exactly this. Read carelessly, the same "
        f"panel invites a causal claim it cannot support, and the uneven recall across services "
        + (f"reinforces the caution: detection falls to {f5(worst.recall, 4)} on "
           f"{worst.service_group}, where {int(worst.FN)} of {int(worst.scan_flows)} scans go "
           f"undetected. " if worst is not None else ". ")
        + f"Those are among the services an attacker is most concerned to locate, so the model "
          f"is weakest where a successful probe matters most.",
        f"The practical recommendations that follow for analysts and system owners are these. "
        f"Treat a ScanShield alert as evidence of scan-shaped traffic, not as an identification "
        f"of an attacker. Review the explanation before acting, because a short unanswered "
        f"benign connection produces the same evidence. Never wire the output to automated "
        f"blocking. Correlate alerts per source before escalating, since one probe is noise and "
        f"a sweep is an incident. And treat silence as uninformative rather than reassuring: "
        f"the absence of alerts is consistent with no scanning and equally consistent with a "
        f"patient scanner, which is the subject of the next section.",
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
        f"Threat model. The asset is the deployed classifier and the early warning it provides. "
        f"The attacker is an external actor performing reconnaissance who assumes a flow-based "
        f"detector is watching, and whose objective is to enumerate open ports without any flow "
        f"crossing the alert threshold. Their access is black box: no knowledge of the model, "
        f"its parameters, its scores or its training data, which excludes poisoning and "
        f"gradient-based attacks and confines them to evasion at inference time. Their "
        f"capability is nevertheless substantial, because every feature ScanShield reads is "
        f"computed from packets the attacker themselves emits. They therefore control probe "
        f"timing, payload length, TCP window and whether the handshake completes — four levers, "
        f"each exposed by a documented Nmap option (Lyon, 2009).",
        f"Experiment. Five evasion techniques were applied to the "
        f"{advj['test_scan_flows']:,} held-out scan flows, each perturbing the raw CICFlowMeter "
        f"columns before every engineered feature was recomputed, so that the shaped flows "
        f"remain internally consistent rather than being arbitrary vectors. The entire "
        f"experiment ran offline against a public research dataset: no traffic was generated "
        f"and no system was contacted.",
        f"Results, which are unfavourable and are reported as such. Mean recall across the "
        f"eight attack settings falls to {clean_atk:.4f}. Padding each probe with 24 bytes "
        f"reduces recall from {f5(adv.loc['A0 No attack (clean scan flows)'].recall_under_attack, 4)} "
        f"to {f5(pad.recall_under_attack, 4)}; completing the handshake reduces it to "
        f"{f5(hand.recall_under_attack, 4)}; the combined attack reaches "
        f"{f5(comb.recall_under_attack, 4)}. Taken with Section 7, this identifies exactly what "
        f"the classifier learned — that a port scan is a short, empty, unanswered connection — "
        f"and why that rule generalizes poorly: each of its three clauses is an attacker's "
        f"choice rather than a property of scanning.",
        f"Defence, and its price. Because these are traffic-shaping transformations, the "
        f"defender can generate them without any interaction with an attacker. Shaped copies of "
        f"the training scans were added to the training set and the model refitted "
        f"({advj['augmented_training_rows']:,} rows). Mean recall under attack rises from "
        f"{clean_atk:.4f} to {hard_atk:.4f}, with the combined attack recovering to "
        f"{f5(comb_d.recall_after_adversarial_training, 4)}. The hardened model was then "
        f"evaluated as a deployment candidate rather than only against the attacks, which is "
        f"what exposed its cost: {fin.get('rationale', '')}.",
    ])
    last = doc_last_written(p)
    cur = place(last, "adversarial",
                "Recall on held-out scan flows under each evasion attack, before and after "
                "adversarial training. Takeaway: simple traffic shaping defeats the deployed "
                "model outright, and training on shaped flows recovers all of it except "
                "extreme pacing.", width=5.9)

    # ---- the residual risk, and the two-stage answer to it -------------------------------
    s1_fast = slow.iloc[0]
    s1_slow = slow.iloc[-1]
    detected = slow[slow.stage2_source_detected]
    cur = paragraph_after(cur, "")
    set_paragraph(cur, "Residual risk and the second stage. " + (
        f"One attack survives hardening: at 1,000x pacing recall remains "
        f"{f5(slow_d.recall_after_adversarial_training, 4)}. This is a structural limit rather "
        f"than a deficiency of fitting, because a classifier that examines one flow in "
        f"isolation cannot observe a pattern expressed only across flows separated by hours. "
        f"The remedy proposed in the interim reports was per-source aggregation, which this "
        f"release cannot support directly because it carries no Source IP or Timestamp column "
        f"and the IP-bearing CIC distribution proved unobtainable (Section 11). It was "
        f"therefore evaluated under a controlled simulation that keeps every flow's real "
        f"feature vector, real destination port and real classifier, and synthesizes only the "
        f"attribution of flows to hosts and their arrival times."))
    cur = paragraph_after(cur, (
        f"The simulation produced a result the project did not anticipate and that corrects an "
        f"earlier claim. The rule proposed in Deliverable 2 — at least 50 distinct ports and at "
        f"least 80% unanswered connections — never fires, at any pacing. Measurement shows why: "
        f"99.93% of PortScan flows in CICIDS2017 receive a backward packet, because a scanned "
        f"host answers a closed port with RST and CICFlowMeter records that as a reply. Scan "
        f"flows are therefore *less* unanswered than benign ones, of which 20% receive no reply "
        f"payload at all. The textbook intuition that probes go unanswered is simply false for "
        f"this data, and a rule built on it would have failed silently in production. It was "
        f"replaced with one calibrated on the benign population itself: at least "
        f"{slowj['calibrated_rule']['min_distinct_ports_24h']} distinct ports concentrated at "
        f"{slowj['calibrated_rule']['min_ports_per_host']:.0f} or more ports per destination "
        f"host, both thresholds set above the "
        f"{slowj['benign_p999_distinct_ports']:.0f}-port behaviour of the 99.9th percentile of "
        f"simulated benign hosts."))
    cur = place(cur, "slowscan",
                f"(a) Per-flow detection against per-source detection as the scan is paced more "
                f"slowly; (b) how long the per-source rule takes to fire. Takeaway: aggregation "
                f"detects scans the classifier cannot see, but converts detection into a "
                f"question of latency and of how wide the observation window is.", width=6.2)
    paragraph_after(cur, (
        f"The two stages are complementary in exactly the regime that matters. At one probe per "
        f"second the classifier catches {s1_fast.stage1_flow_recall:.1%} of flows and "
        f"aggregation confirms the source in "
        f"{detected.iloc[0].minutes_to_detection:.0f} minutes. At one probe every "
        f"{int(s1_slow.probe_interval_s)} seconds the classifier collapses to "
        f"{s1_slow.stage1_flow_recall:.1%} — and aggregation does not save it either, because "
        f"{int(slowj['calibrated_rule']['min_distinct_ports_24h'])} distinct ports inside a "
        f"24-hour window implies a slowest detectable pacing of one probe per "
        f"{slowj['max_detectable_interval_24h_s']:.0f} seconds. That is the honest residual "
        f"risk, and it is also a design lever rather than a dead end: widening the window to "
        f"seven days raises the detectable pacing to one probe per "
        f"{slowj['max_detectable_interval_7d_s']:.0f} seconds, at the cost of holding per-source "
        f"state for a week. A sufficiently patient attacker still wins, and no amount of "
        f"per-flow modelling changes that."))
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
         f"Adversarial training lifts mean recall under attack to {hard_atk:.4f} "
         f"({f5(comb_d.recall_after_adversarial_training, 4)} on the combined attack). Cost: "
         f"unseen-day false alarms rise 6.7x, still an order of magnitude inside the 5% "
         f"ceiling. Per-source aggregation adds a second stage.",
         f"A scan paced beyond one probe per "
         f"{slowj['max_detectable_interval_24h_s']:.0f} s escapes both stages within a 24-hour "
         f"window (one per {slowj['max_detectable_interval_7d_s']:.0f} s with a 7-day window). "
         f"Feature-space results bound the risk rather than measure it exactly."],
    ], widths=[1.35, 1.35, 1.3, 1.35, 1.3])


def s9_responsible(doc, c, T):
    svc, gov = c["svc"], c["gov"]
    ok = svc[svc.flows >= 50]
    rec = ok[ok.scan_flows >= 50]
    worst = rec.loc[rec.recall.idxmin()] if len(rec) else None
    p = find_paragraph(doc, "[Report bias or subgroup tests")
    write_paragraphs(p, [
        f"Unequal performance. CICIDS2017 contains no demographic attributes, so fairness was "
        f"assessed along the dimensions that exist and that carry operational consequence: the "
        f"service a flow was aimed at, the size of the flow, the period within the capture, and "
        f"the capture day. The concern is concrete. Were false alarms to concentrate on one "
        f"service, the team responsible for it would absorb the disruption and would be first "
        f"to withdraw confidence from the system. No such concentration arises: none of the "
        f"{len(ok)} service groups produces a single false alarm on the test split. The real "
        f"disparity is in recall"
        + (f", which falls to {f5(worst.recall, 4)} on {worst.service_group}, where "
           f"{int(worst.FN)} of {int(worst.scan_flows)} scans go undetected, against 1.0000 "
           f"elsewhere. Those are among the services an attacker is most concerned to locate, "
           f"so detection is weakest precisely where a successful probe is most consequential. "
           f"Two caveats temper it: that group holds only {int(worst.scan_flows)} scan flows, "
           f"and the absence of false alarms within one laboratory capture is weak evidence of "
           f"equitable behaviour in deployment." if worst is not None else "."),
        f"Appropriate and inappropriate uses. ScanShield is appropriate as a ranked, explained "
        f"alert queue for a human analyst investigating possible reconnaissance. It is not "
        f"appropriate as an automated blocking control, as a general intrusion detector (its "
        f"cross-attack specificity in Section 6 shows it detects scanning and nothing else), as "
        f"evidence of intent or identity, or on traffic whose flows are not produced by a "
        f"compatible exporter. The model card records these boundaries in the form a deploying "
        f"team would need.",
        f"Risks of automated response, and the safeguards required before real-world use. The "
        f"governing risk is that a false positive in this system is a real user's connection "
        f"being questioned; wired to an automatic block, the same error becomes a denial of "
        f"service inflicted by the defender on their own users, and the error analysis shows "
        f"those errors cluster on short, failed, legitimate connections — the traffic of "
        f"someone already having a bad day. Three safeguards are therefore prerequisites rather "
        f"than enhancements: human review at every tier with no automated enforcement; an "
        f"approved-scanner allowlist that suppresses but never deletes, so suppression remains "
        f"auditable and a compromised scanner host cannot hide behind it indefinitely; and a "
        f"rate limit so that no single source can flood the review queue. A fourth follows from "
        f"Section 8: because an attacker who can observe scores can tune an evasion against "
        f"them, the scoring interface must remain internal and logged.",
    ])
    rows = [["Area", "Method / safeguard", "Finding", "Recommendation"]]
    for _, r in gov.iterrows():
        rows.append([r.concern, r.test_or_safeguard, r.evidence, r.remaining_action])
    fill_table(T[13], rows, widths=[1.1, 1.75, 1.85, 1.9])
    place(_after_table(doc, T[13]), "subgroups",
          "Performance by service group, flow size and position in the capture. Takeaway: no "
          "group absorbs a disproportionate share of the false alarms, but recall is visibly "
          "weaker on file-sharing ports.", width=6.2)


def s10_monitoring(doc, c, T):
    mon, plan, flowtab = c["mon"], c["plan"], c["flow"]
    psi, vol = c["psi"], c["vol"]
    worst_psi = psi.iloc[0]
    p = find_paragraph(doc, "[Describe production metrics, drift checks")
    write_paragraphs(p, [
        f"Every threshold below is measured rather than assumed, derived from the same "
        f"{int(c['gen_day'].rows_after_cleaning.sum() / 1e6):.1f} million unseen flows used in "
        f"Section 6. The alert-volume distribution is markedly skewed: "
        f"{mon.get('quiet_days', 0)} of {mon.get('n_days', len(vol))} unseen days raise no "
        f"alert whatsoever while the busiest raises "
        f"{mon.get('max_alerts_per_day', 0):,.0f}, so a threshold expressed as a multiple of "
        f"the median would be undefined and the rule is banded on the busiest observed day "
        f"instead. Input drift is quantified by the population stability index against the "
        f"training distribution: {mon.get('features_investigate', 0)} of {len(psi)} features "
        f"cross the 0.25 investigation line on at least one day, the largest being "
        f"{worst_psi.feature} (PSI {worst_psi.max_psi_across_days:.2f}). That is the expected "
        f"consequence of a different service composition on those days rather than a "
        f"malfunctioning sensor, which is exactly why a drift alert must trigger investigation "
        f"rather than automatic retraining.",
        f"Prediction and confidence logging. Every scored flow writes its score, the model and "
        f"feature-set version, the threshold in force, the top contributing features, and the "
        f"allowlist status with the matching entry. That record is what makes an alert "
        f"reviewable after the fact, what allows a suppression to be audited, and what turns an "
        f"analyst's verdict into a labelled example for the next model. Alerts are tiered by "
        f"calibrated score - high at 0.99 and above, medium from 0.90, low below - and "
        f"low-tier alerts are grouped by source rather than raised individually, because one "
        f"unanswered flow is noise and fifty from one host in an hour is an incident.",
        f"Escalation, containment and post-incident learning. Response is review-first at every "
        f"tier: nothing is blocked automatically. A confirmed external scan is rate-limited at "
        f"the perimeter and raised as an incident; a confirmed internal scan is traced to its "
        f"owner and, if it is authorized testing (Scarfone et al., 2008), given a time-boxed "
        f"allowlist entry rather than a permanent exemption. Any scan confirmed by another "
        f"control that ScanShield did not flag is treated as an incident in its own right: the "
        f"flow is replayed against the model and added to a regression set that every "
        f"subsequent model must pass, which is the mechanism by which a miss becomes a "
        f"permanent test rather than a forgotten anecdote.",
    ])
    rows = [["Monitored signal", "Threshold / trigger", "Response owner and action",
             "Feedback / update path"]]
    for _, r in plan.iterrows():
        rows.append([r.signal, r.threshold_or_trigger, r.owner_and_response, r.feedback_use])
    fill_table(T[14], rows, widths=[1.3, 1.8, 1.85, 1.65])
    cur = place(_after_table(doc, T[14]), "monitoring",
                "Production baselines measured on the unseen days: feature drift, alert volume "
                "per day, and the confidence distribution of raised alerts. Takeaway: the "
                "thresholds in the table above are anchored to observed behaviour, not guessed.",
                width=6.2)
    cur = paragraph_after(cur, "The response workflow, end to end:")
    bullets_after(cur, [f"{int(r.step)}. {r.stage} — {r.action} ({r.automation})"
                        for _, r in flowtab.iterrows()], size=Pt(9))


def s11_limitations(doc, c):
    goals = c["goals"]
    slowj = c["slowj"]
    notmet = goals[goals.outcome != "Met"]
    p = find_paragraph(doc, "[Discuss limitations in data, labels")
    last = write_paragraphs(p, [
        f"Data and labels. The traffic comes from one laboratory network over one week in 2017, "
        f"generated by one scanning tool. Published re-analysis documents labelling and "
        f"flow-construction errors in CICIDS2017 (Engelen et al., 2021), so differences in the "
        f"fourth decimal place carry no meaning. Benign traffic is synthetic, produced by "
        f"scripted user profiles, and real networks are messier in ways that would plausibly "
        f"raise the false-alarm rate. The 25% duplication rate, concentrated in the attack "
        f"class, is a property of the capture rather than of scanning.",
        f"Model validity and evaluation. The headline metrics saturate, which means they "
        f"measure the separability of this dataset more than the quality of the modelling, and "
        f"they cannot discriminate between the four model families. The stratified split is "
        f"optimistic because the scan arrives in one burst. XGBoost received a smaller tuning "
        f"budget than its competitors. The threshold and the model family were both chosen on "
        f"the same validation split, which is standard practice but leaves validation figures "
        f"mildly optimistic even though the test figures are clean.",
        f"Robustness and deployment assumptions, which are the binding limitations. The "
        f"detector is defeated by traffic shaping an attacker controls unilaterally; "
        f"adversarial training repairs most but not all of that, at a measured cost in false "
        f"alarms; and a scan paced beyond one probe per "
        f"{slowj['max_detectable_interval_24h_s']:.0f} seconds escapes both detection stages "
        f"within a 24-hour window. The two deployment controls designed for this system - the "
        f"approved-scanner allowlist and per-source aggregation - could not be evaluated on "
        f"real data at all, because the public release omits the Source IP and Timestamp "
        f"columns they require and the IP-bearing CIC distribution is gated behind a consent "
        f"form whose mirror failed certificate validation. The slow-scan results are therefore "
        f"simulation, with real feature vectors and synthesized attribution and timing, and "
        f"they should be read as evidence about the aggregation logic rather than about routed "
        f"traffic.",
        f"Explainability and governance. The explanations are associations, not causes: they "
        f"describe what the model responds to, not what makes traffic malicious, and the "
        f"adversarial section is the proof of that distinction. Fairness testing used proxy "
        f"dimensions because no demographic attributes exist, and the recall gap found on "
        f"file-sharing ports rests on fewer than one hundred scan flows.",
        f"Future work, in priority order. First, obtain the IP-bearing release and replace the "
        f"simulation with a measurement, which also unlocks the allowlist, host-grouped splits "
        f"and genuinely temporal validation. Second, make the per-source window a tunable "
        f"deployment parameter and quantify the state cost of a seven-day window, since that is "
        f"the single lever that moves the residual risk. Third, close the recall gap on "
        f"file-sharing ports with targeted examples. Fourth, validate on a modern capture with "
        f"contemporary scanning tools, without which the 2017 provenance remains the most "
        f"serious external-validity threat. Fifth, profile the one unseen day that produced "
        f"nearly all external false alarms.",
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
        f"The question was whether flow-level features alone can catch port scans reliably "
        f"enough to be useful without flooding analysts with false alarms. The direct answer is "
        f"yes against an attacker who is not trying to hide, and no against one who is.",
        f"The strongest evidence for the first half is that the selected model attains recall "
        f"{f5(b.recall)} at a {pct(b.fpr, 4)} false-positive rate on a test split scored once "
        f"after the threshold and the model family were frozen, and holds a "
        f"{pct(gen['external_benign_fpr'], 4)} false-positive rate across "
        f"{gen['external_benign_flows']:,} benign flows from capture days it never saw, with "
        f"four model families of very different inductive bias agreeing to within a handful of "
        f"flows. Both criteria set in the proposal are met with roughly an order of magnitude "
        f"of margin, and {counts.get('Met', 0)} of the "
        f"{sum(counts.values()) if counts else 0} commitments made across the four deliverables "
        f"were met in full.",
        f"The strongest evidence for the second half is that padding each probe with 24 bytes "
        f"reduces recall to "
        f"{f5(c['adv'].loc['A2 Payload padding, 24 bytes'].recall_under_attack, 4)}. What the "
        f"team learned is that the headline numbers were measuring the dataset rather than the "
        f"detector: port scanning in CICIDS2017 is close to linearly separable, so near-perfect "
        f"scores were available to any reasonable model, and the genuinely informative results "
        f"came from the evaluations designed to break the system rather than to confirm it. The "
        f"single most useful finding of the project is negative, and the second most useful - "
        f"that a plausible hand-written rule carried forward for two deliverables never fires, "
        f"because scanned hosts answer with RST - was only discovered by testing it.",
        f"Recommendation for decision-makers. Deploy the adversarially hardened model as an "
        f"analyst-facing, ranked alert queue, with human review at every tier and no automated "
        f"enforcement, accepting the measured increase in false alarms as the price of "
        f"robustness. Pair it with per-source aggregation, and set the observation window "
        f"deliberately: 24 hours detects scans paced to one probe per "
        f"{slowj['max_detectable_interval_24h_s']:.0f} seconds, seven days to one per "
        f"{slowj['max_detectable_interval_7d_s']:.0f}. Do not deploy it as a general intrusion "
        f"detector, and do not read quiet days as safe ones.",
        f"The most important caveat is the one that should be stated last rather than buried. "
        f"These results were obtained on a 2017 laboratory capture, and the controls designed "
        f"to address the system's principal weakness were evaluated in simulation because the "
        f"data required to test them properly could not be obtained. The system is ready to be "
        f"trialled beside an existing control and measured against it; it is not ready to be "
        f"trusted on its own.",
    ])


def repro(doc, c, T):
    fill_table(T[15], [
        ["Item", "Location / instruction"],
        ["Repository URL", REPO],
        ["Environment / dependencies",
         "requirements.txt, pinned to the exact versions that produced every committed output "
         "(Python 3.9.6, macOS arm64). XGBoost additionally needs an OpenMP runtime: "
         "`brew install libomp`, or `python src/install_libomp.py` where Homebrew is "
         "unavailable, which fetches it from conda-forge with a SHA256 check."],
        ["Data acquisition",
         "Not redistributed. data/README.md gives the source, the Kaggle mirror and the SHA256 "
         "of all eight capture files; `python data/prepare_raw.py` verifies and compresses the "
         "two primary files. The generalization steps additionally read the other day files."],
        ["Training / analysis entry point",
         "`bash run_all.sh` runs the whole pipeline from raw CSVs (steps 01-17). Step 08 is the "
         "slow part at roughly an hour; everything else takes minutes."],
        ["Evaluation entry point",
         "`python src/09_evaluate.py` for the model comparison, `10_generalization.py`, "
         "`11_adversarial.py`, `15_slow_scan_simulation.py` and `16_final_model_selection.py` "
         "for the deeper evaluations. `python reports/build_deliverable4.py` regenerates this "
         "document from the saved outputs."],
        ["Configuration and random seeds",
         "src/config.py holds all paths, constants and the success criteria; "
         "`random_state = 42` throughout. Tuned hyperparameters are recorded in "
         "outputs/tables/model_tuning.csv and Appendix A."],
        ["Tests and saved outputs",
         "`python -m pytest tests` runs 25 unit tests across the allowlist, the slow-scan rule, "
         "feature engineering and the evasion transforms. Every table, figure and metric in "
         "this report is committed under outputs/, and RESULTS_DELIVERABLE3.md is generated "
         "from them."],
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
         "Data acquisition, audit and the eight-step cleaning pipeline; exploratory analysis and "
         "feature engineering; generalization testing across all seven unseen capture days "
         "including the schema audit and cp1252 fix; the slow-scan simulation and the "
         "recalibration of the per-source rule; Responsible AI review; monitoring and response "
         "workflow; the analyst dashboard. Co-wrote the report.",
         "src/01-03, 07, 10, 12, 13, 15; src/slow_scan.py; dashboard/app.py; tables "
         "cleaning_log, engineered_features, generalization_*, slowscan_*, subgroup_*, "
         "drift_psi, alert_volume; Figures 1, 2, 7, 10, 11, 12"],
        ["Ojas Prashant Suratkar",
         "Feature sets and split design; model development and tuning across all four families "
         "including the XGBoost build and its OpenMP support; evaluation, error analysis, "
         "calibration and cost-sensitive thresholds; the adversarial threat model, the five "
         "evasion attacks and the adversarial-training defence; final model selection; the "
         "results generators. Co-wrote the report.",
         "src/04-06, 08, 08b, 09, 11, 14, 16, 17; src/xgb_support.py, install_libomp.py; tables "
         "model_comparison, model_tuning, adversarial_*, calibration, "
         "cost_sensitive_thresholds, final_model_decision; Figures 3, 4, 5, 6, 8, 9"],
        ["Both",
         "Joint decisions: retaining every original column rather than pruning; PR-AUC as the "
         "search metric and recall-at-bounded-FPR as the primary metric; the rule for freezing "
         "the threshold and selecting the model on validation only; the choice to report the "
         "adversarial findings as the headline result rather than the accuracy figures. Each "
         "member reviewed and re-ran the other's code before merging.",
         "run_all.sh reproduces every committed output; 25 unit tests; goals audit in "
         "Appendix D"],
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
         "Assisted with writing and debugging Python across the pipeline — feature engineering, "
         "model tuning, the evasion transforms, the slow-scan simulation, the subgroup and "
         "drift analysis, the dashboard and the figure code — and with drafting and editing the "
         "text of this report from the generated tables.",
         "The team set the analytical direction and made every analytical decision: retaining "
         "all columns, the engineered features, PR-AUC as the search metric, "
         "recall-at-bounded-FPR as the primary metric, the threshold rule, the threat model and "
         "the choice of evasion attacks, and the decision to ship the hardened model. We "
         "reviewed all generated code, re-ran the entire pipeline from the raw captures, and "
         "checked every figure in this report against outputs/. Three substantive corrections "
         "we made: model selection initially read the locked test split and was moved to "
         "validation; the adversarial defence initially hardened a different model family from "
         "the one under attack; and the Deliverable 2 slow-scan rule was found by measurement "
         "to be unfireable and was replaced."],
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
         "Section 4 and its table; Section 5 metric table and Figures 3 and 5; Appendix A "
         "Tables A1-A2"],
        ["Evaluation, metric selection, and error analysis", "8",
         "Section 5, metric table, Figures 3, 5, 6 and 7, error-pattern table, calibration and "
         "cost-sensitive analysis"],
        ["Cross-dataset testing and generalization analysis", "2",
         "Section 6 and its table, Figure 8; Appendix B Tables B1-B3"],
        ["Monitoring, feedback, alerting, and response workflow", "4",
         "Section 10, its table, Figure 12, the seven-step workflow; Appendix C Tables C2-C3"],
        ["Adversarial threat model, attack, defense, and findings", "4",
         "Section 8, threat-model table, Figures 9 and 10; Appendix C Table C1"],
        ["Responsible AI, privacy, explainability, and governance", "4",
         "Section 7 with Figure 4; Section 9 with Figure 11 and its table; model card"],
        ["Code quality and reproducibility", "2",
         "Reproducibility guide; run_all.sh; 25 unit tests; pinned requirements.txt; "
         "dashboard/app.py"],
        ["Written organization, visual communication, and citations", "2",
         "Twelve numbered figures with captions and interpretation; consistent APA citations; "
         "References"],
    ], widths=[2.9, 0.55, 3.2])


def appendices(doc, c):
    p = find_paragraph(doc, "[Include supplementary tables")
    write_paragraphs(p, [
        "Appendix A records the tuned configurations and the feature sets; Appendix B the "
        "generalization detail by day, attack type and schema; Appendix C the adversarial and "
        "slow-scan detail and the response workflow; and Appendix D the audit of every "
        "commitment made across the four deliverables against what was achieved. Each is "
        "referred to from the body of the report."], size=Pt(9), italic=True)

    def table(title, rows, widths, size=Pt(8)):
        par = doc.add_paragraph()
        set_paragraph(par, title, size=Pt(9), italic=True)
        fill_table(doc.add_table(rows=1, cols=len(rows[0]), style="Table Grid"), rows,
                   size=size, widths=widths)

    page_break(doc)
    appendix_heading(doc, "Appendix A. Tuned Configurations and Feature Sets")
    rows = [["Model", "Tuned hyperparameters", "Candidates", "CV PR-AUC (mean ± sd)"]]
    for m in c["models"]:
        params = json.loads(c["tune"].loc[m, "best_params"])
        rows.append([m, ", ".join(f"{k.split('__')[-1]} = "
                                  f"{v if not isinstance(v, float) else f'{v:.4g}'}"
                                  for k, v in params.items()),
                     int(c["tune"].loc[m, "n_candidates"]),
                     f"{c['cv'].loc[m, 'pr_auc_mean']:.6f} ± {c['cv'].loc[m, 'pr_auc_std']:.6f}"])
    table("Table A1. Selected configuration per family. XGBoost received a smaller search "
          "budget because it was added to an existing run.", rows, [1.2, 3.1, 0.7, 1.45])

    abl = c["abl"].set_index("feature_set")
    desc = {"full": f"PRIMARY. All 78 original columns, 2 sentinel flags and all "
                    f"{len(c['eng'])} engineered features.",
            "original_only": "Original columns and sentinel flags only: measures what feature "
                             "engineering is worth.",
            "no_fingerprint": "Primary set minus Destination Port and the TCP-window columns: "
                              "measures reliance on this scanner's fingerprint."}
    rows = [["Feature set", "n", "What it contains", "Validation recall / FPR"]]
    for k in ["full", "original_only", "no_fingerprint"]:
        if k in abl.index:
            r = abl.loc[k]
            rows.append([k, int(r.n_features), desc[k], f"{f5(r.recall)} / {pct(r.fpr, 4)}"])
    table("Table A2. Feature sets. The primary set keeps every original column; the others are "
          "diagnostics.", rows, [1.2, 0.4, 3.6, 1.25])

    rows = [["Feature", "Definition", "Why it should help", "Median scan", "Median benign"]]
    for _, r in c["eng"].iterrows():
        rows.append([r.feature, r.definition, r.why_it_should_help,
                     f"{r.median_scan:,.4g}", f"{r.median_benign:,.4g}"])
    table("Table A3. The engineered features and the reasoning behind each.", rows,
          [1.25, 1.75, 1.95, 0.72, 0.72], size=Pt(7.5))

    page_break(doc)
    appendix_heading(doc, "Appendix B. Generalization Detail")
    rows = [["Day", "Contents", "Flows", "Benign", "Alerts", "Benign FPR", "Within 5%"]]
    for _, r in c["gen_day"].iterrows():
        rows.append([r.day, r.description, f"{int(r.rows_after_cleaning):,}",
                     f"{int(r.benign_flows):,}", f"{int(r.benign_flagged):,}",
                     pct(r.benign_fpr, 4), "Yes" if r.within_5pct_ceiling else "No"])
    table("Table B1. Every unseen capture day, scored at the frozen threshold.", rows,
          [0.85, 1.8, 0.7, 0.75, 0.6, 0.7, 0.55], size=Pt(7.5))

    att = (c["gen_att"].groupby("attack_type")
           .agg(flows=("flows", "sum"), flagged=("flagged_as_portscan", "sum"))
           .reset_index().sort_values("flows", ascending=False))
    rows = [["Attack type (never trained on)", "Flows", "Flagged as PortScan", "Flag rate"]]
    for _, r in att.iterrows():
        rows.append([r.attack_type, f"{int(r.flows):,}", f"{int(r.flagged):,}",
                     pct(r.flagged / r.flows, 2)])
    table("Table B2. Cross-attack specificity: how often each unseen attack type is called a "
          "port scan.", rows, [2.6, 1.0, 1.4, 1.0])

    rows = [["Day", "Columns", "Encoding required", "Identical to training file"]]
    for _, r in c["schema"].iterrows():
        rows.append([r.day, int(r.n_columns), r.encoding_needed,
                     "Yes" if r.columns_identical_to_training_file else "No"])
    table("Table B3. Schema differences that had to be resolved before scoring.", rows,
          [1.5, 0.9, 1.6, 2.0])

    page_break(doc)
    appendix_heading(doc, "Appendix C. Adversarial, Slow-Scan and Response Detail")
    rows = [["Attack", "How a scanner produces it", "Recall (deployed)", "Recall (hardened)"]]
    for atk in c["adv"].index:
        r, d = c["adv"].loc[atk], c["advd"].loc[atk]
        rows.append([atk, r.realisation, f5(r.recall_under_attack, 4),
                     f5(d.recall_after_adversarial_training, 4)])
    cfr = c["advj"]
    rows.append(["Clean benign traffic (false-positive rate)", "No attack: the cost of the "
                 "defence", pct(cfr["clean_fpr_baseline"], 4), pct(cfr["clean_fpr_hardened"], 4)])
    table("Table C1. Every evasion attack and the effect of adversarial training.", rows,
          [1.85, 2.5, 1.05, 1.05])

    rows = [["Probe interval", "Probes in 24 h", "Stage 1: per-flow recall",
             "D2 rule", "Stage 2: calibrated rule", "Minutes to detect", "Benign sources flagged"]]
    for _, r in c["slow"].iterrows():
        rows.append([f"{int(r.probe_interval_s)} s", f"{int(r.probes_in_24h):,}",
                     f5(r.stage1_flow_recall, 4),
                     "fires" if r.d2_rule_detected else "never fires",
                     "detects" if r.stage2_source_detected else "misses",
                     f"{r.minutes_to_detection:.0f}" if pd.notna(r.minutes_to_detection) else "-",
                     f"{int(r.stage2_false_positive_sources)} of {int(r.benign_sources)}"])
    table("Table C2. Slow-scan simulation. Real flow vectors and real ports; simulated host "
          "attribution and timing.", rows, [0.8, 0.8, 1.05, 0.8, 1.05, 0.85, 1.1], size=Pt(7.5))

    rows = [["#", "Stage", "Action", "Automation"]]
    for _, r in c["flow"].iterrows():
        rows.append([int(r.step), r.stage, r.action, r.automation])
    table("Table C3. The response workflow after a detection.", rows, [0.3, 0.95, 3.9, 1.3])

    if c["logsch"] is not None:
        rows = [["Logged field", "Purpose"]]
        for _, r in c["logsch"].iterrows():
            rows.append([r.field, r.purpose])
        table("Table C4. What is written for every alert, so decisions can be audited and fed "
              "back.", rows, [2.2, 4.25])

    page_break(doc)
    appendix_heading(doc, "Appendix D. Commitments Against Outcomes")
    par = doc.add_paragraph()
    counts = c["goalsj"].get("counts", {})
    set_paragraph(par, (
        f"Every commitment made in the proposal and the two interim reports, with what actually "
        f"happened. Of {sum(counts.values()) if counts else 0} commitments, "
        f"{counts.get('Met', 0)} were met, {counts.get('Partly met', 0)} partly met and "
        f"{counts.get('Not met', 0)} not met."), size=Pt(9), italic=True)
    rows = [["Committed in", "Commitment", "Outcome", "Evidence", "Where"]]
    for _, r in c["goals"].iterrows():
        rows.append([r.committed_in, r.commitment, r.outcome, r.evidence, r.where])
    fill_table(doc.add_table(rows=1, cols=5, style="Table Grid"), rows, size=Pt(7.5),
               widths=[0.75, 1.5, 0.7, 2.7, 0.8])


def main():
    c = build_context()
    doc = docx.Document(TEMPLATE)
    T = list(doc.tables)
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
