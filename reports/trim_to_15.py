"""Cut the hand-edited final report to <= 15 pages without going below 11pt body text.

Operates on the existing docx in place, so manual edits survive. The report carries a
floor it cannot go under: 17 template-required tables, 8 figures and a 13-entry reference
list cost roughly ten pages on their own. The 15-page target is therefore met by
rewriting the prose at about half its length and tightening verbose table cells, not by
shrinking type -- body text stays at 11pt throughout.

Usage:  python reports/trim_to_15.py [path.docx]
"""
import math
import random
import sys
from pathlib import Path

import docx
from docx.shared import Inches, Pt
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

BODY_PT, TABLE_PT, CAPTION_PT, HEADING_PT = 11, 10, 10, 12
REFERENCE_PT = 10          # reference lists are conventionally set below body size
FIGURE_IN = 4.5
LINE_SPACING = 1.08
SPACE_AFTER_PT = 2
HEADING_AFTER_PT = 3
HEADING_BEFORE_PT = 5      # Word's heading style ships 12-18pt; 5pt still separates sections
MARGIN_TB, MARGIN_LR = 0.9, 0.9
SPACER_PT = 4              # empty layout paragraphs hold no text, so size is pure spacing

# Body-element index -> replacement text. None deletes the paragraph outright, because
# its content has been folded into the paragraph above it.
PROSE = {
 6: "Port scanning is how an attacker finds a way in, so catching it is early warning. ScanShield reads CICIDS2017 flow records and judges each one a scan from the shape of a connection alone, never anyone's data. Four model families were compared on 108 features; model and threshold were fixed on validation, then the test set scored once: 99.9% of scans caught with 0 false alarms, and 0.051% false alarms across 2,021,250 connections from unseen days, beating both proposal targets. The important finding was a failure: 24 bytes of padding per probe dropped detection to 0.0%, because the model had learned that a scan is small, empty and unanswered - all three the attacker's choice. So we partitioned the features by who controls them and trained a second model only on how the target replies, which cannot be faked. The two fail on different attacks, so running both lifts worst-case recall from 0% to 100.0%, at more false alarms.",
 12: 'The threat and the setting. Before attacking a service an attacker must find it, so they probe many ports to see which answer: a port scan, which precedes the damage, so catching it buys time. The assumed deployment is a company network whose sensors already export flow records (NetFlow, IPFIX, CICFlowMeter), so ScanShield works where payload inspection is blocked by encryption or policy. The user is a SOC analyst working an alert queue: the system ranks and explains, it does not decide or block. The proposal fixed the two targets this report is judged against - at least 90% of scan flows caught at no more than 5% false alarms.',
 13: None,
 14: None,
 15: None,
 17: "Source, cleaning and splits. All data is CICIDS2017 (Sharafaldin et al., 2018), a public lab capture with no real user traffic, labelled BENIGN or PortScan. Eight logged steps took the main file from 286,467 to 213,602 flows, keeping the -1 marker in the TCP window columns because 'never seen' is itself informative. The decisive finding was duplication: 72,353 rows (25%) are exact copies, and 43% of scan flows are repeats against 3% of benign ones, because a scanner sends near-identical probes. Left in, every score would be inflated, so duplicates go before the 70/15/15 split at seed 42 (149,521 / 32,040 / 32,041, each 42% scans). Leakage guards: duplicates first, tuning on train and validation only, the test set read once after threshold and model were frozen, and the unseen days of Section 6 as a check. Limits: no source IP or timestamp, which blocks host-grouped splits and testing two of our own controls; documented labelling errors (Engelen et al., 2021).",
 18: None,
 19: None,
 20: None,
 25: 'Three findings shaped everything after. No single feature separates the classes - the best scores 0.94 alone - so a one-rule detector was never going to work. The features repeat each other: 35 pairs almost perfectly correlated, ten constant columns, eight exact copies. And scan flows are tiny: median 50 microseconds, one packet each way, no payload, against 31,370 for benign traffic. Redundancy usually invites pruning, but two correlated features can still disagree on the hard cases, so we kept every original column and added 28 of our own, giving 108 inputs - ratios the counts only imply, from bytes per packet to port class.',
 26: None,
 28: 'Figure 1. Six key flow features by class, log(1 + x) scale. Takeaway: scan flows form narrow spikes at one packet, no payload and roughly 50 microseconds; benign traffic spans orders of magnitude.',
 29: None,
 31: 'Figure 2. (a) Distinct destination ports per class, (b) share of flows to ports below 1024, (c) share of PortScan flows across 20 bins of file order, a proxy for time. Takeaway: the scanner sweeps roughly 1,000 ports in one burst.',
 32: None,
 33: "The classes are distinct almost everywhere, and where they meet is a thin band of short, empty benign flows - failed or abandoned connections - which holds every error the system makes. That band is the first hint of Section 8: if 'small, empty and fast' is the evidence, a probe made bigger, fuller or slower walks out of the spike. The scanner touches about 1,000 ports, matching Nmap's default list (Lyon, 2009), while 82% of benign traffic goes below port 1024, so destination port is a strong clue that partly identifies the tool - dropping the port and TCP-window columns still leaves recall at 0.9979.",
 36: 'Four families were compared on identical data - same split, same 108 features, same protocol - differing in kind, not settings: a linear model, bagged trees, and two gradient boosting libraries, with logistic regression as the baseline so every later claim is measured against something simple. Each got a 15-candidate random search scored by five-fold cross-validation on the training split only (Pedregosa et al., 2011), searched on average precision rather than accuracy, which means little when 42.5% of rows are positive. Two decisions had to be kept off the test set: the threshold, and which model to ship. Both were made on validation by the same rule - best F1 inside the 5% false-alarm ceiling - and only then was the test set scored, once. An earlier version of our pipeline picked the winner by sorting test results, which would have chosen a different model.',
 37: None,
 41: 'Which numbers matter. The target is recall on scan flows under a 5% false-alarm ceiling; accuracy judges nothing, since calling every flow benign scores 57.5% while catching nothing. PR-AUC is the ranking measure. Everything below is the locked test split (32,041 flows), scored once.',
 46: 'Figure 3. (a) Misclassified flows per family, (b) precision-recall zoomed where the curves separate, (c) confusion matrix of the selected XGBoost model, locked test split. Takeaway: every family clears both targets, separated by a handful of flows.',
 47: 'The answer does not depend on the algorithm: the four families differ by eight flows out of 32,041, and in the kind of mistake rather than the number - the linear baseline misses the same 14 scans as the winner and adds one false alarm, while three of four raise none. What this does not show is that the system is good: a PR-AUC of 1.0000 says port scans in this capture are easy to separate, and panel (b) must be zoomed to four decimals before the curves part. The evidence that separates good systems from bad is in Sections 6 and 8. The 14 misses are not random: 11 drew a reply and 7 carried payload, so they found an open service - the detector is least reliable on the probes an attacker acts on.',
 48: None,
 49: None,
 51: 'Calibration and the operating point. Scores are well calibrated (Brier 0.000023), so 0.95 reads as roughly a 95% chance the flow is a scan, which makes the review tiers of Section 10 meaningful. The threshold maximizes F1, which assumes a missed scan and a false alarm cost the same - false in a SOC, so we re-derived it across six cost ratios. At parity the F1 threshold is optimal (0 false alarms, 14 misses); once a missed scan is worth five times a false alarm the optimum jumps to a much lower threshold catching every scan for 39 false alarms, and does not move again up to 100:1. The curve is flat because the scores are bimodal, so the decision tolerates an imprecise cost estimate.',
 53: 'Figure 4. (a) Reliability of the predicted probabilities on the locked test split; (b) the operating point implied by each assumed cost of a missed scan relative to a false alarm. Takeaway: any cost ratio at or above 5:1 implies the same low threshold.',
 56: 'The model is trained on one afternoon, so the real question is what it does elsewhere. We scored it unchanged, at the frozen threshold, on every other CICIDS2017 capture day: 2,356,057 flows, 2,021,250 benign, plus 13 attack types never seen in training. Getting there needed work - all seven files carry the same 79 columns, but every header has leading spaces and the web-attacks file is cp1252-encoded, so a normal read of its labels fails outright. The pipeline reports these differences rather than quietly patching them, then applies the same cleaning and feature code; no feature had to be dropped. No other day carries a PortScan label, so outside the main file we measure false alarms but not recall.',
 57: None,
 61: 'Figure 5. Left: false-positive rate on benign traffic for each unseen capture day against the 5% ceiling. Right: how often each unseen attack type is labelled a port scan. Takeaway: the rate holds on unseen days, and other attack families almost never trigger it.',
 62: None,
 66: "Two explanation methods that would disagree if the story were unstable - permutation importance, and SHAP for individual alerts (Lundberg & Lee, 2017) - agree. The model fires on short, empty, unanswered connections: the three behaviours the error analysis and the attacks both point at. The security insight is that this describes the 2017 Nmap SYN scan, not reconnaissance in general - an association between one tool's defaults and a label, not a cause. A causal feature would be one the attacker cannot change without giving up the scan, while every feature here changes with a command-line flag, which is the whole of Section 8.",
 67: None,
 69: 'Figure 6. Permutation importance across the model, and a worked SHAP explanation of one alert. Takeaway: the model leans on reply behaviour and flow economy rather than any single tool-specific value, and every alert can be explained to the analyst who receives it.',
 70: 'The practical value is the right-hand panel: the analyst gets the few behaviours that produced the alert, in plain words, which makes a queue reviewable rather than a list of numbers, and the shipped dashboard renders exactly that. The caution is that the same panel invites a causal reading it cannot support, and recall is uneven - 0.9394 on file-sharing ports (21, 139, 445), among the services an attacker most wants. So: treat an alert as scan-shaped traffic, not an identified attacker; read the explanation before acting; and never wire it to automatic blocking.',
 71: None,
 73: "Threat model, and the attack. The attacker does reconnaissance, assumes a flow-based detector is watching, and wants open ports without tripping it. They cannot reach the model or its training data, so poisoning is out of scope - but every feature ScanShield reads comes from packets they send: timing, payload size, TCP window and handshake completion (Lyon, 2009). Five evasion techniques applied to the 13,604 held-out scan flows broke it: mean recall fell to 0.2573, 24 bytes of padding took it from 0.9990 to 0.0004, the combined attack to 0.0000. The model had learned that a scan is short, empty and unanswered - each of the three the attacker's choice. Adversarial training treated the symptom: refitting on the shaped flows (254,271 rows) lifted mean recall to 0.8777, but false alarms rose sevenfold and 1,000x pacing still sat at 0.0526.",
 74: None,
 75: None,
 76: 'Diagnosis and fix. Every feature the classifier leaned on describes packets the scanner sends - duration, bytes offered, TCP window, pacing - which an attacker rewrites for free. How the target answered is different in kind: a closed port replies with RST and no payload whether the attacker likes it or not. So we partitioned the 108 features by who controls them - 55 attacker-controlled, 30 mixed, 23 target-controlled - and trained a second, identically configured classifier on the target-controlled subset alone: the only fifth of the evidence the attacker cannot author (outputs/tables/feature_control_partition.csv).',
 77: None,
 78: 'What happened. The invariant model is untouched by the attacks that defeated the others: recall 0.9996 under 1,000x pacing, 64-byte padding and window reshaping alike, against 0.0040, 0.0000 and 0.9963 for the deployed model, because those attacks touch no feature it reads. It is blind only to handshake mimicry (0.0000), which exposed an error in our own threat model: attack A4 edits backward packet counts, assuming the attacker can change how the target responds. Against a closed port - what a sweep looks for - that is impossible, so A4 grants a capability the attacker does not have. Reading disjoint evidence, the two models fail on disjoint attacks, so alerting when either fires covers both: worst-case recall rises from 0.0000 and 0.0526 to 0.9996, mean recall from 0.2573 to 0.9998.',
 79: None,
 80: None,
 82: 'Figure 7. (a) Recall under each evasion attack for the deployed, hardened, invariant and ensemble detectors; (b) what each design trades away. Takeaway: the two fail on disjoint attacks, so their union never falls below 0.9996.',
 83: "The price. The ensemble inherits both members' false alarms: 2.4772% on unseen days against 0.0666% for the deployed model alone - thirty-seven times the alerts, still an order of magnitude inside the 5% ceiling. Sweeping the invariant member's threshold traces the trade-off (outputs/tables/ensemble_operating_curve.csv): at the 99.9th percentile of benign scores the unseen-day rate falls to 0.8174% and worst-case recall to 0.9868. Which point to pick is a question of analyst capacity.",
 84: "Residual risk, and a rule that never fired. One avenue survives: nothing examining one flow at a time can see a scan spread so thinly that each probe is a plausible connection over many hours. The remedy is per-source aggregation, which this release cannot support directly - no source IP or timestamp - so it was evaluated in a controlled simulation keeping every flow's real feature vector and classifier, synthesizing only host attribution and arrival times. That simulation disproved a rule we had carried since Deliverable 2: at least 50 ports and at least 80% unanswered never fires, at any pacing, because 99.93% of scan flows get a reply - a host answers a closed port with RST, and CICFlowMeter counts that as an answer. It would have failed silently in production; the replacement is calibrated on benign traffic, at least 950 distinct ports at 155+ per host.",
 85: None,
 87: 'Figure 8. (a) Per-flow against per-source detection as the scan is paced more slowly; (b) how long the per-source rule takes to fire. Takeaway: aggregation catches scans the classifier cannot, but turns detection into a question of latency.',
 88: 'At one probe per second the classifier catches 99.9% of flows and aggregation confirms the source in 16 minutes. At one probe every 600 seconds the classifier collapses to 0.7%, and 950 ports inside 24 hours implies a slowest detectable pacing of one probe per 91 seconds - one per 637 seconds with a seven-day window, at the cost of holding per-source state for a week.',
 93: 'Unequal performance. This data has no demographic attributes, so we tested the dimensions that exist and carry consequence: service group, flow size, capture period and day. The worry is concrete - if false alarms piled onto one service, the team running it would absorb the disruption and stop trusting the tool. None of the 9 service groups raises a single false alarm on the test split. The real gap is recall: 0.9394 on file sharing (21, 139, 445), where 6 of 99 scans are missed, against 1.0000 elsewhere - and those are among the services an attacker most wants open, so we are weakest where it costs most.',
 94: "Right and wrong uses. Right: a ranked, explained alert queue for a human analyst. Wrong: automatic blocking, general intrusion detection, evidence of intent or identity, or flows from an incompatible exporter. A false positive here is a real user's connection being questioned; wired to a block it becomes the defender denying service to their own users. Four safeguards are requirements, not extras: human review at every tier; an allowlist that suppresses but never deletes; a rate limit so one source cannot flood the queue; and an internal, logged scoring interface, since anyone who can watch the scores can tune an evasion against them.",
 95: None,
 99: 'These thresholds are measured, not guessed - they come from the same 2.0 million unseen flows as Section 6. Alert volume is very uneven: 4 of 7 days raise nothing while the busiest raises 1,006, so a rule based on a multiple of the median would be meaningless and we band on the busiest day instead. Drift is tracked with the population stability index; 37 of 108 features cross the investigate line on some day, the largest being fwd_bwd_packet_ratio. That reflects a different mix of services, not a broken sensor - which is why a drift alert must trigger a look, never an automatic retrain. Every scored flow logs its score, model version, threshold, top features and allowlist status, so verdicts can be reused as labels.',
 100: None,
 104: '1. Score - every completed flow; score, model version, feature-set version and threshold go to the alert log (automatic).',
 105: '2. Allowlist check - alerts matching an approved scanner entry on source, port, schedule and expiry are suppressed, never deleted (automatic, audited).',
 106: '3. Tier - >= 0.99 high, 0.90-0.99 medium, below that low, grouped by source (automatic).',
 107: '4. Correlate - alerts grouped per source over 5 min, 1 h and 24 h; a source past the calibrated port thresholds escalates even if every flow scored low (src/slow_scan.py).',
 108: '5. Human review - an analyst confirms or rejects. No automatic blocking at any tier (required).',
 109: '6. Respond - external scan: rate-limit at the perimeter, open an incident. Internal: contact the owner and, if authorised, add a time-boxed allowlist entry (human-initiated).',
 110: '7. Feed back - every verdict is stored with the flow and score, forming the labeled pool for the next model.',
 114: 'Data and evaluation. One lab network, one week, 2017, one scanning tool; benign traffic is scripted, and real networks are messier in ways that would probably raise the false-alarm rate. The headline numbers saturate, so they measure how easy this dataset is more than how good the detector is, and cannot separate the four families. The random split is optimistic because the scan arrives in one burst, XGBoost got a smaller tuning budget, and threshold and model were chosen on the same validation split.',
 115: None,
 116: 'Robustness, the binding limit. A single classifier is defeated by shaping the attacker controls outright. The ensemble fixes that but costs about thirty-seven times more false alarms, and a scan paced beyond one probe per 91 seconds still escapes everything inside a 24-hour window. Both deployment controls we designed - the allowlist and per-source aggregation - could not be tested on real data, because the public release has no source IP or timestamp and the IP-bearing distribution is behind a consent form whose mirror failed certificate checks.',
 117: 'Next, in order. Get the IP-bearing release and replace the simulation with a measurement, which also unlocks the allowlist and time-based splits. Make the per-source window tunable and cost out a seven-day one, since that is the lever that moves the residual risk. Close the recall gap on file-sharing ports, validate on a modern capture, and profile the single unseen day that produced almost all our external false alarms.',
 118: None,
 120: 'The question was whether flow records alone can catch port scans reliably without burying analysts in false alarms. The answer is yes - but only if the features are chosen for who controls them, not for how well they separate the training data. The evidence: 99.9% of scans caught with 0 false alarms on a test set scored once, 0.051% false alarms across 2,021,250 unseen benign flows, and four very different model families agreeing to within a handful of flows. Both proposal targets were beaten by about an order of magnitude, and 12 of 13 commitments were met in full.',
 121: None,
 122: 'The second half had to be earned, because our first attempt failed it: 24 bytes of padding reduced detection to 0.0004. The headline accuracy had been measuring the dataset, not the detector. Fixing the cause rather than the symptom - partitioning features by who controls them - produced the ensemble, which holds worst-case recall at 0.9996 against every attack we could build. Two other findings came the same way: a rule we had carried for two deliverables never fires, and one of our own attacks gave the attacker a power they do not have.',
 123: 'What decision-makers should do. Deploy the ensemble as a ranked queue for analysts, with human review at every tier and no automatic blocking. Pick the threshold from the supplied operating curve according to how many alerts your analysts can handle. Pair it with per-source aggregation and choose the window deliberately: 24 hours catches a probe every 91 seconds, seven days every 637. This is a 2017 lab capture and the per-source stage was simulated, so the ensemble is robust against every attack we could construct - not against every attack.',
 124: None,
 146: "Work was divided by pipeline stage across all four deliverables: Riya owned the data, generalization and deployment-facing stages, Ojas owned modelling, evaluation and the adversarial work, and the decisions that shaped the conclusions were taken jointly. Each re-ran the other's scripts from the raw captures, and both verified every number against the generated tables.",
 152: None,
 154: 'Table A1. The three feature sets compared in Section 3.',
 158: 'Every commitment made in the proposal and the two interim reports. Of 13: 12 met, 1 not met.',
}

