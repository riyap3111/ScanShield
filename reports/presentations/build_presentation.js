// ScanShield in-class presentation.
// Build:  node build.js   then  python animate.py  to add transitions and builds.
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(
  "/Users/riyapradhan/.claude/skills/synced/51fc0106-b196-4c60-b3b0-a6e2b6814cf1_43b9f1b1-30c0-4bad-96cd-e1391f478921/pptx/scripts/apply_theme.js");

const REPO = "/Users/riyapradhan/Desktop/ScanShield";
const FIG = (n) => path.join(REPO, "outputs/figures", n);
const ASSET = (n) => path.join(REPO, "reports/presentations/assets", n);

// ---------------------------------------------------------------- theme
const THEME = {
  name: "ScanShield SOC",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "0B1020", lt1: "FFFFFF", dk2: "15233D", lt2: "EDF1F7",
    accent1: "E23E57", accent2: "2A78B5", accent3: "4C9F70",
    accent4: "E8A33D", accent5: "8E5EA2", accent6: "7A869A",
    hlink: "2A78B5", folHlink: "8E5EA2",
  },
};
// Hex twins, for the options that refuse a scheme color.
const H = { ink: "0B1020", navy: "15233D", ice: "EDF1F7", red: "E23E57",
            blue: "2A78B5", green: "4C9F70", amber: "E8A33D",
            purple: "8E5EA2", grey: "7A869A", white: "FFFFFF" };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";              // 10" x 5.625"
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "NetSentries";
pres.company = "IS 665 Cybersecurity Analytics";
pres.title = "ScanShield: catching port-scan reconnaissance in flow metadata";
const C = pres.SchemeColor;

const W = 10, HGT = 5.625, M = 0.5;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "TITLE",
  background: { color: C.text1 },
  objects: [
    { rect: { x: 0, y: 0, w: W, h: HGT, fill: { color: H.ink } } },
    { rect: { x: 0, y: 4.55, w: W, h: 1.075, fill: { color: H.navy } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.75, y: 1.62, w: 8.5,
        h: 1.15, fontSize: 44, bold: true, color: C.background1, align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.75, y: 2.82, w: 8.0,
        h: 1.1, fontSize: 16, color: "C8D3E4", align: "left" }, text: "" } },
  ],
});

pres.defineSlideMaster({
  title: "SECTION",
  background: { color: C.text1 },
  objects: [
    { rect: { x: 0, y: 0, w: W, h: HGT, fill: { color: H.ink } } },
    { placeholder: { options: { name: "title", type: "title", x: 1.45, y: 2.02, w: 8.0,
        h: 1.12, fontSize: 32, bold: true, color: C.background1, align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 1.47, y: 3.2, w: 7.9,
        h: 0.6, fontSize: 15, color: "9FB0C9", align: "left" }, text: "" } },
  ],
});

const footer = (dark) => ([
  { text: { text: "ScanShield  ·  NetSentries", options: { x: M, y: 5.17, w: 4, h: 0.26,
      fontSize: 9, color: dark ? "61708A" : H.grey, align: "left", isTextBox: true } } },
  { placeholder: { options: { name: "sldnum", type: "sldNum", x: 9.1, y: 5.17, w: 0.5,
      h: 0.26, fontSize: 9, color: dark ? "61708A" : H.grey, align: "right" } } },
]);

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.3, w: 9.0,
        h: 0.62, fontSize: 26, bold: true, color: C.text1, align: "left" }, text: "" } },
    ...footer(false),
  ],
});

pres.defineSlideMaster({
  title: "CONTENT_DARK",
  background: { color: C.text1 },
  objects: [
    { rect: { x: 0, y: 0, w: W, h: HGT, fill: { color: H.ink } } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.3, w: 9.0,
        h: 0.62, fontSize: 26, bold: true, color: C.background1, align: "left" }, text: "" } },
    ...footer(true),
  ],
});

pres.defineSlideMaster({
  title: "CLOSE",
  background: { color: C.text1 },
  objects: [
    { rect: { x: 0, y: 0, w: W, h: HGT, fill: { color: H.ink } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.52, w: 8.4,
        h: 1.5, fontSize: 26, bold: true, color: C.background1, align: "left" }, text: "" } },
  ],
});

// ---------------------------------------------------------------- helpers
let anim = 0, grp = 0;
const NG = () => { grp += 1; };          // start a new animation group (one build step)
const A = (label) => `g${String(grp).padStart(2, "0")}_${label}${++anim}`;
function newSlide(masterName, sectionTitle) {
  anim = 0; grp = 0;
  return pres.addSlide({ masterName, sectionTitle });
}

/** A stat callout: big number over a small label, on a tinted card. */
function stat(s, { x, y, w, value, label, color, vsize = 34, h = 1.12, dark = false }) {
  NG();
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.07, objectName: A("statcard"),
    fill: { color: dark ? H.navy : H.ice }, line: { color: color, width: 2.25 },
  });
  s.addText(value, { x: x + 0.1, y: y + 0.11, w: w - 0.2, h: 0.55, margin: 0,
    fontSize: vsize, bold: true, color, align: "center", isTextBox: true,
    objectName: A("statval") });
  s.addText(label, { x: x + 0.1, y: y + 0.66, w: w - 0.2, h: h - 0.72, margin: 0,
    fontSize: 10.5, color: dark ? "AFBDD2" : H.navy, align: "center",
    valign: "top", isTextBox: true, objectName: A("statlab") });
}

/** A content card: coloured circle with a glyph, bold header, body copy. */
function card(s, { x, y, w, h, glyph, color, head, body, dark = false, bodySize = 12 }) {
  NG();
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.06, objectName: A("card"),
    fill: { color: dark ? H.navy : H.ice }, line: { color: dark ? "22365C" : "D5DEEB", width: 1 },
  });
  s.addShape(pres.ShapeType.ellipse, { x: x + 0.18, y: y + 0.18, w: 0.42, h: 0.42,
    fill: { color }, line: { color, width: 0 }, objectName: A("cardicon") });
  s.addText(glyph, { x: x + 0.18, y: y + 0.21, w: 0.42, h: 0.36, margin: 0, fontSize: 14,
    bold: true, color: H.white, align: "center", isTextBox: true, objectName: A("cardglyph") });
  s.addText(head, { x: x + 0.72, y: y + 0.2, w: w - 0.9, h: 0.38, margin: 0, fontSize: 14,
    bold: true, color: dark ? C.background1 : C.text1, isTextBox: true,
    objectName: A("cardhead") });
  s.addText(body, { x: x + 0.22, y: y + 0.68, w: w - 0.44, h: h - 0.86, margin: 0,
    fontSize: bodySize, color: dark ? "C3D0E2" : "2E3F5C", isTextBox: true,
    objectName: A("cardbody") });
}

/** The kicker line that sits under every content title. */
function kicker(s, text, dark = false) {
  NG();
  s.addText(text, { x: M, y: 0.93, w: 9.0, h: 0.3, margin: 0, fontSize: 13, italic: true,
    color: dark ? "8FA3C0" : H.grey, isTextBox: true, objectName: A("kicker") });
}

const chartBase = {
  showLegend: false, showTitle: false,
  catAxisLabelColor: H.navy, valAxisLabelColor: H.grey,
  catAxisLabelFontSize: 10, valAxisLabelFontSize: 9,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  dataLabelFontFace: "+mn-lt", dataLabelFontSize: 10, dataLabelColor: H.navy,
  valGridLine: { color: "DEE5EF", size: 1 }, catGridLine: { style: "none" },
  showValue: true, dataLabelPosition: "outEnd", barGapWidthPct: 55,
};

// ================================================================ SLIDES
// ---- 1. title
pres.addSection({ title: "Opening" });
let s = newSlide("TITLE", "Opening");
NG(); s.addText("IS 665  ·  CYBERSECURITY ANALYTICS  ·  FINAL PROJECT", { x: 0.75, y: 1.12,
  w: 8.5, h: 0.3, margin: 0, fontSize: 11.5, bold: true, color: H.red, charSpacing: 2,
  isTextBox: true, objectName: A("eyebrow") });
s.addText("ScanShield", { placeholder: "title" });
s.addText(
  "Catching port-scan reconnaissance in flow metadata alone — and keeping it caught when the attacker fights back",
  { placeholder: "body" });
NG(); s.addText([
  { text: "Team NetSentries", options: { bold: true, color: H.white } },
  { text: "   ·   Riya Sanjiv Pradhan  ·  Ojas Prashant Suratkar", options: { color: "A8B8D0" } },
], { x: 0.75, y: 4.82, w: 8.5, h: 0.4, margin: 0, fontSize: 14, isTextBox: true,
  objectName: A("team") });
