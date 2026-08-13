# IPS-ML — Progress Tracker

*Update this at the end of every session. It is the input to the Session Continuity Protocol.*

---

## Status board

| Phase | Focus | Status | Date |
|---|---|---|---|
| 0 | Conceptual foundation (Module 1A–1E) | ✔ **complete** | 2026-08-13 |
| 1 | Environment setup + rigorous EDA | ▶ **next** | — |
| 2 | Preprocessing pipeline | ○ pending | — |
| 3 | Baselines (LR + RF) | ○ pending | — |
| 4 | XGBoost + SVM | ○ pending | — |
| 5 | Voting ensemble | ○ pending | — |
| 6 | Hyperparameter tuning | ○ pending | — |
| 7 | Visualization suite | ○ pending | — |
| 8 | XAI (SHAP + LIME) | ○ pending | — |
| 9 | Cross-dataset validation | ○ pending | — |
| 10 | Prevention engine | ○ pending | — |
| 11 | Report writing | ○ pending | — |
| 12 | Slides + viva | ○ pending | — |

---

## Session log

### Session 1 — 2026-08-13 · Phase 0

**Built**

- Full repository scaffold per charter (`src/` with 8 subpackages, `tests/`, `reports/`, `research/`, `docs/`, `models_saved/`).
- `requirements.txt` — charter pins converted to lower bounds so the environment installs cleanly on current Python; `pip freeze > requirements.lock.txt` after the final training run for bit-exact reproducibility.
- `.gitignore` — excludes the 844 MB dataset, trained models, and generated figures.
- `docs/phase0_foundations.md` — Module 1A–1E in full, plus the three-sentence research gap and a five-question self-test.
- `data/README.md` — dataset provenance, verified row counts, class distribution, and seven documented data-quality traps.

**Verified**

- CICIDS2017 on disk is **complete and unmodified**: 2,830,743 flows across 8 files, 79 columns each. Row count and per-class counts match Sharafaldin et al. (2018) exactly — including the 11 Heartbleed samples. Worst imbalance ratio: **206,645 : 1**.

**Next session (Phase 1)**

1. Create and activate `ips_env`, install requirements, verify imports.
2. Build `src/data/loader.py` — loads all 8 CSVs with `encoding='latin-1'`, strips column whitespace, normalises label strings, concatenates.
3. Rigorous EDA across the *combined* dataset (not one file): class distribution, missing/infinite audit, correlation heatmap, constant-column detection.
4. Download NSL-KDD into `data/raw/NSL_KDD/`.

**Before the next session**

- Answer the five self-test questions in writing (`research/experiment_notes.md`).
- Read Tavallaee et al. (2009) — the NSL-KDD paper. Skim Sharafaldin et al. (2018) — CICIDS2017.

---

### Session 2 — 2026-08-13 · Phase 1–2 (pipeline code) · **interrupted**

**Built (all on disk, complete)**

- `src/utils/config.py` — every path, seed, hyper-parameter and the action policy in one place. Supports `IPSML_SCRATCH` / `IPSML_RAW` env overrides so multi-GB intermediates can live on a fast local disk.
- `src/utils/logger.py` — stdout + `reports/logs/ips_ml.log`, plus a `Timer` context manager.
- `src/data/loader.py` — two-stage, resumable, chunked CICIDS2017 loader. Stage 1 cleans and caches each CSV as a float32 `.npy` part; stage 2 merges with global exact-duplicate removal via 64-bit row hashes. Peak RAM ≈ one file.
- `src/data/preprocessor.py` — stratified split → train-only feature selection → train-only chunked `StandardScaler` → scaled memmaps. Leakage-safe by construction.
- `src/data/feature_engineer.py` — memory-efficient per-class SMOTE (identical algorithm to imblearn, but searches neighbours only within the minority class), capped at 20,000/class with random duplication for classes with < 2 real samples.
- `requirements.txt`, `.gitignore`, `README.md`, `data/README.md`, `docs/phase0_foundations.md`.

**Executed successfully**

