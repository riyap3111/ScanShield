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

// -- 1 ---------------------------------------------------------------------
{
  const s = newSlide("TITLE", "Opening");
  NG();
  s.addText("ScanShield", { placeholder: "title" });
  s.addText("Catching the people who try every door on the network",
    { placeholder: "body" });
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
  s.addNotes("Hello - we are NetSentries. Our project is called ScanShield. "
    + "In one line: it spots the moment somebody starts trying every door on a network, "
    + "which is almost always the step right before a real attack.");
}

pres.addSection({ title: "The problem" });

// -- 2 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "The problem");
  NG();
  s.addText("Before a break-in, somebody tries every door", { placeholder: "title" });
  kicker(s, "That is a port scan. Thousands of quick knocks, looking for the one door left open.");
  NG();
  s.addImage({ path: ART("01_problem.gif"), x: 1.0, y: 1.3, w: 8.0, h: 3.75,
    objectName: A("gifproblem") });
  s.addNotes("A port is a door into a machine. An attacker who wants in does not guess - "
    + "they knock on every port on every machine and write down which ones answer. "
    + "Catch that step and you are ahead of the attack instead of cleaning up after it. "
    + "In the public data we use, this reconnaissance comes before the breach every time.");
}

// -- 3 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "The problem");
  NG();
  s.addText("Why it is hard to catch", { placeholder: "title" });
  kicker(s, "Each knock looks like an ordinary connection that simply did not go through.");
  NG();
  s.addImage({ path: ART("05_haystack.gif"), x: 0.5, y: 1.42, w: 5.3, h: 2.48,
    objectName: A("gifhay") });
  tile(s, { x: 6.0, y: 1.3, w: 3.5, h: 1.2, glyph: "1", color: H.red,
    head: "It blends in",
    body: "One scan is a handful of bytes - the same as any failed connection." });
  tile(s, { x: 6.0, y: 2.6, w: 3.5, h: 1.2, glyph: "2", color: H.amber,
    head: "There is a lot of it",
    body: "One week of this network is 2.4 million connections." });
  tile(s, { x: 6.0, y: 3.9, w: 3.5, h: 1.2, glyph: "3", color: H.blue,
    head: "Noise gets switched off",
    body: "A detector that cries wolf is one nobody listens to." });
  bar(s, { y: 4.14, x: 0.5, w: 5.3, h: 0.54, color: H.grey, size: 12,
    text: "So: catch nearly all of them, and stay quiet the rest of the time." });
  s.addNotes("Three things make this hard. A scan is tiny, so it looks like normal failure "
    + "traffic. There is an enormous amount of traffic to look through. And the cost of a "
    + "false alarm is high - an analyst who gets flooded stops reading the queue. "
    + "That tension - catch almost everything, stay quiet - is the whole problem.");
}

pres.addSection({ title: "What we built" });

// -- 4 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "What we built");
  NG();
  s.addText("What we built", { placeholder: "title" });
  kicker(s, "Five steps, fully automated. One command rebuilds every number in this deck.");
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
  bar(s, { y: 3.78, color: H.green,
    text: "The whole thing runs on a laptop in 49 seconds - no GPU, no cloud bill." });
  bar(s, { y: 4.38, color: H.blue,
    text: "Every step is a numbered script, so anyone can re-run it and get the same answer." });
  s.addNotes("This is the whole system on one slide. Raw network records come in, we clean "
    + "them, we turn each connection into 108 behaviour clues, two models score it, and what "
    + "comes out is a ranked queue. Nothing here is a notebook we ran by hand - it is 22 "
    + "numbered scripts and a test suite, so the results are reproducible.");
}

// -- 5 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "What we built");
  NG();
  s.addText("The data", { placeholder: "title" });
  kicker(s, "Seven days of traffic from a real working network, recorded one connection at a time.");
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
  const seg = [["Learn from it", "70%  \u00b7  149,521", H.green],
               ["Tune on it", "15%  \u00b7  32,040", H.amber],
               ["Final exam", "15%  \u00b7  32,041", H.red]];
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
  s.addNotes("The data is CICIDS2017 - a week of traffic from a lab network built to look "
    + "like a real office, with labelled attacks in it. We removed exact duplicate rows and "
    + "broken records first, and crucially we did that before splitting, so the same "
    + "connection can never be in both the training set and the exam. "
    + "We looked at the final 15 percent once, at the end, after every decision was locked.");
}