s.addShape(pres.ShapeType.rect, { x: 0.75, y: 1.5, w: 0.0, h: 0.0, fill: { color: H.red } });
s.addNotes("[0:00-0:30 | Riya] Good morning. We are NetSentries. ScanShield detects port-scan reconnaissance from flow metadata only — no payload. Over the next eleven minutes we'll take you through the problem, the pipeline, the results, the attack that broke our first model, the fix, and a live demo. Ojas takes over at the modelling section.");

// ---- 2. the journey
s = newSlide("CONTENT", "Opening");
s.addText("Four deliverables, one line of inquiry", { placeholder: "title" });
kicker(s, "Each stage answered the previous stage's open question — including the one that broke our model");
const steps = [
  { n: "D1", t: "Propose", d: "Flow-only scan detection.\nTargets fixed up front:\n≥90% recall, ≤5% alarms", c: H.blue },
  { n: "D2", t: "Audit & clean", d: "Found 25% duplicate rows.\nDe-duplicate before the\nsplit, or scores lie", c: H.purple },
  { n: "D3", t: "Model & stress", d: "Four families, 99.9% recall.\nThen 24 bytes of padding\ntook it to 0.04%", c: H.amber },
  { n: "D4", t: "Repair & ship", d: "Partition features by who\ncontrols them. Ensemble,\nmonitoring, dashboard", c: H.red },
];
steps.forEach((st, i) => {
  NG();
  const x = M + i * 2.33;
  s.addShape(pres.ShapeType.ellipse, { x: x + 0.72, y: 1.42, w: 0.6, h: 0.6,
    fill: { color: st.c }, line: { color: st.c, width: 0 }, objectName: A("jcirc") });
  s.addText(st.n, { x: x + 0.72, y: 1.53, w: 0.6, h: 0.4, margin: 0, fontSize: 14, bold: true,
    color: H.white, align: "center", isTextBox: true, objectName: A("jnum") });
  if (i < 3) {
    s.addShape(pres.ShapeType.rect, { x: x + 1.42, y: 1.69, w: 0.85, h: 0.06,
      fill: { color: "CFD9E8" }, line: { width: 0 }, objectName: A("jline") });
  }
  s.addText(st.t, { x, y: 2.18, w: 2.04, h: 0.32, margin: 0, fontSize: 15, bold: true,
    color: C.text1, align: "center", isTextBox: true, objectName: A("jtitle") });
  s.addText(st.d, { x, y: 2.54, w: 2.04, h: 1.0, margin: 0, fontSize: 11,
    color: "44567A", align: "center", isTextBox: true, objectName: A("jdesc") });
});
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 3.86, w: 9.0, h: 0.92, rectRadius: 0.06,
  fill: { color: H.ink }, line: { width: 0 }, objectName: A("jbanner") });
s.addText([
  { text: "The thread: ", options: { bold: true, color: H.red } },
  { text: "every headline number we produced was eventually attacked by the next deliverable. The ones that survived are in this deck.",
    options: { color: "D7E0EE" } },
], { x: 0.75, y: 4.04, w: 8.5, h: 0.6, margin: 0, fontSize: 14, isTextBox: true,
  objectName: A("jbannertext") });
s.addNotes("[0:30-1:10 | Riya] This wasn't a straight line. D1 set the targets. D2 found that a quarter of the rows were duplicates — leave those in and every score is inflated. D3 got us to 99.9 percent, then our own attack destroyed it. D4 is the repair. Keep that thread in mind: everything here survived being attacked.");

// ---- 3. divider: problem
pres.addSection({ title: "1 - The problem" });
s = newSlide("SECTION", "1 - The problem");
NG(); s.addText("01", { x: 0.62, y: 2.16, w: 0.9, h: 1.0, margin: 0, fontSize: 60, bold: true,
  color: H.red, isTextBox: true, objectName: A("secnum") });
s.addText("The problem, and why it matters", { placeholder: "title" });
s.addText("Reconnaissance is the one phase that happens before the damage", { placeholder: "body" });
s.addNotes("[1:10-1:15 | Riya] First, the problem.");

// ---- 4. the problem
s = newSlide("CONTENT", "1 - The problem");
s.addText("A port scan is knocking on every door", { placeholder: "title" });
kicker(s, "Before exploiting a service, an attacker has to find it — that search is visible, and it comes first");
card(s, { x: M, y: 1.3, w: 2.9, h: 1.72, glyph: "1", color: H.blue, head: "Recon first",
  body: "Scanning precedes exploitation. Catching it buys the defender time no later stage offers." });
card(s, { x: M + 3.05, y: 1.3, w: 2.9, h: 1.72, glyph: "2", color: H.amber, head: "Payload is blind",
  body: "Encryption and policy block deep inspection. Metadata — sizes, timings, flags — is all a SOC has." });
card(s, { x: M + 6.1, y: 1.3, w: 2.9, h: 1.72, glyph: "3", color: H.red, head: "Alarms cost people",
  body: "A detector that floods the queue gets switched off. The 5% false-alarm ceiling is the real constraint." });
stat(s, { x: M, y: 3.2, w: 2.14, value: "2.36M", label: "flows scored across\nseven unseen days", color: H.blue });
stat(s, { x: M + 2.29, y: 3.2, w: 2.14, value: "108", label: "features per flow,\nno payload content", color: H.purple });
stat(s, { x: M + 4.58, y: 3.2, w: 2.14, value: "≥90%", label: "recall target, fixed\nbefore any result", color: H.green });
stat(s, { x: M + 6.87, y: 3.2, w: 2.13, value: "≤5%", label: "false-alarm ceiling\nwe committed to", color: H.red });
s.addText("Deployment assumption: a corporate network whose sensors already export NetFlow / IPFIX / CICFlowMeter records. The user is a SOC analyst working a queue — ScanShield ranks and explains, it never blocks.",
  { x: M, y: 4.5, w: 9.0, h: 0.56, margin: 0, fontSize: 11.5, color: "44567A", isTextBox: true,
    objectName: A("assume") });
s.addNotes("[1:15-2:00 | Riya] Three things make this worth doing. Recon comes first, so catching it is early warning. Payload inspection is unavailable, so metadata is all you get. And false alarms are the binding constraint — a noisy detector gets turned off. We fixed both targets in the proposal before we saw a single result, which matters for honesty.");

// ---- 5. research questions
s = newSlide("CONTENT_DARK", "1 - The problem");
s.addText("Three questions the project had to answer", { placeholder: "title" });
kicker(s, "Stated in the report as RQ1 to RQ3 — Sections 5, 6 and 8 answer them in turn", true);
const rqs = [
  { q: "RQ1", h: "Can metadata alone do it?", d: "Separate scans from benign traffic at ≥90% recall while holding false alarms at or below 5%.", a: "Yes — 99.90% recall, 0 false alarms on the locked test split", c: H.blue },
  { q: "RQ2", h: "Does it survive new days?", d: "Hold up on capture days never seen in training, with a different service mix and unseen attack types.", a: "Yes — 0.0514% false alarms on 2.02M unseen benign flows", c: H.green },
  { q: "RQ3", h: "Does it survive an attacker?", d: "Hold up against an adversary who reshapes the probes they send. If not, what design would?", a: "No — and fixing that is the core contribution of this project", c: H.red },
];
rqs.forEach((r, i) => {
  NG();
  const y = 1.32 + i * 1.22;
  s.addShape(pres.ShapeType.roundRect, { x: M, y, w: 9.0, h: 1.07, rectRadius: 0.06,
    fill: { color: H.navy }, line: { color: "22365C", width: 1 }, objectName: A("rqcard") });
  s.addShape(pres.ShapeType.ellipse, { x: M + 0.2, y: y + 0.3, w: 0.48, h: 0.48,
    fill: { color: r.c }, line: { width: 0 }, objectName: A("rqcirc") });
  s.addText(r.q, { x: M + 0.2, y: y + 0.37, w: 0.48, h: 0.34, margin: 0, fontSize: 11.5,
    bold: true, color: H.white, align: "center", isTextBox: true, objectName: A("rqlab") });
  s.addText(r.h, { x: M + 0.82, y: y + 0.12, w: 3.4, h: 0.32, margin: 0, fontSize: 14.5,
    bold: true, color: C.background1, isTextBox: true, objectName: A("rqhead") });
  s.addText(r.d, { x: M + 0.82, y: y + 0.46, w: 4.0, h: 0.56, margin: 0, fontSize: 11,
    color: "9FB0C9", isTextBox: true, objectName: A("rqdesc") });
  s.addText(r.a, { x: M + 5.0, y: y + 0.26, w: 3.85, h: 0.6, margin: 0, fontSize: 12.5,
    bold: true, color: r.c, isTextBox: true, objectName: A("rqans") });
});
s.addText("Answers in grey-on-colour are previewed here and evidenced in the slides that follow.",
  { x: M, y: 4.96, w: 9.0, h: 0.26, margin: 0, fontSize: 10, italic: true, color: "61708A",
    isTextBox: true, objectName: A("rqfoot") });