- Stage 1 ran over all 8 CSVs. Rows kept after NaN/inf removal: 529,481 · 445,645 · 691,406 · 170,231 · (part04 pending re-run) · 190,911 · 286,096 · 225,711.
- NaN/inf drop counts are small and per-file (34–1,297 rows), i.e. no class is being silently destroyed.

**Three real bugs found and fixed during the run** (each would have corrupted results)

1. **Web-attack labels are already mangled in the published CSVs.** The separator bytes are `EF BF BD` (UTF-8 for U+FFFD) — the dataset authors' own export lost the original en-dash, so *no* encoding choice recovers it. `data/README.md` said to read as `latin-1`; that is still correct for the file, but label matching must ignore non-alphanumeric characters. Fixed in `normalise_label()`.
2. **Null labels exist** in `Thursday-WorkingHours-Afternoon-Infilteration` (1 row). An unlabelled flow can neither be trained on nor scored; it is now dropped and counted rather than guessed at.
3. **A truncated input file was silently in use.** The local working copy of the Infiltration CSV was 44,433,408 bytes against a true 83,102,436 — a partial copy. It parsed cleanly and produced 150,966 rows instead of 288,602. **Nothing errored.** Caught only by comparing file sizes against the source. Lesson for the dissertation: verify byte sizes or checksums of inputs, not just that the parse succeeded.

**Blocked**

The Linux sandbox wedged (`useradd: input/output error`) immediately after the truncated file was re-copied. All source code is safe on disk; only the regenerable intermediates in scratch were lost.

**Resume from here** (everything below is one command each, in order):

```bash
cd <project root>
export PYTHONPATH=.
python -m src.data.loader --stage1      # ~1 min, resumable, cached per file
python -m src.data.loader --stage2      # merge + global dedupe
python -m src.data.preprocessor         # split, scale, feature select
```

**Known environment constraint discovered:** each sandbox shell call is capped at ~178 s and runs in its own PID namespace, so background jobs do not survive between calls. Long training must therefore be either checkpointed across calls or run on the user's own machine. `RandomForest`/`SVC-RBF` on 2 M flows will not fit in a 178 s slice — plan for incremental/`warm_start` training or a documented stratified training subsample with evaluation still on the full test set.

---

### Session 3 — 2026-08-13 · full implementation written (sandbox unavailable)

The Linux sandbox stayed wedged for this whole session, so nothing could be
executed. Instead the remaining implementation was written in full, so the
entire pipeline runs with one command as soon as an environment is available
— ideally on your own laptop, which has more cores and no execution time cap.

**Written this session**

| File | Purpose |
|---|---|
| `src/models/base_model.py` | Abstract interface (Charter 5A) — train/predict/predict_proba/save/load/get_params, plus batched memmap inference |
| `src/models/model_zoo.py` | All six detectors + soft-voting ensemble; per-model rationale in the docstrings |
| `src/evaluation/metrics.py` | FAR, detection rate, F1-macro, PR-AUC, MCC, threshold sweep, FAR-budgeted operating point |
| `src/evaluation/evaluator.py` | Evaluation from saved predictions, experiment log, comparison table, Markdown renderers |
| `src/visualization/plots.py` | All 10 report figures at 300 DPI, colour-blind-safe |
| `src/explainability/shap_explainer.py` | Global + local TreeSHAP, and the natural-language "why was this blocked" renderer |
| `src/prevention/action_engine.py` | Confidence-aware ALLOW/UNCERTAIN/BLOCK engine, JSONL audit log, simulated iptables rules, latency benchmark |
| `src/utils/report_builder.py` | Auto-generates `reports/RESULTS.md` from artefacts — the write-up can never drift from the code |
| `train.py` | Resumable training orchestrator, both tasks, ensemble by probability averaging (no refit) |
| `evaluate.py` | Figures + SHAP + prevention simulation + latency, all from saved artefacts |
| `predict.py` | Single-flow decision with explanation — the live viva demo |
| `main.py` | One entry point, five idempotent stages |
| `tests/` | 25 unit tests, incl. custom SMOTE vs imblearn and the base-rate trap |
| `docs/RUNBOOK.md` | How to run everything, and what to check before trusting a result |

**Design decisions made (each is defensible in the viva)**

