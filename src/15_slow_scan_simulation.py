"""Step 15 (Deliverable 4): does per-source aggregation catch the scan the classifier cannot?

Section 6 of the Status Report established the one attack adversarial training could not repair:
a scan paced a thousand times more slowly is invisible to a per-flow classifier, because the
evidence is spread across flows that are individually unremarkable. The remedy proposed there
was per-source aggregation (src/slow_scan.py), which needs Source IP and Timestamp columns that
the MachineLearningCVE release does not carry, and which the IP-bearing CIC release would have
supplied had it been obtainable.

This script evaluates that remedy under a controlled simulation instead. What is REAL:
  * every flow's 108-feature vector, taken unmodified from the cleaned captures
  * the benign population, sampled from Monday's 502,138 genuinely benign flows
  * the scan flows, taken from the held-out test split of the PortScan capture
  * the destination ports actually recorded for each flow, so the port distribution is genuine
  * the per-flow classifier and its frozen threshold, unchanged from step 08
What is SIMULATED, because the release omits it:
  * attribution of flows to source hosts, and the destination host of each flow
  * the arrival timestamps, which set the pacing of the scan

The experiment therefore tests the aggregation logic and the operational question it answers -
how much slower can an attacker scan before the system stops noticing, and how long does
detection take - and it does not claim to validate the detector on real routed traffic.

Outputs:
  tables/slowscan_simulation.csv, slowscan_sources.csv, slowscan_two_stage.csv
  figures/fig18_slow_scan.png
  metrics/slow_scan_simulation.json
"""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import PROC_DIR, MET_DIR, TAB_DIR, TARGET, PORT_COL, RANDOM_STATE  # noqa: E402
from utils import save_table, save_json, save_fig, style, select_model  # noqa: E402
from slow_scan import first_detection  # noqa: E402

style()
MODEL_DIR = PROC_DIR / "models"
RNG = np.random.default_rng(RANDOM_STATE)

N_BENIGN_HOSTS = 400          # simulated client population
N_BENIGN_FLOWS = 120_000      # sampled from Monday
PERIOD_H = 24                 # observation window
# Probe intervals to sweep, in seconds. 1 s is an ordinary scan; 600 s is one probe every
# ten minutes, which is the regime that defeated the classifier in the Status Report.
INTERVALS_S = [1, 10, 60, 300, 600]
# The Deliverable 2 rule (>= 50 distinct ports AND >= 80% unanswered) is evaluated as proposed
# and then replaced by one calibrated on the benign population here; see calibrate_rule.
D2_MIN_PORTS, D2_MIN_FAILED = 50, 0.8
BENIGN_QUANTILE = 0.999      # the calibrated rule must sit above this much of benign behaviour
START = pd.Timestamp("2017-07-07 00:00:00")

# Timing columns stretched when a scan is paced, mirroring attack A1 in step 11.
IAT_COLS = ["Flow IAT Mean", "Flow IAT Std", "Flow IAT Max", "Flow IAT Min",
            "Fwd IAT Total", "Fwd IAT Mean", "Fwd IAT Std", "Fwd IAT Max", "Fwd IAT Min",
            "Bwd IAT Total", "Bwd IAT Mean", "Bwd IAT Std", "Bwd IAT Max", "Bwd IAT Min",
            "Active Mean", "Active Std", "Active Max", "Active Min",
            "Idle Mean", "Idle Std", "Idle Max", "Idle Min"]


def pace(df, factor):
    """Stretch a scan's per-flow timing by `factor`, as attack A1 does."""
    d = df.copy()
    d["Flow Duration"] = (d["Flow Duration"] * factor).astype("int64")
    for c in IAT_COLS:
        d[c] = d[c] * factor
    secs = (d["Flow Duration"].astype("float64") / 1e6).clip(lower=1e-9)
    total_bytes = d["Total Length of Fwd Packets"] + d["Total Length of Bwd Packets"]
    d["Flow Bytes/s"] = total_bytes / secs
    d["Flow Packets/s"] = (d["Total Fwd Packets"] + d["Total Backward Packets"]) / secs
    d["Fwd Packets/s"] = d["Total Fwd Packets"] / secs
    d["Bwd Packets/s"] = d["Total Backward Packets"] / secs
    return d