# Appendix A's "selected settings per family" table repeats the Configuration column of
# the Section 4 approach table verbatim, so it is dropped rather than shrunk. Index is
# into the original table order, applied after CELLS.
DROP_TABLES = [14]

# (table index, row, column) -> replacement cell text.
CELLS = {
 (1, 1, 1): 'Intrusion Detection Systems. Flow-level detection of TCP port-scan reconnaissance as a ranked, explained alert queue for a SOC analyst.',
 (1, 2, 1): 'CICIDS2017 Friday-afternoon PortScan capture: 286,467 raw flows, 213,602 cleaned, 78 original plus 28 engineered features (108 total), target BENIGN vs PortScan (42.5% positive).',
 (1, 3, 1): 'XGBoost, randomized search with five-fold CV. Recommended for deployment as a two-member ensemble: the adversarially hardened model plus an invariant model trained only on features the attacker cannot control, alerting if either fires.',
 (1, 4, 1): 'Recall 0.99897 at 0.0000% FPR on the locked test split (0 false alarms, 14 misses in 32,041 flows); 0.0514% FPR on 2,021,250 unseen benign flows.',
 (1, 5, 1): 'A sufficiently patient attacker. The ensemble closes the evasion attacks (worst-case recall 0.9996), but a scan paced beyond one probe per 91 s escapes every stage inside a 24-hour window, and costs about thirty-seven times more false alarms.',
 (2, 1, 3): 'One scanner, one burst, one afternoon; 25% duplicates, removed before splitting.',
 (2, 2, 3): 'All benign, so it bounds false alarms but says nothing about recall.',
 (2, 3, 3): 'Same lab and week; no PortScan label, so recall cannot be measured.',
 (3, 1, 3): 'Baseline: what a linear boundary already achieves.',
 (3, 2, 3): 'Bagged trees catch interactions a linear model cannot.',
 (3, 3, 0): 'Gradient Boosting',
 (3, 3, 3): 'A second boosting library, to test if the result is library-specific.',
 (3, 4, 1): 'colsample_bytree=0.6232, learning_rate=0.2088, max_depth=6, min_child_weight=8, n_estimators=301, reg_lambda=1.953, subsample=0.98',
 (3, 4, 3): 'SELECTED. The library named in the proposal.',
 (4, 1, 5): 'FPR 0.0054%. Baseline: 1 false alarm, 14 misses - the same 14 as the winner.',
 (4, 4, 5): 'FPR 0.0000%. Selected on validation. 0 false alarms, 14 misses.',
 (5, 1, 0): 'False alarm: none on the test split; 1,038 in 2,021,250 unseen benign flows (1,022 on Thursday PM)',
 (5, 1, 1): 'A failed or abandoned connection looks like a probe: one packet out, little back, no payload.',
 (5, 1, 2): 'Analyst time; 0.405% on the worst day.',
 (5, 1, 3): 'Profile that day; group low-tier alerts by source.',
 (5, 2, 0): 'Missed scan: probe that drew a reply (11 of 14; 7 with payload)',
 (5, 2, 1): 'A probe to an open port completes the handshake and gets data back.',
 (5, 2, 2): 'The costliest error: these probes found an open service.',
 (5, 2, 3): 'Train on connect-scan traffic; the hardened model lifts these to 0.9999.',
 (6, 1, 0): 'Held-out test split (32,041 flows)',
 (6, 1, 1): 'Same day; unseen, de-duplicated rows only.',
 (6, 1, 3): 'Both proposal criteria met. Optimistic end: the scan arrives in one burst.',
 (6, 2, 0): 'All 7 other capture days (2,356,057 flows, 13 unseen attack types)',
 (6, 2, 1): 'Different traffic mix; cp1252 fallback needed. No PortScan label, so false alarms only.',
 (6, 2, 2): 'Benign FPR 0.0514% (1,038 of 2,021,250); per day 0.0000-0.4049%. Of 334,807 other-attack flows, 120 flagged.',
 (6, 2, 3): 'Generalizes across days here, but alerts concentrate (1,022 on Thursday PM) and the detector is highly specific, so deploy it alongside other controls.',
 (7, 1, 0): 'Traffic shaping: timing (10/100/1,000x), padding (24/64 B), window reshaping, handshake mimicry, combined; 13,604 scan flows',
 (7, 1, 1): 'Black box, no poisoning. Full control of their own host: timing, payload, TCP window, handshake.',
 (7, 1, 2): 'Mean recall falls to 0.2573; worst 0.0004 (padding), 0.0000 (combined).',
 (7, 1, 3): 'Adversarial training lifts mean recall to 0.8777. A classifier on target-controlled features alone resists pacing, padding and reshaping; their union raises worst-case recall to 0.9996 at 2.48% FPR.',
 (7, 1, 4): 'A scan paced beyond one probe per 91 s still escapes within 24 h (637 s at 7 days). The ensemble costs 2.48% FPR.',
 (8, 1, 1): 'Recall and false-alarm rate across service group, flow size, capture period and day',
 (8, 1, 2): 'No service group raises a false alarm. Recall 0.9394 on file sharing vs 1.0000 elsewhere',
 (8, 1, 3): 'Add examples for the weakest group',
 (8, 2, 2): 'Top driver win_ratio; every alert ships its contributors',
 (8, 3, 1): 'Flow metadata only: no payload read or stored, no user identity',
 (8, 3, 3): 'Keyed hash when IPs are added; keep raw addresses only for triage',
 (8, 5, 1): 'No automated blocking. Every alert goes to an analyst; the allowlist suppresses but never deletes',
 (8, 7, 1): 'Scores stay internal; anyone who can read them can tune an evasion against them',
 (9, 1, 0): 'Feature drift (PSI vs training)',
 (9, 1, 2): 'ML owner checks the feature, then retrains or rolls back',
 (9, 2, 1): '>3,018 alerts/day (3x the busiest unseen day), or any alert from a normally silent source',
 (9, 2, 2): 'SOC analyst triages: real campaign or broken sensor, same day',
 (9, 5, 2): 'Incident review: the flow is replayed and added to the regression set',
 (11, 6, 1): 'A single classifier is defeated by shaping the attacker controls; the ensemble fixes that at roughly 37x the false alarms. A scan paced beyond one probe per 91 s escapes within 24 h. Slow-scan results are simulated.',
 (11, 7, 0): 'Ethics / privacy',
 (11, 7, 1): 'Flow metadata only: no payload read, no user identity. Store source addresses as keyed hashes outside a short investigation buffer. No automated blocking.',
 (12, 1, 1): 'Data acquisition, audit and cleaning; EDA and feature engineering; generalization across all seven unseen days; the slow-scan simulation; Responsible AI; monitoring; the dashboard.',
 (12, 2, 1): 'Feature sets and splits; tuning across all four families including XGBoost; evaluation, error analysis and calibration; the threat model, attacks and defence; the ensemble.',
 (12, 3, 1): "Joint: keeping every original column; PR-AUC as the search metric; freezing the threshold and model on validation; partitioning features by control. Each re-ran the other's code.",
 (13, 1, 1): 'Writing and debugging Python; drafting this report from the generated tables.',
 (13, 1, 2): 'We made every analytical decision: keeping all columns, the engineered features, PR-AUC as the search metric, recall-at-bounded-FPR, the threshold rule, the threat model, and partitioning features by control. We reviewed all generated code, re-ran the pipeline from the raw captures and verified every number against outputs/. Three corrections were ours: model selection initially read the test split; the defence initially hardened a different model from the one attacked; and the Deliverable 2 slow-scan rule was found never to fire.',
 (16, 2, 3): '0.0000% on the locked test split, 0.0514% across 2,021,250 unseen benign flows',
 (16, 3, 3): 'Four families on identical data: logistic regression, Random Forest, scikit-learn histogram gradient boosting, XGBoost',
 (16, 6, 3): 'All 78 original columns retained; 108 features in the primary set, with the pruning ablation reported',
 (16, 7, 3): 'Implemented and unit-tested (src/allowlist.py, 6 tests). Not evaluable on this release, which has no source IP column',
 (16, 7, 2): 'Met',
 (16, 8, 2): 'Met',
 (16, 8, 3): 'Implemented and evaluated in simulation: the original rule is disproved, the calibrated replacement detects pacing to about one probe per 91 s in 24 h',
 (16, 9, 3): 'Gated behind a consent form; the direct mirror fails TLS verification. Dependent work completed in simulation instead',
 (16, 12, 3): 'Features partitioned by control; an invariant model on responder evidence alone; the ensemble lifts worst-case recall from 0.0000 to 0.9996',
 (16, 13, 3): 'Unit tests across allowlist, slow-scan, feature engineering and evasion transforms; requirements.txt pinned to the versions that produced every output',
}

