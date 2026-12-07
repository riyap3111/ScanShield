# Model card — ScanShield port-scan detector

**Version** Deliverable 4 (final), December 2026 · **Owners** NetSentries (Riya Sanjiv Pradhan, Ojas Prashant Suratkar) · **Repository** <https://github.com/riyap3111/ScanShield>

Every number below is produced by the pipeline and committed under `outputs/`; the source
table is named next to each block. Nothing here is typed by hand.

---

## What it is

A supervised binary classifier over CICFlowMeter bidirectional flow records. Input is one
flow; output is a score in [0, 1] for "this flow is port-scan reconnaissance", thresholded
into an alert. No packet payload is read.

**Ship it as a two-member ensemble**, not as a single model:

| Member | Trained on | Threshold | Purpose |
|---|---|---|---|
| Hardened | 254,271 rows: the training split plus adversarially shaped copies | 0.9839 | Accuracy on traffic the attacker has not reshaped |
| Invariant | 23 target-controlled features only | 0.9981 (recommended) or 0.6252 (as shipped by step 18) | Evidence the attacker cannot author |

An alert is raised **if either member fires**. The two read deliberately different evidence,
so they fail on different attacks (`outputs/tables/adversarial_defense.csv`).

## Intended use

Detect TCP port-scan reconnaissance in flow records and rank the alerts for a human analyst.
**Decision support only.**

## Out-of-scope use

- Automated blocking or rate-limiting of any kind, at any tier.
- Detecting other attack classes. The model is highly specific to scanning: of 334,807
  other-attack flows across seven unseen days, it flags 120.
- Attributing intent or identity.
- Flows from an exporter other than CICFlowMeter, whose columns are not the same
  measurements under different names.

## Inputs

108 features: 78 original CICFlowMeter columns + 28 engineered + 2 sentinel flags marking
the `-1` initial-TCP-window value (`outputs/tables/engineered_features.csv`,
`data_dictionary.csv`). Every original column is retained. Features are partitioned by who
controls them — 55 attacker-controlled, 30 mixed, 23 target-controlled
(`feature_control_partition.csv`); the invariant member sees only the last group.

## Training data

CICIDS2017, Friday 7 July 2017 afternoon (Canadian Institute for Cybersecurity).
286,467 raw flows → 213,602 after eight logged cleaning steps → 149,521 used for training.
Lab-generated traffic; no real user data. Target: BENIGN vs PortScan, 42.5% positive after
de-duplication. Class imbalance is handled with balanced class weights, not resampling.
De-duplication runs **before** the split, so no flow appears in both
(`cleaning_log.csv`, `cleaning_reconciliation.csv`, `split_summary.csv`).

## Evaluation data

- **Locked test split**: 32,041 flows, same day, scored exactly once after the model and
  threshold were frozen on validation.
- **Seven other CICIDS2017 capture days**: 2,356,057 flows, of which 2,021,250 benign, with
  13 attack types never seen in training and no PortScan label — so these measure false
  alarms, not recall (`generalization_by_day.csv`, `ensemble_alert_volume.csv`).
- **Eight evasion attacks** on the 13,604 held-out scan flows: timing ×10/×100/×1,000,
  payload padding 24 B/64 B, TCP-window reshaping, handshake mimicry, combined
  (`adversarial_results.csv`).

## Metrics

Locked test split, 95% intervals from 2,000 bootstrap resamples with scan and benign flows
resampled separately (`ensemble_test_metrics.csv`, `bootstrap_ci.csv`):

| Detector | Precision | Recall | F1 | False-alarm rate | FP / FN |
|---|---|---|---|---|---|
| Single model (XGBoost) | 1.00000 | 0.99897 [0.99838, 0.99949] | 0.99949 | 0.0000% [0.0000%, 0.0000%] | 0 / 14 |
| Ensemble, as shipped by step 18 | 0.99495 | 0.99993 [0.99978, 1.00000] | 0.99743 | 0.3742% [0.2875%, 0.4665%] | 69 / 1 |
| **Ensemble, tightened (recommended)** | 0.99802 | 0.99971 [0.99934, 0.99993] | 0.99886 | 0.1464% [0.0975%, 0.2007%] | 27 / 4 |

The row to quote is the tightened one: it is the only ensemble point that keeps every unseen
day inside the 5% false-alarm ceiling (`tightened_ensemble.json`).

Four model families (logistic regression, Random Forest, gradient boosting, XGBoost) miss
14, 19, 22 and 14 scans respectively. Exact McNemar tests over the six pairs separate one
pair at p = 0.039, which does not survive correction for six comparisons: the families are
**not** distinguishable on this data (`miss_significance.csv`).

