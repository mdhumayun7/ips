# IPS-ML / ShieldNet — System Architecture

**Md Humayun** · M.Tech CSE (Information Security & Privacy), SVNIT Surat

The diagram is at [`reports/figures/00_architecture.png`](../reports/figures/00_architecture.png)
and is **generated from code** (`src/visualization/architecture.py`), so it cannot
drift out of date relative to the implementation. Every figure annotated on it is
a measured value from the run recorded in `reports/RESULTS.md`.

```bash
python -m src.visualization.architecture     # regenerate the diagram
```

---

## Design principles

| Principle | How it is enforced |
|---|---|
| **Leakage-safe by construction** | Split happens before anything is learned. Scaler, feature selection and resampling see training rows only. |
| **Reproducible** | One entry point (`main.py`), one seed (42), five idempotent stages. Every metric recomputable from stored predictions. |
| **Modular** | Five layers, each an independent package with a documented interface and its own unit tests. |
| **Measured, not asserted** | Latency, leakage, review load and duplicate counts are all measured and written to JSON artefacts. |
| **Safe by default** | Enforcement is simulated: the engine returns the firewall rule as a string and never executes it. A unit test asserts this. |

---

## Layer 1 — Data Ingestion

**Module:** `src/data/loader.py`

Converts raw capture into a fixed-length numeric vector. A *flow* is the
bidirectional exchange of packets sharing the 5-tuple (src IP, src port, dst IP,
dst port, protocol) within a timeout; CICFlowMeter computes 78 statistics per flow.
**The model never sees a packet** — only this vector. Anything the system can
detect must be visible here.

| Stage | Detail |
|---|---|
| Read | Per-file, chunked (200k rows), `latin-1` decoding. Peak RAM ≈ one file. |
| Clean | Strip column-name whitespace · `±inf → NaN` → drop row · drop null-label rows · drop identifier columns (`Flow ID`, IPs, `Timestamp`) so the model cannot memorise the attack schedule |
| Normalise labels | Web-attack labels contain bytes `EF BF BD` (U+FFFD) — the publishers' export lost the separator. Matching is on alphanumerics only, or one class silently becomes two. |
| De-duplicate | 64-bit row hashes over *features + label*, global across all 8 files, **before the split** |
| Persist | `X_clean.npy` float32 memmap + `y_clean.npy` int8 + `dataset_meta.json` |

**Measured:** 2,830,743 raw → 2,867 dropped (NaN/inf) → 329,896 duplicates removed
→ **2,497,980 clean flows × 78 features**, all 15 classes retained.

Stage 1 is cached per file, so an interrupted build resumes rather than restarts.

---

## Layer 2 — Preprocessing

**Modules:** `src/data/preprocessor.py`, `src/data/feature_engineer.py`

> **The order is the correctness property.** Split first, then learn everything
> from TRAIN only. Getting this wrong produces *better numbers*, not an error.

1. **Stratified split** — 70/30, seed 42 → 1,748,586 train / 749,394 test.
   Stratification is mandatory: with 11 Heartbleed flows an unstratified split
   could leave the class unevaluable.
2. **Feature selection (TRAIN only)** — zero-variance filter, 78 → 70 features
   (8 constant columns: bulk-transfer and backward-flag counters).
3. **Scaling (TRAIN only)** — `StandardScaler.partial_fit` over training chunks,
   then applied to both splits. Fitted scaler persisted for inference.
4. **Resampling (TRAIN only)** — balanced class weights carry the imbalance
   correction. Capped SMOTE (≤ 20k/class) is implemented, unit-tested, opt-in.

**Leakage audit:** 439 test rows (0.0586 %) have a feature-identical twin in train
with a *different* label — inherent CICIDS2017 label noise, quantified in
`reports/leakage_audit.json`, not assumed away.

---

## Layer 3 — ML Detection Engine

**Modules:** `src/models/base_model.py`, `src/models/model_zoo.py`

One abstract interface — `train` / `predict` / `predict_proba` / `save` / `load`
/ `get_params` — shared by every detector, which is what makes the comparison
table apples-to-apples rather than six bespoke scripts.