def balance_columns(table, text_width, floor=0.55, iters=4000):
    """Re-apportion column widths to minimise the table's height.

    A row is as tall as its tallest cell, so a long cell in a narrow column costs
    height that a wider column would absorb for free. The template's uniform widths
    leave, for example, a 319-character cell in an 18-character column. Searching the
    widths directly recovers about 1.4 pages across the report with no loss of content.
    """
    lens = [[len(c.text) for c in r.cells] for r in table.rows]
    n = len(table.columns)
    if n < 2:
        return None

    def height(widths):
        total = 0
        for row in lens:
            tallest = 1
            for j, chars in enumerate(row):
                per_line = max(6, int((widths[j] - 0.16) * 72 / 4.7))
                tallest = max(tallest, math.ceil(max(1, chars) / per_line))
            total += tallest
        return total

    best = [text_width / n] * n
    best_h = height(best)
    weights = [max(1, sum(r[j] for r in lens)) for j in range(n)]
    seed = [max(floor, text_width * w / sum(weights)) for w in weights]
    seed = [x * text_width / sum(seed) for x in seed]
    if height(seed) < best_h:
        best, best_h = seed[:], height(seed)

    cur, cur_h = best[:], best_h
    rnd = random.Random(42)
    for _ in range(iters):
        i, j = rnd.randrange(n), rnd.randrange(n)
        if i == j:
            continue
        step = rnd.choice([0.4, 0.2, 0.1, 0.05])
        if cur[i] - step < floor:
            continue
        trial = cur[:]
        trial[i] -= step
        trial[j] += step
        h = height(trial)
        if h <= cur_h:
            cur, cur_h = trial, h
            if h < best_h:
                best, best_h = trial[:], h

    table.autofit = False
    for j, w in enumerate(best):
        for row in table.rows:
            row.cells[j].width = Inches(w)
    return best


