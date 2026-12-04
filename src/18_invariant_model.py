"""Step 18 (Deliverable 4): a detector built only on evidence the attacker does not control.

Why this step exists. Step 11 attacked the deployed classifier and it collapsed: padding each
probe with 24 bytes took recall to almost nothing. Step 16 hardened it by adversarial training,
which recovered most of the loss but cost a sevenfold rise in false alarms on unseen days and
still failed against a paced scan. Both results pointed at the same root cause rather than at a
tuning problem, and this step acts on it.

The diagnosis. Every feature the model leaned on describes packets the SCANNER sends: how long
its flow lasted, how many bytes it put in, which TCP window it advertised, how it paced itself.
An attacker rewrites all of that for free, which is exactly what the evasion attacks did. The
features that describe how the TARGET answered are different in kind: a closed port replies with
RST and no payload whether the attacker likes it or not, and the attacker cannot make a closed
port return data without already owning the host they are trying to find.

The design. Features are partitioned by who controls them:

  attacker-controlled  derived from packets the scanner emits, or from timing it chooses
  target-controlled    derived from the responder's reply, which the attacker cannot forge
  mixed                depends on both sides, e.g. a rate combining a count with a duration

The invariant model is trained on the target-controlled subset alone. It should lose some clean
accuracy, because it is working with roughly a sixth of the evidence; the question this step
answers is whether it buys enough robustness to be worth that.

A correction to our own threat model falls out of the same partition. Attack A4 in step 11
"completes the handshake" by editing backward packet counts, which assumes the attacker can
change how the target responds. For a closed port that is false, and a closed port is what a
scan is looking for. A4 therefore overstates attacker capability, and the invariant model is
not expected to withstand it; that is a property of the attack, not a failure of the defence,
and it is reported as such.

Outputs:
  tables/feature_control_partition.csv, invariant_model_results.csv, cascade_results.csv
  figures/fig20_invariant_model.png
  metrics/invariant_model.json
"""
import importlib.util
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.base import clone
from sklearn.metrics import average_precision_score, confusion_matrix

SRC = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC))
from config import PROC_DIR, SPLIT_FILE, MET_DIR, TAB_DIR, TARGET, TARGET_FPR  # noqa: E402
from utils import save_table, save_json, save_fig, style, select_model  # noqa: E402

style()
MODEL_DIR = PROC_DIR / "models"
SAMPLE_DIR = PROC_DIR / "external_samples"


