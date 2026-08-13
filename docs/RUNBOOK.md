# RUNBOOK — how to run IPS-ML

Everything is one command. Read this page once, then you never have to think
about the order of operations again.

---

## 0. One-time setup

```bash
cd "D:\SVNIT\SVNIT\PLACEMENT\Projects\Ongoing project\IPS_Project"

python -m venv ips_env
ips_env\Scripts\activate            # Windows
# source ips_env/bin/activate       # Linux / macOS

pip install --upgrade pip
pip install -r requirements.txt

python -c "import sklearn, xgboost, shap, imblearn; print('Setup OK')"
```

Data is already in `data/raw/` — all eight CICIDS2017 CSVs, verified at
2,830,743 flows.

---

## 1. Smoke test first (≈ 10 minutes)

Never start a multi-hour run without proving the pipeline works end to end.

```bash
set PYTHONPATH=.                     # Windows
# export PYTHONPATH=.                # Linux / macOS

pytest tests/ -v                     # 25 unit tests, should be all green
python main.py --quick               # 300k training cap, no SHAP
```

If `reports/RESULTS.md` appears with real numbers in it, the pipeline is
sound and you can commit to the full run.

---

## 2. Full run

```bash
python main.py
```

Stages, in order. Each is idempotent — rerunning skips completed work.

| Stage | What it does | Rough time* |
|---|---|---|
| `build` | 8 CSVs → clean, deduplicated float32 memmap | 2–3 min |
| `preprocess` | stratified split → train-only feature selection → train-only scaling | 3–5 min |
| `train` | 6 detectors + ensemble, binary and 15-class | 1–4 h |
| `evaluate` | metrics, 10 figures, SHAP, prevention engine, latency | 15–30 min |
| `report` | `reports/RESULTS.md` | seconds |

\* on 4 cores / 16 GB. XGBoost and Random Forest dominate; RBF-SVM and MLP
are capped at a subsample by design.

### Useful variations

```bash
python main.py --from train              # skip data prep, already built
python main.py --only evaluate           # regenerate figures and report
python main.py --smote                   # enable SMOTE on the training set
python train.py --models xgboost --task multiclass
python train.py --task multiclass --ensemble-only
python evaluate.py --task multiclass --skip-shap
```

### If a machine is short on RAM

```bash
python train.py --train-cap 500000       # stratified, all classes retained
```

Every model's `n_train` is printed in the comparison table, so a capped run
stays honest — the reader can see exactly what each number came from.

### If the project is on a slow or network drive

Intermediates are several GB and get rewritten repeatedly. Point them at a
fast local disk; nothing there is a deliverable.

```bash
set IPSML_SCRATCH=C:\ips_scratch
```

---

## 3. What you get

```
reports/
├── RESULTS.md                  every number, auto-generated
├── model_comparison.csv        headline table
├── experiment_log.json         full records incl. confusion matrices
├── decision_log.jsonl          prevention engine audit trail
├── prevention_summary_*.json   action counts, review load
├── latency_*.json              inline latency benchmark
├── shap/global_importance.json feature ranking
└── figures/                    10 x 300-DPI PNGs, report-ready
```

**Figures produced**

1. class distribution (log axis — the imbalance story)
2. feature correlation heatmap
3. confusion matrix, one per model
4. ROC curves, all models overlaid
5. precision-recall curves (the honest view under imbalance)
6. feature importance, RF and XGBoost
7. SHAP beeswarm summary
8. model comparison bar chart
9. threshold sweep with the chosen operating point
10. prevention-engine action distribution

---

## 3a. The interactive demo

```bash
python -m src.visualization.interactive              # 700 flows
python -m src.visualization.interactive --n 1200 --attack-share 0.35
```

Writes `reports/IPS_ML_Interactive_Demo.html` — one self-contained file with no
external dependencies. Double-click it; it works offline.

What it lets you do in a viva:

- **Drag the allow threshold** and watch the real full-test-set detection rate
  and false alarm rate update, with the 1 % budget marked. At 0.01 the detection
  rate is 1.0000 but the false alarm rate is 37.5 % — budget exceeded. At 0.38 it
  is 0.9999 at 0.897 %. That single interaction is the project's core argument.
- **Drag the block threshold** and watch flows move into the UNCERTAIN band —
  the third outcome appearing and disappearing in front of the examiner.
- **Filter to one attack class** and step through only those flows.
- **Click any audit-log row** to re-inspect that flow's SHAP attribution.

The browser's decision logic is verified against the Python `ActionEngine`:
across all 700 embedded flows the two agree on every single action.

---

## 3b. The demo video

```bash
python -m src.visualization.simulation                 # ~40 s clip
python -m src.visualization.simulation --n 216 --hold 5 # 90 s at 12 fps
```

Streams real held-out flows through the real `ActionEngine` and renders
`reports/IPS_ML_Live_Simulation.mp4`. Nothing is staged: the probabilities are
the ensemble's saved predictions for those exact rows, and the explanations are
real TreeSHAP attributions.

On a slow machine, render the frames in slices and encode them yourself:

```bash
python -m src.visualization.simulation --n 216 --hold 5 --frame-dir frames --start 0   --end 75
python -m src.visualization.simulation --n 216 --hold 5 --frame-dir frames --start 75  --end 150
python -m src.visualization.simulation --n 216 --hold 5 --frame-dir frames --start 150 --end 216
ffmpeg -framerate 12 -i frames/f_%06d.png -c:v libx264 -pix_fmt yuv420p -crf 20 out.mp4
```

---

## 4. Before you trust any result

Four checks, every time:

1. **`pytest tests/ -v` is green.** `test_metrics.py` contains the base-rate
   trap as an executable assertion; if it fails, the metrics are wrong.
2. **Row counts match `data/README.md`** — 2,830,743 raw. If the clean count
   is wildly lower, an input file is truncated. This happened once already
   (see `docs/progress.md`, issue in Session 2).
3. **`n_train` in the comparison table is what you expect.** A model that
   quietly trained on 50k rows should not be compared against one trained
   on 2 M without that being visible.
4. **Never quote accuracy as the headline.** Quote F1-macro, DR and FAR.
   The report generator already orders them this way.

---

## 5. Notebook hygiene

The exploratory notebook is not the pipeline. If you record a number from a
notebook, first do **Kernel → Restart & Run All**. A notebook that only
works when cells are run out of order is not reproducible, and a
non-reproducible result cannot go in a dissertation.
