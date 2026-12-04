"""Run with:  python -m pytest tests

Covers first_detection, the incremental per-source rule used in the Deliverable 4 simulation.
The point of these tests is the behaviour the simulation depends on: that a port sweep fires,
that ordinary traffic does not, that detection time is reported from the right flow, and that
the unanswered-share gate is off by default - because measurement showed scan flows in this
dataset are answered with RST and so are *less* unanswered than benign traffic.
"""
import sys
from pathlib import Path

import pandas as pd

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))
from slow_scan import first_detection  # noqa: E402

T0 = pd.Timestamp("2017-07-07 09:00:00")


def flows(src, ports, hosts=("10.9.9.9",), step_s=1, bwd=1):
    """One row per probe, cycling through the given destination hosts."""
    return pd.DataFrame({
        "src_ip": src,
        "dst_ip": [hosts[i % len(hosts)] for i in range(len(ports))],
        "dst_port": list(ports),
        "bwd_packets": bwd,
        "timestamp": [T0 + pd.Timedelta(seconds=i * step_s) for i in range(len(ports))],
    })


def test_port_sweep_is_flagged():
    det = first_detection(flows("a", range(1, 201)), min_ports=50)
    assert det.iloc[0].flagged
    assert det.iloc[0].distinct_ports == 200


def test_narrow_traffic_is_not_flagged():
    # 500 flows but only three distinct ports: a busy client, not a sweep.
    det = first_detection(flows("a", [80, 443, 53] * 200), min_ports=50)
    assert not det.iloc[0].flagged


def test_detection_fires_on_the_threshold_flow_not_later():
    det = first_detection(flows("a", range(1, 101), step_s=60), min_ports=50)
    r = det.iloc[0]
    assert r.flows_until_flagged == 50
    assert r.minutes_until_flagged == 49.0        # 50th probe, one per minute from t=0


def test_ports_per_host_separates_a_sweep_from_a_spread():
    sweep = first_detection(flows("sweep", range(1, 201), hosts=("10.9.9.9",)),
                            min_ports=50, min_ports_per_host=100)
    spread = first_detection(flows("spread", range(1, 201),
                                   hosts=tuple(f"10.9.9.{i}" for i in range(1, 51))),
                             min_ports=50, min_ports_per_host=100)
    assert sweep.iloc[0].flagged, "200 ports on one host is a sweep"
    assert not spread.iloc[0].flagged, "200 ports across 50 hosts is not"


def test_unanswered_gate_is_off_by_default():
    # Every probe is answered (bwd=1), as CICIDS2017 PortScan flows are. The rule must still
    # fire, which is precisely what the Deliverable 2 formulation got wrong.
    det = first_detection(flows("a", range(1, 201), bwd=1), min_ports=50)
    assert det.iloc[0].failed_ratio == 0.0
    assert det.iloc[0].flagged


def test_unanswered_gate_still_available_when_asked_for():
    answered = first_detection(flows("a", range(1, 201), bwd=1), min_ports=50, min_failed=0.8)
    assert not answered.iloc[0].flagged
    silent = first_detection(flows("a", range(1, 201), bwd=0), min_ports=50, min_failed=0.8)
    assert silent.iloc[0].flagged


def test_sources_are_scored_independently():
    two = pd.concat([flows("scanner", range(1, 201)), flows("client", [80, 443] * 100)])
    det = first_detection(two, min_ports=50).set_index("src_ip")
    assert det.loc["scanner"].flagged
    assert not det.loc["client"].flagged


if __name__ == "__main__":
    import traceback
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    bad = 0
    for fn in fns:
        try:
            fn(); print(f"PASS {fn.__name__}")
        except Exception:
            bad += 1; print(f"FAIL {fn.__name__}"); traceback.print_exc()
    print(f"\n{len(fns) - bad}/{len(fns)} passed")
    sys.exit(1 if bad else 0)