// -- 6 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "What we built");
  NG();
  s.addText("A scan behaves nothing like a real visit", { placeholder: "title" });
  kicker(s, "The model learns behaviour - not who you are. No names, no addresses, no message contents.");
  NG();
  s.addImage({ path: ART("02_contrast.gif"), x: 0.5, y: 1.36, w: 6.3, h: 2.95,
    objectName: A("gifcontrast") });
  mini(s, { x: 7.0, y: 1.3, w: 2.5, h: 1.42, color: H.blue, head: "A real visit",
    body: "231 bytes, traffic both ways, a conversation that lasts." });
  mini(s, { x: 7.0, y: 2.86, w: 2.5, h: 1.42, color: H.red, head: "A scan",
    body: "8 bytes, 2 packets, one direction, gone in an instant." });
  bar(s, { y: 4.42, color: H.green, size: 12,
    text: "Those typical values are what the model keys on - and they are the same whoever is scanning." });
  s.addNotes("This is the intuition behind the whole model. A genuine visit is a conversation: "
    + "a few hundred bytes, packets going both ways, lasting a while. A scan is a single poke "
    + "that nobody answers - about 8 bytes and two packets, in one direction. "
    + "Those are the median values from our data. The model never sees an IP address or any "
    + "payload; it only sees the shape of the connection.");
}

pres.addSection({ title: "How it performs" });

// -- 7 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "How it performs");
  NG();
  s.addText("How well does it work?", { placeholder: "title" });
  kicker(s, "Scored once, on 32,041 connections the model had never seen before.");
  NG();
  s.addText("Scans missed, out of 13,604  ·  lower is better", { x: 0.5, y: 1.3, w: 5.6,
    h: 0.28, margin: 0, fontSize: 12, bold: true, color: H.navy, isTextBox: true,
    objectName: A("chartlab") });
  NG();
  s.addChart(pres.charts.BAR, [{
    name: "Scans missed",
    labels: ["Simple baseline", "Random forest", "Gradient boosting", "XGBoost", "ScanShield"],
    values: [14, 19, 22, 14, 4],
  }], Object.assign({}, chartBase, {
    x: 0.42, y: 1.6, w: 5.7, h: 3.0, barDir: "bar",
    chartColors: [H.grey], invertedColors: [H.grey],
    catAxisLabelFontSize: 11.5, valAxisHidden: true, valGridLine: { style: "none" },
    dataLabelPosition: "outEnd", barGapWidthPct: 40,
  }));
  stat(s, { x: 6.4, y: 1.3, w: 3.1, h: 1.16, value: "13,600", color: H.green,
    label: "of 13,604 scans caught" });
  stat(s, { x: 6.4, y: 2.6, w: 3.1, h: 1.16, value: "27", color: H.amber,
    label: "false alarms, out of 18,437 normal connections" });
  stat(s, { x: 6.4, y: 3.9, w: 3.1, h: 1.16, value: "0.9989", color: H.blue,
    label: "F1 score - the headline number" });
  s.addNotes("Here is the result. The bars are the five approaches we compared, and the bar "
    + "is how many scans each one let through. ScanShield - our final detector, which is two "
    + "models voting together - missed four out of 13,604. "
    + "On the other side of the ledger it raised 27 false alarms out of 18,437 normal "
    + "connections, which is about one in seven hundred. We scored this split exactly once.");
}