def set_mark_size(paragraph, pt):
    """Size an empty paragraph's mark.

    An empty paragraph has no run, so its height comes from the paragraph mark's own
    run properties. Setting run sizes leaves it at full body height, which is why the
    blank spacers between tables each still cost a full line.
    """
    pPr = paragraph._p.get_or_add_pPr()
    rPr = pPr.find(qn("w:rPr"))
    if rPr is None:
        rPr = OxmlElement("w:rPr")
        pPr.insert(0, rPr)
    for tag in ("w:sz", "w:szCs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rPr.append(el)
        el.set(qn("w:val"), str(int(pt * 2)))


def set_text(container, text):
    """Replace a paragraph's or cell's text, keeping the first run's formatting."""
    para = container.paragraphs[0] if hasattr(container, "paragraphs") else container
    for extra in (container.paragraphs[1:] if hasattr(container, "paragraphs") else []):
        extra._p.getparent().remove(extra._p)
    if not para.runs:
        para.add_run("")
    para.runs[0].text = text
    for run in para.runs[1:]:
        run._r.getparent().remove(run._r)


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(
        Path("reports").glob("Deliverable4_Final/*.docx"))[0]
    doc = docx.Document(path)

    for section in doc.sections:
        section.top_margin = section.bottom_margin = Inches(MARGIN_TB)
        section.left_margin = section.right_margin = Inches(MARGIN_LR)

    # Index the body in document order, so PROSE keys stay stable against the dump.
    paras = {p._p: p for p in doc.paragraphs}
    body = list(doc.element.body.iterchildren())
    indexed, i = [], 0
    for el in body:
        if el.tag == qn("w:p"):
            p = paras.get(el)
            if p is not None:
                indexed.append((i, p))
            i += 1
        elif el.tag == qn("w:tbl"):
            i += 1

    rewritten = deleted = 0
    for idx, p in indexed:
        if idx in PROSE:
            if PROSE[idx] is None:
                p._p.getparent().remove(p._p)
                deleted += 1
            else:
                set_text(p, PROSE[idx])
                rewritten += 1

    # Collapse runs of empty spacer paragraphs to one. Two blank 11pt lines between a
    # table and the next heading cost as much as three lines of prose.
    collapsed = 0
    body_els = list(doc.element.body.iterchildren())
    prev_blank = False
    for el in body_els:
        if el.tag != qn("w:p"):
            prev_blank = False
            continue
        par = paras.get(el)
        if par is None or par._p.getparent() is None:
            continue
        blank = not par.text.strip() and not par._p.findall(".//" + qn("w:drawing"))
        if blank and prev_blank:
            par._p.getparent().remove(par._p)
            collapsed += 1
            continue
        prev_blank = blank

    # Re-typeset every surviving paragraph. Body text never goes below 11pt.
    captions = headings = bodies = 0
    in_references = False
    for p in doc.paragraphs:
        pf = p.paragraph_format
        text = p.text.strip()
        is_heading = p.style.name.startswith("Heading")
        if is_heading:
            in_references = text == "References"
        is_caption = text.startswith(("Figure ", "Table "))
        has_figure = bool(p._p.findall(".//" + qn("w:drawing")))
        is_spacer = not text and not has_figure
        pf.line_spacing = 1.0 if (is_heading or has_figure or is_spacer) else LINE_SPACING
        pf.space_after = Pt(0 if is_spacer else
                            (HEADING_AFTER_PT if is_heading else SPACE_AFTER_PT))
        pf.space_before = Pt(HEADING_BEFORE_PT if is_heading else 0)
        if is_spacer:
            size = SPACER_PT
        elif is_heading:
            size = HEADING_PT
        elif is_caption:
            size = CAPTION_PT
        elif in_references:
            size = REFERENCE_PT
        else:
            size = BODY_PT
        for run in p.runs:
            run.font.size = Pt(size)
        if is_spacer:
            set_mark_size(p, SPACER_PT)
        if is_heading:
            headings += 1
        elif is_caption:
            captions += 1
        elif text:
            bodies += 1

    tables = list(doc.tables)
    for (ti, ri, ci), text in CELLS.items():
        set_text(tables[ti].rows[ri].cells[ci], text)
    for ti in sorted(DROP_TABLES, reverse=True):
        tbl = tables[ti]._tbl
        tbl.getparent().remove(tbl)
    tables = [t for i, t in enumerate(tables) if i not in DROP_TABLES]

    text_width = (doc.sections[0].page_width - doc.sections[0].left_margin
                  - doc.sections[0].right_margin) / 914400
    balanced = 0
    for table in tables:
        if balance_columns(table, text_width) is not None:
            balanced += 1
    for table in tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.line_spacing = 1.0
                    p.paragraph_format.space_after = Pt(0)
                    for run in p.runs:
                        run.font.size = Pt(TABLE_PT)

    for shape in doc.inline_shapes:
        ratio = shape.height / shape.width
        shape.width = Inches(FIGURE_IN)
        shape.height = int(Inches(FIGURE_IN) * ratio)

    doc.save(path)
    print(f"trimmed {path.name}")
    print(f"  paragraphs rewritten {rewritten}, merged away {deleted}, "
          f"blank spacers collapsed {collapsed}")
    print(f"  body {bodies} at {BODY_PT}pt, captions {captions} at {CAPTION_PT}pt, "
          f"headings {headings} at {HEADING_PT}pt")
    print(f"  {len(DROP_TABLES)} duplicate table dropped, "
          f"{len(CELLS)} table cells tightened, {balanced} tables re-columned, "
          f"figures {FIGURE_IN}in, margins {MARGIN_TB}/{MARGIN_LR}in")


if __name__ == "__main__":
    main()
