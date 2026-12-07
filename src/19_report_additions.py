"""Step 19: the measurements the final report was missing.

Everything here is computed from the saved models and the frozen splits, so each figure
quoted in the report traces back to a committed table.

  1. The ensemble scored on the locked test split, with its own confusion matrix. Step 18
     reported the ensemble's recall and FPR but never put it in the model comparison, so
     the results table listed four single models and omitted the one we recommend.
  2. Speed and size for all four models plus the ensemble, as training seconds, inference
     seconds per 1,000 flows, and on-disk model size.
  3. Bootstrap 95% confidence intervals for recall and FPR. The point estimates differ by
     a handful of flows out of 32,041, and an interval is the honest way to say so.
  4. McNemar tests between the models' misses, which answers whether 14 vs 19 vs 22 is a
     real difference or sampling noise.
  5. A reconciliation of the cleaning row counts: 286,467 - 213,602 = 72,865 rows removed,
     against 72,353 duplicates in the raw file. The 512-row gap is explained by counting
     how many of the rows dropped earlier for inf/NaN or negative times were themselves
     duplicates.

Outputs:
  tables/ensemble_test_metrics.csv, speed_complexity.csv, bootstrap_ci.csv,
         miss_significance.csv, cleaning_reconciliation.csv
  metrics/report_additions.json
"""
import importlib.util
import json
import sys
import time
from itertools import combinations
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.base import clone

from config import (PROC_DIR, MET_DIR, TAB_DIR, RAW_DIR, SPLIT_FILE, TARGET,
                    RANDOM_STATE, EXPECTED)
from utils import save_table, save_json, select_model

MODEL_DIR = PROC_DIR / "models"
N_BOOT = 2000
SCORE_REPEATS = 5