// -- 8 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "How it performs");
  NG();
  s.addText("Days it had never seen", { placeholder: "title" });
  kicker(s, "Six more days of this network: 2.4 million connections, 13 unseen attack types.");
  NG();
  s.addText("False alarms per day, as a share of normal traffic", { x: 0.5, y: 1.36, w: 6.2,
    h: 0.28, margin: 0, fontSize: 12, bold: true, color: H.navy, isTextBox: true,
    objectName: A("chartlab") });
  NG();
  s.addChart([
    { type: pres.charts.BAR,
      data: [{ name: "False alarms", labels: ["Mon", "Tue", "Wed", "Thu AM", "Thu PM", "Fri AM", "Fri PM"],
               values: [0.115, 0.0, 0.126, 0.127, 4.41, 0.105, 0.082] }],
      options: { chartColors: [H.blue], barGapWidthPct: 45, dataLabelFormatCode: '0.0"%"' } },
    { type: pres.charts.LINE,
      data: [{ name: "Our 5% ceiling", labels: ["Mon", "Tue", "Wed", "Thu AM", "Thu PM", "Fri AM", "Fri PM"],
               values: [5, 5, 5, 5, 5, 5, 5] }],
      options: { chartColors: [H.red], lineSize: 2, lineDash: "dash", showValue: false,
                 lineDataSymbol: "none" } },
  ], Object.assign({}, chartBase, {
    x: 0.42, y: 1.66, w: 6.3, h: 2.9, valAxisMaxVal: 5.6, valAxisMinVal: 0,
    valAxisLabelFormatCode: '0"%"', dataLabelPosition: "outEnd",
  }));
  stat(s, { x: 7.0, y: 1.5, w: 2.5, h: 1.36, value: "7 of 7", color: H.green, vsize: 26,
    label: "days stayed under the 5% noise limit we promised" });
  stat(s, { x: 7.0, y: 3.06, w: 2.5, h: 1.36, value: "6 days", color: H.blue, vsize: 26,
    label: "sat below 0.13% - that is near silence" });
  bar(s, { y: 4.66, x: 0.42, w: 6.3, h: 0.44, color: H.amber, size: 11.5,
    text: "One busy Thursday afternoon rose to 4.4% - still inside the limit, and it is the day we watch." });
  s.addNotes("A model that only works on the day it was trained is useless. So we replayed "
    + "six other days from the same network - two and a half million connections, with twelve "
    + "attack types it had never been shown. Six of the seven days are almost silent. "
    + "One Thursday afternoon, an unusual traffic mix, rose to 4.4 percent - under the five "
    + "percent ceiling we committed to in the proposal, and that day is exactly what our "
    + "monitoring plan tells the team to watch.");
}

// -- 9 ---------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "How it performs");
  NG();
  s.addText("We tried to sneak past it, on purpose", { placeholder: "title" });
  kicker(s, "Nine evasion tricks: slow the scan down, pad the packets, fake a handshake.");
  NG();
  s.addImage({ path: ART("04_disguise.gif"), x: 0.5, y: 1.4, w: 6.4, h: 3.0,
    objectName: A("gifdisguise") });
  mini(s, { x: 7.1, y: 1.3, w: 2.4, h: 1.6, color: H.amber, head: "What we found",
    body: "A patient, padded scan could slip past the first version." });
  mini(s, { x: 7.1, y: 3.0, w: 2.4, h: 1.6, color: H.green, head: "What we did",
    body: "Trained on those tricks, plus a model using only clues nobody can fake." });
  bar(s, { y: 4.56, x: 0.5, w: 6.4, h: 0.46, color: H.green, size: 12,
    text: "Worst case across all nine tricks now: 98.7% of scans still caught." });
  s.addNotes("We did not want to find this out from an attacker, so we attacked it ourselves. "
    + "We built nine evasive scans - spread out over time, padded with junk bytes, dressed up "
    + "to look like a real handshake - and replayed them. The first version could be fooled by "
    + "the patient ones. So we did two things: we trained on those evasive versions, and we "
    + "added a second model that is only allowed to use clues the attacker does not control. "
    + "The two vote together. Across all nine tricks, the worst case is now 98.7 percent caught.");
}

pres.addSection({ title: "Using it" });

