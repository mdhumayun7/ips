<div align="center">

# 🛡️ IPS-ML · ShieldNet

### An Intelligent Intrusion Prevention System using Ensemble Machine Learning with Explainable AI

**M.Tech Dissertation** · Md Humayun · Computer Science & Engineering (Information Security and Privacy) · SVNIT Surat

![Python](https://img.shields.io/badge/python-3.10-blue)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.7-orange)
![XGBoost](https://img.shields.io/badge/XGBoost-3.2-green)
![Tests](https://img.shields.io/badge/tests-29%20passing-brightgreen)
![Dataset](https://img.shields.io/badge/CICIDS2017-2.5M%20flows-lightgrey)
![License](https://img.shields.io/badge/license-Academic%20Use%20with%20Attribution-red)

*Every number in this repository was produced by this code and can be regenerated with one command.*

</div>

---

## Research paper (v2, December 2026)

The [`paper/`](paper/) folder contains a conference-style manuscript built on this project, *"Outside the Random Split: False-Alarm-Controlled Intrusion Prevention for Unseen Attack Families and Drifting Traffic"*. It re-evaluates the detector under zero-day (leave-one-attack-family-out) and day-level temporal protocols with 5 seeds, adds a benign-density branch with conformal BLOCK/ALERT guarantees and a drift gate, and includes a scripted 12-point audit.

- Manuscript: [`paper/manuscript/main.pdf`](paper/manuscript/main.pdf) (LaTeX source alongside)
- Technical report: [`paper/report/technical_report.md`](paper/report/technical_report.md)
- Figures, tables, raw per-seed results and every script: [`paper/figures`](paper/figures), [`paper/tables`](paper/tables), [`paper/code`](paper/code)
- Everything in one archive: [`paper/release/ShieldNet_paper_package_v2.zip`](paper/release/ShieldNet_paper_package_v2.zip)

The headline numbers in the Results section below are closed-world (random split). The paper shows why they do not carry over to unseen attack families.

---

## The problem in three sentences

A signature-based intrusion prevention system can only detect attacks somebody has already written a rule for, and encryption is steadily removing the payload those rules inspect. Machine learning on flow metadata gets around both limitations — but an **inline** prevention device executes its own predictions, so every model error becomes an operational event: a false positive does not raise an alert for a human to dismiss, it **drops a legitimate connection**.

This project therefore treats the detector as one component of a control system rather than as a classifier, and measures the cost of being wrong.

---

## Results

Trained on **2,497,980** audited CICIDS2017 flows. Every model evaluated on the **identical** held-out test set of **749,394** flows.

| Task | Best model | Accuracy | **Macro-F1** | Detection rate | **False alarm rate** |
|---|---|---:|---:|---:|---:|
| 15-class | **Soft-voting ensemble** | 0.9984 | **0.8814** | 0.9995 | **0.00135** |
| 15-class | XGBoost | 0.9985 | 0.8689 | 0.9997 | 0.00129 |
| Binary | **XGBoost** | 0.9991 | **0.9983** | 0.9998 | **0.00108** |

> **Accuracy is deliberately not the headline.** On this corpus, predicting "benign" for every flow scores **82.96 % accuracy** and detects nothing — a failure mode encoded as a unit test in [`tests/unit/test_metrics.py`](tests/unit/test_metrics.py). Logistic Regression illustrates it live: **0.7958 accuracy, 0.3955 macro-F1, 23.9 % false alarm rate**.

**Prevention engine**, measured over the full test set:

| | |
|---|---|
| Attack flows blocked or alerted | **94.61 %** |
| Attack flows missed entirely | **0.0149 %** |
| Benign traffic disrupted | **0.0486 %** |
| Routed to human review | 1.62 % of traffic |
| Inference latency | **0.432 ms** median · **0.886 ms** p99 · 112,054 flows/s batched |

---

## Architecture

<div align="center">
  <img src="reports/figures/00_architecture.png" alt="IPS-ML system architecture" width="720">
</div>

Five layers, each an independent package with its own tests. The diagram is **generated from code** ([`src/visualization/architecture.py`](src/visualization/architecture.py)), so it cannot drift out of date, and every annotation on it is a measured value.

---

## Try it — no installation

**[`reports/IPS_ML_Interactive_Demo.html`](reports/IPS_ML_Interactive_Demo.html)** — download and double-click. One self-contained file, works offline.

- Play, pause or step through **700 real held-out flows**
- **Drag the two decision thresholds** and watch every decision recompute live
- See the real **full-test-set** detection rate and false alarm rate at your chosen threshold
- Filter by attack class; click any flow for its real SHAP explanation

| Allow threshold | Detection rate | False alarm rate | 1 % budget |
|---:|---:|---:|---|
| 0.01 | 1.0000 | 37.5 % | ✘ exceeded |
| **0.38** | 0.9999 | 0.897 % | ✔ met |
| 0.95 | 0.9766 | 0.065 % | ✔ met |

That table is the whole argument of the project, and the demo lets you produce it by dragging a slider.

**[`reports/IPS_ML_Live_Simulation.mp4`](reports/IPS_ML_Live_Simulation.mp4)** — a 90-second video of the same thing, for slides.

The browser demo's decision logic is verified against the Python `ActionEngine`: across all 700 embedded flows, the two agree on **every** action.

---

## What makes this different from a classification table

| # | Contribution | Evidence |
|---|---|---|
| **1** | **Confidence-aware prevention.** Three outcomes — ALLOW / UNCERTAIN / BLOCK — with the operating point chosen by sweeping the threshold against a stated false-alarm budget, not by `argmax`. | Missed attacks **0.0149 %** and benign disruption **0.0486 %** — both *lower* than the two-outcome configuration (0.0462 % / 0.1337 %) at a review cost of 1.62 % |
| **2** | **Explanation inside the enforcement path.** SHAP attributions are computed at decision time and written to an append-only audit log next to the action. | [`reports/decision_log.jsonl`](reports/decision_log.jsonl) |
| **3** | **Security-first, audited evaluation.** Recall and false alarm rate as primary metrics, full per-class disclosure, leakage measured rather than assumed, every metric independently recomputed. | [`reports/RESULTS.md`](reports/RESULTS.md) · 0 mismatches across 14 model records |

---

## How it compares to published work

| Source | Model | Metric | Value |
|---|---|---|---|
| Sharafaldin et al., ICISSP 2018 (dataset authors) | Random Forest | aggregated F1 | 0.97 |
| Comparative benchmark, Preprints.org 2024 | XGBoost | accuracy / macro-F1 | 0.9984 / 0.83 |
| **This work** | XGBoost | accuracy / macro-F1 | **0.9985 / 0.8689** |
| **This work** | Soft-voting ensemble | accuracy / macro-F1 | **0.9984 / 0.8814** |

Per class against the Random Forest baseline reported by **Engelen et al. (WTMC 2021)** on the *same original files* — gains concentrate exactly where they should, in the rare classes, and were obtained **without synthetic oversampling**:

| Class | Engelen RF — F1 | IPS-ML ensemble — F1 | Δ |
|---|---:|---:|---:|
| Web Attack – SQL Injection | 0.11 | **0.5000** | **+0.39** |
| Heartbleed | 0.77 | **1.0000** | **+0.23** |
| Web Attack – XSS | 0.18 | **0.4043** | **+0.224** |
| Bot | 0.60 | **0.7752** | **+0.175** |
| DoS / DDoS / PortScan / Patators | 0.99 | 0.994 – 0.999 | ≈ 0 |

Full analysis with caveats: **[`research/Research.md`](research/Research.md)**.

---

## Quickstart

```bash
git clone https://github.com/mdhumayun7/ips.git
cd ips

python -m venv ips_env
ips_env\Scripts\activate        # Windows
# source ips_env/bin/activate   # Linux / macOS
pip install -r requirements.txt

# Trained models are committed, so this works immediately:
set PYTHONPATH=.
python predict.py --random-attack     # one flow → decision + SHAP explanation
```

To reproduce everything from scratch, download CICIDS2017 into `data/raw/`
(instructions in [`data/README.md`](data/README.md)) and run:

```bash
pytest tests/ -v          # 29 unit tests
python main.py --quick    # ~10 minute smoke run
python main.py            # full pipeline: build → preprocess → train → evaluate → report
```

Full operational detail — including what to verify before trusting a result — is in **[`docs/RUNBOOK.md`](docs/RUNBOOK.md)**.

---

## Selected figures

<div align="center">
  <img src="reports/figures/12_metrics_explainer.png" alt="Metrics in security terms" width="620">
  <br><em>Every metric is one confusion-matrix cell divided by another — which ratio you pick is a security decision.</em>
  <br><br>
  <img src="reports/figures/09_threshold_sweep_multiclass.png" alt="Operating point selection" width="620">
  <br><em>Choosing the operating point against a 1 % false-alarm budget, rather than inheriting it from argmax.</em>
</div>

All 36 figures live in [`reports/figures/`](reports/figures).

---

## Documentation

| Document | What it is |
|---|---|
| **[Project Handbook (PDF)](docs/IPS_ML_Project_Handbook.pdf)** | 51 pages — problem, every concept explained, architecture, dataset, metrics, results, code file by file, and a 46-question viva bank |
| **[Dissertation Report (PDF)](docs/IPS_ML_Dissertation_Report.pdf)** | 34 pages — 7 chapters + 2 appendices, formal write-up |
| **[Defence deck (PPTX)](docs/presentation/IPS_ML_Defence.pptx)** | 34 slides with speaker notes |
| [`reports/RESULTS.md`](reports/RESULTS.md) | Auto-generated results — every number read back from stored artefacts |
| [`research/Research.md`](research/Research.md) | Comparison against published work, per class |
| [`research/deviation.md`](research/deviation.md) | Deviation register — 13 entries with impact ratings |
| [`docs/architecture.md`](docs/architecture.md) | Architecture, layer by layer |
| [`docs/phase0_foundations.md`](docs/phase0_foundations.md) | First-principles background: IDS vs IPS, attack taxonomy, threat model |
| [`data/README.md`](data/README.md) | Dataset provenance, verified integrity, and seven documented data traps |

---

## Repository layout

```
ips/
├── main.py                  one entry point — 5 idempotent stages
├── train.py                 resumable training orchestrator
├── evaluate.py              figures · SHAP · prevention · latency
├── predict.py               single-flow decision + explanation (live demo)
├── score_chunked.py         resumable scoring for expensive models
├── src/
│   ├── data/                loader · preprocessor · feature_engineer
│   ├── models/              base_model · model_zoo (6 detectors + ensemble)
│   ├── evaluation/          metrics · evaluator
│   ├── prevention/          action_engine  ← contribution 1
│   ├── explainability/      shap_explainer ← contribution 2
│   ├── visualization/       plots · architecture · concepts · simulation · interactive
│   └── utils/               config · logger · report_builder
├── tests/                   29 unit tests
├── reports/                 RESULTS.md · figures/ · audit logs · demo · video
├── research/                Research.md · deviation.md
└── docs/                    handbook · report · presentation · runbook
```

4,282 lines of documented Python across 20 modules, plus 305 lines of tests.

---

## Honest limitations

Stated here rather than buried, because an examiner should not have to find them:

- **No hyper-parameter tuning.** All models use fixed defaults, so the reported macro-F1 is a lower bound — and it already exceeds the published 0.83.
- **No cross-validation.** A single stratified 70/30 hold-out, so no confidence intervals. The rarest classes (Heartbleed: 3 test flows) have no statistical power and are marked anecdotal wherever they appear.
- **No cross-dataset validation.** NSL-KDD is scripted but not executed, so generalisation remains an objective, not a result.
- **Dataset artefacts.** Engelen et al. document that 25.9 % of CICIDS2017 consists of TCP appendices with no attack semantics; this sets a ceiling on any model using these files.
- **No adversarial evaluation.** The threat model assumes a black-box adversary.
- **Enforcement is simulated.** The engine returns the firewall rule as a string and never executes it — a unit test asserts this.

Full register with impact ratings: [`research/deviation.md`](research/deviation.md).

---

## Citation

```bibtex
@mastersthesis{humayun2026ipsml,
  author  = {Md Humayun},
  title   = {IPS-ML: An Intelligent Intrusion Prevention System using
             Ensemble Machine Learning with Explainable AI},
  school  = {Sardar Vallabhbhai National Institute of Technology, Surat},
  year    = {2026},
  type    = {M.Tech dissertation},
  url     = {https://github.com/mdhumayun7/ips}
}
```

## License

[Academic Use with Attribution](LICENSE) — free for study, research and teaching with citation; commercial use requires written consent.

**Dataset:** CICIDS2017 belongs to the Canadian Institute for Cybersecurity and is *not* redistributed here. Download it from [unb.ca/cic/datasets/ids-2017.html](https://www.unb.ca/cic/datasets/ids-2017.html).

**Disclaimer:** built strictly for academic research on public benchmark data. It does not endorse or facilitate unauthorised access to any system.