s.addNotes("[2:00-2:35 | Riya] We wrote three research questions. One: can metadata alone hit the targets. Two: does it transfer to days we never trained on. Three: does it survive an attacker who shapes their own traffic. The answers are yes, yes, and no — and that third no is the most interesting part of this project.");

// ---- 6. divider: data
pres.addSection({ title: "2 - Data and pipeline" });
s = newSlide("SECTION", "2 - Data and pipeline");
NG(); s.addText("02", { x: 0.62, y: 2.16, w: 0.9, h: 1.0, margin: 0, fontSize: 60, bold: true,
  color: H.blue, isTextBox: true, objectName: A("secnum") });
s.addText("The data and the analytical pipeline", { placeholder: "title" });
s.addText("Eight logged cleaning steps, one discovery that changed every number", { placeholder: "body" });
s.addNotes("[2:35-2:40 | Riya] Data and pipeline.");

// ---- 7. the data + duplication
s = newSlide("CONTENT", "2 - Data and pipeline");
s.addText("One quarter of the rows were duplicates", { placeholder: "title" });
kicker(s, "CICIDS2017 Friday-afternoon PortScan capture — the finding that forced us to redo Deliverable 2");
NG(); s.addChart(pres.ChartType.bar, [{
  name: "Rows",
  labels: ["Raw rows", "Exact duplicates", "Bad rates / times", "Clean rows"],
  values: [286467, 72318, 547, 213602],
}], { x: M, y: 1.28, w: 5.35, h: 3.1, ...chartBase,
  barDir: "col", chartColors: [H.navy, H.red, H.amber, H.green],
  valAxisHidden: true, dataLabelFormatCode: "#,##0", dataLabelPosition: "outEnd",
  catAxisLabelFontSize: 10.5, objectName: A("dupchart") });
card(s, { x: 6.1, y: 1.28, w: 3.4, h: 1.64, glyph: "!", color: H.red,
  head: "Why it mattered",
  body: "43% of scan flows are repeats against 3% of benign ones. Left in, copies land in both train and test and every score is inflated.",
  bodySize: 11 });
card(s, { x: 6.1, y: 2.94, w: 3.4, h: 1.62, glyph: "✓", color: H.green,
  head: "What we did",
  body: "De-duplicate BEFORE the 70/15/15 split at seed 42. Every step is logged with rows removed, and the arithmetic reconciles exactly.",
  bodySize: 11 });
NG(); s.addText("Unit of analysis: one bidirectional flow as CICFlowMeter aggregates it — every count in this deck is a flow, not a packet.   ·   149,521 train / 32,040 validation / 32,041 test, each 42% scans.",
  { x: M, y: 4.64, w: 9.0, h: 0.42, margin: 0, fontSize: 10.5, color: "44567A",
    isTextBox: true, objectName: A("unit") });
s.addNotes("[2:40-3:20 | Riya] 286,467 raw flows down to 213,602. The big one is the red bar: 72,318 exact duplicates, a quarter of the file. Scan flows repeat at 43 percent because a scanner sends near-identical probes. If you split first and de-duplicate second, the same flow lands in train and test and your accuracy is measuring the dataset, not the detector. We de-duplicate before the split, and every step is logged and reconciles to the row.");

// ---- 8. pipeline figure
s = newSlide("CONTENT", "2 - Data and pipeline");
s.addText("The pipeline, end to end", { placeholder: "title" });
kicker(s, "Metadata-only at every stage, and the last decision always belongs to a person");
NG(); s.addImage({ path: FIG("fig21_pipeline.png"), x: 0.42, y: 1.22, w: 9.16, h: 1.72,
  objectName: A("pipefig") });
const disc = [
  { h: "Validation-only selection", d: "Model and threshold frozen on validation; the test split is scored exactly once.", c: H.blue },
  { h: "De-duplication before splitting", d: "No flow can appear on both sides of the split, so no leakage path exists.", c: H.purple },
  { h: "Every original column kept", d: "78 raw columns retained; redundant ones are flagged, never silently dropped.", c: H.green },
];
disc.forEach((d, i) => {
  NG();
  const x = M + i * 3.05;
  s.addShape(pres.ShapeType.roundRect, { x, y: 3.18, w: 2.9, h: 1.28, rectRadius: 0.06,
    fill: { color: H.ice }, line: { color: d.c, width: 1.75 }, objectName: A("discip") });
  s.addText(d.h, { x: x + 0.18, y: 3.32, w: 2.54, h: 0.5, margin: 0, fontSize: 13, bold: true,
    color: d.c, isTextBox: true, objectName: A("dischead") });
  s.addText(d.d, { x: x + 0.18, y: 3.8, w: 2.54, h: 0.58, margin: 0, fontSize: 11,
    color: "2E3F5C", isTextBox: true, objectName: A("discbody") });
});
NG(); s.addText("Leakage discipline is the reason these numbers are worth reading at all.",
  { x: M, y: 4.6, w: 9.0, h: 0.3, margin: 0, fontSize: 11.5, italic: true, color: H.grey,
    isTextBox: true, objectName: A("pipefoot") });
s.addNotes("[3:20-3:55 | Riya] Flows come in, get cleaned, become 108 features, and are scored by two models that read deliberately different evidence — more on that later. Per-source aggregation runs alongside over hours. Three disciplines kept us honest: selection on validation only, test scored once; de-duplication before splitting; and we kept every original column rather than pruning to flatter the model.");

// ---- 9. features
s = newSlide("CONTENT", "2 - Data and pipeline");
s.addText("78 + 28 + 2 sentinel flags = 108 inputs", { placeholder: "title" });
kicker(s, "Each engineered feature is computed from a single row, so none of them can leak across the split");
const fgroups = [
  { n: "6", h: "Flow volume", d: "Size and direction balance in one number each", c: H.blue },
  { n: "4", h: "Emptiness & reply", d: "A probe is small, empty and often unanswered", c: H.red },
  { n: "4", h: "TCP flags", d: "SYN-dense per packet; a closed port answers RST", c: H.amber },
  { n: "3", h: "Timing", d: "Pacing — the first thing an evader changes", c: H.purple },
  { n: "3", h: "Length shape", d: "Probes are uniform in size; sessions are not", c: H.green },
  { n: "8", h: "Ports, window, rate", d: "Nmap's default window of 1024 is a tool fingerprint", c: H.navy },
];
fgroups.forEach((g, i) => {
  NG();
  const x = M + (i % 3) * 3.05, y = 1.3 + Math.floor(i / 3) * 1.06;
  s.addShape(pres.ShapeType.roundRect, { x, y, w: 2.9, h: 0.92, rectRadius: 0.05,
    fill: { color: H.ice }, line: { color: "D5DEEB", width: 1 }, objectName: A("fgrp") });
  s.addShape(pres.ShapeType.ellipse, { x: x + 0.16, y: y + 0.22, w: 0.48, h: 0.48,
    fill: { color: g.c }, line: { width: 0 }, objectName: A("fcirc") });
  s.addText(g.n, { x: x + 0.16, y: y + 0.29, w: 0.48, h: 0.34, margin: 0, fontSize: 14,
    bold: true, color: H.white, align: "center", isTextBox: true, objectName: A("fnum") });
  s.addText(g.h, { x: x + 0.74, y: y + 0.13, w: 2.0, h: 0.3, margin: 0, fontSize: 12.5,
    bold: true, color: C.text1, isTextBox: true, objectName: A("fhead") });
  s.addText(g.d, { x: x + 0.74, y: y + 0.43, w: 2.02, h: 0.44, margin: 0, fontSize: 9.5,
    color: "44567A", isTextBox: true, objectName: A("fdesc") });
});
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 3.52, w: 9.0, h: 0.96, rectRadius: 0.06,
  fill: { color: H.ink }, line: { width: 0 }, objectName: A("sentbanner") });