// -- 10 --------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "Using it");
  NG();
  s.addText("Fair, private, and under human control", { placeholder: "title" });
  kicker(s, "Responsible use was part of the design, not something bolted on at the end.");
  tile(s, { x: 0.5, y: 1.34, w: 2.96, h: 1.62, glyph: "P", color: H.blue, head: "Private",
    body: "No names, no IP addresses, no message contents - only the shape of the traffic." });
  tile(s, { x: 3.54, y: 1.34, w: 2.96, h: 1.62, glyph: "F", color: H.purple, head: "Even-handed",
    body: "Checked across traffic types: every group is caught, and none gets extra false alarms." });
  tile(s, { x: 6.58, y: 1.34, w: 2.92, h: 1.62, glyph: "H", color: H.green, head: "Human decides",
    body: "ScanShield flags. A person acts. Nothing is blocked automatically." });
  bar(s, { y: 3.14, color: H.amber,
    text: "Your own IT team scans too, so approved scanners can be put on an allow-list." });
  bar(s, { y: 3.74, color: H.blue,
    text: "Every alert carries the three clues behind it, so the analyst can argue with it." });
  bar(s, { y: 4.34, color: H.red,
    text: "We say plainly what it is not: evidence of an attack, only a reason to look." });
  s.addNotes("Three commitments. First, privacy: the model only ever sees traffic shape - "
    + "no addresses, no content - so there is nothing in it to identify a person. Second, "
    + "even-handedness: we checked the recall across different kinds of traffic, and no group "
    + "is treated worse or generates extra noise. Third, a human is always in the loop - this "
    + "raises alerts, it does not block anything by itself, and each alert shows its reasons.");
}

// -- 11 --------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "Using it");
  NG();
  s.addText("From an alert to an action", { placeholder: "title" });
  kicker(s, "An alert is only worth raising if somebody can act on it in minutes.");
  NG();
  s.addImage({ path: ART("06_response.png"), x: 1.1, y: 1.3, w: 7.8, h: 3.66,
    objectName: A("response") });
  s.addNotes("And here is what happens next, because a detector that nobody acts on is just "
    + "a logfile. The alert lands in a queue, ranked worst first. An analyst opens it and sees "
    + "the three clues that triggered it. Then it is one of two outcomes: an outsider sweeping "
    + "our ports gets blocked at the firewall, or it turns out to be our own IT running an "
    + "audit, and it gets waved through and added to the allow-list. That decision path is "
    + "written down in the report as a playbook.");
}

// -- 12 --------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "Using it");
  NG();
  s.addText("The demo", { placeholder: "title" });
  kicker(s, "A short walk through the dashboard an analyst would actually sit in front of.");
  NG();
  s.addImage({ path: ART("demo_alert_queue.jpg"), x: 0.5, y: 1.3, w: 5.8, h: 3.29,
    objectName: A("demoshot") });
  tile(s, { x: 6.5, y: 1.3, w: 3.0, h: 1.06, glyph: "1", color: H.blue, head: "Pick a day",
    body: "Load traffic and score it." });
  tile(s, { x: 6.5, y: 2.4, w: 3.0, h: 1.06, glyph: "2", color: H.amber, head: "Watch the queue",
    body: "Riskiest alerts first." });
  tile(s, { x: 6.5, y: 3.5, w: 3.0, h: 1.06, glyph: "3", color: H.green, head: "Open one",
    body: "See why it was flagged." });
  bar(s, { y: 4.7, x: 0.5, w: 9.0, h: 0.44, color: H.red, size: 11.5,
    text: "Backup if the live app stalls: captured screenshots of the running dashboard, saved with the deck." });
  s.addNotes("Now the demo. I will load a day of traffic, let ScanShield score it live, and "
    + "show you the alert queue filling up with the riskiest connections at the top. Then I "
    + "will open a single alert so you can see the clues behind it. "
    + "If the live app misbehaves, these are screenshots from the real dashboard and I will "
    + "talk through them instead.");
}

pres.addSection({ title: "Wrap-up" });

// -- 13 --------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "Wrap-up");
  NG();
  s.addText("Did we do what we promised?", { placeholder: "title" });
  kicker(s, "Thirteen commitments from the proposal and the earlier deliverables.");
  stat(s, { x: 0.5, y: 1.3, w: 2.96, h: 1.0, value: "10", color: H.green, label: "done in full" });
  stat(s, { x: 3.54, y: 1.3, w: 2.96, h: 1.0, value: "2", color: H.amber, label: "partly done" });
  stat(s, { x: 6.58, y: 1.3, w: 2.92, h: 1.0, value: "1", color: H.red, label: "could not be done" });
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
  s.addNotes("We wrote down thirteen things we said we would deliver, and we graded ourselves "
    + "against them in the report. Ten are done in full. Two are partly done: the allow-list "
    + "is designed and documented but not wired into the live app, and our slow-scan clues "
    + "only reach back one day. One we could not do at all - the version of this dataset that "
    + "keeps IP addresses is no longer distributed, so we cannot group probes by source.");
}

