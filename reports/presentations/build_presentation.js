// ScanShield in-class presentation - 15 slides, cartoon-led.
// Build:  NODE_PATH="$PWD/node_modules" node build.js
// Then:   python3 animate.py <out.pptx>   to add transitions and build steps.
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(
  "/Users/riyapradhan/.claude/skills/synced/51fc0106-b196-4c60-b3b0-a6e2b6814cf1_43b9f1b1-30c0-4bad-96cd-e1391f478921/pptx/scripts/apply_theme.js");

const REPO = "/Users/riyapradhan/Desktop/ScanShield";
const ART = (n) => path.join(REPO, "reports/presentations/assets", n);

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
const H = { ink: "0B1020", navy: "15233D", ice: "EDF1F7", red: "E23E57",
            blue: "2A78B5", green: "4C9F70", amber: "E8A33D",
            purple: "8E5EA2", grey: "7A869A", white: "FFFFFF",
            edge: "D5DEEB", slate: "2E3F5C" };

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";              // 10" x 5.625"
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.author = "NetSentries";
pres.company = "IS 665 Cybersecurity Analytics";
pres.title = "ScanShield: catching the knock-on-every-door step";
const C = pres.SchemeColor;

const W = 10, HGT = 5.625, M = 0.5;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "TITLE",
  background: { color: C.text1 },
  objects: [
    { rect: { x: 0, y: 0, w: W, h: HGT, fill: { color: H.ink } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 0.86, w: 8.6,
        h: 0.95, fontSize: 40, bold: true, color: C.background1, align: "left" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.72, y: 1.86, w: 8.6,
        h: 0.5, fontSize: 17, color: "C8D3E4", align: "left" }, text: "" } },
  ],
});

const footer = (dark) => ([
  { text: { text: "ScanShield  ·  NetSentries", options: { x: M, y: 5.17, w: 4, h: 0.28,
      fontSize: 10, color: dark ? "61708A" : H.grey, align: "left", isTextBox: true } } },
  { placeholder: { options: { name: "sldnum", type: "sldNum", x: 9.0, y: 5.17, w: 0.6,
      h: 0.28, fontSize: 10, color: dark ? "61708A" : H.grey, align: "right" } } },
]);

pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.28, w: 9.0,
        h: 0.6, fontSize: 26, bold: true, color: C.text1, align: "left" }, text: "" } },
    ...footer(false),
  ],
});

pres.defineSlideMaster({
  title: "CONTENT_DARK",
  background: { color: C.text1 },
  objects: [
    { rect: { x: 0, y: 0, w: W, h: HGT, fill: { color: H.ink } } },
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.28, w: 9.0,
        h: 0.6, fontSize: 26, bold: true, color: C.background1, align: "left" }, text: "" } },
    ...footer(true),
  ],
});

pres.defineSlideMaster({
  title: "CLOSE",
  background: { color: C.text1 },
  objects: [
    { rect: { x: 0, y: 0, w: W, h: HGT, fill: { color: H.ink } } },
    { placeholder: { options: { name: "title", type: "title", x: 0.75, y: 0.82, w: 8.5,
        h: 1.32, fontSize: 28, bold: true, color: C.background1, align: "left" }, text: "" } },
  ],
});

// ---------------------------------------------------------------- helpers
let anim = 0, grp = 0;
const NG = () => { grp += 1; };          // one build step
const A = (label) => `g${String(grp).padStart(2, "0")}_${label}${++anim}`;
function newSlide(masterName, sectionTitle) {
  anim = 0; grp = 0;
  return pres.addSlide({ masterName, sectionTitle });
}

/** Italic line under the slide title. */
function kicker(s, text, dark = false) {
  NG();
  s.addText(text, { x: M, y: 0.9, w: 9.0, h: 0.32, margin: 0, fontSize: 13.5, italic: true,
    color: dark ? "8FA3C0" : H.grey, isTextBox: true, objectName: A("kicker") });
}

/** Big number over a short label. */
function stat(s, { x, y, w, h = 1.15, value, label, color, vsize = 28, dark = false }) {
  NG();
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.07,
    fill: { color: dark ? H.navy : H.ice }, line: { color, width: 2.25 },
    objectName: A("statcard") });
  s.addText(value, { x: x + 0.08, y: y + 0.08, w: w - 0.16, h: 0.56, margin: 0, fontSize: vsize,
    bold: true, color, align: "center", isTextBox: true, objectName: A("statval") });
  s.addText(label, { x: x + 0.12, y: y + 0.64, w: w - 0.24, h: h - 0.7, margin: 0, fontSize: 11,
    color: dark ? "AFBDD2" : H.navy, align: "center", valign: "top", isTextBox: true,
    objectName: A("statlab") });
}

