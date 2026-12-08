"""Speaker script for the in-class presentation: one slide per page, headings taken
verbatim from 05_In_Class_Presentation_Template.pptx, timings derived from word count
at a rehearsed 150 wpm (the live demo carries a fixed clicking allowance)."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

NAVY = RGBColor(0x15, 0x23, 0x3D)
BLUE = RGBColor(0x2A, 0x78, 0xB5)
GREY = RGBColor(0x5A, 0x67, 0x7D)
RED  = RGBColor(0xE2, 0x3E, 0x57)
INK  = RGBColor(0x0B, 0x10, 0x20)

WPM = 150.0
DEMO_EXTRA = 45          # seconds of clicking on the demo slide

# (deck no, deck slide title, template heading (verbatim), template block, presenter,
#  on-screen, [script paragraphs], (Q, A), extra_seconds)
S = []

S.append((1, "ScanShield (title)",
  "IS 665 CYBERSECURITY ANALYTICS",
  "Template slide 1. Project title, one-sentence description, team, track, date.",
  "Riya", "Title slide: the corridor of doors, the scanner, and ScanShield.",
  ['Good afternoon. We are NetSentries. I am Riya, this is Ojas, and our project is ScanShield.',
   'In one sentence: before an attacker breaks into a network, they test every door to see which ones open. ScanShield detects that testing, so the team can act before the attack lands.',
   'I take the problem, the build and the results. Ojas takes the stress tests and the demo.'],
  ("What track is this?",
   "Network traffic analytics on CICIDS2017 flow records. Detection, not forensics."), 0))

S.append((2, "Before a break-in, somebody tries every door",
  "The security problem and why it matters",
  "Template slide 2. Threat and stakeholder. Project question and scope.",
  "Riya", "Cartoon of the scanner trying every door, with three cards on why it is hard.",
  ['A port is a door into a machine. An attacker probes thousands of them and records which ones answer. That is a port scan, and in this capture it comes before the damage. Our stakeholder is the analyst working the alert queue.',
   'Three things make it hard. A scan is a few bytes, so it looks like an ordinary failed connection. One week of this traffic is 2.4 million connections. And an analyst who gets too many false alarms stops reading the queue.',
   'So our question. Using flow metadata alone, no payload and no addresses, can we catch 90 per cent of scans and hold false alarms under 5 per cent? Automatic blocking is out of scope. That stays a human decision.'],
  ("Why not read the packet contents?",
   "Most traffic is encrypted, and payload inspection is often blocked by policy. "
   "Metadata is what a real sensor already exports."), 0))

S.append((3, "What we built",
  "The pipeline turns raw events into reproducible evidence",
  "Template slide 4. 01 INGEST, 02 PREPARE, 03 MODEL, 04 RESPOND, plus reproducibility.",
  "Riya", "The pipeline chevrons, with the runtime and reproducibility notes.",
  ['ScanShield has four stages. Ingest takes flow records, one row per connection. Prepare cleans the data, removes duplicates, builds features and blocks leakage. Model trains a baseline and three model families on validation data only. Respond produces a ranked, explained alert queue.',
   'Reproducibility is the part we care about. The repository holds 21 numbered scripts and a test suite, and one command rebuilds every number in this talk. Scoring 2.4 million connections takes under a minute on a laptop, and a full retrain takes about an hour.'],
  ("Could someone else reproduce this?",
   "Yes. Public dataset, pinned environment, numbered scripts, and the repository link "
   "is on the last slide."), 0))

S.append((4, "The data",
  "The data supports the use case—with clear limits",
  "Template slide 3. Data profile, data-quality evidence, limitation.",
  "Riya", "The cleaning funnel: 286,467 recorded, 213,602 kept, then the 70/15/15 split.",
  ['We used CICIDS2017: seven lab capture days built to behave like an office, not real user traffic, which matters later. One row is one flow, labelled benign or PortScan, and 42 per cent are scans.',
   'One finding changed our results. A quarter of the rows, 72,353 of them, are exact duplicates, because a scanner sends near identical probes. Leaving them in would inflate every score. So duplicates go first, then the 70/15/15 split, and we opened the test set once, at the end.',
   'The limitation that constrains everything: the file carries no source IP and no timestamp.'],
  ("Why does the missing IP matter so much?",
   "Without a source we cannot group probes by who sent them, which blocks host-based "
   "splits and two of our own deployment controls."), 0))

S.append((5, "A scan behaves nothing like a real visit",
  "The pipeline turns raw events into reproducible evidence",
  "Template slide 4, block 02 PREPARE. Features and leakage controls.",
  "Riya", "Side-by-side cartoon of a normal visit and a scan.",
  ['The model reads 108 features: 78 original columns, 28 engineered, and 2 flags. We kept every original column.',
   'In plain terms, a normal visit is a conversation. It moves 231 bytes, sends packets both ways, and lasts a while. A scan is a single poke: eight bytes, two packets, one each way, and then it stops. No names, no addresses, no content, only the shape of the connection.',
   "One point for later: size, timing and emptiness are all the attacker's choice."],
  ("Did you drop weak columns?",
   "No. Every original column is kept, and the sentinel values are kept too, because "
   "never seen is itself informative."), 0))

S.append((6, "How well does it work?",
  "The final approach must beat a meaningful baseline",
  "Template slide 5, and slide 6, \u201cEvaluation should answer the security question\u201d. "
  "Baseline, candidates, final selection, test-set metrics, main conclusion.",
  "Riya", "Mistakes on the locked test set: scans missed and false alarms, five approaches.",
  ['We start with a baseline, because a score means nothing on its own. Ours is logistic regression on the same features, and here it is strong. We also tested random forest, gradient boosting and XGBoost, tuned on validation only.',
   'This chart shows mistakes on the locked test set. Dark bars are scans missed, amber bars are false alarms. XGBoost alone misses 14 and raises none. ScanShield, which is XGBoost plus a second model voting with it, misses 4 and raises 27 false alarms out of 18,410 normal flows.',
   'In plain words: recall is the share of scans we caught, 99.97 per cent. Precision, the share of alerts that are real, is 99.8. F1 balances them at 0.9989. False alarms run at 0.15 per cent, with a bootstrap interval of 0.10 to 0.20, so this is stable, not lucky.',
   'One honest point: all four families land within eight flows of each other, so scans in this capture are easy. The harder work follows.'],
  ("Why pick the ensemble if XGBoost raises no false alarms?",
   "Because of slide 9. XGBoost alone collapses under evasion. We buy robustness with "
   "27 false alarms."), 0))

S.append((7, "When it gets it wrong",
  "Errors and domain shift define the real limits",
  "Template slide 7, block Error analysis. One false positive pattern and one false "
  "negative pattern, with cause, consequence and fix.",
  "Riya", "The crowd cartoon, with the false-alarm and missed-scan cards.",
  ['False positives first: 27 benign connections that behaved like a probe. Short, one sided, no reply. That is 0.15 per cent of normal traffic, all of it from the robust half of the ensemble, and nothing is blocked, so the analyst clears it in seconds.',
   "The misses matter more. Of the single model's 14 misses, 11 drew a reply and 7 carried payload, so those probes found an open service. We are weakest on the probes an attacker would act on. The ensemble cuts 14 misses to 4."],
  ("What would you do about the remaining four?",
   "Add training examples for replied-to probes on service ports. It is the same gap as "
   "the file-sharing recall on slide 10."), 0))

S.append((8, "Days it had never seen",
  "Errors and domain shift define the real limits",
  "Template slide 7, block Generalization. Course sample against larger external data, "
  "domain shift, schema and scale, conclusion.",
  "Ojas", "Per-day false-alarm rate across seven unseen days, against the 5 per cent ceiling.",
  ['Thank you, Riya. A model that works only on its training day is not useful, so we replayed every other capture day at the frozen threshold with no retuning: 2.36 million flows, 2 million of them benign, and 13 attack types the model had never seen.',
   'The domain shift was real: leading spaces in every header and one cp1252 encoded file, which we report rather than patch quietly.',
   'Six of the seven days sit at or below 0.13 per cent false alarms. One Thursday afternoon reaches 4.4 per cent, inside our ceiling but a thin margin, so that day is written into the monitoring plan.'],
  ("Why no recall on those days?",
   "No other day carries a PortScan label, so outside the main file we can measure false "
   "alarms but not recall. We say so rather than implying coverage."), 0))

S.append((9, "We tried to sneak past it, on purpose",
  "An attacker can change inputs—so test the defense",
  "Template slide 8. Asset, attacker, attack, defense, before and after, residual risk.",
  "Ojas", "Cartoon: the disguised scanner slips past, we train on the tricks, it is caught.",
  ["The asset is the detector's judgment. The attacker is doing reconnaissance, assumes a flow detector is watching, and cannot touch our model or our data. But every feature we read comes from packets the attacker sends, so we attacked our own model: five techniques, eight variants. Slow the scan down. Pad each probe with junk bytes. Fake a completed handshake.",
   'It broke. Mean recall fell to 0.26. Twenty four bytes of padding took detection from 0.999 to near zero, and the combined attack to zero. The model had learned that a scan is small, empty and unanswered, and the attacker controls all three.',
   'The fix was not more data. We split the features by who controls them, trained a second model only on how the target replies, which cannot be faked, and ran both together. Worst case recall across every attack we built rises from zero to 98.7 per cent. That is what the 27 false alarms buy.',
   'Residual risk: this holds against every attack we could construct, not every attack.'],
  ("Why not just adversarial training?",
   "We tried it. Mean recall reached 0.88, but false alarms rose sevenfold and slow pacing "
   "still sat at 0.05. The control-based split is what held."), 0))

S.append((10, "Fair, private, and under human control",
  "Responsible use requires evidence and safeguards",
  "Template slide 9. Bias and impact, privacy and governance, explainability and oversight.",
  "Ojas", "Three safeguards, each with its evidence.",
  ['Bias. There are no demographics in this data, so we tested the groups that exist: service group, flow size, period and day. No group receives extra false alarms. Recall is uneven, though: 93.9 per cent on file sharing ports, six misses out of 99, against 100 per cent elsewhere. Those are services attackers want open, so we report the gap.',
   'Privacy. Metadata only, and every scored flow records its score, model version, threshold and top features.',
   'Oversight. The analyst sees the evidence, can override the model, and the override becomes a training label. Nothing is blocked automatically.'],
  ("Is the allow-list a security hole?",
   "It suppresses but never deletes. Suppressed alerts keep their status and the matching "
   "entry, so it stays auditable."), 0))

S.append((11, "From an alert to an action",
  "Monitoring connects detection to a response loop",
  "Template slide 10. Monitor, alert, respond, learn, with threshold, owner and action.",
  "Ojas", "The three-panel response flow, with the monitored signals and triggers.",
  ['Monitor: alert volume, false alarm rate and feature drift. Alert: ranked worst first, grouped by source, with an explanation attached. Respond: an outside scanner is rate limited at the edge and escalated, while our own IT audit goes on the allow list. Learn: the analyst verdict returns as a label.',
   'The triggers carry numbers and an owner: more than 33,390 alerts in a day, a false alarm rate above 5 per cent, or a feature drifting two days running. The ML owner investigates with the SOC lead, and nothing retrains itself.'],
  ("Eleven thousand alerts on the worst day. Is that reviewable?",
   "They are grouped by source before an analyst sees them, and on that day they come from "
   "a handful of hosts. Only the high tier is read flow by flow."), 0))

S.append((12, "The demo",
  "Demonstrate the workflow, then recommend action",
  "Template slide 11, block LIVE DEMO. Input, detection, explanation, alert and response, "
  "feedback.",
  "Ojas", "The live dashboard, with two captured screenshots as the backup.",
  ['Let me show you the system. [Switch to the dashboard.]',
   'I pick a day of traffic and ScanShield scores it live. This is the queue, riskiest first, so the analyst starts where it matters.',
   'I will open one alert. The evidence is in plain language: two packets, eight bytes, no reply, aimed at a high port. That is what the analyst reads, not a probability. The chart shows which ports the alerts target, which is how you spot a sweep.',
   '[If the dashboard stalls: these screenshots are from the running system, same flow, same numbers.]'],
  ("Is this scoring live or replaying saved results?",
   "Live. The model is loaded and scores the day you pick. Nothing is pre-computed."),
  DEMO_EXTRA))

S.append((13, "Did we do what we promised?",
  "Team contributions and presentation self-check",
  "Template slide 14, self-check. Measured against the success criteria stated on slide 2.",
  "Riya", "Thirteen commitments: twelve delivered, ten of them in full.",
  ['Back to me. We wrote down 13 commitments across the proposal and the deliverables. Twelve are delivered, ten of them in full, and both proposal targets were beaten by about two orders of magnitude.',
   'Two are partial: the allow list is designed but could not be tested, and our slow scan features reach back only one day. One we could not do, because the release with IP addresses sits behind a consent form whose mirror fails certificate checks.'],
  ("Which commitment would you most want back?",
   "The release with IP addresses. It unlocks the allow-list, per-source grouping and "
   "time-based splits at once."), 0))

S.append((14, "What it does not do yet",
  "Demonstrate the workflow, then recommend action",
  "Template slide 11, blocks LIMITATIONS and RECOMMENDATION. The two limitations that most "
  "affect use or trust, and the deployment conditions.",
  "Riya", "Three limits, each with its next step, plus the recommendation.",
  ['Two limitations affect trust most. First, a patient attacker: one probe every 91 seconds stays under a one day window. Widening the window to seven days is the lever, and we costed it. Second, this is one week of a 2017 lab capture, so the honest claim is that it works there. A modern capture is the next step.',
   'Our recommendation is deliberately modest. Deploy the ensemble as a ranked, explained queue, keep human review at every tier, no automatic blocking, and check the monitoring triggers monthly.'],
  ("What would make you recommend automatic blocking?",
   "Nothing in this design. It answers one question, whether traffic is scan shaped, and "
   "that is a reason to look, not proof of an attack."), 0))

S.append((15, "Key takeaways",
  "KEY TAKEAWAYS",
  "Template slide 12. One-sentence answer, strongest evidence, operational recommendation, "
  "most important caveat, questions.",
  "Both", "The three outcome cards and the repository link.",
  ['One sentence: flow records alone can detect port scan reconnaissance reliably, but only if you choose features by who controls them.',
   'The strongest evidence is 13,600 of 13,604 scans caught on a split we scored once, and it holds across 2 million connections the model had never seen. The recommendation is to ship it as a ranked queue with a human at every tier. The caveat that matters most is the slow, patient attacker.',
   'Everything is in the repository. Thank you, and we are glad to take questions.'],
  ("What is the single next thing you would build?",
   "The seven-day per-source window. It is the one lever that moves the residual risk."),
  0))

# ------------------------------------------------------------------ document
doc = Document()
sec = doc.sections[0]
sec.top_margin = sec.bottom_margin = Inches(0.7)
sec.left_margin = sec.right_margin = Inches(0.85)
st = doc.styles["Normal"]
st.font.name = "Calibri"; st.font.size = Pt(11.5)
st.paragraph_format.space_after = Pt(0)

def para(text, size=11.5, bold=False, italic=False, color=INK, space_before=0,
         space_after=6, spacing=1.18, align=None, caps=False):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.font.size = Pt(size); r.bold = bold; r.italic = italic; r.font.color.rgb = color
    r.font.all_caps = caps
    pf = p.paragraph_format
    pf.space_before = Pt(space_before); pf.space_after = Pt(space_after)
    pf.line_spacing = spacing
    if align is not None:
        pf.alignment = align
    return p

def rule():
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2); p.paragraph_format.space_after = Pt(8)
    pr = p._p.get_or_add_pPr()
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement
    pbdr = OxmlElement("w:pBdr"); bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single"); bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "1"); bottom.set(qn("w:color"), "2A78B5")
    pbdr.append(bottom); pr.append(pbdr)

def mmss(t):
    return f"{int(t)//60}:{int(t)%60:02d}"

RUBRIC = {
  1: "Delivery and team readiness (2)",
  2: "Problem and security significance (3)",
  3: "Technical approach and reproducibility (4)",
  4: "Technical approach and reproducibility (4)",
  5: "Technical approach and reproducibility (4)",
  6: "Results, interpretation and error analysis (5)",
  7: "Results, interpretation and error analysis (5)",
  8: "Results, interpretation and error analysis (5)",
  9: "Adversarial ML and Responsible AI (3)",
  10: "Adversarial ML and Responsible AI (3)",
  11: "Live demo and operational readiness (3)",
  12: "Live demo and operational readiness (3)",
  13: "Delivery and team readiness (2)",
  14: "Live demo and operational readiness (3)",
  15: "Delivery and team readiness (2)",
}

times, run = [], 0.0
for (n, _t, _h, _sub, _p, _o, body, _qa, extra) in S:
    words = sum(len(b.split()) for b in body)
    secs = round((words / WPM * 60 + extra) / 5) * 5
    run += secs
    times.append((secs, run))
total = run

# ---- cover
para("IS 665 CYBERSECURITY ANALYTICS", 11, True, False, BLUE, 0, 2, caps=True)
para("ScanShield: presentation script", 22, True, False, NAVY, 0, 4)
rule()
para(f"In-class presentation and demonstration. 15 slides, one per page. "
     f"Running time {mmss(total)}, inside the 10 to 12 minute window.", 12, False, True,
     GREY, 0, 10)
para("NetSentries. Riya Sanjiv Pradhan and Ojas Prashant Suratkar", 12, True, False, INK, 0, 2)
para("Speaking split: Riya takes slides 1 to 7, Ojas takes 8 to 12 including the live demo, "
     "Riya takes 13 and 14, and both of us close on 15.", 11.5, False, False, GREY, 0, 12)
para("How to use this script", 13, True, False, NAVY, 6, 4)
para("Each page is one slide. The heading on each page is the heading from the course "
     "template, so the script and the rubric line up. SAY is the spoken text. Read it aloud "
     "twice, then speak it from memory. The clock on each page is the time you should be at "
     "when you leave that slide. If you are more than 20 seconds behind at slide 8, cut the "
     "schema sentence there and the second paragraph of slide 11. IF ASKED is for the "
     "question period, not the talk.", 11.5, False, False, INK, 0, 10)
para("Pace: the clock assumes 150 words a minute, which is confident and unhurried. The demo "
     "page adds a 45 second allowance for clicking on top of its words.",
     11.5, False, True, GREY, 0, 0)

# ---- slide pages
for i, (n, dtitle, head, sub, presenter, onscreen, body, qa, extra) in enumerate(S):
    doc.add_page_break()
    secs, cum = times[i]
    para(f"SLIDE {n} OF 15   ·   DECK SLIDE: {dtitle}", 11, True, False, BLUE, 0, 2)
    para(head, 17, True, False, NAVY, 0, 3)
    rule()
    para(sub, 11, False, True, GREY, 0, 6)
    para(f"Presenter: {presenter}      Time on this slide: {mmss(secs)}      "
         f"Clock when you leave: {mmss(cum)}      Rubric: {RUBRIC[n]}",
         11, True, False, INK, 0, 8)
    para(f"ON SCREEN   {onscreen}", 11, False, True, GREY, 0, 10)
    para("SAY", 12, True, False, RED, 0, 4, caps=True)
    for b in body:
        para(b, 11.5, False, False, INK, 0, 7, 1.22)
    para("IF ASKED", 12, True, False, BLUE, 8, 4, caps=True)
    para(f"“{qa[0]}”", 11.5, False, True, GREY, 0, 2)
    para(qa[1], 11.5, False, False, INK, 0, 0)

# ---- appendix: references and AI use
doc.add_page_break()
para("APPENDIX PAGE. NOT A SLIDE. FOR THE QUESTION PERIOD", 11, True, False, BLUE, 0, 2)
para("References and AI-use disclosure", 17, True, False, NAVY, 0, 3)
rule()
para("Template slide 13. References. AI-use disclosure.", 11, False, True, GREY, 0, 8)
para("REFERENCES", 12, True, False, RED, 0, 4, caps=True)
for r in [
  "Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). Toward generating a new "
  "intrusion detection dataset and intrusion traffic characterization. ICISSP.",
  "Lashkari, A. H., Draper-Gil, G., Mamun, M. S. I., & Ghorbani, A. A. (2017). "
  "CICFlowMeter, network traffic flow analyzer.",
  "Canadian Institute for Cybersecurity. (n.d.). CICIDS2017 dataset; Kaggle mirror "
  "(sateeshkumar6289).",
  "Engelen, G., Rimmer, V., & Joosen, W. (2021). Troubleshooting an intrusion detection "
  "dataset: the CICIDS2017 case study.",
  "Lyon, G. (2009). Nmap network scanning. Scarfone, K., et al. (2008). NIST SP 800-115.",
  "NetSentries. (2026). ScanShield [Source code]. github.com/riyap3111/ScanShield",
]:
    para("•  " + r, 11.5, False, False, INK, 0, 4, 1.18)
para("AI-USE DISCLOSURE", 12, True, False, RED, 10, 4, caps=True)
para("Tool: Claude (Anthropic). What it assisted with: writing and debugging Python, and "
     "drafting the report from the generated tables.", 11.5, False, False, INK, 0, 5)
para("What we kept as our own: every analytical decision, including keeping all columns, the "
     "engineered features, PR-AUC as the search metric, recall at a bounded false alarm rate, "
     "the threshold rule, the threat model, and partitioning features by who controls them.",
     11.5, False, False, INK, 0, 5)
para("What we verified: we reviewed all generated code, re-ran the pipeline from the raw "
     "captures, and checked every number against outputs/. Three corrections were ours. Model "
     "selection initially read the test split. The defence initially hardened a different "
     "model from the one attacked. The Deliverable 2 slow-scan rule was found never to fire.",
     11.5, False, False, INK, 0, 5)
para("In one line if asked: “Claude helped us write and debug code and draft prose. We "
     "made every analytical call, re-ran the pipeline ourselves, and caught three errors it "
     "introduced.”", 11.5, False, True, GREY, 4, 0)

# ---- appendix: contributions
doc.add_page_break()
para("APPENDIX PAGE. NOT A SLIDE. FOR THE QUESTION PERIOD", 11, True, False, BLUE, 0, 2)
para("Team contributions and presentation self-check", 17, True, False, NAVY, 0, 3)
rule()
para("Template slide 14. Team contributions. 20-point presentation rubric.", 11, False, True,
     GREY, 0, 8)
para("HOW THE WORK WAS DIVIDED", 12, True, False, RED, 0, 4, caps=True)
para("Work was divided by pipeline stage across all four deliverables. Riya owned the data, "
     "generalization and deployment-facing stages. Ojas owned modelling, evaluation and the "
     "adversarial work. The decisions that shaped the conclusions were taken jointly. Each of "
     "us re-ran the other's scripts from the raw captures, and both of us verified every "
     "number against the generated tables.", 11.5, False, False, INK, 0, 8)
para("Riya Sanjiv Pradhan. Data acquisition, audit and cleaning; EDA and feature "
     "engineering; generalization across all seven unseen days; the slow-scan simulation; "
     "Responsible AI; monitoring; the dashboard. (src/01–03, 07, 10, 12, 13, 15, 20, 21; "
     "slow_scan.py; dashboard/app.py; Figures 1, 2, 3, 7, 10, 11)", 11.5, False, False, INK, 0, 6)
para("Ojas Prashant Suratkar. Feature sets and splits; tuning across all four families "
     "including XGBoost; evaluation, error analysis and calibration; the threat model, attacks "
     "and defence; the ensemble. (src/04–06, 08, 08b, 09, 11, 14, 16–19; "
     "xgb_support.py; Figures 4, 5, 6, 8, 9)", 11.5, False, False, INK, 0, 10)
para("PRESENTATION SELF-CHECK", 12, True, False, RED, 4, 4, caps=True)
for r in [
  "Problem and security significance (3). Slide 2.",
  "Technical approach and reproducibility (4). Slides 3 to 5.",
  "Results, interpretation and error analysis (5). Slides 6 to 8.",
  "Adversarial ML and Responsible AI (3). Slides 9 and 10.",
  "Live demo and operational readiness (3). Slides 11, 12 and 14.",
  "Delivery, visuals, timing and team readiness (2). Slides 1, 13 and 15.",
  f"Timing: {mmss(total)} scripted, inside the 10 to 12 minute window.",
  "Demo tested, backup screenshots on slide 12, sources cited, both members on stage with a "
  "named split.",
]:
    para("•  " + r, 11.5, False, False, INK, 0, 4, 1.18)

OUT = "/Users/riyapradhan/Desktop/ScanShield/reports/presentations/NetSentries_ScanShield_Speaker_Script.docx"
doc.save(OUT)
print("saved", OUT)
print("per-slide seconds:", [t[0] for t in times])
print("TOTAL", mmss(total), "=", total, "s")
w = sum(sum(len(b.split()) for b in s[6]) for s in S)
print("spoken words:", w)
for (n, _t, _h, _s, _p, _o, body, _q, _e), (secs, cum) in zip(S, times):
    print(f"  slide {n:>2}: {sum(len(b.split()) for b in body):>4} words  {mmss(secs)}  -> {mmss(cum)}")