def build_benign(monday, cols):
    """A simulated client population: real benign flows attributed to synthetic hosts."""
    sample = monday.sample(min(N_BENIGN_FLOWS, len(monday)), random_state=RANDOM_STATE).copy()
    # Chatty and quiet hosts in realistic proportion rather than a uniform split.
    # Lognormal activity: a realistic spread of chatty and quiet hosts without one host
    # absorbing most of the traffic, which a Zipf draw produces and no real network shows.
    weights = RNG.lognormal(0.0, 1.1, N_BENIGN_HOSTS)
    weights /= weights.sum()
    host = RNG.choice(N_BENIGN_HOSTS, size=len(sample), p=weights)
    sample["src_ip"] = [f"10.0.{h // 256}.{h % 256}" for h in host]
    # Each client talks to a handful of servers, as real clients do.
    sample["dst_ip"] = [f"10.9.{(h * 7 + i) % 256 // 256}.{(h * 7 + i) % 256}"
                        for h, i in zip(host, RNG.integers(0, 6, len(sample)))]
    sample["dst_port"] = sample[PORT_COL].values
    sample["bwd_packets"] = sample["Total Backward Packets"].values
    offs = RNG.uniform(0, PERIOD_H * 3600, len(sample))
    sample["timestamp"] = START + pd.to_timedelta(np.sort(offs), unit="s")
    sample["is_scanner"] = False
    return sample


def build_scanner(scans, cols, interval_s, name="192.168.66.6"):
    """One host sweeping distinct ports at a fixed interval for the whole period."""
    n = min(int(PERIOD_H * 3600 / interval_s), len(scans))
    probes = scans.sample(n, random_state=RANDOM_STATE).copy()
    factor = max(1, interval_s)          # pacing stretches each flow's own timing too
    probes = pace(probes, factor)
    probes["src_ip"] = name
    probes["dst_ip"] = "10.9.9.9"        # a single target host being enumerated
    # Sweep distinct ports: the behaviour that per-source aggregation is designed to see.
    probes["dst_port"] = [(1 + i) % 65535 for i in range(n)]
    probes["bwd_packets"] = probes["Total Backward Packets"].values
    probes["timestamp"] = START + pd.to_timedelta(np.arange(n) * interval_s, unit="s")
    probes["is_scanner"] = True
    return probes


def calibrate_rule(det_benign):
    """Set the thresholds from observed benign behaviour rather than from intuition."""
    ports = float(np.quantile(det_benign.distinct_ports, BENIGN_QUANTILE))
    pph = float(np.quantile(det_benign.ports_per_host, BENIGN_QUANTILE))
    # Round outward so the rule sits clear of the benign population it was fitted to.
    return max(50, int(np.ceil(ports / 50) * 50)), max(5.0, float(np.ceil(pph / 5) * 5))


