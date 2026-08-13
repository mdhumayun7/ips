/**
 * IPS-ML / ShieldNet — Project Handbook generator.
 *
 * A complete, self-contained explanation of the project: the problem, the
 * concepts, the architecture, the data, the metrics, the results, the code
 * file by file, and a viva/interview question bank.
 *
 * Every number is read from the pipeline artefacts in reports/ or cited to a
 * specific publication. Nothing is estimated.
 *
 *   node docs/build_handbook.js
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  ImageRun, PageBreak, TableOfContents, Footer, Header, PageNumber,
  LevelFormat, convertInchesToTwip,
} = require("/tmp/deck/node_modules/docx");

const ROOT = process.env.IPSML_ROOT || "/sessions/nice-laughing-franklin/mnt/IPS_Project";
const FIG = path.join(ROOT, "reports", "figures");
const OUT = process.env.IPSML_HANDBOOK || path.join(ROOT, "docs", "IPS_ML_Project_Handbook.docx");

const NAVY = "12224A";
const GREY = "555555";
const RED = "B03A2E";
const GREEN = "1A7A4C";
const AMBER = "9C6B00";
const SERIF = "Cambria";
const SANS = "Calibri";
const MONO = "Courier New";
const TEXT_WIDTH = 8950;

const kids = [];
const push = (...p) => p.forEach((x) => kids.push(x));

function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1, spacing: { before: 320, after: 200 },
    pageBreakBefore: true,
    children: [new TextRun({ text, font: SERIF, size: 32, bold: true, color: NAVY })],
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2, spacing: { before: 280, after: 130 },
    children: [new TextRun({ text, font: SERIF, size: 25, bold: true, color: NAVY })],
  });
}
function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3, spacing: { before: 210, after: 100 },
    children: [new TextRun({ text, font: SERIF, size: 22, bold: true, color: "24303F" })],
  });
}
function p(text, o = {}) {
  return new Paragraph({
    spacing: { after: o.after === undefined ? 130 : o.after, line: 300 },
    alignment: o.align || AlignmentType.JUSTIFIED,
    children: [new TextRun({
      text, font: SANS, size: o.size || 22, italics: o.italics,
      bold: o.bold, color: o.color || "1A1A1A",
    })],
  });
}
function pr(runs, o = {}) {
  return new Paragraph({
    spacing: { after: o.after === undefined ? 130 : o.after, line: 300 },
    alignment: o.align || AlignmentType.JUSTIFIED,
    children: runs.map((r) => new TextRun({
      text: r.t, bold: r.b, italics: r.i, color: r.c || "1A1A1A",
      font: r.m ? MONO : SANS, size: o.size || 22,
    })),
  });
}
function bullet(text, level = 0) {
  return new Paragraph({
    numbering: { reference: "hb-bullets", level },
    spacing: { after: 80, line: 285 },
    children: [new TextRun({ text, font: SANS, size: 22 })],
  });
}
/** Bullet whose lead-in is bold, e.g. "Term — explanation". */
function bulletB(lead, rest, level = 0) {
  return new Paragraph({
    numbering: { reference: "hb-bullets", level },
    spacing: { after: 80, line: 285 },
    children: [
      new TextRun({ text: lead, font: SANS, size: 22, bold: true }),
      new TextRun({ text: rest, font: SANS, size: 22 }),
    ],
  });
}
function num(text) {
  return new Paragraph({
    numbering: { reference: "hb-nums", level: 0 },
    spacing: { after: 80, line: 285 },
    children: [new TextRun({ text, font: SANS, size: 22 })],
  });
}
function caption(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 60, after: 200 },
    children: [new TextRun({ text, font: SANS, size: 18, italics: true, color: GREY })],
  });
}
function figure(file, w, h, cap) {
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 150, after: 40 },
      children: [new ImageRun({
        data: fs.readFileSync(path.join(FIG, file)), type: "png",
        transformation: { width: w * 96, height: h * 96 },
      })],
    }),
    caption(cap),
  ];
}
function cell(text, o = {}) {
  return new TableCell({
    width: { size: o.w, type: WidthType.DXA },
    shading: o.fill ? { type: ShadingType.CLEAR, fill: o.fill, color: "auto" } : undefined,
    margins: { top: 55, bottom: 55, left: 85, right: 85 },
    children: [new Paragraph({
      alignment: o.align || AlignmentType.LEFT,
      spacing: { after: 0, line: 255 },
      children: [new TextRun({
        text: String(text), font: o.mono ? MONO : SANS, size: o.size || 18,
        bold: o.b, color: o.c || (o.head ? "FFFFFF" : "1A1A1A"),
      })],
    })],
  });
}
function table(widthsIn, rows, o = {}) {
  const raw = widthsIn.reduce((a, b) => a + b, 0);
  const widths = widthsIn.map((w) => Math.round((w / raw) * TEXT_WIDTH));
  widths[widths.length - 1] += TEXT_WIDTH - widths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: TEXT_WIDTH, type: WidthType.DXA },
    columnWidths: widths,
    borders: {
      top: { style: BorderStyle.SINGLE, size: 4, color: "BFC9D6" },
      bottom: { style: BorderStyle.SINGLE, size: 4, color: "BFC9D6" },
      left: { style: BorderStyle.SINGLE, size: 4, color: "BFC9D6" },
      right: { style: BorderStyle.SINGLE, size: 4, color: "BFC9D6" },
      insideHorizontal: { style: BorderStyle.SINGLE, size: 2, color: "DDE4EE" },
      insideVertical: { style: BorderStyle.SINGLE, size: 2, color: "DDE4EE" },
    },
    rows: rows.map((r, ri) => new TableRow({
      tableHeader: ri === 0,
      children: r.map((c, ci) => {
        const isObj = c && typeof c === "object";
        return cell(isObj ? c.t : c, {
          w: widths[ci], head: ri === 0,
          fill: ri === 0 ? NAVY : (isObj && c.fill) || (ri % 2 === 0 ? "F5F8FC" : undefined),
          b: ri === 0 || (isObj && c.b), c: isObj && c.c ? c.c : undefined,
          mono: isObj && c.m,
          align: ci === 0 ? AlignmentType.LEFT : (o.numAlign || AlignmentType.LEFT),
          size: o.size || 18,
        });
      }),
    })),
  });
}
function tcap(text) {
  return new Paragraph({
    spacing: { before: 60, after: 200 },
    children: [new TextRun({ text, font: SANS, size: 18, italics: true, color: GREY })],
  });
}
function callout(title, text, colour) {
  return [
    new Paragraph({
      spacing: { before: 160, after: 0 },
      indent: { left: 300 },
      border: { left: { style: BorderStyle.SINGLE, size: 14, color: colour || NAVY, space: 10 } },
      children: [new TextRun({ text: title, font: SANS, size: 21, bold: true, color: colour || NAVY })],
    }),
    new Paragraph({
      spacing: { before: 40, after: 200, line: 290 },
      indent: { left: 300 },
      border: { left: { style: BorderStyle.SINGLE, size: 14, color: colour || NAVY, space: 10 } },
      children: [new TextRun({ text, font: SANS, size: 21, color: "24303F" })],
    }),
  ];
}
const code = (t) => new Paragraph({
  spacing: { after: 50 },
  shading: { type: ShadingType.CLEAR, fill: "F2F5F9", color: "auto" },
  children: [new TextRun({ text: t, font: MONO, size: 18 })],
});
/** Q&A pair for the interview bank. */
function qa(q, a) {
  return [
    new Paragraph({
      spacing: { before: 190, after: 60, line: 290 },
      children: [
        new TextRun({ text: "Q.  ", font: SANS, size: 22, bold: true, color: NAVY }),
        new TextRun({ text: q, font: SANS, size: 22, bold: true, color: NAVY }),
      ],
    }),
    new Paragraph({
      spacing: { after: 60, line: 300 },
      alignment: AlignmentType.JUSTIFIED,
      indent: { left: 300 },
      children: [
        new TextRun({ text: "A.  ", font: SANS, size: 22, bold: true, color: GREEN }),
        new TextRun({ text: a, font: SANS, size: 22 }),
      ],
    }),
  ];
}

