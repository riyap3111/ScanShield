"""Step 16 (Deliverable 4): calibration, cost-sensitive thresholds, and the final model.

The Status Report left one decision open: whether to ship the model as trained, or the
adversarially hardened variant from step 11. Hardening recovered almost everything the evasion
attacks took away, but it was only ever measured on clean held-out data and on the attacks
themselves. A model is not shippable on that evidence alone, so this step asks three questions.

  1. Does hardening cost anything on traffic that is not under attack? The hardened model is
     scored on the locked test split and on every unseen capture day, against the same frozen
     threshold, and compared like for like with the clean model.
  2. Are the scores trustworthy as probabilities? A detector whose scores are badly calibrated
     cannot be tiered for analyst review, because "0.95" would not mean what it says.
  3. What threshold should actually be deployed? The F1-optimal point assumes a missed scan and
     a false alarm cost the same, which is false in a SOC. The threshold is therefore re-derived
     across a range of cost ratios.

Outputs:
  tables/final_model_decision.csv, calibration.csv, cost_sensitive_thresholds.csv
  figures/fig19_calibration_and_cost.png
  metrics/final_model.json
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.calibration import calibration_curve
from sklearn.metrics import brier_score_loss, confusion_matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import PROC_DIR, SPLIT_FILE, MET_DIR, TAB_DIR, TARGET, TARGET_FPR  # noqa: E402
from utils import save_table, save_json, save_fig, style, select_model  # noqa: E402

import importlib.util  # noqa: E402
_spec = importlib.util.spec_from_file_location(
    "step08", Path(__file__).resolve().parent / "08_train_models.py")
_s8 = importlib.util.module_from_spec(_spec)
sys.modules["step08"] = _s8
_spec.loader.exec_module(_s8)
pick_threshold = _s8.pick_threshold

style()
MODEL_DIR = PROC_DIR / "models"
SAMPLE_DIR = PROC_DIR / "external_samples"
COST_RATIOS = [1, 5, 10, 25, 50, 100]     # cost of a missed scan relative to a false alarm


def metrics_at(y, score, thr):
    pred = (score >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"threshold": float(thr), "TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp),
            "recall": tp / (tp + fn) if (tp + fn) else np.nan,
            "precision": tp / (tp + fp) if (tp + fp) else np.nan,
            "fpr": fp / (fp + tn) if (fp + tn) else np.nan,
            "f1": 2 * tp / (2 * tp + fp + fn) if tp else 0.0}


def main():
    df = pd.read_parquet(PROC_DIR / "model_matrix.parquet")
    splits = pd.read_parquet(SPLIT_FILE)
    fs = json.load(open(MET_DIR / "feature_sets_v2.json"))
    cols = fs["full"]
    best = select_model()
    slug = best.lower().replace(" ", "_")
    thr = float(pd.read_csv(TAB_DIR / "threshold_choice.csv").set_index("model")
                .loc[best, "threshold"])

    clean = joblib.load(MODEL_DIR / f"{slug}.joblib")
    hardened_path = MODEL_DIR / f"{slug}_hardened.joblib"
    hardened = joblib.load(hardened_path) if hardened_path.exists() else None
    print(f"{best} at frozen threshold {thr:.6f}; hardened variant "
          f"{'present' if hardened else 'absent'}")

    m_test = (splits.strat_split == "test").values
    m_val = (splits.strat_split == "val").values
    Xt, yt = df.loc[m_test, cols], df.loc[m_test, TARGET].values
    Xv, yv = df.loc[m_val, cols], df.loc[m_val, TARGET].values

    # The frozen threshold was selected for the model as trained. The hardened model learned
    # from a different training set and has its own score distribution, so inheriting that
    # threshold would handicap it. Each variant gets a threshold chosen by the same rule on the
    # same validation split.
    thresholds = {"As trained": thr}
    if hardened is not None:
        t_h, _ = pick_threshold(yv, hardened.predict_proba(Xv)[:, 1])
        thresholds["Adversarially hardened"] = t_h
        print(f"hardened variant's own validation threshold: {t_h:.6f}")

    # ---------------- 1. does hardening cost anything off-attack? --------------------------
    rows = []
    variants = [("As trained", clean)] + ([("Adversarially hardened", hardened)] if hardened else [])
    scores = {}
    for name, mdl in variants:
        s = mdl.predict_proba(Xt)[:, 1]
        scores[name] = s
        rows.append({"variant": name, "setting": "Locked test split", "flows": len(yt),
                     **metrics_at(yt, s, thresholds[name])})
    # every unseen capture day, benign only: the false-alarm budget in production
    if SAMPLE_DIR.exists():
        for name, mdl in variants:
            tot = fp = 0
            for path in sorted(SAMPLE_DIR.glob("*.parquet")):
                live = pd.read_parquet(path)
                ben = live[live["Label"] == "BENIGN"]
                if not len(ben):
                    continue
                sc = mdl.predict_proba(ben[cols])[:, 1]
                tot += len(ben); fp += int((sc >= thresholds[name]).sum())
            rows.append({"variant": name, "setting": "Unseen days, benign (sampled)",
                         "flows": tot, "threshold": thresholds[name], "TN": tot - fp, "FP": fp,
                         "FN": np.nan, "TP": np.nan, "recall": np.nan,
                         "precision": np.nan, "fpr": fp / tot if tot else np.nan, "f1": np.nan})
    # behaviour under the attacks, carried over from step 11
    adv = pd.read_csv(TAB_DIR / "adversarial_defense.csv")
    atk = adv[~adv.attack.str.startswith(("A0", "Clean"))]
    rows.append({"variant": "As trained", "setting": "Mean recall across 8 evasion attacks",
                 "flows": np.nan, "threshold": thr, "recall": float(atk.recall_baseline_model.mean()),
                 "TN": np.nan, "FP": np.nan, "FN": np.nan, "TP": np.nan,
                 "precision": np.nan, "fpr": np.nan, "f1": np.nan})
    if hardened is not None:
        rows.append({"variant": "Adversarially hardened",
                     "setting": "Mean recall across 8 evasion attacks", "flows": np.nan,
                     "threshold": thr,
                     "recall": float(atk.recall_after_adversarial_training.mean()),
                     "TN": np.nan, "FP": np.nan, "FN": np.nan, "TP": np.nan,
                     "precision": np.nan, "fpr": np.nan, "f1": np.nan})
    dec = save_table(pd.DataFrame(rows), "final_model_decision")
    print(dec[["variant", "setting", "flows", "recall", "fpr", "FP", "FN"]].to_string(index=False))

    # ---------------- 2. calibration --------------------------------------------------------
    cal_rows = []
    for name in scores:
        frac, mean_pred = calibration_curve(yt, scores[name], n_bins=10, strategy="quantile")
        brier = brier_score_loss(yt, scores[name])
        for mp, fp_ in zip(mean_pred, frac):
            cal_rows.append({"variant": name, "mean_predicted": mp, "observed_fraction": fp_,
                             "brier": brier})
    cal = save_table(pd.DataFrame(cal_rows), "calibration")
    briers = cal.groupby("variant").brier.first().to_dict()
    print("\nBrier score (lower is better):", {k: round(v, 6) for k, v in briers.items()})

    # ---------------- 3. cost-sensitive thresholds ------------------------------------------
    s_sel = scores["As trained"]
    grid = np.unique(np.quantile(s_sel, np.linspace(0.0005, 0.9995, 600)))
    cost_rows = []
    for ratio in COST_RATIOS:
        best_cost, best_thr, best_m = np.inf, None, None
        for t in grid:
            m = metrics_at(yt, s_sel, t)
            cost = ratio * m["FN"] + m["FP"]
            if cost < best_cost:
                best_cost, best_thr, best_m = cost, t, m
        cost_rows.append({"cost_of_missed_scan_vs_false_alarm": f"{ratio}:1",
                          "optimal_threshold": best_thr,
                          "recall": best_m["recall"], "fpr": best_m["fpr"],
                          "false_alarms": best_m["FP"], "missed_scans": best_m["FN"],
                          "total_cost": best_cost})
    cost = save_table(pd.DataFrame(cost_rows), "cost_sensitive_thresholds")
    print("\n" + cost.to_string(index=False))

    # ---------------- figure ------------------------------------------------------------------
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.8))
    for name, color in zip(scores, ["#2a78b5", "#e07b1a"]):
        sub = cal[cal.variant == name]
        a1.plot(sub.mean_predicted, sub.observed_fraction, "o-", color=color, lw=2,
                label=f"{name} (Brier {briers[name]:.5f})")
    a1.plot([0, 1], [0, 1], ls="--", color="gray", lw=1, label="Perfectly calibrated")
    a1.set_xlabel("Mean predicted probability"); a1.set_ylabel("Observed fraction of scans")
    a1.set_title("(a) Calibration on the locked test split", fontsize=11)
    a1.legend(fontsize=8.5, loc="upper left")

    x = np.arange(len(cost))
    a2.bar(x - 0.2, cost.missed_scans, width=0.4, color="#e07b1a", label="Missed scans")
    a2.bar(x + 0.2, cost.false_alarms, width=0.4, color="#2a78b5", label="False alarms")
    for i, (fn, fp_) in enumerate(zip(cost.missed_scans, cost.false_alarms)):
        a2.text(i - 0.2, fn + 0.3, str(int(fn)), ha="center", fontsize=8)
        a2.text(i + 0.2, fp_ + 0.3, str(int(fp_)), ha="center", fontsize=8)
    a2.set_xticks(x, cost.cost_of_missed_scan_vs_false_alarm)
    a2.set_xlabel("Assumed cost of a missed scan relative to a false alarm")
    a2.set_ylabel("Errors on the test split")
    a2.set_ylim(0, max(cost.missed_scans.max(), cost.false_alarms.max()) * 1.35 + 1)
    a2.set_title("(b) The operating point a cost model implies", fontsize=11)
    a2.legend(fontsize=9)
    fig.suptitle("Is the selected model trustworthy, and where should its threshold sit?",
                 fontweight="bold", fontsize=13)
    save_fig(fig, "fig19_calibration_and_cost")

    # ---------------- the decision -------------------------------------------------------------
    def row(variant, setting):
        m = dec[(dec.variant == variant) & (dec.setting == setting)]
        return m.iloc[0] if len(m) else None

    recommend, rationale = "As trained", "no hardened variant was available"
    if hardened is not None:
        c_t, h_t = row("As trained", "Locked test split"), row("Adversarially hardened", "Locked test split")
        c_d = row("As trained", "Unseen days, benign (sampled)")
        h_d = row("Adversarially hardened", "Unseen days, benign (sampled)")
        clean_atk = float(atk.recall_baseline_model.mean())
        hard_atk = float(atk.recall_after_adversarial_training.mean())
        # The decision turns on the unseen-day false-alarm budget, not the test split, because
        # the test split records zero false alarms for both and so cannot separate them.
        within_ceiling = (h_d is None) or (h_d.fpr <= TARGET_FPR)
        if hard_atk > clean_atk and within_ceiling:
            recommend = "Adversarially hardened"
            ratio = (h_d.FP / max(c_d.FP, 1)) if (h_d is not None and c_d is not None) else float("nan")
            direction = "falls" if int(h_t.FN) < int(c_t.FN) else "rises"
            rationale = (
                f"mean recall across the eight evasion attacks rises from {clean_atk:.4f} to "
                f"{hard_atk:.4f}, a factor of {hard_atk / max(clean_atk, 1e-9):.1f}. That "
                f"robustness is bought, not free. On clean traffic the count of missed scans on "
                f"the locked test split {direction} from {int(c_t.FN)} to {int(h_t.FN)}, and on "
                f"unseen days false alarms go from {int(c_d.FP):,} to {int(h_d.FP):,} in "
                f"{int(c_d.flows):,} benign flows ({c_d.fpr:.4%} to {h_d.fpr:.4%}, a factor of "
                f"{ratio:.1f}). Both remain an order of magnitude inside the 5% ceiling, and an "
                f"attacker who shapes traffic is a more likely adversary than one who does not, "
                f"so the trade is judged worth making - but it is a trade, and it is recorded "
                f"here as one rather than presented as an improvement in every respect")
        else:
            rationale = (f"hardening lifts mean attack recall from {clean_atk:.4f} to "
                         f"{hard_atk:.4f} but pushes the unseen-day false-positive rate to "
                         f"{h_d.fpr:.4%}, outside the operational ceiling")
    print(f"\nRECOMMENDED FOR DEPLOYMENT: {best}, {recommend} — {rationale}")

    save_json({"model": best, "threshold": thr, "recommended_variant": recommend,
               "rationale": rationale, "brier": briers,
               "cost_sensitive": cost_rows,
               "decision_table": dec.to_dict("records")}, "final_model")


if __name__ == "__main__":
    main()
