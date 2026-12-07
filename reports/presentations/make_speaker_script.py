"""Speaker script for the in-class presentation: one slide per page, timings derived
from word count at a rehearsed 150 wpm (the live demo gets a fixed clicking allowance)."""
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION

NAVY = RGBColor(0x15, 0x23, 0x3D)
BLUE = RGBColor(0x2A, 0x78, 0xB5)
GREY = RGBColor(0x5A, 0x67, 0x7D)
RED  = RGBColor(0xE2, 0x3E, 0x57)
INK  = RGBColor(0x0B, 0x10, 0x20)

WPM = 150.0
DEMO_EXTRA = 45          # seconds of clicking on the demo slide

# (deck no, deck slide title, template heading, template sub-blocks, presenter,
#  on-screen, [script paragraphs], (Q, A), extra_seconds)
S = []

S.append((1, "ScanShield (title)",
  "IS 665 Cybersecurity Analytics — Title",
  "[Project title] · [One-sentence description] · [Team] · [Track] · [Date]",
  "Riya", "Title slide: the hero band of doors, the scanner, and ScanShield.",
  ["Good afternoon. We are NetSentries — I am Riya, this is Ojas. Our project is ScanShield.",
   "One sentence: before somebody breaks into a network, they walk the corridor and try every door. ScanShield catches that walk, so you are ahead of the attack instead of cleaning up after it.",
   "I take the problem, the build and the results. Ojas takes the stress tests and the demo."],
  ("What track is this?",
   "Network-traffic analytics on CICIDS2017 flow records — detection, not forensics."), 0))

S.append((2, "Before a break-in, somebody tries every door",
  "The security problem and why it matters",
  "Threat and stakeholder · Project question and scope",
  "Riya", "Cartoon: the scanner trying every door; three cards on why it is hard.",
  ["A port is a door into a machine. An attacker does not guess — they knock on thousands of ports and note which ones answer. That is a port scan, and in this capture it comes before the damage. Our stakeholder is the SOC analyst working an alert queue.",
   "The squeeze has three sides. A scan is tiny — a handful of bytes — so it looks like any failed connection. There is a lot of it: one week here is 2.4 million connections. And false alarms are expensive — flood an analyst and they stop reading the queue.",
   "So our question: can flow metadata alone, no payload and no addresses, catch ninety per cent of scans while holding false alarms under five? Out of scope: blocking anything automatically. That stays a human decision."],
  ("Why not just read the packet contents?",
   "Most traffic is encrypted, and payload inspection is often blocked by policy. "
   "Metadata is what a real sensor already exports."), 0))

S.append((3, "What we built",
  "The pipeline turns raw events into reproducible evidence",
  "01 INGEST · 02 PREPARE · 03 MODEL · 04 RESPOND",
  "Riya", "The five-step pipeline, with the runtime and reproducibility notes.",
  ["Four stages. Ingest: flow records, one line per conversation. Prepare: clean, de-duplicate, engineer features, guard against leakage. Model: a baseline plus three families, tuned on validation only. Respond: a ranked, explained queue.",
   "Reproducibility is the part we care about. Twenty-one numbered scripts and a test suite — one command rebuilds every number you will see. Scoring 2.4 million connections takes under a minute on a laptop; a full retrain, about an hour."],
  ("Could someone else reproduce this?",
   "Yes — public dataset, pinned environment, numbered scripts, and the repository "
   "link is on the last slide."), 0))

S.append((4, "The data",
  "The data supports the use case — with clear limits",
  "DATA PROFILE · Data-quality evidence · LIMITATION",
  "Riya", "The cleaning funnel: 286,467 recorded, 213,602 kept, then the 70/15/15 split.",
  ["CICIDS2017: seven capture days from a lab network built to behave like an office — not real user traffic, and that matters later. One row is one flow, labelled benign or PortScan, forty-two per cent scans after cleaning.",
   "Here is the finding that changed our numbers. A quarter of the rows — 72,353 — are exact duplicates. Forty-three per cent of scan flows are repeats against three per cent of benign ones, because a scanner fires near-identical probes. Leave them in and every score is inflated. So duplicates go first, then the seventy-fifteen-fifteen split, and the test set was opened once, at the end.",
   "The limitation that constrains everything: no source IP and no timestamp."],
  ("Why does the missing IP matter so much?",
   "Without a source we cannot group probes by who sent them, which blocks host-based "
   "splits and two of our own deployment controls."), 0))

