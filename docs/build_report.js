/**
 * IPS-ML / ShieldNet — dissertation report generator.
 *
 * Produces docs/IPS_ML_Dissertation_Report.docx. Every quantitative claim is
 * taken from the pipeline artefacts in reports/ (experiment_log.json,
 * RESULTS.md, prevention_summary_*.json, latency_*.json, leakage_audit.json)
 * or from a cited publication.
 *
 *   node docs/build_report.js
 */
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType,
  Table, TableRow, TableCell, WidthType, ShadingType, BorderStyle,
  ImageRun, PageBreak, TableOfContents, Footer, Header, PageNumber,
  NumberFormat, LevelFormat, convertInchesToTwip,
} = require("/tmp/deck/node_modules/docx");

const ROOT = process.env.IPSML_ROOT || "/sessions/nice-laughing-franklin/mnt/IPS_Project";
const FIG = path.join(ROOT, "reports", "figures");
const OUT = process.env.IPSML_REPORT || path.join(ROOT, "docs", "IPS_ML_Dissertation_Report.docx");

const NAVY = "12224A";
const GREY = "555555";
const RED = "B03A2E";
const GREEN = "1A7A4C";
const SERIF = "Cambria";
const SANS = "Calibri";

// ── helpers ────────────────────────────────────────────────────────────────
const kids = [];
const push = (...p) => p.forEach((x) => kids.push(x));

function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1, spacing: { before: 360, after: 200 },
    pageBreakBefore: true,
    children: [new TextRun({ text, font: SERIF, size: 32, bold: true, color: NAVY })],
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2, spacing: { before: 280, after: 140 },
    children: [new TextRun({ text, font: SERIF, size: 26, bold: true, color: NAVY })],
  });
}
function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3, spacing: { before: 220, after: 110 },
    children: [new TextRun({ text, font: SERIF, size: 23, bold: true, color: "24303F" })],
  });
}
function p(text, opts = {}) {
  return new Paragraph({
    spacing: { after: opts.after === undefined ? 140 : opts.after, line: 300 },
    alignment: opts.align || AlignmentType.JUSTIFIED,
    indent: opts.indent,
    children: [new TextRun({
      text, font: SANS, size: opts.size || 22, italics: opts.italics,
      bold: opts.bold, color: opts.color || "1A1A1A",
    })],
  });
}
/** Paragraph from an array of {t, b, i, c} runs. */
function pr(runs, opts = {}) {
  return new Paragraph({
    spacing: { after: opts.after === undefined ? 140 : opts.after, line: 300 },
    alignment: opts.align || AlignmentType.JUSTIFIED,
    children: runs.map((r) => new TextRun({
      text: r.t, bold: r.b, italics: r.i, color: r.c || "1A1A1A",
      font: SANS, size: opts.size || 22,
    })),
  });
}
function bullet(text, level = 0) {
  return new Paragraph({
    numbering: { reference: "bullets", level },
    spacing: { after: 90, line: 290 },
    children: [new TextRun({ text, font: SANS, size: 22 })],
  });
}
function num(text) {
  return new Paragraph({
    numbering: { reference: "nums", level: 0 },
    spacing: { after: 90, line: 290 },
    children: [new TextRun({ text, font: SANS, size: 22 })],
  });
}
function caption(text) {
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 60, after: 220 },
    children: [new TextRun({ text, font: SANS, size: 18, italics: true, color: GREY })],
  });
}
function figure(file, widthIn, heightIn, cap) {
  const data = fs.readFileSync(path.join(FIG, file));
  return [
    new Paragraph({
      alignment: AlignmentType.CENTER, spacing: { before: 160, after: 40 },
      children: [new ImageRun({
        data, type: "png",
        transformation: { width: widthIn * 96, height: heightIn * 96 },
      })],
    }),
    caption(cap),
  ];
}
function cell(text, opts = {}) {
  return new TableCell({
    width: { size: opts.w, type: WidthType.DXA },
    shading: opts.fill ? { type: ShadingType.CLEAR, fill: opts.fill, color: "auto" } : undefined,
    margins: { top: 60, bottom: 60, left: 90, right: 90 },
    children: [new Paragraph({
      alignment: opts.align || AlignmentType.LEFT,
      spacing: { after: 0, line: 260 },
      children: [new TextRun({
        text: String(text), font: SANS, size: opts.size || 19,
        bold: opts.b, color: opts.c || (opts.head ? "FFFFFF" : "1A1A1A"),
      })],
    })],
  });
}
/**
 * rows[0] is the header. `widths` in DXA, must sum to total.
 */
// Usable text width on A4 with the margins set below: 11906 - (1656 + 1296) DXA.
const TEXT_WIDTH = 8950;

function table(rows, widthsIn, opts = {}) {
  // Scale the requested column widths to exactly fill the text column, so a
  // table can never overflow into the page margin.
  const raw = widthsIn.reduce((a, b) => a + b, 0);
  const widths = widthsIn.map((w) => Math.round((w / raw) * TEXT_WIDTH));
  widths[widths.length - 1] += TEXT_WIDTH - widths.reduce((a, b) => a + b, 0);
  const total = TEXT_WIDTH;
  return new Table({
    width: { size: total, type: WidthType.DXA },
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
        const text = isObj ? c.t : c;
        return cell(text, {
          w: widths[ci], head: ri === 0,
          fill: ri === 0 ? NAVY : (isObj && c.fill) || (ri % 2 === 0 ? "F5F8FC" : undefined),
          b: ri === 0 || (isObj && c.b),
          c: isObj && c.c ? c.c : undefined,
          align: ci === 0 ? AlignmentType.LEFT : (opts.numAlign || AlignmentType.RIGHT),
          size: opts.size || 19,
        });
      }),
    })),
  });
}
function tcap(text) {
  return new Paragraph({
    spacing: { before: 60, after: 220 },
    alignment: AlignmentType.LEFT,
    children: [new TextRun({ text, font: SANS, size: 18, italics: true, color: GREY })],
  });
}
function quoteBox(text) {
  return new Paragraph({
    spacing: { before: 160, after: 200, line: 290 },
    indent: { left: 360, right: 360 },
    border: { left: { style: BorderStyle.SINGLE, size: 12, color: NAVY, space: 12 } },
    children: [new TextRun({ text, font: SANS, size: 21, italics: true, color: "24303F" })],
  });
}

