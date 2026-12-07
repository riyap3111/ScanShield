"""Step 22: the ensemble at the operating point we actually recommend.

Step 19 scored the ensemble at the threshold step 18 shipped. Step 20 then showed that
point breaches the 5% false-alarm ceiling on one unseen day, so the recommendation moved to
the invariant member tightened to the 99.9th percentile of benign scores. The results
table, the intervals and the confusion figure were still describing the looser point, which
is the one number set the report does not recommend.

This appends a row for the tightened point to the same two tables, so both appear side by
side and each is labelled with the threshold it belongs to.

Outputs:  tables/ensemble_test_metrics.csv, tables/bootstrap_ci.csv (rows appended)
          metrics/tightened_ensemble.json
"""
import json

import joblib
import numpy as np
import pandas as pd

from config import PROC_DIR, MET_DIR, TAB_DIR, SPLIT_FILE, TARGET, RANDOM_STATE
from utils import save_table, save_json, select_model

MODEL_DIR = PROC_DIR / "models"
N_BOOT = 2000
LOOSE_LABEL = "Ensemble, as shipped by step 18"
TIGHT_LABEL = "Ensemble, tightened (recommended)"


def rates(y, pred):
    y, pred = np.asarray(y).astype(int), np.asarray(pred).astype(int)
    tn = int(((y == 0) & (pred == 0)).sum())
    fp = int(((y == 0) & (pred == 1)).sum())
    fn = int(((y == 1) & (pred == 0)).sum())
    tp = int(((y == 1) & (pred == 1)).sum())
    recall = tp / (tp + fn)
    precision = tp / (tp + fp)
    return dict(precision=precision, recall=recall,
                f1=2 * precision * recall / (precision + recall),
                fpr=fp / (fp + tn), TN=tn, FP=fp, FN=fn, TP=tp)


def bootstrap_ci(y, pred, n_boot=N_BOOT, seed=RANDOM_STATE):
    """Percentile intervals with the two strata resampled separately, as in step 19."""
    y, pred = np.asarray(y).astype(int), np.asarray(pred).astype(int)
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    rng = np.random.default_rng(seed)
    rec = pred[rng.choice(pos, (n_boot, pos.size), replace=True)].mean(axis=1)
    fpr = pred[rng.choice(neg, (n_boot, neg.size), replace=True)].mean(axis=1)
    return (tuple(np.percentile(rec, [2.5, 97.5])), tuple(np.percentile(fpr, [2.5, 97.5])))


def main():
    df = pd.read_parquet(PROC_DIR / "model_matrix.parquet")
    splits = pd.read_parquet(SPLIT_FILE)
    cols = json.load(open(MET_DIR / "feature_sets_v2.json"))["full"]
    inv_meta = json.load(open(MET_DIR / "invariant_model.json"))
    inv_cols = inv_meta["invariant_features"]
    mon = json.load(open(MET_DIR / "ensemble_monitoring.json"))

    m_te = (splits.strat_split == "test").values
    yte = df.loc[m_te, TARGET].values
    best = select_model()
    slug = best.lower().replace(" ", "_")
    thr_full = float(pd.read_csv(TAB_DIR / "threshold_choice.csv")
                     .set_index("model").loc[best, "threshold"])
    thr_loose = float(inv_meta["threshold_invariant"])
    thr_tight = float(mon["tightened_threshold"])

    hardened = joblib.load(MODEL_DIR / f"{slug}_hardened.joblib")
    invariant = joblib.load(MODEL_DIR / f"{slug}_invariant.joblib")
    hard_fire = hardened.predict_proba(df.loc[m_te, cols])[:, 1] >= thr_full
    inv_score = invariant.predict_proba(df.loc[m_te, inv_cols])[:, 1]
    pred = (hard_fire | (inv_score >= thr_tight)).astype(int)

    row = {"model": TIGHT_LABEL, "split": "test (locked)", "n_features": len(inv_cols)}
    row.update(rates(yte, pred))
    (rl, rh), (fl, fh) = bootstrap_ci(yte, pred)
    row.update(recall_ci_low=rl, recall_ci_high=rh, fpr_ci_low=fl, fpr_ci_high=fh,
               invariant_threshold=thr_tight)

    met = pd.read_csv(TAB_DIR / "ensemble_test_metrics.csv")
    met = met[met.model != TIGHT_LABEL].copy()
    met.loc[met.model.str.startswith("Ensemble"), "model"] = LOOSE_LABEL
    if "invariant_threshold" not in met:
        met["invariant_threshold"] = np.nan
    met.loc[met.model == LOOSE_LABEL, "invariant_threshold"] = thr_loose
    met = pd.concat([met, pd.DataFrame([row])], ignore_index=True)
    save_table(met, "ensemble_test_metrics")
    save_table(met[["model", "recall", "recall_ci_low", "recall_ci_high",
                    "fpr", "fpr_ci_low", "fpr_ci_high", "FN", "FP"]], "bootstrap_ci")
    save_json({"threshold_invariant_tightened": thr_tight,
               "threshold_invariant_shipped": thr_loose,
               "threshold_hardened": thr_full,
               "test_split": {k: v for k, v in row.items() if k != "model"}},
              "tightened_ensemble")

    print(f"\n=== ensemble at the recommended point (invariant threshold {thr_tight:.4f}) ===")
    print(f"  precision {row['precision']:.5f}  recall {row['recall']:.5f} "
          f"[{rl:.5f}, {rh:.5f}]  F1 {row['f1']:.5f}")
    print(f"  FPR {row['fpr']*100:.4f}% [{fl*100:.4f}%, {fh*100:.4f}%]   "
          f"TN {row['TN']:,} FP {row['FP']} FN {row['FN']} TP {row['TP']:,}")


if __name__ == "__main__":
    main()
