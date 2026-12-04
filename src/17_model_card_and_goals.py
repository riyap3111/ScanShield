"""Step 17 (Deliverable 4): the model card, and an audit of promises against outcomes.

Two artefacts the final report needs and that should be generated rather than typed.

The model card follows the template's required fields and is filled from the saved metrics.
The goals audit answers, for every commitment made in the proposal and the two interim
reports, what actually happened: met, partly met, or not met, with the evidence. Writing it
from the outputs rather than from memory is what keeps it honest.

Outputs:
  tables/model_card.csv, goals_audit.csv
  metrics/model_card.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import MET_DIR, TAB_DIR, TARGET_RECALL, TARGET_FPR  # noqa: E402
from utils import save_table, save_json, select_model  # noqa: E402


def j(name):
    p = MET_DIR / f"{name}.json"
    return json.load(open(p)) if p.exists() else {}


def t(name):
    p = TAB_DIR / f"{name}.csv"
    return pd.read_csv(p) if p.exists() else None


def main():
    best = select_model()
    comp = t("model_comparison")
    test = comp[(comp.split == "test (locked)") & (comp.model == best)].iloc[0]
    gen, adv = j("generalization"), j("adversarial")
    fin, slow = j("final_model"), j("slow_scan_simulation")
    invj = j("invariant_model")
    ens = "Ensemble (hardened OR invariant)"
    ens_worst = invj.get("worst_case_recall", {}).get(ens, float("nan"))
    ens_mean = invj.get("mean_recall_under_attack", {}).get(ens, float("nan"))
    inv_res = t("invariant_model_results")
    ens_ext = float("nan")
    if inv_res is not None:
        m = inv_res[(inv_res.model == ens) & (inv_res.setting.str.startswith("Unseen"))]
        if len(m):
            ens_ext = float(m.iloc[0].fpr)
    fs = j("feature_sets_v2")
    svc = t("subgroup_service")
    rec = svc[(svc.flows >= 50) & (svc.scan_flows >= 50)]
    worst = rec.loc[rec.recall.idxmin()] if rec is not None and len(rec) else None
    day = t("generalization_by_day")

    card = [
        ("Intended use",
         "Detect TCP port-scan reconnaissance in CICFlowMeter flow records and rank the alerts "
         "for a human analyst. Decision support only. Ship as the two-member ensemble: the "
         "hardened model plus the invariant model, alerting if either fires."),
        ("Out-of-scope use",
         "Automated blocking of any kind; detecting other attack classes (it is highly "
         "specific to scanning); attributing intent or identity; flows from an incompatible "
         "exporter."),
        ("Training data",
         "CICIDS2017, Friday 7 July 2017 afternoon. 286,467 raw flows, 213,602 cleaned, "
         "149,521 used for training. Lab-generated; no real user traffic."),
        ("Evaluation data",
         f"Locked test split ({int(test.TN + test.FP + test.FN + test.TP):,} flows, scored "
         f"once) plus every other capture day ({gen.get('external_benign_flows', 0):,} benign "
         f"flows, 13 attack types never trained on)."),
        ("Metrics",
         f"Single model, test split: recall {test.recall:.4f}, precision {test.precision:.4f}, "
         f"F1 {test.f1:.4f}, false-alarm rate {test.fpr:.4%}. Unseen days: "
         f"{gen.get('external_benign_fpr', float('nan')):.4%}. Ensemble: worst-case recall "
         f"{ens_worst:.4f} across eight evasion attacks at a {ens_ext:.2%} false-alarm rate."),
        ("Limitations",
         "A single classifier is defeated by traffic shaping the attacker controls; the "
         "ensemble fixes that at roughly 37x the false alarms. A scan paced beyond one probe "
         "per 91 seconds escapes everything inside a 24-hour window. 2017 lab data, one "
         "scanning tool. Recall is weaker on file-sharing ports. The allowlist and per-source "
         "stage could not be tested on real data."),
        ("Ethical / privacy considerations",
         "Flow metadata only: no payload is read, no user identity needed. Store source "
         "addresses as keyed hashes outside a short investigation buffer. No automated "
         "enforcement, because a false alarm questions a real person's connection. The "
         "allowlist suppresses but never deletes, so suppression stays auditable."),
        ("Monitoring needs",
         "Population stability index per feature; daily alert volume against the measured "
         "baseline; analyst-confirmed precision; allowlist suppression share and expiry. "
         "Review on sustained drift, on any confirmed miss, and every 90 days regardless."),
    ]
    save_table(pd.DataFrame(card, columns=["field", "summary"]), "model_card")
    save_json({f: s for f, s in card}, "model_card")

    # ---------------- promises against outcomes ---------------------------------------------
    ext_fpr = gen.get("external_benign_fpr", float("nan"))
    audit = [
        ("Proposal", f"Recall on port-scan flows >= {TARGET_RECALL:.2f}", "Met",
         f"{test.recall:.5f} on the locked test split, scored once",
         "Section 5"),
        ("Proposal", f"False-positive rate on benign flows <= {TARGET_FPR:.0%}", "Met",
         f"{test.fpr:.4%} on the locked test split and {ext_fpr:.4%} across "
         f"{gen.get('external_benign_flows', 0):,} unseen benign flows", "Sections 5 and 6"),
        ("Proposal", "Compare Random Forest and XGBoost against a baseline", "Met",
         "Four families compared on identical data: logistic regression, Random Forest, "
         "scikit-learn histogram gradient boosting and XGBoost", "Section 4"),
        ("Proposal", "Rank flagged flows so analysts review the riskiest first", "Met",
         "Alerts ranked by score and tiered in the dashboard (dashboard/app.py)", "Section 7"),
        ("Proposal", "Dashboard demo showing flagged flows and why", "Met",
         "Streamlit dashboard with per-alert plain-language explanations and allowlist status",
         "Section 7"),
        ("Deliverable 2", "Keep every original column rather than pruning", "Met",
         f"All 78 original columns retained; {fs.get('n_full', 0)} features in the primary set "
         f"after engineering, with the pruning ablation reported", "Section 3"),
        ("Deliverable 2", "Known-tester allowlist for approved internal scanners", "Partly met",
         "Implemented and unit-tested (src/allowlist.py, 6 tests). Cannot be evaluated on this "
         "release, which carries no source IP column", "Sections 9 and 11"),
        ("Deliverable 2", "Slow-scan features for scans paced over hours", "Partly met",
         "Implemented and now evaluated under a controlled simulation: the original rule is "
         "disproved, a calibrated replacement detects paced scans down to roughly one probe "
         "per 91 seconds in a 24-hour window", "Section 8"),
        ("Deliverable 3", "Obtain the IP-bearing GeneratedLabelledFlows release", "Not met",
         "The distribution is gated behind a consent form and the direct mirror fails TLS "
         "verification. The dependent work was completed in simulation instead", "Section 11"),
        ("Deliverable 3", "Calibration and cost-sensitive threshold analysis", "Met",
         f"Brier score {min(fin.get('brier', {}).values()) if fin.get('brier') else float('nan'):.6f}; "
         f"operating point re-derived across six cost ratios", "Section 5"),
        ("Deliverable 3", "Decide whether to ship the adversarially hardened model", "Met",
         f"Decided: {fin.get('recommended_variant', 'n/a')}, with the trade-off quantified; "
         f"superseded by the ensemble in Section 8", "Section 8"),
        ("Deliverable 4", "Repair the evasion weakness found in Deliverable 3", "Met",
         f"Features partitioned by who controls them; an invariant model trained on "
         f"responder-derived evidence alone; the two models fail on disjoint attacks, so the "
         f"ensemble lifts worst-case recall under attack from 0.0000 to {ens_worst:.4f}",
         "Section 8"),
        ("Deliverable 3", "Extend the test suite and pin the environment", "Met",
         "Unit tests across allowlist, slow-scan, feature engineering and evasion transforms; "
         "requirements.txt pinned to the versions that produced every committed output",
         "Reproducibility guide"),
    ]
    tab = save_table(pd.DataFrame(audit, columns=[
        "committed_in", "commitment", "outcome", "evidence", "where"]), "goals_audit")
    counts = tab.outcome.value_counts().to_dict()
    print(tab[["committed_in", "commitment", "outcome"]].to_string(index=False))
    print("\noutcome counts:", counts)
    save_json({"counts": counts, "audit": audit}, "goals_audit")


if __name__ == "__main__":
    main()