s.addText([
  { text: "The 2 sentinel flags  ", options: { bold: true, color: H.amber } },
  { text: "— the TCP window column uses −1 to mean \"never observed\". That is information, not a missing value, so we keep the −1 and add a flag beside it. Dropping those rows would have deleted a fifth of the scan traffic.",
    options: { color: "D7E0EE" } },
], { x: 0.72, y: 3.66, w: 8.6, h: 0.72, margin: 0, fontSize: 12.5, isTextBox: true,
  objectName: A("sentinel") });
NG(); s.addText("No single feature separates the classes — the best scores 0.94 alone, so a one-rule detector was never going to work.",
  { x: M, y: 4.6, w: 9.0, h: 0.3, margin: 0, fontSize: 11.5, italic: true, color: H.grey,
    isTextBox: true, objectName: A("featfoot") });
s.addNotes("[3:55-4:25 | Riya] 108 inputs: the 78 original columns, 28 we engineered, and two sentinel flags. The sentinel point is worth a sentence — the TCP window column uses minus one to mean 'never observed'. Treat that as missing and you throw away a fifth of the scan traffic. We keep it and flag it. And no single feature does the job — the best one alone scores 0.94 — so a hand-written rule was never going to be enough. Ojas takes it from here.");

// ---- 10. divider: models
pres.addSection({ title: "3 - Models and results" });
s = newSlide("SECTION", "3 - Models and results");
NG(); s.addText("03", { x: 0.62, y: 2.16, w: 0.9, h: 1.0, margin: 0, fontSize: 60, bold: true,
  color: H.green, isTextBox: true, objectName: A("secnum") });
s.addText("Baselines, models and what they actually showed", { placeholder: "title" });
s.addText("Four families on identical data — and an honest look at whether they differ", { placeholder: "body" });
s.addNotes("[4:25-4:30 | Ojas] Thanks. Models and results.");

// ---- 11. baselines and families
s = newSlide("CONTENT", "3 - Models and results");
s.addText("Two baselines, then four model families", { placeholder: "title" });
kicker(s, "Same split, same 108 features, same protocol — they differ in kind, not in settings");
NG(); s.addTable([
  [{ text: "Approach", options: { bold: true, color: H.white, fill: { color: H.ink } } },
   { text: "What it is", options: { bold: true, color: H.white, fill: { color: H.ink } } },
   { text: "Why it is here", options: { bold: true, color: H.white, fill: { color: H.ink } } }],
  ["Majority class", "Call everything benign", "Scores 57.5% accuracy and catches nothing — why accuracy is the wrong metric"],
  ["Single-feature rule", "Threshold on the best feature", "0.94 alone: proves one rule is not enough"],
  ["Logistic regression", "Linear, balanced class weights", "Interpretable floor; the honest comparison point"],
  ["Random Forest", "Bagged trees", "Non-linear, low variance"],
  ["Gradient Boosting", "scikit-learn histogram GBM", "Sequential error correction"],
  ["XGBoost", "Regularised boosting (Chen & Guestrin, 2016)", "Selected on validation — 15-candidate random search, 5-fold CV, PR-AUC"],
], { x: M, y: 1.26, w: 9.0, colW: [1.95, 2.75, 4.3], rowH: 0.36, fontSize: 11,
  color: "1E2B45", border: { type: "solid", color: "D5DEEB", pt: 1 },
  fill: { color: "FFFFFF" }, valign: "middle", objectName: A("modeltable") });
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 3.98, w: 9.0, h: 0.82, rectRadius: 0.06,
  fill: { color: H.ice }, line: { color: H.blue, width: 1.75 }, objectName: A("protocol") });
s.addText([
  { text: "The protocol that makes the comparison fair:  ", options: { bold: true, color: H.blue } },
  { text: "PR-AUC as the search metric; the alert threshold chosen on validation as the highest F1 inside the 5% ceiling; model and threshold frozen; the test split scored once, at the end.",
    options: { color: "2E3F5C" } },
], { x: 0.7, y: 4.1, w: 8.6, h: 0.62, margin: 0, fontSize: 12, isTextBox: true,
  objectName: A("protocoltext") });
s.addNotes("[4:30-5:05 | Ojas] Two baselines before any model: majority class, which gets 57.5 percent accuracy and catches zero scans — that is why we never report accuracy. And a single-feature threshold rule, which gets 0.94 and proves one rule isn't enough. Then four families that differ in kind, not in settings. XGBoost was selected on validation. The protocol at the bottom is what makes the comparison fair: search on PR-AUC, pick the threshold on validation inside the 5 percent ceiling, freeze, and score the test set once.");

// ---- 12. headline results
s = newSlide("CONTENT_DARK", "3 - Models and results");
s.addText("The headline numbers, scored once", { placeholder: "title" });
kicker(s, "32,041 flows the model had never seen, at the threshold frozen before we looked", true);
stat(s, { x: M, y: 1.28, w: 2.14, value: "0.99897", label: "recall — 14 missed scans\nof 13,604", color: H.green, vsize: 26, dark: true });
stat(s, { x: M + 2.29, y: 1.28, w: 2.14, value: "0", label: "false alarms on the\nlocked test split", color: H.blue, vsize: 32, dark: true });
stat(s, { x: M + 4.58, y: 1.28, w: 2.14, value: "0.0514%", label: "false alarms on 2.02M\nunseen benign flows", color: H.amber, vsize: 24, dark: true });
stat(s, { x: M + 6.87, y: 1.28, w: 2.13, value: "~100×", label: "inside both\nproposal targets", color: H.red, vsize: 26, dark: true });
NG(); s.addTable([
  [{ text: "Detector", options: { bold: true, color: H.white, fill: { color: "22365C" } } },
   { text: "Precision", options: { bold: true, color: H.white, fill: { color: "22365C" }, align: "center" } },
   { text: "Recall", options: { bold: true, color: H.white, fill: { color: "22365C" }, align: "center" } },
   { text: "F1", options: { bold: true, color: H.white, fill: { color: "22365C" }, align: "center" } },
   { text: "False-alarm rate", options: { bold: true, color: H.white, fill: { color: "22365C" }, align: "center" } },
   { text: "FP / FN", options: { bold: true, color: H.white, fill: { color: "22365C" }, align: "center" } }],
  ["Logistic regression (baseline)", { text: "0.99993", options: { align: "center" } }, { text: "0.99897", options: { align: "center" } }, { text: "0.99945", options: { align: "center" } }, { text: "0.0054%", options: { align: "center" } }, { text: "1 / 14", options: { align: "center" } }],
  ["Random Forest", { text: "1.00000", options: { align: "center" } }, { text: "0.99860", options: { align: "center" } }, { text: "0.99930", options: { align: "center" } }, { text: "0.0000%", options: { align: "center" } }, { text: "0 / 19", options: { align: "center" } }],
  ["Gradient Boosting", { text: "1.00000", options: { align: "center" } }, { text: "0.99838", options: { align: "center" } }, { text: "0.99919", options: { align: "center" } }, { text: "0.0000%", options: { align: "center" } }, { text: "0 / 22", options: { align: "center" } }],
  [{ text: "XGBoost — selected on validation", options: { bold: true } }, { text: "1.00000", options: { align: "center", bold: true } }, { text: "0.99897", options: { align: "center", bold: true } }, { text: "0.99949", options: { align: "center", bold: true } }, { text: "0.0000%", options: { align: "center", bold: true } }, { text: "0 / 14", options: { align: "center", bold: true } }],
  [{ text: "Ensemble, tightened — recommended", options: { bold: true, color: H.red } }, { text: "0.99802", options: { align: "center", color: H.red, bold: true } }, { text: "0.99971", options: { align: "center", color: H.red, bold: true } }, { text: "0.99886", options: { align: "center", color: H.red, bold: true } }, { text: "0.1464%", options: { align: "center", color: H.red, bold: true } }, { text: "27 / 4", options: { align: "center", color: H.red, bold: true } }],
], { x: M, y: 2.6, w: 9.0, colW: [3.0, 1.1, 1.1, 1.1, 1.5, 1.2], rowH: 0.33, fontSize: 10.5,
  color: "DCE5F2", fill: { color: H.navy }, valign: "middle",
  border: { type: "solid", color: "22365C", pt: 1 }, objectName: A("restable") });
NG(); s.addText("PR-AUC is 1.000000 for three of four families — which says port scans in this capture are easy to separate, not that the system is good. The evidence that separates good systems from bad is on the next five slides.",
  { x: M, y: 4.72, w: 9.0, h: 0.42, margin: 0, fontSize: 11, italic: true, color: "8FA3C0",
    isTextBox: true, objectName: A("resfoot") });