/** Icon circle on the left, bold head and plain body on the right. */
function tile(s, { x, y, w, h, glyph, color, head, body, dark = false, bodySize = 11.5 }) {
  NG();
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.06,
    fill: { color: dark ? H.navy : H.ice }, line: { color: dark ? "22365C" : H.edge, width: 1 },
    objectName: A("tile") });
  s.addShape(pres.ShapeType.ellipse, { x: x + 0.18, y: y + 0.18, w: 0.4, h: 0.4,
    fill: { color }, line: { color, width: 0 }, objectName: A("tileicon") });
  s.addText(glyph, { x: x + 0.18, y: y + 0.21, w: 0.4, h: 0.34, margin: 0, fontSize: 13,
    bold: true, color: H.white, align: "center", isTextBox: true, objectName: A("tileglyph") });
  s.addText(head, { x: x + 0.66, y: y + 0.19, w: w - 0.82, h: 0.34, margin: 0, fontSize: 13.5,
    bold: true, color: dark ? C.background1 : C.text1, isTextBox: true, objectName: A("tilehead") });
  s.addText(body, { x: x + 0.22, y: y + 0.62, w: w - 0.44, h: h - 0.76, margin: 0,
    fontSize: bodySize, color: dark ? "C3D0E2" : H.slate, isTextBox: true,
    objectName: A("tilebody") });
}

/** Narrow card: colour rule on top, head, body. */
function mini(s, { x, y, w, h, color, head, body, dark = false, bodySize = 11.5 }) {
  NG();
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.06,
    fill: { color: dark ? H.navy : H.ice }, line: { color: dark ? "22365C" : H.edge, width: 1 },
    objectName: A("mini") });
  s.addShape(pres.ShapeType.rect, { x: x + 0.16, y: y + 0.18, w: 0.5, h: 0.075,
    fill: { color }, line: { color, width: 0 }, objectName: A("minirule") });
  s.addText(head, { x: x + 0.16, y: y + 0.33, w: w - 0.32, h: 0.3, margin: 0, fontSize: 13.5,
    bold: true, color: dark ? C.background1 : C.text1, isTextBox: true, objectName: A("minihead") });
  s.addText(body, { x: x + 0.16, y: y + 0.66, w: w - 0.32, h: h - 0.78, margin: 0,
    fontSize: bodySize, color: dark ? "C3D0E2" : H.slate, isTextBox: true,
    objectName: A("minibody") });
}

/** Full-width note bar. */
function bar(s, { y, text, color = H.blue, h = 0.5, x = M, w = 9.0, dark = false, size = 12.5 }) {
  NG();
  s.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.06,
    fill: { color: dark ? H.navy : H.ice }, line: { color, width: 1.5 }, objectName: A("bar") });
  s.addShape(pres.ShapeType.ellipse, { x: x + 0.2, y: y + h / 2 - 0.065, w: 0.13, h: 0.13,
    fill: { color }, line: { color, width: 0 }, objectName: A("bardot") });
  s.addText(text, { x: x + 0.44, y, w: w - 0.6, h, margin: 0, fontSize: size, valign: "middle",
    color: dark ? "C3D0E2" : H.slate, isTextBox: true, objectName: A("bartext") });
}

const chartBase = {
  showLegend: false, showTitle: false,
  catAxisLabelColor: H.navy, valAxisLabelColor: H.grey,
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: H.navy,
  valGridLine: { color: "DEE5EF", size: 1 }, catGridLine: { style: "none" },
  showValue: true, dataLabelPosition: "outEnd", barGapWidthPct: 55,
};

// ==================================================================== SLIDES
pres.addSection({ title: "Opening" });

// -- 1 -- title ------------------------------------------------------------
{
  const s = newSlide("TITLE", "Opening");
  NG();
  s.addText("ScanShield", { placeholder: "title" });
  s.addText("Catching the people who try every door on the network", { placeholder: "body" });
  NG();
  s.addText("Riya Sanjiv Pradhan   ·   Ojas Prashant Suratkar", { x: 0.72, y: 2.42,
    w: 8.6, h: 0.3, margin: 0, fontSize: 14, bold: true, color: "8FA3C0", isTextBox: true,
    objectName: A("team") });
  s.addText("IS 665 Cybersecurity Analytics   ·   Deliverable 4", { x: 0.72, y: 2.74,
    w: 8.6, h: 0.3, margin: 0, fontSize: 12.5, color: "61708A", isTextBox: true,
    objectName: A("course") });
  NG();
  s.addImage({ path: ART("07_hero.png"), x: 0, y: 3.28, w: 10, h: 2.345,
    objectName: A("hero") });
  s.addNotes("[Riya, ~30s] Hello - we are NetSentries. Our project is ScanShield. "
    + "In one line: it spots the moment somebody starts trying every door on a network, "
    + "which is the step right before an attack. "
    + "Riya takes slides 1 to 7, Ojas takes 8 to 12, and we close together on 13 to 15.");
}

pres.addSection({ title: "The problem" });

// -- 2 -- problem + why it is hard ----------------------------------------
{
  const s = newSlide("CONTENT", "The problem");
  NG();
  s.addText("Before a break-in, somebody tries every door", { placeholder: "title" });
  kicker(s, "That is a port scan: thousands of quick knocks, looking for the one door left open.");
  NG();
  s.addImage({ path: ART("01_problem.gif"), x: 0.42, y: 1.36, w: 5.5, h: 2.58,
    objectName: A("gifproblem") });
  tile(s, { x: 6.1, y: 1.3, w: 3.4, h: 1.2, glyph: "1", color: H.red,
    head: "It blends in",
    body: "One scan is a handful of bytes - the same as any failed connection." });
  tile(s, { x: 6.1, y: 2.6, w: 3.4, h: 1.2, glyph: "2", color: H.amber,
    head: "There is a lot of it",
    body: "One week of this network is 2.4 million connections." });
  tile(s, { x: 6.1, y: 3.9, w: 3.4, h: 1.2, glyph: "3", color: H.blue,
    head: "Noise gets switched off",
    body: "A detector that cries wolf is one nobody reads." });
  bar(s, { y: 4.12, x: 0.42, w: 5.5, h: 0.54, color: H.grey, size: 12,
    text: "So the job is: catch nearly all of them, and stay quiet the rest of the time." });
  s.addNotes("[Riya, ~70s] A port is a door into a machine. An attacker who wants in does "
    + "not guess - they knock on every port and write down which ones answer. Catch that "
    + "step and you are ahead of the attack rather than cleaning up after it; in this "
    + "dataset the reconnaissance comes before the damage. "
    + "Three things make it hard. A scan is tiny, so it looks like an ordinary failed "
    + "connection. There is an enormous amount of traffic to sift. And false alarms are "
    + "expensive - an analyst who gets flooded stops reading the queue.");
}