def _load_module(stem):
    path = Path(__file__).resolve().parent / f"{stem}.py"
    spec = importlib.util.spec_from_file_location(stem.replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def confusion(y, pred):
    y, pred = np.asarray(y).astype(int), np.asarray(pred).astype(int)
    return (int(((y == 0) & (pred == 0)).sum()), int(((y == 0) & (pred == 1)).sum()),
            int(((y == 1) & (pred == 0)).sum()), int(((y == 1) & (pred == 1)).sum()))


def rates(y, pred):
    tn, fp, fn, tp = confusion(y, pred)
    recall = tp / (tp + fn) if tp + fn else np.nan
    precision = tp / (tp + fp) if tp + fp else np.nan
    fpr = fp / (fp + tn) if fp + tn else np.nan
    f1 = (2 * precision * recall / (precision + recall)
          if precision and recall and precision + recall else np.nan)
    return dict(precision=precision, recall=recall, f1=f1, fpr=fpr,
                TN=tn, FP=fp, FN=fn, TP=tp)


def bootstrap_ci(y, pred, n_boot=N_BOOT, seed=RANDOM_STATE):
    """Percentile CIs, resampling positives and negatives separately.

    Recall is a proportion over scan flows and FPR a proportion over benign flows, so the
    two strata are resampled at their own fixed sizes rather than jointly. A joint
    resample would let the class balance wander and widen both intervals for no reason.
    """
    y, pred = np.asarray(y).astype(int), np.asarray(pred).astype(int)
    pos, neg = pred[y == 1], pred[y == 0]
    rng = np.random.default_rng(seed)
    rec = pos[rng.integers(0, len(pos), (n_boot, len(pos)))].mean(axis=1)
    fpr = neg[rng.integers(0, len(neg), (n_boot, len(neg)))].mean(axis=1)
    q = lambda a: (float(np.quantile(a, 0.025)), float(np.quantile(a, 0.975)))
    return q(rec), q(fpr)


def main():
    df = pd.read_parquet(PROC_DIR / "model_matrix.parquet")
    splits = pd.read_parquet(SPLIT_FILE)
    fs = json.load(open(MET_DIR / "feature_sets_v2.json"))
    cols = fs["full"]
    inv_meta = json.load(open(MET_DIR / "invariant_model.json"))
    # Training order, not the partition table's order: a fitted booster validates the
    # column names positionally and refuses a re-sorted frame.
    invariant_cols = inv_meta["invariant_features"]

    m_tr = (splits.strat_split == "train").values
    m_te = (splits.strat_split == "test").values
    ytr, yte = df.loc[m_tr, TARGET].values, df.loc[m_te, TARGET].values
    Xte, Xte_inv = df.loc[m_te, cols], df.loc[m_te, invariant_cols]

    thr_tab = pd.read_csv(TAB_DIR / "threshold_choice.csv").set_index("model")
    best = select_model()
    slug = best.lower().replace(" ", "_")
    thr_full = float(thr_tab.loc[best, "threshold"])
    thr_inv = float(inv_meta["threshold_invariant"])

    single = ["Logistic regression", "Random Forest", "Gradient Boosting", "XGBoost"]
    models = {n: joblib.load(MODEL_DIR / f"{n.lower().replace(' ', '_')}.joblib") for n in single}
    hardened = joblib.load(MODEL_DIR / f"{slug}_hardened.joblib")
    invariant = joblib.load(MODEL_DIR / f"{slug}_invariant.joblib")

    # ---------------- 1. test-split predictions, including the ensemble -------------------
    preds, metrics = {}, []
    for name, mdl in models.items():
        thr = float(thr_tab.loc[name, "threshold"])
        preds[name] = (mdl.predict_proba(Xte)[:, 1] >= thr).astype(int)
    hard_fire = hardened.predict_proba(Xte)[:, 1] >= thr_full
    inv_fire = invariant.predict_proba(Xte_inv)[:, 1] >= thr_inv
    preds["Ensemble (hardened OR invariant)"] = (hard_fire | inv_fire).astype(int)

    for name, pred in preds.items():
        row = {"model": name, "split": "test (locked)",
               "n_features": len(invariant_cols) if name.startswith("Ensemble") else len(cols)}
        row.update(rates(yte, pred))
        (rl, rh), (fl, fh) = bootstrap_ci(yte, pred)
        row.update(recall_ci_low=rl, recall_ci_high=rh, fpr_ci_low=fl, fpr_ci_high=fh)
        metrics.append(row)
    met = pd.DataFrame(metrics)
    save_table(met, "ensemble_test_metrics")
    save_table(met[["model", "recall", "recall_ci_low", "recall_ci_high",
                    "fpr", "fpr_ci_low", "fpr_ci_high", "FN", "FP"]], "bootstrap_ci")

    print("\n=== test split, with the ensemble ===")
    for r in metrics:
        print(f"  {r['model']:34s} P={r['precision']:.5f} R={r['recall']:.5f} "
              f"F1={r['f1']:.5f} FPR={r['fpr']*100:.4f}%  "
              f"TN={r['TN']} FP={r['FP']} FN={r['FN']} TP={r['TP']}")
    print("\n=== bootstrap 95% CIs (2,000 resamples, strata resampled separately) ===")
    for r in metrics:
        print(f"  {r['model']:34s} recall {r['recall']:.5f} "
              f"[{r['recall_ci_low']:.5f}, {r['recall_ci_high']:.5f}]   "
              f"FPR {r['fpr']*100:.4f}% [{r['fpr_ci_low']*100:.4f}%, {r['fpr_ci_high']*100:.4f}%]")

    # ---------------- 2. are the miss counts distinguishable? -----------------------------
    # McNemar on scan flows only: of the flows exactly one model misses, how lopsided is the
    # split? Exact binomial, because the discordant counts are tiny.
    scan = yte == 1
    sig = []
    for a, b in combinations(single, 2):
        ma, mb = preds[a][scan] == 0, preds[b][scan] == 0
        only_a, only_b = int((ma & ~mb).sum()), int((mb & ~ma).sum())
        n = only_a + only_b
        p = binomtest(only_a, n, 0.5).pvalue if n else 1.0
        sig.append({"model_a": a, "model_b": b, "misses_a": int(ma.sum()),
                    "misses_b": int(mb.sum()), "missed_only_by_a": only_a,
                    "missed_only_by_b": only_b, "discordant": n,
                    "mcnemar_exact_p": p, "distinguishable_at_0.05": bool(p < 0.05)})
    sg = pd.DataFrame(sig)
    save_table(sg, "miss_significance")
    print("\n=== McNemar, misses on the 13,604 test scan flows ===")
    for r in sig:
        print(f"  {r['model_a']:22s} ({r['misses_a']:2d}) vs {r['model_b']:22s} "
              f"({r['misses_b']:2d})  discordant {r['discordant']:2d}  p={r['mcnemar_exact_p']:.3f}"
              f"  {'DIFFERENT' if r['distinguishable_at_0.05'] else 'not distinguishable'}")

    # ---------------- 3. speed and size, including the ensemble ---------------------------
    def time_score(mdl, X, repeats=SCORE_REPEATS):
        mdl.predict_proba(X.iloc[:256])          # warm up any lazy init
        best_t = min(_timed(mdl, X) for _ in range(repeats))
        return best_t

    def _timed(mdl, X):
        t0 = time.perf_counter()
        mdl.predict_proba(X)
        return time.perf_counter() - t0

    old = pd.read_csv(TAB_DIR / "compute_cost.csv").set_index("model")
    speed, n_te = [], len(Xte)
    for name, mdl in models.items():
        sec = time_score(mdl, Xte)
        speed.append({"model": name, "n_features": len(cols),
                      "train_seconds_149k_rows": float(old.loc[name, "fit_seconds_149k_rows"]),
                      "inference_seconds_per_1k_flows": sec / n_te * 1000,
                      "model_size_mb": float(old.loc[name, "model_size_mb"])})

    # The ensemble is its two members, so its cost is their sum; measured, not added up
    # from the single-model rows, because the invariant member reads only 23 columns.
    t_hard, t_inv = time_score(hardened, Xte), time_score(invariant, Xte_inv)
    size_hard = (MODEL_DIR / f"{slug}_hardened.joblib").stat().st_size / 1e6
    size_inv = (MODEL_DIR / f"{slug}_invariant.joblib").stat().st_size / 1e6
    t0 = time.perf_counter()
    clone(invariant).fit(df.loc[m_tr, invariant_cols], ytr)
    fit_inv = time.perf_counter() - t0

    # The hardened member is fitted on the adversarially augmented set, not the plain
    # training split, so its cost is only honest if the augmentation is rebuilt the way
    # step 11 builds it. Timing a plain refit would understate the ensemble.
    adv = _load_module("11_adversarial")
    feat_mod = _load_module("07_feature_engineering")
    rng = np.random.default_rng(RANDOM_STATE)
    train = df.loc[m_tr]
    train_scan = train[train[TARGET] == 1]
    base_cols = [c for c in df.columns if c != TARGET]
    aug_parts = []
    for fn in [lambda d: adv.a1_timing(d, rng.choice([10, 100, 1000])),
               lambda d: adv.a2_padding(d, int(rng.choice([24, 64]))),
               adv.a3_window, adv.a4_handshake, adv.a5_combined]:
        sample = train_scan.sample(frac=0.33, random_state=RANDOM_STATE)
        aug_parts.append(feat_mod.engineer(fn(sample[base_cols + [TARGET]].copy())))
    aug = pd.concat(aug_parts, ignore_index=True)
    X_aug = pd.concat([train[cols], aug[cols]], ignore_index=True)
    y_aug = np.concatenate([train[TARGET].values, aug[TARGET].values])
    t0 = time.perf_counter()
    clone(hardened).fit(X_aug, y_aug)
    fit_hard = time.perf_counter() - t0
    print(f"\n  hardened member refitted on {len(X_aug):,} augmented rows in {fit_hard:.2f}s")
    speed.append({
        "model": "Ensemble (hardened OR invariant)", "n_features": f"{len(cols)} + {len(invariant_cols)}",
        "train_seconds_149k_rows": fit_hard + fit_inv,
        "inference_seconds_per_1k_flows": (t_hard + t_inv) / n_te * 1000,
        "model_size_mb": size_hard + size_inv})
    sp = pd.DataFrame(speed)
    save_table(sp, "speed_complexity")
    print("\n=== speed and size ===")
    for r in speed:
        print(f"  {r['model']:34s} train {r['train_seconds_149k_rows']:8.2f}s   "
              f"infer {r['inference_seconds_per_1k_flows']:7.4f}s/1k   "
              f"size {r['model_size_mb']:7.3f} MB")

    # ---------------- 4. where the 512 extra removed rows come from -----------------------
    clean_mod = _load_module("02_clean")
    raw = pd.read_csv(RAW_DIR / "Friday-WorkingHours-Afternoon-PortScan_pcap_ISCX.csv.gz",
                      low_memory=False)
    raw.columns = raw.columns.str.strip()
    dup_mask_raw = raw.duplicated(keep="first")
    n_dup_raw = int(dup_mask_raw.sum())

    num = raw.select_dtypes(include=[np.number]).replace([np.inf, -np.inf], np.nan)
    bad_nan = num.isna().any(axis=1)
    neg = (raw["Flow Duration"] < 0) | (raw["Flow IAT Min"] < 0)
    dropped_early = bad_nan | (~bad_nan & neg)
    n_early = int(dropped_early.sum())
    dup_among_early = int((dropped_early & dup_mask_raw).sum())

    log = pd.read_csv(TAB_DIR / "cleaning_log.csv")
    n_dedup_step = int(log.loc[log.step == 6, "rows_removed"].iloc[0])
    total_removed = EXPECTED["rows"] - 213_602

    rec = pd.DataFrame([
        {"quantity": "Rows in the raw PortScan file", "rows": EXPECTED["rows"]},
        {"quantity": "Rows after cleaning", "rows": 213_602},
        {"quantity": "Total rows removed", "rows": total_removed},
        {"quantity": "Exact duplicate rows in the raw file", "rows": n_dup_raw},
        {"quantity": "Gap between rows removed and raw duplicates", "rows": total_removed - n_dup_raw},
        {"quantity": "Rows dropped for inf/NaN rates (step 2)",
         "rows": int(log.loc[log.step == 2, "rows_removed"].iloc[0])},
        {"quantity": "Rows dropped for negative duration or IAT (step 3)",
         "rows": int(log.loc[log.step == 3, "rows_removed"].iloc[0])},
        {"quantity": "Of those, rows that were also duplicates", "rows": dup_among_early},
        {"quantity": "Duplicates still left to remove at step 6", "rows": n_dedup_step},
    ])
    save_table(rec, "cleaning_reconciliation")
    print("\n=== cleaning reconciliation ===")
    for _, r in rec.iterrows():
        print(f"  {r['quantity']:52s} {r['rows']:>8,}")
    gap = total_removed - n_dup_raw
    print(f"\n  check: {n_early} rows dropped before dedup, {dup_among_early} of them duplicates,"
          f" so {n_early - dup_among_early} are extra removals (gap is {gap})")
    assert n_early - dup_among_early == gap, "reconciliation does not close"
    assert n_dup_raw - dup_among_early == n_dedup_step, "dedup count does not close"
    print("  reconciliation closes exactly")

    save_json({
        "ensemble_test": {k: v for k, v in metrics[-1].items() if k != "model"},
        "n_boot": N_BOOT,
        "mcnemar_any_significant": bool(sg["distinguishable_at_0.05"].any()),
        "cleaning_gap_rows": int(gap),
        "cleaning_gap_explained_by": "non-duplicate rows dropped for inf/NaN or negative times",
    }, "report_additions")


if __name__ == "__main__":
    main()