s.addNotes("[5:05-5:50 | Ojas] Here are the headline numbers. 99.897 percent recall, zero false alarms on the locked test split, and 0.05 percent on two million unseen benign flows — about a hundred times inside both targets. The red row is what we actually recommend deploying, and I'll explain why it looks worse in a moment. One warning: PR-AUC of 1.0 does not mean the system is good. It means this dataset is easy. The real evidence is in the next five slides.");

// ---- 13. are the models different
s = newSlide("CONTENT", "3 - Models and results");
s.addText("Are the four families actually different?", { placeholder: "title" });
kicker(s, "They differ by eight flows out of 32,041 — so we tested whether that difference is real");
NG(); s.addChart(pres.ChartType.bar, [{
  name: "Missed scans",
  labels: ["Logistic\nregression", "Random\nForest", "Gradient\nBoosting", "XGBoost"],
  values: [14, 19, 22, 14],
}], { x: M, y: 1.26, w: 4.25, h: 2.9, ...chartBase, barDir: "col",
  chartColors: [H.blue, H.purple, H.amber, H.green], valAxisHidden: true,
  dataLabelFontSize: 13, objectName: A("misschart") });
s.addText("Missed scans out of 13,604, locked test split",
  { x: M, y: 4.12, w: 4.25, h: 0.26, margin: 0, fontSize: 10, color: H.grey, align: "center",
    isTextBox: true, objectName: A("misscap") });
card(s, { x: 4.95, y: 1.26, w: 4.55, h: 1.58, glyph: "CI", color: H.blue,
  head: "Bootstrap, 2,000 resamples",
  body: "Recall 0.99897 [0.99838, 0.99949] for XGBoost. Scan and benign flows resampled separately, because recall is a proportion over one stratum and the alarm rate over the other. All four intervals overlap almost entirely.",
  bodySize: 10.5 });
card(s, { x: 4.95, y: 2.92, w: 4.55, h: 1.42, glyph: "p", color: H.amber,
  head: "Exact McNemar, six pairs",
  body: "One pair reaches p = 0.039 (Gradient Boosting's 22 against XGBoost's 14). Corrected for six comparisons, p = 0.23. No family is demonstrably better.",
  bodySize: 10.5 });
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 4.46, w: 9.0, h: 0.56, rectRadius: 0.05,
  fill: { color: H.ink }, line: { width: 0 }, objectName: A("sigbanner") });
s.addText([
  { text: "Why we say this out loud:  ", options: { bold: true, color: H.amber } },
  { text: "the brief asked us to call 14, 19 and 22 indistinguishable. One pair is not — so we report the p-value and the correction instead of the convenient claim.",
    options: { color: "D7E0EE" } },
], { x: 0.7, y: 4.54, w: 8.6, h: 0.4, margin: 0, fontSize: 11.5, isTextBox: true,
  objectName: A("sigtext") });
s.addNotes("[5:50-6:25 | Ojas] Eight flows separate the best family from the worst, so we asked whether that is signal. Bootstrap intervals with the two strata resampled separately: they overlap almost completely. Exact McNemar across all six pairs: one pair hits p equals 0.039, which after correcting for six comparisons is 0.23. So no family is demonstrably better. We're flagging this because it would have been easier to just say 'no difference' — the honest version has a caveat in it.");

// ---- 14. FP and FN
s = newSlide("CONTENT", "3 - Models and results");
s.addText("What the mistakes actually look like", { placeholder: "title" });
kicker(s, "Two real cases from the error analysis — not categories, individual flows");
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 1.24, w: 4.38, h: 3.1, rectRadius: 0.06,
  fill: { color: "FDF0F2" }, line: { color: H.red, width: 2 }, objectName: A("fncard") });
s.addText("FALSE NEGATIVE — a scan we missed", { x: 0.7, y: 1.38, w: 4.0, h: 0.3, margin: 0,
  fontSize: 11.5, bold: true, color: H.red, charSpacing: 0.5, isTextBox: true,
  objectName: A("fnhead") });
s.addText([
  { text: "Flow: ", options: { bold: true } },
  { text: "destination port 80, 10 packets out, 9 back, 8,558 bytes returned, model score 0.0001.\n", options: {} },
  { text: "Why it was missed: ", options: { bold: true } },
  { text: "the probe hit an open service, completed the handshake and got real data back — so it looks exactly like a legitimate session.\n", options: {} },
  { text: "Scale: ", options: { bold: true } },
  { text: "11 of the 14 misses drew a reply and 7 carried payload. Top ports: 80 (5), 445 (3), 139 (3).\n", options: {} },
  { text: "Security impact: ", options: { bold: true, color: H.red } },
  { text: "this is the costliest error class — these are the probes that found something.", options: { color: H.red } },
], { x: 0.7, y: 1.72, w: 4.0, h: 2.5, margin: 0, fontSize: 11, color: "3A2730",
  lineSpacing: 15, isTextBox: true, objectName: A("fnbody") });
NG(); s.addShape(pres.ShapeType.roundRect, { x: 5.12, y: 1.24, w: 4.38, h: 3.1, rectRadius: 0.06,
  fill: { color: "EFF6FF" }, line: { color: H.blue, width: 2 }, objectName: A("fpcard") });
s.addText("FALSE POSITIVE — a benign flow we flagged", { x: 5.32, y: 1.38, w: 4.0, h: 0.3,
  margin: 0, fontSize: 11.5, bold: true, color: H.blue, charSpacing: 0.5, isTextBox: true,
  objectName: A("fphead") });
s.addText([
  { text: "Flow: ", options: { bold: true } },
  { text: "one packet out, almost nothing back, no payload, sub-millisecond — a failed or abandoned connection.\n", options: {} },
  { text: "Why it fired: ", options: { bold: true } },
  { text: "that is the same shape as a probe. The model cannot tell a dead connection from a deliberate one.\n", options: {} },
  { text: "Scale: ", options: { bold: true } },
  { text: "zero on the test split; 1,038 across 2,021,250 unseen benign flows, and 1,022 of those on a single day.\n", options: {} },
  { text: "Security impact: ", options: { bold: true, color: H.blue } },
  { text: "analyst time only — and the response is to group low-tier alerts by source, not to retune.", options: { color: H.blue } },
], { x: 5.32, y: 1.72, w: 4.0, h: 2.5, margin: 0, fontSize: 11, color: "243648",
  lineSpacing: 15, isTextBox: true, objectName: A("fpbody") });
NG(); s.addText("The asymmetry is the point: our false positives cost minutes, our false negatives cost a foothold. That is why the recommended detector trades 27 false alarms for 10 fewer misses.",
  { x: M, y: 4.48, w: 9.0, h: 0.5, margin: 0, fontSize: 12, italic: true, color: "44567A",
    isTextBox: true, objectName: A("asym") });
s.addNotes("[6:25-7:00 | Ojas] Concrete examples. On the left, a scan we missed: port 80, the handshake completed, eight and a half kilobytes came back. It looks like a real session because functionally it was one — the probe found an open service. Eleven of our fourteen misses drew a reply. On the right, a false positive: one packet out, nothing back, sub-millisecond. An abandoned connection has the same shape as a probe. Note the asymmetry — a false positive costs an analyst two minutes, a false negative is a foothold we never saw.");

// ---- 15. divider: robustness
pres.addSection({ title: "4 - Generalization and robustness" });
s = newSlide("SECTION", "4 - Generalization and robustness");
NG(); s.addText("04", { x: 0.62, y: 2.16, w: 0.9, h: 1.0, margin: 0, fontSize: 60, bold: true,
  color: H.amber, isTextBox: true, objectName: A("secnum") });
s.addText("Does it hold up away from the training day?", { placeholder: "title" });
s.addText("A bigger dataset, then a deliberate attack on our own detector", { placeholder: "body" });
s.addNotes("[7:00-7:05 | Ojas] Now the part that matters: does it hold up.");

// ---- 16. generalization
s = newSlide("CONTENT", "4 - Generalization and robustness");
s.addText("Seventy times more data, 13 unseen attacks", { placeholder: "title" });
kicker(s, "Scored unchanged, at the frozen threshold, on every other CICIDS2017 capture day");
NG(); s.addChart(pres.ChartType.bar, [{
  name: "Benign false-alarm rate (%)",
  labels: ["Mon", "Tue", "Wed", "Thu AM", "Thu PM", "Fri AM", "Fri PM"],
  values: [0.0, 0.0036, 0.0002, 0.0, 0.4049, 0.0, 0.0],
}], { x: M, y: 1.26, w: 5.3, h: 2.72, ...chartBase, barDir: "col",
  chartColors: [H.blue, H.blue, H.blue, H.blue, H.red, H.blue, H.blue],
  valAxisHidden: true, dataLabelFormatCode: '0.000"%"', dataLabelFontSize: 9,
  objectName: A("genchart") });