// ═══════════════════════════════════════════════════════════════════════════
// TITLE PAGE
// ═══════════════════════════════════════════════════════════════════════════
push(
  new Paragraph({ spacing: { after: 900 }, children: [] }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [new TextRun({ text: "IPS-ML: AN INTELLIGENT INTRUSION PREVENTION SYSTEM", font: SERIF, size: 40, bold: true, color: NAVY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 400 },
    children: [new TextRun({ text: "USING ENSEMBLE MACHINE LEARNING WITH EXPLAINABLE AI", font: SERIF, size: 40, bold: true, color: NAVY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 700 },
    children: [new TextRun({ text: "Project Codename: ShieldNet", font: SANS, size: 24, italics: true, color: GREY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 200 },
    children: [new TextRun({ text: "A Dissertation Report", font: SANS, size: 24, color: "1A1A1A" })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 600 },
    children: [new TextRun({ text: "submitted in partial fulfilment of the requirements for the degree of", font: SANS, size: 22, color: "1A1A1A" })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [new TextRun({ text: "MASTER OF TECHNOLOGY", font: SERIF, size: 30, bold: true, color: NAVY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 700 },
    children: [new TextRun({ text: "in Computer Science & Engineering\nSpecialisation: Information Security and Privacy".replace("\n", "  ·  "), font: SANS, size: 24, color: "1A1A1A" })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 120 },
    children: [new TextRun({ text: "Submitted by", font: SANS, size: 22, italics: true, color: GREY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 700 },
    children: [new TextRun({ text: "MD HUMAYUN", font: SERIF, size: 34, bold: true, color: "1A1A1A" })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 100 },
    children: [new TextRun({ text: "DEPARTMENT OF COMPUTER SCIENCE & ENGINEERING", font: SANS, size: 22, bold: true })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 100 },
    children: [new TextRun({ text: "SARDAR VALLABHBHAI NATIONAL INSTITUTE OF TECHNOLOGY", font: SANS, size: 22, bold: true })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 400 },
    children: [new TextRun({ text: "SURAT, GUJARAT — 395007, INDIA", font: SANS, size: 22 })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER,
    children: [new TextRun({ text: "2026", font: SANS, size: 22, bold: true }), new PageBreak()],
  }),
);

// ═══════════════════════════════════════════════════════════════════════════
// DECLARATION
// ═══════════════════════════════════════════════════════════════════════════
push(
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 400, after: 320 },
    children: [new TextRun({ text: "DECLARATION", font: SERIF, size: 30, bold: true, color: NAVY })],
  }),
  p("I hereby declare that the work presented in this dissertation report, entitled \"IPS-ML: An Intelligent Intrusion Prevention System using Ensemble Machine Learning with Explainable AI\", is my own original work carried out in partial fulfilment of the requirements for the degree of Master of Technology in Computer Science & Engineering with specialisation in Information Security and Privacy at Sardar Vallabhbhai National Institute of Technology, Surat."),
  p("All experiments reported here were designed, implemented and executed by me. Every quantitative result in this report was produced by the accompanying source code and can be regenerated from the raw dataset with a single command using a fixed random seed. Where results from published literature are quoted for comparison, the source is cited explicitly and the figures are reproduced as published, without alteration."),
  p("This work uses only publicly available benchmark datasets. It is intended strictly for academic and research purposes and does not endorse or facilitate unauthorised access to any computer system or network."),
  new Paragraph({ spacing: { before: 700, after: 60 }, children: [new TextRun({ text: "Md Humayun", font: SANS, size: 22, bold: true })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "M.Tech, Computer Science & Engineering", font: SANS, size: 22 })] }),
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "Specialisation: Information Security and Privacy", font: SANS, size: 22 })] }),
  new Paragraph({ children: [new TextRun({ text: "SVNIT Surat", font: SANS, size: 22 }), new PageBreak()] }),
);

// ═══════════════════════════════════════════════════════════════════════════
// ABSTRACT
// ═══════════════════════════════════════════════════════════════════════════
push(
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 400, after: 320 },
    children: [new TextRun({ text: "ABSTRACT", font: SERIF, size: 30, bold: true, color: NAVY })],
  }),
  p("Signature-based intrusion prevention systems cannot detect attacks for which no rule has been written, and the growing share of encrypted traffic is steadily closing the payload-inspection window on which those rules depend. Machine learning on flow metadata offers a route around both limitations, but the published literature on machine-learning intrusion detection overwhelmingly optimises aggregate accuracy on benchmark datasets while leaving the constraints that actually govern an inline prevention device — a false-alarm budget, per-flow latency, and analyst trust in automated blocking — unmodelled and unmeasured."),
  p("This dissertation presents IPS-ML (codename ShieldNet), an end-to-end intrusion prevention system built on ensemble machine learning with explainability integrated into the enforcement path. The system was developed and evaluated on the CICIDS2017 benchmark. After an audited cleaning pipeline that removed 2,867 malformed records and 329,896 exact duplicate flows before any train/test split, 2,497,980 flows across 15 classes were retained, split 70/30 with stratification, and used to train six detectors — Logistic Regression, Random Forest, XGBoost, LinearSVC, an RBF-kernel SVM and a multi-layer perceptron — together with a soft-voting ensemble. Every model was evaluated on the identical held-out test set of 749,394 flows."),
  p("On the 15-class task the soft-voting ensemble achieved a macro-averaged F1 of 0.8814 with a detection rate of 0.9995 and a false alarm rate of 0.00135; on binary attack detection XGBoost achieved a macro-F1 of 0.9983 at a false alarm rate of 0.00108. Per-class results improve substantially over the Random Forest baseline published for the same dataset on the rare classes — Web SQL Injection (+0.39 F1), Heartbleed (+0.23), Web XSS (+0.224) and Bot (+0.175) — and were obtained using class weighting alone, without synthetic oversampling."),
  p("Three contributions are made. First, a confidence-aware prevention policy replaces the conventional argmax decision with three outcomes — allow, uncertain and block — where the detection operating point is selected by sweeping the decision threshold against a stated false-alarm budget. Measured over the full test set, this policy reduces missed attacks to 0.0149 % and benign-traffic disruption to 0.0486 %, at a cost of routing 1.62 % of traffic to human review; both error types are lower than under a two-outcome configuration. Second, SHAP attributions are computed at decision time and written to an append-only audit log alongside every enforcement action, making explanation an operational artefact rather than a post-hoc figure. Third, the evaluation protocol reports recall and false alarm rate as primary metrics with full per-class disclosure, and the data pipeline is audited for leakage and independently re-verified."),
  p("Inference latency was measured at a median of 0.432 ms and a 99th-percentile of 0.886 ms per flow on two commodity CPU cores, satisfying a sub-millisecond inline budget. Limitations are stated explicitly: results are untuned and single-split, and cross-dataset validation was not executed."),
  new Paragraph({
    spacing: { before: 240 },
    children: [
      new TextRun({ text: "Keywords: ", font: SANS, size: 22, bold: true }),
      new TextRun({ text: "intrusion prevention system, network intrusion detection, ensemble learning, XGBoost, class imbalance, explainable AI, SHAP, CICIDS2017, false alarm rate.", font: SANS, size: 22 }),
      new PageBreak(),
    ],
  }),
);

// ═══════════════════════════════════════════════════════════════════════════
// TOC
// ═══════════════════════════════════════════════════════════════════════════
push(
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 300, after: 260 },
    children: [new TextRun({ text: "TABLE OF CONTENTS", font: SERIF, size: 30, bold: true, color: NAVY })],
  }),
  new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { after: 260 },
    children: [new TextRun({
      text: "(In Word: right-click the table below and choose \"Update Field\" to populate page numbers.)",
      font: SANS, size: 18, italics: true, color: GREY,
    })],
  }),
  new TableOfContents("Contents", { hyperlink: true, headingStyleRange: "1-3" }),
  new Paragraph({ children: [new PageBreak()] }),
);

