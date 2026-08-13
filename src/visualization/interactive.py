"""
Build the interactive IPS-ML demo — a single self-contained HTML file.

Unlike the MP4, this lets the viewer drive the system: play/pause/step through
real held-out flows, drag both decision thresholds and watch every decision
recompute live, filter by attack class, and click any flow to see its real SHAP
attribution.

Two kinds of numbers appear in the page, and the page distinguishes them:

  * the sampled flows shown on screen (a few hundred, so the browser stays
    responsive), and
  * the true full-test-set detection rate and false alarm rate at the chosen
    threshold, read from the real threshold sweep over all 749,394 flows.

    python -m src.visualization.interactive
    python -m src.visualization.interactive --n 800 --attack-share 0.4
"""

from __future__ import annotations

import argparse
import json

import numpy as np

from src.data.preprocessor import load_matrices
from src.evaluation.evaluator import RESULTS_JSON, load_predictions
from src.models.base_model import BaseModel
from src.utils.config import (
    CLASS_NAMES, DEFAULT_CONFIDENCE_THRESHOLD, MODELS_DIR, REPORTS_DIR,
)
from src.utils.logger import Timer, get_logger

log = get_logger(__name__)

# Features shown in the inspector panel, if present in the feature set.
SHOW_FEATURES = [
    "Destination Port", "Flow Duration", "Total Fwd Packets",
    "Total Backward Packets", "Flow IAT Min", "Init_Win_bytes_forward",
]


def _sweep_from_log(model="ensemble", task="multiclass"):
    """Real threshold sweep over the full test set, from experiment_log.json."""
    if not RESULTS_JSON.exists():
        return []
    for r in json.loads(RESULTS_JSON.read_text()):
        if r.get("model") == model and r.get("task") == task:
            return [
                {
                    "t": round(s["threshold"], 2),
                    "dr": round(s["detection_rate"], 6),
                    "far": round(s["false_alarm_rate"], 6),
                    "prec": round(s["precision"], 6),
                }
                for s in r.get("threshold_sweep", [])
            ]
    return []