s.addText("Benign false-alarm rate per unseen day (%); ceiling is 5%",
  { x: M, y: 3.94, w: 5.3, h: 0.26, margin: 0, fontSize: 10, color: H.grey, align: "center",
    isTextBox: true, objectName: A("gencap") });
stat(s, { x: 6.02, y: 1.26, w: 1.68, value: "2.36M", label: "flows scored\nin one pass", color: H.blue, vsize: 20, h: 1.08 });
stat(s, { x: 7.82, y: 1.26, w: 1.68, value: "13", label: "attack types\nnever seen", color: H.purple, vsize: 20, h: 1.08 });
stat(s, { x: 6.02, y: 2.44, w: 1.68, value: "0.0514%", label: "overall benign\nalarm rate", color: H.green, vsize: 15, h: 1.08 });
stat(s, { x: 7.82, y: 2.44, w: 1.68, value: "120", label: "of 334,807 other-\nattack flows", color: H.amber, vsize: 20, h: 1.08 });
s.addText([
  { text: "Cost: ", options: { bold: true, color: H.navy } },
  { text: "49 s, ~48,000 flows/s, 4,183 MB peak on one laptop CPU, no GPU. Memory, not time, would force a chunked reader on a bigger capture.", options: { color: "2E3F5C" } },
], { x: 6.02, y: 3.62, w: 3.48, h: 0.62, margin: 0, fontSize: 9.5, isTextBox: true,
  objectName: A("gencost") });
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 4.3, w: 9.0, h: 0.68, rectRadius: 0.05,
  fill: { color: H.ice }, line: { color: H.amber, width: 1.75 }, objectName: A("genlimit") });
s.addText([
  { text: "The honest limit:  ", options: { bold: true, color: H.amber } },
  { text: "all seven days come from the same lab network in the same week. This measures transfer across days and traffic mixes — not across organisations. We did not map UNSW-NB15 onto these features, because a mapping we could not validate is worse than no number.",
    options: { color: "2E3F5C" } },
], { x: 0.7, y: 4.38, w: 8.6, h: 0.54, margin: 0, fontSize: 10.5, isTextBox: true,
  objectName: A("genlimittext") });
s.addNotes("[7:05-7:45 | Ojas] We scored the model unchanged on all seven other capture days — 2.36 million flows, seventy times the test split, with thirteen attack types it had never seen. Overall false alarms: 0.05 percent, well inside the 5 percent ceiling. The red bar is Thursday afternoon, 0.405 percent, and we profile that day separately. Of 334,000 flows from other attack families, it flagged 120 — it is specific to scanning, which is a limitation as much as a strength. And the honest caveat: same lab, same week. This is transfer across days, not across organisations.");

// ---- 17. the attack
s = newSlide("CONTENT_DARK", "4 - Generalization and robustness");
s.addText("Then we attacked it, and it collapsed", { placeholder: "title" });
kicker(s, "Five evasion techniques applied to the 13,604 held-out scan flows — nothing else changed", true);
NG(); s.addChart(pres.ChartType.bar, [{
  name: "Recall",
  labels: ["No attack", "Timing 10×", "Timing 100×", "Timing 1000×", "Padding 24 B",
           "Padding 64 B", "Window reshape", "Handshake mimic", "Combined"],
  values: [0.9990, 0.9800, 0.0685, 0.0040, 0.0004, 0.0000, 0.9963, 0.0093, 0.0000],
}], { x: M, y: 1.3, w: 9.0, h: 2.5, ...chartBase, barDir: "col",
  chartColors: [H.green, H.green, H.red, H.red, H.red, H.red, H.green, H.red, H.red],
  valAxisHidden: true, dataLabelFormatCode: "0.0000", dataLabelFontSize: 9.5,
  dataLabelColor: "C8D3E4", catAxisLabelColor: "C8D3E4", catAxisLabelFontSize: 8.5,
  objectName: A("attackchart") });
s.addText("Recall of the deployed single model under each evasion attack",
  { x: M, y: 3.76, w: 9.0, h: 0.26, margin: 0, fontSize: 10, color: "8FA3C0", align: "center",
    isTextBox: true, objectName: A("attackcap") });
stat(s, { x: M, y: 4.02, w: 2.9, value: "0.0004", label: "recall after 24 bytes of padding",
  color: H.red, vsize: 24, h: 1.08, dark: true });
stat(s, { x: M + 3.05, y: 4.02, w: 2.9, value: "0.2573", label: "mean recall across five attacks",
  color: H.amber, vsize: 24, h: 1.08, dark: true });
stat(s, { x: M + 6.1, y: 4.02, w: 2.9, value: "0.0000", label: "recall under the combined attack",
  color: H.red, vsize: 24, h: 1.08, dark: true });
s.addNotes("[7:45-8:20 | Ojas] This is the slide that changed the project. We built five evasion attacks and ran them on the held-out scan flows. Twenty-four bytes of padding per probe — one trivial change — took recall from 0.999 to 0.0004. The combined attack took it to zero. Mean recall across the families: 0.26. The diagnosis is uncomfortable: the model had learned that a scan is short, empty and unanswered, and all three of those are the attacker's choice. Our headline accuracy had been measuring the dataset, not the detector.");

// ---- 18. the fix
s = newSlide("CONTENT", "4 - Generalization and robustness");
s.addText("The fix: partition by who controls what", { placeholder: "title" });
kicker(s, "A closed port answers with RST whether the attacker likes it or not — that evidence cannot be faked");
const parts = [
  { n: "55", h: "Attacker-controlled", d: "Timing, payload size, TCP window, handshake completion — rewritten with a command-line flag", c: H.red },
  { n: "30", h: "Mixed", d: "Shaped by both sides of the conversation", c: H.amber },
  { n: "23", h: "Target-controlled", d: "How the target replied. The only fifth of the evidence the attacker cannot author", c: H.green },
];
parts.forEach((p, i) => {
  NG();
  const x = M + i * 3.05;
  s.addShape(pres.ShapeType.roundRect, { x, y: 1.26, w: 2.9, h: 1.42, rectRadius: 0.06,
    fill: { color: H.ice }, line: { color: p.c, width: 2 }, objectName: A("partcard") });
  s.addText(p.n, { x: x + 0.14, y: 1.36, w: 0.9, h: 0.5, margin: 0, fontSize: 28, bold: true,
    color: p.c, align: "center", isTextBox: true, objectName: A("partnum") });
  s.addText(p.h, { x: x + 1.02, y: 1.42, w: 1.76, h: 0.42, margin: 0, fontSize: 12.5,
    bold: true, color: C.text1, isTextBox: true, objectName: A("parthead") });
  s.addText(p.d, { x: x + 0.16, y: 1.9, w: 2.6, h: 0.72, margin: 0, fontSize: 10,
    color: "44567A", isTextBox: true, objectName: A("partdesc") });
});
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 2.84, w: 9.0, h: 1.12, rectRadius: 0.06,
  fill: { color: H.ink }, line: { width: 0 }, objectName: A("ensbox") });
s.addText("The ensemble", { x: 0.72, y: 2.96, w: 2.4, h: 0.32, margin: 0, fontSize: 14,
  bold: true, color: H.white, isTextBox: true, objectName: A("enshead") });
s.addText("A second classifier trained on the 23 target-controlled features alone, beside the adversarially hardened model. Alert if either fires. They read disjoint evidence, so they fail on disjoint attacks.",
  { x: 0.72, y: 3.3, w: 5.5, h: 0.56, margin: 0, fontSize: 11.5, color: "C8D3E4",
    isTextBox: true, objectName: A("ensbody") });
s.addText([
  { text: "0.0000", options: { fontSize: 22, bold: true, color: H.red } },
  { text: "   →   ", options: { fontSize: 16, color: "8FA3C0" } },
  { text: "0.9868", options: { fontSize: 22, bold: true, color: H.green } },
], { x: 6.06, y: 3.02, w: 3.4, h: 0.52, margin: 0, align: "center", isTextBox: true,
  objectName: A("ensdelta") });
s.addText("worst-case recall under attack, at the operating point we recommend",
  { x: 6.06, y: 3.54, w: 3.4, h: 0.36, margin: 0, fontSize: 9.5, color: "8FA3C0",
    align: "center", isTextBox: true, objectName: A("ensdeltacap") });
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 4.08, w: 9.0, h: 0.88, rectRadius: 0.05,
  fill: { color: "FDF0F2" }, line: { color: H.red, width: 1.75 }, objectName: A("breach") });
