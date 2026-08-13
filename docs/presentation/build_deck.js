/**
 * IPS-ML / ShieldNet — dissertation defence deck generator.
 *
 * Every figure quoted here is read from the pipeline artefacts in reports/.
 * Regenerate with:  node docs/presentation/build_deck.js
 */
const pptxgen = require("pptxgenjs");
const path = require("path");

const ROOT = process.env.IPSML_ROOT || "/sessions/nice-laughing-franklin/mnt/IPS_Project";
const FIG = path.join(ROOT, "reports", "figures");
const OUT = process.env.IPSML_DECK || path.join(ROOT, "docs", "presentation", "IPS_ML_Defence.pptx");

// ── palette: Midnight Executive + semantic signal colours ──────────────────
const NAVY = "12224A";
const NAVY2 = "1E3A6E";
const ICE = "CADCFC";
const WHITE = "FFFFFF";
const AMBER = "F2A900";
const GREEN = "1A7A4C";
const RED = "B03A2E";
const GREY = "5A6472";
const LIGHT = "F4F7FB";

const HEAD = "Cambria";
const BODY = "Calibri";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";           // 13.3 x 7.5 in
pres.author = "Md Humayun";
pres.company = "SVNIT Surat";
pres.title = "IPS-ML: Intrusion Prevention System using Ensemble Machine Learning with Explainable AI";

let slideNo = 0;

function card(s, x, y, w, h, fill) {
  s.addShape(pres.ShapeType.roundRect, {
    x, y, w, h, rectRadius: 0.06,
    fill: { color: fill || LIGHT },
    line: { color: "DDE4EE", width: 0.75 },
    shadow: { type: "outer", angle: 90, blur: 6, offset: 1, color: "9AA5B5", opacity: 0.22 },
  });
}

function chip(s, x, y, text, color) {
  s.addShape(pres.ShapeType.ellipse, {
    x, y, w: 0.34, h: 0.34, fill: { color: color || NAVY }, line: { color: color || NAVY },
  });
  s.addText(text, {
    x, y, w: 0.34, h: 0.34, align: "center", valign: "middle",
    fontSize: 13, bold: true, color: WHITE, fontFace: BODY, margin: 0,
  });
}

/** Light content slide with a title and optional kicker. */
function content(title, kicker) {
  slideNo += 1;
  const s = pres.addSlide();
  s.background = { color: WHITE };
  s.addText(title, {
    x: 0.55, y: 0.32, w: 12.2, h: 0.62, fontSize: 32, bold: true,
    color: NAVY, fontFace: HEAD, margin: 0,
  });
  if (kicker) {
    s.addText(kicker, {
      x: 0.55, y: 0.94, w: 12.2, h: 0.34, fontSize: 13, italic: true,
      color: GREY, fontFace: BODY, margin: 0,
    });
  }
  s.addText(String(slideNo), {
    x: 12.62, y: 6.94, w: 0.4, h: 0.3, fontSize: 10, color: "AAB3C0",
    align: "right", fontFace: BODY, margin: 0,
  });
  return s;
}

/** Dark section divider. */
function section(kicker, title, sub) {
  slideNo += 1;
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addShape(pres.ShapeType.ellipse, {
    x: 10.6, y: -1.5, w: 5.2, h: 5.2, fill: { color: NAVY2 }, line: { color: NAVY2 },
  });
  s.addShape(pres.ShapeType.ellipse, {
    x: 11.9, y: 4.6, w: 3.0, h: 3.0, fill: { color: NAVY2 }, line: { color: NAVY2 },
  });
  s.addText(kicker, {
    x: 0.9, y: 2.5, w: 9, h: 0.4, fontSize: 14, color: AMBER, bold: true,
    charSpacing: 3, fontFace: BODY, margin: 0,
  });
  s.addText(title, {
    x: 0.9, y: 2.95, w: 9.6, h: 1.1, fontSize: 40, bold: true, color: WHITE,
    fontFace: HEAD, margin: 0,
  });
  if (sub) {
    s.addText(sub, {
      x: 0.9, y: 4.1, w: 9.6, h: 0.8, fontSize: 15, color: ICE, fontFace: BODY, margin: 0,
    });
  }
  return s;
}

function bullets(s, items, x, y, w, h, size) {
  s.addText(
    items.map((t, i) => ({
      text: t, options: { bullet: true, breakLine: i !== items.length - 1 },
    })),
    { x, y, w, h, fontSize: size || 14, color: "24303F", fontFace: BODY,
      paraSpaceAfter: 8, lineSpacing: 20, margin: 0 }
  );
}

/** Big-number callout. */
function stat(s, x, y, w, value, label, color) {
  s.addText(value, {
    x, y, w, h: 0.72, fontSize: 40, bold: true, color: color || NAVY,
    align: "center", fontFace: HEAD, margin: 0,
  });
  s.addText(label, {
    x, y: y + 0.72, w, h: 0.46, fontSize: 11, color: GREY, align: "center",
    fontFace: BODY, margin: 0,
  });
}

function tbl(s, rows, x, y, w, opts = {}) {
  s.addTable(rows, {
    x, y, w,
    colW: opts.colW,
    fontSize: opts.fontSize || 11,
    fontFace: BODY,
    color: "24303F",
    border: { type: "solid", color: "DDE4EE", pt: 0.75 },
    fill: { color: WHITE },
    align: "left",
    valign: "middle",
    rowH: opts.rowH || 0.3,
    margin: 4,
  });
}

const H = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: NAVY }, fontSize: 11 } });