def _load(stem):
    spec = importlib.util.spec_from_file_location(stem.replace(".", "_"), SRC / f"{stem}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


# --------------------------------------------------------------- the partition
# Target-controlled: every column computed from the responder's packets. A host that is not
# listening answers with RST and no payload; the scanner cannot change that without already
# controlling the host it is looking for.
TARGET_PREFIXES = ("Bwd ", "Total Backward", "Total Length of Bwd", "Init_Win_bytes_backward")
TARGET_EXPLICIT = {
    "Total Backward Packets", "Total Length of Bwd Packets", "Bwd Packet Length Max",
    "Bwd Packet Length Min", "Bwd Packet Length Mean", "Bwd Packet Length Std",
    "Bwd Header Length", "Init_Win_bytes_backward", "RST Flag Count", "ACK Flag Count",
    "Avg Bwd Segment Size", "Subflow Bwd Packets", "Subflow Bwd Bytes", "ECE Flag Count",
    "no_response", "bytes_per_bwd_packet", "bwd_pkt_len_range", "rst_present",
}
# Mixed: a count the attacker controls divided by a duration they also control, or a statistic
# pooled over both directions. Excluded from the strict set, reported separately.
MIXED = {
    "Flow Bytes/s", "Flow Packets/s", "Down/Up Ratio", "Packet Length Mean", "Packet Length Std",
    "Packet Length Variance", "Min Packet Length", "Max Packet Length", "Average Packet Size",
    "Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min", "Bwd Packets/s",
    "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min",
    "total_packets", "total_bytes", "download_ratio", "fwd_bwd_packet_ratio",
    "pkts_per_sec_ratio", "flag_total", "flags_per_packet", "pkt_len_cv",
    "header_to_payload_ratio", "win_ratio", "is_empty_payload",
}


def classify(col):
    if col in TARGET_EXPLICIT or any(col.startswith(p) for p in TARGET_PREFIXES):
        if col not in MIXED:
            return "target-controlled"
    if col in MIXED:
        return "mixed"
    return "attacker-controlled"


def reason(col, cls):
    if cls == "target-controlled":
        return ("Computed from the responder's packets. A closed port answers with RST and no "
                "payload regardless of how the probe was shaped.")
    if cls == "mixed":
        return ("Combines both directions, or divides a count by a duration the attacker sets, "
                "so it is partly under attacker control.")
    return "Computed from packets the scanner emits, or from timing it chooses. Freely rewritable."


def metrics_at(y, score, thr):
    pred = (score >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"recall": tp / (tp + fn) if (tp + fn) else np.nan,
            "precision": tp / (tp + fp) if (tp + fp) else np.nan,
            "fpr": fp / (fp + tn) if (fp + tn) else np.nan,
            "f1": 2 * tp / (2 * tp + fp + fn) if tp else 0.0,
            "pr_auc": average_precision_score(y, score) if len(np.unique(y)) > 1 else np.nan,
            "TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)}


def main():
    s8 = _load("08_train_models")
    s11 = _load("11_adversarial")
    feat = _load("07_feature_engineering")

    df = pd.read_parquet(PROC_DIR / "model_matrix.parquet")
    splits = pd.read_parquet(SPLIT_FILE)
    fs = json.load(open(MET_DIR / "feature_sets_v2.json"))
    cols = fs["full"]
    engineered = set(fs["engineered"])
    raw_cols = [c for c in cols if c not in engineered]

    part = pd.DataFrame({"feature": cols})
    part["control"] = part.feature.map(classify)
    part["reason"] = [reason(f, c) for f, c in zip(part.feature, part.control)]
    save_table(part.sort_values(["control", "feature"]), "feature_control_partition")
    invariant = part.loc[part.control == "target-controlled", "feature"].tolist()
    counts = part.control.value_counts().to_dict()
    print("feature partition:", counts)
    print(f"invariant set ({len(invariant)}): {', '.join(invariant[:8])} ...")

    m_tr = (splits.strat_split == "train").values
    m_va = (splits.strat_split == "val").values
    m_te = (splits.strat_split == "test").values
    ytr, yva, yte = (df.loc[m, TARGET].values for m in (m_tr, m_va, m_te))

    best = select_model()
    slug = best.lower().replace(" ", "_")
    full_model = joblib.load(MODEL_DIR / f"{slug}.joblib")
    hardened = joblib.load(MODEL_DIR / f"{slug}_hardened.joblib")
    thr_full = float(pd.read_csv(TAB_DIR / "threshold_choice.csv").set_index("model")
                     .loc[best, "threshold"])

    # ---- train the invariant model on the same configuration --------------------------
    inv = clone(full_model)
    inv.fit(df.loc[m_tr, invariant], ytr)
    thr_inv, _ = s8.pick_threshold(yva, inv.predict_proba(df.loc[m_va, invariant])[:, 1])
    joblib.dump(inv, MODEL_DIR / f"{slug}_invariant.joblib")
    print(f"invariant model trained; its own validation threshold {thr_inv:.6f}")

    variants = [("Deployed (all features)", full_model, cols, thr_full),
                ("Adversarially hardened", hardened, cols, thr_full),
                ("Invariant (target-controlled only)", inv, invariant, thr_inv)]

    # ---- clean performance -------------------------------------------------------------
    rows = []
    for name, mdl, cs, thr in variants:
        m = metrics_at(yte, mdl.predict_proba(df.loc[m_te, cs])[:, 1], thr)
        rows.append({"model": name, "setting": "Locked test split", "n_features": len(cs), **m})
        print(f"  {name:36s} clean recall {m['recall']:.4f} FPR {m['fpr']:.5f} "
              f"FP={m['FP']} FN={m['FN']}")

    # ---- false alarms on unseen days ----------------------------------------------------
    if SAMPLE_DIR.exists():
        for name, mdl, cs, thr in variants:
            tot = fp = 0
            for path in sorted(SAMPLE_DIR.glob("*.parquet")):
                live = pd.read_parquet(path)
                ben = live[live["Label"] == "BENIGN"]
                if not len(ben):
                    continue
                tot += len(ben)
                fp += int((mdl.predict_proba(ben[cs])[:, 1] >= thr).sum())
            rows.append({"model": name, "setting": "Unseen days, benign (sampled)",
                         "n_features": len(cs), "FP": fp, "TN": tot - fp,
                         "fpr": fp / tot if tot else np.nan, "recall": np.nan,
                         "precision": np.nan, "f1": np.nan, "pr_auc": np.nan,
                         "FN": np.nan, "TP": np.nan})
            print(f"  {name:36s} unseen-day FPR {fp / max(tot,1):.5f} ({fp:,} alerts)")

    # ---- every evasion attack -----------------------------------------------------------
    test_scan = df.loc[m_te & (df[TARGET] == 1).values]
    attack_rows = []
    for aname, fn, descr in s11.ATTACKS:
        pert = feat.engineer(fn(test_scan[raw_cols + [TARGET]].copy()))
        row = {"attack": aname, "realisation": descr}
        for name, mdl, cs, thr in variants:
            row[name] = float((mdl.predict_proba(pert[cs])[:, 1] >= thr).mean())
        attack_rows.append(row)
        print(f"  {aname[:40]:42s} " + "  ".join(f"{row[n]:.4f}" for n, _, _, _ in variants))
    atk = pd.DataFrame(attack_rows)


    # ---- the ensemble: alert if EITHER detector fires ------------------------------------
    # The two models fail on disjoint attacks, because they read disjoint evidence. The union
    # is therefore the design the measurements point to, and its cost is the union of their
    # false alarms, which has to be measured rather than assumed.
    ENS = "Ensemble (hardened OR invariant)"
    pert_cache = {}
    for aname, fn, _ in s11.ATTACKS:
        pert_cache[aname] = feat.engineer(fn(test_scan[raw_cols + [TARGET]].copy()))
    for r in attack_rows:
        pert = pert_cache[r["attack"]]
        fired = ((hardened.predict_proba(pert[cols])[:, 1] >= thr_full) |
                 (inv.predict_proba(pert[invariant])[:, 1] >= thr_inv))
        r[ENS] = float(fired.mean())
    atk = pd.DataFrame(attack_rows)

    # clean behaviour of the ensemble
    ens_test = ((hardened.predict_proba(df.loc[m_te, cols])[:, 1] >= thr_full) |
                (inv.predict_proba(df.loc[m_te, invariant])[:, 1] >= thr_inv)).astype(int)
    tn, fp, fn, tp = confusion_matrix(yte, ens_test, labels=[0, 1]).ravel()
    rows.append({"model": ENS, "setting": "Locked test split", "n_features": len(cols),
                 "recall": tp / (tp + fn), "precision": tp / (tp + fp) if (tp + fp) else np.nan,
                 "fpr": fp / (fp + tn), "f1": 2 * tp / (2 * tp + fp + fn),
                 "pr_auc": np.nan, "TN": int(tn), "FP": int(fp), "FN": int(fn), "TP": int(tp)})
    if SAMPLE_DIR.exists():
        tot = fpe = 0
        for path in sorted(SAMPLE_DIR.glob("*.parquet")):
            live = pd.read_parquet(path)
            ben = live[live["Label"] == "BENIGN"]
            if not len(ben):
                continue
            tot += len(ben)
            fpe += int(((hardened.predict_proba(ben[cols])[:, 1] >= thr_full) |
                        (inv.predict_proba(ben[invariant])[:, 1] >= thr_inv)).sum())
        rows.append({"model": ENS, "setting": "Unseen days, benign (sampled)",
                     "n_features": len(cols), "FP": fpe, "TN": tot - fpe,
                     "fpr": fpe / tot if tot else np.nan, "recall": np.nan,
                     "precision": np.nan, "f1": np.nan, "pr_auc": np.nan,
                     "FN": np.nan, "TP": np.nan})
        print(f"  {ENS:36s} clean FP={fp} FN={fn} | unseen-day FPR {fpe/max(tot,1):.5f} "
              f"({fpe:,} alerts)")
    variants = variants + [(ENS, None, None, None)]

    under_attack = atk[~atk.attack.str.startswith("A0")]
    means = {n: float(under_attack[n].mean()) for n, _, _, _ in variants if n in under_attack}
    worst = {n: float(under_attack[n].min()) for n, _, _, _ in variants if n in under_attack}
    save_table(pd.DataFrame(rows), "invariant_model_results")
    save_table(atk, "cascade_results")
    print("\nmean recall across the 8 attacks:", {k: round(v, 4) for k, v in means.items()})
    print("worst-case recall:              ", {k: round(v, 4) for k, v in worst.items()})

    # ---- operating curve: what does tightening the invariant member buy? -----------------
    # The ensemble's false alarms come almost entirely from the invariant model, whose own
    # threshold was chosen to maximise F1 under a 5% ceiling. Scores are computed once and the
    # threshold swept analytically, so the whole curve costs one pass over the data.
    inv_val = inv.predict_proba(df.loc[m_va, invariant])[:, 1]
    inv_test = inv.predict_proba(df.loc[m_te, invariant])[:, 1]
    hard_test = hardened.predict_proba(df.loc[m_te, cols])[:, 1] >= thr_full
    ext_scores, ext_hard, ext_n = [], [], 0
    if SAMPLE_DIR.exists():
        for path in sorted(SAMPLE_DIR.glob("*.parquet")):
            live = pd.read_parquet(path)
            ben = live[live["Label"] == "BENIGN"]
            if not len(ben):
                continue
            ext_scores.append(inv.predict_proba(ben[invariant])[:, 1])
            ext_hard.append(hardened.predict_proba(ben[cols])[:, 1] >= thr_full)
            ext_n += len(ben)
    ext_scores = np.concatenate(ext_scores) if ext_scores else np.array([])
    ext_hard = np.concatenate(ext_hard) if ext_hard else np.array([], dtype=bool)

    inv_atk_scores = {a: inv.predict_proba(pert_cache[a][invariant])[:, 1] for a, _, _ in s11.ATTACKS}
    hard_atk_fired = {a: hardened.predict_proba(pert_cache[a][cols])[:, 1] >= thr_full
                      for a, _, _ in s11.ATTACKS}
    attack_names = [a for a, _, _ in s11.ATTACKS if not a.startswith("A0")]

    sweep = []
    for q in [0.50, 0.90, 0.99, 0.995, 0.9975, 0.999, 0.9995, 0.9999]:
        t = float(np.quantile(inv_val[df.loc[m_va, TARGET].values == 0], q))
        worst_r = min(float((hard_atk_fired[a] | (inv_atk_scores[a] >= t)).mean())
                      for a in attack_names)
        mean_r = float(np.mean([float((hard_atk_fired[a] | (inv_atk_scores[a] >= t)).mean())
                                for a in attack_names]))
        ext_fpr = (float(((ext_scores >= t) | ext_hard).mean()) if ext_n else np.nan)
        te_fired = (inv_test >= t) | hard_test
        tn2, fp2, fn2, tp2 = confusion_matrix(yte, te_fired.astype(int), labels=[0, 1]).ravel()
        sweep.append({"invariant_threshold_quantile": q, "threshold": t,
                      "ensemble_worst_attack_recall": worst_r,
                      "ensemble_mean_attack_recall": mean_r,
                      "clean_test_recall": tp2 / (tp2 + fn2), "clean_test_FP": int(fp2),
                      "unseen_day_fpr": ext_fpr})
    sw = pd.DataFrame(sweep)
    print("\nensemble operating curve (invariant member's threshold swept):")
    print(sw[["invariant_threshold_quantile", "ensemble_worst_attack_recall",
              "clean_test_FP", "unseen_day_fpr"]].to_string(index=False))
    # Prefer the cheapest point that still holds worst-case recall at 0.99 or better; the
    # invariant member's default threshold is included so the curve is compared against it.
    sw = pd.concat([sw, pd.DataFrame([{
        "invariant_threshold_quantile": float("nan"), "threshold": thr_inv,
        "ensemble_worst_attack_recall": worst.get(ENS, float("nan")),
        "ensemble_mean_attack_recall": means.get(ENS, float("nan")),
        "clean_test_recall": float("nan"), "clean_test_FP": int(fp),
        "unseen_day_fpr": float(fpe / max(tot, 1)) if SAMPLE_DIR.exists() else float("nan"),
    }])], ignore_index=True)
    save_table(sw, "ensemble_operating_curve")
    ok = sw[sw.ensemble_worst_attack_recall >= 0.99]
    pick = ok.loc[ok.unseen_day_fpr.idxmin()] if len(ok) else sw.iloc[-1]
    print(f"recommended: quantile {pick.invariant_threshold_quantile} -> worst-case attack "
          f"recall {pick.ensemble_worst_attack_recall:.4f}, unseen-day FPR "
          f"{pick.unseen_day_fpr:.4%}, {int(pick.clean_test_FP)} clean false alarms")


    # ---- figure ---------------------------------------------------------------------------
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(14.5, 5.2))
    labels = [n for n, _, _, _ in variants]
    short = [l.replace("Deployed (all features)", "Deployed")
              .replace("Adversarially hardened", "Hardened")
              .replace("Invariant (target-controlled only)", "Invariant")
              .replace("Ensemble (hardened OR invariant)", "Ensemble") for l in labels]
    y = np.arange(len(under_attack))
    colors = ["#c0392b", "#e8a33d", "#2a78b5", "#2e7d32"]
    for i, (lab, col) in enumerate(zip(labels, colors)):
        a1.barh(y + (1.5 - i) * 0.21, under_attack[lab], height=0.20, color=col,
                label=short[i])
    nice = {"A1 Timing evasion, 10x slower": "Timing 10x",
            "A1 Timing evasion, 100x slower": "Timing 100x",
            "A1 Timing evasion, 1000x slower": "Timing 1000x",
            "A2 Payload padding, 24 bytes": "Padding 24 B",
            "A2 Payload padding, 64 bytes": "Padding 64 B",
            "A3 TCP window reshaping": "TCP window reshaped",
            "A4 Handshake mimicry (connect scan)": "Handshake mimicry",
            "A5 Combined (A1 100x + A2 + A3 + A4)": "All four combined"}
    a1.set_yticks(y, [nice.get(a, a[:26]) for a in under_attack.attack], fontsize=9)
    a1.invert_yaxis()
    a1.set_xlabel("Recall on held-out scan flows under attack")
    a1.set_xlim(0, 1.08)
    a1.axvline(0.90, color="gray", ls=":", lw=1)
    a1.set_title("(a) Recall under each evasion attack", fontsize=11)
    a1.legend(fontsize=8.5, loc="lower right")

    clean = pd.DataFrame(rows)
    clean_t = clean[clean.setting == "Locked test split"].set_index("model")
    labels = [l for l in labels if l in clean_t.index and l in means]
    short = short[:len(labels)]
    ext = clean[clean.setting == "Unseen days, benign (sampled)"].set_index("model")
    x = np.arange(len(labels))
    a2.bar(x - 0.21, [means[l] for l in labels], width=0.42, color="#2a78b5",
           label="Mean recall under attack")
    a2.bar(x + 0.21, [clean_t.loc[l].recall for l in labels], width=0.42, color="#9ecae1",
           label="Clean recall (test split)")
    for i, l in enumerate(labels):
        a2.text(i - 0.21, means[l] + 0.02, f"{means[l]:.3f}", ha="center", fontsize=8.5)
        a2.text(i + 0.21, clean_t.loc[l].recall + 0.02, f"{clean_t.loc[l].recall:.4f}",
                ha="center", fontsize=8.5)
        if l in ext.index:
            a2.text(i, -0.1, f"unseen-day FPR\n{ext.loc[l].fpr:.4%}", ha="center", fontsize=8,
                    color="#555")
    a2.set_xticks(x, short)
    a2.set_ylim(-0.19, 1.30)
    a2.set_ylabel("Recall")
    a2.set_title("(b) What each design trades away", fontsize=11)
    a2.legend(fontsize=8.5, loc="upper center", ncol=2, frameon=False,
              bbox_to_anchor=(0.5, 1.02))
    fig.suptitle("Training only on evidence the attacker does not control",
                 fontweight="bold", fontsize=13)
    save_fig(fig, "fig20_invariant_model")

    save_json({"partition_counts": counts, "invariant_features": invariant,
               "operating_curve": sweep,
               "recommended_point": {k: (float(v) if not isinstance(v, str) else v)
                                     for k, v in pick.to_dict().items()},
               "threshold_invariant": thr_inv, "threshold_full": thr_full,
               "mean_recall_under_attack": means, "worst_case_recall": worst,
               "clean": rows, "attacks": attack_rows}, "invariant_model")
    print("\nSaved feature_control_partition, invariant_model_results, cascade_results, fig20.")


if __name__ == "__main__":
    main()