S.append((5, "A scan behaves nothing like a real visit",
  "02 PREPARE — features and what the model actually keys on",
  "Feature engineering · leakage controls",
  "Riya", "Side-by-side cartoon: a normal visit versus a scan.",
  ["What does it look at? A hundred and eight features — seventy-eight original columns, twenty-eight engineered, two flags. We kept every original column.",
   "In plain words: a real visit is a conversation — two hundred and thirty-one bytes, packets both ways, lasting a while. A scan is one poke — eight bytes, two packets, one each way, and it is over. No names, no addresses, no contents. Just the shape.",
   "Hold that thought: size, timing and emptiness are all the attacker's choice. That becomes our biggest finding."],
  ("Did you drop weak columns?",
   "No — every original column is kept, and the sentinel values are kept too, because "
   "'never seen' is itself informative."), 0))

S.append((6, "How well does it work?",
  "The final approach must beat a meaningful baseline — and the evaluation must answer "
  "the security question",
  "Baseline · Candidate models · Final selection · Test-set metrics",
  "Riya", "Mistakes on the locked test set: scans missed and false alarms, five approaches.",
  ["Baseline first, because 'our model is good' means nothing without one. Ours is logistic regression on the same features — credible, because here it is genuinely strong. Candidates: random forest, gradient boosting and XGBoost, all tuned on training and validation only.",
   "The chart is mistakes on the locked test set. Dark bars, scans missed; amber bars, false alarms. XGBoost alone misses fourteen and raises none. ScanShield — XGBoost plus a second model voting with it — misses four and pays twenty-seven false alarms out of eighteen thousand four hundred normal flows.",
   "In plain words: recall is the share of scans we caught, 99.97 per cent. Precision is how many alerts are real, 99.8. F1 balances them at 0.9989. The false-alarm rate is 0.15 per cent, with a bootstrap interval of 0.10 to 0.20, so it is not luck.",
   "And one honest note: all four families land within eight flows of each other, and a significance test says none is demonstrably better. Scans in this capture are easy. Everything after this slide is the real work."],
  ("Why pick the ensemble if XGBoost has zero false alarms?",
   "Because of slide 9 — XGBoost alone collapses under evasion. We buy robustness with "
   "twenty-seven false alarms."), 0))

S.append((7, "When it gets it wrong",
  "Errors and domain shift define the real limits — Error analysis",
  "One false-positive pattern · one false-negative pattern · cause, consequence, fix",
  "Riya", "The crowd cartoon, with the false-alarm and missed-scan cards.",
  ["A detector is defined by its mistakes, so here are both kinds.",
   "False positives: twenty-seven benign connections that behaved like a probe — short, one-sided, no reply. That is 0.15 per cent of normal traffic, and they come from the harder-to-fool member; the single model raised none. The cost is small by design — nothing is blocked, so a connection is questioned and cleared in seconds.",
   "The misses are more interesting. Of the single model's fourteen, eleven drew a reply and seven carried payload — those probes found an open service. So we are weakest on exactly the probes an attacker would act on. The ensemble turns fourteen misses into four."],
  ("What would you do about the remaining four?",
   "Add training examples for replied-to probes on service ports, which is the same gap as "
   "the file-sharing recall on slide 10."), 0))

S.append((8, "Days it had never seen",
  "Errors and domain shift define the real limits — Generalization",
  "Course sample vs. larger external data · domain shift · schema and scale · conclusion",
  "Ojas", "Per-day false-alarm rate across seven unseen days, against the 5% ceiling.",
  ["Thank you Riya. A model that only works on its training day is a party trick, so we replayed every other capture day, unchanged, at the frozen threshold: 2.36 million flows, two million of them benign, plus thirteen attack types it had never seen.",
   "The shift was real — every header carries leading spaces and one file is cp1252-encoded — so we report those differences rather than quietly patching them.",
   "The result: six of the seven days sit at or below 0.13 per cent false alarms. One Thursday afternoon reaches 4.4 — inside our five per cent ceiling, but thin, which is why that day is written into the monitoring plan."],
  ("Why no recall on those days?",
   "No other day carries a PortScan label, so outside the main file we can measure false "
   "alarms but not recall. We say so rather than implying coverage."), 0))