pres.addSection({ title: "What we built" });

// -- 3 -- pipeline ---------------------------------------------------------
{
  const s = newSlide("CONTENT", "What we built");
  NG();
  s.addText("What we built", { placeholder: "title" });
  kicker(s, "Five steps, all automated, and the whole thing re-runs from one command.");
  const steps = [
    ["1", "Collect", "Network conversations, one line each", H.blue],
    ["2", "Clean", "Drop duplicates and broken rows", H.purple],
    ["3", "Describe", "108 behaviour clues per connection", H.amber],
    ["4", "Decide", "Two models vote on every connection", H.red],
    ["5", "Act", "A ranked queue for the analyst", H.green],
  ];
  steps.forEach(([n, head, body, col], i) => {
    const x = 0.52 + i * 1.88;
    NG();
    s.addShape(pres.ShapeType.roundRect, { x, y: 1.5, w: 1.74, h: 2.1, rectRadius: 0.07,
      fill: { color: H.ice }, line: { color: col, width: 2 }, objectName: A("step") });
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.62, y: 1.66, w: 0.5, h: 0.5,
      fill: { color: col }, line: { color: col, width: 0 }, objectName: A("stepnum") });
    s.addText(n, { x: x + 0.62, y: 1.71, w: 0.5, h: 0.4, margin: 0, fontSize: 16, bold: true,
      color: H.white, align: "center", isTextBox: true, objectName: A("stepn") });
    s.addText(head, { x: x + 0.08, y: 2.26, w: 1.58, h: 0.32, margin: 0, fontSize: 14.5,
      bold: true, color: H.ink, align: "center", isTextBox: true, objectName: A("stephead") });
    s.addText(body, { x: x + 0.12, y: 2.62, w: 1.5, h: 0.9, margin: 0, fontSize: 11.5,
      color: H.slate, align: "center", isTextBox: true, objectName: A("stepbody") });
    if (i < 4) {
      s.addShape(pres.ShapeType.rightArrow, { x: x + 1.76, y: 2.44, w: 0.12, h: 0.22,
        fill: { color: H.edge }, line: { color: H.edge, width: 0 }, objectName: A("steparrow") });
    }
  });
  bar(s, { y: 3.78, color: H.blue,
    text: "Twenty-one numbered scripts and a test suite, so anyone can re-run it and get the same answer." });
  bar(s, { y: 4.38, color: H.green,
    text: "Scoring 2.4 million connections takes under a minute on a laptop; a full retrain, about an hour." });
  s.addNotes("[Riya, ~60s] This is the whole system. Raw flow records come in, we clean "
    + "them, we turn each connection into 108 behaviour clues, two models score it, and out "
    + "comes a ranked queue. Nothing here was run by hand: it is twenty-one numbered scripts "
    + "plus tests, so every number in this deck is reproducible. "
    + "Scoring is fast - under a minute for 2.4 million flows on a laptop, no GPU. The "
    + "expensive part is tuning, about an hour, and that only happens when we retrain.");
}