| Model | Role | Macro-F1 (15-class) |
|---|---|---|
| Logistic Regression | Baseline — sets the performance floor | 0.3955 |
| Random Forest | Strong non-linear baseline, free feature importance | 0.8058 |
| **XGBoost** | **Primary** — SOTA on tabular, fast inference, exact TreeSHAP | **0.8689** |
| LinearSVC | Large-margin linear comparison | 0.5158 |
| SVC (RBF) | Kernel comparison, O(n²)–O(n³) so subsampled | 0.4192 |
| MLP 64→32 | Deep-learning control experiment | 0.5390 |
| **Soft-voting ensemble** | **Final** — averages RF + XGB + LR probabilities | **0.8814** |

`predict_proba` is mandatory, not optional: the prevention engine needs a
confidence score, so a model that cannot express uncertainty cannot be deployed
inline. Where a model lacks native probabilities (LinearSVC) the decision
function is softmaxed and flagged as uncalibrated.

---

## Layer 4 — Decision & Prevention Engine

**Module:** `src/prevention/action_engine.py` — **research contribution #1**

Two thresholds answering two different questions:

| Threshold | Acts on | Question |
|---|---|---|
| `allow_threshold` | P(attack) | *Is this an attack at all?* — the operating point chosen against the FAR budget |
| `block_threshold` | confidence in the predicted class | *Do we know **which** attack, well enough to enforce automatically?* (≥ 0.90) |

Conflating these two collapses the UNCERTAIN band to zero — a real bug found
during evaluation (see `research/deviation.md`, D-10).

```
P(attack) < allow_threshold                 → ALLOW
confidence < block_threshold                → UNCERTAIN → analyst queue
otherwise                                   → class policy: BLOCK or ALERT
```

Class → action policy lives in `config.ACTION_POLICY`: DoS/DDoS/Patators/Bot/Web
attacks → BLOCK; PortScan → ALERT + rate-limit; BENIGN → ALLOW.

**Measured over 749,394 test flows:** 94.61 % of attacks blocked or alerted,
**0.0149 % missed**, **0.0486 % of benign traffic disrupted**, 1.62 % review load.
Both error types beat the two-outcome configuration.

**Enforcement is simulated.** `firewall_rule()` returns the iptables string and
never executes it — auto-shelling to a firewall from model output is how a false
positive becomes an outage.

---

## Layer 5 — Explainability, Evaluation & Audit

**Modules:** `src/explainability/shap_explainer.py`, `src/evaluation/`,
`src/visualization/`, `src/utils/report_builder.py` — **research contribution #2**

- **TreeSHAP** — global ranking + per-flow attribution. Falls back to XGBoost's
  native `pred_contribs` when shap's model reader cannot parse a multi-class
  booster (same algorithm, no dependency on shap's loader).
- **Natural-language reason** — rendered per decision and written with the action,
  severity and confidence to `reports/decision_log.jsonl` (append-only).
- **Evaluation** — macro-F1, detection rate, FAR, PR-AUC, MCC, per-class report,
  confusion matrices, threshold sweep, FAR-budgeted operating point.
- **Report builder** — `RESULTS.md` is *derived* from the artefacts, so the
  write-up and the code cannot drift apart.

---

## Data flow summary

```
data/raw/*.csv                 8 files, 2,830,743 flows
      │  loader.py  (clean · dedupe · encode)
      ▼
X_clean.npy                    2,497,980 × 78  float32 memmap
      │  preprocessor.py  (split → select → scale)
      ▼
X_train_scaled.npy (1,748,586 × 70)   X_test_scaled.npy (749,394 × 70)
      │  train.py  (6 models + ensemble, both tasks)
      ▼
models_saved/*.pkl  +  reports/predictions/*.npy
      │  evaluate.py  (metrics · figures · SHAP · prevention · latency)
      ▼
reports/RESULTS.md · model_comparison.csv · decision_log.jsonl · figures/
```

---

## Repository map

```
IPS_Project/
├── main.py                  single entry point — 5 idempotent stages
├── train.py                 resumable training orchestrator
├── evaluate.py              figures · SHAP · prevention · latency
├── predict.py               single-flow decision + explanation (viva demo)
├── score_chunked.py         resumable scoring for expensive models
├── src/
│   ├── data/                loader · preprocessor · feature_engineer
│   ├── models/              base_model · model_zoo
│   ├── evaluation/          metrics · evaluator
│   ├── prevention/          action_engine
│   ├── explainability/      shap_explainer
│   ├── visualization/       plots · architecture
│   └── utils/               config · logger · report_builder
├── tests/                   29 unit tests
├── reports/                 RESULTS.md · figures/ · audit logs
├── research/                Research.md · deviation.md
└── docs/                    report (docx/pdf) · presentation · RUNBOOK
```