S.append((9, "We tried to sneak past it, on purpose",
  "An attacker can change inputs — so test the defense",
  "ASSET · ATTACKER · ATTACK · DEFENSE · before/after and residual risk",
  "Ojas", "Cartoon: the disguised scanner slips past, we train on the tricks, it gets caught.",
  ["This is the slide I would bet the grade on.",
   "The asset is the detector's judgment. The attacker does reconnaissance, assumes a flow detector is watching, and cannot touch our model or our data — but every feature we read comes from packets they send. So we attacked ourselves: five evasion techniques, eight variants. Slow it down. Pad each probe with junk bytes. Fake a completed handshake.",
   "And it broke. Mean recall fell to 0.26. Twenty-four bytes of padding took detection from 0.999 to effectively zero, and the combined attack to zero flat. The model had learned that a scan is small, empty and unanswered — all three the attacker's choice.",
   "The fix was not more data. We split the features by who controls them, trained a second model only on how the target replies — which cannot be faked — and ran both together. Worst case across every attack we could build goes from zero to 98.7 per cent. That is what those twenty-seven false alarms buy.",
   "Residual risk, plainly: robust against every attack we could construct, not against every attack."],
  ("Why not just adversarial training?",
   "We tried it: mean recall went to 0.88, but false alarms rose sevenfold and slow pacing "
   "still sat at 0.05. The control-based split is what actually held."), 0))

S.append((10, "Fair, private, and under human control",
  "Responsible use requires evidence and safeguards",
  "Bias and impact · Privacy and governance · Explainability and oversight",
  "Ojas", "Three safeguards, each with its evidence.",
  ["Three safeguards, each with a measurement behind it.",
   "Bias: no demographics in this data, so we tested what exists — service group, flow size, period, day. No group picks up extra false alarms. But recall is uneven: 93.9 per cent on file-sharing ports, six misses out of ninety-nine, against a hundred elsewhere. Those are services attackers want open, so we report it rather than round it away.",
   "Privacy: metadata only, and every scored flow logs its score, model version, threshold and top features.",
   "Oversight: the analyst sees the clues, can override, and the override becomes a training label. Nothing is blocked automatically."],
  ("Is the allow-list a security hole?",
   "It suppresses but never deletes — suppressed alerts keep their status and the "
   "matching entry, so it stays auditable."), 0))

S.append((11, "From an alert to an action",
  "Monitoring connects detection to a response loop",
  "MONITOR · ALERT · RESPOND · LEARN · threshold, owner, action",
  "Ojas", "The three-panel response flow, with the monitored signals and triggers.",
  ["Detection without a response loop is just a logfile.",
   "Monitor: alert volume, false-alarm rate, feature drift. Alert: ranked worst-first, grouped by source, explanation attached. Respond: an outside scanner is rate-limited at the perimeter and escalated; our own IT audit goes on the allow-list. Learn: the analyst verdict returns as a label.",
   "Numbers and an owner, because that is what makes it real. Over thirty-three thousand alerts a day, false alarms above five per cent, or a feature drifting two days running — the ML owner investigates with the SOC lead. Nothing retrains itself."],
  ("Eleven thousand alerts on the worst day — is that reviewable?",
   "They are grouped by source before an analyst sees them, and on that day they come from a "
   "handful of hosts. Only the high tier is read flow by flow."), 0))

S.append((12, "The demo",
  "Demonstrate the workflow, then recommend action — LIVE DEMO",
  "Input → detection → explanation → alert/response → feedback",
  "Ojas", "The live dashboard; two captured screenshots as the backup.",
  ["Let us look at it. [Switch to the dashboard.]",
   "I pick a day of traffic and ScanShield scores it live. This is the queue — riskiest at the top, so the analyst starts where it matters.",
   "I open one alert. The clues are in plain words: two packets, eight bytes, no reply, aimed at a high port. That is what the analyst reads, not a probability. And this chart shows where the alerts are aimed, which is how you spot a sweep rather than a one-off.",
   "[If it stalls: these screenshots are from the running dashboard — same flow, same numbers.]"],
  ("Is this scoring live or replaying saved results?",
   "Live — the model is loaded and scores the day you pick; nothing is pre-computed."),
  DEMO_EXTRA))

S.append((13, "Did we do what we promised?",
  "Presentation self-check — commitments and success criteria",
  "Success criteria from the proposal and Deliverable 3",
  "Riya", "Thirteen commitments: twelve delivered, ten of them in full.",
  ["Back to me. We wrote down thirteen commitments across the proposal and the deliverables, and graded ourselves in the report. Twelve delivered, ten of those in full — and both proposal targets were beaten by about two orders of magnitude.",
   "Two partial: the allow-list is designed and documented but could not be tested, and our slow-scan features only reach back one day. One we could not do — the release with IP addresses is behind a consent form whose mirror fails certificate checks."],
  ("Which commitment would you most want back?",
   "The IP-bearing release — it unlocks the allow-list, per-source grouping and "
   "time-based splits all at once."), 0))

