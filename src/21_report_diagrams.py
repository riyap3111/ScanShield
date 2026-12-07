"""Step 21: the diagrams and the split-out confusion matrices the final report was missing.

Four figures, all sized to the report's 6.3 in text column so they render at 1:1 instead
of being downscaled, which is what made the earlier multi-panel figures hard to read:

  fig21_pipeline            what the system does end to end, for Section 1
  fig22_response_workflow   the seven response stages, for Section 10, replacing the
                            numbered list that said the same thing in twice the space
  fig23_confusion_pair      the selected model and the ensemble side by side. The ensemble
                            had no confusion matrix anywhere in the report
  fig10b_model_comparison   Figure 3 without its cramped third panel, which now lives in
                            fig23, so the two remaining panels can be shown twice as large

Outputs: figures/fig21_pipeline.png, fig22_response_workflow.png,
         fig23_confusion_pair.png, fig10b_model_comparison.png
"""
import json

import joblib
import matplotlib
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import matplotlib.pyplot as plt
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_curve

from config import PROC_DIR, SPLIT_FILE, MET_DIR, TAB_DIR, TARGET
from utils import save_fig, style, select_model

MODEL_DIR = PROC_DIR / "models"
COL_W = 6.3                      # report text column, inches
INK = "#1f2a37"
BLUE, GREEN, ORANGE, GREY = "#2a78b5", "#4c9f70", "#e07b1a", "#8a94a6"
MODEL_COLORS = {"Logistic regression": "#2a78b5", "Random Forest": "#4c9f70",
                "Gradient Boosting": "#e07b1a", "XGBoost": "#8e5ea2"}


def box(ax, x, y, w, h, text, face="#ffffff", edge=INK, fs=7.4, weight="normal", lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.03",
                                linewidth=lw, edgecolor=edge, facecolor=face, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            color=INK, zorder=3, fontweight=weight, linespacing=1.35)


def arrow(ax, p, q, color=INK, style="-|>", rad=0.0, lw=1.0, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=9, linewidth=lw,
                                 color=color, zorder=1, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=1.5, shrinkB=1.5))


def blank(figsize, ylim=(0, 1)):
    fig, ax = plt.subplots(figsize=figsize)
    # A little padding past the data limits, or round box corners and the rightmost
    # box's edge get clipped by bbox_inches="tight".
    ax.set_xlim(-0.015, 1.015); ax.set_ylim(*ylim)
    ax.axis("off"); ax.grid(False)
    return fig, ax


def pipeline():
    """Section 1: flow records in, ranked analyst queue out."""
    fig, ax = blank((COL_W, 2.05), ylim=(-0.04, 1.14))
    y, h = 0.50, 0.30

    box(ax, 0.000, y, 0.150, h, "Flow records\nNetFlow / IPFIX /\nCICFlowMeter",
        face="#eef4fa", edge=BLUE)
    box(ax, 0.192, y, 0.140, h, "Clean and\nde-duplicate\n286k to 214k", face="#f7f8fa")
    box(ax, 0.374, y, 0.130, h, "108 features\n78 original\n+ 28 + 2 flags", face="#f7f8fa")

    box(ax, 0.560, 0.74, 0.185, 0.24, "Hardened model\nall 108 features",
        face="#eef6f1", edge=GREEN)
    box(ax, 0.560, 0.26, 0.185, 0.24, "Invariant model\n23 target-controlled",
        face="#eef6f1", edge=GREEN)

    box(ax, 0.790, y, 0.072, h, "OR", face="#fdf3e8", edge=ORANGE, weight="bold", fs=8.5)
    box(ax, 0.898, y, 0.102, h, "Ranked\nanalyst\nqueue", face="#fdf3e8", edge=ORANGE,
        weight="bold")

    arrow(ax, (0.150, y + h / 2), (0.192, y + h / 2))
    arrow(ax, (0.332, y + h / 2), (0.374, y + h / 2))
    arrow(ax, (0.504, y + h / 2), (0.560, 0.86), rad=0.16)
    arrow(ax, (0.504, y + h / 2), (0.560, 0.38), rad=-0.16)
    arrow(ax, (0.745, 0.86), (0.790, y + h / 2 + 0.04), rad=-0.16)
    arrow(ax, (0.745, 0.38), (0.790, y + h / 2 - 0.04), rad=0.16)
    arrow(ax, (0.862, y + h / 2), (0.898, y + h / 2))

    # The per-source stage runs beside the per-flow path over hours, not inside it.
    box(ax, 0.374, 0.00, 0.371, 0.17,
        "Per-source aggregation, hours to days", face="#f2f2f6", edge=GREY, fs=6.6)
    arrow(ax, (0.745, 0.085), (0.949, y), color=GREY, ls="--", rad=-0.12)

    ax.text(0.5, 1.09, "ScanShield, end to end: flow metadata only, no payload read, "
            "a human decision at the end", ha="center", va="center", fontsize=7.6,
            fontweight="bold", color=INK)
    save_fig(fig, "fig21_pipeline")