// -- 4 -- data -------------------------------------------------------------
{
  const s = newSlide("CONTENT", "What we built");
  NG();
  s.addText("The data", { placeholder: "title" });
  kicker(s, "CICIDS2017: seven days of a lab network built to behave like a working office.");
  NG();
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: 1.42, w: 6.4, h: 0.62, rectRadius: 0.07,
    fill: { color: H.navy }, line: { color: H.navy, width: 0 }, objectName: A("funnel1") });
  s.addText("286,467 connections recorded", { x: 0.7, y: 1.42, w: 6.0, h: 0.62, margin: 0,
    fontSize: 15, bold: true, color: H.white, valign: "middle", isTextBox: true,
    objectName: A("funnel1t") });
  NG();
  s.addShape(pres.ShapeType.roundRect, { x: 0.5, y: 2.2, w: 4.8, h: 0.62, rectRadius: 0.07,
    fill: { color: H.blue }, line: { color: H.blue, width: 0 }, objectName: A("funnel2") });
  s.addText("213,602 left after cleaning", { x: 0.7, y: 2.2, w: 4.4, h: 0.62, margin: 0,
    fontSize: 15, bold: true, color: H.white, valign: "middle", isTextBox: true,
    objectName: A("funnel2t") });
  s.addText("72,865 exact repeats and broken rows removed first, so nothing is counted twice",
    { x: 5.45, y: 2.2, w: 4.05, h: 0.62, margin: 0, fontSize: 11.5, color: H.slate,
      valign: "middle", isTextBox: true, objectName: A("funnelnote") });
  NG();
  const seg = [["Learn from it", "70%  ·  149,521", H.green],
               ["Tune on it", "15%  ·  32,040", H.amber],
               ["Final exam", "15%  ·  32,041", H.red]];
  seg.forEach(([lab, sub, col], i) => {
    const x = 0.5 + i * 1.62;
    s.addShape(pres.ShapeType.roundRect, { x, y: 2.98, w: 1.54, h: 0.66, rectRadius: 0.07,
      fill: { color: col }, line: { color: col, width: 0 }, objectName: A("split") });
    s.addText(lab, { x: x + 0.04, y: 3.04, w: 1.46, h: 0.26, margin: 0, fontSize: 11.5,
      bold: true, color: H.white, align: "center", isTextBox: true, objectName: A("splitt") });
    s.addText(sub, { x: x + 0.04, y: 3.3, w: 1.46, h: 0.26, margin: 0, fontSize: 11,
      color: "F0F4FA", align: "center", isTextBox: true, objectName: A("splits") });
  });
  bar(s, { y: 3.78, color: H.red,
    text: "The final exam was sealed until the very end, and opened exactly once." });
  bar(s, { y: 4.38, color: H.amber,
    text: "Repeats were removed before the split, so no connection appears on both sides." });
  s.addNotes("[Riya, ~55s] The data is CICIDS2017 - a public capture from a lab network "
    + "built to look like an office, with labelled attacks in it. It is not real user "
    + "traffic, and that matters when we talk about limits later. "
    + "A quarter of the rows are exact duplicates, because a scanner sends near-identical "
    + "probes. We removed them before splitting, so the same connection can never sit on "
    + "both sides. The final 15% was opened once, at the end, after every decision was locked.");
}

// -- 5 -- what it keys on --------------------------------------------------
{
  const s = newSlide("CONTENT", "What we built");
  NG();
  s.addText("A scan behaves nothing like a real visit", { placeholder: "title" });
  kicker(s, "The model reads behaviour only - no names, no addresses, no message contents.");
  NG();
  s.addImage({ path: ART("02_contrast.gif"), x: 0.5, y: 1.36, w: 6.3, h: 2.95,
    objectName: A("gifcontrast") });
  mini(s, { x: 7.0, y: 1.3, w: 2.5, h: 1.42, color: H.blue, head: "A real visit",
    body: "231 bytes, packets both ways, a conversation that lasts." });
  mini(s, { x: 7.0, y: 2.86, w: 2.5, h: 1.42, color: H.red, head: "A scan",
    body: "8 bytes, 2 packets - one each way - and it is over." });
  bar(s, { y: 4.42, color: H.amber, size: 12,
    text: "Those are clues the attacker controls - which is why we later add a model that reads only the reply." });
  s.addNotes("[Riya, ~60s] This is the intuition behind the model. A genuine visit is a "
    + "conversation: a few hundred bytes, packets both ways, lasting a while. A scan is a "
    + "single poke - about 8 bytes, two packets, one each way, over immediately. Those are "
    + "the median values from our data, and the model never sees an address or any payload. "
    + "Hold onto one thing: size, timing and emptiness are all chosen by the attacker. That "
    + "becomes the most important finding in the project, on slide 9.");
}

pres.addSection({ title: "How it performs" });

// -- 6 -- results ----------------------------------------------------------
{
  const s = newSlide("CONTENT", "How it performs");
  NG();
  s.addText("How well does it work?", { placeholder: "title" });
  kicker(s, "Scored once on 32,041 unseen connections - and all four families land within eight flows.");
  NG();
  s.addText("Mistakes on the locked test set  ·  lower is better", { x: 0.42, y: 1.3,
    w: 5.6, h: 0.28, margin: 0, fontSize: 12, bold: true, color: H.navy, isTextBox: true,
    objectName: A("chartlab") });
  s.addChart(pres.charts.BAR, [
    { name: "Scans missed", labels: ["Baseline (LR)", "Random forest", "Grad. boosting", "XGBoost", "ScanShield"], values: [14, 19, 22, 14, 4] },
    { name: "False alarms", labels: ["Baseline (LR)", "Random forest", "Grad. boosting", "XGBoost", "ScanShield"], values: [1, 0, 0, 0, 27] },
  ], Object.assign({}, chartBase, {
    x: 0.3, y: 1.6, w: 5.8, h: 2.9, barDir: "col",
    chartColors: [H.navy, H.amber], showLegend: true, legendPos: "b",
    legendFontSize: 11, legendColor: H.navy, barGapWidthPct: 45,
  }));
  stat(s, { x: 6.2, y: 1.3, w: 3.3, h: 1.04, value: "13,600", color: H.green, vsize: 26,
    label: "of 13,604 scans caught" });
  stat(s, { x: 6.2, y: 2.44, w: 3.3, h: 1.04, value: "27", color: H.amber, vsize: 26,
    label: "false alarms, of 18,437 normal flows" });
  stat(s, { x: 6.2, y: 3.58, w: 3.3, h: 1.04, value: "0.9989", color: H.blue, vsize: 26,
    label: "F1 at the point we recommend" });
  bar(s, { y: 4.72, x: 0.42, w: 9.08, h: 0.44, color: H.grey, size: 11.5,
    text: "Every family lands within eight flows: this capture is easy. Everything after it is where the work is." });
  s.addNotes("[Riya, ~90s] Five approaches, including a plain logistic-regression baseline, "
    + "all on the same 108 features, picked on validation and scored once on the test split. "
    + "The dark bars are scans missed, the amber bars are false alarms - and they pull "
    + "against each other. XGBoost alone misses 14 and raises none. ScanShield, which is "
    + "XGBoost plus a second model voting together, misses 4 and pays 27 false alarms out of "
    + "18,437 normal flows. We chose that trade because of slide 9. "
    + "Be honest about one thing: the four families differ by eight flows out of 32,041, and "
    + "a statistical test says none is better than another. Port scans in this capture are "
    + "easy to separate. The interesting evidence is everything that comes next.");
}

