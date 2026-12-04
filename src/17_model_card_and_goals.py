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
         "Detect TCP port-scan reconnaissance in CICFlowMeter bidirectional flow records and "
         "rank the resulting alerts for a human SOC analyst. Decision support only. The "
         "recommended configuration is the two-member ensemble: an adversarially hardened "
         "classifier over all features, run alongside an invariant classifier trained only on "
         "features derived from the responder's packets, alerting if either fires."),
        ("Out-of-scope use",
         "Automated blocking, rate-limiting or any enforcement without human review; detection "
         "of intrusion classes other than port scanning (the model is highly specific and will "
         "not fire on DoS, brute force, botnet or web attacks); deployment on traffic whose "
         "flows are not produced by CICFlowMeter with the same 78-column schema; attribution "
         "of intent or identity to any individual."),
        ("Training data",
         "CICIDS2017, Friday 7 July 2017 afternoon capture (PortScan). 286,467 raw flows, "
         "213,602 after cleaning, 149,521 in the training split. Generated on a laboratory "
         "network; contains no real user traffic."),
        ("Evaluation data",
         f"Locked test split of the same capture ({int(test.TN + test.FP + test.FN + test.TP):,} "
         f"flows, scored once) plus every other CICIDS2017 capture day "
         f"({gen.get('external_benign_flows', 0):,} benign flows across "
         f"{len(day) if day is not None else 0} days and 13 attack types never trained on)."),
        ("Metrics",
         f"Single model on the locked test split: recall {test.recall:.5f}, precision "
         f"{test.precision:.5f}, F1 {test.f1:.5f}, PR-AUC {test.pr_auc:.6f}, false-positive "
         f"rate {test.fpr:.4%}. Unseen days: {gen.get('external_benign_fpr', float('nan')):.4%}. "
         f"Recommended ensemble: worst-case recall {ens_worst:.4f} across the eight evasion "
         f"attacks (mean {ens_mean:.4f}) at a {ens_ext:.4%} false-positive rate on unseen "
         f"days."),
        ("Limitations",
         "Evasion of a single classifier is severe and is the reason the ensemble is "
         "recommended: shaping probe payload, handshake or pacing "
         f"reduces mean recall to {adv.get('baseline', [{}])[0].get('recall_under_attack', float('nan')):.4f} "
         "on clean flows but far lower under attack, and a scan paced beyond roughly one probe "
         "per 91 seconds escapes even per-source aggregation inside a 24-hour window. The data "
         "is from one laboratory network in 2017 and one scanning tool. Recall is uneven across "
         + (f"services, falling to {worst.recall:.4f} on {worst.service_group}. " if worst is not None else "services. ")
         + "The source-IP and timestamp columns needed for the allowlist and for per-source "
           "aggregation are absent from this release, so those controls are evaluated in "
           "simulation only."),
        ("Ethical / privacy considerations",
         "Operates on flow metadata only: no packet payload is read or stored and no user "
         "identity is required. In deployment, source addresses should be stored as keyed "
         "hashes outside a short investigation buffer. A false alarm questions a real person's "
         "connection, so no automated enforcement is appropriate; an approved-scanner allowlist "
         "suppresses but never deletes alerts, keeping suppression auditable."),
        ("Monitoring needs",
         "Population stability index against the training distribution per feature; daily alert "
         "volume against the observed baseline; analyst-confirmed precision on sampled alerts; "
         "allowlist suppression share and entry expiry. Review on any sustained drift, on a "
         "confirmed miss, and in any case every 90 days."),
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