def workflow():
    """Section 10: the seven response stages, with the feedback loop closed."""
    fig, ax = blank((COL_W, 1.85), ylim=(-0.02, 1.20))
    stages = [
        ("1 Score", "every flow,\nlogged", "#eef4fa", BLUE),
        ("2 Allowlist", "approved\nscanners kept", "#eef4fa", BLUE),
        ("3 Tier", "high / med /\nlow by score", "#eef4fa", BLUE),
        ("4 Correlate", "per source,\n5 m, 1 h, 24 h", "#eef4fa", BLUE),
        ("5 Review", "analyst\nconfirms", "#fdf3e8", ORANGE),
        ("6 Respond", "rate-limit or\nnotify owner", "#fdf3e8", ORANGE),
        ("7 Feed back", "verdict kept\nas a label", "#eef6f1", GREEN),
    ]
    n = len(stages)
    gap, y, h = 0.028, 0.50, 0.44
    w = (1.0 - gap * (n - 1)) / n
    for i, (title, body, face, edge) in enumerate(stages):
        x = i * (w + gap)
        box(ax, x, y, w, h, f"{title}\n\n{body}", face=face, edge=edge, fs=6.2)
        if i:
            arrow(ax, (x - gap, y + h / 2), (x, y + h / 2))

    # 7 -> 1, routed under the row: above it would run into the title, and the row itself
    # is full. Ownership is carried by the colour key rather than a label per box.
    arrow(ax, (1.0 - w / 2, y), (w / 2, y), color=GREEN, rad=-0.16, ls="--", lw=1.0)
    ax.text(0.5, 0.045, "confirmed verdicts become the training labels for the next version",
            ha="center", va="center", fontsize=6.3, color=GREEN, style="italic")
    ax.text(0.5, 1.15, "Response workflow: nothing is blocked automatically at any tier",
            ha="center", va="center", fontsize=7.6, fontweight="bold", color=INK)
    for dx, c, lab in [(-0.20, BLUE, "automatic"), (0.02, ORANGE, "human decision"),
                       (0.26, GREEN, "feeds the next model")]:
        ax.add_patch(FancyBboxPatch((0.5 + dx, 1.015), 0.018, 0.035,
                                    boxstyle="round,pad=0.004,rounding_size=0.01",
                                    linewidth=0.8, edgecolor=c, facecolor="white"))
        ax.text(0.5 + dx + 0.026, 1.033, lab, ha="left", va="center", fontsize=6.1,
                color=GREY)
    save_fig(fig, "fig22_response_workflow")


def _test_scores():
    df = pd.read_parquet(PROC_DIR / "model_matrix.parquet")
    splits = pd.read_parquet(SPLIT_FILE)
    fs = json.load(open(MET_DIR / "feature_sets_v2.json"))
    cols = fs["full"]
    inv_meta = json.load(open(MET_DIR / "invariant_model.json"))
    inv_cols = inv_meta["invariant_features"]
    m_te = (splits.strat_split == "test").values
    yte = df.loc[m_te, TARGET].values
    thr = pd.read_csv(TAB_DIR / "threshold_choice.csv").set_index("model")["threshold"].to_dict()
    best = select_model()
    slug = best.lower().replace(" ", "_")

    names = ["Logistic regression", "Random Forest", "Gradient Boosting", "XGBoost"]
    scores = {}
    for nm in names:
        mdl = joblib.load(MODEL_DIR / f"{nm.lower().replace(' ', '_')}.joblib")
        scores[nm] = mdl.predict_proba(df.loc[m_te, cols])[:, 1]
    hardened = joblib.load(MODEL_DIR / f"{slug}_hardened.joblib")
    invariant = joblib.load(MODEL_DIR / f"{slug}_invariant.joblib")
    hard_fire = hardened.predict_proba(df.loc[m_te, cols])[:, 1] >= thr[best]
    inv_score = invariant.predict_proba(df.loc[m_te, inv_cols])[:, 1]
    ens = (hard_fire | (inv_score >= float(inv_meta["threshold_invariant"]))).astype(int)
    # The recommended operating point: the invariant member tightened to the 99.9th
    # percentile of benign scores, which is what keeps every unseen day inside the 5%
    # ceiling. The looser point is kept so the two can be shown side by side.
    thr_tight = float(json.load(open(MET_DIR / "ensemble_monitoring.json"))["tightened_threshold"])
    ens_tight = (hard_fire | (inv_score >= thr_tight)).astype(int)
    return yte, scores, thr, best, names, ens, ens_tight