// -- 7 -- when it is wrong -------------------------------------------------
{
  const s = newSlide("CONTENT", "How it performs");
  NG();
  s.addText("When it gets it wrong", { placeholder: "title" });
  kicker(s, "Both kinds of mistake, and what they actually look like.");
  NG();
  s.addImage({ path: ART("05_haystack.gif"), x: 0.42, y: 1.36, w: 5.3, h: 2.48,
    objectName: A("gifhay") });
  tile(s, { x: 5.95, y: 1.3, w: 3.55, h: 1.62, glyph: "FP", color: H.amber,
    head: "The 27 false alarms",
    body: "Normal connections that behaved like a probe - 0.15% of them. The single model raised none; the harder-to-fool member is what costs them." });
  tile(s, { x: 5.95, y: 3.05, w: 3.55, h: 1.62, glyph: "FN", color: H.red,
    head: "The 4 missed scans",
    body: "Probes that drew a reply, so they found an open service. Of the single model's 14 misses, 11 got a reply - we are weakest where it costs most." });
  bar(s, { y: 4.0, x: 0.42, w: 5.3, h: 0.54, color: H.blue, size: 12,
    text: "A false alarm here means a connection is questioned - never blocked." });
  s.addNotes("[Riya, ~70s] Worth being specific about both kinds of error. "
    + "A false alarm is a real connection that behaved like a probe - short, one-sided, no "
    + "reply. There are 27 of them, 0.15% of normal traffic, and they come from the second, "
    + "harder-to-fool model; the single model raised none. Nothing is blocked on an alert, "
    + "so the cost is a few seconds of an analyst's attention. "
    + "The misses are more interesting. Of the single model's 14, eleven drew a reply and "
    + "seven carried payload - meaning they hit an open service. So we are least reliable on "
    + "exactly the probes an attacker would act on, and that is why the ensemble, which cuts "
    + "them to four, is what we recommend.");
}

// -- 8 -- generalization ---------------------------------------------------
{
  const s = newSlide("CONTENT", "How it performs");
  NG();
  s.addText("Days it had never seen", { placeholder: "title" });
  kicker(s, "Six more days of this network: 2.4 million connections, 13 unseen attack types.");
  NG();
  s.addText("False alarms per day, as a share of normal traffic", { x: 0.42, y: 1.34, w: 6.3,
    h: 0.28, margin: 0, fontSize: 12, bold: true, color: H.navy, isTextBox: true,
    objectName: A("chartlab") });
  s.addText("top of the chart = our 5% ceiling", { x: 0.42, y: 1.34, w: 6.3, h: 0.28,
    margin: 0, fontSize: 11, italic: true, color: H.red, align: "right", isTextBox: true,
    objectName: A("ceiling") });
  s.addChart(pres.charts.BAR, [{
    name: "False alarms",
    labels: ["Mon", "Tue", "Wed", "Thu AM", "Thu PM", "Fri AM", "Fri PM"],
    values: [0.115, 0.0, 0.126, 0.127, 4.41, 0.105, 0.082],
  }], Object.assign({}, chartBase, {
    x: 0.3, y: 1.64, w: 6.4, h: 2.9, barDir: "col",
    chartColors: [H.blue], valAxisMaxVal: 5.0, valAxisMinVal: 0,
    valAxisLabelFormatCode: '0"%"', dataLabelFormatCode: '0.00"%"',
    dataLabelFontSize: 10.5, barGapWidthPct: 45,
  }));
  stat(s, { x: 7.0, y: 1.42, w: 2.5, h: 1.42, value: "7 of 7", color: H.green, vsize: 24,
    label: "days inside the 5% ceiling we promised in the proposal" });
  stat(s, { x: 7.0, y: 3.0, w: 2.5, h: 1.42, value: "0.051%", color: H.blue, vsize: 24,
    label: "alert rate for the single model over the same 2.02M benign flows" });
  bar(s, { y: 4.62, x: 0.42, w: 9.08, h: 0.46, color: H.amber, size: 11.5,
    text: "Thursday afternoon reached 4.4% - inside the limit, and the day the monitoring plan tells us to watch." });
  s.addNotes("[Ojas, ~85s] A model that only works on its own training day is useless, so "
    + "we replayed every other capture day unchanged, at the frozen threshold: 2,356,057 "
    + "flows, of which 2,021,250 are benign, plus 13 attack types it had never seen. "
    + "The bars are the recommended ensemble's false-alarm rate per day. Six days sit at or "
    + "below 0.13% - near silence. One Thursday afternoon, with an unusual traffic mix, "
    + "reaches 4.4%: inside the 5% ceiling we committed to, but thin margin, which is "
    + "exactly why it is written into the monitoring plan. "
    + "For comparison, the single model over the same days alerts on 0.051% of benign flows. "
    + "Quieter - but as the next slide shows, it is the one an attacker can walk past.");
}