def main():
    df = pd.read_parquet(PROC_DIR / "model_matrix.parquet")
    monday = pd.read_parquet(PROC_DIR / "monday_matrix.parquet")
    splits = pd.read_parquet(PROC_DIR / "split_indices.parquet")
    fs = json.load(open(MET_DIR / "feature_sets_v2.json"))
    cols = fs["full"]

    best = select_model()
    thr = float(pd.read_csv(TAB_DIR / "threshold_choice.csv").set_index("model")
                .loc[best, "threshold"])
    model = joblib.load(MODEL_DIR / f"{best.lower().replace(' ', '_')}.joblib")
    scans = df[(splits.strat_split == "test").values & (df[TARGET] == 1).values]
    print(f"per-flow model: {best} at threshold {thr:.6f}; {len(scans):,} held-out scan flows")

    benign = build_benign(monday, cols)
    print(f"simulated population: {benign.src_ip.nunique()} hosts, {len(benign):,} benign flows "
          f"over {PERIOD_H} h")

    # Stage 1 on the benign population is fixed across the sweep.
    benign_scores = model.predict_proba(benign[cols])[:, 1]
    benign["flagged_flow"] = benign_scores >= thr
    benign_fp_sources = benign.loc[benign.flagged_flow, "src_ip"].nunique()

    # ---- calibrate the per-source rule on the benign population alone -------------------
    benign_det = first_detection(
        benign[["src_ip", "dst_ip", "dst_port", "bwd_packets", "timestamp"]],
        min_ports=10 ** 9)                      # never fires: we only want the totals
    min_ports, min_pph = calibrate_rule(benign_det)
    print(f"benign {BENIGN_QUANTILE:.1%} of sources: <= {benign_det.distinct_ports.quantile(BENIGN_QUANTILE):.0f} "
          f"distinct ports, <= {benign_det.ports_per_host.quantile(BENIGN_QUANTILE):.1f} ports/host")
    print(f"calibrated rule: >= {min_ports} distinct ports AND >= {min_pph:.0f} ports per host")

    rows, source_tables = [], []
    for interval in INTERVALS_S:
        scanner = build_scanner(scans, cols, interval)
        # ---- stage 1: the per-flow classifier ------------------------------------------
        s = model.predict_proba(scanner[cols])[:, 1]
        scanner["flagged_flow"] = s >= thr
        stage1_recall = float(scanner.flagged_flow.mean())

        world = pd.concat([benign, scanner], ignore_index=True)[
            ["src_ip", "dst_ip", "dst_port", "bwd_packets", "timestamp"]]

        # ---- the rule as proposed in Deliverable 2 (kept for the record) ----------------
        d2 = first_detection(world, min_ports=D2_MIN_PORTS, min_failed=D2_MIN_FAILED)
        d2_sc = d2[d2.src_ip == scanner.src_ip.iloc[0]].iloc[0]

        # ---- stage 2: the calibrated rule ----------------------------------------------
        det = first_detection(world, min_ports=min_ports, min_ports_per_host=min_pph)
        det["is_scanner"] = det.src_ip == scanner.src_ip.iloc[0]
        sc = det[det.is_scanner].iloc[0]
        fp_sources = int(det[~det.is_scanner].flagged.sum())
        rows.append({
            "probe_interval_s": interval,
            "probes_in_24h": len(scanner),
            "stage1_flow_recall": stage1_recall,
            "stage1_flows_detected": int(scanner.flagged_flow.sum()),
            "d2_rule_detected": bool(d2_sc.flagged),
            "stage2_source_detected": bool(sc.flagged),
            "minutes_to_detection": float(sc.minutes_until_flagged),
            "probes_before_detection": float(sc.flows_until_flagged),
            "scanner_distinct_ports": int(sc.distinct_ports),
            "scanner_ports_per_host": float(sc.ports_per_host),
            "scanner_failed_ratio": float(sc.failed_ratio),
            "benign_sources": int((~det.is_scanner).sum()),
            "stage2_false_positive_sources": fp_sources,
            "stage2_source_fpr": fp_sources / max(int((~det.is_scanner).sum()), 1),
        })
        det["probe_interval_s"] = interval
        source_tables.append(det)
        print(f"  every {interval:>4}s: stage-1 recall {stage1_recall:.4f} | D2 rule: "
              f"{'fires' if d2_sc.flagged else 'MISSES'} | calibrated rule: "
              f"{'detects' if sc.flagged else 'misses'} after "
              f"{sc.minutes_until_flagged:.0f} min | benign flagged {fp_sources}")

    # The rule needs min_ports distinct ports inside the window, so the slowest scan it can
    # ever catch follows directly from the window length. This is the design lever.
    max_interval_24h = PERIOD_H * 3600 / min_ports
    max_interval_7d = 7 * 24 * 3600 / min_ports
    print(f"\nAnalytical limit: {min_ports} ports inside a {PERIOD_H} h window means the slowest "
          f"detectable pacing is one probe per {max_interval_24h:.0f} s; widening the window to "
          f"7 days raises that to one per {max_interval_7d:.0f} s.")

    sim = save_table(pd.DataFrame(rows), "slowscan_simulation")
    save_table(pd.concat(source_tables, ignore_index=True).drop(columns=["flagged_at"]),
               "slowscan_sources")
    save_table(pd.DataFrame([{
        "stage": "1. Per-flow classifier", "what_it_sees": "one flow at a time",
        "detects_fast_scan": f"{sim.iloc[0].stage1_flow_recall:.4f} recall at "
                             f"{INTERVALS_S[0]} s spacing",
        "detects_slow_scan": f"{sim.iloc[-1].stage1_flow_recall:.4f} recall at "
                             f"{INTERVALS_S[-1]} s spacing",
        "false_positives": f"{benign_fp_sources} of {benign.src_ip.nunique()} benign sources "
                           f"produce at least one flow-level alert"},
        {"stage": "2. Per-source aggregation",
         "what_it_sees": "distinct ports and unanswered share per source over 24 h",
         "detects_fast_scan": f"{'yes' if sim.iloc[0].stage2_source_detected else 'no'}, after "
                              f"{sim.iloc[0].minutes_to_detection:.0f} min",
         "detects_slow_scan": f"{'yes' if sim.iloc[-1].stage2_source_detected else 'no'}, after "
                              f"{sim.iloc[-1].minutes_to_detection:.0f} min",
         "false_positives": f"{int(sim.stage2_false_positive_sources.max())} of "
                            f"{int(sim.iloc[0].benign_sources)} benign sources at worst"}]),
        "slowscan_two_stage")

    # ---------------- figure -----------------------------------------------------------
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.8))
    x = np.arange(len(sim))
    a1.bar(x - 0.2, sim.stage1_flow_recall * 100, width=0.4, color="#c0392b",
           label="Stage 1: per-flow classifier")
    a1.bar(x + 0.2, [100 if d else 0 for d in sim.stage2_source_detected], width=0.4,
           color="#2a78b5", label="Stage 2: per-source aggregation")
    for i, (r, d) in enumerate(zip(sim.stage1_flow_recall * 100, sim.stage2_source_detected)):
        a1.text(i - 0.2, r + 2, f"{r:.1f}", ha="center", fontsize=8)
        a1.text(i + 0.2, (100 if d else 0) + 2, "detected" if d else "missed",
                ha="center", fontsize=8)
    a1.set_xticks(x, [f"{v}s" for v in sim.probe_interval_s])
    a1.set_xlabel("Interval between probes"); a1.set_ylabel("Detection (%)")
    a1.set_ylim(0, 118)
    a1.set_title("(a) The slower the scan, the more the stages diverge", fontsize=11)
    a1.legend(fontsize=9, loc="lower left")

    ok = sim[sim.stage2_source_detected]
    a2.plot(ok.probe_interval_s, ok.minutes_to_detection, "o-", color="#2a78b5", lw=2)
    top = float(ok.minutes_to_detection.max()) if len(ok) else 1.0
    for _, r in ok.iterrows():
        below = r.minutes_to_detection > top * 0.8
        a2.annotate(f"{r.minutes_to_detection:.0f} min\n({int(r.probes_before_detection)} probes)",
                    (r.probe_interval_s, r.minutes_to_detection), textcoords="offset points",
                    xytext=(0, -26 if below else 9), ha="center", fontsize=8)
    a2.set_xscale("log"); a2.set_xlabel("Interval between probes (s, log scale)")
    a2.set_ylabel("Minutes until the source is flagged")
    a2.set_title("(b) Detection latency is the price of patience", fontsize=11)
    a2.set_ylim(0, top * 1.22)
    missed = sim[~sim.stage2_source_detected]
    if len(missed):
        a2.axvspan(missed.probe_interval_s.min() * 0.75, missed.probe_interval_s.max() * 1.4,
                   color="#c0392b", alpha=0.08)
        a2.text(missed.probe_interval_s.min() * 0.95, top * 0.5,
                "not detected\nwithin 24 h", color="#c0392b", fontsize=8.5, ha="left")
    fig.suptitle("Two-stage detection under a paced scan (simulated attribution and timing)",
                 fontweight="bold", fontsize=13)
    save_fig(fig, "fig18_slow_scan")

    save_json({"benign_hosts": int(benign.src_ip.nunique()), "benign_flows": int(len(benign)),
               "period_hours": PERIOD_H,
               "d2_rule": {"min_distinct_ports_24h": D2_MIN_PORTS,
                           "min_failed_ratio": D2_MIN_FAILED},
               "calibrated_rule": {"min_distinct_ports_24h": min_ports,
                                   "min_ports_per_host": min_pph,
                                   "fitted_on": f"benign {BENIGN_QUANTILE:.1%} quantile"},
               "per_flow_model": best, "threshold": thr,
               "benign_sources_with_flow_alert": int(benign_fp_sources),
               "benign_p999_distinct_ports": float(benign_det.distinct_ports.quantile(BENIGN_QUANTILE)),
               "benign_p999_ports_per_host": float(benign_det.ports_per_host.quantile(BENIGN_QUANTILE)),
               "max_detectable_interval_24h_s": max_interval_24h,
               "max_detectable_interval_7d_s": max_interval_7d,
               "results": rows}, "slow_scan_simulation")
    print("\nSaved slowscan_simulation, slowscan_sources, slowscan_two_stage, fig18.")


if __name__ == "__main__":
    main()