- **SMOTE is capped at 20,000 per class, not raised to the majority count.** Turning 11 real Heartbleed flows into 1.59 M synthetic ones would mean 99.9993 % of that class is invention; the model would learn the interpolation geometry, not the attack. Class weights carry the rest of the load.
- **Custom SMOTE implementation.** SMOTE only ever searches within one minority class, so the majority class never needs to be in the neighbour search. Identical algorithm, orders of magnitude cheaper — and `tests/unit/test_smote.py` verifies it against imblearn distributionally.
- **RBF-SVM and MLP train on a documented stratified subsample** (Charter 5E permits this); every model is evaluated on the full test set and `n_train` appears in the comparison table so the comparison stays honest.
- **The ensemble averages saved probabilities** instead of refitting members — mathematically identical to `VotingClassifier(voting='soft')`, seconds instead of hours.
- **Firewall enforcement is simulated.** `firewall_rule()` returns a string and never executes; auto-shelling to iptables from model output is how a false positive becomes an outage.

**Next session (in order)**

```bash
pytest tests/ -v          # prove the metrics and SMOTE are correct
python main.py --quick    # ~10 min end-to-end smoke run
python main.py            # full run
```

---

### Session 4 — 2026-08-13 · **full pipeline executed end to end** ✔

Phases 1–10 complete. Every number below was produced by the code in this
repo and independently re-verified.

**Data**

- 2,830,743 raw flows → 2,867 dropped (NaN/inf) → 329,896 exact duplicates removed → **2,497,980 clean flows × 70 features** (8 constant columns dropped, all identified from training rows only).
- Stratified split: 1,748,586 train / 749,394 test. Every one of the 15 classes survives in both splits, including Heartbleed (8 train / 3 test).

**Headline results (full 749,394-flow test set for every model)**

| Task | Best model | F1-macro | DR | FAR |
|---|---|---|---|---|
| 15-class | **soft-voting ensemble** | **0.8814** | 0.9995 | 0.00135 |
| 15-class | XGBoost | 0.8689 | 0.9997 | 0.00129 |
| binary | XGBoost | **0.9983** | 0.9998 | 0.00108 |

The ensemble is the best multiclass model — the charter's predicted headline
result, obtained rather than assumed.

**The story the numbers tell (this is what the report should argue)**

- Accuracy is useless here and the table proves it: Logistic Regression scores **0.7958 accuracy** on the 15-class task with **F1-macro 0.3955** and a **23.9 % false alarm rate**. Deployed inline, it would block roughly one in four legitimate connections.
- Tree ensembles dominate. XGBoost multiclass: 0.9985 accuracy but 0.8689 F1-macro — the gap between those two numbers *is* the class-imbalance problem, made visible.
- Hard classes are exactly the ones theory predicts: Web Attack – XSS F1 0.4043, Web Attack – Brute Force 0.7533, Bot precision 0.6386. All are attacks whose signal is weak in flow metadata.
- Heartbleed scored F1 1.0000 — on **3 test flows**. Reported, but stated as an anecdote, not evidence.
- The MLP result answers the "why not deep learning" viva question empirically: **F1-macro 0.5390 vs 0.8689** for XGBoost on identical data.