// -- 9 -- adversarial ------------------------------------------------------
{
  const s = newSlide("CONTENT", "How it performs");
  NG();
  s.addText("We tried to sneak past it, on purpose", { placeholder: "title" });
  kicker(s, "Five evasion techniques, eight variants: slow it down, pad the packets, fake a handshake.");
  NG();
  s.addImage({ path: ART("04_disguise.gif"), x: 0.5, y: 1.4, w: 6.4, h: 3.0,
    objectName: A("gifdisguise") });
  mini(s, { x: 7.1, y: 1.3, w: 2.4, h: 1.7, color: H.amber, head: "What we found",
    body: "Mean recall fell to 0.26, the combined attack to 0.00 - all clues the attacker picks." });
  mini(s, { x: 7.1, y: 3.1, w: 2.4, h: 1.7, color: H.green, head: "What we did",
    body: "Trained on the tricks, plus a model reading only the target's reply, which cannot be faked." });
  bar(s, { y: 4.56, x: 0.5, w: 6.4, h: 0.46, color: H.green, size: 12,
    text: "Worst case across every attack we could build: 0.00 before, 98.7% caught after." });
  s.addNotes("[Ojas, ~95s] We did not want to learn this from an attacker, so we attacked "
    + "ourselves: five evasion techniques, eight variants - probes spread out in time, padded "
    + "with junk bytes, dressed up as a completed handshake. "
    + "The result was the most important finding in the project. Mean recall fell to 0.26, "
    + "and 24 bytes of padding per probe took detection from 0.999 to effectively zero. The "
    + "model had learned that a scan is small, empty and unanswered - and all three of those "
    + "are the attacker's choice. "
    + "So we split the 108 features by who controls them and trained a second model only on "
    + "how the target replies, which the attacker cannot fake, and ran both together. Worst "
    + "case across every attack we could construct goes from zero to 98.7%. That is what the "
    + "27 false alarms on slide 6 buy.");
}

pres.addSection({ title: "Using it" });

// -- 10 -- responsible AI --------------------------------------------------
{
  const s = newSlide("CONTENT", "Using it");
  NG();
  s.addText("Fair, private, and under human control", { placeholder: "title" });
  kicker(s, "Responsible use was part of the design, not something bolted on at the end.");
  tile(s, { x: 0.5, y: 1.34, w: 2.96, h: 1.62, glyph: "P", color: H.blue, head: "Private",
    body: "No names, no IP addresses, no message contents - only the shape of the traffic." });
  tile(s, { x: 3.54, y: 1.34, w: 2.96, h: 1.62, glyph: "F", color: H.purple, head: "Checked for bias",
    body: "No service group gets extra false alarms. The weak spot is file-sharing ports: 93.9% caught." });
  tile(s, { x: 6.58, y: 1.34, w: 2.92, h: 1.62, glyph: "H", color: H.green, head: "Human decides",
    body: "ScanShield flags and explains. A person acts. Nothing is blocked automatically." });
  bar(s, { y: 3.14, color: H.amber,
    text: "Your own IT team scans too, so approved scanners can be put on an allow-list." });
  bar(s, { y: 3.74, color: H.blue,
    text: "Every alert carries the three clues behind it, so the analyst can argue with it." });
  bar(s, { y: 4.34, color: H.red,
    text: "We say plainly what it is not: evidence of an attacker, only a reason to look." });
  s.addNotes("[Ojas, ~65s] Three commitments. Privacy: the model only ever sees traffic "
    + "shape, so there is nothing in it that identifies a person. "
    + "Bias: the data has no demographics, so we tested the dimensions that do exist - "
    + "service group, flow size, capture period, day. No service group picks up extra false "
    + "alarms, but recall is uneven: 93.9% on file-sharing ports, six scans missed out of "
    + "ninety-nine, against 100% elsewhere. Those are services an attacker wants open, so we "
    + "report it as a weak spot rather than round it away. "
    + "And a human is always in the loop: this raises explained alerts, it never blocks.");
}

// -- 11 -- response + monitoring -------------------------------------------
{
  const s = newSlide("CONTENT", "Using it");
  NG();
  s.addText("From an alert to an action", { placeholder: "title" });
  kicker(s, "An alert is only worth raising if somebody can act on it - and if we keep checking it.");
  NG();
  s.addImage({ path: ART("06_response.png"), x: 0.42, y: 1.38, w: 5.4, h: 2.53,
    objectName: A("response") });
  tile(s, { x: 6.0, y: 1.3, w: 3.5, h: 1.44, glyph: "M", color: H.blue, head: "Watched daily",
    body: "Alert volume, false-alarm rate and feature drift - each with a number written down." });
  tile(s, { x: 6.0, y: 2.88, w: 3.5, h: 1.72, glyph: "T", color: H.red, head: "The triggers",
    body: "Over 33,390 alerts a day, over 5% false alarms, or a feature drifting two days running - a person looks, nothing retrains itself." });
  bar(s, { y: 4.08, x: 0.42, w: 5.4, h: 0.54, color: H.green, size: 12,
    text: "Noisy source? Rate-limit it at the perimeter. A person decides anything stronger." });
  s.addNotes("[Ojas, ~70s] What happens next, because a detector nobody acts on is just a "
    + "logfile. The alert lands in a queue ranked worst first, grouped by source. An analyst "
    + "opens it and sees the clues that triggered it. Then one of two things: an outside "
    + "scanner gets rate-limited at the perimeter and escalated, or it turns out to be our "
    + "own IT running an audit and goes on the allow-list, which suppresses but never deletes. "
    + "And we keep checking it: alert volume, false-alarm rate and feature drift are all "
    + "monitored with written trigger numbers - 33,390 alerts a day, 5% false alarms, PSI "
    + "over a quarter for two days. Every trigger calls a human; none of them retrains "
    + "the model on its own.");
}