def confusion_pair(yte, scores, thr, best, ens_tight):
    """Panel (b) is the recommended point, not the looser one the curve starts from."""
    fig, axes = plt.subplots(1, 2, figsize=(COL_W, 2.15))
    panels = [(f"(a) {best}, the single model", (scores[best] >= thr[best]).astype(int)),
              ("(b) Ensemble at the recommended point", ens_tight)]
    for ax, (title, pred) in zip(axes, panels):
        cm = confusion_matrix(yte, pred)
        # aspect="auto" lets the cells fill the axes; the default square aspect shrinks
        # them until the labels spill over the edges.
        ax.imshow(cm, cmap="Blues", vmin=0, vmax=cm.max(), aspect="auto")
        lab = [["True negative", "False positive"], ["False negative", "True positive"]]
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{lab[i][j]}\n{cm[i, j]:,}\n{cm[i, j] / cm[i].sum() * 100:.2f}%",
                        ha="center", va="center", fontsize=7.0, linespacing=1.5,
                        color="white" if cm[i, j] > cm.max() * 0.5 else INK)
        ax.set_xticks([0, 1], ["Predicted\nBENIGN", "Predicted\nPortScan"], fontsize=7.2)
        ax.set_yticks([0, 1], ["Actual\nBENIGN", "Actual\nPortScan"], fontsize=7.2)
        ax.set_title(title, fontsize=8.2)
        ax.grid(False)
    fig.suptitle("Locked test split, 32,041 flows, scored once (percentages are of the row)",
                 fontsize=8.4, fontweight="bold")
    save_fig(fig, "fig23_confusion_pair")


def comparison_two_panel(yte, scores, thr, names):
    """Figure 3 with the confusion panel removed, so the rest can be read."""
    err = pd.DataFrame([{
        "model": n,
        "FN": int(((scores[n] < thr[n]) & (yte == 1)).sum()),
        "FP": int(((scores[n] >= thr[n]) & (yte == 0)).sum())} for n in names])

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(COL_W, 2.6))
    x = np.arange(len(err))
    b1 = a1.bar(x - 0.2, err.FN, 0.4, label="Missed scans", color="#c0504d")
    b2 = a1.bar(x + 0.2, err.FP, 0.4, label="False alarms", color=GREY)
    for bars in (b1, b2):
        for r in bars:
            a1.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.35,
                    f"{int(r.get_height())}", ha="center", fontsize=7.2, fontweight="bold")
    a1.set_xticks(x, [n.replace(" ", "\n") for n in err.model], fontsize=7)
    a1.set_ylabel("Flows misclassified\n(of 32,041)", fontsize=7.6)
    a1.set_ylim(0, max(err.FN.max(), err.FP.max()) * 1.4 + 1)
    a1.set_title("(a) Where the models actually differ", fontsize=8.2)
    a1.legend(fontsize=7, loc="upper left")
    a1.tick_params(labelsize=7)
    a1.grid(axis="x", visible=False)

    for n in names:
        pr, rc, _ = precision_recall_curve(yte, scores[n])
        a2.plot(rc, pr, color=MODEL_COLORS[n], lw=1.6, alpha=0.9,
                label=f"{n} ({average_precision_score(yte, scores[n]):.5f})")
    a2.set_xlim(0.994, 1.0008); a2.set_ylim(0.9975, 1.0004)
    a2.set_xlabel("Recall (share of scans caught)", fontsize=7.6)
    a2.set_ylabel("Precision", fontsize=7.6)
    a2.set_title("(b) Precision-recall, zoomed into the corner", fontsize=8.2)
    a2.legend(loc="lower left", fontsize=6.4, title="PR-AUC", title_fontsize=6.4)
    a2.tick_params(labelsize=7)
    save_fig(fig, "fig10b_model_comparison")


def main():
    style()
    matplotlib.rcParams.update({"axes.titleweight": "normal"})
    pipeline()
    workflow()
    yte, scores, thr, best, names, ens, ens_tight = _test_scores()
    confusion_pair(yte, scores, thr, best, ens_tight)
    comparison_two_panel(yte, scores, thr, names)
    print("wrote fig21_pipeline, fig22_response_workflow, fig23_confusion_pair, "
          "fig10b_model_comparison")


if __name__ == "__main__":
    main()