**Prevention engine (contribution #1) — multiclass**

| | |
|---|---|
| Attack flows blocked or alerted | **94.61 %** |
| Attack flows routed to human review | 5.37 % |
| **Attack flows missed entirely** | **0.0149 %** |
| Benign flows disrupted | **0.0486 %** |
| Analyst review load | 1.62 % of all traffic |

That is the trade the design buys: reviewing 1.6 % of traffic reduces missed
attacks to 1 in 6,700 and benign disruption to 1 in 2,060.

**Latency (contribution: deployability)** — XGBoost multiclass median
**0.432 ms**, p99 **0.886 ms**, 112,054 flows/s batched. **Inside the 1 ms
inline budget**, measured, not asserted.

**Explainability (contribution #2)** — top global SHAP features: Destination
Port, Init_Win_bytes_backward, Init_Win_bytes_forward, Flow IAT Min, Flow
Duration. These match published CICIDS2017 analyses, which is a good sign
the model learned traffic structure rather than an artefact.

**Verification performed**

- All 14 model records recomputed from saved prediction arrays with plain scikit-learn: **0 mismatches**.
- Leakage audit: 439 test rows (0.0586 %) share features with a training row but carry a *different* label — inherent CICIDS2017 label noise, not a pipeline defect. Documented in `reports/leakage_audit.json` and §8 of RESULTS.md.
- 29 unit tests pass.

**Bugs found and fixed while running** (all now covered by code or tests)

1. `BaseModel.load` instantiated an abstract class → `TypeError`. Fixed with a concrete `_LoadedModel` wrapper.
2. Binary `decision_function` returns shape `(n,)`, not `(n,1)` → batched scoring crashed on LinearSVC/SVC. Fixed.
3. Log-scale bar chart with a zero-count category made matplotlib allocate an unbounded canvas → `MemoryError`. Fixed with an explicit axis floor.
4. shap's `TreeExplainer` cannot read XGBoost ≥ 2.1 multi-class models (per-class vector `base_score`). Fixed by falling back to XGBoost's own TreeSHAP (`pred_contribs=True`) — same algorithm, no dependency on shap's model reader.
5. **Conceptual bug, the important one:** the prevention engine was being given the FAR-budget threshold (which acts on *P(attack)*) as its *confidence* threshold. The two are different quantities, and conflating them collapsed the UNCERTAIN band to zero — silently deleting the project's main contribution while still producing plausible-looking numbers. Now `allow_threshold` acts on P(attack) and `block_threshold` on predicted-class confidence.

**Caveat to state in the report:** this run used the `lite` compute profile
(RF 60 trees, XGBoost 100 rounds depth 6, MLP 12 epochs) and per-model
training caps, because the execution environment had 2 cores and a per-command
time limit. **Evaluation was on the full test set for every model**, and
`Train n` is printed in the results table. Rerun with the default profile on
your own machine for the final dissertation numbers — expect the same
ordering with somewhat higher scores.

---

## Open issues

### 🔴 I-1 — Existing notebook has a cell-ordering bug
`notebooks/IPS_Project_Main.ipynb`, cell 6 ("Step 6 - Fixed Cleaning") references `X` and `y`, but those are not defined until cell 8 ("Step 8 - Separate Features and Target"). Run top-to-bottom on a fresh kernel it raises `NameError: name 'X' is not defined`. The notebook only ever worked because cells were executed out of order in a live session — meaning its results are **not reproducible**, which is fatal for a dissertation artefact.
**Fix:** reorder to load → clean → encode → split X/y → scale. Always validate with *Kernel → Restart & Run All* before recording any result.

### 🔴 I-2 — Cleaning drops rows without checking which classes are lost
Cell 6 calls `X.dropna()` on the whole frame. With 11 Heartbleed and 21 SQL-Injection samples in the full dataset, an unexamined `dropna()` can delete a meaningful fraction of a minority class. Always print the per-class delta before and after any row-dropping operation.

### 🟡 I-3 — Hardcoded absolute path
Cell 1 hardcodes `D:/SVNIT/.../data/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv`. Breaks on any other machine — and now, since the CSVs moved to `data/raw/`, on this one too. Use a path relative to the project root from `src/utils/config.py`.

### 🟡 I-4 — Analysis is single-file, so results are not comparable
Working only on the DDoS file gives a near-balanced binary problem (BENIGN vs DDoS). The real task is 15 classes at 206,645:1 imbalance. Nothing measured on one file can be reported against published CICIDS2017 results.

### 🟡 I-5 — Duplicate cell
Cells 4 and 5 are identical ("Step 5 - Check Missing Values"). Delete one.

### 🟡 I-6 — Label column referenced as `' Label'` with a leading space
Correct for the raw file, but fragile. Strip all column names once at load time and reference `'Label'` everywhere after.

### 🟢 I-7 — Datasets moved
The 8 CICIDS2017 CSVs moved from `data/` to `data/raw/` to match the charter's layout. Update any notebook paths.

### 🟢 I-8 — Stray directories
`models/` and `outputs/` (empty, from early exploration) coexist with the charter's `models_saved/` and `reports/`. Delete the empty pair once you are sure nothing depends on them.
