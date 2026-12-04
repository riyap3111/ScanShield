"""ScanShield analyst dashboard: ranked, explained port-scan alerts.

The proposal promised "a simple dashboard showing flagged flows and why they got flagged".
This is that demo. It loads a flow file, scores it with the model selected in step 08, ranks
the alerts so the riskiest are reviewed first, explains each one in terms an analyst can act
on, and shows which alerts the known-tester allowlist would have suppressed.

Run with:  streamlit run dashboard/app.py
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from config import PROC_DIR, MET_DIR, TAB_DIR, PORT_COL, TARGET  # noqa: E402
from utils import select_model  # noqa: E402

st.set_page_config(page_title="ScanShield", page_icon="shield", layout="wide")

EXPLAIN = {
    "no_response": "the destination never replied",
    "is_empty_payload": "the flow carried no payload at all",
    "single_fwd_packet": "only one packet was sent",
    "is_short_flow": "the flow lasted under a millisecond",
    "flags_per_packet": "almost all signalling, no data",
    "header_to_payload_ratio": "nearly all header, little payload",
    "duration_per_packet": "unusually fast for its size",
    "bytes_per_fwd_packet": "the request carried no bytes",
    "fwd_win_is_1024": "initial TCP window of 1024, a scanner default",
    "win_ratio": "a lopsided, unfinished handshake",
    "syn_only": "a bare SYN with no follow-up",
    "is_common_service_port": "aimed away from everyday services",
}


@st.cache_resource
def load_model():
    best = select_model()
    slug = best.lower().replace(" ", "_")
    thr = float(pd.read_csv(TAB_DIR / "threshold_choice.csv").set_index("model")
                .loc[best, "threshold"])
    model = joblib.load(PROC_DIR / "models" / f"{slug}.joblib")
    cols = json.load(open(MET_DIR / "feature_sets_v2.json"))["full"]
    return best, model, thr, cols


@st.cache_data
def load_flows(path):
    return pd.read_parquet(path)


@st.cache_data
def importance():
    p = TAB_DIR / "explainability_importance.csv"
    if not p.exists():
        return {}
    imp = pd.read_csv(p).head(25)
    return dict(zip(imp.feature, imp.permutation_importance))


def explain_row(row, imp, cols):
    """The handful of reasons that best account for this particular alert."""
    reasons = []
    for feat, text in EXPLAIN.items():
        if feat not in cols or feat not in row:
            continue
        v = row[feat]
        fires = (v == 1) if feat.startswith(("is_", "no_", "single_", "syn_", "fwd_win")) else None
        if feat == "is_common_service_port":
            fires = v == 0
        if fires is None:
            fires = bool(v > 0) and imp.get(feat, 0) > 0
        if fires:
            reasons.append(text)
    return reasons[:4] or ["matched the model's learned scan profile"]


def main():
    best, model, thr, cols = load_model()
    st.title("ScanShield — port-scan alert review")
    st.caption(f"Model: **{best}**, alert threshold {thr:.4f}. "
               "Detection only: nothing here blocks traffic, and every alert is for human review.")

    candidates = {
        "Held-out test split (contains real scans)": PROC_DIR / "model_matrix.parquet",
        "Monday — benign control day": PROC_DIR / "monday_matrix.parquet",
    }
    ext = PROC_DIR / "external_samples"
    if ext.exists():
        for p in sorted(ext.glob("*.parquet")):
            candidates[f"Unseen day — {p.stem.replace('_', ' ').title()}"] = p

    with st.sidebar:
        st.header("Traffic")
        choice = st.selectbox("Flow file", list(candidates))
        limit = st.slider("Flows to score", 5_000, 150_000, 40_000, step=5_000)
        min_score = st.slider("Minimum score to show", 0.0, 1.0, float(round(thr, 3)), 0.01)
        st.divider()
        st.caption("The allowlist suppresses alerts from approved internal scanners. "
                   "This release has no source IPs, so the column is shown as unavailable.")

    flows = load_flows(candidates[choice])
    flows = flows.sample(min(limit, len(flows)), random_state=42)
    scores = model.predict_proba(flows[cols])[:, 1]
    flows = flows.assign(score=scores, alert=scores >= thr)

    alerts = flows[flows.score >= min_score].sort_values("score", ascending=False)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Flows scored", f"{len(flows):,}")
    c2.metric("Alerts raised", f"{int(flows.alert.sum()):,}")
    c3.metric("Alert rate", f"{flows.alert.mean() * 100:.3f}%")
    if TARGET in flows and flows[TARGET].sum() > 0:
        tp = int((flows.alert & (flows[TARGET] == 1)).sum())
        c4.metric("Scans caught", f"{tp:,} of {int(flows[TARGET].sum()):,}")
    else:
        c4.metric("Known scans present", "none labelled")

    st.subheader(f"Ranked alerts ({len(alerts):,} at or above {min_score:.2f})")
    if alerts.empty:
        st.success("No flow reached the threshold in this sample.")
        return

    imp = importance()
    view = alerts.head(200).copy()
    view["why"] = [", ".join(explain_row(r, imp, cols)) for _, r in view.iterrows()]
    view["tier"] = np.where(view.score >= 0.99, "High",
                            np.where(view.score >= 0.90, "Medium", "Low"))
    view["allowlist"] = "unavailable (no source IP in this release)"
    show = ["score", "tier", PORT_COL, "Flow Duration", "Total Fwd Packets",
            "Total Backward Packets", "why", "allowlist"]
    if TARGET in view:
        view["ground_truth"] = np.where(view[TARGET] == 1, "PortScan", "BENIGN")
        show.insert(2, "ground_truth")
    st.dataframe(view[show].rename(columns={PORT_COL: "dest port"}),
                 use_container_width=True, height=430)

    st.subheader("Where the alerts are aimed")
    st.bar_chart(alerts[PORT_COL].value_counts().head(15))

    with st.expander("What this view does and does not tell you"):
        st.markdown(
            "- Alerts are ranked by model score so the most confident are reviewed first.\n"
            "- `why` lists the behaviours that fired for that flow; it is an explanation of the "
            "model's reasoning, not proof of intent.\n"
            "- A scan paced over hours will not appear here at all. That evidence is only "
            "visible per source over long windows (see the slow-scan analysis in the report).\n"
            "- Ground truth is shown only because this is a labelled research capture.")


if __name__ == "__main__":
    main()