def collect(n=700, attack_share=0.40, seed=11):
    """Sample real test flows and package everything the page needs."""
    _, _, Xte, yte, feats = load_matrices()
    _, proba = load_predictions("ensemble", "multiclass")
    if proba is None:
        raise SystemExit("No saved ensemble probabilities — run train.py first")

    rng = np.random.default_rng(seed)
    atk = np.flatnonzero(yte != 0)
    ben = np.flatnonzero(yte == 0)
    n_atk = int(n * attack_share)
    idx = np.concatenate([
        rng.choice(atk, min(n_atk, len(atk)), replace=False),
        rng.choice(ben, min(n - n_atk, len(ben)), replace=False),
    ])
    rng.shuffle(idx)

    P = proba[idx]
    Y = yte[idx].astype(int)
    X = np.asarray(Xte[idx], dtype=np.float32)

    # Real per-flow SHAP attributions.
    contribs = None
    try:
        from src.explainability.shap_explainer import ShapExplainer
        ck = MODELS_DIR / "multiclass_xgboost.pkl"
        if ck.exists():
            expl = ShapExplainer(BaseModel.load(ck).model, feats)
            with Timer(f"TreeSHAP for {len(X)} flows", log):
                contribs = expl._contribs(X)
    except Exception as exc:                              # noqa: BLE001
        log.warning("SHAP unavailable (%s)", exc)

    show_idx = [feats.index(f) for f in SHOW_FEATURES if f in feats]

    flows = []
    for i in range(len(idx)):
        p = P[i]
        cls = int(np.argmax(p))
        top = []
        if contribs is not None:
            c = contribs[i]
            vals = c[:, cls] if c.ndim == 2 else c
            vals = np.asarray(vals).ravel()[:len(feats)]
            for j in np.argsort(-np.abs(vals))[:5]:
                top.append([int(j), round(float(vals[j]), 3)])
        flows.append({
            "row": int(idx[i]),
            "y": int(Y[i]),
            "p": cls,
            "c": round(float(p[cls]), 4),
            "a": round(float(1.0 - p[0]), 4),
            "f": [round(float(X[i][j]), 3) for j in show_idx],
            "s": top,
        })

    return {
        "flows": flows,
        "classes": list(CLASS_NAMES),
        "features": list(feats),
        "shown_features": [feats[j] for j in show_idx],
        "sweep": _sweep_from_log(),
        "defaults": {"allow": 0.38, "block": DEFAULT_CONFIDENCE_THRESHOLD},
        "attack_share": attack_share,
        "test_size": 749394,
    }


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>IPS-ML · ShieldNet — interactive demo</title>
<style>
  :root{
    --bg:#0E1A33; --panel:#16264A; --panel2:#1B2E57; --line:#2A3E6B;
    --ink:#E8EEF8; --muted:#8FA3C4; --green:#2FBF71; --amber:#F2A900;
    --red:#E5544B; --grey:#9AA5B5; --blue:#5B9BD5;
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font-family:"Segoe UI",Roboto,Helvetica,Arial,sans-serif;font-size:14px}
  code,.mono{font-family:"Cascadia Mono",Consolas,"Courier New",monospace}
  header{padding:16px 22px 10px;display:flex;justify-content:space-between;
         align-items:flex-end;flex-wrap:wrap;gap:10px}
  h1{margin:0;font-size:23px;letter-spacing:.3px}
  h1 span{color:var(--blue)}
  .sub{color:var(--muted);font-style:italic;font-size:12.5px;margin-top:4px}
  .meta{color:var(--muted);font-size:12px;text-align:right;line-height:1.7}
  .meta b{color:var(--blue);font-weight:600}
  main{display:grid;grid-template-columns:290px 1fr 380px;gap:14px;
       padding:0 22px 14px}
  .panel{background:var(--panel);border:1px solid var(--line);border-radius:12px;
         padding:14px 16px}
  .panel h2{margin:0 0 10px;font-size:11.5px;letter-spacing:1.2px;
            text-transform:uppercase;color:var(--muted)}
  .row{display:flex;justify-content:space-between;align-items:center;gap:8px}
  button{background:var(--panel2);color:var(--ink);border:1px solid var(--line);
         border-radius:8px;padding:8px 12px;cursor:pointer;font-size:13px}
  button:hover{border-color:var(--blue)}
  button.primary{background:var(--blue);border-color:var(--blue);color:#0B1730;
                 font-weight:700}
  button.primary.playing{background:var(--amber);border-color:var(--amber)}
  input[type=range]{width:100%;accent-color:var(--blue)}
  select{background:var(--panel2);color:var(--ink);border:1px solid var(--line);
         border-radius:8px;padding:7px 9px;font-size:13px;width:100%}
  .lbl{color:var(--muted);font-size:12px;margin:12px 0 5px;display:flex;
       justify-content:space-between}
  .lbl b{color:var(--ink);font-size:13px}
  .hint{color:var(--muted);font-size:11px;font-style:italic;margin-top:4px}
  .wire{position:relative;height:330px;margin-top:6px}
  .wire .rail{position:absolute;left:50%;top:0;bottom:0;width:2px;
              background:var(--line)}
  .dot{position:absolute;left:50%;width:13px;height:13px;border-radius:50%;
       transform:translate(-50%,-50%);transition:top .18s linear}
  .verdict{border-radius:12px;padding:20px;text-align:center;font-size:30px;
           font-weight:800;letter-spacing:1px;border:2px solid;margin-bottom:12px}
  .gauge{position:relative;height:26px;background:#0E1A33;border-radius:8px;
         border:1px solid var(--line);overflow:hidden;margin-top:4px}
  .gauge .fill{height:100%;transition:width .18s linear}
  .gauge .mark{position:absolute;top:-3px;bottom:-3px;width:2px;
               background:var(--amber)}
  .kv{display:flex;justify-content:space-between;font-size:12.5px;padding:3px 0}
  .kv span:first-child{color:var(--muted)}
  table{width:100%;border-collapse:collapse;font-size:12px}
  th{color:var(--muted);font-weight:600;text-align:left;padding:5px 6px;
     border-bottom:1px solid var(--line);font-size:11px;letter-spacing:.6px}
  td{padding:5px 6px;border-bottom:1px solid #1D2F58}
  tr.log{cursor:pointer}
  tr.log:hover{background:var(--panel2)}
  tr.log.sel{background:#20365f}
  .pill{padding:2px 8px;border-radius:20px;font-size:10.5px;font-weight:700}
  .counters{display:grid;grid-template-columns:repeat(8,1fr);gap:10px;
            margin:0 22px 14px;background:var(--panel2);border-radius:12px;
            padding:12px;border:1px solid var(--line)}
  .counters div{text-align:center}
  .counters .v{font-size:21px;font-weight:800}
  .counters .k{font-size:10.5px;color:var(--muted);margin-top:2px}
  footer{color:var(--muted);font-size:11.5px;font-style:italic;
         text-align:center;padding:0 22px 18px;line-height:1.7}
  canvas{width:100%;height:150px;display:block}
  .badge{display:inline-block;padding:2px 7px;border-radius:6px;font-size:10.5px;
         background:var(--panel2);color:var(--muted);border:1px solid var(--line)}
  kbd{background:var(--panel2);border:1px solid var(--line);border-radius:5px;
      padding:1px 6px;font-size:11px}
</style>
</head>
<body>
<header>
  <div>
    <h1>IPS-ML <span>· ShieldNet</span> — interactive demo</h1>
    <div class="sub">real held-out flows · real model output · real enforcement
      decisions — drag the thresholds and every decision recomputes</div>
  </div>
  <div class="meta">
    Md Humayun · M.Tech CSE (Information Security &amp; Privacy) · SVNIT Surat<br>
    <b>soft-voting ensemble · macro-F1 0.8814 · FAR 0.00135 · 0.432 ms per flow</b>
  </div>
</header>

<main>
  <!-- ── LEFT: controls + wire ─────────────────────────────────────────── -->
  <section class="panel">
    <h2>Controls</h2>
    <div class="row">
      <button id="play" class="primary" style="flex:2">▶ Play</button>
      <button id="step" style="flex:1">Step</button>
      <button id="reset" style="flex:1">Reset</button>
    </div>

    <div class="lbl"><span>Speed</span><b id="spdV">6 flows/s</b></div>
    <input type="range" id="spd" min="1" max="20" value="6">

    <div class="lbl"><span>① Allow threshold — P(attack)</span><b id="alV">0.38</b></div>
    <input type="range" id="al" min="0.01" max="0.99" step="0.01" value="0.38">
    <div class="hint">below this a flow is allowed with no further checks</div>

    <div class="lbl"><span>② Block threshold — class confidence</span><b id="blV">0.90</b></div>
    <input type="range" id="bl" min="0.10" max="0.99" step="0.01" value="0.90">
    <div class="hint">below this the system abstains and asks a human</div>

    <div class="lbl"><span>Show only</span></div>
    <select id="filter"></select>

    <div class="lbl" style="margin-top:14px"><span>Incoming traffic</span></div>
    <div class="wire"><div class="rail"></div><div id="dots"></div></div>
    <div class="hint" style="text-align:center">each dot is one real test flow,
      coloured by the action taken</div>
  </section>

  <!-- ── CENTRE: inspector ─────────────────────────────────────────────── -->
  <section class="panel">
    <h2>Flow under inspection</h2>
    <div class="row" style="align-items:flex-start">
      <div>
        <div class="mono" style="color:var(--muted);font-size:12px"
             id="rowid">test-set row —</div>
        <div style="margin-top:8px;color:var(--muted);font-size:12px">ground truth</div>
        <div id="truth" style="font-size:19px;font-weight:700">—</div>
      </div>
      <div style="text-align:right">
        <div style="color:var(--muted);font-size:12px">predicted class</div>
        <div id="pred" style="font-size:19px;font-weight:700">—</div>
        <div id="match" style="font-size:12px;font-style:italic">&nbsp;</div>
      </div>
    </div>

    <div class="lbl" style="margin-top:16px">
      <span>① P(attack) — is this an attack at all?</span><b id="pa">—</b></div>
    <div class="gauge"><div class="fill" id="paFill"></div>
      <div class="mark" id="paMark"></div></div>

    <div class="lbl">
      <span>② confidence — do we know <i>which</i> attack?</span><b id="cf">—</b></div>
    <div class="gauge"><div class="fill" id="cfFill"></div>
      <div class="mark" id="cfMark"></div></div>

    <h2 style="margin-top:18px">Feature values (scaled)</h2>
    <div id="feat"></div>

    <h2 style="margin-top:16px">Detection rate vs false alarm rate
      <span class="badge">real sweep · all 749,394 test flows</span></h2>
    <canvas id="chart" width="900" height="300"></canvas>
    <div class="hint">the vertical line is your current allow threshold;
      the dashed red line is the 1 % false-alarm budget</div>
    <div id="sweepBox" style="margin-top:10px;background:var(--panel2);
         border:1px solid var(--line);border-radius:10px;padding:10px 12px">
      <div style="color:var(--muted);font-size:11.5px;margin-bottom:6px">
        At this threshold, measured on <b>all 749,394 held-out flows</b>
        (not just the sample on screen)</div>
      <div class="row" id="sweepVals"></div>
    </div>
  </section>

  <!-- ── RIGHT: verdict + audit ────────────────────────────────────────── -->
  <section class="panel">
    <h2>Enforcement decision</h2>
    <div class="verdict" id="verdict">—</div>
    <div style="color:var(--muted);font-size:12px">reason</div>
    <div id="reason" style="font-size:12.5px;margin:4px 0 14px">—</div>

    <div style="color:var(--muted);font-size:12px">why — top SHAP contributions</div>
    <div id="shap" style="margin-top:6px"></div>

    <h2 style="margin-top:18px">Audit log <span class="badge">click a row</span></h2>
    <table><thead><tr><th>Class</th><th>Conf</th><th>Action</th></tr></thead>
      <tbody id="log"></tbody></table>
  </section>
</main>

<div class="counters" id="counters"></div>

<footer>
  Attack flows are oversampled to <b id="ashare"></b> so the engine can be seen
  working; real traffic is 83 % benign. Every decision shown is the real
  engine's output on a real held-out flow, and the curve is the real threshold
  sweep over the entire test set.<br>
  <kbd>space</kbd> play/pause &nbsp; <kbd>→</kbd> step &nbsp; <kbd>r</kbd> reset
</footer>

<script id="payload" type="application/json">__DATA__</script>
<script>
(function(){
"use strict";
const D = JSON.parse(document.getElementById("payload").textContent);
const C = {ALLOW:"var(--green)", ALERT:"var(--amber)", BLOCK:"var(--red)",
           UNCERTAIN:"var(--grey)"};
const RAW = {ALLOW:"#2FBF71", ALERT:"#F2A900", BLOCK:"#E5544B",
             UNCERTAIN:"#9AA5B5"};

// Reconnaissance alerts and rate-limits; everything else blocks. This mirrors
// config.ACTION_POLICY in the Python codebase.
const ALERT_CLASSES = new Set(["PortScan"]);

let allow = D.defaults.allow, block = D.defaults.block;
let i = -1, playing = false, timer = null, speed = 6, filter = -1, sel = null;
let order = D.flows.map((_, k) => k);
const trail = [], log = [];
let seen = 0, act = {ALLOW:0, ALERT:0, BLOCK:0, UNCERTAIN:0};
let atk = 0, atkStop = 0, atkMiss = 0, ben = 0, benHit = 0;

/** The real ActionEngine logic, reimplemented exactly. */
function decide(f){
  const name = D.classes[f.p];
  if (f.p === 0 && f.a < allow)
    return {action:"ALLOW", reason:"benign with high confidence"};
  if (f.c < block)
    return {action:"UNCERTAIN",
            reason:"top-class confidence " + f.c.toFixed(3) +
                   " below block threshold " + block.toFixed(2) +
                   " — sent for human review"};
  return {action: ALERT_CLASSES.has(name) ? "ALERT" : "BLOCK",
          reason: name + " predicted with confidence " + f.c.toFixed(3)};
}

function el(id){ return document.getElementById(id); }

function fmtPct(x){ return (100*x).toFixed(4).replace(/0+$/,"").replace(/\.$/,"") + " %"; }

// ── sweep lookup: real DR/FAR over the full test set ──────────────────────
function sweepAt(t){
  if (!D.sweep.length) return null;
  let best = D.sweep[0];
  for (const s of D.sweep) if (Math.abs(s.t - t) < Math.abs(best.t - t)) best = s;
  return best;
}

// ── chart ─────────────────────────────────────────────────────────────────
const cv = el("chart"), cx = cv.getContext("2d");
function drawChart(){
  const W = cv.width, H = cv.height, pad = 34;
  cx.clearRect(0,0,W,H);
  if (!D.sweep.length){ return; }
  cx.strokeStyle = "#2A3E6B"; cx.lineWidth = 1;
  cx.beginPath(); cx.moveTo(pad,H-pad); cx.lineTo(W-6,H-pad);
  cx.moveTo(pad,6); cx.lineTo(pad,H-pad); cx.stroke();

  const X = t => pad + t*(W-pad-8);
  const Y = v => (H-pad) - v*(H-pad-8);

  // 1 % FAR budget
  cx.strokeStyle = "#E5544B"; cx.setLineDash([5,4]); cx.beginPath();
  cx.moveTo(pad, Y(0.01)); cx.lineTo(W-6, Y(0.01)); cx.stroke();
  cx.setLineDash([]);

  const line = (key, colour) => {
    cx.strokeStyle = colour; cx.lineWidth = 2; cx.beginPath();
    D.sweep.forEach((s,k) => k ? cx.lineTo(X(s.t), Y(s[key]))
                               : cx.moveTo(X(s.t), Y(s[key])));
    cx.stroke();
  };
  line("dr", "#5B9BD5");
  line("far", "#E5544B");

  cx.strokeStyle = "#F2A900"; cx.lineWidth = 2; cx.setLineDash([4,3]);
  cx.beginPath(); cx.moveTo(X(allow), 6); cx.lineTo(X(allow), H-pad); cx.stroke();
  cx.setLineDash([]);

  cx.fillStyle = "#8FA3C4"; cx.font = "12px sans-serif";
  cx.fillText("0", pad-4, H-pad+16); cx.fillText("1", W-14, H-pad+16);
  cx.fillText("threshold", W/2-30, H-pad+18);
  cx.fillStyle = "#5B9BD5"; cx.fillText("detection rate", pad+8, 18);
  cx.fillStyle = "#E5544B"; cx.fillText("false alarm rate", pad+8, 34);
}

// ── rendering ─────────────────────────────────────────────────────────────
function renderWire(){
  el("dots").innerHTML = trail.map((t,k) =>
    `<div class="dot" style="top:${8 + k*23}px;background:${RAW[t]}"></div>`
  ).join("");
}

function renderLog(){
  el("log").innerHTML = log.map((r,k) =>
    `<tr class="log ${sel===r.k?"sel":""}" data-k="${k}">
       <td>${r.cls}</td><td class="mono">${r.conf}</td>
       <td><span class="pill" style="background:${RAW[r.action]}22;
            color:${RAW[r.action]}">${r.action}</span></td></tr>`).join("");
  [...document.querySelectorAll("tr.log")].forEach(tr =>
    tr.onclick = () => { const r = log[+tr.dataset.k]; show(r.k, false); });
}

function renderCounters(){
  const sw = sweepAt(allow);
  const cells = [
    ["flows shown", seen, "var(--ink)"],
    ["ALLOW", act.ALLOW, "var(--green)"],
    ["ALERT", act.ALERT, "var(--amber)"],
    ["BLOCK", act.BLOCK, "var(--red)"],
    ["UNCERTAIN", act.UNCERTAIN, "var(--grey)"],
    ["attacks stopped", atkStop + "/" + atk, "var(--green)"],
    ["attacks missed", atkMiss, "var(--red)"],
    ["benign disrupted", benHit + "/" + ben, "var(--amber)"],
  ];
  el("counters").innerHTML = cells.map(c =>
    `<div><div class="v" style="color:${c[2]}">${c[1]}</div>
     <div class="k">${c[0]}</div></div>`).join("");

  const box = el("sweepVals");
  if (sw && box){
    const ok = sw.far <= 0.01;
    box.innerHTML = [
      ["detection rate", sw.dr.toFixed(4), "var(--blue)"],
      ["false alarm rate", sw.far.toFixed(5), ok ? "var(--green)" : "var(--red)"],
      ["precision", sw.prec.toFixed(4), "var(--ink)"],
      ["1 % FAR budget", ok ? "met" : "exceeded",
       ok ? "var(--green)" : "var(--red)"],
    ].map(c => `<div style="text-align:center;flex:1">
        <div style="font-size:17px;font-weight:800;color:${c[2]}">${c[1]}</div>
        <div style="font-size:10.5px;color:var(--muted)">${c[0]}</div></div>`
    ).join("");
  }
}

function show(k, advance){
  const f = D.flows[k];
  sel = k;
  const v = decide(f);
  const truth = D.classes[f.y], pred = D.classes[f.p];

  el("rowid").textContent = "test-set row #" + f.row.toLocaleString();
  el("truth").textContent = truth;
  el("truth").style.color = f.y === 0 ? "var(--ink)" : "#FFD8D5";
  el("pred").textContent = pred;
  el("match").textContent = f.y === f.p ? "matches ground truth"
                                        : "differs from ground truth";
  el("match").style.color = f.y === f.p ? "var(--green)" : "var(--amber)";

  el("pa").textContent = f.a.toFixed(3);
  el("cf").textContent = f.c.toFixed(3);
  const paF = el("paFill"), cfF = el("cfFill");
  paF.style.width = (100*f.a) + "%";
  paF.style.background = f.a >= allow ? "var(--red)" : "var(--green)";
  cfF.style.width = (100*f.c) + "%";
  cfF.style.background = f.c >= block ? "var(--green)" : "var(--amber)";
  el("paMark").style.left = (100*allow) + "%";
  el("cfMark").style.left = (100*block) + "%";

  el("feat").innerHTML = D.shown_features.map((nm,j) =>
    `<div class="kv"><span class="mono">${nm}</span>
     <span class="mono" style="color:var(--blue)">${f.f[j] >= 0 ? "+" : ""}${f.f[j].toFixed(3)}</span></div>`
  ).join("");

  const vd = el("verdict");
  vd.textContent = v.action;
  vd.style.color = C[v.action];
  vd.style.borderColor = C[v.action];
  vd.style.background = "transparent";
  el("reason").textContent = v.reason;

  el("shap").innerHTML = f.s.length ? f.s.map(s =>
    `<div class="kv"><span class="mono" style="color:var(--ink)">${D.features[s[0]]}</span>
     <span class="mono" style="color:${s[1] > 0 ? "var(--red)" : "var(--blue)"}">
     ${s[1] > 0 ? "+" : ""}${s[1].toFixed(2)}</span></div>`).join("")
    : `<div class="hint">SHAP unavailable</div>`;

  if (advance){
    seen++; act[v.action]++;
    const enforced = v.action === "BLOCK" || v.action === "ALERT";
    if (f.y !== 0){ atk++; if (enforced) atkStop++;
                    if (v.action === "ALLOW") atkMiss++; }
    else { ben++; if (enforced) benHit++; }
    trail.unshift(v.action); trail.length = Math.min(trail.length, 14);
    log.unshift({k, cls: pred.slice(0,20), conf: f.c.toFixed(2),
                 action: v.action});
    log.length = Math.min(log.length, 14);
    renderWire();
  }
  renderLog(); renderCounters();
}

function next(){
  const pool = order.filter(k => filter < 0 || D.flows[k].y === filter);
  if (!pool.length) return;
  i = (i + 1) % pool.length;
  show(pool[i], true);
}

function recompute(){
  // Replay every flow shown so far under the new thresholds.
  seen = 0; act = {ALLOW:0, ALERT:0, BLOCK:0, UNCERTAIN:0};
  atk = atkStop = atkMiss = ben = benHit = 0;
  for (const r of log.slice().reverse()){
    const f = D.flows[r.k], v = decide(f);
    r.action = v.action;
    seen++; act[v.action]++;
    const enforced = v.action === "BLOCK" || v.action === "ALERT";
    if (f.y !== 0){ atk++; if (enforced) atkStop++;
                    if (v.action === "ALLOW") atkMiss++; }
    else { ben++; if (enforced) benHit++; }
  }
  trail.length = 0;
  for (const r of log) trail.push(r.action);
  renderWire(); renderLog(); renderCounters(); drawChart();
  if (sel !== null) show(sel, false);
}

// ── wiring ────────────────────────────────────────────────────────────────
function setPlaying(p){
  playing = p;
  const b = el("play");
  b.textContent = p ? "❚❚ Pause" : "▶ Play";
  b.classList.toggle("playing", p);
  if (timer) clearInterval(timer);
  if (p) timer = setInterval(next, 1000/speed);
}

el("play").onclick = () => setPlaying(!playing);
el("step").onclick = () => { setPlaying(false); next(); };
el("reset").onclick = () => {
  setPlaying(false); i = -1; sel = null;
  trail.length = 0; log.length = 0;
  seen = 0; act = {ALLOW:0, ALERT:0, BLOCK:0, UNCERTAIN:0};
  atk = atkStop = atkMiss = ben = benHit = 0;
  renderWire(); renderLog(); renderCounters();
};
el("spd").oninput = e => {
  speed = +e.target.value;
  el("spdV").textContent = speed + " flows/s";
  if (playing) setPlaying(true);
};
el("al").oninput = e => {
  allow = +e.target.value; el("alV").textContent = allow.toFixed(2); recompute();
};
el("bl").oninput = e => {
  block = +e.target.value; el("blV").textContent = block.toFixed(2); recompute();
};

const sel0 = el("filter");
sel0.innerHTML = `<option value="-1">all classes</option>` +
  D.classes.map((c,k) => `<option value="${k}">${c}</option>`).join("");
sel0.onchange = e => { filter = +e.target.value; i = -1; };

document.addEventListener("keydown", e => {
  if (e.code === "Space"){ e.preventDefault(); setPlaying(!playing); }
  if (e.code === "ArrowRight"){ setPlaying(false); next(); }
  if (e.key === "r"){ el("reset").click(); }
});

el("ashare").textContent = Math.round(D.attack_share*100) + " %";
drawChart(); renderCounters(); next();
})();
</script>
</body>
</html>
"""


def build(n=700, attack_share=0.40, seed=11,
          out_name="IPS_ML_Interactive_Demo.html") -> str:
    """Write the self-contained interactive demo."""
    data = collect(n=n, attack_share=attack_share, seed=seed)
    payload = json.dumps(data, separators=(",", ":"))
    html = HTML.replace("__DATA__", payload)
    out = REPORTS_DIR / out_name
    out.write_text(html, encoding="utf-8")
    log.info("Wrote %s (%.1f MB, %d flows, sweep points %d)",
             out.name, len(html) / 1e6, len(data["flows"]),
             len(data["sweep"]))
    return str(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build the interactive demo")
    ap.add_argument("--n", type=int, default=700)
    ap.add_argument("--attack-share", type=float, default=0.40)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--out", default="IPS_ML_Interactive_Demo.html")
    a = ap.parse_args()
    build(n=a.n, attack_share=a.attack_share, seed=a.seed, out_name=a.out)