// -- 12 -- demo ------------------------------------------------------------
{
  const s = newSlide("CONTENT", "Using it");
  NG();
  s.addText("The demo", { placeholder: "title" });
  kicker(s, "A short walk through the dashboard an analyst would actually sit in front of.");
  NG();
  s.addImage({ path: ART("demo_alert_queue.jpg"), x: 0.42, y: 1.44, w: 4.5, h: 2.56,
    objectName: A("demoqueue") });
  s.addText("The alert queue - ranked, worst first", { x: 0.42, y: 4.04, w: 4.5, h: 0.26,
    margin: 0, fontSize: 11.5, bold: true, color: H.navy, align: "center", isTextBox: true,
    objectName: A("capq") });
  NG();
  s.addImage({ path: ART("demo_alert_ports.jpg"), x: 5.08, y: 1.44, w: 4.5, h: 2.56,
    objectName: A("demoports") });
  s.addText("Where the alerts are aimed", { x: 5.08, y: 4.04, w: 4.5, h: 0.26, margin: 0,
    fontSize: 11.5, bold: true, color: H.navy, align: "center", isTextBox: true,
    objectName: A("capp") });
  bar(s, { y: 4.38, x: 0.42, w: 9.16, h: 0.42, color: H.blue, size: 11.5,
    text: "Live: pick a day, watch the queue fill worst-first, open one alert and read why it fired." });
  bar(s, { y: 4.86, x: 0.42, w: 9.16, h: 0.42, color: H.red, size: 11.5,
    text: "Backup if the app stalls: these two screenshots, both captured from the running dashboard." });
  s.addNotes("[Ojas, ~90s plus the live demo] I will load a day of traffic, let ScanShield "
    + "score it live, and show the queue filling with the riskiest connections at the top. "
    + "Then I will open one alert so you can see the clues behind it, and the chart of which "
    + "ports the alerts are aimed at. "
    + "If the live app misbehaves, these two screenshots are from the real dashboard and I "
    + "will talk through them instead - same flow, same numbers.");
}

pres.addSection({ title: "Wrap-up" });

// -- 13 -- promises --------------------------------------------------------
{
  const s = newSlide("CONTENT", "Wrap-up");
  NG();
  s.addText("Did we do what we promised?", { placeholder: "title" });
  kicker(s, "Thirteen commitments from the proposal and Deliverable 3 - 12 delivered, 10 of them in full.");
  stat(s, { x: 0.5, y: 1.3, w: 2.96, h: 1.0, value: "12", color: H.green, vsize: 26,
    label: "of 13 delivered" });
  stat(s, { x: 3.54, y: 1.3, w: 2.96, h: 1.0, value: "10", color: H.blue, vsize: 26,
    label: "of those, in full" });
  stat(s, { x: 6.58, y: 1.3, w: 2.92, h: 1.0, value: "1", color: H.red, vsize: 26,
    label: "could not be done" });
  const chips = [
    ["Catch 90%+ of scans", H.green], ["Under 5% false alarms", H.green],
    ["Beat a simple baseline", H.green], ["Rank alerts by risk", H.green],
    ["A working dashboard", H.green], ["Keep every column", H.green],
    ["Honest score calibration", H.green], ["Pick the final model", H.green],
    ["Close the evasion gap", H.green], ["Tests and pinned versions", H.green],
    ["Allow-list for IT scans", H.amber], ["Slow-scan clues", H.amber],
    ["Data with addresses in it", H.red],
  ];
  chips.forEach(([txt, col], i) => {
    const r = Math.floor(i / 5), c = i % 5;
    if (c === 0) NG();                       // one build step per row
    const x = 0.5 + c * 1.84, y = 2.52 + r * 0.62;
    s.addShape(pres.ShapeType.roundRect, { x, y, w: 1.76, h: 0.52, rectRadius: 0.06,
      fill: { color: H.ice }, line: { color: col, width: 1.5 }, objectName: A("chip") });
    s.addShape(pres.ShapeType.ellipse, { x: x + 0.12, y: y + 0.17, w: 0.18, h: 0.18,
      fill: { color: col }, line: { color: col, width: 0 }, objectName: A("chipdot") });
    s.addText(txt, { x: x + 0.36, y, w: 1.32, h: 0.52, margin: 0, fontSize: 11,
      color: H.slate, valign: "middle", isTextBox: true, objectName: A("chiptext") });
  });
  bar(s, { y: 4.46, color: H.red, size: 11.5,
    text: "The one we could not do: the version of this dataset that keeps IP addresses is no longer published." });
  s.addNotes("[Riya, ~60s] We wrote down thirteen commitments and graded ourselves against "
    + "them in the report. Twelve are delivered, ten of those in full. "
    + "Two are partly done: the allow-list is designed and documented but could not be "
    + "tested, and our slow-scan clues only reach back one day. One we could not do at all - "
    + "the release of this dataset that keeps IP addresses is behind a consent form whose "
    + "mirror fails certificate checks, so we cannot group probes by source.");
}