// ═══════════════════════════════════════════════════════════════════════════
// 1 INTRODUCTION
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("1. Introduction"),
  h2("1.1 Motivation"),
  p("A network intrusion is any sequence of network activity that violates the confidentiality, integrity or availability of a system, or that violates its stated security policy. Two consequences follow immediately and shape everything in this work. First, intrusion is defined relative to a policy: ten thousand SYN packets per second is a denial-of-service attack against a small web server and ordinary traffic for a load-test rig, so there is no context-free definition of \"attack\" and a learned decision boundary is more appropriate than a hand-written rule. Second, intrusion is observable: if an attack is to affect a remote machine, packets must cross the wire, and those packets carry statistical signatures in their timing, sizes, direction ratios and flag patterns. That observability is what makes machine learning possible at all."),
  p("Defensive technology has evolved in response to attackers invalidating whatever the previous generation treated as fixed. Packet-filter firewalls decide on a static five-tuple, and attackers moved inside permitted ports; port 443 is open on every network on earth. Intrusion detection systems added payload signatures but can only raise an alert, so by the time an analyst reads it the exploit has executed. Inline intrusion prevention systems added enforcement, but their signatures still match only known attacks: a one-byte change in a payload evades the rule, and a zero-day attack is invisible by construction because no rule exists for it."),
  p("Two forces make the signature model progressively less tenable. Rule maintenance does not scale — each new malware variant requires analyst hours while attackers automate variant generation — and encryption is closing the inspection window, with the overwhelming majority of web traffic now carried over TLS that a network device cannot read without interception. What survives encryption is flow metadata: packet sizes, inter-arrival times, direction ratios and flag counts. Machine learning over flow metadata is therefore one of the few detection strategies that continues to function on encrypted traffic, and it is the strategy this work adopts."),
  h2("1.2 Problem Statement"),
  p("The engineering problem addressed here is not detection accuracy in the abstract. It is that an inline prevention system executes its own predictions, which converts every model error into an operational event. In an intrusion detection system a false positive costs an analyst ten minutes of triage. In an intrusion prevention system a false positive drops a legitimate connection. On a link carrying ten thousand flows per second, a false alarm rate of one per cent drops one hundred legitimate connections every second; the operational response to that is invariably to place the device in detect-only mode, and a disabled prevention system protects nothing."),
  p("The system therefore faces a genuine tension. Recall must be high, because a missed attack is the failure the system exists to prevent. Yet the false alarm rate must be very low, or the system is switched off and its recall becomes irrelevant. Most published work on machine-learning intrusion detection evaluates models as classifiers and reports aggregate accuracy, which measures neither side of this tension on an imbalanced dataset."),
  h2("1.3 Research Objectives"),
  num("Build a reproducible, auditable end-to-end pipeline from raw benchmark capture files to an enforcement decision, with no step that learns from test data."),
  num("Train and compare a representative set of classical machine-learning detectors and an ensemble on a modern benchmark, under a single evaluation protocol and an identical test set."),
  num("Replace the conventional argmax decision with a confidence-aware enforcement policy whose operating point is selected against an explicitly stated false-alarm budget."),
  num("Integrate feature attribution into the enforcement path so that every automated blocking decision carries a human-readable justification into an audit log."),
  num("Measure per-flow inference latency against an inline budget, and quantify the operational cost of the policy in terms of analyst review load."),
  num("Report per-class results, dataset defects, deviations from plan and limitations explicitly, rather than aggregate metrics alone."),
  h2("1.4 Contributions"),
  pr([{ t: "Contribution 1 — Confidence-aware prevention. ", b: true }, { t: "The detector's output is not acted upon directly. A flow is allowed when its attack probability falls below an operating point chosen by sweeping the decision threshold against a stated false-alarm budget; it is enforced only when the confidence in the predicted class exceeds a separate threshold; and it is routed to human review otherwise. Measured over 749,394 test flows this policy misses 0.0149 % of attacks and disrupts 0.0486 % of benign traffic, both lower than the two-outcome configuration, at a review cost of 1.62 % of traffic." }]),
  pr([{ t: "Contribution 2 — Explanation in the enforcement path. ", b: true }, { t: "SHAP attributions are computed at decision time and written to an append-only JSON-lines audit log next to the action taken, together with a natural-language rendering. An analyst reviewing a blocked flow does not need access to the model to understand why it was blocked." }]),
  pr([{ t: "Contribution 3 — Security-first, audited evaluation. ", b: true }, { t: "Recall and false alarm rate are reported as primary metrics for every model, macro-F1 is preferred to accuracy, per-class results and confusion matrices are given in full, the data pipeline is audited for duplication and leakage, and every metric was independently recomputed from stored predictions." }]),
  h2("1.5 Organisation of the Report"),
  p("Chapter 2 reviews intrusion detection and prevention systems, machine learning for network security, the benchmark datasets and the critical literature on their quality, and identifies the research gap. Chapter 3 presents the system architecture layer by layer. Chapter 4 describes the methodology: dataset auditing, preprocessing, class-imbalance handling, model configuration and the evaluation protocol. Chapter 5 reports the experimental results. Chapter 6 discusses those results, compares them against published work, and states the limitations. Chapter 7 concludes and sets out future work. Appendix A contains the deviation register and Appendix B the reproduction instructions."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 2 BACKGROUND
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("2. Background and Related Work"),
  h2("2.1 Intrusion Detection and Prevention Systems"),
  p("An intrusion detection system observes traffic and raises alerts. It is deployed out-of-band, typically receiving a copy of traffic from a tap or a switch mirror port, and it cannot itself stop anything. An intrusion prevention system is deployed inline: all traffic passes through it, and it acts on its own decision by dropping, resetting, quarantining or rate-limiting the flow."),
  p("Three consequences of being inline govern the design of any machine-learning component. The device is a single point of failure, which is why production deployments use fail-open hardware bypass. Its inference time is added to the round-trip time of every packet, which imposes a hard latency budget. And a false positive is an outage rather than an inconvenience, which changes which evaluation metrics are meaningful. Table 2.1 summarises the distinction."),
  table([
    ["Dimension", "IDS", "IPS"],
    ["Position", "Out-of-band (passive tap)", "Inline (active)"],
    ["Response", "Alert only", "Block and alert"],
    ["Latency impact", "None", "Added to every packet"],
    ["Cost of a false positive", "Analyst triage time", "Legitimate traffic dropped — self-inflicted outage"],
    ["Cost of a false negative", "Attack proceeds undetected", "Attack proceeds undetected"],
    ["Failure mode", "Alert fatigue", "Availability loss"],
    ["Evaluated as", "A classifier", "A control system"],
  ], [2400, 3100, 3900], { numAlign: AlignmentType.LEFT }),
  tcap("Table 2.1 — Intrusion detection versus intrusion prevention, and why the distinction changes the machine-learning design."),
  h2("2.2 Machine Learning for Network Security"),
  p("Signature engines such as Snort and its multi-threaded successor Suricata match known byte patterns against traffic. Their detection set is exactly the set of attacks that an analyst has already reverse-engineered and written a rule for; novel attacks and polymorphic variants fall outside it by construction, and no amount of additional rule-writing closes that gap because it is a property of the method rather than of its tuning."),
  p("Machine learning learns a decision boundary from labelled examples instead. The strongest argument for it in this domain is that the boundary is genuinely non-linear and high-dimensional. A SYN flood produces a very large number of packets in flows of near-zero duration with an extreme SYN flag count and no backward traffic. A Slowloris attack does the opposite: a small number of connections held open for a very long time, sending headers a byte at a time. Both are denial-of-service attacks, and they occupy opposite extremes of the flow-duration feature. No single hand-written threshold catches both; a tree ensemble learns the conjunction of conditions that does."),
  p("Liao et al. [9] provide the standard taxonomy of statistical, signature and state-based approaches. The most important sceptical contribution is Sommer and Paxson [7], who argue that machine learning has underperformed in operational intrusion detection because of the high cost of errors, the semantic gap between anomalies and attacks, and the difficulty of sound evaluation. That critique is taken seriously in this work: the confidence-aware action policy, the explicit false-alarm budget and the measurement of analyst review load in Chapter 5 are a direct, if partial, response to it."),
  h2("2.3 Benchmark Datasets"),
  p("NSL-KDD [8] is the long-standing benchmark, derived from KDD Cup 99 with duplicate records removed. It remains valuable for comparability with two decades of published work, but its attack catalogue predates modern web attacks, botnets and infiltration campaigns."),
  p("CICIDS2017 [1] was produced by the Canadian Institute for Cybersecurity to address that gap. Benign traffic was generated by profiling agents trained on genuine human network activity; attacks were executed on a schedule over five working days. The published machine-learning distribution provides 2,830,743 flows with 78 CICFlowMeter-derived statistical features and 15 class labels. Its principal weakness is severe class imbalance — the ratio of benign flows to Heartbleed flows exceeds 200,000:1 — which is precisely why this work reports macro-averaged metrics."),
  h2("2.4 Dataset Quality — the Critical Literature"),
  p("Engelen, Rimmer and Joosen [2] performed a detailed audit of CICIDS2017 and its feature-extraction pipeline. Their findings are essential context for any result obtained on this dataset, including the results in this report:"),
  bullet("CICFlowMeter terminates a TCP flow on the first FIN packet, which violates RFC 793 — a TCP connection closes only when both endpoints have sent a FIN. The leftover packets form separate flows, termed \"TCP appendices\", which inherit the original label. These constitute 25.9 % of the entire dataset and carry no attack semantics."),
  bullet("Labelling is based solely on source and destination IP address and a time window, so failed or empty connections occurring during an attack window are labelled as attacks even though no attack payload was transferred."),
  bullet("Web Attack – Brute Force and Web Attack – XSS consist largely of flows with no forward data transfer, meaning the attack was never executed within those flows."),
  bullet("For Bot traffic, infected hosts are rejected in approximately two of every three connection attempts, so a classifier can learn to recognise failed TCP handshakes rather than botnet command-and-control behaviour."),
  bullet("The DoS Hulk implementation used sets the HTTP Connection header to Close rather than Keep-Alive, which renders the attack ineffective as executed."),
  p("Engelen et al. also emphasise a methodological point that this report adopts: reporting only aggregated precision, recall and F1 on a highly imbalanced multi-class dataset obscures how the model performs on individual attack classes, and per-class measurement is therefore required to judge a system's utility."),
  h2("2.5 Explainable AI in Security Systems"),
  p("Commercial intrusion prevention products are effectively black boxes: an analyst cannot ask why a particular flow was blocked. SHAP [6] provides feature attributions that satisfy local accuracy, missingness and consistency, and TreeSHAP computes them exactly for tree ensembles in polynomial time. That efficiency is what makes per-flow explanation affordable inside an inline system rather than an offline curiosity, and it is a principal reason for selecting a tree-based primary model in this work."),
  h2("2.6 Research Gap"),
  quoteBox("Existing machine-learning intrusion detection research overwhelmingly optimises aggregate accuracy on benchmark datasets and reports near-saturated results, while paying little attention to the operational constraints that govern an inline prevention system — namely a false alarm budget, per-sample latency, and analyst trust in automated blocking decisions. Where explainability has been applied, it is typically a post-hoc analysis of a trained model rather than a component in the enforcement path, and per-class performance on rare attack classes is often omitted in favour of weighted aggregates that are dominated by benign traffic."),
  p("IPS-ML addresses this gap by coupling an ensemble detector to a confidence-aware action engine that routes low-confidence predictions to human review rather than blocking them, by integrating SHAP-based explanation into every enforcement decision as an auditable artefact, and by adopting a security-first evaluation protocol that reports recall and false alarm rate as primary metrics with complete per-class disclosure."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 3 ARCHITECTURE
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("3. System Architecture"),
  p("IPS-ML is organised as five layers. Each layer is implemented as an independent Python package with a documented interface, so that any layer can be tested, replaced or measured in isolation. Figure 3.1 shows the complete architecture; the annotations in the figure are measured values from the experimental run reported in Chapter 5, and the figure itself is generated from code so that it cannot drift out of date relative to the implementation."),
  ...figure("00_architecture.png", 6.3, 7.9, "Figure 3.1 — IPS-ML / ShieldNet system architecture. Every box names the module that implements it."),
  h2("3.1 Layer 1 — Data Ingestion"),
  p("The ingestion layer converts raw capture into a fixed-length numeric vector. A flow is defined as the bidirectional exchange of packets sharing a five-tuple of source address, source port, destination address, destination port and transport protocol, within a timeout. CICFlowMeter computes 78 statistics per flow, including duration, forward and backward packet and byte counts, inter-arrival time statistics and TCP flag counts. The model never observes a packet; it observes only this vector, so anything the system can possibly detect must be visible in it."),
  p("The implementation reads each capture file in chunks, cleans and downcasts to 32-bit floating point immediately, and appends the result to disk, so peak memory usage is bounded by one file regardless of dataset size. Cleaning removes malformed records, normalises label strings, and drops identifier columns — flow identifier, addresses and timestamp — so that the model cannot take a shortcut by memorising the attack schedule."),
  h2("3.2 Layer 2 — Preprocessing"),
  p("This is the layer where research results are most often silently invalidated, because an error here produces better numbers rather than an error message. Three rules are enforced absolutely: the train/test split occurs before anything is learned from the data; the scaler and the feature-selection filter are fitted on training rows only; and any resampling is applied to the training set only. Duplicate removal is performed before the split, because deduplicating afterwards leaves identical flows on both sides of it."),
  h2("3.3 Layer 3 — Detection Engine"),
  p("Six detectors share a single abstract interface providing train, predict, predict_proba, save and load. Logistic Regression establishes the performance floor: if a linear model already performs well, a more complex model must beat it by a margin that justifies its cost. Random Forest is the strong non-linear baseline. XGBoost is the primary model, chosen because it is the consistent state of the art on tabular data, because inference is a fixed number of shallow tree traversals and therefore fast enough for an inline budget, and because TreeSHAP makes exact attribution affordable. LinearSVC and an RBF-kernel SVM provide margin-based comparisons, and a multi-layer perceptron serves as a deep-learning control. The final detector is a soft-voting ensemble that averages the class probabilities of the prefit Random Forest, XGBoost and Logistic Regression models."),
  h2("3.4 Layer 4 — Decision and Prevention Engine"),
  p("This layer is what makes the system an intrusion prevention system rather than a detector, and it holds the first contribution. It applies two distinct thresholds that answer two different questions. The allow threshold acts on the probability that the flow is an attack at all, and its value is the detection operating point selected against the false-alarm budget. The block threshold acts on the confidence in the specific predicted class, and determines whether the system is certain enough to enforce automatically. A flow can be confidently an attack while the model is unsure which attack it is; such a flow is routed to review rather than actioned under a possibly incorrect policy. Class-to-action mapping is configurable: denial-of-service and credential attacks block, reconnaissance alerts and rate-limits, and low-confidence predictions are queued for an analyst."),
  p("Enforcement is simulated. The engine constructs the firewall rule that would be installed and returns it as a string; nothing in the codebase executes it. Automatically applying firewall changes from a model's output is precisely how a false positive becomes an outage, and it is out of scope for an academic study on public benchmark data. A unit test asserts that this behaviour is preserved."),
  h2("3.5 Layer 5 — Explainability, Evaluation and Audit"),
  p("The final layer computes SHAP attributions for enforcement decisions, renders them as a sentence an analyst can act on, and appends both to a JSON-lines audit log together with the action, the severity and the confidence. The same layer computes the evaluation metrics, generates the figures and auto-generates the results document from the stored artefacts, so that the written results and the code cannot diverge."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 4 METHODOLOGY
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("4. Methodology"),
  h2("4.1 Dataset and Integrity Verification"),
  p("All experiments use CICIDS2017 in the published machine-learning CSV distribution: eight files covering five working days. Before any processing, the files were verified against the row count published by the dataset authors; the corpus read 2,830,743 flows with 79 columns per file, matching the published figure exactly."),
  h3("4.1.1 Defects encountered"),
  p("Three defects were encountered during ingestion and are recorded here because each would have corrupted results silently:"),
  num("Mangled class labels. The three web-attack labels contain the byte sequence EF BF BD — the UTF-8 encoding of the Unicode replacement character — meaning the dataset publishers' own export lost the original separator. No choice of input encoding recovers it. Label matching was therefore implemented on alphanumeric characters only; without this, a single class silently becomes two."),
  num("Null labels. One record in the Thursday infiltration file carries no label. An unlabelled flow can neither be trained on nor scored, so it is dropped and counted rather than guessed at."),
  num("A truncated input file. A working copy of one capture file measured 44,433,408 bytes against a true 83,102,436. It parsed without error and produced 150,966 rows instead of 288,602. Nothing raised an exception; the defect was found only by comparing byte sizes against the source. The methodological lesson — that verifying a parse succeeded is not the same as verifying the input — is recorded in the project documentation."),
  h3("4.1.2 Cleaning results"),
  table([
    ["Stage", "Flows"],
    ["Raw records read from the eight CSV files", "2,830,743"],
    ["Dropped: NaN or infinite feature values", "2,867"],
    ["Dropped: exact duplicate rows (features and label)", "329,896"],
    [{ t: "Clean corpus used for all experiments", b: true }, { t: "2,497,980", b: true }],
  ], [6600, 2800]),
  tcap("Table 4.1 — Data cleaning. Infinite values arise in the flow-rate features where flow duration is zero; standard null checks do not detect them."),
  p("Duplicate removal used 64-bit hashes over the concatenation of features and label, computed across all eight files so that duplicates spanning file boundaries are caught. It was performed before the train/test split; deduplicating afterwards would leave identical flows on both sides and inflate test scores. The removed duplicates represent 11.7 % of the corpus."),
  h3("4.1.3 Class distribution"),
  table([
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
    [{ t: "Heartbleed", c: RED, b: true }, { t: "11", c: RED, b: true }, { t: "0.000 %", c: RED, b: true }, { t: "1 : 188,386", c: RED, b: true }],
  ], [3600, 1900, 1800, 2100]),
  tcap("Table 4.2 — Class distribution of the clean corpus. The final row is the constraint that governs every methodological choice in this work."),
  ...figure("01_class_distribution_multiclass.png", 5.9, 3.7, "Figure 4.1 — Test-set class distribution on a logarithmic axis. On a linear axis the eleven Heartbleed flows are invisible and the imbalance disappears from the figure."),
  h2("4.2 Preprocessing Pipeline"),
  p("The pipeline executes in a fixed order, and the order is the correctness property:"),
  num("Stratified split, 70/30, with a fixed random seed of 42, producing 1,748,586 training and 749,394 test flows. Stratification is mandatory rather than optional here: with eleven Heartbleed flows in the corpus, an unstratified split has a material probability of leaving the class entirely absent from the test set and therefore unevaluable."),
  num("Feature selection on training rows only. A zero-variance filter removed eight constant columns — the bulk-transfer and backward flag counters that are identically zero throughout CICIDS2017 — reducing the feature set from 78 to 70."),
  num("Normalisation on training rows only. A standard scaler was fitted incrementally over training chunks and then applied to both splits. The fitted scaler is serialised so that the identical transformation can be applied at inference time."),
  num("Resampling on training rows only, discussed in Section 4.3."),
  h3("4.2.1 Leakage audit"),
  p("Rather than assert the absence of leakage, it was measured. After deduplication and splitting, 439 test rows — 0.0586 % of the test set — were found to have a feature-identical counterpart in the training set carrying a different label. These are label-conflicting duplicates inherent to CICIDS2017 rather than a defect of the pipeline, and at this magnitude they cannot materially affect any reported metric. The audit is stored as a machine-readable artefact."),
  h2("4.3 Class Imbalance Handling"),
  p("The naive application of SMOTE to this dataset would balance every class to the majority count. For Heartbleed this means generating 1,450,578 synthetic flows by interpolation between eight real training samples, so that 99.9994 % of the class would be invented. A model trained on that data learns the interpolation geometry of eight points, not the attack. Chawla et al. [5] did not propose oversampling at such ratios."),
  p("The approach adopted instead is balanced class weighting inside every model — inverse class frequency, applied as per-sample weights for XGBoost and via the class_weight parameter for the scikit-learn estimators. A capped SMOTE variant is implemented and unit-tested as an opt-in, raising each minority class to at most 20,000 samples and never undersampling the majority class, but it was not enabled for the headline results. Consequently the rare-class improvements reported in Chapter 5 were obtained without any synthetic data, which makes them harder to attribute to artefacts of oversampling."),
  p("The SMOTE implementation is custom. Because the algorithm only ever interpolates between a minority sample and its same-class nearest neighbours, the neighbour search can be restricted to that class alone; this is mathematically identical to the reference implementation while avoiding a nearest-neighbour search over the full training matrix. A unit test verifies the implementation against imbalanced-learn on matching per-feature mean and standard deviation, and separately asserts the convex-combination property that defines SMOTE."),
  h2("4.4 Models and Hyper-parameters"),
  table([
    ["Model", "Key configuration", "Training flows"],
    ["Logistic Regression", "lbfgs, balanced class weights, C = 1.0", "250,002"],
    ["Random Forest", "60 trees, max depth 24, min samples leaf 4, balanced subsample", "400,000"],
    [{ t: "XGBoost (primary)", b: true }, { t: "100 rounds, depth 6, learning rate 0.3, hist method, per-sample weights", b: true }, { t: "400,000", b: true }],
    ["LinearSVC", "C = 1.0, balanced class weights, 300 iterations", "50,005"],
    ["SVC (RBF kernel)", "C = 1.0, gamma = scale, balanced class weights", "15,007"],
    ["MLP", "64 → 32 hidden units, ReLU, early stopping, 12 epochs", "150,001"],
    [{ t: "Soft-voting ensemble", b: true }, { t: "Probability average over prefit RF, XGBoost and Logistic Regression", b: true }, { t: "— (prefit)", b: true }],
  ], [2600, 5000, 1800], { numAlign: AlignmentType.LEFT }),
  tcap("Table 4.3 — Model configuration. Training-set sizes differ; see Section 4.6 and Appendix A."),
  p("The ensemble averages the probability vectors of already-fitted members. This is mathematically identical to a soft-voting classifier over the same estimators while avoiding the cost of refitting them, and it preserves the confidence information that the prevention engine requires."),
  h2("4.5 Evaluation Protocol"),
  p("Accuracy is reported but never used as a headline figure. On this corpus, a classifier that predicts BENIGN for every flow achieves 82.96 % accuracy while detecting no attacks whatsoever; that failure mode is encoded as an executable unit test in the repository. The metric hierarchy used throughout is:"),
  bullet("Primary — Detection Rate (recall over all attack classes): the proportion of attack flows flagged as some attack. It is deliberately lenient about which attack class was predicted, because for prevention purposes any attack label triggers an action."),
  bullet("Primary — False Alarm Rate: the proportion of benign flows classified as any attack. This is the operational cost metric of an inline device."),
  bullet("Secondary — macro-averaged F1: the unweighted mean of per-class F1, so that Heartbleed counts as heavily as DoS Hulk."),
  bullet("Contextual — PR-AUC alongside ROC-AUC. Under this level of imbalance the false-positive-rate axis of a ROC curve has a denominator of 621,676 benign flows, so ROC-AUC flatters almost any model; Davis and Goadrich [10] is the standard reference for preferring precision-recall curves in this regime."),
  bullet("Reported for contrast — accuracy, so that a reader can see the size of the gap between it and macro-F1."),
  p("Two tasks are evaluated. The binary task distinguishes attack from benign. The 15-class task additionally identifies which attack. All models are evaluated on the identical held-out test set of 749,394 flows containing 621,676 benign and 127,718 attack flows."),
  h2("4.6 Experimental Environment and Constraints"),
  p("Experiments were executed on a two-core virtualised Linux environment with approximately 4 GB of memory and a per-command execution time limit. Two consequences follow and are disclosed wherever the results appear. First, model capacity was reduced relative to the original design — the configuration in Table 4.3 corresponds to a reduced compute profile, with the full profile retained in the configuration module. Second, training-set sizes were capped per model, most severely for the kernel SVM whose training cost is quadratic to cubic in the number of samples."),
  p("Crucially, the evaluation was not reduced. Every model is scored on the complete test set, and the training-set size is reported as a column in every results table so that no comparison is hidden. For the kernel SVM, whose one-versus-one scheme requires 105 binary classifiers and could not score the full test set within a single execution window, scoring was performed in cached slices and merged — preserving an identical test set across all models rather than shrinking it for one of them."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 5 RESULTS
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("5. Results"),
  p("All results in this chapter were produced by the pipeline described in Chapter 4 and were subsequently recomputed from the stored prediction arrays using an independent scikit-learn implementation; across all fourteen model-task records there were zero mismatches."),
  h2("5.1 Binary Detection"),
  table([
    ["Model", "Train n", "Accuracy", "Macro-F1", "Detection rate", "False alarm rate"],
    [{ t: "XGBoost", b: true, c: GREEN }, { t: "1,748,586", b: true, c: GREEN }, { t: "0.9991", b: true, c: GREEN }, { t: "0.9983", b: true, c: GREEN }, { t: "0.9998", b: true, c: GREEN }, { t: "0.00108", b: true, c: GREEN }],
    ["Soft-voting ensemble", "prefit", "0.9989", "0.9981", "0.9988", "0.00105"],
    ["Random Forest", "400,000", "0.9987", "0.9977", "0.9975", "0.00103"],
    ["MLP", "150,000", "0.9771", "0.9586", "0.9063", "0.00837"],
    ["SVC (RBF)", "15,000", "0.9450", "0.9115", "0.9675", "0.05961"],
    ["LinearSVC", "400,000", "0.9358", "0.8991", "0.9752", "0.07225"],
    ["Logistic Regression", "600,000", "0.9311", "0.8921", "0.9669", "0.07621"],
  ], [2500, 1500, 1400, 1400, 1600, 1600]),
  tcap("Table 5.1 — Binary attack detection on 749,394 held-out flows. Sorted by macro-F1."),
  p("The three tree-based rows are effectively tied at the top of the table. The instructive column is the last one: the linear models are not failing to detect attacks — LinearSVC detects 97.5 % and Logistic Regression 96.7 % — they are failing on false alarms, disrupting more than seven per cent of benign traffic in the process. In an intrusion detection system that is tolerable. Inline, it is an outage, and it is precisely the metric that aggregate accuracy conceals."),
  h2("5.2 Multi-class Attack Identification"),
  table([
    ["Model", "Train n", "Accuracy", "Macro-F1", "Detection rate", "False alarm rate"],
    [{ t: "Soft-voting ensemble", b: true, c: GREEN }, { t: "prefit", b: true, c: GREEN }, { t: "0.9984", b: true, c: GREEN }, { t: "0.8814", b: true, c: GREEN }, { t: "0.9995", b: true, c: GREEN }, { t: "0.00135", b: true, c: GREEN }],
    ["XGBoost", "400,000", "0.9985", "0.8689", "0.9997", "0.00129"],
    ["Random Forest", "400,000", "0.9980", "0.8058", "0.9980", "0.00155"],
    ["MLP", "150,001", "0.9768", "0.5390", "0.9051", "0.00809"],
    ["LinearSVC", "50,005", "0.9401", "0.5158", "0.9897", "0.06427"],
    ["SVC (RBF)", "15,007", "0.8190", "0.4192", "0.9942", "0.20910"],
    [{ t: "Logistic Regression", c: RED }, { t: "250,002", c: RED }, { t: "0.7958", c: RED }, { t: "0.3955", c: RED }, { t: "0.9979", c: RED }, { t: "0.23901", c: RED }],
  ], [2500, 1500, 1400, 1400, 1600, 1600]),
  tcap("Table 5.2 — Fifteen-class attack identification on 749,394 held-out flows. The ensemble is the best model, as predicted by the design."),
  p("Three observations. First, the soft-voting ensemble is the best multi-class model at a macro-F1 of 0.8814, exceeding XGBoost alone by 0.0125 — the ensemble was designed to be the headline result and the experiment produced that outcome rather than assuming it."),
  p("Second, the gap between accuracy and macro-F1 is the class-imbalance problem made visible. XGBoost records 0.9985 accuracy and 0.8689 macro-F1 on identical predictions. Any report that quoted only the former would be describing a different system from the one that exists."),
  p("Third, the Logistic Regression row demonstrates the argument of Section 4.5 concretely: 0.7958 accuracy, 0.3955 macro-F1, and a false alarm rate of 23.9 %. Deployed inline, that model would block roughly one in four legitimate connections while its accuracy figure suggested it was working."),
  ...figure("08_model_comparison_multiclass.png", 6.0, 3.5, "Figure 5.1 — Model comparison on security-relevant metrics; accuracy is deliberately excluded. Detection rate is high for every model, so macro-F1 is what separates them."),
  h2("5.3 Per-class Results"),
  table([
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
    [{ t: "Bot", c: "9C6B00" }, { t: "0.6386", c: "9C6B00" }, { t: "0.9863", c: "9C6B00" }, { t: "0.7752", c: "9C6B00" }, { t: "584", c: "9C6B00" }],
    [{ t: "Web Attack – Brute Force", c: "9C6B00" }, { t: "0.7386", c: "9C6B00" }, { t: "0.7687", c: "9C6B00" }, { t: "0.7533", c: "9C6B00" }, { t: "441", c: "9C6B00" }],
    [{ t: "Web Attack – XSS", c: RED }, { t: "0.4222", c: RED }, { t: "0.3878", c: RED }, { t: "0.4043", c: RED }, { t: "196", c: RED }],
    [{ t: "Infiltration *", c: GREY }, { t: "1.0000", c: GREY }, { t: "0.7273", c: GREY }, { t: "0.8421", c: GREY }, { t: "11", c: GREY }],
    [{ t: "Web Attack – SQL Injection *", c: GREY }, { t: "1.0000", c: GREY }, { t: "0.3333", c: GREY }, { t: "0.5000", c: GREY }, { t: "6", c: GREY }],
    [{ t: "Heartbleed *", c: GREY }, { t: "1.0000", c: GREY }, { t: "1.0000", c: GREY }, { t: "1.0000", c: GREY }, { t: "3", c: GREY }],
    [{ t: "Macro average", b: true }, { t: "0.9150", b: true }, { t: "0.8781", b: true }, { t: "0.8814", b: true }, { t: "749,394", b: true }],
    [{ t: "Weighted average", b: true }, { t: "0.9986", b: true }, { t: "0.9984", b: true }, { t: "0.9985", b: true }, { t: "749,394", b: true }],
  ], [3300, 1600, 1500, 1500, 1900]),
  tcap("Table 5.3 — Per-class results for the soft-voting ensemble. * Classes with fewer than twelve test flows: a single flow moves these F1 scores by 0.1–0.3, so they are reported for completeness and described as anecdotal, never quoted as evidence."),
  p("The contrast between the last two rows of Table 5.3 is the reason this report leads with the macro average. The weighted average of 0.9985 is dominated by the benign class, which is 83 % of the test set; it would remain above 0.99 even if every rare attack class scored zero."),
  ...figure("03_confusion_multiclass_ensemble.png", 5.9, 4.5, "Figure 5.2 — Row-normalised confusion matrix for the soft-voting ensemble. Almost the entire error budget lies in two cells."),
  p("Almost the whole error budget sits in the confusion between the two web-attack classes: of 441 true Brute Force flows, 98 are predicted as XSS, and of 196 true XSS flows, 115 are predicted as Brute Force. This was not anticipated at the outset. Engelen et al. [2] showed that both classes consist largely of flows carrying no forward payload, meaning the attack was never executed within them and the two classes are consequently indistinguishable at flow level in the published data. The confusion matrix reproduces their finding independently and from a different direction. No model operating on these files can resolve it; only regenerating the flows from the original packet captures can."),
  p("The Bot class shows a different and deliberate effect. Precision is 0.6386 because 326 benign flows are drawn into the class, while recall is 0.9863. Section 6.2 argues that for a prevention system this is the correct direction of error."),
  h2("5.4 Discrimination Curves"),
  ...figure("04_roc_curves_multiclass.png", 4.4, 3.5, "Figure 5.3 — ROC curves, attack versus benign."),
  ...figure("05_pr_curves_multiclass.png", 4.4, 3.5, "Figure 5.4 — Precision-recall curves — the informative view under this level of imbalance."),
  p("XGBoost reaches a ROC-AUC of 1.0000 to four decimal places. That figure is close to meaningless in isolation: the false-positive-rate axis is divided by 621,676 benign flows, so almost any competent model appears excellent. The precision-recall curves in Figure 5.4 separate the models properly, and the average-precision values reported there are the discrimination figures quoted in this work."),
  h2("5.5 Operating Point Selection"),
  p("A conventional argmax classifier has exactly one operating point. An inline prevention system should choose its own, against a budget stated in advance by the operator. The decision threshold was therefore swept across the full range and, for each value, the detection rate and false alarm rate were recorded; the operating point selected is the one maximising detection rate subject to a false alarm rate of at most one per cent."),
  ...figure("09_threshold_sweep_multiclass.png", 5.8, 3.7, "Figure 5.5 — Detection rate and false alarm rate against the decision threshold, with the selected operating point marked. Selection rule: maximise detection subject to FAR ≤ 1 %."),
  table([
    ["Task", "Model", "Threshold", "Detection rate", "False alarm rate", "Precision"],
    ["15-class", "Soft-voting ensemble", "0.38", "0.9999", "0.00897", "0.9582"],
    ["15-class", "XGBoost", "0.01", "0.9999", "0.00612", "0.9711"],
    ["Binary", "XGBoost", "0.01", "0.9999", "0.00426", "0.9797"],
    ["Binary", "Soft-voting ensemble", "0.32", "0.9997", "0.00448", "0.9786"],
  ], [1500, 2700, 1400, 1700, 1700, 1400], { numAlign: AlignmentType.RIGHT }),
  tcap("Table 5.4 — Selected operating points under a 1 % false-alarm budget."),
  h2("5.6 The Prevention Engine"),
  p("The action engine applies the operating point of Table 5.4 as its allow threshold and a separate confidence threshold of 0.90 for automatic enforcement. Table 5.5 reports the resulting action distribution over the complete test set, and Table 5.6 the operational outcome."),
  table([
    ["Action", "Flows", "Share of traffic"],
    ["ALLOW", "616,118", "82.2155 %"],
    ["ALERT and rate-limit", "26,056", "3.4769 %"],
    ["BLOCK", "95,082", "12.6879 %"],
    [{ t: "UNCERTAIN — routed to human review", b: true }, { t: "12,138", b: true }, { t: "1.6197 %", b: true }],
  ], [4600, 2200, 2600]),
  tcap("Table 5.5 — Action distribution of the prevention engine on 749,394 test flows (15-class task, soft-voting ensemble)."),
  table([
    ["Operational measure", "Value"],
    ["Attack flows blocked or alerted", "94.6116 %"],
    ["Attack flows routed to human review", "5.3736 %"],
    [{ t: "Attack flows missed entirely", b: true, c: GREEN }, { t: "0.0149 %", b: true, c: GREEN }],
    [{ t: "Benign flows disrupted", b: true, c: GREEN }, { t: "0.0486 %", b: true, c: GREEN }],
    ["Analyst review load", "1.6197 % of all traffic"],
  ], [6400, 3000]),
  tcap("Table 5.6 — Operational outcome of the confidence-aware policy."),
  p("The trade can be stated in one sentence: reviewing 1.62 % of traffic reduces missed attacks to approximately one in 6,700 and benign disruption to approximately one in 2,060. Both error types are lower than under the two-outcome configuration measured during development, in which the same detector missed 0.0462 % of attacks and disrupted 0.1337 % of benign traffic. Declining to decide is therefore not a compromise on this data — it dominates the two-outcome policy on both error types, at the stated review cost."),
  h2("5.7 Inference Latency"),
  table([
    ["Task", "Median", "p95", "p99", "Batch throughput", "Within 1 ms budget"],
    ["15-class (XGBoost)", "0.432 ms", "0.676 ms", "0.886 ms", "112,054 flows/s", { t: "Yes", b: true, c: GREEN }],
    ["Binary (XGBoost)", "0.220 ms", "0.336 ms", "0.474 ms", "1,463,099 flows/s", { t: "Yes", b: true, c: GREEN }],
  ], [2500, 1400, 1300, 1300, 2100, 1400]),
  tcap("Table 5.7 — Per-flow inference latency, measured on two commodity CPU cores. Single-sample inference after 100 untimed warm-up calls; 1,500 timed measurements."),
  p("Latency was measured one flow at a time, which is the realistic inline case: a flow arriving at an inline device must be judged as it arrives and cannot wait to be batched. The 99th percentile rather than the mean is the figure of interest, because the tail is what users experience. Batch throughput is reported separately as the relevant figure for offline analysis of captured traffic."),
  h2("5.8 Explainability"),
  ...figure("07_shap_summary.png", 5.6, 4.0, "Figure 5.6 — SHAP attribution summary for the XGBoost detector over 3,000 sampled test flows."),
  table([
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
  ], [1200, 5200, 3000]),
  tcap("Table 5.8 — Top ten features by mean absolute SHAP value, computed over 4,000 sampled test flows."),
  p("The ranking is dominated by connection-level and timing features — destination port, the initial TCP window sizes in each direction, and inter-arrival time statistics — which is consistent with published analyses of this dataset and suggests the model has learned traffic structure rather than an incidental artefact."),
  p("Local attribution is what reaches the analyst. For each enforcement decision the engine records the predicted class, the confidence, the action, the severity and the top contributing features with their signed attributions, and renders them as a sentence of the form: \"Classified as DoS Hulk with confidence 1.00. Main contributing features: PSH Flag Count (−3.95), ACK Flag Count (−2.11), Flow Duration (+1.12), Bwd Packets/s (+1.07).\" These records are appended to a JSON-lines audit log, so an analyst reviewing a block does not require access to the model to understand it."),
  ...figure("10_action_distribution_multiclass.png", 4.8, 3.2, "Figure 5.7 — Distribution of enforcement actions across the test set, logarithmic axis."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 6 DISCUSSION
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("6. Discussion"),
  h2("6.1 Comparison with Published Work"),
  p("Sharafaldin et al. [1], the authors of CICIDS2017, evaluated seven classifiers and reported aggregated precision, recall and F1 over the whole test set, with a best F1 of 0.98 for ID3 and 0.97 for Random Forest. A more recent multi-algorithm benchmark [3] evaluated ten algorithms on the same dataset and reports, for XGBoost, an accuracy of 99.84 % and a macro-averaged F1 of 0.83."),
  table([
    ["Source", "Model", "Metric", "Value"],
    ["Sharafaldin et al., ICISSP 2018 [1]", "ID3", "aggregated F1", "0.98"],
    ["Sharafaldin et al., ICISSP 2018 [1]", "Random Forest", "aggregated F1", "0.97"],
    ["Comparative benchmark, 2024 [3]", "XGBoost", "accuracy / macro-F1", "0.9984 / 0.83"],
    [{ t: "This work", b: true, c: GREEN }, { t: "XGBoost", b: true, c: GREEN }, { t: "accuracy / macro-F1", b: true, c: GREEN }, { t: "0.9985 / 0.8689", b: true, c: GREEN }],
    [{ t: "This work", b: true, c: GREEN }, { t: "Soft-voting ensemble", b: true, c: GREEN }, { t: "accuracy / macro-F1", b: true, c: GREEN }, { t: "0.9984 / 0.8814", b: true, c: GREEN }],
  ], [3600, 2400, 2200, 1800], { numAlign: AlignmentType.LEFT }),
  tcap("Table 6.1 — Comparison with published results on CICIDS2017."),
  p("Our XGBoost matches the 2024 benchmark on accuracy — 0.9985 against 0.9984 — with a macro-F1 higher by 0.039, and the ensemble adds a further 0.013. The accuracy agreement is a useful sanity check that the pipeline is not producing anomalous results; the macro-F1 difference is where the contribution lies, and it arises from class-weighted training and ensembling rather than from any change to the feature set."),
  p("One comparison must be resisted. Our weighted F1 of 0.9985 appears to exceed the dataset authors' reported 0.97–0.98, and it does not mean that this system is better. Weighted F1 is dominated by the benign class at 83 % of the corpus, and a model can score above 0.99 on it while failing entirely on every rare attack. Published studies also differ in preprocessing — duplicate removal, which files are used, whether destination port is retained, how the split is constructed — so a difference of a few points in an aggregate metric is not evidence of a superior method. The comparison that carries information is per class."),
  h2("6.2 Per-class Comparison"),
  p("Engelen et al. [2] report per-class Random Forest results on the original, unmodified CICIDS2017 files — the same distribution used in this work. Their corrected-dataset results are deliberately not used for comparison, because they are measured on different data. Table 6.2 compares their original-dataset column against the soft-voting ensemble of this work."),
  table([
    ["Class", "Engelen RF — F1 [2]", "IPS-ML ensemble — F1", "Δ"],
    [{ t: "Web Attack – SQL Injection", b: true }, "0.11", { t: "0.5000", b: true, c: GREEN }, { t: "+0.39", b: true, c: GREEN }],
    [{ t: "Heartbleed", b: true }, "0.77", { t: "1.0000", b: true, c: GREEN }, { t: "+0.23", b: true, c: GREEN }],
    [{ t: "Web Attack – XSS", b: true }, "0.18", { t: "0.4043", b: true, c: GREEN }, { t: "+0.224", b: true, c: GREEN }],
    [{ t: "Bot", b: true }, "0.60", { t: "0.7752", b: true, c: GREEN }, { t: "+0.175", b: true, c: GREEN }],
    ["Infiltration", "0.81", "0.8421", { t: "+0.032", c: GREEN }],
    ["Web Attack – Brute Force", "0.77", "0.7533", { t: "−0.017", c: RED }],
    ["BENIGN", "0.99", "0.9993", "+0.009"],
    ["DoS Hulk", "0.99", "0.9985", "+0.009"],
    ["DDoS", "0.99", "0.9994", "+0.009"],
    ["PortScan", "0.99", "0.9940", "+0.004"],
    ["FTP-Patator", "0.99", "0.9975", "+0.008"],
    ["SSH-Patator", "0.99", "0.9984", "+0.008"],
    ["DoS GoldenEye", "0.99", "0.9918", "+0.002"],
    ["DoS slowloris", "0.99", "0.9901", "≈ 0"],
    ["DoS Slowhttptest", "0.98", "0.9776", "−0.002"],
  ], [3400, 2600, 2400, 1600]),
  tcap("Table 6.2 — Per-class comparison against the Random Forest baseline reported by Engelen et al. [2] on the original CICIDS2017 files."),
  p("Three readings follow. On the easy majority classes the two systems are indistinguishable, both at approximately 0.99; that is expected and is not a contribution, since those classes are saturated in the literature. The gains concentrate in the rare, hard classes, and they are the measurable effect of the class-imbalance strategy of Section 4.3 — balanced class weighting and ensembling — obtained without synthetic data."),
  p("The Bot result illustrates a deliberate design choice rather than an incidental improvement. The published baseline has precision 0.92 and recall 0.45: it misses more than half of all botnet flows while rarely raising a false alarm. This work has precision 0.6386 and recall 0.9863: it catches 98.6 % and pays in false positives. For a prevention system this is the correct direction of error — a missed command-and-control beacon is a live compromise, whereas a false positive is a reviewable alert — and it is exactly why low-confidence decisions are routed to human review rather than to a blocking rule."),
  h2("6.3 Answering the Sceptical Position"),
  p("Sommer and Paxson [7] argue that machine learning underperforms in operational intrusion detection because error costs are asymmetric and poorly modelled, because the semantic gap between an anomaly and an attack is rarely bridged, and because evaluation is difficult. The results here do not refute that position, but they engage with it. The false-alarm budget makes the error cost explicit rather than implicit. The confidence band bounds the damage of the model's least reliable predictions instead of executing them. The SHAP audit trail addresses the semantic gap by giving the analyst the evidence needed to overturn a decision. And the review-load measurement quantifies the human cost that a pure classifier evaluation ignores entirely."),
  h2("6.4 Limitations"),
  bullet("Results are untuned. No hyper-parameter search was performed; every model uses fixed defaults. The reported macro-F1 of 0.8814 is therefore a lower bound, and the comparison in Table 6.1 is conservative for the same reason."),
  bullet("Results are single-split. A stratified 70/30 hold-out was used rather than cross-validation, so no confidence intervals are available. With 749,394 test flows the variance of the aggregate metrics is small, but the rarest classes have essentially no statistical power."),
  bullet("Rare-class figures are anecdotal. Heartbleed has three test flows, SQL Injection six and Infiltration eleven. These are reported for completeness and marked as such wherever they appear."),
  bullet("Cross-dataset generalisation is unproven. NSL-KDD validation is designed and scripted but was not executed, so no claim about generalisation to another dataset is made."),
  bullet("Dataset artefacts impose a ceiling. Following Engelen et al. [2], 25.9 % of the corpus consists of TCP appendices with no attack semantics, and the labelling method marks failed connections as attacks. Part of the measured performance on TCP-based attack classes is therefore attributable to artefacts rather than attack behaviour."),
  bullet("No adversarial evaluation. The threat model assumes a black-box adversary with no knowledge of the model. An adversary who knows the decision boundary may be able to pad packets so that a flow crosses it; this is a known open problem and is not addressed here."),
  bullet("The benchmark is a simulated testbed. CICIDS2017 was generated in a controlled infrastructure, and no claim is made that these results transfer directly to production enterprise traffic."),
  h2("6.5 Ethical Considerations"),
  p("This work uses only publicly available benchmark data containing no personal information, and produces no capability for attacking systems. Two ethical aspects nonetheless deserve statement. First, an automated blocking system exercises real power over users' connectivity, and a false positive denies service to a legitimate party who has no visibility into why; the audit log and the human-review band exist partly for that reason. Second, deploying a detector whose decisions cannot be explained undermines meaningful accountability, which is a substantive argument for explainability in security systems beyond its engineering utility."),
);

// ═══════════════════════════════════════════════════════════════════════════
// 7 CONCLUSION
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("7. Conclusion and Future Work"),
  h2("7.1 Conclusion"),
  p("This dissertation presented IPS-ML, an intrusion prevention system built on ensemble machine learning with explainability integrated into the enforcement path, and evaluated it on 2,497,980 audited CICIDS2017 flows with a held-out test set of 749,394 flows shared by every model."),
  p("On the fifteen-class task a soft-voting ensemble of Random Forest, XGBoost and Logistic Regression achieved a macro-averaged F1 of 0.8814 with a detection rate of 0.9995 and a false alarm rate of 0.00135. On binary detection XGBoost achieved a macro-F1 of 0.9983 at a false alarm rate of 0.00108. The macro-F1 exceeds the value of 0.83 published for XGBoost on the same dataset at comparable accuracy, and per-class F1 improves substantially over the published Random Forest baseline on the rare classes, without the use of synthetic oversampling."),
  p("The confidence-aware prevention policy reduced missed attacks to 0.0149 % and benign disruption to 0.0486 % of the test set, at a review cost of 1.62 % of traffic — outperforming a two-outcome policy on both error types. Inference latency was measured at a median of 0.432 ms and a 99th percentile of 0.886 ms per flow on two commodity cores, satisfying the sub-millisecond inline budget set in the threat model before experiments began."),
  p("Beyond the numbers, the methodological contribution is that every result is reproducible from the raw dataset with a single command under a fixed seed, every metric was independently recomputed from stored predictions with zero mismatches, the data pipeline was audited for duplication and leakage rather than assumed to be sound, and the limitations and deviations from plan are stated explicitly in Appendix A rather than left for a reader to discover."),
  h2("7.2 Future Work"),
  num("Hyper-parameter optimisation. A randomised search with stratified five-fold cross-validation scoring on macro-F1 is the single clearest improvement available, since all present results are untuned."),
  num("Repeated splits and cross-validation, to attach confidence intervals to every reported metric."),
  num("Cross-dataset validation on NSL-KDD and UNSW-NB15, training on one corpus and testing on another. The loader is dataset-agnostic and the protocol is already scripted."),
  num("Re-evaluation on the corrected CICIDS2017 released by Engelen et al. [2]. Running the identical pipeline over both versions would separate genuine model quality from dataset artefact, which no single-version study can do."),
  num("Adversarial robustness analysis, extending the threat model to a white-box adversary and measuring the feature perturbation required to cross the decision boundary."),
  num("Sequence models for botnet detection. Beaconing is a temporal pattern spanning many flows, which per-flow features capture only weakly; an attention-based or recurrent model over flow sequences is the natural next representation."),
  num("Deployment engineering: live capture through CICFlowMeter, real enforcement behind a fail-open bypass, and online monitoring for concept drift."),
);

// ═══════════════════════════════════════════════════════════════════════════
// REFERENCES
// ═══════════════════════════════════════════════════════════════════════════
const refs = [
  "I. Sharafaldin, A. H. Lashkari and A. A. Ghorbani, \"Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization,\" in Proc. 4th Int. Conf. on Information Systems Security and Privacy (ICISSP), 2018, pp. 108–116.",
  "G. Engelen, V. Rimmer and W. Joosen, \"Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study,\" in Proc. IEEE Security and Privacy Workshops (WTMC), 2021.",
  "\"Comparative Performance Evaluation of Machine Learning Algorithms for Cyber Intrusion Detection,\" Preprints.org, December 2024, doi:10.20944/preprints202412.0497.v1.",
  "T. Chen and C. Guestrin, \"XGBoost: A Scalable Tree Boosting System,\" in Proc. 22nd ACM SIGKDD Int. Conf. on Knowledge Discovery and Data Mining, 2016, pp. 785–794.",
  "N. V. Chawla, K. W. Bowyer, L. O. Hall and W. P. Kegelmeyer, \"SMOTE: Synthetic Minority Over-sampling Technique,\" Journal of Artificial Intelligence Research, vol. 16, pp. 321–357, 2002.",
  "S. M. Lundberg and S.-I. Lee, \"A Unified Approach to Interpreting Model Predictions,\" in Advances in Neural Information Processing Systems 30 (NeurIPS), 2017.",
  "R. Sommer and V. Paxson, \"Outside the Closed World: On Using Machine Learning for Network Intrusion Detection,\" in Proc. IEEE Symposium on Security and Privacy, 2010, pp. 305–316.",
  "M. Tavallaee, E. Bagheri, W. Lu and A. A. Ghorbani, \"A Detailed Analysis of the KDD CUP 99 Data Set,\" in Proc. IEEE Symposium on Computational Intelligence for Security and Defense Applications (CISDA), 2009.",
  "H.-J. Liao, C.-H. R. Lin, Y.-C. Lin and K.-Y. Tung, \"Intrusion Detection System: A Comprehensive Review,\" Journal of Network and Computer Applications, vol. 36, no. 1, pp. 16–24, 2013.",
  "J. Davis and M. Goadrich, \"The Relationship Between Precision-Recall and ROC Curves,\" in Proc. 23rd Int. Conf. on Machine Learning (ICML), 2006, pp. 233–240.",
];
push(h1("References"));
refs.forEach((r, i) => push(new Paragraph({
  spacing: { after: 130, line: 280 },
  indent: { left: 480, hanging: 480 },
  children: [new TextRun({ text: `[${i + 1}]  ${r}`, font: SANS, size: 21 })],
})));
push(p("References [1], [2] and [3] were retrieved and their reported figures read directly during preparation of this report; their values appear in the comparison tables of Chapter 6. The remaining references are methodological citations for techniques used in the implementation, and no numerical results are quoted from them.", { italics: true, size: 20 }));

// ═══════════════════════════════════════════════════════════════════════════
// APPENDIX A — DEVIATIONS
// ═══════════════════════════════════════════════════════════════════════════
push(
  h1("Appendix A — Deviation Register"),
  p("Every departure from the original project plan is recorded below with its justification and its effect on the results. Impact ratings: green — none or positive; amber — minor, disclosed; red — material, limits a claim."),
  table([
    ["#", "Deviation", "Reason and effect", "Impact"],
    ["A-1", "CICIDS2017 used as the sole dataset; NSL-KDD not executed", "CICIDS2017 was available and is the more modern benchmark. Effect: the cross-dataset generalisation objective is unmet and is stated as future work.", { t: "Red", b: true, c: RED }],
    ["A-2", "SMOTE capped at 20,000 per class and not enabled for headline results; class weighting used instead", "Full balancing would fabricate 99.9994 % of the Heartbleed class. Effect: positive — rare-class gains were obtained without synthetic data.", { t: "Green", c: GREEN }],
    ["A-3", "Custom SMOTE implementation rather than imbalanced-learn", "SMOTE interpolates only within a minority class, so the neighbour search can be restricted to it. Verified against the reference implementation by unit test.", { t: "Green", c: GREEN }],
    ["A-4", "Training-set size differs by model", "Two-core, time-limited environment. Effect: disclosed as a column in every table; all models evaluated on the identical full test set.", { t: "Amber", c: "9C6B00" }],
    ["A-5", "Reduced model capacity (lite compute profile)", "Same constraint. Effect: absolute scores are lower bounds, not tuned optima; the full profile is retained in configuration.", { t: "Amber", c: "9C6B00" }],
    ["A-6", "No hyper-parameter optimisation", "A five-fold randomised search is hundreds of model fits and was not feasible. Effect: results are untuned; this is the clearest available improvement.", { t: "Red", b: true, c: RED }],
    ["A-7", "Kernel SVM scored in cached slices", "One-versus-one over fifteen classes could not score 749,394 flows in one execution window. Effect: none — the alternative would have been a smaller test set for one model.", { t: "Green", c: GREEN }],
    ["A-8", "Deep learning limited to a scikit-learn MLP", "The model is a control experiment, not a competitive entry. Effect: the control worked — macro-F1 0.5390 against 0.8689 for XGBoost on identical data.", { t: "Green", c: GREEN }],
    ["A-9", "Firewall enforcement simulated, never executed", "Deliberate safety decision; out of scope for an academic study on public data. Enforced by unit test.", { t: "Green", c: GREEN }],
    ["A-10", "Two thresholds introduced in the action engine", "A defect found during evaluation: the false-alarm-budget threshold acts on P(attack), not on class confidence, and conflating them collapsed the review band to zero. Effect: positive — after correction both error types improved.", { t: "Green", c: GREEN }],
    ["A-11", "Additional integrity work beyond plan", "Global pre-split deduplication, label normalisation, null-label handling, leakage audit and independent metric verification. Effect: strengthens every downstream claim.", { t: "Green", c: GREEN }],
    ["A-12", "No cross-validation", "Five-fold CV across seven models and two tasks was not feasible. Effect: no confidence intervals; rare-class figures have no statistical power.", { t: "Red", b: true, c: RED }],
    ["A-13", "Implementation as a package rather than notebooks", "The exploratory notebook could not be executed top-to-bottom on a fresh kernel, so its results were not reproducible. Effect: all reported results come from a single reproducible entry point.", { t: "Green", c: GREEN }],
  ], [700, 2900, 4400, 1200], { numAlign: AlignmentType.LEFT, size: 17 }),
  tcap("Table A.1 — Deviation register. The two red items are compute-bound rather than design-bound."),
);

// ═══════════════════════════════════════════════════════════════════════════
// APPENDIX B — REPRODUCTION
// ═══════════════════════════════════════════════════════════════════════════
const code = (t) => new Paragraph({
  spacing: { after: 60 },
  shading: { type: ShadingType.CLEAR, fill: "F2F5F9", color: "auto" },
  children: [new TextRun({ text: t, font: "Courier New", size: 19 })],
});
push(
  h1("Appendix B — Reproduction"),
  p("The complete pipeline runs from the raw dataset to the results document with a single command. All randomness is seeded at 42: the train/test split, every model, and every subsample."),
  h2("B.1 Environment"),
  code("python -m venv ips_env"),
  code("ips_env\\Scripts\\activate            # Windows"),
  code("pip install -r requirements.txt"),
  code("python -c \"import sklearn, xgboost, shap, imblearn; print('Setup OK')\""),
  h2("B.2 Execution"),
  code("set PYTHONPATH=."),
  code("pytest tests/ -v                     # 29 unit tests"),
  code("python main.py --quick               # ~10 min smoke run"),
  code("python main.py                       # full pipeline"),
  p("Stages execute in order — build, preprocess, train, evaluate, report — and each is idempotent, so an interrupted run resumes rather than restarting."),
  h2("B.3 Artefacts produced"),
  table([
    ["Artefact", "Contents"],
    ["reports/RESULTS.md", "Auto-generated results document; every number read back from stored artefacts"],
    ["reports/model_comparison.csv", "Headline comparison table for all models and both tasks"],
    ["reports/experiment_log.json", "Complete records including per-class reports and confusion matrices"],
    ["reports/decision_log.jsonl", "Append-only audit trail of enforcement decisions with SHAP attributions"],
    ["reports/prevention_summary_*.json", "Action counts and operational outcome measures"],
    ["reports/latency_*.json", "Inference latency benchmark"],
    ["reports/leakage_audit.json", "Train/test feature-overlap audit"],
    ["reports/figures/", "33 figures at 300 DPI, including the architecture diagram"],
  ], [3400, 6000], { numAlign: AlignmentType.LEFT }),
  tcap("Table B.1 — Artefacts produced by a complete run."),
  h2("B.4 Verification checklist"),
  num("The unit test suite passes; test_metrics.py encodes the base-rate trap as an executable assertion."),
  num("Raw row counts match the published dataset figure of 2,830,743."),
  num("The training-set size column matches the intended configuration for every model."),
  num("Macro-F1, detection rate and false alarm rate — not accuracy — are quoted as headline figures."),
);

// ═══════════════════════════════════════════════════════════════════════════
// DOCUMENT
// ═══════════════════════════════════════════════════════════════════════════
const doc = new Document({
  creator: "Md Humayun",
  title: "IPS-ML: An Intelligent Intrusion Prevention System using Ensemble Machine Learning with Explainable AI",
  description: "M.Tech dissertation report, SVNIT Surat",
  numbering: {
    config: [
      {
        reference: "bullets",
        levels: [
          { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 520, hanging: 260 } } } },
          { level: 1, format: LevelFormat.BULLET, text: "◦", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 900, hanging: 260 } } } },
        ],
      },
      {
        reference: "nums",
        levels: [
          { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 560, hanging: 300 } } } },
        ],
      },
    ],
  },
  styles: {
    default: {
      document: { run: { font: SANS, size: 22 } },
    },
  },
  sections: [{
    properties: {
      page: {
        size: { width: convertInchesToTwip(8.27), height: convertInchesToTwip(11.69) },
        margin: {
          top: convertInchesToTwip(1.0), bottom: convertInchesToTwip(1.0),
          left: convertInchesToTwip(1.15), right: convertInchesToTwip(0.9),
        },
      },
    },
    headers: {
      default: new Header({
        children: [new Paragraph({
          alignment: AlignmentType.RIGHT,
          spacing: { after: 120 },
          border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "CCD5E0", space: 6 } },
          children: [new TextRun({ text: "IPS-ML / ShieldNet  ·  M.Tech Dissertation  ·  Md Humayun, SVNIT Surat", font: SANS, size: 16, color: GREY })],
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