s.addText([
  { text: "And a breach we found by rescoring every flow instead of a sample:  ", options: { bold: true, color: H.red } },
  { text: "at the ensemble's original threshold, one unseen day flags 12.874% of benign traffic — past our own 5% ceiling. Tightening the second member to the 99.9th percentile brings every day inside it (0.6284% overall, 4.410% worst day). The ceiling picks the threshold, not analyst taste.",
    options: { color: "3A2730" } },
], { x: 0.7, y: 4.16, w: 8.6, h: 0.74, margin: 0, fontSize: 10.5, isTextBox: true,
  objectName: A("breachtext") });
s.addNotes("[8:20-9:05 | Ojas] The fix is not a better model, it's a better question: who controls each feature? We partitioned all 108 — 55 the attacker controls outright, 30 mixed, 23 controlled by the target. A closed port answers with RST whether the attacker wants it to or not. We trained a second classifier on only those 23 and alert if either model fires. Worst case under attack goes from zero to 0.9868. And one more finding: when we rescored every flow rather than a sample, the ensemble's original threshold breached our own 5 percent ceiling on one day at nearly 13 percent. Tightening fixes it. We report that because we found it in our own numbers.");

// ---- 19. responsible AI
pres.addSection({ title: "5 - Responsible AI and operations" });
s = newSlide("CONTENT", "5 - Responsible AI and operations");
s.addText("Privacy, fairness and misuse", { placeholder: "title" });
kicker(s, "Reviewed as a deployment decision, not as a checklist at the end");
const rai = [
  { g: "P", h: "Privacy by construction", d: "Flow metadata only — no payload read or stored, no user identity. All 108 features are counts, sizes, timings and flag totals. When source IPs are added, store them as keyed hashes outside a short triage buffer.", c: H.blue },
  { g: "F", h: "Performance parity", d: "Checked across service group, flow size, capture period and day. Recall spans 0.9394 to 1.0000, weakest on file-sharing ports; no group raises a false alarm. No demographics in the data, so this is parity, not a fairness audit.", c: H.green },
  { g: "H", h: "Human in the loop, always", d: "No automatic blocking at any tier. The allowlist suppresses but never deletes, and every suppression keeps its status and matching entry for audit.", c: H.purple },
  { g: "M", h: "Misuse we can name", d: "Anyone who can read the scores can tune an evasion against them — we demonstrated exactly that on ourselves. Keep the scoring interface internal and logged.", c: H.red },
];
rai.forEach((r, i) => {
  NG();
  const x = M + (i % 2) * 4.6, y = 1.26 + Math.floor(i / 2) * 1.68;
  s.addShape(pres.ShapeType.roundRect, { x, y, w: 4.4, h: 1.52, rectRadius: 0.06,
    fill: { color: H.ice }, line: { color: "D5DEEB", width: 1 }, objectName: A("raicard") });
  s.addShape(pres.ShapeType.ellipse, { x: x + 0.18, y: y + 0.18, w: 0.42, h: 0.42,
    fill: { color: r.c }, line: { width: 0 }, objectName: A("raicirc") });
  s.addText(r.g, { x: x + 0.18, y: y + 0.22, w: 0.42, h: 0.34, margin: 0, fontSize: 13,
    bold: true, color: H.white, align: "center", isTextBox: true, objectName: A("raiglyph") });
  s.addText(r.h, { x: x + 0.72, y: y + 0.2, w: 3.5, h: 0.32, margin: 0, fontSize: 13.5,
    bold: true, color: C.text1, isTextBox: true, objectName: A("raihead") });
  s.addText(r.d, { x: x + 0.22, y: y + 0.64, w: 3.96, h: 0.8, margin: 0, fontSize: 10,
    color: "2E3F5C", isTextBox: true, objectName: A("raibody") });
});
NG(); s.addText("Out of scope, stated in the model card: automatic blocking of any kind, detecting other attack classes, attributing intent or identity, and flows from an incompatible exporter.",
  { x: M, y: 4.66, w: 9.0, h: 0.34, margin: 0, fontSize: 11, italic: true, color: H.grey,
    isTextBox: true, objectName: A("raifoot") });
s.addNotes("[9:05-9:35 | Riya] Responsible AI, treated as a deployment decision. Privacy is structural — we read metadata, never payload, and no user identity is needed. We checked performance parity across service group, flow size and time: recall ranges from 0.94 to 1.0, weakest on file-sharing ports, and no group gets false alarms. Humans decide at every tier; nothing is ever blocked automatically. And the misuse case is real — anyone who reads the scores can tune an evasion. We know, because we did it to ourselves.");

// ---- 20. monitoring + response
s = newSlide("CONTENT", "5 - Responsible AI and operations");
s.addText("Monitoring and the response workflow", { placeholder: "title" });
kicker(s, "Every baseline recalibrated on the detector we recommend, not the one that scored best");
NG(); s.addImage({ path: FIG("fig22_response_workflow.png"), x: 0.42, y: 1.2, w: 9.16, h: 1.56,
  objectName: A("wfimg") });
NG(); s.addTable([
  [{ text: "Monitored signal", options: { bold: true, color: H.white, fill: { color: H.ink } } },
   { text: "Measured baseline", options: { bold: true, color: H.white, fill: { color: H.ink } } },
   { text: "Trigger", options: { bold: true, color: H.white, fill: { color: H.ink } } }],
  ["Alert volume", "16–11,130 alerts/day across 7 unseen days", ">33,390/day, or any alert from a source and port that normally produce none"],
  ["Benign false-alarm rate", "0.6284%; worst day 4.410%", ">5% on any day, or >2× the worst observed day for two days running"],
  ["Feature drift (PSI)", "37 of 108 features cross the investigate line on some day", "PSI > 0.25 for two consecutive days — triggers a look, never an automatic retrain"],
  ["Missed scans found later", "Any scan another control catches that we did not", "Becomes a permanent regression case the next model must pass"],
], { x: M, y: 2.92, w: 9.0, colW: [1.9, 3.0, 4.1], rowH: 0.33, fontSize: 10,
  color: "1E2B45", border: { type: "solid", color: "D5DEEB", pt: 1 },
  fill: { color: "FFFFFF" }, valign: "middle", objectName: A("montable") });
NG(); s.addText("An 11,130-alert day is workable because the queue is not 11,130 items: alerts are grouped per source first, that day's come from a handful of hosts, and only the high tier is read flow by flow.",
  { x: M, y: 4.66, w: 9.0, h: 0.34, margin: 0, fontSize: 11, italic: true, color: "44567A",
    isTextBox: true, objectName: A("monfoot") });
s.addNotes("[9:35-10:05 | Riya] Operationally: score, check the allowlist, tier, correlate per source, then a human decides, responds, and the verdict comes back as a training label. Stages one to four and seven are automatic; five and six are people. The monitoring table has measured baselines, not guessed ones — and we recalibrated all of them on the ensemble we recommend rather than the single model. On volume: 11,000 alerts sounds unmanageable, but they're grouped per source and on that day they come from a handful of hosts.");

// ---- 21. demo
pres.addSection({ title: "6 - Demo" });
s = newSlide("CONTENT_DARK", "6 - Demo");
s.addText("Live demo: the analyst's queue", { placeholder: "title" });
kicker(s, "streamlit run dashboard/app.py  —  the prototype the proposal promised", true);
NG(); s.addImage({ path: ASSET("demo_alert_queue.jpg"), x: 0.5, y: 1.22, w: 5.55, h: 3.15,
  objectName: A("demoimg") });
const demoSteps = [
  "Load a flow file and score it — the held-out test split, or any unseen capture day",
  "Alerts ranked by score, tiered High / Medium / Low, riskiest first",
  "Every alert carries a plain-English \"why\": only one packet sent, no reply, no payload",
  "Drag the threshold slider and watch volume and recall trade against each other live",
  "Allowlist column shows which alerts an approved internal scanner would suppress",
];
demoSteps.forEach((d, i) => {
  NG();
  const y = 1.26 + i * 0.63;
  s.addShape(pres.ShapeType.ellipse, { x: 6.22, y, w: 0.34, h: 0.34,
    fill: { color: H.red }, line: { width: 0 }, objectName: A("demonum") });
  s.addText(String(i + 1), { x: 6.22, y: y + 0.03, w: 0.34, h: 0.28, margin: 0, fontSize: 11,
    bold: true, color: H.white, align: "center", isTextBox: true, objectName: A("demodigit") });
  s.addText(d, { x: 6.66, y: y - 0.03, w: 2.86, h: 0.6, margin: 0, fontSize: 10.5,
    color: "D7E0EE", isTextBox: true, objectName: A("demotext") });
});
NG(); s.addText("Backup if the live demo fails: the next slide and these screenshots are committed under reports/presentations/assets/.",
  { x: M, y: 4.56, w: 9.0, h: 0.34, margin: 0, fontSize: 10.5, italic: true, color: "8FA3C0",
    isTextBox: true, objectName: A("demobackup") });