// -- 14 -- limits ----------------------------------------------------------
{
  const s = newSlide("CONTENT", "Wrap-up");
  NG();
  s.addText("What it does not do yet", { placeholder: "title" });
  kicker(s, "Three honest limits - and what we would do about each one.");
  tile(s, { x: 0.5, y: 1.3, w: 2.96, h: 2.12, glyph: "1", color: H.amber,
    head: "Very slow scans",
    body: "One probe every 91 seconds stays under a one-day window.\n\nNext: cost out a seven-day window." });
  tile(s, { x: 3.54, y: 1.3, w: 2.96, h: 2.12, glyph: "2", color: H.blue,
    head: "One week, one lab",
    body: "All seven days come from the same lab capture, in one week of 2017.\n\nNext: validate on a modern capture." });
  tile(s, { x: 6.58, y: 1.3, w: 2.92, h: 2.12, glyph: "3", color: H.purple,
    head: "No addresses",
    body: "Without a source address we cannot join up probes from one attacker.\n\nNext: run it where the source is kept." });
  bar(s, { y: 3.6, color: H.green,
    text: "Recommendation: deploy it as a ranked queue for analysts, reviewed monthly against the triggers." });
  bar(s, { y: 4.2, color: H.grey,
    text: "And it answers one question only - is this a port scan? A reason to look, not proof of an attack." });
  s.addNotes("[Riya, ~65s] Being straight about the edges. A patient attacker - one probe "
    + "every 91 seconds - stays under a one-day window; widening it is the next move, and we "
    + "costed that out. All our data is one week from one 2017 lab capture, so the honest "
    + "claim is that it works there. And with no source addresses we cannot say these fifty "
    + "probes are all the same person - which also blocked testing two of our own controls. "
    + "The recommendation is deliberately modest: deploy it as a ranked, explained queue for "
    + "analysts, with human review at every tier and a monthly check against written triggers.");
}

// -- 15 -- close -----------------------------------------------------------
{
  const s = newSlide("CLOSE", "Wrap-up");
  NG();
  s.addText("ScanShield catches the knock on every door - before the break-in.",
    { placeholder: "title" });
  const outs = [
    ["It works", "13,600 of 13,604 scans caught, 27 false alarms, scored once.", H.green],
    ["It holds up", "0.63% false alarms across 2.02 million unseen flows, inside the ceiling every day.", H.blue],
    ["It survives a fight", "Worst case 0.00 before, 98.7% after - every attack we could build.", H.amber],
  ];
  outs.forEach(([head, body, col], i) => {
    NG();
    const x = 0.75 + i * 2.9;
    s.addShape(pres.ShapeType.roundRect, { x, y: 2.42, w: 2.72, h: 1.5, rectRadius: 0.07,
      fill: { color: H.navy }, line: { color: col, width: 2 }, objectName: A("outcard") });
    s.addText(head, { x: x + 0.18, y: 2.58, w: 2.36, h: 0.32, margin: 0, fontSize: 14.5,
      bold: true, color: col, isTextBox: true, objectName: A("outhead") });
    s.addText(body, { x: x + 0.18, y: 2.94, w: 2.36, h: 0.9, margin: 0, fontSize: 11.5,
      color: "C3D0E2", isTextBox: true, objectName: A("outbody") });
  });
  NG();
  s.addText("Thank you - questions?", { x: 0.75, y: 4.12, w: 5.0, h: 0.42, margin: 0,
    fontSize: 20, bold: true, color: H.white, isTextBox: true, objectName: A("thanks") });
  s.addText("Riya Sanjiv Pradhan  ·  Ojas Prashant Suratkar", { x: 0.75, y: 4.58, w: 5.0,
    h: 0.3, margin: 0, fontSize: 12.5, color: "8FA3C0", isTextBox: true, objectName: A("names") });
  s.addText("Code, report and every figure:\ngithub.com/riyap3111/ScanShield", { x: 6.0, y: 4.12,
    w: 3.25, h: 0.74, margin: 0, fontSize: 12, color: "8FA3C0", align: "right", isTextBox: true,
    objectName: A("repo") });
  s.addNotes("[Both, ~30s] To close: ScanShield catches reconnaissance, the step before the "
    + "break-in. It catches essentially every scan on held-out data, it stays inside our "
    + "noise ceiling on two million connections it had never seen, and it keeps working when "
    + "somebody actively tries to slip past it - which is the part we are proudest of, "
    + "because the first version did not. Everything is in the repository. Questions?");
}

// ---------------------------------------------------------------- write
const OUT = process.argv[2] || path.join(REPO, "reports/presentations/NetSentries_ScanShield_Presentation.pptx");
pres.writeFile({ fileName: OUT })
  .then(() => applyTheme(OUT, THEME))
  .then(() => console.log("wrote " + OUT))
  .catch((e) => { console.error(e); process.exit(1); });