S.append((14, "What it does not do yet",
  "Demonstrate the workflow, then recommend action — LIMITATIONS and RECOMMENDATION",
  "The two limitations that most affect use or trust · deployment conditions",
  "Riya", "Three limits, each with the next step, plus the recommendation.",
  ["The two limits that most affect trust. A patient attacker: one probe every ninety-one seconds stays under a one-day window — at seven days it is one every six hundred and thirty-seven. Widening the window is the lever, and we costed it. And this is one week of one 2017 lab capture, so the honest claim is that it works there; a modern capture is next.",
   "Our recommendation is deliberately modest: deploy the ensemble as a ranked, explained queue, human review at every tier, no automatic blocking, and a monthly check against those triggers."],
  ("What would make you recommend automatic blocking?",
   "Nothing in this design. It answers one question — is this scan-shaped traffic — "
   "and that is a reason to look, not proof of an attack."), 0))

S.append((15, "Key takeaways",
  "KEY TAKEAWAYS — and questions",
  "01 Strongest evidence · 02 Operational recommendation · 03 Most important caveat",
  "Both", "The three outcome cards and the repository link.",
  ["One sentence: flow records alone can catch port-scan reconnaissance reliably — but only if you choose features by who controls them.",
   "Strongest evidence: 13,600 of 13,604 scans caught on a split we scored once, and it holds across two million connections it had never seen. Recommendation: ship it as a ranked queue with a human at every tier. The caveat: a slow, patient attacker is still open to us.",
   "Everything is in the repository. Thank you — questions."],
  ("What is the single next thing you would build?",
   "The seven-day per-source window — it is the one lever that moves the residual risk."),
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

# timings
times, run = [], 0.0
for (n, _t, _h, _sub, _p, _o, body, _qa, extra) in S:
    words = sum(len(b.split()) for b in body)
    secs = words / WPM * 60 + extra
    secs = round(secs / 5) * 5
    run += secs
    times.append((secs, run))
total = run

# ---- cover
para("IS 665 CYBERSECURITY ANALYTICS", 11, True, False, BLUE, 0, 2, caps=True)
para("ScanShield — presentation script", 22, True, False, NAVY, 0, 4)
rule()
para("In-class presentation and demonstration  ·  15 slides, one per page  ·  "
     f"total running time {mmss(total)} of the 10–12 minute window", 12, False, True, GREY, 0, 10)
para("NetSentries  ·  Riya Sanjiv Pradhan and Ojas Prashant Suratkar", 12, True, False, INK, 0, 2)
para("Speaking split: Riya opens and takes slides 1–7; Ojas takes 8–12 including the "
     "live demo; Riya closes on 13–14; both on 15.", 11.5, False, False, GREY, 0, 12)
para("How to use this script", 13, True, False, NAVY, 6, 4)
para("Each page is one slide. SAY is the spoken text — read it aloud twice, then speak it "
     "from memory; it is written the way people talk, not the way reports read. The running "
     "clock on each page is the time you should be at when you leave that slide. If you are "
     "more than twenty seconds behind at slide 8, cut the schema-shift sentence on that slide "
     "and the second paragraph of slide 11. IF ASKED is for the question period, not the talk.",
     11.5, False, False, INK, 0, 10)
para("Pace: the clock assumes 150 words a minute, which is a confident, unhurried pace. The "
     "demo page carries a 45-second allowance for clicking on top of its words.",
     11.5, False, True, GREY, 0, 0)

# ---- slide pages
for i, (n, dtitle, head, sub, presenter, onscreen, body, qa, extra) in enumerate(S):
    doc.add_page_break()
    secs, cum = times[i]
    para(f"SLIDE {n} OF 15   ·   DECK SLIDE: {dtitle}", 11, True, False, BLUE, 0, 2)
    para(head, 17, True, False, NAVY, 0, 3)
    rule()
    para(f"Template block: {sub}", 11, False, True, GREY, 0, 6)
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
para("APPENDIX PAGE — NOT A SLIDE, FOR THE QUESTION PERIOD", 11, True, False, BLUE, 0, 2)
para("References and AI-use disclosure", 17, True, False, NAVY, 0, 3)
rule()
para("Template block: References · AI-use disclosure", 11, False, True, GREY, 0, 8)
para("REFERENCES", 12, True, False, RED, 0, 4, caps=True)
for r in [
  "Sharafaldin, I., Lashkari, A. H., & Ghorbani, A. A. (2018). Toward generating a new "
  "intrusion detection dataset and intrusion traffic characterization. ICISSP.",
  "Lashkari, A. H., Draper-Gil, G., Mamun, M. S. I., & Ghorbani, A. A. (2017). "
  "CICFlowMeter — network traffic flow analyzer.",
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
para("What we kept as our own: every analytical decision — keeping all columns, the "
     "engineered features, PR-AUC as the search metric, recall at bounded false-alarm rate, "
     "the threshold rule, the threat model, and partitioning features by who controls them.",
     11.5, False, False, INK, 0, 5)
para("What we verified: we reviewed all generated code, re-ran the pipeline from the raw "
     "captures, and checked every number against outputs/. Three corrections were ours: model "
     "selection initially read the test split; the defence initially hardened a different "
     "model from the one attacked; and the Deliverable 2 slow-scan rule was found never to "
     "fire.", 11.5, False, False, INK, 0, 5)
para("Say it in one line if asked: “Claude helped us write and debug code and draft "
     "prose. We made every analytical call, re-ran the pipeline ourselves, and caught three "
     "errors it introduced.”", 11.5, False, True, GREY, 4, 0)

# ---- appendix: contributions
doc.add_page_break()
para("APPENDIX PAGE — NOT A SLIDE, FOR THE QUESTION PERIOD", 11, True, False, BLUE, 0, 2)
para("Team contributions and presentation self-check", 17, True, False, NAVY, 0, 3)
rule()
para("Template block: Team contributions · 20-point presentation rubric", 11, False, True,
     GREY, 0, 8)
para("HOW THE WORK WAS DIVIDED", 12, True, False, RED, 0, 4, caps=True)
para("Work was divided by pipeline stage across all four deliverables. Riya owned the data, "
     "generalization and deployment-facing stages; Ojas owned modelling, evaluation and the "
     "adversarial work; the decisions that shaped the conclusions were taken jointly. Each of "
     "us re-ran the other's scripts from the raw captures, and both of us verified every "
     "number against the generated tables.", 11.5, False, False, INK, 0, 8)
para("Riya Sanjiv Pradhan — data acquisition, audit and cleaning; EDA and feature "
     "engineering; generalization across all seven unseen days; the slow-scan simulation; "
     "Responsible AI; monitoring; the dashboard.  (src/01–03, 07, 10, 12, 13, 15, 20, 21; "
     "slow_scan.py; dashboard/app.py; Figures 1, 2, 3, 7, 10, 11)", 11.5, False, False, INK, 0, 6)
para("Ojas Prashant Suratkar — feature sets and splits; tuning across all four families "
     "including XGBoost; evaluation, error analysis and calibration; the threat model, attacks "
     "and defence; the ensemble.  (src/04–06, 08, 08b, 09, 11, 14, 16–19; "
     "xgb_support.py; Figures 4, 5, 6, 8, 9)", 11.5, False, False, INK, 0, 10)
para("PRESENTATION SELF-CHECK", 12, True, False, RED, 4, 4, caps=True)
for r in [
  "Problem and security significance (3) — slide 2.",
  "Technical approach and reproducibility (4) — slides 3–5.",
  "Results, interpretation and error analysis (5) — slides 6–8.",
  "Adversarial ML and Responsible AI (3) — slides 9–10.",
  "Live demo and operational readiness (3) — slides 11, 12, 14.",
  "Delivery, visuals, timing and team readiness (2) — slides 1, 13, 15.",
  f"Timing: {mmss(total)} scripted, inside the 10–12 minute window.",
  "Demo tested, backup screenshots on slide 12, sources cited, both members present on "
  "stage with a named split.",
]:
    para("•  " + r, 11.5, False, False, INK, 0, 4, 1.18)

OUT = "/Users/riyapradhan/Desktop/ScanShield/reports/presentations/NetSentries_ScanShield_Speaker_Script.docx"
doc.save(OUT)
print("saved", OUT)
print("per-slide seconds:", [t[0] for t in times])
print("TOTAL", mmss(total), "=", total, "s")
words = sum(sum(len(b.split()) for b in s[6]) for s in S)
print("spoken words:", words)