// -- 14 --------------------------------------------------------------------
{
  const s = newSlide("CONTENT", "Wrap-up");
  NG();
  s.addText("What it does not do yet", { placeholder: "title" });
  kicker(s, "Three honest limits - and what we would do about each one.");
  tile(s, { x: 0.5, y: 1.3, w: 2.96, h: 2.12, glyph: "1", color: H.amber,
    head: "Very slow scans",
    body: "One probe every minute and a half can stay under a one-day window.\n\nNext: widen the window to a week." });
  tile(s, { x: 3.54, y: 1.3, w: 2.96, h: 2.12, glyph: "2", color: H.blue,
    head: "One week, one lab",
    body: "All seven days come from the same lab network in the same week.\n\nNext: test it on traffic from elsewhere." });
  tile(s, { x: 6.58, y: 1.3, w: 2.92, h: 2.12, glyph: "3", color: H.purple,
    head: "No addresses",
    body: "Without a source address we cannot join up probes from one attacker.\n\nNext: run it where the source is kept." });
  bar(s, { y: 3.6, color: H.green,
    text: "It also needs a monthly check-up: alert volume and false-alarm rate against written triggers." });
  bar(s, { y: 4.2, color: H.grey,
    text: "And it answers one question only - is this a port scan? It is a reason to look, not proof of an attack." });
  s.addNotes("Being straight about the edges. A very patient attacker - one probe every ninety "
    + "seconds - can stay under a one-day window, and widening that window is the obvious next "
    + "step. All our data is one week from one lab network, so the honest claim is that it "
    + "works there, and we would want to test it elsewhere. And without source addresses we "
    + "cannot say 'these fifty probes are all the same person'. "
    + "We also wrote a monitoring plan with specific trigger numbers, because a model that is "
    + "never checked quietly goes stale.");
}

// -- 15 --------------------------------------------------------------------
{
  const s = newSlide("CLOSE", "Wrap-up");
  NG();
  s.addText("ScanShield catches the knock on every door - before the break-in.",
    { placeholder: "title" });
  const outs = [
    ["It works", "13,600 of 13,604 scans caught, 27 false alarms, scored once.", H.green],
    ["It holds up", "Quiet across 2.4 million connections it had never seen.", H.blue],
    ["It survives a fight", "98.7% caught even when we actively tried to evade it.", H.amber],
  ];
  outs.forEach(([head, body, col], i) => {
    NG();
    const x = 0.75 + i * 2.9;
    s.addShape(pres.ShapeType.roundRect, { x, y: 2.42, w: 2.72, h: 1.5, rectRadius: 0.07,
      fill: { color: H.navy }, line: { color: col, width: 2 }, objectName: A("outcard") });
    s.addText(head, { x: x + 0.18, y: 2.58, w: 2.36, h: 0.32, margin: 0, fontSize: 14.5,
      bold: true, color: col, isTextBox: true, objectName: A("outhead") });
    s.addText(body, { x: x + 0.18, y: 2.94, w: 2.36, h: 0.86, margin: 0, fontSize: 11.5,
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
  s.addNotes("To close: ScanShield catches reconnaissance - the step before the break-in. "
    + "It catches essentially all of it on held-out data, it stays quiet across two and a half "
    + "million connections it had never seen, and it keeps working when somebody actively "
    + "tries to slip past it. Everything - the code, the report and every figure in this deck - "
    + "is in the repository. Happy to take questions.");
}

// ---------------------------------------------------------------- write
const OUT = process.argv[2] || path.join(REPO, "reports/presentations/NetSentries_ScanShield_Presentation.pptx");
pres.writeFile({ fileName: OUT })
  .then(() => applyTheme(OUT, THEME))
  .then(() => console.log("wrote " + OUT))
  .catch((e) => { console.error(e); process.exit(1); });