// ═══════════════════════════════════════════════════════════════════════════
// COVER
// ═══════════════════════════════════════════════════════════════════════════
push(
  new Paragraph({ spacing: { after: 2500 }, children: [] }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 100 },
    children: [new TextRun({ text: "IPS-ML  ·  ShieldNet", font: SERIF, size: 52, bold: true, color: NAVY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 320 },
    children: [new TextRun({ text: "PROJECT HANDBOOK", font: SANS, size: 30, bold: true, color: "1A1A1A" })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 620 },
    children: [new TextRun({
      text: "A complete explanation of the problem, the concepts, the architecture,\nthe results and the code — written to be read start to finish.".replace("\n", " "),
      font: SANS, size: 22, italics: true, color: GREY,
    })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 90 },
    children: [new TextRun({ text: "An Intelligent Intrusion Prevention System using", font: SANS, size: 24 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 560 },
    children: [new TextRun({ text: "Ensemble Machine Learning with Explainable AI", font: SANS, size: 24 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 80 },
    children: [new TextRun({ text: "Md Humayun", font: SERIF, size: 30, bold: true })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun({ text: "M.Tech, Computer Science & Engineering", font: SANS, size: 22 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 60 },
    children: [new TextRun({ text: "Specialisation: Information Security and Privacy", font: SANS, size: 22 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 700 },
    children: [new TextRun({ text: "Sardar Vallabhbhai National Institute of Technology, Surat", font: SANS, size: 22 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [new TextRun({
      text: "Every figure in this handbook is measured from the pipeline run recorded in reports/RESULTS.md.",
      font: SANS, size: 19, italics: true, color: GREY,
    }), new PageBreak()],
  }),
);

// ═══════════════════════════════════════════════════════════════════════════
// HOW TO READ + TOC
// ═══════════════════════════════════════════════════════════════════════════
push(
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 200, after: 220 },
    children: [new TextRun({ text: "HOW TO READ THIS HANDBOOK", font: SERIF, size: 28, bold: true, color: NAVY })],
  }),
  p("This document is written to be read in order, but it is also built so you can jump straight to what you need."),
);
push(table([2200, 3000, 3750], [
  ["If you have…", "Read", "Why"],
  ["10 minutes", "Part 1 and Chapter 12", "The problem in one page, then the headline results"],
  ["An hour before a viva", "Part 1, Chapter 8, Part 5", "Problem, metrics, and the question bank"],
  ["To understand the code", "Part 4", "Every file, what it does, and why it exists"],
  ["To defend the work", "Chapter 13 and Chapter 16", "Comparison with published work, and the limitations"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Reading paths through this handbook."),
  ...callout("One rule followed throughout",
    "Nothing in this handbook is estimated or assumed. Every experimental number comes from the artefacts in reports/, and every number attributed to another author is quoted from a paper that was read directly. Where something was not measured, the handbook says so.",
    NAVY),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 200, after: 130 },
    children: [new TextRun({ text: "CONTENTS", font: SERIF, size: 28, bold: true, color: NAVY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 240 },
    children: [new TextRun({
      text: "(In Word: right-click below → \"Update Field\" to fill in page numbers.)",
      font: SANS, size: 18, italics: true, color: GREY,
    })],
  }),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-2" }),
  new Paragraph({ children: [new PageBreak()] }),
);

// ═══════════════════════════════════════════════════════════════════════════
// PART 1
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("Part 1 — The Project in One Page"),
  p("A network intrusion prevention system sits in the path of network traffic and decides, for every connection, whether to let it through or stop it. Traditional systems make that decision by matching known attack signatures. That works until an attacker changes one byte, and it fails completely against an attack nobody has seen before, because there is no rule to match."),
  p("IPS-ML replaces the rulebook with a machine-learning model that has learned what attack traffic looks like statistically — how long flows last, how packets are sized and spaced, which TCP flags appear. It is trained and evaluated on CICIDS2017, a public benchmark of 2.83 million network flows containing fourteen kinds of real attacks alongside ordinary traffic."),
  p("But detection accuracy alone is not the problem this project solves. The harder problem is that an inline device executes its own predictions. When such a system is wrong about a legitimate connection, it does not raise a false alarm for a human to dismiss — it drops that connection. So the project treats the detector as one component of a control system rather than as a classifier, and adds three things around it: a decision policy that can decline to decide, an explanation attached to every enforcement action, and an evaluation protocol that measures the operational cost of being wrong."),
);
push(table([3600, 5200], [
  ["What was built", "Result measured on 749,394 held-out flows"],
  ["Seven detectors trained on 2,497,980 audited flows", { t: "Soft-voting ensemble: macro-F1 0.8814, detection rate 0.9995, false alarm rate 0.00135", b: true }],
  ["A three-way enforcement policy: allow, uncertain, block", { t: "0.0149 % of attacks missed · 0.0486 % of benign traffic disrupted · 1.62 % sent to human review", b: true }],
  ["SHAP explanation inside the decision path", "Every blocking decision carries its top contributing features into an append-only audit log"],
  ["A latency budget taken seriously", { t: "Median 0.432 ms per flow, p99 0.886 ms — inside a 1 ms inline budget", b: true }],
  ["A reproducible pipeline", "One command, fixed seed, 29 unit tests, every metric independently recomputed with zero mismatches"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 1.1 — The project at a glance."),
  h2("1.1 What makes this different from a typical ML-IDS project"),
  p("Most student and published work on this dataset stops at a classification table. Three things here go further, and they are the parts worth defending:"),
  bulletB("The system is allowed to say \"I don't know\". ", "When the model is confident that something is an attack but unsure which attack, the flow goes to an analyst queue instead of being blocked under a possibly wrong policy. This measurably reduced both error types at once."),
  bulletB("The operating point is chosen, not inherited. ", "Instead of accepting whatever threshold argmax implies, the decision threshold is swept and the point that maximises detection subject to a stated 1 % false-alarm budget is selected and reported."),
  bulletB("The data was audited, not trusted. ", "329,896 duplicate flows were removed before splitting, a truncated input file was caught by byte-size comparison, mangled labels were normalised, and the residual train/test overlap was measured rather than assumed away."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 2. PROBLEM STATEMENT
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("2. Problem Statement"),
  h2("2.1 The security problem"),
  p("Signature-based intrusion prevention has a blind spot that cannot be tuned away. A signature engine's detection set is exactly the set of attacks that some analyst has already reverse-engineered and written a rule for. A novel attack falls outside that set by construction — not because the system is badly configured, but because the method cannot represent an attack it has never seen."),
  p("Two trends make this worse each year. Rule maintenance does not scale: every new malware variant costs analyst hours, while attackers automate variant generation, so the defender is doing by hand what the attacker does by script. And encryption is closing the window that signatures depend on — the overwhelming majority of web traffic is now carried over TLS, which a network device cannot read without interception."),
  p("What survives encryption is flow metadata: how many packets went each way, how large they were, how far apart in time, which TCP flags were set. Machine learning over that metadata is one of the few detection strategies that still works on encrypted traffic, and that is the strategy this project adopts."),
  h2("2.2 The engineering problem"),
  p("The harder problem is not detection but enforcement. Because an inline prevention system acts on its own output automatically, every model error becomes an operational event."),
  ...callout("The asymmetry that drives every design decision",
    "In an intrusion detection system, a false positive costs an analyst ten minutes. In an intrusion prevention system, a false positive drops a legitimate connection. On a link carrying 10,000 flows per second, a false alarm rate of one per cent drops one hundred legitimate connections every second. The operational response to that is always the same — the device is switched to detect-only mode — and a disabled prevention system protects nothing.",
    RED),
  p("This creates a genuine tension rather than a simple optimisation. Recall must be high, because a missed attack is the failure the system exists to prevent. Yet the false alarm rate must be very low, or the system is switched off and its recall becomes irrelevant. Aggregate accuracy measures neither side of that tension on an imbalanced dataset, which is exactly why most published numbers are hard to act on."),
  h2("2.3 The measurement problem"),
  p("On the corpus used here, benign traffic is 82.96 % of all flows. A model that predicts \"benign\" for every single flow therefore scores 82.96 % accuracy while detecting nothing at all. That is not a hypothetical: it is encoded as a unit test in this repository, so the claim is executable rather than rhetorical."),
  p("The rarest attack class, Heartbleed, has eleven flows in a corpus of 2.5 million — a ratio of about 188,000 to one. Any metric that averages over flows rather than over classes will be dominated by benign traffic and will hide complete failure on the rare classes. So the project reports macro-averaged F1, per-class precision and recall, and false alarm rate; accuracy appears only so a reader can see how far it diverges."),
  h2("2.4 Problem statement, stated formally"),
  ...callout("Statement",
    "Given bidirectional network flow records described by statistical features, build a system that (a) classifies each flow as benign or as one of fourteen attack types, (b) converts that classification into an enforcement action under an explicitly stated false-alarm budget, (c) produces a human-readable justification for every action it takes, and (d) does so within a per-flow latency budget compatible with inline deployment — while reporting the operational cost of its own errors rather than aggregate accuracy alone.",
    NAVY),
);

// ═══════════════════════════════════════════════════════════════════════════
// 3. CONCEPTS
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("3. Concepts You Need Before the Code"),
  p("This chapter explains every idea the project depends on, in the order you need them. If you can explain each of these in your own words, nothing later in the handbook — or in a viva — will be unfamiliar."),
  h2("3.1 Flow, feature vector, and what the model actually sees"),
  p("A flow is the bidirectional exchange of packets that share a five-tuple — source address, source port, destination address, destination port, and transport protocol — within a timeout. It is the closest thing to a \"conversation\" that a network device can identify cheaply."),
  p("A tool called CICFlowMeter turns each flow into 78 numbers: total duration, forward and backward packet counts, byte totals, statistics of the gaps between packets (inter-arrival times), counts of each TCP flag, initial window sizes, and so on. This vector is the entire input to the model."),
  ...callout("The consequence that people miss",
    "The model never sees a packet. It sees only the feature vector. Therefore anything the system can possibly detect must be visible in those 78 numbers — and anything that is not, such as a malicious payload inside an encrypted session, is undetectable by construction. This single fact explains most of the per-class results in Chapter 12.",
    NAVY),
  h2("3.2 IDS versus IPS — the distinction the whole project rests on"),
  p("An intrusion detection system observes and alerts. It sits out-of-band, receiving a copy of traffic from a tap or a switch mirror port. It cannot stop anything; by the time an analyst reads the alert, the exploit has already executed."),
  p("An intrusion prevention system sits inline: all traffic passes through it, and it acts on its own decision — dropping, resetting, quarantining or rate-limiting the flow."),
  ...figure("11_ids_vs_ips.png", 6.2, 3.35,
    "Figure 3.1 — IDS versus IPS placement. The difference in position changes which metrics are meaningful."),
);
push(table([2200, 3200, 3600], [
  ["Dimension", "IDS", "IPS"],
  ["Position", "Out-of-band (passive tap)", "Inline (active)"],
  ["Response", "Alert only", "Block and alert"],
  ["Latency impact", "None", "Added to every packet's round trip"],
  ["Cost of a false positive", "Analyst triage time", { t: "Legitimate traffic dropped — a self-inflicted outage", b: true, c: RED }],
  ["Cost of a false negative", "Attack proceeds undetected", "Attack proceeds undetected"],
  ["Failure mode", "Alert fatigue", "Availability loss"],
  ["Correct way to evaluate it", "As a classifier", { t: "As a control system", b: true }],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 3.1 — Why the same model has different requirements in the two roles."),
  h3("Three consequences of being inline"),
  num("It is a single point of failure. If the device crashes, the network is severed, which is why real deployments use fail-open hardware bypass relays."),
  num("Its inference time is added to every packet's round-trip time, which imposes a hard latency budget — the reason Chapter 12 reports a p99 latency figure."),
  num("A false positive is an outage rather than an inconvenience, which is the reason false alarm rate is a primary metric here and the reason the system has a third possible outcome besides allow and block."),
  h2("3.3 Attack taxonomy — what the fourteen attack classes actually are"),
  p("Naming the classes is not enough; a viva will ask how one works and what it leaves behind in the features. The mechanism matters because it determines whether the attack is visible at flow level at all."),
);
push(table([2400, 3400, 3200], [
  ["Class", "Mechanism", "Flow-level signature"],
  ["DoS Hulk, GoldenEye", "HTTP flood with randomised URLs and headers to defeat caching", "Very many short flows, high request rate"],
  ["DoS slowloris, Slowhttptest", "Opposite strategy — open few connections and send headers one byte at a time, tying up worker threads", "Very long duration, tiny packets, long idle gaps"],
  ["DDoS", "Distributed volumetric flood from many sources", "Huge packet counts, near-zero duration"],
  ["PortScan", "Probe many ports to map what is open before attacking", "Many very short flows to many ports, high RST ratio, near-zero payload"],
  ["FTP-Patator, SSH-Patator", "Credential brute force against a login service", "Repeated connections to one port, uniform payload sizes, regular timing"],
  ["Bot", "Compromised host phones home to a command-and-control server", "Small, near-identical flows at regular intervals (beaconing)"],
  ["Web Brute Force, XSS, SQL Injection", "Attack the application, not the network", { t: "Weak — the payload is inside HTTPS and is never decrypted", b: true, c: RED }],
  ["Infiltration", "A malicious file is executed on an internal host, which then scans internally", "Multi-stage; anomalous internal flows"],
  ["Heartbleed", "Exploit an OpenSSL bug to read server memory", "Distinctive but only 11 flows exist in the whole corpus"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 3.2 — The attack classes in CICIDS2017 and what each leaves behind in flow features."),
  ...callout("The single best argument for machine learning in this domain",
    "Look at rows one and two. A DoS Hulk flood produces very many packets in flows of near-zero duration. A Slowloris attack produces the opposite: very few connections held open for a very long time. Both are denial-of-service. They sit at opposite extremes of the same feature — flow duration — so no single hand-written threshold can catch both. A tree ensemble learns the conjunction of conditions that does. That is a capability difference, not a tuning difference.",
    GREEN),
  h2("3.4 Why machine learning, and its honest costs"),
  p("The case for ML here is not that it is fashionable. It is that (a) signature engines cannot represent unseen attacks, (b) rule maintenance loses to automated variant generation, (c) encryption is removing the payload that signatures inspect while leaving metadata intact, and (d) the decision boundary is genuinely non-linear, as Table 3.2 shows."),
  p("The honest costs are equally specific, and each is addressed somewhere in this project:"),
);
push(table([2600, 3400, 3000], [
  ["Challenge", "Why it bites", "Where it is handled"],
  ["Extreme class imbalance", "Predicting BENIGN always scores 82.96 % accuracy and detects nothing", "Class weighting (§3.7), macro-F1 (§8)"],
  ["Base-rate fallacy", "Even at a low false alarm rate, if attacks are rare a large share of alerts are false", "FAR budget and the uncertain band (§9)"],
  ["Data leakage", "Learning anything from test data inflates results silently", "Split-first pipeline and a measured audit (§7.4)"],
  ["Adversarial evasion", "An attacker who knows the model can pad packets to cross the boundary", { t: "Not addressed — stated as a limitation", c: RED }],
  ["Concept drift", "Networks change; a model trained in March degrades by September", { t: "Not addressed — future work", c: RED }],
  ["Real-time constraint", "Inline means a hard latency budget", "Measured, §12.6"],
  ["Interpretability", "An analyst will not trust an unexplained block", "SHAP in the decision path, §12.7"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 3.3 — The known difficulties of ML-based intrusion detection, and how this project treats each."),
  h2("3.5 Class imbalance, and why it is a security problem"),
  p("In this corpus BENIGN accounts for 2,072,254 of 2,497,980 flows. Heartbleed accounts for eleven. Standard training minimises average error, and the cheapest way to reduce average error on such data is to predict the majority class — which is precisely the behaviour a security system must not have."),
  p("Two families of fix exist. Resampling changes the data: oversample the minority (SMOTE), or undersample the majority. Reweighting changes the loss: make an error on a rare class cost proportionally more. This project uses reweighting as the primary mechanism, for the reason given in §3.7."),
  h2("3.6 Data leakage — the failure that produces better numbers"),
  p("Leakage is when information from the test set influences training. It is dangerous precisely because it does not produce an error message; it produces a higher score. Three forms matter here:"),
  bulletB("Scaler leakage — ", "fitting the normaliser on all data means the test set's mean and variance influence training."),
  bulletB("Resampling leakage — ", "applying SMOTE before splitting places synthetic copies of test rows into training."),
  bulletB("Duplicate leakage — ", "if an identical flow appears in both splits, the model is being tested on a row it memorised. This dataset has 329,896 exact duplicates, so deduplicating after the split rather than before would inflate every score."),
  ...callout("The rule this project follows",
    "Split first. Then learn everything — scaler, feature selection, resampling — from the training rows only. And do not merely assert that there is no leakage: measure it. The measured residual here is 439 test rows (0.0586 %) that share features with a training row but carry a different label, which is label noise inherent to the dataset rather than a pipeline defect.",
    NAVY),
  h2("3.7 SMOTE, and why it was capped rather than used naively"),
  p("SMOTE (Synthetic Minority Over-sampling Technique) creates new minority samples by interpolating between a real sample and one of its nearest same-class neighbours: pick x, pick a neighbour z, and generate x + λ(z − x) for a random λ between 0 and 1. Because the new point lies on the segment between two real points, it stays inside the minority class's convex hull."),
  p("Applied naively to this dataset, balancing every class to the majority count would turn eight real Heartbleed training flows into 1,450,578 synthetic ones — meaning 99.9994 % of that class would be invented. A model trained on that learns the interpolation geometry of eight points, not the attack."),
  pr([
    { t: "Decision taken: ", b: true },
    { t: "class weighting carries the imbalance correction, and SMOTE is implemented but capped at 20,000 samples per class and left opt-in. The rare-class gains reported in Chapter 13 were therefore obtained " },
    { t: "without any synthetic data", b: true },
    { t: ", which makes them much harder to dismiss as an artefact of oversampling." },
  ]),
  h2("3.8 The models, one paragraph each"),
  h3("Logistic Regression — the baseline"),
  p("Fits a linear boundary: it multiplies each feature by a learned weight, sums them, and squashes the result into a probability. It cannot represent \"attack if duration is very high OR very low\", which is exactly the pattern Table 3.2 describes. Its role is to set the floor — any complex model must beat it by a margin that justifies its cost. In our results it scores macro-F1 0.3955 with a 23.9 % false alarm rate, which is the clearest demonstration in the project that a linear boundary is inadequate here."),
  h3("Random Forest — the strong baseline"),
  p("Builds many decision trees, each on a bootstrap sample of rows and a random subset of features, then votes. Averaging many decorrelated trees cancels much of the variance of any single tree. It is robust to unscaled features and to outliers — which matters here, because in intrusion data an outlier is often the attack — and it provides feature importances for free."),
  h3("XGBoost — the primary model"),
  p("Gradient boosting builds trees sequentially, each new tree fitting the errors the current ensemble still makes, with regularisation to prevent overfitting. It is the consistent state of the art on tabular data. Three properties made it the primary model here: it trains on millions of rows in minutes using histogram-based splits, its inference is a fixed number of shallow tree traversals (hence the sub-millisecond latency in §12.6), and TreeSHAP computes exact Shapley values for it in polynomial time (hence affordable per-flow explanation)."),
  h3("Support Vector Machines"),
  p("An SVM finds the boundary with the widest margin between classes. With an RBF kernel it can represent highly non-linear boundaries, but training cost grows quadratically to cubically with the number of samples — on two million flows the kernel matrix alone is infeasible — so it was trained on a stratified subsample and that fact is printed in every results table. LinearSVC is the linear, scalable variant."),
  h3("Multi-layer perceptron — the control experiment"),
  p("A small neural network, 64 then 32 hidden units with ReLU activations. Its purpose here is not to win but to answer a question empirically: is deep learning worth the complexity on tabular flow data? On identical data it scores macro-F1 0.5390 against XGBoost's 0.8689. That result is the evidence-based answer to a standard viva question."),
  h3("Soft-voting ensemble — the final model"),
  p("Averages the class-probability vectors of the already-fitted Random Forest, XGBoost and Logistic Regression. Soft voting (averaging probabilities) rather than hard voting (counting votes) is deliberate: it preserves the confidence information the prevention engine needs for its uncertain band. Averaging prefit models is mathematically identical to a voting classifier over the same estimators while avoiding the cost of retraining them."),
  h2("3.9 SHAP — how the explanation works"),
  p("A Shapley value comes from cooperative game theory: it distributes the \"payout\" of a prediction among the features by asking, across all possible orderings, how much adding each feature changes the outcome. It is the unique attribution satisfying local accuracy, missingness and consistency. Computing it exactly is exponential in general — but TreeSHAP exploits tree structure to do it in polynomial time, which is what makes per-flow explanation affordable inside an inline device rather than an offline curiosity."),
  p("Two uses appear in this project. Globally, mean absolute SHAP across many flows ranks which features drive detection overall. Locally, the attribution for a single flow answers \"why was this one blocked?\", and that answer is written into the audit log next to the action."),
  h2("3.10 Threat model — what the system claims and what it does not"),
  p("A threat model is a scope contract. Stating it turns a limitation into a documented boundary rather than an oversight."),
);
push(table([2600, 6200], [
  ["Assumption", "Statement"],
  ["Deployment", "Inline at a network perimeter or segment boundary, so all in-scope traffic traverses the device"],
  ["Observability", "Bidirectional flows with CICFlowMeter-equivalent features; flow metadata only, no TLS interception"],
  ["Trust", "The IPS host itself is trusted and uncompromised; model files, scaler and logs have integrity"],
  ["Adversary position", "External to the protected network, plus one internal-pivot case (Infiltration)"],
  ["Adversary knowledge", { t: "Black-box. Knows an ML-based IPS may exist, but has no access to the model, its parameters or the training data.", b: true }],
  ["Adversary capability", "Can generate arbitrary traffic; cannot compromise the IPS host; cannot poison the training set"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 3.4 — Threat model assumptions."),
  h3("Explicitly out of scope"),
  bullet("Host-level privilege escalation and insider threats — not visible in network flow metadata; these need an endpoint agent, not a network device."),
  bullet("Encrypted payload content — no TLS interception is performed."),
  bullet("Physical-layer and wireless attacks; social engineering and phishing; supply-chain compromise."),
  bullet("A white-box adversary with full knowledge of the model — analysed as a limitation, not defended against."),
  bullet("Concept drift over months of deployment — no online retraining in this version."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 4. APPROACH AND GOALS
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("4. Approach and Goals"),
  h2("4.1 The guiding idea"),
  p("The approach can be summarised in one sentence: treat the detector as one component of a control system, not as the end product. A classifier's job finishes when it outputs a label. This system's job finishes when a flow has been allowed, blocked, rate-limited or queued for a human — and when a record exists explaining why."),
  p("Everything else follows from that. If the output is an action, then the cost of a wrong action must be measured, which makes false alarm rate a primary metric. If actions are automatic, the system needs a way to abstain when it is unsure, which produces the three-outcome policy. If a human must review abstentions and overturn mistakes, they need the reasoning, which puts SHAP inside the decision path rather than in an appendix."),
  h2("4.2 Design principles"),
);
push(table([2600, 6200], [
  ["Principle", "How it is enforced in practice"],
  ["Leakage-safe by construction", "The split happens before anything is learned. Scaler, feature selection and resampling see training rows only."],
  ["Measured, not asserted", "Latency, review load, duplicate counts and train/test overlap are all measured and written to JSON artefacts."],
  ["Reproducible", "One entry point, one seed (42), five idempotent stages; every metric recomputable from stored predictions."],
  ["Comparable", "All models share one interface and are scored on the identical full test set, with training size printed in every table."],
  ["Honest about cost", "Where compute forced a compromise, the compromise is disclosed in the same table as the result."],
  ["Safe by default", "Enforcement is simulated: the engine returns the firewall rule as a string and never executes it. A unit test asserts this."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 4.1 — Design principles and their enforcement."),
  h2("4.3 Objectives"),
  num("Build a reproducible, auditable pipeline from raw capture files to an enforcement decision, with no step that learns from test data."),
  num("Train and compare a representative set of classical detectors and an ensemble under a single evaluation protocol on an identical test set."),
  num("Replace the argmax decision with a confidence-aware enforcement policy whose operating point is selected against an explicitly stated false-alarm budget."),
  num("Integrate feature attribution into the enforcement path so that every automated blocking decision carries a human-readable justification into an audit log."),
  num("Measure per-flow inference latency against an inline budget, and quantify the operational cost of the policy in analyst review load."),
  num("Report per-class results, dataset defects, deviations and limitations explicitly rather than aggregate metrics alone."),
  h2("4.4 What counts as success"),
  p("Success was defined before the experiments ran, which is what makes it meaningful:"),
);
push(table([3000, 2600, 3200], [
  ["Criterion", "Target set in advance", "Achieved"],
  ["False alarm rate", "≤ 1 %", { t: "0.135 % (ensemble, 15-class)", b: true, c: GREEN }],
  ["Detection rate", "As high as possible under that budget", { t: "0.9995", b: true, c: GREEN }],
  ["Per-flow latency", "< 1 ms at p99", { t: "0.886 ms", b: true, c: GREEN }],
  ["Rare classes", "Beat the published baseline on the same data", { t: "Yes — 4 of 6 rare classes improved", b: true, c: GREEN }],
  ["Reproducibility", "One command, fixed seed", { t: "Yes; 0 metric mismatches on re-verification", b: true, c: GREEN }],
  ["Cross-dataset generalisation", "Train on one dataset, test on another", { t: "Not achieved — NSL-KDD not executed", b: true, c: RED }],
], { numAlign: AlignmentType.LEFT }));
push(tcap("Table 4.2 — Success criteria and outcomes. The last row is reported as honestly as the others."));

// ═══════════════════════════════════════════════════════════════════════════
// 5. ARCHITECTURE
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("5. Architecture, Layer by Layer"),
  p("The system is five layers. Each is an independent package with a documented interface, so any layer can be tested, replaced or measured on its own. The diagram below is generated from code, so it cannot drift out of date relative to the implementation, and every number annotated on it is measured."),
  ...figure("00_architecture.png", 6.1, 7.65,
    "Figure 5.1 — Complete system architecture. Every box names the module that implements it."),
  h2("5.1 Layer 1 — Data ingestion"),
  p("Turns raw capture files into a clean numeric matrix. Reading is chunked and per-file, so peak memory stays at roughly one file regardless of dataset size; the alternative — concatenating eight DataFrames — peaks well over 4 GB and fails on an ordinary laptop."),
  p("Cleaning does four things: strips whitespace from column names, converts infinities to missing values and drops those rows, normalises label strings, and drops identifier columns. That last step matters more than it looks: leaving flow IDs, IP addresses or timestamps in the feature set would let the model memorise the attack schedule instead of learning traffic behaviour, and it would score beautifully while learning nothing transferable."),
  p("Duplicate removal uses 64-bit hashes over features plus label, computed globally across all eight files so that duplicates spanning file boundaries are caught, and it happens before the split."),
  h2("5.2 Layer 2 — Preprocessing"),
  p("This is the layer where results are most often silently invalidated, so the order of operations is treated as a correctness property: split, then select features on training rows, then fit the scaler on training rows, then resample training rows. The fitted scaler is serialised so that the identical transformation can be applied at inference time — a deployment requirement, not just a convenience."),
  h2("5.3 Layer 3 — Detection engine"),
  p("Six detectors share one abstract interface: train, predict, predict_proba, save, load, get_params. That uniformity is what makes the comparison table an apples-to-apples comparison rather than six bespoke scripts."),
  ...callout("Why predict_proba is mandatory, not optional",
    "The prevention engine needs a confidence score to decide between blocking and abstaining. A model that cannot express uncertainty cannot be deployed inline in this design. Where a model has no native probabilities (LinearSVC), its decision function is softmaxed and the result is flagged as uncalibrated rather than quietly treated as a probability.",
    NAVY),
  h2("5.4 Layer 4 — Decision and prevention engine"),
  p("This layer is what makes the system a prevention system rather than a detector. It applies two thresholds that answer two different questions, and conflating them is a real error that occurred during development."),
);
push(table([2400, 2800, 3600], [
  ["Threshold", "Acts on", "Question it answers"],
  ["allow_threshold", "P(attack)", "Is this an attack at all? — the operating point chosen against the false-alarm budget"],
  ["block_threshold", "Confidence in the predicted class", "Do we know which attack, well enough to enforce automatically? (≥ 0.90)"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 5.1 — The two thresholds of the action engine."),
  p("A flow can be confidently an attack while the model is unsure which attack it is. Such a flow is routed to review rather than actioned under a possibly incorrect policy. The class-to-action mapping is configurable: denial-of-service and credential attacks block; reconnaissance alerts and rate-limits; benign is allowed."),
  p("Enforcement is simulated. The engine constructs the iptables rule that would be installed and returns it as a string; nothing executes it. Automatically applying firewall changes from a model's output is exactly how a false positive becomes an outage, and it is out of scope for an academic study on public benchmark data."),
  h2("5.5 Layer 5 — Explainability, evaluation and audit"),
  p("Computes SHAP attributions for decisions, renders them as a sentence an analyst can act on, and appends both to a JSON-lines audit log with the action, severity and confidence. The same layer computes all metrics, generates the figures, and auto-generates the results document from the stored artefacts — so the written results and the code cannot diverge."),
  h2("5.6 The journey of one flow"),
  p("Putting the layers together, here is what happens to a single flow from capture to decision:"),
  num("CICFlowMeter emits 78 statistics for the flow."),
  num("Identifier columns are dropped; infinities and missing values are rejected; the vector is reduced to the 70 non-constant features selected during training."),
  num("The pre-fitted scaler normalises the vector using training-set statistics."),
  num("Random Forest, XGBoost and Logistic Regression each produce a probability vector over 15 classes; the ensemble averages them."),
  num("If P(attack) is below the allow threshold, the flow is allowed and the pipeline ends here for it."),
  num("Otherwise, if confidence in the top class is below 0.90, the flow is labelled UNCERTAIN and queued for an analyst."),
  num("Otherwise the class policy decides: BLOCK for attacks, ALERT plus rate-limit for reconnaissance."),
  num("TreeSHAP computes the top contributing features; the decision, action, severity, confidence and attributions are appended to the audit log."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 6-7. DATASET
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("6. The Dataset, and What Auditing It Found"),
  h2("6.1 CICIDS2017"),
  p("CICIDS2017 was produced by the Canadian Institute for Cybersecurity. Benign traffic was generated by profiling agents built from real human network behaviour; attacks were executed on a schedule across five working days. The machine-learning distribution provides 2,830,743 flows with 78 features and 15 labels, spread over eight CSV files."),
  p("It was chosen over the older NSL-KDD benchmark because it contains the attack types that matter today — web attacks, botnet, infiltration, modern DoS tooling — which NSL-KDD predates entirely."),
  h2("6.2 Cleaning, with numbers"),
);
push(table([6000, 2800], [
  ["Stage", "Flows"],
  ["Raw records read from the eight CSV files", "2,830,743"],
  ["Dropped: NaN or infinite feature values", "2,867"],
  ["Dropped: exact duplicate rows (features and label)", "329,896"],
  [{ t: "Clean corpus used for all experiments", b: true }, { t: "2,497,980", b: true }],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 6.1 — Cleaning. Infinite values arise in the flow-rate features where duration is zero; ordinary null checks do not catch them."),
  h2("6.3 Class distribution — the constraint that shapes everything"),
);
push(table([3400, 1900, 1700, 2000], [
  ["Class", "Flows", "Share", "Ratio to BENIGN"],
  ["BENIGN", "2,072,254", "82.957 %", "1 : 1"],
  ["DoS Hulk", "172,846", "6.919 %", "1 : 11"],
  ["DDoS", "128,014", "5.125 %", "1 : 16"],
  ["PortScan", "90,694", "3.631 %", "1 : 22"],
  ["DoS GoldenEye", "10,282", "0.412 %", "1 : 201"],
  ["FTP-Patator", "5,931", "0.237 %", "1 : 349"],
  ["DoS slowloris", "5,374", "0.215 %", "1 : 385"],
  ["DoS Slowhttptest", "5,228", "0.209 %", "1 : 396"],
  ["SSH-Patator", "3,219", "0.129 %", "1 : 643"],
  ["Bot", "1,948", "0.078 %", "1 : 1,063"],
  ["Web Attack – Brute Force", "1,470", "0.059 %", "1 : 1,409"],
  ["Web Attack – XSS", "652", "0.026 %", "1 : 3,178"],
  ["Infiltration", "36", "0.001 %", "1 : 57,562"],
  ["Web Attack – SQL Injection", "21", "0.001 %", "1 : 98,678"],
  [{ t: "Heartbleed", b: true, c: RED }, { t: "11", b: true, c: RED }, { t: "0.000 %", b: true, c: RED }, { t: "1 : 188,386", b: true, c: RED }],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 6.2 — Class distribution of the clean corpus."),
  ...figure("01_class_distribution_multiclass.png", 5.8, 3.6,
    "Figure 6.1 — Test-set class distribution on a logarithmic axis. On a linear axis, eleven Heartbleed flows are invisible next to two million benign ones and the imbalance vanishes from the figure."),
  h2("6.4 Three defects found while building the pipeline"),
  p("Each of these would have corrupted results silently, and each is worth telling in a viva because the lesson generalises."),
  h3("Mangled class labels"),
  p("The three web-attack labels contain the byte sequence EF BF BD — the UTF-8 encoding of the Unicode replacement character. The dataset publishers' own export lost the original separator, so no choice of input encoding recovers it. Label matching was therefore implemented on alphanumeric characters only. Without this, one class silently becomes two and the class count is wrong for the rest of the project."),
  h3("Null labels"),
  p("One record in the Thursday infiltration file carries no label. An unlabelled flow can neither be trained on nor scored, so it is dropped and counted rather than guessed at."),
  h3("A truncated input file"),
  p("A working copy of one capture file measured 44,433,408 bytes against a true 83,102,436. It parsed without a single error and produced 150,966 rows instead of 288,602. Nothing raised an exception. The defect was found only by comparing byte sizes against the source."),
  ...callout("The lesson worth carrying into any data project",
    "Verifying that a parse succeeded is not the same as verifying the input. Check row counts and byte sizes against a published reference before trusting any result computed from a file.",
    RED),
  h2("6.5 What the literature says about this dataset"),
  p("Engelen, Rimmer and Joosen (WTMC 2021) audited CICIDS2017 and its feature-extraction tool. Their findings are essential context for every result in Chapter 12:"),
  bullet("CICFlowMeter terminates a TCP flow on the first FIN packet, violating RFC 793 — a connection closes only when both endpoints have sent a FIN. The leftover packets form separate flows, called TCP appendices, which inherit the attack label. These are 25.9 % of the entire dataset and carry no attack semantics."),
  bullet("Labelling is based only on IP addresses and a time window, so failed or empty connections during an attack window are labelled as attacks even though nothing was transferred."),
  bullet("Web Brute Force and XSS consist largely of flows with no forward data transfer — meaning the attack was never actually executed inside those flows."),
  bullet("For Bot traffic, infected hosts are rejected in roughly two of every three connection attempts, so a classifier can learn to recognise failed TCP handshakes rather than command-and-control behaviour."),
  p("These are properties of the published data, not of this pipeline, but they set a ceiling that no model operating on these files can exceed — and §12.4 shows the confusion matrix of this project independently reproducing their web-attack finding."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 7. PIPELINE
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("7. The Preprocessing Pipeline in Detail"),
  h2("7.1 Stratified split"),
  p("A 70/30 split with seed 42 gives 1,748,586 training and 749,394 test flows. Stratification is mandatory rather than a nicety: with eleven Heartbleed flows in the corpus, an unstratified split has a material chance of leaving that class entirely absent from the test set, which would make it silently unevaluable."),
  h2("7.2 Feature selection"),
  p("A zero-variance filter fitted on training rows removed eight constant columns — the bulk-transfer and backward-flag counters that are identically zero throughout CICIDS2017 — reducing the feature set from 78 to 70. A constant column carries no information, costs memory, pads the feature-importance plot with zeros, and breaks the scaler by dividing by a zero standard deviation."),
  h2("7.3 Normalisation"),
  p("A standard scaler was fitted incrementally over training chunks and applied to both splits. Incremental fitting means the full training matrix never has to exist in memory at once. Distance- and margin-based models (SVM, MLP, Logistic Regression) require this; tree models do not, but applying it uniformly keeps a single pipeline for every model."),
  h2("7.4 The leakage audit"),
  p("Rather than assert the absence of leakage, it was measured. After deduplication and splitting, 439 test rows — 0.0586 % of the test set — have a feature-identical counterpart in the training set carrying a different label. These are label-conflicting duplicates inherent to CICIDS2017 rather than a pipeline defect, and at this magnitude they cannot materially affect any reported metric. The audit is written to a machine-readable artefact so a reviewer can check it."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 8. METRICS
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("8. Evaluation Metrics — and Why Accuracy Is Not One"),
  p("Every metric in this project is one of four confusion-matrix cells divided by another. Which ratio you choose is a security decision, not a statistical one."),
  ...figure("12_metrics_explainer.png", 6.2, 4.0,
    "Figure 8.1 — The confusion matrix in security terms, with each metric's formula and its operational meaning."),
  h2("8.1 The metric hierarchy used throughout"),
);
push(table([2200, 2400, 4200], [
  ["Rank", "Metric", "Why it holds that rank"],
  [{ t: "PRIMARY", b: true, c: GREEN }, "Detection Rate (recall)", "A missed attack is the failure the system exists to prevent. Computed leniently across attack classes: predicting DDoS for a PortScan still blocks the flow."],
  [{ t: "PRIMARY", b: true, c: GREEN }, "False Alarm Rate", "The operational cost metric of an inline device. FP / (FP + TN), computed over benign traffic only."],
  [{ t: "SECONDARY", b: true }, "Macro-averaged F1", "Unweighted mean of per-class F1, so Heartbleed counts as heavily as DoS Hulk."],
  [{ t: "CONTEXT", b: true }, "PR-AUC", "The honest ranking metric under extreme imbalance. ROC-AUC's false-positive axis has a 621,676-flow denominator, so it flatters almost any model."],
  [{ t: "CONTRAST", b: true, c: RED }, "Accuracy", "Reported only so a reader can see how far it diverges from macro-F1."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 8.1 — The metric hierarchy, and the reasoning behind it."),
  h2("8.2 The demonstration, using our own results"),
  p("Rather than argue in the abstract that accuracy misleads, here is a real row from the results table. Logistic Regression on the 15-class task:"),
);
push(table([2900, 2000, 3900], [
  ["Metric", "Value", "What it means operationally"],
  ["Accuracy", "0.7958", "Looks respectable in a summary table"],
  ["Macro-F1", { t: "0.3955", b: true, c: AMBER }, "The rare classes have collapsed"],
  ["False alarm rate", { t: "23.901 %", b: true, c: RED }, "Deployed inline, this blocks roughly one legitimate connection in four"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 8.2 — One model, three metrics, three different conclusions."),
  h2("8.3 Choosing the operating point"),
  p("A conventional argmax classifier has exactly one operating point. An inline system should choose its own, against a budget the operator states in advance. The decision threshold is therefore swept across its full range, detection rate and false alarm rate are recorded at each value, and the point selected is the one maximising detection subject to a false alarm rate of at most one per cent. The chosen point is reported as part of the results rather than hidden inside the code."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 9. PREVENTION ENGINE
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("9. The Prevention Engine"),
  p("This is the component that makes the project an intrusion prevention system, and it is the first of the project's contributions. The conventional design has two outcomes: allow or block. This design has four, because it separates the question \"is this an attack?\" from \"do we know enough to act?\"."),
);
push(table([2400, 1600, 4800], [
  ["Action", "Share", "When it fires"],
  ["ALLOW", "82.2155 %", "P(attack) below the allow threshold — traffic forwarded"],
  ["ALERT + rate-limit", "3.4769 %", "Reconnaissance detected confidently — alert raised, flow rate-limited"],
  ["BLOCK", "12.6879 %", "Attack detected confidently — firewall rule constructed (simulated), SIEM alert at CRITICAL"],
  [{ t: "UNCERTAIN → review", b: true }, { t: "1.6197 %", b: true }, { t: "Attack likely, but class confidence below 0.90 — queued for a human instead of actioned", b: true }],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 9.1 — Action distribution measured over all 749,394 test flows."),
  h2("9.1 Why the third outcome earns its place"),
  p("The obvious objection is that abstaining is a cop-out — that it trades detection for a comfortable-sounding \"review\" bucket. The measurement says otherwise:"),
);
push(table([4200, 2300, 2300], [
  ["Measure", "Two-outcome policy", "Three-outcome policy"],
  ["Attacks missed entirely", "0.0462 %", { t: "0.0149 %", b: true, c: GREEN }],
  ["Benign traffic disrupted", "0.1337 %", { t: "0.0486 %", b: true, c: GREEN }],
  ["Analyst review load", "0 %", "1.62 % of traffic"],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 9.2 — Both configurations measured on the same detector and test set."),
  ...callout("The trade, in one sentence",
    "Reviewing 1.62 % of traffic reduces missed attacks to about one in 6,700 and benign disruption to about one in 2,060. Both error types improve at once, so on this data abstention does not trade one error for another — it dominates the two-outcome policy at a stated review cost.",
    GREEN),
  h2("9.2 The audit trail"),
  p("Every decision written to the log records the flow identifier, predicted class, confidence, P(attack), action, severity, a plain-language reason, the top contributing features with signed SHAP values, and a timestamp. The log is append-only. An analyst reviewing a block does not need access to the model, the training data or the code to understand and, if necessary, overturn the decision."),
  ...figure("10_action_distribution_multiclass.png", 4.9, 3.25,
    "Figure 9.1 — Enforcement actions across the test set, logarithmic axis."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 10. BASE PAPER
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("10. Base Paper and Related Work"),
  h2("10.1 The base paper"),
  p("The foundation paper for this project is the one that produced the dataset and the original benchmark on it:"),
  ...callout("Base paper",
    "I. Sharafaldin, A. H. Lashkari and A. A. Ghorbani, \"Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization,\" Proc. 4th International Conference on Information Systems Security and Privacy (ICISSP), 2018, pp. 108–116.",
    NAVY),
  h3("What that paper contributes"),
  bullet("The CICIDS2017 dataset itself: five days of captured traffic, benign behaviour generated by profiling agents built from real user activity, and scheduled attacks covering fourteen types."),
  bullet("The CICFlowMeter feature set — the 78 flow statistics that this project uses as its input representation."),
  bullet("A benchmark evaluation of seven classifiers, whose best reported figures are F1 = 0.98 for ID3 and F1 = 0.97 for Random Forest, with Random Forest running in roughly a third of ID3's execution time."),
  h3("What this project takes from it, and where it departs"),
);
push(table([3000, 2900, 2900], [
  ["Aspect", "Base paper", "This project"],
  ["Dataset and features", "Defines both", "Uses both unchanged"],
  ["Metrics reported", "Aggregated precision, recall, F1", { t: "Macro-F1, per-class F1, detection rate, false alarm rate, PR-AUC", b: true }],
  ["Duplicate handling", "Not reported", { t: "329,896 duplicates removed before the split", b: true }],
  ["Output of the system", "A class label", { t: "An enforcement action under a stated FAR budget", b: true }],
  ["Explainability", "Not addressed", { t: "SHAP attribution attached to every decision", b: true }],
  ["Latency", "Execution time per algorithm", { t: "Per-flow inference latency at median, p95 and p99", b: true }],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 10.1 — Relationship to the base paper."),
  h2("10.2 The critical paper — required reading alongside the base paper"),
  p("G. Engelen, V. Rimmer and W. Joosen, \"Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study,\" IEEE Security and Privacy Workshops (WTMC), 2021."),
  p("This paper audits the base paper's dataset and finds the defects listed in §6.5 — the RFC 793 violation producing 25.9 % TCP appendices, IP-and-time-window labelling, and the empty web-attack flows. It also makes the methodological criticism that this project adopts: reporting only aggregated metrics on a highly imbalanced multi-class dataset obscures per-class utility, so per-class measurement is required."),
  p("Crucially for Chapter 13, this paper reports per-class Random Forest results on the original, unmodified files — the same distribution used here — which makes a like-for-like per-class comparison possible."),
  h2("10.3 The comparison benchmark"),
  p("\"Comparative Performance Evaluation of Machine Learning Algorithms for Cyber Intrusion Detection,\" Preprints.org, December 2024. Evaluates ten algorithms on CICIDS2017 and reports, for XGBoost, an accuracy of 99.84 % and a macro-averaged F1 of 0.83. This is the closest published comparison to our configuration because it reports the macro average rather than only a weighted one."),
  h2("10.4 Methodological sources"),
);
push(table([3200, 5600], [
  ["Source", "What this project uses from it"],
  ["Chen & Guestrin, KDD 2016", "XGBoost — the primary model"],
  ["Chawla et al., JAIR 2002", "SMOTE — implemented, capped, and unit-tested against the reference"],
  ["Lundberg & Lee, NeurIPS 2017", "SHAP and TreeSHAP — the explanation layer"],
  ["Sommer & Paxson, IEEE S&P 2010", "The sceptical position on ML for intrusion detection, which the design responds to"],
  ["Davis & Goadrich, ICML 2006", "The argument for preferring precision-recall curves under class imbalance"],
  ["Tavallaee et al., IEEE CISDA 2009", "NSL-KDD — the planned cross-dataset validation (not yet executed)"],
  ["Liao et al., JNCA 2013", "The standard IDS taxonomy used in Chapter 3"],
], { numAlign: AlignmentType.LEFT }));
push(tcap("Table 10.2 — Methodological references and their role."));

// ═══════════════════════════════════════════════════════════════════════════
// 11. MODELS TABLE
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("11. The Models as Configured"),
);
push(table([2500, 4400, 1900], [
  ["Model", "Key configuration", "Training flows"],
  ["Logistic Regression", "lbfgs, balanced class weights, C = 1.0", "250,002"],
  ["Random Forest", "60 trees, max depth 24, min samples leaf 4, balanced subsample", "400,000"],
  [{ t: "XGBoost (primary)", b: true }, { t: "100 rounds, depth 6, learning rate 0.3, histogram method, per-sample weights", b: true }, { t: "400,000", b: true }],
  ["LinearSVC", "C = 1.0, balanced class weights, 300 iterations", "50,005"],
  ["SVC (RBF kernel)", "C = 1.0, gamma = scale, balanced class weights", "15,007"],
  ["MLP", "64 → 32 hidden units, ReLU, early stopping, 12 epochs", "150,001"],
  [{ t: "Soft-voting ensemble", b: true }, { t: "Probability average over prefit RF, XGBoost and Logistic Regression", b: true }, { t: "— (prefit)", b: true }],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 11.1 — Model configuration as run."),
  ...callout("Why the training sizes differ — say this before you are asked",
    "The execution environment had two CPU cores and a per-command time limit. Rather than shrink the evaluation, the training budget was reduced. Every model is scored on the identical full 749,394-flow test set, and the training size appears as a column in every results table, so no comparison is hidden. Kernel SVM is capped most severely because its training cost is quadratic to cubic in the number of samples.",
    AMBER),
);

// ═══════════════════════════════════════════════════════════════════════════
// 12. RESULTS
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("12. Results"),
  p("Everything in this chapter was produced by the pipeline and then recomputed independently from the stored prediction arrays using a separate scikit-learn implementation. Across all fourteen model-task records there were zero mismatches."),
  h2("12.1 Binary detection"),
);
push(table([2500, 1500, 1400, 1400, 1600, 1600], [
  ["Model", "Train n", "Accuracy", "Macro-F1", "Detection rate", "False alarm rate"],
  [{ t: "XGBoost", b: true, c: GREEN }, { t: "1,748,586", b: true, c: GREEN }, { t: "0.9991", b: true, c: GREEN }, { t: "0.9983", b: true, c: GREEN }, { t: "0.9998", b: true, c: GREEN }, { t: "0.00108", b: true, c: GREEN }],
  ["Soft-voting ensemble", "prefit", "0.9989", "0.9981", "0.9988", "0.00105"],
  ["Random Forest", "400,000", "0.9987", "0.9977", "0.9975", "0.00103"],
  ["MLP", "150,000", "0.9771", "0.9586", "0.9063", "0.00837"],
  ["SVC (RBF)", "15,000", "0.9450", "0.9115", "0.9675", "0.05961"],
  ["LinearSVC", "400,000", "0.9358", "0.8991", "0.9752", "0.07225"],
  ["Logistic Regression", "600,000", "0.9311", "0.8921", "0.9669", "0.07621"],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 12.1 — Binary attack detection, 749,394 held-out flows."),
  p("The three tree-based rows are effectively tied at the top. The instructive column is the last one: the linear models are not failing to detect attacks — LinearSVC catches 97.5 %, Logistic Regression 96.7 % — they fail on false alarms, disrupting more than seven per cent of benign traffic. In an IDS that is tolerable; inline it is an outage, and it is exactly what aggregate accuracy conceals."),
  h2("12.2 Fifteen-class attack identification"),
);
push(table([2500, 1500, 1400, 1400, 1600, 1600], [
  ["Model", "Train n", "Accuracy", "Macro-F1", "Detection rate", "False alarm rate"],
  [{ t: "Soft-voting ensemble", b: true, c: GREEN }, { t: "prefit", b: true, c: GREEN }, { t: "0.9984", b: true, c: GREEN }, { t: "0.8814", b: true, c: GREEN }, { t: "0.9995", b: true, c: GREEN }, { t: "0.00135", b: true, c: GREEN }],
  ["XGBoost", "400,000", "0.9985", "0.8689", "0.9997", "0.00129"],
  ["Random Forest", "400,000", "0.9980", "0.8058", "0.9980", "0.00155"],
  ["MLP", "150,001", "0.9768", "0.5390", "0.9051", "0.00809"],
  ["LinearSVC", "50,005", "0.9401", "0.5158", "0.9897", "0.06427"],
  ["SVC (RBF)", "15,007", "0.8190", "0.4192", "0.9942", "0.20910"],
  [{ t: "Logistic Regression", c: RED }, { t: "250,002", c: RED }, { t: "0.7958", c: RED }, { t: "0.3955", c: RED }, { t: "0.9979", c: RED }, { t: "0.23901", c: RED }],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 12.2 — Fifteen-class identification. The ensemble is the best model."),
  p("Three things to notice. The ensemble is the best multi-class model at macro-F1 0.8814, beating XGBoost alone by 0.0125 — the design predicted this and the experiment produced it rather than assuming it. The gap between XGBoost's accuracy (0.9985) and its macro-F1 (0.8689) on identical predictions is the class-imbalance problem made visible. And the Logistic Regression row is the concrete demonstration of §8.2."),
  ...figure("08_model_comparison_multiclass.png", 6.0, 3.5,
    "Figure 12.1 — Model comparison on security-relevant metrics; accuracy deliberately excluded. Detection rate is high for every model, so macro-F1 is what separates them."),
  h2("12.3 Per-class results"),
);
push(table([3300, 1600, 1500, 1500, 1900], [
  ["Class", "Precision", "Recall", "F1", "Test flows"],
  ["BENIGN", "0.9999", "0.9986", "0.9993", "621,676"],
  ["DoS Hulk", "0.9975", "0.9996", "0.9985", "51,854"],
  ["DDoS", "0.9994", "0.9995", "0.9994", "38,404"],
  ["PortScan", "0.9888", "0.9994", "0.9940", "27,208"],
  ["DoS GoldenEye", "0.9884", "0.9951", "0.9918", "3,085"],
  ["FTP-Patator", "0.9994", "0.9955", "0.9975", "1,779"],
  ["DoS slowloris", "0.9853", "0.9950", "0.9901", "1,612"],
  ["DoS Slowhttptest", "0.9675", "0.9879", "0.9776", "1,569"],
  ["SSH-Patator", "1.0000", "0.9969", "0.9984", "966"],
  [{ t: "Bot", c: AMBER }, { t: "0.6386", c: AMBER }, { t: "0.9863", c: AMBER }, { t: "0.7752", c: AMBER }, { t: "584", c: AMBER }],
  [{ t: "Web Attack – Brute Force", c: AMBER }, { t: "0.7386", c: AMBER }, { t: "0.7687", c: AMBER }, { t: "0.7533", c: AMBER }, { t: "441", c: AMBER }],
  [{ t: "Web Attack – XSS", c: RED }, { t: "0.4222", c: RED }, { t: "0.3878", c: RED }, { t: "0.4043", c: RED }, { t: "196", c: RED }],
  [{ t: "Infiltration *", c: GREY }, { t: "1.0000", c: GREY }, { t: "0.7273", c: GREY }, { t: "0.8421", c: GREY }, { t: "11", c: GREY }],
  [{ t: "Web Attack – SQL Injection *", c: GREY }, { t: "1.0000", c: GREY }, { t: "0.3333", c: GREY }, { t: "0.5000", c: GREY }, { t: "6", c: GREY }],
  [{ t: "Heartbleed *", c: GREY }, { t: "1.0000", c: GREY }, { t: "1.0000", c: GREY }, { t: "1.0000", c: GREY }, { t: "3", c: GREY }],
  [{ t: "Macro average", b: true }, { t: "0.9150", b: true }, { t: "0.8781", b: true }, { t: "0.8814", b: true }, { t: "749,394", b: true }],
  [{ t: "Weighted average", b: true }, { t: "0.9986", b: true }, { t: "0.9984", b: true }, { t: "0.9985", b: true }, { t: "749,394", b: true }],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 12.3 — Per-class results for the soft-voting ensemble. * Fewer than twelve test flows: a single flow moves these scores by 0.1–0.3, so they are anecdotal, not evidence."),
  p("The contrast between the last two rows is why this handbook leads with the macro average. The weighted average of 0.9985 is dominated by the benign class at 83 % of the test set; it would stay above 0.99 even if every rare attack class scored zero."),
  h2("12.4 Where the errors are"),
  ...figure("03_confusion_multiclass_ensemble.png", 5.8, 4.45,
    "Figure 12.2 — Row-normalised confusion matrix for the ensemble. Almost the entire error budget sits in two cells."),
  p("Of 441 true Web Brute Force flows, 98 are predicted as XSS; of 196 true XSS flows, 115 are predicted as Brute Force. This was not anticipated. Engelen et al. showed that both classes consist largely of flows with no forward payload — the attack was never executed inside them — so the two classes are genuinely indistinguishable at flow level in the published data. The confusion matrix reproduces their finding independently and from a different direction. No model working on these files can resolve it; only regenerating the flows from the original packet captures can."),
  p("The Bot class shows a different effect and a deliberate one. Precision is 0.6386 because 326 benign flows are drawn into the class, while recall is 0.9863. §13.2 argues that for a prevention system this is the correct direction of error."),
  h2("12.5 Discrimination curves and the operating point"),
  ...figure("05_pr_curves_multiclass.png", 4.5, 3.55,
    "Figure 12.3 — Precision-recall curves. Under this imbalance these separate the models properly; ROC-AUC reaches 1.0000 for XGBoost and says almost nothing."),
  ...figure("09_threshold_sweep_multiclass.png", 5.7, 3.65,
    "Figure 12.4 — Detection rate and false alarm rate against the decision threshold, with the selected operating point marked."),
);
push(table([1600, 2700, 1400, 1600, 1700], [
  ["Task", "Model", "Threshold", "Detection rate", "False alarm rate"],
  ["15-class", "Soft-voting ensemble", "0.38", "0.9999", "0.00897"],
  ["15-class", "XGBoost", "0.01", "0.9999", "0.00612"],
  ["Binary", "XGBoost", "0.01", "0.9999", "0.00426"],
  ["Binary", "Soft-voting ensemble", "0.32", "0.9997", "0.00448"],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 12.4 — Operating points selected under a 1 % false-alarm budget."),
  h2("12.6 Inference latency"),
);
push(table([2500, 1400, 1300, 1300, 2100, 1400], [
  ["Task", "Median", "p95", "p99", "Batch throughput", "Within 1 ms"],
  ["15-class (XGBoost)", "0.432 ms", "0.676 ms", "0.886 ms", "112,054 flows/s", { t: "Yes", b: true, c: GREEN }],
  ["Binary (XGBoost)", "0.220 ms", "0.336 ms", "0.474 ms", "1,463,099 flows/s", { t: "Yes", b: true, c: GREEN }],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 12.5 — Per-flow inference latency on two commodity CPU cores; single-sample inference after 100 untimed warm-up calls, 1,500 timed measurements."),
  p("Latency was measured one flow at a time, which is the realistic inline case — a flow arriving at an inline device must be judged as it arrives and cannot wait to be batched. The p99 rather than the mean is the figure of interest, because the tail is what users experience."),
  h2("12.7 Explainability"),
  ...figure("07_shap_summary.png", 5.5, 3.95,
    "Figure 12.5 — SHAP attribution summary for the XGBoost detector over 3,000 sampled test flows."),
);
push(table([1200, 5200, 2400], [
  ["Rank", "Feature", "Mean |SHAP|"],
  ["1", "Destination Port", "0.97884"],
  ["2", "Init_Win_bytes_backward", "0.65131"],
  ["3", "Init_Win_bytes_forward", "0.41299"],
  ["4", "Flow IAT Min", "0.37960"],
  ["5", "Flow Duration", "0.37116"],
  ["6", "Bwd Packets/s", "0.34138"],
  ["7", "Fwd IAT Min", "0.33115"],
  ["8", "min_seg_size_forward", "0.28281"],
  ["9", "Bwd Packet Length Mean", "0.28091"],
  ["10", "Fwd IAT Std", "0.26070"],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 12.6 — Top ten features by mean absolute SHAP value over 4,000 sampled test flows."),
  p("The ranking is dominated by connection-level and timing features — destination port, the initial TCP window sizes in each direction, and inter-arrival statistics. That is consistent with published analyses of this dataset and suggests the model learned traffic structure rather than an incidental artefact."),
  p("What reaches the analyst is the local attribution, rendered as a sentence: \"Classified as DoS Hulk with confidence 1.00. Main contributing features: PSH Flag Count (−3.95), ACK Flag Count (−2.11), Flow Duration (+1.12), Bwd Packets/s (+1.07).\" The sign matters — positive pushed the prediction towards the predicted class, negative pushed away from it."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 13. COMPARISON
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("13. How These Results Compare"),
  h2("13.1 Against published aggregate results"),
);
push(table([3600, 2400, 2200, 1800], [
  ["Source", "Model", "Metric", "Value"],
  ["Sharafaldin et al., ICISSP 2018", "ID3", "aggregated F1", "0.98"],
  ["Sharafaldin et al., ICISSP 2018", "Random Forest", "aggregated F1", "0.97"],
  ["Comparative benchmark, 2024", "XGBoost", "accuracy / macro-F1", "0.9984 / 0.83"],
  [{ t: "This work", b: true, c: GREEN }, { t: "XGBoost", b: true, c: GREEN }, { t: "accuracy / macro-F1", b: true, c: GREEN }, { t: "0.9985 / 0.8689", b: true, c: GREEN }],
  [{ t: "This work", b: true, c: GREEN }, { t: "Soft-voting ensemble", b: true, c: GREEN }, { t: "accuracy / macro-F1", b: true, c: GREEN }, { t: "0.9984 / 0.8814", b: true, c: GREEN }],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 13.1 — Comparison with published results on CICIDS2017."),
  p("Our XGBoost matches the 2024 benchmark on accuracy — 0.9985 against 0.9984 — with a macro-F1 higher by 0.039, and the ensemble adds another 0.013. The accuracy agreement is a useful sanity check that the pipeline is not producing anomalous results; the macro-F1 difference is where the contribution lies, and it comes from class-weighted training and ensembling rather than from any change to the features."),
  ...callout("A comparison to resist, and to be seen resisting",
    "Our weighted F1 of 0.9985 appears to beat the dataset authors' 0.97–0.98. It does not mean this system is better. Weighted F1 is dominated by the benign class at 83 % of the corpus, and a model can score above 0.99 on it while failing entirely on every rare attack. Published studies also differ in preprocessing, so a few points of an aggregate metric is not evidence of a superior method. The comparison that carries information is per class.",
    AMBER),
  h2("13.2 Per class, against the same data"),
  p("Engelen et al. report per-class Random Forest results on the original, unmodified CICIDS2017 files — the same distribution used here. Their corrected-dataset results are deliberately not used for comparison, because they are measured on different data."),
);
push(table([3400, 2400, 2400, 1600], [
  ["Class", "Engelen RF — F1", "IPS-ML ensemble — F1", "Δ"],
  [{ t: "Web Attack – SQL Injection", b: true }, "0.11", { t: "0.5000", b: true, c: GREEN }, { t: "+0.39", b: true, c: GREEN }],
  [{ t: "Heartbleed", b: true }, "0.77", { t: "1.0000", b: true, c: GREEN }, { t: "+0.23", b: true, c: GREEN }],
  [{ t: "Web Attack – XSS", b: true }, "0.18", { t: "0.4043", b: true, c: GREEN }, { t: "+0.224", b: true, c: GREEN }],
  [{ t: "Bot", b: true }, "0.60", { t: "0.7752", b: true, c: GREEN }, { t: "+0.175", b: true, c: GREEN }],
  ["Infiltration", "0.81", "0.8421", { t: "+0.032", c: GREEN }],
  ["Web Attack – Brute Force", "0.77", "0.7533", { t: "−0.017", c: RED }],
  ["DoS Hulk / DDoS / PortScan / Patators", "0.99", "0.994 – 0.999", "≈ 0"],
], { numAlign: AlignmentType.RIGHT }));
push(
  tcap("Table 13.2 — Per-class comparison against the published Random Forest baseline on the same files."),
  p("Three readings. On the easy majority classes the two systems are indistinguishable at about 0.99 — expected, and not a contribution, since those classes are saturated in the literature. The gains concentrate in the rare, hard classes, and they are the measurable effect of the class-imbalance strategy, obtained without synthetic data."),
  p("The Bot row illustrates a deliberate choice rather than an incidental improvement. The published baseline has precision 0.92 and recall 0.45 — it misses more than half of all botnet flows while rarely raising a false alarm. This work has precision 0.6386 and recall 0.9863: it catches 98.6 % and pays in false positives. For a prevention system that is the correct direction of error — a missed command-and-control beacon is a live compromise, a false positive is a reviewable alert — and it is exactly why low-confidence decisions are routed to review rather than to a blocking rule."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 14. CODE WALKTHROUGH
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("14. The Code, File by File"),
  p("4,282 lines of documented Python across 20 modules, plus 305 lines of tests. This chapter says what each file does and — more usefully — why it exists at all."),
  ...figure("13_code_map.png", 6.2, 4.15,
    "Figure 14.1 — Codebase map. Entry points at the top, libraries below; an arrow means \"imports and calls\"."),
  h2("14.1 Entry points"),
);
push(table([2100, 900, 5900], [
  ["File", "Lines", "Responsibility"],
  [{ t: "main.py", m: true }, "118", "Single entry point. Runs five idempotent stages — build, preprocess, train, evaluate, report — each of which can be resumed or run alone. Use --quick for a 10-minute smoke run."],
  [{ t: "train.py", m: true }, "242", "Training orchestrator. Loads the matrices, applies the per-model training cap, optionally applies SMOTE, fits, saves a checkpoint, scores the test set in batches, and evaluates. Resumable: a model that already has a checkpoint is skipped."],
  [{ t: "evaluate.py", m: true }, "242", "Runs entirely from stored artefacts: generates every figure, simulates the prevention engine, computes SHAP, benchmarks latency. Rerunnable without retraining anything."],
  [{ t: "predict.py", m: true }, "117", "Single-flow demonstration — takes one test flow, prints the decision, the confidence, the action, the latency, the simulated firewall rule and the SHAP explanation. This is the live demo for a viva."],
  [{ t: "score_chunked.py", m: true }, "88", "Resumable scoring for expensive models. A 15-class RBF SVM uses 105 binary classifiers; scoring 750k flows can exceed one execution window, so this scores in cached slices and merges — keeping the test set identical for every model."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 14.1 — Entry points."),
  h2("14.2 Data layer"),
);
push(table([2400, 900, 5500], [
  ["File", "Lines", "What it does and why"],
  [{ t: "src/data/loader.py", m: true }, "347", "Two-stage, resumable CICIDS2017 loader. Stage 1 cleans and caches each CSV as a float32 part; stage 2 merges with global duplicate removal via 64-bit row hashes. Key functions: normalise_label (handles the mangled web-attack labels), clean_file, merge_parts, load_clean, audit."],
  [{ t: "src/data/preprocessor.py", m: true }, "206", "Split, feature selection and scaling — in that order, all learned from training rows only. Key functions: make_splits, select_features, fit_scaler, run, load_matrices."],
  [{ t: "src/data/feature_engineer.py", m: true }, "140", "Memory-efficient SMOTE. Because SMOTE only interpolates within one minority class, the neighbour search is restricted to that class — identical mathematics, a fraction of the cost. Key functions: smote_class, smote_balance."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 14.2 — Data layer."),
  h2("14.3 Models layer"),
);
push(table([2400, 900, 5500], [
  ["File", "Lines", "What it does and why"],
  [{ t: "src/models/base_model.py", m: true }, "163", "The abstract interface every detector implements: train, predict, predict_proba, predict_in_batches, save, load, get_params. Also handles models without native probabilities by softmaxing their decision function, and provides batched inference over a memmap so a 750k-row test set never has to sit in RAM."],
  [{ t: "src/models/model_zoo.py", m: true }, "284", "The six detectors plus the soft-voting ensemble, each a thin documented wrapper with its rationale in the docstring. The ensemble averages prefit members' probabilities rather than refitting them."],
  [{ t: "src/utils/config.py", m: true }, "230", "Every path, seed, hyper-parameter, class name and action-policy entry in one place. No module hard-codes a path, which is what makes the project portable and the report reproducible. Also holds the lite/full compute profile switch."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 14.3 — Models layer."),
  h2("14.4 Decision and evaluation layer"),
);
push(table([2400, 900, 5500], [
  ["File", "Lines", "What it does and why"],
  [{ t: "src/prevention/action_engine.py", m: true }, "258", "The prevention engine: the Decision record, the ActionEngine with its two thresholds and vectorised batch path, the append-only audit log, the simulated firewall rule, and the latency benchmark. Contribution 1 lives here."],
  [{ t: "src/evaluation/metrics.py", m: true }, "236", "Every metric, defined in security terms: false_alarm_rate, detection_rate, compute_metrics, per_class_report, confusion, threshold_sweep, best_threshold_under_far. The module docstring states the metric hierarchy so nobody has to guess which number to quote."],
  [{ t: "src/evaluation/evaluator.py", m: true }, "206", "Evaluation from stored predictions, the experiment log, the comparison table, and the Markdown renderers. Separating evaluation from training means metrics can be corrected or extended without retraining."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 14.4 — Decision and evaluation layer."),
  h2("14.5 Output layer"),
);
push(table([2600, 900, 5300], [
  ["File", "Lines", "What it does and why"],
  [{ t: "src/explainability/shap_explainer.py", m: true }, "194", "Global and local TreeSHAP, plus the natural-language renderer. Falls back to XGBoost's native pred_contribs when the shap package cannot parse a multi-class booster — same algorithm, no dependency on that library's model reader."],
  [{ t: "src/visualization/plots.py", m: true }, "310", "The ten report figures at 300 DPI with a colour-blind-safe palette. No plotting happens inside training or evaluation, so figures can be regenerated without retraining."],
  [{ t: "src/visualization/architecture.py", m: true }, "273", "Generates the architecture diagram from code, so it cannot drift out of date relative to the implementation."],
  [{ t: "src/visualization/concepts.py", m: true }, "≈300", "Generates the three explanatory diagrams used in this handbook."],
  [{ t: "src/utils/report_builder.py", m: true }, "228", "Auto-generates reports/RESULTS.md from the artefacts. The write-up is derived, never hand-edited, so it cannot drift from the code."],
  [{ t: "src/utils/logger.py", m: true }, "88", "Structured logging to stdout and to a file, plus a Timer context manager, so a long run leaves a complete audit trail."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 14.5 — Output layer."),
  h2("14.6 Tests"),
);
push(table([3000, 900, 4900], [
  ["File", "Lines", "What it protects"],
  [{ t: "tests/unit/test_metrics.py", m: true }, "94", "Encodes the base-rate trap as an executable assertion: an always-benign classifier scores 0.80 accuracy and 0.0 recall. Also checks FAR counts only benign rows, that detection rate is lenient across attack classes, threshold-sweep monotonicity, and that the FAR budget is respected."],
  [{ t: "tests/unit/test_smote.py", m: true }, "87", "Verifies the custom SMOTE against imbalanced-learn distributionally, checks the convex-combination property that defines the algorithm, and checks the single-sample fallback."],
  [{ t: "tests/unit/test_loader_and_engine.py", m: true }, "114", "Label normalisation across every mangled variant; that an unknown label fails loudly; that the action engine allows, blocks, alerts and abstains correctly; that batch and single decisions agree; and that the firewall rule is never executed."],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 14.6 — Test suite: 29 tests."),
  h2("14.7 Running it"),
  code("python -m venv ips_env  &&  ips_env\\Scripts\\activate"),
  code("pip install -r requirements.txt"),
  code("set PYTHONPATH=."),
  code("pytest tests/ -v          # 29 tests, all should pass"),
  code("python main.py --quick    # ~10 minute smoke run"),
  code("python main.py            # full pipeline"),
  code("python predict.py --random-attack   # single-flow demo"),
  p("Stages are idempotent, so an interrupted run resumes rather than restarting. All randomness is seeded at 42.", { after: 200 }),
);

// ═══════════════════════════════════════════════════════════════════════════
// 15. INTERVIEW QUESTIONS
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("15. Viva and Interview Question Bank"),
  p("Forty-six questions, grouped by theme, answered from the actual results of this project. Where a question has a trap in it, the trap is named."),
  h2("15.1 Fundamentals"),
);
[
  ["What is the difference between an IDS and an IPS?",
   "An IDS is passive and out-of-band: it receives a copy of traffic and can only raise an alert. An IPS is inline — all traffic passes through it — and it acts on its own decision by dropping, resetting or rate-limiting. The key implication is for the machine learning: because an IPS executes its predictions, a false positive is a dropped legitimate connection rather than an analyst's wasted time. That is why false alarm rate is a primary metric in my evaluation and why my system has a third outcome besides allow and block."],
  ["Why use machine learning instead of signatures?",
   "A signature engine can only detect attacks someone has already written a rule for, so it has zero detection capability against a novel attack — not low, zero, because no rule exists. Rule maintenance also does not scale: attackers automate variant generation while defenders write rules by hand. And encryption is removing the payload that signatures inspect, while leaving flow metadata intact. My best concrete argument is that SYN-flood-style and Slowloris-style denial of service sit at opposite extremes of flow duration and both are attacks, so no single threshold catches both — a tree ensemble catches both trivially."],
  ["What exactly is a flow, and what does your model see?",
   "A flow is the bidirectional exchange of packets sharing a five-tuple — source and destination address and port, plus protocol — within a timeout. CICFlowMeter converts each flow into 78 statistics: duration, packet and byte counts each way, inter-arrival time statistics, TCP flag counts, initial window sizes. My model never sees a packet, only that vector. So anything it can detect must be visible in those numbers, which is exactly why my web-attack classes perform worst — their payload is inside HTTPS and never appears in the features."],
  ["Where does an IPS sit in a network, and what are the risks?",
   "Inline, typically at a perimeter or segment boundary, so all traffic traverses it. Three risks follow: it is a single point of failure, so production deployments use fail-open hardware bypass; its inference time is added to every packet's round trip, which is why I measured p99 latency against a 1 ms budget; and its false positives are outages rather than inconveniences."],
  ["What is a zero-day attack and why does it matter here?",
   "An attack with no existing signature because nobody has seen it before. A signature engine has provably zero detection capability against it. A model that has learned the statistical shape of normal and attack traffic can still flag it if its behaviour differs from what it has learned — which is the central promise of the ML approach, though I want to be careful not to overclaim it, since I did not evaluate on truly novel attacks."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.2 Data and preprocessing"));
[
  ["Why CICIDS2017 and not NSL-KDD?",
   "CICIDS2017 is modern: it contains web attacks, botnet, infiltration and current DoS tooling, none of which exist in NSL-KDD, which derives from 1999 traffic. It is also flow-based, which matches the deployment model I am targeting. NSL-KDD remains valuable for comparability with older literature, and cross-dataset validation on it is scripted in my repository but not yet executed — so I do not claim generalisation."],
  ["Walk me through your preprocessing pipeline.",
   "Read the eight CSVs in chunks; clean — strip column names, convert infinities to missing values and drop those rows, normalise labels, drop identifier columns; remove exact duplicates globally using 64-bit row hashes; then stratified 70/30 split with seed 42; then a zero-variance filter fitted on training rows only, taking 78 features down to 70; then a standard scaler fitted incrementally on training rows only and applied to both splits. Resampling, where used, is training-only. The order is the correctness property."],
  ["What is data leakage, and how did you prevent it?",
   "Leakage is when information from the test set influences training, and it is dangerous because it produces better numbers rather than an error. I prevent three forms: the scaler is fitted on training rows only, resampling is training-only, and duplicates are removed before the split rather than after. And I did not just assert this — I measured it. 439 test rows, 0.0586 %, share features with a training row but carry a different label. That is label noise inherent to the dataset, and at that magnitude it cannot move any metric."],
  ["Why remove duplicates before the split rather than after?",
   "Because if an identical flow appears on both sides of the split, the model is being tested on a row it memorised, and the score is inflated. This dataset has 329,896 exact duplicates, 11.7 % of the corpus, so the effect would not be small."],
  ["Why did you drop the identifier columns?",
   "Flow ID, IP addresses and timestamps identify the flow rather than describe its behaviour. Leaving them in lets the model memorise the attack schedule of the testbed — it would score beautifully and learn nothing transferable. Engelen and colleagues document exactly this shortcut-learning risk on this dataset."],
  ["Why is stratified splitting mandatory here?",
   "Heartbleed has eleven flows in 2.5 million. An unstratified 70/30 split has a real chance of putting zero of them in the test set, which would make the class silently unevaluable — you would not get an error, just a missing row in the report."],
  ["You found problems in the dataset. What were they?",
   "Three. First, the three web-attack labels contain the bytes EF BF BD — the publishers' own export lost the separator, so no encoding recovers it and label matching has to ignore non-alphanumerics, or one class silently becomes two. Second, one row in the infiltration file has a null label; an unlabelled flow cannot be trained on or scored, so I drop and count it. Third, and most instructive, a working copy of one file was truncated — 44 MB against a true 83 MB. It parsed cleanly and produced 150,966 rows instead of 288,602 with no error at all. I caught it only by comparing byte sizes. The lesson is that verifying a parse succeeded is not verifying the input."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.3 Class imbalance"));
[
  ["Why is class imbalance a critical problem in intrusion detection?",
   "Because the cheapest way to minimise average error is to predict the majority class. On my corpus benign traffic is 82.96 %, so a model that predicts benign for every flow scores 82.96 % accuracy and detects zero attacks. That is not a hypothetical — it is a unit test in my repository. In a security context that failure mode is not a small inaccuracy; it is total failure of the system's purpose."],
  ["What is SMOTE and why did you cap it?",
   "SMOTE generates synthetic minority samples by interpolating between a real sample and one of its same-class nearest neighbours. Applied naively here it would turn eight real Heartbleed training flows into 1,450,578 synthetic ones — 99.9994 % of the class would be invented, and the model would learn the interpolation geometry of eight points rather than the attack. So I capped it at 20,000 per class and made it opt-in, and used balanced class weights as the primary mechanism instead. The consequence is a stronger result: my rare-class improvements were obtained without any synthetic data, so they cannot be dismissed as artefacts of oversampling."],
  ["Why did you write your own SMOTE?",
   "Because the reference implementation materialises the whole feature matrix and runs a nearest-neighbour search across all classes, which is expensive on 1.75 million training rows. SMOTE only ever interpolates within one minority class, so restricting the neighbour search to that class is mathematically identical and far cheaper. I verified it against imbalanced-learn in a unit test — matching per-feature mean and standard deviation — and separately asserted the convex-combination property that defines the algorithm."],
  ["Why must SMOTE be applied only to training data?",
   "Two reasons. The test set must represent the true data distribution, and synthetic rows would distort it. And generating synthetic samples before splitting places interpolations of test rows into training, which is leakage that directly inflates the reported score."],
  ["What is the difference between class weighting and resampling?",
   "Resampling changes the data — more minority rows or fewer majority rows. Weighting changes the loss function so that an error on a rare class costs proportionally more. Weighting fabricates nothing, which is why I preferred it here, and it also avoids the memory cost of expanding the training set."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.4 Models"));
[
  ["Why is XGBoost your primary model?",
   "Four reasons, and only the first is about accuracy. It is the consistent state of the art on tabular data. Its histogram-based training handles millions of rows in minutes. Its inference is a fixed number of shallow tree traversals, which is what puts my p99 latency at 0.886 ms and inside an inline budget. And TreeSHAP computes exact Shapley values for it in polynomial time, which is what makes per-flow explanation affordable rather than an offline curiosity."],
  ["Explain gradient boosting versus bagging.",
   "Bagging, as in Random Forest, trains many trees independently on bootstrap samples and averages them; it mainly reduces variance. Boosting, as in XGBoost, trains trees sequentially, each new tree fitting the errors the current ensemble still makes; it mainly reduces bias, and needs regularisation to avoid overfitting. That is why boosting usually edges out bagging on tabular data but is more sensitive to hyper-parameters."],
  ["Why include Logistic Regression at all if it performs badly?",
   "Because it sets the floor. Without a baseline you cannot say whether a complex model is worth its cost. And in my case it did more than that: its 23.9 % false alarm rate on the 15-class task is the single clearest demonstration in my project that accuracy is the wrong headline metric, since it also scores 0.7958 accuracy."],
  ["Why did the ensemble beat XGBoost, and by how much?",
   "By 0.0125 macro-F1 — 0.8814 against 0.8689. Soft voting averages the probability vectors of Random Forest, XGBoost and Logistic Regression. The members make partly uncorrelated errors, so averaging cancels some of them, particularly on the rare classes where a single model may be unstable. I used soft rather than hard voting deliberately, because averaging probabilities preserves the confidence information my prevention engine needs."],
  ["Why not just use deep learning?",
   "I tested that rather than asserting it. My MLP scores macro-F1 0.5390 against XGBoost's 0.8689 on identical data. A deeper network would likely close some of that gap, but it would add training cost and reduce interpretability, and on tabular data with 70 features there is no strong reason to expect it to win. For a security application where an analyst must trust and audit decisions, the tree ensemble plus exact SHAP is the better trade."],
  ["Why is your kernel SVM trained on only 15,007 samples?",
   "Kernel SVM training is quadratic to cubic in the number of samples; on two million flows the kernel matrix alone is infeasible. So it is trained on a stratified subsample — which is standard practice and which I disclose as a column in every results table. Importantly, it is still evaluated on the full 749,394-flow test set, so its row is comparable even though its training budget is not."],
  ["What is bias-variance trade-off in your models?",
   "Logistic Regression is high bias and low variance — it underfits a boundary that is genuinely non-linear, which is exactly what its 0.3955 macro-F1 shows. A deep network is low bias and high variance and can overfit. Random Forest and XGBoost sit between: the trees capture non-linearity while the ensemble averages away much of the variance. For an IPS I would rather slightly underfit than overfit, because an overfitted model fails unpredictably on live traffic that differs from the testbed."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.5 Metrics and evaluation"));
[
  ["Which metric matters most for an IPS, and why?",
   "Two are primary and they pull against each other. Detection rate, because a missed attack is the failure the system exists to prevent. And false alarm rate, because an IPS that disrupts legitimate traffic gets switched to detect-only mode, and a disabled IPS protects nothing. My design rule resolves the tension explicitly: maximise detection subject to a false alarm rate of at most one per cent. Macro-F1 is my secondary metric, and accuracy appears only for contrast."],
  ["Explain macro versus weighted averaging.",
   "Macro takes the unweighted mean of the per-class scores, so every class counts equally regardless of size. Weighted multiplies each class's score by its support, so large classes dominate. On my test set the ensemble scores 0.8814 macro-F1 and 0.9985 weighted — the same predictions. The weighted number would stay above 0.99 even if every rare attack class scored zero, which is precisely why I report the macro figure."],
  ["Why report PR-AUC as well as ROC-AUC?",
   "Because ROC-AUC's false-positive-rate axis has a denominator of 621,676 benign flows in my test set, so it looks excellent for almost any competent model — my XGBoost reaches 1.0000 to four decimal places, which tells you very little. Precision-recall curves are sensitive to the minority class and separate the models properly. Davis and Goadrich made this argument formally in 2006."],
  ["How do you compute the false alarm rate?",
   "FP divided by FP plus TN, computed over benign flows only: the fraction of benign traffic that was classified as any attack. I compute it that way deliberately, because operationally it does not matter which attack label caused a legitimate connection to be blocked — it was still blocked."],
  ["Your detection rate ignores which attack class was predicted. Is that not cheating?",
   "It is a deliberate choice and I report both views. For prevention purposes, calling a DDoS a PortScan still results in the flow being actioned, so binary detection rate is the operationally meaningful number. But per-class precision and recall are reported in full in the same chapter, so the confusion between attack classes is completely visible — it is not hidden inside the aggregate."],
  ["How did you choose the decision threshold?",
   "I swept it from 0.01 to 0.99, recorded detection rate and false alarm rate at every value, and selected the point that maximises detection subject to a false alarm rate of at most one per cent. For the ensemble that gives a threshold of 0.38, a detection rate of 0.9999 and a false alarm rate of 0.00897. An argmax classifier has exactly one operating point; an IPS should choose its own against a budget the operator sets."],
  ["How do you know your reported numbers are correct?",
   "I recomputed every metric independently from the stored prediction arrays using a plain scikit-learn implementation, separate from the code that produced them. Across all fourteen model-task records there were zero mismatches. That is in the report as a verification step, not as a claim."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.6 Architecture and system design"));
[
  ["Walk me through your architecture.",
   "Five layers. Ingestion reads and cleans the capture files and removes duplicates. Preprocessing splits first and then learns the feature filter and the scaler from training rows only. The detection engine holds six models behind one interface plus a soft-voting ensemble. The prevention engine turns probabilities into one of four actions using two separate thresholds. The final layer computes SHAP, writes the audit log, generates the figures and auto-generates the results document."],
  ["Why does your prevention engine use two thresholds?",
   "Because they answer different questions. The allow threshold acts on the probability that the flow is an attack at all — that is the detection operating point chosen against the false-alarm budget. The block threshold acts on the confidence in the specific predicted class — whether we know which attack, well enough to enforce automatically. A flow can be confidently an attack while the model is unsure which one; that flow should be reviewed, not actioned under the wrong policy. I found this during development: I had initially passed the false-alarm threshold in as the confidence threshold, which collapsed the uncertain band to zero and silently deleted my main contribution while still producing plausible numbers."],
  ["Is abstaining not just avoiding the hard cases?",
   "I measured both configurations on the same detector and test set. With two outcomes: 0.0462 % of attacks missed and 0.1337 % of benign traffic disrupted. With three outcomes: 0.0149 % missed and 0.0486 % disrupted, at a review cost of 1.62 % of traffic. Both error types improved. So on this data abstention does not trade one error for the other — it dominates the two-outcome policy at a stated cost."],
  ["What happens when your model is wrong?",
   "Two cases with different consequences. A false positive blocks legitimate traffic; the operator sees the audit-log entry with the SHAP attribution and can whitelist and correct it. A false negative lets an attack through, which is more dangerous and needs a second detection layer — my system does not claim to be a complete defence. The uncertain band exists precisely to keep the least reliable predictions out of the automatic path, and everything is logged for audit."],
  ["Why is the firewall action simulated rather than executed?",
   "A deliberate safety decision. Automatically applying firewall changes from a model's output is exactly how a false positive becomes an outage, and it is out of scope for an academic study on public benchmark data. The function returns the rule string; a unit test asserts that nothing executes it. Every other part of the decision path — thresholds, policy, severity, audit trail — is fully implemented and measured."],
  ["How would this scale to a large enterprise network?",
   "Horizontally. Inference is stateless per flow, so preprocessing and scoring workers can be replicated behind a high-throughput ingestion queue; my measured batch throughput is 112,054 flows per second on two cores for the 15-class model. The model itself is small — a serialised XGBoost booster — so it can be cached and shared. The parts that would need real work are stateful: drift monitoring, model rollout, and the analyst queue for the uncertain band."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.7 Results and comparison"));
[
  ["Summarise your headline result.",
   "On the 15-class task a soft-voting ensemble reaches macro-F1 0.8814 with detection rate 0.9995 and false alarm rate 0.00135, on 749,394 held-out flows. On binary detection XGBoost reaches macro-F1 0.9983 at a false alarm rate of 0.00108. The prevention policy misses 0.0149 % of attacks and disrupts 0.0486 % of benign traffic at a review cost of 1.62 %. Inference is 0.432 ms median, 0.886 ms at p99."],
  ["How does that compare with published work?",
   "The closest comparable publication reports XGBoost on CICIDS2017 at 99.84 % accuracy and macro-F1 0.83. My XGBoost gets essentially identical accuracy — 0.9985 — with macro-F1 0.8689, and my ensemble reaches 0.8814. The accuracy agreement is a useful sanity check that my pipeline is not producing anomalous results; the macro-F1 gap is the contribution, and it comes from class weighting and ensembling rather than from any change to the features."],
  ["Your weighted F1 beats the dataset authors' reported figure. Is your system better?",
   "No, and I would not claim that. Weighted F1 is dominated by the benign class at 83 % of my test set; a model can score above 0.99 on it while failing on every rare attack. The dataset authors also reported aggregated metrics on a different split with different preprocessing. The comparison that carries information is per class, which is why I compare against Engelen and colleagues' per-class Random Forest results on the same original files."],
  ["Where do you actually beat the published per-class baseline?",
   "On the rare, hard classes: SQL Injection +0.39 F1, Heartbleed +0.23, XSS +0.224, Bot +0.175, Infiltration +0.032. On the easy majority classes we are indistinguishable, both around 0.99 — which is expected and is not a contribution. Web Brute Force is 0.017 lower. And the rare-class gains came from class weighting and ensembling, with no synthetic data."],
  ["Your Bot precision is only 0.64. Is that not bad?",
   "It is a deliberate choice, and the comparison makes the point. The published baseline has precision 0.92 and recall 0.45 — it misses more than half of all botnet flows. Mine has precision 0.6386 and recall 0.9863 — it catches 98.6 % and pays in false positives. For a prevention system that is the right direction: a missed command-and-control beacon is a live compromise, while a false positive is a reviewable alert. And it is exactly why low-confidence decisions go to review rather than straight to a blocking rule."],
  ["Why are your two web-attack classes so weak?",
   "Because those classes are broken in the source data, and my confusion matrix independently shows it. Of 441 true Brute Force flows, 98 are predicted XSS; of 196 XSS flows, 115 are predicted Brute Force. Engelen and colleagues found that both classes consist largely of flows with no forward payload — the attack was never executed inside them — so they are genuinely indistinguishable at flow level. No model working on these CSVs can fix that; only regenerating the flows from the packet captures can."],
  ["You report F1 of 1.0 on Heartbleed. That is perfect detection, isn't it?",
   "No — and this is the trap I would flag myself. There are three Heartbleed flows in the test set. A single flow moves that F1 score by a third. I mark every class with fewer than twelve test flows explicitly and describe those rows as anecdotal, not evidence. The same caveat applies to SQL Injection with six and Infiltration with eleven."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.8 Trap questions and limitations"));
[
  ["Your accuracy is 99.85 %. That is excellent, isn't it?",
   "Accuracy is the wrong headline here and I would not lead with it. Predicting benign for everything scores 82.96 % on this corpus. My macro-F1 is 0.8689 for XGBoost and 0.8814 for the ensemble, and that gap between 0.9985 and 0.8689 on identical predictions is the class-imbalance problem made visible. The numbers I would defend are macro-F1, detection rate and false alarm rate."],
  ["Could an attacker fool your model?",
   "Yes. That is called an adversarial attack, and my threat model explicitly assumes a black-box adversary who does not know the model. An adversary who does know the decision boundary could pad packets or adjust timing to push a flow across it. Defences include adversarial training, ensemble diversity and input validation. I did not evaluate this, and I state it as a limitation rather than claiming robustness I did not measure."],
  ["Your results are untuned. Why should I take them seriously?",
   "Because untuned makes them conservative, not weak. I ran no hyper-parameter search — a five-fold randomised search over the XGBoost grid is hundreds of model fits and was not feasible in my compute budget. So my macro-F1 of 0.8814 is a lower bound, and it already exceeds the 0.83 published for XGBoost on this dataset. Tuning is the clearest improvement available and it is the first item in my future work."],
  ["You have no cross-validation. How do I know this is not a lucky split?",
   "You would be right to push on that. It is a single stratified 70/30 hold-out with a fixed seed. With 749,394 test flows the variance on the aggregate metrics is small, but the rare classes — Heartbleed with three test flows — have essentially no statistical power, and I say so explicitly wherever those numbers appear. Repeated stratified splits with seed variation is the cheapest remedy and is in my future work."],
  ["Would this work on real enterprise traffic?",
   "I cannot claim that, and I would not. CICIDS2017 is a simulated testbed, and Engelen and colleagues document substantial artefacts in it — 25.9 % of the corpus is TCP appendices with no attack semantics, and labelling marks failed connections as attacks. Part of my measured performance on TCP-based classes is therefore attributable to artefacts rather than attack behaviour. Validating on real traffic is a genuinely different project."],
  ["Why do your models have different training-set sizes? Is that a fair comparison?",
   "The training budgets are unequal and I disclose them as a column in every table. The evaluation is not unequal: every model is scored on the identical full 749,394-flow test set. So the comparison is fair as an evaluation even where the training budgets differ, and the reader can see exactly what produced each number. The cause was a two-core, time-limited environment, and the ordering of models matches published literature, so the constraint did not distort the qualitative conclusion."],
  ["What is the weakest part of your project?",
   "Two things, and I would rather name them than have them found. No hyper-parameter tuning and no cross-validation — both compute-bound rather than design-bound. After that, the fact that cross-dataset validation on NSL-KDD is scripted but not executed, which means the generalisation claim in my research gap statement is still an objective and not a result."],
].forEach(([q, a]) => push(...qa(q, a)));

push(h2("15.9 Code and engineering"));
[
  ["How is your project structured?",
   "Five layers matching the architecture, each an independent package: data, models, evaluation, prevention, explainability, plus utilities and visualisation. One entry point runs five idempotent stages. Every model implements one abstract interface, which is what makes the comparison table apples-to-apples. Configuration — paths, seeds, hyper-parameters, the action policy — lives in a single module, so nothing hard-codes a path."],
  ["How do you handle a dataset larger than memory?",
   "The loader reads chunk by chunk, downcasts to float32 immediately, and appends to disk, so peak memory is roughly one file. The clean corpus is stored as a numpy memmap and never fully loaded. The scaler is fitted incrementally over chunks. Scoring runs in batches over the memmap. On this machine the naive approach — concatenating eight DataFrames — would have exceeded memory before training even started."],
  ["What would break if I ran this on a different machine?",
   "Very little, by design. Every path comes from the configuration module, with an environment variable to redirect the multi-gigabyte intermediates to a fast local disk if the project sits on a slow or networked volume. The compute profile is a single environment variable. The seed is fixed, so the split and every model are reproducible."],
  ["How did you test something like a false alarm rate?",
   "The most important test in the repository constructs 800 benign and 200 attack rows, predicts benign for everything, and asserts that accuracy is exactly 0.80 while recall is exactly 0.0. That encodes the base-rate trap as an executable assertion, so if anyone ever changes the metric code in a way that hides this failure mode, the test fails. Other tests cover the SMOTE convex-combination property, label normalisation across every mangled variant, and the guarantee that the firewall rule is never executed."],
  ["Why generate your diagrams from code?",
   "So they cannot drift. A hand-drawn architecture diagram becomes wrong the first time you refactor and nobody notices. Mine is a Python module: every box names the implementing module and every annotated number is read from the measured results, so regenerating it after a change keeps the documentation honest."],
].forEach(([q, a]) => push(...qa(q, a)));

// ═══════════════════════════════════════════════════════════════════════════
// 16. LIMITATIONS + FUTURE WORK
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("16. Limitations and Future Work"),
  h2("16.1 Limitations, stated plainly"),
);
push(table([2800, 4500, 1500], [
  ["Limitation", "What it means", "Severity"],
  ["No hyper-parameter tuning", "All models use fixed defaults; the reported macro-F1 is a lower bound, not an optimum", { t: "Material", b: true, c: RED }],
  ["No cross-validation", "Single stratified hold-out, so no confidence intervals; rare classes have no statistical power", { t: "Material", b: true, c: RED }],
  ["No cross-dataset validation", "NSL-KDD scripted but not executed, so generalisation is an objective, not a result", { t: "Material", b: true, c: RED }],
  ["Rare-class figures are anecdotal", "Heartbleed 3 test flows, SQL Injection 6, Infiltration 11", { t: "Disclosed", c: AMBER }],
  ["Reduced compute profile", "Smaller ensembles and capped training sets; scores are conservative", { t: "Disclosed", c: AMBER }],
  ["Dataset artefacts", "25.9 % TCP appendices and IP-and-time-window labelling set a ceiling on any model using these files", { t: "External", c: AMBER }],
  ["No adversarial evaluation", "The threat model assumes a black-box adversary; a white-box attacker is not defended against", { t: "Scope", c: AMBER }],
  ["Simulated testbed", "CICIDS2017 is generated traffic; transfer to production networks is unproven", { t: "Scope", c: AMBER }],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 16.1 — Limitations. The three material ones are compute-bound, not design-bound."),
  h2("16.2 Future work, ordered by cost rather than ambition"),
  num("Hyper-parameter optimisation — randomised search with stratified five-fold cross-validation scoring on macro-F1. The single clearest improvement available."),
  num("Repeated splits and cross-validation, to attach confidence intervals to every reported metric."),
  num("Cross-dataset validation on NSL-KDD and UNSW-NB15: train on one, test on the other. Already scripted; needs only the download."),
  num("Re-run on the corrected CICIDS2017 published by Engelen et al. Running the identical pipeline over both versions would separate genuine model quality from dataset artefact, which no single-version study can do — this is the most interesting item on the list."),
  num("Adversarial robustness analysis: extend the threat model to a white-box adversary and measure the feature perturbation needed to cross the boundary."),
  num("Sequence models for botnet beaconing. Periodicity spans many flows, so per-flow features capture it weakly; an attention-based or recurrent model over flow sequences is the natural next representation."),
  num("Deployment engineering: live capture through CICFlowMeter, real enforcement behind a fail-open bypass, and drift monitoring."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 17. GLOSSARY
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("17. Glossary"),
);
push(table([2300, 6500], [
  ["Term", "Meaning in this project"],
  ["Flow", "Bidirectional packet exchange sharing a 5-tuple within a timeout — the unit of classification"],
  ["CICFlowMeter", "Tool that converts captured packets into 78 per-flow statistical features"],
  ["IDS / IPS", "Detection (passive, alerts) versus prevention (inline, acts)"],
  ["Detection Rate", "Recall over attack flows — the share of attacks flagged as some attack"],
  ["False Alarm Rate (FAR)", "FP / (FP + TN) over benign traffic — the share of legitimate traffic disturbed"],
  ["Macro-F1", "Unweighted mean of per-class F1, so rare classes count equally"],
  ["PR-AUC", "Area under the precision-recall curve; the honest ranking metric under imbalance"],
  ["SMOTE", "Synthetic Minority Over-sampling Technique — generates minority samples by interpolation"],
  ["Class weighting", "Making errors on rare classes cost more in the loss function, instead of resampling"],
  ["Data leakage", "Test-set information influencing training; inflates scores without raising an error"],
  ["Stratified split", "Splitting so that every class keeps its proportion in both halves"],
  ["Soft voting", "Averaging class probabilities across models, preserving confidence information"],
  ["SHAP / TreeSHAP", "Feature attribution from cooperative game theory; TreeSHAP computes it exactly for trees in polynomial time"],
  ["Operating point", "The chosen decision threshold, selected here against a false-alarm budget"],
  ["TCP appendix", "Extra flow created when CICFlowMeter closes a TCP flow on the first FIN; 25.9 % of CICIDS2017"],
  ["Base-rate fallacy", "Judging a detector by accuracy when the positive class is rare, hiding total failure"],
], { numAlign: AlignmentType.LEFT }));
push(
  tcap("Table 17.1 — Glossary of terms used in this handbook."),
  h2("17.1 Where everything lives"),
);
push(table([3400, 5400], [
  ["Artefact", "Contents"],
  [{ t: "reports/RESULTS.md", m: true }, "Auto-generated results; every number read back from stored artefacts"],
  [{ t: "reports/model_comparison.csv", m: true }, "Headline comparison table, all models and both tasks"],
  [{ t: "reports/experiment_log.json", m: true }, "Full records including per-class reports and confusion matrices"],
  [{ t: "reports/decision_log.jsonl", m: true }, "Append-only audit trail of enforcement decisions with SHAP attributions"],
  [{ t: "reports/figures/", m: true }, "36 figures at 300 DPI, including the architecture and concept diagrams"],
  [{ t: "research/Research.md", m: true }, "Comparison against published work, per class"],
  [{ t: "research/deviation.md", m: true }, "Deviation register — 13 entries with impact ratings"],
  [{ t: "docs/RUNBOOK.md", m: true }, "How to run everything and what to verify before trusting a result"],
], { numAlign: AlignmentType.LEFT }));
push(tcap("Table 17.2 — Where each artefact lives in the repository."));

// ═══════════════════════════════════════════════════════════════════════════
// DOCUMENT
// ═══════════════════════════════════════════════════════════════════════════
const doc = new Document({
  creator: "Md Humayun",
  title: "IPS-ML / ShieldNet — Project Handbook",
  description: "Complete project explanation: problem, concepts, architecture, results, code and viva preparation",
  numbering: {
    config: [
      {
        reference: "hb-bullets",
        levels: [
          { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 520, hanging: 260 } } } },
          { level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 900, hanging: 260 } } } },
        ],
      },
      {
        reference: "hb-nums",
        levels: [
          { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 560, hanging: 300 } } } },
        ],
      },
    ],
  },
  styles: { default: { document: { run: { font: SANS, size: 22 } } } },
  sections: [{
    properties: {
      page: {
        size: { width: convertInchesToTwip(8.27), height: convertInchesToTwip(11.69) },
        margin: {
          top: convertInchesToTwip(0.95), bottom: convertInchesToTwip(0.95),
          left: convertInchesToTwip(1.1), right: convertInchesToTwip(0.95),
        },
      },
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          alignment: AlignmentType.RIGHT, spacing: { after: 120 },
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "CCD5E0", space: 6 } },
          children: [new TextRun({
            text: "IPS-ML / ShieldNet  ·  Project Handbook  ·  Md Humayun, SVNIT Surat",
            font: SANS, size: 16, color: GREY,
          })],
        })],
      }),
    },
    footers: {
      default: new Footer({
        children: [new Paragraph({
          alignment: AlignmentType.CENTER,
          children: [new TextRun({ children: [PageNumber.CURRENT], font: SANS, size: 18, color: GREY })],
        })],
      }),
    },
    children: kids,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(OUT, buf);
  console.log("Wrote " + OUT + "  (" + (buf.length / 1024).toFixed(0) + " KB)");
});