// ═══════════════════════════════════════════════════════════════════════════
// 1 · TITLE
// ═══════════════════════════════════════════════════════════════════════════
{
  slideNo += 1;
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addShape(pres.ShapeType.ellipse, { x: 9.9, y: -2.2, w: 6.4, h: 6.4, fill: { color: NAVY2 }, line: { color: NAVY2 } });
  s.addShape(pres.ShapeType.ellipse, { x: 11.4, y: 4.4, w: 3.6, h: 3.6, fill: { color: "16305C" }, line: { color: "16305C" } });

  s.addText("M.TECH DISSERTATION  ·  INFORMATION SECURITY & PRIVACY", {
    x: 0.85, y: 1.15, w: 9.5, h: 0.35, fontSize: 12, color: AMBER, bold: true,
    charSpacing: 2, fontFace: BODY, margin: 0,
  });
  s.addText("IPS-ML  ·  ShieldNet", {
    x: 0.85, y: 1.62, w: 10, h: 0.9, fontSize: 46, bold: true, color: WHITE,
    fontFace: HEAD, margin: 0,
  });
  s.addText("An Intelligent Intrusion Prevention System using Ensemble\nMachine Learning with Explainable AI", {
    x: 0.85, y: 2.62, w: 9.6, h: 1.0, fontSize: 19, color: ICE, fontFace: BODY,
    lineSpacing: 26, margin: 0,
  });

  s.addShape(pres.ShapeType.roundRect, {
    x: 0.85, y: 3.95, w: 6.4, h: 1.28, rectRadius: 0.06,
    fill: { color: "1A2E58" }, line: { color: "2A4removed".replace("removed", "37B") },
  });
  s.addText([
    { text: "Md Humayun\n", options: { bold: true, fontSize: 18, color: WHITE } },
    { text: "M.Tech, Computer Science & Engineering\n", options: { fontSize: 12, color: ICE } },
    { text: "Specialisation: Information Security & Privacy\n", options: { fontSize: 12, color: ICE } },
    { text: "Sardar Vallabhbhai National Institute of Technology, Surat", options: { fontSize: 12, color: ICE } },
  ], { x: 1.05, y: 4.05, w: 6.0, h: 1.1, fontFace: BODY, lineSpacing: 17, margin: 0 });

  s.addText("2,497,980 flows analysed   ·   macro-F1 0.8814   ·   false alarm rate 0.135 %   ·   0.432 ms per flow", {
    x: 0.85, y: 5.55, w: 10.2, h: 0.4, fontSize: 13, color: AMBER, italic: true,
    fontFace: BODY, margin: 0,
  });
  s.addText("Dataset: CICIDS2017 (Canadian Institute for Cybersecurity)   |   All results reproducible with a single command", {
    x: 0.85, y: 6.35, w: 11, h: 0.35, fontSize: 10.5, color: "8FA3C4", fontFace: BODY, margin: 0,
  });
  s.addNotes("Good morning. I am Md Humayun, M.Tech CSE with specialisation in Information Security and Privacy at SVNIT Surat. My dissertation is IPS-ML, codename ShieldNet: an intrusion prevention system built on ensemble machine learning with an explainability layer inside the enforcement path. Everything I present today was produced by code in the project repository, and every number can be regenerated with one command.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 2 · AGENDA
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Agenda", "Four parts: the problem, the system, the evidence, and where it stands against the literature");
  const items = [
    ["01", "The Problem", "Why an inline IPS is a different engineering problem from an IDS"],
    ["02", "The System", "Architecture, dataset, preprocessing, models"],
    ["03", "The Evidence", "Results, prevention engine, latency, explainability"],
    ["04", "The Context", "Comparison with published work, deviations, limitations"],
  ];
  items.forEach((it, i) => {
    const y = 1.55 + i * 1.28;
    card(s, 0.75, y, 11.8, 1.06);
    chip(s, 1.02, y + 0.36, it[0], i % 2 === 0 ? NAVY : NAVY2);
    s.addText(it[1], { x: 1.62, y: y + 0.17, w: 4.0, h: 0.38, fontSize: 19, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
    s.addText(it[2], { x: 1.62, y: y + 0.58, w: 10.5, h: 0.35, fontSize: 13, color: GREY, fontFace: BODY, margin: 0 });
  });
  s.addNotes("Four parts. I will spend most of the time on parts three and four — the evidence and how it compares to published work — because that is where the contribution lies.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 3 · SECTION 1
// ═══════════════════════════════════════════════════════════════════════════
section("PART 01", "The Problem", "An inline prevention system converts every model error into an operational event.");

// ═══════════════════════════════════════════════════════════════════════════
// 4 · IDS vs IPS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("IDS vs IPS — the distinction that drives the whole design",
    "A guard who watches, versus a guard standing in the doorway");
  card(s, 0.75, 1.5, 5.75, 4.0, "F7F9FC");
  card(s, 6.9, 1.5, 5.65, 4.0, "FFF6E8");
  s.addText("IDS  ·  out-of-band", { x: 1.05, y: 1.72, w: 5.2, h: 0.42, fontSize: 20, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  s.addText("IPS  ·  inline", { x: 7.2, y: 1.72, w: 5.1, h: 0.42, fontSize: 20, bold: true, color: RED, fontFace: HEAD, margin: 0 });
  bullets(s, [
    "Receives a copy of traffic through a tap or SPAN port",
    "Can only raise an alert",
    "A false positive costs an analyst ten minutes",
    "Failure mode: alert fatigue",
    "Evaluated as a classifier",
  ], 1.05, 2.3, 5.2, 3.0, 13.5);
  bullets(s, [
    "All traffic passes through it — single point of failure",
    "Decision is executed automatically: drop, reset, quarantine",
    "A false positive is a self-inflicted outage",
    "Every millisecond of inference is added to every packet",
    "Must be evaluated as a control system",
  ], 7.2, 2.3, 5.1, 3.0, 13.5);
  s.addShape(pres.ShapeType.roundRect, { x: 0.75, y: 5.72, w: 11.8, h: 0.86, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText("At 10,000 flows/second, a 1 % false alarm rate drops 100 legitimate connections every second. Operations respond by switching the IPS to detect-only — and a disabled IPS protects nothing.", {
    x: 1.05, y: 5.85, w: 11.2, h: 0.6, fontSize: 13.5, color: WHITE, fontFace: BODY, italic: true, margin: 0,
  });
  s.addNotes("This is the slide the whole project rests on. In an IDS a false positive wastes an analyst's time. In an IPS the model's output is executed, so a false positive is an outage. That asymmetry is why false alarm rate is a primary metric in my evaluation and why the system has a third option besides allow and block.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 5 · WHY ML
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Why machine learning, and not signatures",
    "Signature engines have a structural blind spot, not a tuning problem");
  const rows = [
    ["Signature engine (Snort, Suricata)", "Matches known byte patterns. Zero detection capability against a novel attack — not low, zero, because no rule exists."],
    ["Rule maintenance", "Every malware variant needs analyst hours. Attackers automate variant generation; defenders write rules by hand."],
    ["Encryption", "Over 95 % of web traffic is encrypted, so payload inspection is going blind. Flow metadata — sizes, timings, direction ratios — survives encryption."],
    ["Non-linear boundary", "SYN flood and Slowloris are opposite extremes of flow duration, and both are denial of service. No single threshold catches both; a tree ensemble catches both trivially."],
  ];
  rows.forEach((r, i) => {
    const y = 1.55 + i * 1.24;
    card(s, 0.75, y, 11.8, 1.05);
    s.addText(r[0], { x: 1.05, y: y + 0.12, w: 3.6, h: 0.8, fontSize: 14, bold: true, color: NAVY, fontFace: HEAD, valign: "middle", margin: 0 });
    s.addText(r[1], { x: 4.75, y: y + 0.12, w: 7.6, h: 0.8, fontSize: 12.5, color: "24303F", fontFace: BODY, valign: "middle", margin: 0 });
  });
  s.addText("Sommer & Paxson (IEEE S&P 2010) argue the opposite case — that ML underperforms operationally because error costs and evaluation are not modelled. This project answers that critique directly in Part 3.", {
    x: 0.75, y: 6.5, w: 11.8, h: 0.5, fontSize: 11.5, italic: true, color: GREY, fontFace: BODY, margin: 0,
  });
  s.addNotes("Note the last row — this is the single best argument for ML in this domain. SYN flood has near-zero flow duration and enormous packet counts. Slowloris has very long duration and tiny packets. Both are DoS. Any hand-written threshold that catches one misses the other. And I cite Sommer and Paxson deliberately: engaging with the strongest sceptical paper in the field is what separates research from a tutorial.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 6 · RESEARCH GAP + CONTRIBUTIONS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Research gap and contributions", "What is missing in the published work, and what this dissertation adds");
  card(s, 0.75, 1.45, 11.8, 1.35, "F7F9FC");
  s.addText("RESEARCH GAP", { x: 1.05, y: 1.58, w: 4, h: 0.3, fontSize: 11, bold: true, color: AMBER, charSpacing: 2, fontFace: BODY, margin: 0 });
  s.addText("Published ML-IDS work optimises aggregate accuracy on benchmark datasets and reports near-saturated results, while the constraints that actually govern an inline prevention system — a false-alarm budget, per-flow latency, and analyst trust in automated blocking — are rarely modelled or measured.", {
    x: 1.05, y: 1.88, w: 11.2, h: 0.85, fontSize: 13, color: "24303F", fontFace: BODY, margin: 0,
  });

  const contribs = [
    ["1", "Confidence-aware prevention", "Three outcomes — ALLOW / UNCERTAIN / BLOCK — with the operating point chosen against a stated false-alarm budget instead of a bare argmax.", GREEN],
    ["2", "Explanation in the enforcement path", "SHAP attributions are attached to every blocking decision and written to an append-only audit log, not produced as a post-hoc figure.", NAVY2],
    ["3", "Security-first evaluation", "Recall and false alarm rate as primary metrics, macro-F1 over accuracy, full per-class reporting, and an audited data pipeline.", AMBER],
  ];
  contribs.forEach((c, i) => {
    const x = 0.75 + i * 4.0;
    card(s, x, 3.05, 3.8, 2.95);
    chip(s, x + 0.28, 3.32, c[0], c[3]);
    s.addText(c[1], { x: x + 0.28, y: 3.82, w: 3.25, h: 0.72, fontSize: 16, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
    s.addText(c[2], { x: x + 0.28, y: 4.55, w: 3.25, h: 1.3, fontSize: 12, color: "37414F", fontFace: BODY, margin: 0 });
  });
  s.addText("Contribution 3 also covers what we could NOT claim: no cross-dataset validation was run, so generalisation remains an objective, not a result.", {
    x: 0.75, y: 6.25, w: 11.8, h: 0.5, fontSize: 11.5, italic: true, color: RED, fontFace: BODY, margin: 0,
  });
  s.addNotes("I want to be explicit that contribution three cuts both ways. Reporting honestly means also reporting that NSL-KDD cross-dataset validation is designed and scripted but not executed, so I cannot claim generalisation.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 7 · SECTION 2
// ═══════════════════════════════════════════════════════════════════════════
section("PART 02", "The System", "Five layers, from raw packet capture to an audited enforcement decision.");

// ═══════════════════════════════════════════════════════════════════════════
// 8 · ARCHITECTURE
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("System architecture", "Generated from code, so it cannot drift from the implementation");
  s.addImage({ path: path.join(FIG, "00_architecture.png"), x: 2.55, y: 1.32, w: 8.2, h: 5.9, sizing: { type: "contain", w: 8.2, h: 5.9 } });
  s.addNotes("Five layers. Ingestion cleans and deduplicates. Preprocessing splits first and then learns everything from training data only. The detection engine holds six models plus a soft-voting ensemble. The prevention engine turns probabilities into enforcement with three outcomes. The bottom layer produces the explanation and the audit trail. Every box names the module that implements it.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 9 · DATASET
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Dataset — CICIDS2017", "Canadian Institute for Cybersecurity · Sharafaldin, Lashkari & Ghorbani, ICISSP 2018");
  stat(s, 0.75, 1.5, 2.85, "2,830,743", "raw flows across 8 files, 5 days");
  stat(s, 3.75, 1.5, 2.85, "2,497,980", "clean flows used after auditing", GREEN);
  stat(s, 6.75, 1.5, 2.85, "78 → 70", "features after constant-column removal");
  stat(s, 9.75, 1.5, 2.80, "15", "classes: benign + 14 attack types");

  const rows = [
    [H("Class"), H("Flows"), H("Share"), H("Imbalance vs BENIGN")],
    ["BENIGN", "2,072,254", "82.957 %", "1 : 1"],
    ["DoS Hulk", "172,846", "6.919 %", "1 : 11"],
    ["DDoS", "128,014", "5.125 %", "1 : 16"],
    ["PortScan", "90,694", "3.631 %", "1 : 22"],
    ["Bot", "1,948", "0.078 %", "1 : 1,063"],
    ["Web Attack – XSS", "652", "0.026 %", "1 : 3,178"],
    ["Infiltration", "36", "0.001 %", "1 : 57,562"],
    ["Web Attack – SQL Injection", "21", "0.001 %", "1 : 98,678"],
    [{ text: "Heartbleed", options: { bold: true, color: RED } },
     { text: "11", options: { bold: true, color: RED } },
     { text: "0.000 %", options: { bold: true, color: RED } },
     { text: "1 : 188,386", options: { bold: true, color: RED } }],
  ];
  tbl(s, rows, 0.75, 3.05, 11.8, { colW: [4.4, 2.5, 2.4, 2.5], fontSize: 11, rowH: 0.3 });
  s.addText("Eleven Heartbleed flows in 2.5 million. This single ratio dictates every methodological choice that follows.", {
    x: 0.75, y: 6.55, w: 11.8, h: 0.4, fontSize: 12, italic: true, color: RED, fontFace: BODY, margin: 0,
  });
  s.addNotes("Abbreviated table — the full 15-class distribution is in the report. The number to remember is the last row: eleven Heartbleed flows out of two and a half million. That is a 188-thousand to one ratio, and it is why accuracy is not a usable metric here.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 10 · IMBALANCE FIGURE
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Class imbalance — on a log axis, because a linear one hides it",
    "Test-set distribution; the y-axis spans five orders of magnitude");
  s.addImage({ path: path.join(FIG, "01_class_distribution_multiclass.png"), x: 0.6, y: 1.35, w: 8.4, h: 5.4, sizing: { type: "contain", w: 8.4, h: 5.4 } });
  card(s, 9.25, 1.5, 3.35, 4.4, "FFF6E8");
  s.addText("Why this matters", { x: 9.5, y: 1.68, w: 2.9, h: 0.35, fontSize: 16, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  bullets(s, [
    "Predicting BENIGN for every flow scores 82.96 % accuracy",
    "…and detects exactly zero attacks",
    "So macro-F1 weights Heartbleed as heavily as DoS Hulk",
    "And false alarm rate is reported for every model",
    "This trap is encoded as a unit test in the repository",
  ], 9.5, 2.12, 2.85, 3.6, 12);
  s.addNotes("A linear axis makes eleven Heartbleed flows literally invisible next to two million benign ones, so the imbalance story disappears from the figure. The log axis is a deliberate reporting choice. The last bullet is real: test_metrics.py asserts that an always-benign classifier scores high accuracy and zero recall, so the argument is executable, not rhetorical.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 11 · DATA QUALITY
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Data quality — what auditing the dataset actually found",
    "Three defects found by us, four documented by Engelen et al. (WTMC 2021)");
  const ours = [
    ["Mangled labels", "The three web-attack labels contain bytes EF BF BD — the publishers' own export lost the en-dash. No encoding recovers it; matching must ignore non-alphanumerics or one class silently becomes two."],
    ["Null labels", "One row in the Infiltration file has no label. An unlabelled flow can neither be trained on nor scored — dropped and counted, not guessed."],
    ["Truncated input", "A working copy of one CSV was 44 MB against a true 83 MB. It parsed cleanly and produced 150,966 rows instead of 288,602. Nothing errored. Caught only by comparing byte sizes."],
  ];
  s.addText("Found while building this pipeline", { x: 0.75, y: 1.45, w: 5.8, h: 0.32, fontSize: 13, bold: true, color: GREEN, fontFace: BODY, margin: 0 });
  ours.forEach((r, i) => {
    const y = 1.85 + i * 1.45;
    card(s, 0.75, y, 5.8, 1.28);
    s.addText(r[0], { x: 1.0, y: y + 0.1, w: 5.3, h: 0.3, fontSize: 13.5, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
    s.addText(r[1], { x: 1.0, y: y + 0.42, w: 5.3, h: 0.78, fontSize: 10.5, color: "37414F", fontFace: BODY, margin: 0 });
  });

  s.addText("Documented in the literature", { x: 6.9, y: 1.45, w: 5.65, h: 0.32, fontSize: 13, bold: true, color: RED, fontFace: BODY, margin: 0 });
  card(s, 6.9, 1.85, 5.65, 4.4, "FFF6E8");
  bullets(s, [
    "CICFlowMeter closes a TCP flow on the first FIN, violating RFC 793. The leftover \"TCP appendices\" are 25.9 % of the dataset and inherit the attack label.",
    "Labelling is IP + time-window only, so failed and empty connections are labelled as attacks.",
    "Web Brute Force and XSS largely contain flows with no forward payload — the attack never executes inside them.",
    "Bot: victims are rejected in 2 of 3 connection attempts, so a classifier learns to recognise failed TCP handshakes.",
  ], 7.15, 2.05, 5.15, 4.0, 11);
  s.addText("These are properties of the published data, not of our pipeline — but they set a ceiling on what any model can achieve, and Slide 29 shows our confusion matrix reproducing them independently.", {
    x: 0.75, y: 6.42, w: 11.8, h: 0.55, fontSize: 11.5, italic: true, color: GREY, fontFace: BODY, margin: 0,
  });
  s.addNotes("The truncated-file story is the one I would tell an examiner. It parsed without error and produced plausible results. Only a byte-size comparison against the source caught it. The lesson is that verifying that a parse succeeded is not the same as verifying the input.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 12 · PREPROCESSING
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Preprocessing — leakage-safe by construction",
    "Get this wrong and you get better numbers, not an error message");
  const steps = [
    ["1", "De-duplicate first", "329,896 exact duplicate flows removed using 64-bit row hashes across all eight files — before any split. Deduplicating after a split leaks identical rows into both sides."],
    ["2", "Stratified split", "70 / 30, seed 42 → 1,748,586 train and 749,394 test. Stratification is mandatory: with 11 Heartbleed flows, an unstratified split could leave the class unevaluable."],
    ["3", "Feature selection on TRAIN only", "Zero-variance filter fitted on training rows: 78 → 70 features, 8 constant columns dropped."],
    ["4", "Scaler on TRAIN only", "StandardScaler fitted incrementally over training chunks, then applied to both splits."],
    ["5", "Resample TRAIN only", "Class weights carry the imbalance correction; capped SMOTE is implemented and unit-tested as an opt-in."],
  ];
  steps.forEach((st, i) => {
    const y = 1.45 + i * 1.02;
    card(s, 0.75, y, 11.8, 0.88);
    chip(s, 1.0, y + 0.27, st[0], i === 0 ? GREEN : NAVY);
    s.addText(st[1], { x: 1.58, y: y + 0.1, w: 3.1, h: 0.68, fontSize: 13.5, bold: true, color: NAVY, fontFace: HEAD, valign: "middle", margin: 0 });
    s.addText(st[2], { x: 4.78, y: y + 0.1, w: 7.55, h: 0.68, fontSize: 11, color: "37414F", fontFace: BODY, valign: "middle", margin: 0 });
  });
  s.addShape(pres.ShapeType.roundRect, { x: 0.75, y: 6.6, w: 11.8, h: 0.55, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText("Audit result: 439 test rows (0.0586 %) share features with a training row but carry a different label — inherent CICIDS2017 label noise, quantified rather than assumed.", {
    x: 1.0, y: 6.68, w: 11.3, h: 0.4, fontSize: 11.5, color: WHITE, italic: true, fontFace: BODY, margin: 0,
  });
  s.addNotes("Order matters absolutely here. Split first, then learn everything else from training data only. And I did not simply assert that there is no leakage — I measured it. 439 rows out of 749 thousand have a feature-identical twin in training with a different label. That is label noise in the source data, and at that magnitude it cannot move any reported metric.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 13 · IMBALANCE STRATEGY
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Class imbalance strategy — and one decision I defend",
    "Why we did not oversample Heartbleed to the majority count");
  card(s, 0.75, 1.5, 5.75, 2.5, "FFF0EE");
  s.addText("The naive application of SMOTE", { x: 1.0, y: 1.68, w: 5.2, h: 0.35, fontSize: 16, bold: true, color: RED, fontFace: HEAD, margin: 0 });
  s.addText("Balancing every class to the majority count would turn 8 real Heartbleed training flows into 1,450,578 synthetic ones.\n\n99.9994 % of that class would be invented. The model would learn the interpolation geometry of eight points — not the attack.", {
    x: 1.0, y: 2.12, w: 5.25, h: 1.7, fontSize: 12.5, color: "37414F", fontFace: BODY, margin: 0,
  });
  card(s, 6.9, 1.5, 5.65, 2.5, "EDF7F1");
  s.addText("What we did instead", { x: 7.15, y: 1.68, w: 5.1, h: 0.35, fontSize: 16, bold: true, color: GREEN, fontFace: HEAD, margin: 0 });
  bullets(s, [
    "Balanced class weights inside every model",
    "SMOTE implemented but capped at 20,000 per class, and opt-in",
    "Majority class never undersampled — no real traffic discarded",
    "Custom implementation: SMOTE only ever interpolates within one minority class, so the neighbour search is restricted to it",
  ], 7.15, 2.12, 5.1, 1.75, 11.5);

  card(s, 0.75, 4.25, 11.8, 1.5, "F7F9FC");
  s.addText("Result: the rare-class gains reported later were obtained WITHOUT synthetic data", {
    x: 1.0, y: 4.42, w: 11.3, h: 0.35, fontSize: 15, bold: true, color: NAVY, fontFace: HEAD, margin: 0,
  });
  s.addText("Heartbleed F1 1.0000 · SQL Injection 0.5000 · XSS 0.4043 · Bot 0.7752 — all above the published Random Forest baseline on the same data. Because no oversampling was used, these results cannot be dismissed as artefacts of synthetic minority generation.", {
    x: 1.0, y: 4.82, w: 11.3, h: 0.8, fontSize: 12.5, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addText("The custom SMOTE is verified against imbalanced-learn in tests/unit/test_smote.py — matching per-feature mean and standard deviation, plus the convex-combination property that defines the algorithm.", {
    x: 0.75, y: 6.0, w: 11.8, h: 0.5, fontSize: 11.5, italic: true, color: GREY, fontFace: BODY, margin: 0,
  });
  s.addNotes("If an examiner asks why I did not just run SMOTE, this is the answer. Chawla and colleagues never proposed oversampling at a ratio of one hundred and eighty thousand to one. Interpolating between eight points a million times does not create information — it creates geometry. Class weighting achieves the same objective without fabricating data.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 14 · MODELS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Models — six detectors and one ensemble", "One interface, one evaluation protocol, one test set");
  const rows = [
    [H("Model"), H("Role"), H("Training flows"), H("Why it is here")],
    ["Logistic Regression", "Baseline", "250,002", "Sets the performance floor — everything must beat it"],
    ["Random Forest", "Strong baseline", "400,000", "Non-linear, robust to outliers, free feature importance"],
    [{ text: "XGBoost", options: { bold: true, color: GREEN } },
     { text: "PRIMARY", options: { bold: true, color: GREEN } },
     { text: "400,000", options: { bold: true, color: GREEN } },
     { text: "SOTA on tabular data; fast inference; exact TreeSHAP", options: { bold: true, color: GREEN } }],
    ["LinearSVC", "Comparison", "50,005", "Large-margin linear reference"],
    ["SVC (RBF kernel)", "Comparison", "15,007", "Kernel method; O(n²)–O(n³), so trained on a subsample"],
    ["MLP (64→32)", "DL control", "150,001", "Answers \"why not just use deep learning\" empirically"],
    [{ text: "Soft-voting ensemble", options: { bold: true, color: NAVY } },
     { text: "FINAL", options: { bold: true, color: NAVY } },
     { text: "— (prefit members)", options: { bold: true, color: NAVY } },
     { text: "Averages RF + XGBoost + LR probabilities; no refitting", options: { bold: true, color: NAVY } }],
  ];
  tbl(s, rows, 0.75, 1.5, 11.8, { colW: [2.7, 1.8, 2.2, 5.1], fontSize: 11.5, rowH: 0.42 });
  s.addShape(pres.ShapeType.roundRect, { x: 0.75, y: 5.35, w: 11.8, h: 1.15, rectRadius: 0.06, fill: { color: "FFF6E8" }, line: { color: AMBER, width: 1 } });
  s.addText("Training budgets differ — and are printed in every results table", { x: 1.0, y: 5.48, w: 11.3, h: 0.3, fontSize: 13.5, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  s.addText("The execution environment had two CPU cores and a per-command time limit, so training sizes were capped. Rather than shrink the evaluation, the training budget was reduced: every model is scored on the identical full 749,394-flow test set, and n_train appears as a column so no comparison is hidden.", {
    x: 1.0, y: 5.82, w: 11.3, h: 0.6, fontSize: 11.5, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addNotes("I will be asked why the training sizes differ. The honest answer is compute: two cores and a time limit per command. The important part is that I did not shrink the test set — every model is measured on the same 749 thousand flows, and the training size is a visible column in every table.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 15 · SECTION 3
// ═══════════════════════════════════════════════════════════════════════════
section("PART 03", "The Evidence", "Every number regenerated from stored predictions and independently re-verified.");

// ═══════════════════════════════════════════════════════════════════════════
// 16 · WHY ACCURACY MISLEADS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("The metric problem, demonstrated on our own results",
    "Logistic Regression, 15-class task — a real row from our results table");
  card(s, 0.75, 1.55, 3.75, 2.3, "EDF7F1");
  s.addText("0.7958", { x: 0.75, y: 1.75, w: 3.75, h: 0.85, fontSize: 46, bold: true, color: GREEN, align: "center", fontFace: HEAD, margin: 0 });
  s.addText("ACCURACY\nlooks respectable", { x: 0.75, y: 2.65, w: 3.75, h: 0.7, fontSize: 12, color: GREY, align: "center", fontFace: BODY, margin: 0 });

  card(s, 4.78, 1.55, 3.75, 2.3, "FFF6E8");
  s.addText("0.3955", { x: 4.78, y: 1.75, w: 3.75, h: 0.85, fontSize: 46, bold: true, color: AMBER, align: "center", fontFace: HEAD, margin: 0 });
  s.addText("MACRO-F1\nthe rare classes collapse", { x: 4.78, y: 2.65, w: 3.75, h: 0.7, fontSize: 12, color: GREY, align: "center", fontFace: BODY, margin: 0 });

  card(s, 8.8, 1.55, 3.75, 2.3, "FFF0EE");
  s.addText("23.9 %", { x: 8.8, y: 1.75, w: 3.75, h: 0.85, fontSize: 46, bold: true, color: RED, align: "center", fontFace: HEAD, margin: 0 });
  s.addText("FALSE ALARM RATE\nunusable inline", { x: 8.8, y: 2.65, w: 3.75, h: 0.7, fontSize: 12, color: GREY, align: "center", fontFace: BODY, margin: 0 });

  s.addShape(pres.ShapeType.roundRect, { x: 0.75, y: 4.15, w: 11.8, h: 1.15, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText("Deployed inline, this model would block roughly one in four legitimate connections — while its accuracy figure suggests it works.", {
    x: 1.0, y: 4.32, w: 11.3, h: 0.85, fontSize: 16, color: WHITE, italic: true, fontFace: BODY, valign: "middle", margin: 0,
  });
  s.addText("Metric hierarchy used throughout this dissertation:", { x: 0.75, y: 5.55, w: 11.8, h: 0.3, fontSize: 13, bold: true, color: NAVY, fontFace: BODY, margin: 0 });
  bullets(s, [
    "PRIMARY — Recall / Detection Rate: a missed attack is the failure the system exists to prevent",
    "PRIMARY — False Alarm Rate: an IPS that disrupts legitimate traffic gets switched off",
    "SECONDARY — Macro-F1: unweighted across classes, so Heartbleed counts as much as DoS Hulk",
    "REPORTED ONLY — Accuracy: included so the reader can see how misleading it is",
  ], 0.95, 5.88, 11.5, 1.1, 12);
  s.addNotes("Rather than argue in the abstract that accuracy is misleading, I demonstrate it with a row from my own results table. Logistic Regression with balanced class weights: eighty percent accuracy, macro-F1 of 0.40, and a false alarm rate of nearly twenty-four percent.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 17 · BINARY RESULTS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Results — binary detection (attack vs benign)", "749,394 held-out flows · 127,718 attacks · 621,676 benign");
  const rows = [
    [H("Model"), H("Train n"), H("Accuracy"), H("Macro-F1"), H("Detection rate"), H("False alarm rate")],
    [{ text: "XGBoost", options: { bold: true, color: GREEN } },
     { text: "1,748,586", options: { bold: true, color: GREEN } },
     { text: "0.9991", options: { bold: true, color: GREEN } },
     { text: "0.9983", options: { bold: true, color: GREEN } },
     { text: "0.9998", options: { bold: true, color: GREEN } },
     { text: "0.00108", options: { bold: true, color: GREEN } }],
    ["Soft-voting ensemble", "prefit", "0.9989", "0.9981", "0.9988", "0.00105"],
    ["Random Forest", "400,000", "0.9987", "0.9977", "0.9975", "0.00103"],
    ["MLP", "150,000", "0.9771", "0.9586", "0.9063", "0.00837"],
    ["SVC (RBF)", "15,000", "0.9450", "0.9115", "0.9675", "0.05961"],
    ["LinearSVC", "400,000", "0.9358", "0.8991", "0.9752", "0.07225"],
    ["Logistic Regression", "600,000", "0.9311", "0.8921", "0.9669", "0.07621"],
  ];
  tbl(s, rows, 0.75, 1.5, 11.8, { colW: [3.0, 1.7, 1.7, 1.7, 2.0, 1.7], fontSize: 11.5, rowH: 0.42 });
  card(s, 0.75, 5.5, 11.8, 1.35, "F7F9FC");
  s.addText("Reading this table", { x: 1.0, y: 5.62, w: 11.3, h: 0.3, fontSize: 14, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  s.addText("The three tree-based rows are effectively tied at the top; the linear models fail on false alarm rate, not on detection. LinearSVC and Logistic Regression both detect over 96 % of attacks — and would disrupt more than 7 % of benign traffic doing it. In an IDS that is tolerable. Inline, it is an outage.", {
    x: 1.0, y: 5.95, w: 11.3, h: 0.8, fontSize: 12, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addNotes("Binary is the easy task and the table shows it — three models are essentially tied. The interesting column is the last one. The linear models are not failing to detect attacks; they detect over ninety-six percent. They fail on false alarms, which is precisely the metric most papers do not report.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 18 · MULTICLASS RESULTS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Results — 15-class attack identification", "The harder task: not just \"is this an attack\" but \"which attack\"");
  const rows = [
    [H("Model"), H("Train n"), H("Accuracy"), H("Macro-F1"), H("Detection rate"), H("False alarm rate")],
    [{ text: "Soft-voting ensemble", options: { bold: true, color: GREEN } },
     { text: "prefit", options: { bold: true, color: GREEN } },
     { text: "0.9984", options: { bold: true, color: GREEN } },
     { text: "0.8814", options: { bold: true, color: GREEN } },
     { text: "0.9995", options: { bold: true, color: GREEN } },
     { text: "0.00135", options: { bold: true, color: GREEN } }],
    ["XGBoost", "400,000", "0.9985", "0.8689", "0.9997", "0.00129"],
    ["Random Forest", "400,000", "0.9980", "0.8058", "0.9980", "0.00155"],
    ["MLP", "150,001", "0.9768", "0.5390", "0.9051", "0.00809"],
    ["LinearSVC", "50,005", "0.9401", "0.5158", "0.9897", "0.06427"],
    ["SVC (RBF)", "15,007", "0.8190", "0.4192", "0.9942", "0.20910"],
    [{ text: "Logistic Regression", options: { color: RED } },
     { text: "250,002", options: { color: RED } },
     { text: "0.7958", options: { color: RED } },
     { text: "0.3955", options: { color: RED } },
     { text: "0.9979", options: { color: RED } },
     { text: "0.23901", options: { color: RED } }],
  ];
  tbl(s, rows, 0.75, 1.5, 11.8, { colW: [3.0, 1.7, 1.7, 1.7, 2.0, 1.7], fontSize: 11.5, rowH: 0.42 });
  stat(s, 0.75, 5.45, 3.7, "0.8814", "ensemble macro-F1 — the headline result", GREEN);
  stat(s, 4.8, 5.45, 3.7, "+0.0125", "ensemble gain over XGBoost alone");
  stat(s, 8.85, 5.45, 3.7, "0.135 %", "false alarm rate at that operating point", GREEN);
  s.addNotes("This is the headline table. The ensemble is the best multiclass model at macro-F1 0.8814 — the charter predicted that outcome and the experiment produced it. Note the gap between accuracy and macro-F1 for XGBoost: 0.9985 versus 0.8689. That gap is the class-imbalance problem made visible, and it is why I do not lead with accuracy.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 19 · MODEL COMPARISON CHART
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Model comparison — security-relevant metrics only", "Accuracy deliberately excluded from this chart");
  const cats = ["Ensemble", "XGBoost", "Random Forest", "MLP", "LinearSVC", "SVC-RBF", "Logistic Reg."];
  s.addChart(pres.ChartType.bar, [
    { name: "Macro-F1", labels: cats, values: [0.8814, 0.8689, 0.8058, 0.5390, 0.5158, 0.4192, 0.3955] },
    { name: "Detection rate", labels: cats, values: [0.9995, 0.9997, 0.9980, 0.9051, 0.9897, 0.9942, 0.9979] },
  ], {
    x: 0.6, y: 1.4, w: 8.5, h: 5.2,
    barDir: "col", barGrouping: "clustered",
    chartColors: [NAVY, "7FA8D9"],
    showTitle: true, title: "15-class task — macro-F1 vs detection rate",
    titleFontSize: 13, titleColor: NAVY, titleFontFace: BODY,
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 8,
    dataLabelFormatCode: "0.000", dataLabelColor: "37414F",
    catAxisLabelColor: "37414F", valAxisLabelColor: "37414F",
    catAxisLabelFontSize: 10, valAxisLabelFontSize: 10,
    valAxisMaxVal: 1.15, valAxisMinVal: 0,
    valGridLine: { color: "E8ECF2", size: 1 }, catGridLine: { style: "none" },
    showLegend: true, legendPos: "t", legendFontSize: 10,
  });
  card(s, 9.35, 1.5, 3.25, 5.0, "F7F9FC");
  s.addText("What the gap shows", { x: 9.6, y: 1.68, w: 2.8, h: 0.35, fontSize: 15, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  s.addText("Detection rate is high for every model — even Logistic Regression catches 99.8 % of attacks.\n\nMacro-F1 separates them, because it asks whether the model can also name the attack correctly, and weights the rare classes equally.\n\nA model can look excellent on one axis and be unusable on the other.", {
    x: 9.6, y: 2.12, w: 2.75, h: 4.0, fontSize: 11.5, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addNotes("Two bars per model. Detection rate — the pale bar — is high everywhere, because separating attack from benign is easy on this dataset. Macro-F1 is what separates the models, because it asks the harder question and weights rare classes equally.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 20 · CONFUSION MATRIX
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Confusion matrix — soft-voting ensemble", "Row-normalised: for each true class, where its flows actually went");
  s.addImage({ path: path.join(FIG, "03_confusion_multiclass_ensemble.png"), x: 0.6, y: 1.3, w: 8.3, h: 5.5, sizing: { type: "contain", w: 8.3, h: 5.5 } });
  card(s, 9.15, 1.45, 3.45, 4.9, "FFF6E8");
  s.addText("The error budget", { x: 9.4, y: 1.62, w: 3.0, h: 0.35, fontSize: 15, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  bullets(s, [
    "Web Brute Force ↔ XSS dominates: 98 of 441 Brute Force flows predicted XSS; 115 of 196 XSS flows predicted Brute Force",
    "Bot precision 0.6386 — 326 benign flows pulled into the Bot class",
    "Every other class sits above 0.97 F1",
    "The two weak classes are exactly the two the literature proves are broken in the source data",
  ], 9.4, 2.05, 3.0, 4.1, 11);
  s.addNotes("Almost the entire error budget sits in two cells: brute force confused with XSS and the reverse. I did not know that would happen when I started. It turns out Engelen and colleagues proved in 2021 that both classes consist largely of flows with no forward payload — meaning the two classes are genuinely indistinguishable at flow level in this data. My confusion matrix reproduces their finding from a completely different direction.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 21 · PER-CLASS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Per-class results — soft-voting ensemble", "Aggregate metrics hide this table; a dissertation should not");
  const rows = [
    [H("Class"), H("Precision"), H("Recall"), H("F1"), H("Test flows")],
    ["BENIGN", "0.9999", "0.9986", "0.9993", "621,676"],
    ["DoS Hulk", "0.9975", "0.9996", "0.9985", "51,854"],
    ["DDoS", "0.9994", "0.9995", "0.9994", "38,404"],
    ["PortScan", "0.9888", "0.9994", "0.9940", "27,208"],
    ["DoS GoldenEye", "0.9884", "0.9951", "0.9918", "3,085"],
    ["FTP-Patator", "0.9994", "0.9955", "0.9975", "1,779"],
    ["DoS slowloris", "0.9853", "0.9950", "0.9901", "1,612"],
    ["DoS Slowhttptest", "0.9675", "0.9879", "0.9776", "1,569"],
    ["SSH-Patator", "1.0000", "0.9969", "0.9984", "966"],
    [{ text: "Bot", options: { color: AMBER } }, { text: "0.6386", options: { color: AMBER } }, { text: "0.9863", options: { color: AMBER } }, { text: "0.7752", options: { color: AMBER } }, { text: "584", options: { color: AMBER } }],
    [{ text: "Web Attack – Brute Force", options: { color: AMBER } }, { text: "0.7386", options: { color: AMBER } }, { text: "0.7687", options: { color: AMBER } }, { text: "0.7533", options: { color: AMBER } }, { text: "441", options: { color: AMBER } }],
    [{ text: "Web Attack – XSS", options: { color: RED } }, { text: "0.4222", options: { color: RED } }, { text: "0.3878", options: { color: RED } }, { text: "0.4043", options: { color: RED } }, { text: "196", options: { color: RED } }],
    [{ text: "Infiltration *", options: { color: GREY } }, { text: "1.0000", options: { color: GREY } }, { text: "0.7273", options: { color: GREY } }, { text: "0.8421", options: { color: GREY } }, { text: "11", options: { color: GREY } }],
    [{ text: "Web Attack – SQL Injection *", options: { color: GREY } }, { text: "1.0000", options: { color: GREY } }, { text: "0.3333", options: { color: GREY } }, { text: "0.5000", options: { color: GREY } }, { text: "6", options: { color: GREY } }],
    [{ text: "Heartbleed *", options: { color: GREY } }, { text: "1.0000", options: { color: GREY } }, { text: "1.0000", options: { color: GREY } }, { text: "1.0000", options: { color: GREY } }, { text: "3", options: { color: GREY } }],
  ];
  tbl(s, rows, 0.75, 1.45, 11.8, { colW: [4.2, 1.9, 1.9, 1.9, 1.9], fontSize: 10.5, rowH: 0.3 });
  s.addText("* Fewer than 12 test flows. A single flow moves these F1 scores by 0.1–0.3 — reported for completeness, described as anecdotal, never quoted as evidence.", {
    x: 0.75, y: 6.55, w: 11.8, h: 0.4, fontSize: 11.5, italic: true, color: RED, fontFace: BODY, margin: 0,
  });
  s.addNotes("If an examiner tries the trap question — you got F1 of 1.0 on Heartbleed, that is perfect detection — the answer is on this slide. Three test flows. I mark those rows explicitly and describe them as anecdotal, because that is what they are.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 22 · ROC & PR
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("ROC and Precision-Recall curves", "Under this imbalance, PR-AUC is the honest curve — ROC flatters every model");
  s.addImage({ path: path.join(FIG, "04_roc_curves_multiclass.png"), x: 0.6, y: 1.4, w: 5.8, h: 4.6, sizing: { type: "contain", w: 5.8, h: 4.6 } });
  s.addImage({ path: path.join(FIG, "05_pr_curves_multiclass.png"), x: 6.75, y: 1.4, w: 5.8, h: 4.6, sizing: { type: "contain", w: 5.8, h: 4.6 } });
  s.addShape(pres.ShapeType.roundRect, { x: 0.75, y: 6.15, w: 11.8, h: 0.82, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText("ROC-AUC reaches 1.0000 for XGBoost — but its false-positive-rate axis has a 621,676-flow denominator, so it looks excellent for almost any model. Davis & Goadrich (ICML 2006) is the reason PR-AUC is reported alongside it.", {
    x: 1.0, y: 6.28, w: 11.3, h: 0.6, fontSize: 12.5, color: WHITE, italic: true, fontFace: BODY, margin: 0,
  });
  s.addNotes("Both curves are shown deliberately. ROC-AUC of 1.0000 sounds impressive and means very little here, because the false positive rate is divided by six hundred thousand benign flows. Precision-recall is the curve that reveals differences under this level of imbalance.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 23 · THRESHOLD SWEEP
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Choosing the operating point, not accepting it", "Contribution 1, part one: the threshold is a design decision with a stated budget");
  s.addImage({ path: path.join(FIG, "09_threshold_sweep_multiclass.png"), x: 0.6, y: 1.35, w: 8.2, h: 5.3, sizing: { type: "contain", w: 8.2, h: 5.3 } });
  card(s, 9.1, 1.5, 3.5, 4.9, "F7F9FC");
  s.addText("The rule", { x: 9.35, y: 1.66, w: 3.0, h: 0.35, fontSize: 15, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  s.addText("Maximise detection rate subject to false alarm rate ≤ 1 %.", {
    x: 9.35, y: 2.05, w: 3.0, h: 0.6, fontSize: 12.5, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addText("Chosen point", { x: 9.35, y: 2.75, w: 3.0, h: 0.3, fontSize: 13, bold: true, color: GREEN, fontFace: HEAD, margin: 0 });
  s.addText("threshold = 0.38\nDR = 0.9999\nFAR = 0.00897", {
    x: 9.35, y: 3.08, w: 3.0, h: 0.9, fontSize: 13, color: NAVY, bold: true, fontFace: BODY, margin: 0,
  });
  s.addText("An argmax classifier has exactly one operating point. An IPS should choose its own, against a budget the operator states in advance.", {
    x: 9.35, y: 4.15, w: 3.0, h: 1.4, fontSize: 11.5, italic: true, color: GREY, fontFace: BODY, margin: 0,
  });
  s.addNotes("Most published work implicitly accepts whatever operating point argmax gives. I sweep the threshold, plot detection rate against false alarm rate, and pick the point that maximises detection subject to a one percent false-alarm budget. The budget is an operator decision; the model just has to expose the curve.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 24 · PREVENTION ENGINE
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("The prevention engine — three outcomes, not two", "Contribution 1, part two: the system is allowed to decline to decide");
  card(s, 0.75, 1.45, 5.7, 2.35, "F7F9FC");
  s.addText("Two thresholds, two different questions", { x: 1.0, y: 1.6, w: 5.2, h: 0.32, fontSize: 14, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  s.addText([
    { text: "① allow_threshold acts on P(attack)\n", options: { bold: true, fontSize: 12, color: NAVY } },
    { text: "     Is this an attack at all? — the operating point above.\n\n", options: { fontSize: 11.5, color: "37414F" } },
    { text: "② block_threshold acts on class confidence\n", options: { bold: true, fontSize: 12, color: NAVY } },
    { text: "     Do we know WHICH attack, well enough to enforce automatically? (≥ 0.90)", options: { fontSize: 11.5, color: "37414F" } },
  ], { x: 1.0, y: 1.98, w: 5.25, h: 1.7, fontFace: BODY, lineSpacing: 15, margin: 0 });

  const acts = [
    ["ALLOW", "82.22 %", GREEN],
    ["ALERT + rate-limit", "3.48 %", AMBER],
    ["BLOCK", "12.69 %", RED],
    ["UNCERTAIN → human review", "1.62 %", GREY],
  ];
  acts.forEach((a, i) => {
    const y = 1.5 + i * 0.6;
    card(s, 6.75, y, 5.8, 0.5);
    s.addText(a[0], { x: 7.0, y, w: 3.9, h: 0.5, fontSize: 13, bold: true, color: a[2], valign: "middle", fontFace: BODY, margin: 0 });
    s.addText(a[1], { x: 10.9, y, w: 1.4, h: 0.5, fontSize: 13, bold: true, color: NAVY, align: "right", valign: "middle", fontFace: BODY, margin: 0 });
  });

  s.addText("Measured on all 749,394 test flows", { x: 0.75, y: 4.1, w: 11.8, h: 0.3, fontSize: 13, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  stat(s, 0.75, 4.5, 2.85, "94.61 %", "of attack flows blocked or alerted", GREEN);
  stat(s, 3.75, 4.5, 2.85, "0.0149 %", "of attacks missed entirely", GREEN);
  stat(s, 6.75, 4.5, 2.85, "0.0486 %", "of benign traffic disrupted", GREEN);
  stat(s, 9.75, 4.5, 2.80, "1.62 %", "sent to analyst review — the cost", AMBER);

  s.addShape(pres.ShapeType.roundRect, { x: 0.75, y: 6.05, w: 11.8, h: 0.85, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText("The trade in one sentence: reviewing 1.62 % of traffic reduces missed attacks to 1 in 6,700 and benign disruption to 1 in 2,060. Both error types improve — the two-outcome configuration was worse on both.", {
    x: 1.0, y: 6.18, w: 11.3, h: 0.6, fontSize: 12.5, color: WHITE, italic: true, fontFace: BODY, margin: 0,
  });
  s.addNotes("This is the core contribution. A flow can be confidently an attack while the model is unsure which attack — that flow should be reviewed, not actioned under the wrong policy. And I want to be precise about the last line: I measured the two-outcome configuration too, and it was worse on both error types. Declining to decide is not a compromise here; it strictly dominates.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 25 · LATENCY
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Inline latency — measured, not asserted", "An inline device adds its inference time to every packet's round trip");
  const rows = [
    [H("Task"), H("Median"), H("p95"), H("p99"), H("Batch throughput"), H("Meets 1 ms budget")],
    ["15-class (XGBoost)", "0.432 ms", "0.676 ms", "0.886 ms", "112,054 flows/s",
     { text: "YES", options: { bold: true, color: GREEN } }],
    ["Binary (XGBoost)", "0.220 ms", "0.336 ms", "0.474 ms", "1,463,099 flows/s",
     { text: "YES", options: { bold: true, color: GREEN } }],
  ];
  tbl(s, rows, 0.75, 1.55, 11.8, { colW: [2.9, 1.7, 1.7, 1.7, 2.3, 1.5], fontSize: 12, rowH: 0.5 });
  card(s, 0.75, 3.5, 5.7, 2.9, "F7F9FC");
  s.addText("How it was measured", { x: 1.0, y: 3.65, w: 5.2, h: 0.32, fontSize: 15, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  bullets(s, [
    "Single-sample inference, one flow at a time — the realistic inline case",
    "100 untimed warm-up calls first, so allocation and JIT effects do not contaminate the measurement",
    "1,500 timed calls; median, p95, p99 and max all reported",
    "Batch throughput measured separately — that is the offline-analysis number",
  ], 1.0, 4.05, 5.2, 2.2, 11.5);
  card(s, 6.75, 3.5, 5.8, 2.9, "EDF7F1");
  s.addText("Why XGBoost makes this possible", { x: 7.0, y: 3.65, w: 5.3, h: 0.32, fontSize: 15, bold: true, color: GREEN, fontFace: HEAD, margin: 0 });
  s.addText("Inference is a fixed number of depth-6 tree traversals — a few hundred comparisons, with no matrix multiplication and no GPU.\n\nThis is also why TreeSHAP is affordable per flow: exact Shapley values in polynomial time, which is what makes explanation an operational feature rather than an offline curiosity.", {
    x: 7.0, y: 4.05, w: 5.3, h: 2.2, fontSize: 12, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addNotes("The p99 is the number that matters for an inline device, not the mean — the tail is what users feel. 0.886 milliseconds at the 99th percentile, inside the one millisecond budget I set in the threat model before running anything.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 26 · SHAP
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Explainability inside the enforcement path", "Contribution 2: the analyst can answer \"why was this blocked?\" without the model");
  s.addImage({ path: path.join(FIG, "07_shap_summary.png"), x: 0.6, y: 1.35, w: 7.1, h: 5.2, sizing: { type: "contain", w: 7.1, h: 5.2 } });
  card(s, 8.0, 1.45, 4.55, 2.5, "F7F9FC");
  s.addText("Top global features (mean |SHAP|)", { x: 8.25, y: 1.6, w: 4.1, h: 0.3, fontSize: 13.5, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  bullets(s, [
    "Destination Port — 0.979",
    "Init_Win_bytes_backward — 0.651",
    "Init_Win_bytes_forward — 0.413",
    "Flow IAT Min — 0.380",
    "Flow Duration — 0.371",
  ], 8.25, 1.98, 4.05, 1.85, 11.5);
  card(s, 8.0, 4.12, 4.55, 2.45, "EDF7F1");
  s.addText("What the analyst actually sees", { x: 8.25, y: 4.27, w: 4.1, h: 0.3, fontSize: 13.5, bold: true, color: GREEN, fontFace: HEAD, margin: 0 });
  s.addText("\"Classified as DoS Hulk with confidence 1.00. Main contributing features: PSH Flag Count (−3.95), ACK Flag Count (−2.11), Flow Duration (+1.12), Bwd Packets/s (+1.07).\"\n\nWritten to reports/decision_log.jsonl — append-only, one JSON record per decision.", {
    x: 8.25, y: 4.62, w: 4.05, h: 1.85, fontSize: 11, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addNotes("These feature rankings match published CICIDS2017 analyses, which is a good sign the model learned traffic structure rather than an artefact. The distinction from most XAI-for-IDS papers is that this is not a figure produced after the fact — the attribution is computed at decision time and stored in the audit log next to the action.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 27 · SECTION 4
// ═══════════════════════════════════════════════════════════════════════════
section("PART 04", "The Context", "How the results stand against published work — and what they cannot claim.");

// ═══════════════════════════════════════════════════════════════════════════
// 28 · COMPARISON WITH PUBLISHED WORK
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Comparison with published work on CICIDS2017", "Like-for-like where possible; caveats stated where not");
  const rows = [
    [H("Source"), H("Model"), H("Metric reported"), H("Value")],
    ["Sharafaldin et al., ICISSP 2018\n(the dataset's own benchmark)", "ID3", "aggregated F1", "0.98"],
    ["Sharafaldin et al., ICISSP 2018", "Random Forest", "aggregated F1", "0.97"],
    ["Comparative benchmark,\nPreprints.org, Dec 2024", "XGBoost", "accuracy / macro-F1", "0.9984 / 0.83"],
    [{ text: "This work", options: { bold: true, color: GREEN } },
     { text: "XGBoost", options: { bold: true, color: GREEN } },
     { text: "accuracy / macro-F1", options: { bold: true, color: GREEN } },
     { text: "0.9985 / 0.8689", options: { bold: true, color: GREEN } }],
    [{ text: "This work", options: { bold: true, color: GREEN } },
     { text: "Soft-voting ensemble", options: { bold: true, color: GREEN } },
     { text: "accuracy / macro-F1", options: { bold: true, color: GREEN } },
     { text: "0.9984 / 0.8814", options: { bold: true, color: GREEN } }],
  ];
  tbl(s, rows, 0.75, 1.5, 11.8, { colW: [4.3, 2.6, 2.7, 2.2], fontSize: 11.5, rowH: 0.55 });
  card(s, 0.75, 4.75, 5.7, 2.0, "EDF7F1");
  s.addText("Where we stand", { x: 1.0, y: 4.9, w: 5.2, h: 0.3, fontSize: 14, bold: true, color: GREEN, fontFace: HEAD, margin: 0 });
  s.addText("Our XGBoost matches the 2024 benchmark on accuracy (0.9985 vs 0.9984) with a macro-F1 higher by +0.039; the ensemble adds a further +0.013. The accuracy agreement is a useful sanity check that the pipeline is not producing anomalous results.", {
    x: 1.0, y: 5.25, w: 5.2, h: 1.35, fontSize: 11.5, color: "37414F", fontFace: BODY, margin: 0,
  });
  card(s, 6.75, 4.75, 5.8, 2.0, "FFF6E8");
  s.addText("The caveat we state openly", { x: 7.0, y: 4.9, w: 5.3, h: 0.3, fontSize: 14, bold: true, color: AMBER, fontFace: HEAD, margin: 0 });
  s.addText("Our weighted F1 of 0.9985 appears to beat the dataset authors' 0.97 — it does not mean anything. Weighted F1 is dominated by BENIGN at 83 % of the corpus. Studies also differ in preprocessing, so a few points of macro-F1 is not proof of a better method. That is why the next slide compares per class.", {
    x: 7.0, y: 5.25, w: 5.3, h: 1.35, fontSize: 11.5, color: "37414F", fontFace: BODY, margin: 0,
  });
  s.addNotes("I want to draw attention to the right-hand box because it is the intellectually honest part. My weighted F1 looks like it beats the dataset authors. It does not mean anything — weighted F1 is dominated by the benign class. The comparison that actually carries information is per-class, which is the next slide.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 29 · PER-CLASS COMPARISON
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Per-class comparison — the honest benchmark",
    "Engelen et al. (WTMC 2021) Random Forest on the original CICIDS2017 CSVs, vs our ensemble on the same published data");
  const rows = [
    [H("Class"), H("Engelen RF — F1"), H("IPS-ML ensemble — F1"), H("Δ"), H("Test flows (ours)")],
    [{ text: "Web Attack – SQL Injection", options: { bold: true } }, "0.11", { text: "0.5000", options: { bold: true, color: GREEN } }, { text: "+0.39", options: { bold: true, color: GREEN } }, "6"],
    [{ text: "Heartbleed", options: { bold: true } }, "0.77", { text: "1.0000", options: { bold: true, color: GREEN } }, { text: "+0.23", options: { bold: true, color: GREEN } }, "3"],
    [{ text: "Web Attack – XSS", options: { bold: true } }, "0.18", { text: "0.4043", options: { bold: true, color: GREEN } }, { text: "+0.224", options: { bold: true, color: GREEN } }, "196"],
    [{ text: "Bot", options: { bold: true } }, "0.60", { text: "0.7752", options: { bold: true, color: GREEN } }, { text: "+0.175", options: { bold: true, color: GREEN } }, "584"],
    ["Infiltration", "0.81", "0.8421", { text: "+0.032", options: { color: GREEN } }, "11"],
    ["Web Attack – Brute Force", "0.77", "0.7533", { text: "−0.017", options: { color: RED } }, "441"],
    ["DoS Hulk / DDoS / PortScan / Patators", "0.99", "0.994 – 0.999", "≈ 0", "> 900 each"],
  ];
  tbl(s, rows, 0.75, 1.6, 11.8, { colW: [4.4, 2.4, 2.6, 1.4, 1.4], fontSize: 11.5, rowH: 0.42 });
  card(s, 0.75, 5.0, 11.8, 1.75, "F7F9FC");
  s.addText("Reading the comparison", { x: 1.0, y: 5.15, w: 11.3, h: 0.3, fontSize: 14, bold: true, color: NAVY, fontFace: HEAD, margin: 0 });
  bullets(s, [
    "On the easy majority classes the two systems are indistinguishable — that is expected and is not a contribution.",
    "The gains concentrate in the rare, hard classes, which is the measurable effect of class weighting plus ensembling — no synthetic data was used.",
    "Bot shows the trade deliberately: Engelen's RF has precision 0.92 and recall 0.45 — it misses more than half of all botnet flows. Ours has precision 0.64 and recall 0.99. For an IPS that is the correct direction, and it is why low-confidence decisions go to review rather than to a block rule.",
  ], 1.0, 5.5, 11.3, 1.2, 11.5);
  s.addNotes("This is the comparison I would defend hardest. Both systems are measured on the same published CSVs. Where the classes are easy we are identical. Where the classes are rare, we are substantially better — without synthetic data. And the Bot row shows a deliberate design choice rather than an accident: I would rather catch ninety-nine percent of botnet traffic and review some false positives than catch forty-five percent cleanly.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 30 · DEVIATIONS & LIMITATIONS
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Deviations and limitations", "Stated plainly — an examiner should not have to find these");
  s.addText("Red — limits a claim", { x: 0.75, y: 1.42, w: 5.7, h: 0.3, fontSize: 13, bold: true, color: RED, fontFace: BODY, margin: 0 });
  const red = [
    ["No hyper-parameter tuning", "All models use fixed defaults; RandomizedSearchCV was not run. The reported macro-F1 of 0.8814 is therefore an untuned result — and still exceeds the published 0.83."],
    ["No cross-validation", "A single stratified 70/30 hold-out, so no confidence intervals. With 749,394 test flows the aggregate variance is small, but the rare classes have no statistical power."],
    ["No cross-dataset validation", "NSL-KDD is scripted but not executed, so the generalisation claim in the research gap remains an objective, not a result."],
  ];
  red.forEach((r, i) => {
    const y = 1.78 + i * 1.24;
    card(s, 0.75, y, 5.7, 1.08, "FFF0EE");
    s.addText(r[0], { x: 1.0, y: y + 0.1, w: 5.2, h: 0.28, fontSize: 13, bold: true, color: RED, fontFace: HEAD, margin: 0 });
    s.addText(r[1], { x: 1.0, y: y + 0.4, w: 5.2, h: 0.62, fontSize: 10.5, color: "37414F", fontFace: BODY, margin: 0 });
  });

  s.addText("Amber — disclosed, does not invalidate", { x: 6.75, y: 1.42, w: 5.8, h: 0.3, fontSize: 13, bold: true, color: AMBER, fontFace: BODY, margin: 0 });
  const amber = [
    ["Per-model training budgets", "Capped by a two-core, time-limited environment. Every model is still evaluated on the identical full test set, and n_train is printed in every table."],
    ["Reduced model capacity", "A \"lite\" compute profile: RF 60 trees, XGBoost 100 rounds at depth 6. Absolute scores are lower bounds, not tuned optima."],
    ["Dataset artefacts", "CICIDS2017 contains 25.9 % TCP appendices and label errors documented by Engelen et al. These set a ceiling no model on these CSVs can exceed."],
  ];
  amber.forEach((r, i) => {
    const y = 1.78 + i * 1.24;
    card(s, 6.75, y, 5.8, 1.08, "FFF6E8");
    s.addText(r[0], { x: 7.0, y: y + 0.1, w: 5.3, h: 0.28, fontSize: 13, bold: true, color: "9C6B00", fontFace: HEAD, margin: 0 });
    s.addText(r[1], { x: 7.0, y: y + 0.4, w: 5.3, h: 0.62, fontSize: 10.5, color: "37414F", fontFace: BODY, margin: 0 });
  });
  s.addShape(pres.ShapeType.roundRect, { x: 0.75, y: 5.6, w: 11.8, h: 1.15, rectRadius: 0.06, fill: { color: NAVY }, line: { color: NAVY } });
  s.addText("Both red items are compute-bound, not design-bound. Each is one command away on adequate hardware, and the full deviation register — 13 entries with impact ratings — is in research/deviation.md.", {
    x: 1.0, y: 5.78, w: 11.3, h: 0.8, fontSize: 13, color: WHITE, italic: true, fontFace: BODY, valign: "middle", margin: 0,
  });
  s.addNotes("I would rather present these myself than have them found. The two red items are compute limitations, not design flaws, and both are a single command away once the pipeline runs on stronger hardware. There is a full thirteen-entry deviation register in the repository.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 31 · CONCLUSION
// ═══════════════════════════════════════════════════════════════════════════
{
  slideNo += 1;
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addShape(pres.ShapeType.ellipse, { x: 10.8, y: -1.8, w: 5.6, h: 5.6, fill: { color: NAVY2 }, line: { color: NAVY2 } });
  s.addText("Conclusion", { x: 0.85, y: 0.7, w: 9, h: 0.8, fontSize: 38, bold: true, color: WHITE, fontFace: HEAD, margin: 0 });
  s.addText("What this dissertation establishes", { x: 0.85, y: 1.5, w: 9, h: 0.4, fontSize: 15, color: AMBER, italic: true, fontFace: BODY, margin: 0 });

  const items = [
    ["A soft-voting ensemble reaches macro-F1 0.8814 on 15-class CICIDS2017", "with a false alarm rate of 0.135 %, on 749,394 held-out flows"],
    ["This exceeds the macro-F1 of 0.83 published for XGBoost at comparable accuracy", "and improves per-class F1 on the rare classes over the Random Forest baseline on the same data"],
    ["A confidence-aware action policy reduces missed attacks to 0.0149 %", "and benign disruption to 0.0486 %, at a review cost of 1.62 % of traffic"],
    ["The system meets a sub-millisecond inline budget", "median 0.432 ms, p99 0.886 ms per flow on two commodity cores"],
    ["Every number is reproducible and was independently re-verified", "one command, fixed seed, 29 unit tests, 0 mismatches across 14 model records"],
  ];
  items.forEach((it, i) => {
    const y = 2.15 + i * 0.92;
    s.addShape(pres.ShapeType.roundRect, { x: 0.85, y, w: 11.6, h: 0.8, rectRadius: 0.05, fill: { color: "1A2E58" }, line: { color: "254276", width: 0.75 } });
    chip(s, 1.08, y + 0.23, String(i + 1), AMBER);
    s.addText(it[0], { x: 1.62, y: y + 0.08, w: 10.6, h: 0.34, fontSize: 14, bold: true, color: WHITE, fontFace: BODY, margin: 0 });
    s.addText(it[1], { x: 1.62, y: y + 0.42, w: 10.6, h: 0.32, fontSize: 11.5, color: ICE, fontFace: BODY, margin: 0 });
  });
  s.addNotes("Five claims, each with evidence in the repository. I would emphasise the last one: the contribution is not only the number, it is that the number can be regenerated by anyone with the code and the dataset.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 32 · FUTURE WORK
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("Future work", "Ordered by cost, not by ambition");
  const items = [
    ["1", "Hyper-parameter optimisation", "RandomizedSearchCV with StratifiedKFold(5) scoring on f1_macro. The single clearest improvement available, and the current result is untuned.", GREEN],
    ["2", "Repeated splits and cross-validation", "Confidence intervals on every reported metric, which the current single hold-out cannot provide.", GREEN],
    ["3", "Cross-dataset validation on NSL-KDD and UNSW-NB15", "Train on one, test on the other. Already scripted; needs only the download.", NAVY2],
    ["4", "Re-run on the corrected CICIDS2017", "Engelen et al. published a regenerated, relabelled version. Comparing our pipeline across both would separate model quality from dataset artefacts.", NAVY2],
    ["5", "Adversarial robustness", "Can an attacker pad packets to shift features across the boundary? The current threat model excludes a white-box adversary; this would test that boundary.", AMBER],
    ["6", "Sequence models for botnet beaconing", "Periodicity spans many flows, so per-flow features capture it weakly — a known limitation of the current representation.", AMBER],
  ];
  items.forEach((it, i) => {
    const y = 1.45 + i * 0.88;
    card(s, 0.75, y, 11.8, 0.76);
    chip(s, 1.0, y + 0.21, it[0], it[3]);
    s.addText(it[1], { x: 1.58, y: y + 0.06, w: 3.6, h: 0.64, fontSize: 13, bold: true, color: NAVY, fontFace: HEAD, valign: "middle", margin: 0 });
    s.addText(it[2], { x: 5.25, y: y + 0.06, w: 7.1, h: 0.64, fontSize: 10.5, color: "37414F", fontFace: BODY, valign: "middle", margin: 0 });
  });
  s.addNotes("Items one and two are the honest answer to the two red limitations, and both are compute, not research. Item four is the one I find most interesting — running the same pipeline on the corrected dataset would separate how much of our per-class performance is model quality and how much is dataset artefact.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 33 · REFERENCES
// ═══════════════════════════════════════════════════════════════════════════
{
  const s = content("References", "Works whose reported figures are quoted in this presentation are marked ★");
  const refs = [
    "★ I. Sharafaldin, A. H. Lashkari, A. A. Ghorbani, \"Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization,\" ICISSP, 2018, pp. 108–116.",
    "★ G. Engelen, V. Rimmer, W. Joosen, \"Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study,\" IEEE Security & Privacy Workshops (WTMC), 2021.",
    "★ \"Comparative Performance Evaluation of Machine Learning Algorithms for Cyber Intrusion Detection,\" Preprints.org, December 2024, doi:10.20944/preprints202412.0497.v1.",
    "T. Chen, C. Guestrin, \"XGBoost: A Scalable Tree Boosting System,\" KDD, 2016, pp. 785–794.",
    "N. V. Chawla, K. W. Bowyer, L. O. Hall, W. P. Kegelmeyer, \"SMOTE: Synthetic Minority Over-sampling Technique,\" JAIR, vol. 16, 2002, pp. 321–357.",
    "S. M. Lundberg, S.-I. Lee, \"A Unified Approach to Interpreting Model Predictions,\" NeurIPS, 2017.",
    "R. Sommer, V. Paxson, \"Outside the Closed World: On Using Machine Learning for Network Intrusion Detection,\" IEEE S&P, 2010.",
    "M. Tavallaee, E. Bagheri, W. Lu, A. A. Ghorbani, \"A Detailed Analysis of the KDD CUP 99 Data Set,\" IEEE CISDA, 2009.",
    "H.-J. Liao, C.-H. R. Lin, Y.-C. Lin, K.-Y. Tung, \"Intrusion Detection System: A Comprehensive Review,\" J. Network and Computer Applications, vol. 36, no. 1, 2013, pp. 16–24.",
    "J. Davis, M. Goadrich, \"The Relationship Between Precision-Recall and ROC Curves,\" ICML, 2006.",
  ];
  s.addText(refs.map((r, i) => ({ text: r, options: { breakLine: i !== refs.length - 1 } })), {
    x: 0.8, y: 1.5, w: 11.7, h: 5.2, fontSize: 11, color: "24303F", fontFace: BODY,
    paraSpaceAfter: 7, lineSpacing: 14, margin: 0,
  });
  s.addNotes("The three starred references are the ones whose numbers appear in my comparison tables. I retrieved and read those figures directly rather than quoting them second-hand.");
}

// ═══════════════════════════════════════════════════════════════════════════
// 34 · THANK YOU
// ═══════════════════════════════════════════════════════════════════════════
{
  slideNo += 1;
  const s = pres.addSlide();
  s.background = { color: NAVY };
  s.addShape(pres.ShapeType.ellipse, { x: -1.6, y: 4.4, w: 4.6, h: 4.6, fill: { color: NAVY2 }, line: { color: NAVY2 } });
  s.addShape(pres.ShapeType.ellipse, { x: 10.9, y: -1.6, w: 5.0, h: 5.0, fill: { color: NAVY2 }, line: { color: NAVY2 } });
  s.addText("Thank you", { x: 0.9, y: 2.35, w: 9, h: 1.0, fontSize: 46, bold: true, color: WHITE, fontFace: HEAD, margin: 0 });
  s.addText("Questions and discussion", { x: 0.9, y: 3.4, w: 9, h: 0.5, fontSize: 20, color: AMBER, fontFace: BODY, margin: 0 });
  s.addText("Md Humayun  ·  M.Tech CSE (Information Security & Privacy)  ·  SVNIT Surat", {
    x: 0.9, y: 4.3, w: 10, h: 0.35, fontSize: 13, color: ICE, fontFace: BODY, margin: 0,
  });
  s.addText("Repository: code, RESULTS.md, 33 figures, decision audit log, deviation register — everything reproducible with one command.", {
    x: 0.9, y: 4.72, w: 10.5, h: 0.4, fontSize: 12, color: "8FA3C4", italic: true, fontFace: BODY, margin: 0,
  });
  s.addNotes("Thank you. I am happy to take questions — and if it is useful I can run a single flow through the live prediction script to show the decision and its explanation.");
}

pres.writeFile({ fileName: OUT }).then(() => console.log("Wrote " + OUT));