s.addNotes("[10:05-11:05 | Riya, driving the laptop] This is the dashboard. It loads a flow file, scores it with the selected model, and ranks the alerts so the riskiest are reviewed first. Each row carries a plain-English reason — 'only one packet was sent, the flow lasted under a millisecond'. I'll drag the threshold slider so you can see alert volume and recall trade off live. The allowlist column shows what an approved internal scanner would have suppressed. If the live version misbehaves, the next slide has the backup.");

// ---- 22. demo backup
s = newSlide("CONTENT", "6 - Demo");
s.addText("Demo backup: where the alerts are aimed", { placeholder: "title" });
kicker(s, "Captured from the running dashboard — the fallback if the live version will not start");
NG(); s.addImage({ path: ASSET("demo_alert_ports.jpg"), x: 0.5, y: 1.2, w: 6.05, h: 3.44,
  objectName: A("backupimg") });
card(s, { x: 6.74, y: 1.2, w: 2.76, h: 1.78, glyph: "→", color: H.blue,
  head: "What this shows",
  body: "Alert destination ports for one scored file. The spread across 21, 22, 80, 445 and high numbered ports is the signature of a sweep rather than one service being used.",
  bodySize: 10 });
card(s, { x: 6.74, y: 2.98, w: 2.76, h: 1.78, glyph: "i", color: H.amber,
  head: "Honest framing",
  body: "No source IPs in this release, so the dashboard says so rather than faking the column. Per-source aggregation is simulated, not measured.",
  bodySize: 10 });
s.addNotes("[backup only | Riya] If the live demo will not start, this is the same view captured earlier. The port spread is the sweep signature. Note the dashboard says explicitly that source IPs are unavailable in this release rather than inventing the column.");

// ---- 23. limitations and recommendations
pres.addSection({ title: "7 - Close" });
s = newSlide("CONTENT", "7 - Close");
s.addText("What we would tell a security team to do", { placeholder: "title" });
kicker(s, "The limitations are real and the recommendation is shaped around them");
NG(); s.addText("LIMITATIONS", { x: M, y: 1.24, w: 4.3, h: 0.28, margin: 0, fontSize: 11,
  bold: true, color: H.red, charSpacing: 1.5, isTextBox: true, objectName: A("limhead") });
s.addText([
  { text: "A patient attacker still wins.", options: { bold: true, breakLine: true } },
  { text: "A scan paced beyond one probe per 91 seconds escapes every stage inside a 24-hour window.", options: { breakLine: true } },
  { text: "One lab network, one week, 2017, one tool.", options: { bold: true, breakLine: true } },
  { text: "No modern capture validated; transfer across organisations untested.", options: { breakLine: true } },
  { text: "The allowlist and per-source stage are simulated.", options: { bold: true, breakLine: true } },
  { text: "The public release has no source IP or timestamp, so host attribution was synthesised.", options: { breakLine: true } },
  { text: "The ensemble costs ~12× the false alarms", options: { bold: true, breakLine: true } },
  { text: "of the single model at the recommended point — robustness is bought, not free.", options: {} },
], { x: M, y: 1.56, w: 4.3, h: 3.0, margin: 0, fontSize: 10.5, color: "2E3F5C",
  lineSpacing: 14, isTextBox: true, objectName: A("limbody") });
NG(); s.addText("RECOMMENDATIONS", { x: 5.2, y: 1.24, w: 4.3, h: 0.28, margin: 0, fontSize: 11,
  bold: true, color: H.green, charSpacing: 1.5, isTextBox: true, objectName: A("rechead") });
s.addText([
  { text: "Deploy the ensemble as a ranked queue,", options: { bold: true, breakLine: true } },
  { text: "with human review at every tier and no automatic blocking.", options: { breakLine: true } },
  { text: "Run the invariant member at the 99.9th percentile.", options: { bold: true, breakLine: true } },
  { text: "The 5% ceiling picks that threshold — it is not an analyst-capacity preference.", options: { breakLine: true } },
  { text: "Pair it with per-source aggregation and choose the window deliberately:", options: { bold: true, breakLine: true } },
  { text: "24 hours catches a probe every 91 s, seven days every 637 s.", options: { breakLine: true } },
  { text: "Get the IP-bearing release next.", options: { bold: true, breakLine: true } },
  { text: "It replaces the simulation with a measurement and unlocks the allowlist.", options: {} },
], { x: 5.2, y: 1.56, w: 4.3, h: 3.0, margin: 0, fontSize: 10.5, color: "2E3F5C",
  lineSpacing: 14, isTextBox: true, objectName: A("recbody") });
NG(); s.addShape(pres.ShapeType.roundRect, { x: M, y: 4.46, w: 9.0, h: 0.58, rectRadius: 0.05,
  fill: { color: H.ink }, line: { width: 0 }, objectName: A("limbanner") });
s.addText("12 of the 13 commitments we made across four deliverables were met in full. The one that was not is the per-source stage, because the data to test it is behind a consent form whose mirror failed certificate checks.",
  { x: 0.7, y: 4.55, w: 8.6, h: 0.42, margin: 0, fontSize: 11, color: "D7E0EE",
    isTextBox: true, objectName: A("limbannertext") });
s.addNotes("[11:05-11:40 | Ojas] Limitations, stated plainly. A patient attacker still wins — pace beyond one probe per 91 seconds and you're through. One lab, one week, one tool. The allowlist and per-source stage are simulated because the public release has no IPs. And robustness costs about twelve times the false alarms. Our recommendation: deploy the ensemble as a ranked queue with humans at every tier, run the second member tightened because the ceiling forces it, pair it with per-source aggregation, and get the IP-bearing release so the simulation becomes a measurement.");

// ---- 24. close
s = newSlide("CLOSE", "7 - Close");
NG(); s.addText("THE ONE THING TO TAKE AWAY", { x: 0.8, y: 1.06, w: 8.4, h: 0.3,
  margin: 0, fontSize: 12, bold: true, color: H.red, charSpacing: 2, isTextBox: true,
  objectName: A("closeeyebrow") });
s.addText("Choose features for who controls them, not for how well they separate the training data", { placeholder: "title" });
NG();
[["99.90%", "recall, test split", H.green], ["0.0514%", "alarms, 2M unseen flows", H.blue],
 ["0 → 0.9868", "worst case under attack", H.amber]].forEach(([v, l, c], i) => {
  const x = 0.8 + i * 2.85;
  s.addText(v, { x, y: 3.16, w: 2.7, h: 0.46, margin: 0, fontSize: 24, bold: true,
    color: c, isTextBox: true, objectName: A("closestat") });
  s.addText(l, { x, y: 3.62, w: 2.7, h: 0.3, margin: 0, fontSize: 11, color: "8FA3C0",
    isTextBox: true, objectName: A("closestatlab") });
});
s.addShape(pres.ShapeType.rect, { x: 0.8, y: 4.06, w: 8.4, h: 0.025,
  fill: { color: "2A3A5C" }, line: { width: 0 }, objectName: A("closerule") });
NG(); s.addText("Questions", { x: 0.8, y: 4.26, w: 2.2, h: 0.4, margin: 0, fontSize: 20,
  bold: true, color: H.white, isTextBox: true, objectName: A("closeq") });
s.addText("github.com/riyap3111/ScanShield   ·   25 unit tests   ·   bash run_all.sh reproduces every number",
  { x: 2.6, y: 4.35, w: 6.8, h: 0.3, margin: 0, fontSize: 10.5, color: "8FA3C0",
    isTextBox: true, objectName: A("closerepo") });
s.addText("Riya Sanjiv Pradhan  ·  Ojas Prashant Suratkar  ·  Team NetSentries",
  { x: 0.8, y: 4.88, w: 8.6, h: 0.3, margin: 0, fontSize: 10.5, color: "61708A",
    isTextBox: true, objectName: A("closeteam") });
s.addNotes("[11:40-12:00 | both] To close: the one sentence we'd want you to keep is that choosing features for who controls them matters more than choosing a better algorithm. Every number in this deck comes out of the repository — 25 unit tests, one command reproduces all of it. We're happy to take questions, and either of us can answer on any section.");

// ---------------------------------------------------------------- write
(async () => {
  const out = path.join(REPO, "reports/presentations/NetSentries_ScanShield_Presentation.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote " + out);
})();