Seven unseen days, exact whole-day counts (`ensemble_alert_volume.csv`,
`ensemble_monitoring.json`):

| Detector | Benign alerts | Benign false-alarm rate | Worst single day |
|---|---|---|---|
| Single model | 1,038 | 0.0514% | 0.405% (Thursday PM) |
| Ensemble, invariant threshold 0.6252 | 39,415 | 1.9500% | **12.874% (Thursday PM) — breaches the 5% ceiling** |
| Ensemble, invariant threshold 0.9981 | 12,702 | 0.6284% | 4.410% (Thursday PM) |

Under evasion (`ensemble_operating_curve.csv`): worst-case recall 0.9996 at the looser
threshold, 0.9868 at the recommended one; the single model falls to 0.0000 on the combined
attack.

## Cost

`speed_complexity.csv`, `compute_limits.csv`. One laptop CPU (Apple Silicon), no GPU.

| Model | Train (s, 149,521 rows) | Inference (s / 1,000 flows) | Size (MB) |
|---|---|---|---|
| Logistic regression | 0.43 | 0.0010 | 0.007 |
| Random Forest | 18.52 | 0.0025 | 2.871 |
| Gradient Boosting | 27.81 | 0.0031 | 0.855 |
| XGBoost | 2.48 | 0.0012 | 0.267 |
| Ensemble | 5.42 | 0.0021 | 0.627 |

Scoring 2,356,057 flows end to end — load, clean, engineer, score both members — took 49 s
at about 48,000 flows/s and peaked at 4,183 MB of resident memory. The limiting factor is
CSV parsing and feature engineering, not inference; memory rather than time is what would
force a chunked reader on a larger capture.

## Limitations

1. **A patient attacker still wins.** A scan paced beyond one probe per 91 seconds escapes
   every stage inside a 24-hour correlation window (637 s at a seven-day window).
2. **The ensemble costs about 12× the false alarms** of the single model at the recommended
   operating point, and the 5% ceiling — not analyst capacity — is what picks that point.
   One unseen day breaches the ceiling at the looser setting.
3. **One lab network, one week, 2017, one scanning tool.** No modern capture was validated.
4. **The allowlist and per-source aggregation were never tested on real data**, because the
   public release carries no source IP or timestamp. Slow-scan results come from a
   controlled simulation that keeps every flow's real feature vector and classifier and
   synthesises only host attribution and arrival times.
5. **Recall is weakest where it matters most.** Of the 14 missed scans, 11 drew a reply and
   7 carried payload — probes that found an open service.
6. **Calibration is dataset-specific.** Brier 0.000023 here; scores would need
   re-calibrating on any new network before the review tiers mean anything.

## Ethical and privacy considerations

Flow metadata only: no payload is read and no user identity is needed. Source addresses,
once the IP-bearing release is used, should be stored as keyed hashes outside a short
investigation buffer. No automated blocking at any tier — a human confirms or rejects every
alert. Subgroup review across service group, flow size, capture period and capture day found
no group materially disadvantaged (`subgroup_summary.csv`), but the data has no demographic
attributes, so this is a performance-parity check and not a fairness audit.

## Monitoring needs

`monitoring_plan_ensemble.csv`. Recalibrated on the ensemble, not the single model:

| Signal | Baseline measured | Trigger |
|---|---|---|
| Alert volume | 16–11,130 alerts/day across 7 unseen days | >33,390/day, or any alert from a source and port that normally produce none |
| Benign false-alarm rate | 0.6284%; worst day 4.410% | >5% on any day, or >2× the worst observed day for 2 days running |
| Ensemble member disagreement | The invariant member raises most alerts | Either member's share moves >20 points month on month |
| Feature drift (PSI) | 37 of 108 features cross the investigate line on some day | PSI > 0.25 for 2 consecutive days, or > 0.1 for a week |
| Analyst-confirmed precision | — | Confirmed-true rate on sampled alerts below 90% over a month |
| Model freshness | — | Scheduled review every 90 days regardless of other signals |

A drift alert triggers a human look, never an automatic retrain.

## Reproducing these numbers

```bash
bash run_all.sh      # steps 01-22 from the raw CSVs; step 08 takes about an hour
python -m pytest tests
```

`random_state = 42` throughout. Dependencies are pinned in `requirements.txt` (Python
3.9.6). The raw data is not redistributed; `data/README.md` gives the source and SHA256 of
all eight capture files.

## License

MIT — see [LICENSE](LICENSE).
