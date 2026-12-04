"""Slow-scan detection features: count distinct destination ports per source over long windows.

Problem (from the project risk review): an attacker can pace a scan, e.g. one probe every few minutes,
so that every single flow looks normal. A per-flow classifier cannot see this, because the evidence is
spread over hours.

Design: aggregate flows per source IP over several look-back windows (5 min, 1 h, 24 h) and compute
  * distinct_ports_<w>   - number of different destination ports contacted
  * distinct_hosts_<w>   - number of different destination hosts contacted
  * failed_ratio_<w>     - share of flows with no reply packets (typical of probes to closed ports)
A source that touches many distinct ports with mostly failed connections over 24 h is flagged even if
each flow is individually unremarkable.

Like the allowlist, this needs Source IP, Destination IP and Timestamp columns, which the
MachineLearningCVE release lacks. It is unit-tested on synthetic flows (tests/test_slow_scan.py) and will
be evaluated on the GeneratedLabelledFlows release.
"""
import numpy as np
import pandas as pd

WINDOWS = {"5min": "5min", "1h": "1h", "24h": "24h"}


def per_source_window_features(flows: pd.DataFrame) -> pd.DataFrame:
    """flows needs: src_ip, dst_ip, dst_port, timestamp, bwd_packets. For each flow, features are computed
    over the same source's flows in the look-back window ending at that flow (inclusive)."""
    out = flows.sort_values(["src_ip", "timestamp"]).reset_index(drop=True)
    for name, win in WINDOWS.items():
        width = pd.Timedelta(win)
        ports, hosts, failed = [], [], []
        for _, g in out.groupby("src_ip", sort=False):
            ts = g["timestamp"].to_numpy()
            starts = np.searchsorted(ts, ts - width, side="right")
            for i, lo in enumerate(starts):
                w = g.iloc[lo:i + 1]
                ports.append(w["dst_port"].nunique())
                hosts.append(w["dst_ip"].nunique())
                failed.append(float((w["bwd_packets"] == 0).mean()))
        out[f"distinct_ports_{name}"] = ports
        out[f"distinct_hosts_{name}"] = hosts
        out[f"failed_ratio_{name}"] = failed
    return out


def flag_slow_scanners(feats: pd.DataFrame, min_ports_24h: int = 50, min_failed: float = 0.8) -> pd.Series:
    """Simple starting rule (to be tuned on labeled data): many distinct ports in 24 h, mostly failed."""
    return (feats["distinct_ports_24h"] >= min_ports_24h) & (feats["failed_ratio_24h"] >= min_failed)


def first_detection(flows, min_ports=50, min_ports_per_host=0.0, min_failed=0.0):
    """Earliest moment each source satisfies the slow-scan rule, in one pass per source.

    per_source_window_features recomputes a trailing window for every flow, which is fine for a
    unit test but quadratic on deployment volumes. Where the observation period is itself the
    window (the 24 h case), the trailing window equals the running total, so the rule can be
    evaluated incrementally and the first firing time recorded exactly.

    The rule is deliberately parameterised rather than fixed. The original formulation in
    Deliverable 2 required a high share of unanswered connections, on the textbook reasoning
    that probes to closed ports go unanswered. Measurement contradicts that assumption for
    CICIDS2017: the scanned hosts answer with RST, which CICFlowMeter records as a backward
    packet, so scan flows are *less* likely to be unanswered than ordinary traffic. The
    discriminating signal is instead the breadth of the sweep - many distinct ports concentrated
    on few destination hosts - so min_failed defaults to zero and is reported as evidence rather
    than used as a gate.

    Returns one row per source with the totals reached, whether and when the rule fired, and
    how many flows that took.
    """
    rows = []
    for src, g in flows.sort_values("timestamp").groupby("src_ip", sort=False):
        ports, hosts = set(), set()
        failed = 0
        flagged_at, flagged_after = pd.NaT, np.nan
        start = g["timestamp"].iloc[0]
        for n, (_, f) in enumerate(g.iterrows(), start=1):
            ports.add(f["dst_port"])
            hosts.add(f["dst_ip"])
            failed += int(f["bwd_packets"] == 0)
            if pd.isna(flagged_at) and len(ports) >= min_ports \
                    and len(ports) / len(hosts) >= min_ports_per_host \
                    and failed / n >= min_failed:
                flagged_at, flagged_after = f["timestamp"], n
        rows.append({
            "src_ip": src, "flows": len(g), "distinct_ports": len(ports),
            "distinct_hosts": len(hosts), "ports_per_host": len(ports) / len(hosts),
            "failed_ratio": failed / len(g),
            "flagged": bool(pd.notna(flagged_at)), "flagged_at": flagged_at,
            "flows_until_flagged": flagged_after,
            "minutes_until_flagged": ((flagged_at - start).total_seconds() / 60
                                      if pd.notna(flagged_at) else np.nan),
        })
    return pd.DataFrame(rows)
