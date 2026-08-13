# Deviations from the Master Project Charter v2.0.0

**IPS-ML / ShieldNet** · Md Humayun · M.Tech CSE (Information Security & Privacy), SVNIT Surat

A research project is judged partly on whether its author knows where the
implementation departed from the plan and why. This document records every
deviation from `IPS_ML_Master_Project_Charter.md`, the reason, and the effect on
the results. Nothing here is hidden in a footnote of the report.

Legend — **Impact**: 🟢 none/positive · 🟡 minor, disclosed · 🔴 material,
limits a claim.

---

## D-1 · Primary dataset is CICIDS2017, not NSL-KDD 🟡

**Charter:** Module 3A — "NSL-KDD Dataset (Primary — Start Here)"; Phase 9 adds
CICIDS2017.

**Actual:** All experiments ran on CICIDS2017. NSL-KDD has not been downloaded.

**Reason:** CICIDS2017 was already present in `data/raw/` (8 CSVs, 2,830,743
flows, verified against the published row count) when implementation began.
Starting on data in hand rather than blocking on a download was the pragmatic
choice, and CICIDS2017 is the more modern benchmark — NSL-KDD lacks the web
attacks, botnet and infiltration classes this project reports on.

**Effect:** Every result in `reports/RESULTS.md` is CICIDS2017-only. The
research-gap statement claims cross-dataset generalisation as a contribution;
**that claim is not yet supported by evidence** and must be written as future
work until Phase 9 runs. `data/README.md` has the download instructions and the
loader is dataset-agnostic, so this is an execution gap, not a design gap.

---

## D-2 · SMOTE capped at 20,000 per class instead of full balancing 🟢

**Charter:** Module 4G — apply SMOTE / ADASYN to correct imbalance.

**Actual:** `src/data/feature_engineer.py` raises each minority class to at most
20,000 samples and never touches the majority class. In the reported runs,
class weighting (`class_weight='balanced'`, `balanced_subsample`, and per-sample
weights for XGBoost) carried the imbalance correction; SMOTE is implemented,
unit-tested and available behind `--smote` but was not enabled for the headline
results.

**Reason:** Full balancing would raise Heartbleed from 8 real training flows to
1,450,578 synthetic ones — 99.9994 % of that class would be invented, and the
model would learn the interpolation geometry of eight points rather than the
attack. Chawla et al. (2002) never proposed oversampling at that ratio.

**Effect:** 🟢 Positive. The rare-class results in `Research.md` §5 (Heartbleed
F1 1.00, SQL Injection 0.50, XSS 0.404 — all above the published Random Forest
baseline on the same data) were obtained *without* synthetic data, which makes
them harder to dismiss as artefacts of oversampling.

**Defensible in viva:** yes, and it is a stronger answer than "we ran SMOTE".

---

## D-3 · Custom SMOTE implementation instead of `imblearn.SMOTE` 🟢

**Charter:** Module 4G implies the `imbalanced-learn` implementation.

**Actual:** `smote_class()` / `smote_balance()` implement SMOTE directly.

**Reason:** imblearn materialises the full feature matrix and runs a
nearest-neighbour search across all classes. SMOTE's algorithm only ever
interpolates *within* one minority class, so restricting the neighbour search to
that class is mathematically identical and orders of magnitude cheaper on 1.75 M
training rows.

**Effect:** 🟢 None on correctness. `tests/unit/test_smote.py` verifies the
implementation against `imblearn.SMOTE` distributionally (matching per-feature
mean and standard deviation) and checks the convex-combination property that
defines SMOTE.

---

## D-4 · Training-set size differs by model 🟡

**Charter:** Module 5 implies all models train on the same data; Module 5E
permits a subsample for SVM specifically.

**Actual:**

| Model | Training flows | Reason |
|---|---:|---|
| XGBoost (binary) | 1,748,586 | full training set |
| XGBoost (15-class) | 400,000 | 15× cost of binary; time-capped environment |
| Random Forest | 400,000 | time-capped environment |
| Logistic Regression | 600,000 / 250,002 | lbfgs cost |
| LinearSVC | 400,000 / 50,005 | O(n·d·iterations), 15-class is OvR over 15 problems |
| SVC-RBF | 15,000 | O(n²)–O(n³); charter explicitly permits (Module 5E) |
| MLP | 150,000 | epoch cost |

**Reason:** The execution environment had 2 CPU cores and a per-command time
limit. Rather than shrink the *evaluation*, the *training budget* was reduced.

**Effect:** 🟡 Disclosed everywhere. **All models are evaluated on the identical
full 749,394-flow test set**, so the evaluation is comparable. `Train n` is a
column in `reports/model_comparison.csv` and in the report's results table, so a
reader can see exactly what produced each number. The ordering of models
(XGBoost > RF > MLP > SVM > LR) is consistent with the published literature, so
the reduced budgets did not distort the qualitative conclusion.

**Action for final submission:** rerun `python main.py` with the default `full`
profile on a machine with more cores. Expect the same ordering with somewhat
higher absolute scores.

---

## D-5 · Reduced model capacity — the `lite` compute profile 🟡

**Charter:** Module 10A specifies `n_estimators` up to 500, `max_depth` to 9,
and RandomizedSearchCV hyper-parameter tuning.

**Actual:** `IPSML_PROFILE=lite` was used: Random Forest 60 trees (charter: 100),
XGBoost 100 rounds at depth 6 (charter: 300 at depth 8), MLP 12 epochs with
64→32 hidden units (charter: 30 epochs, 128→64), LinearSVC 300 iterations.

**Reason:** Same 2-core, time-limited environment.

**Effect:** 🟡 Absolute scores are conservative — these are lower bounds, not
tuned optima. The profile is a single environment variable; `config.py` retains
the charter values as the default `full` profile, and `RESULTS.md` §9 states
which profile produced the numbers.

---

## D-6 · Hyper-parameter tuning (Phase 6) not executed 🔴

**Charter:** Module 10A / Phase 6 — RandomizedSearchCV with StratifiedKFold(5)
and `scoring='f1_macro'`.

**Actual:** All models use the fixed hyper-parameters in `config.py`. No search
was run.

**Reason:** A 5-fold randomised search over the XGBoost grid in the charter is
on the order of hundreds of model fits. Not feasible in the available compute.

**Effect:** 🔴 The reported macro-F1 of 0.8814 is an **untuned** result. This is
the single clearest opportunity for improvement, and it should be described in
the report as "reported without hyper-parameter optimisation" rather than as a
final figure. It also means the comparison in `Research.md` §3 is conservative:
we exceed the published macro-F1 of 0.83 with default parameters.

**Status:** next planned work item.

---

## D-7 · Kernel SVM scored in chunks 🟢

**Charter:** silent on scoring mechanics.

**Actual:** `score_chunked.py` scores SVC-RBF on the test set in three cached
250,000-row slices and merges them.

**Reason:** A 15-class RBF SVM is one-vs-one, i.e. 105 binary classifiers each
evaluating the kernel against thousands of support vectors; scoring 749,394
flows exceeded a single execution window.

**Effect:** 🟢 None. The alternative — evaluating SVC-RBF on a smaller test set —
would have made its row of the results table incomparable with every other row.
Chunking preserves the identical test set for all models.

---

## D-8 · Deep learning limited to scikit-learn MLP 🟢

**Charter:** Module 5F offers `MLPClassifier` **or** Keras/TensorFlow, marked
"Optional Advanced".

**Actual:** `sklearn.neural_network.MLPClassifier` only. TensorFlow is commented
out in `requirements.txt`.

**Reason:** The charter marks it optional, TensorFlow is a ~500 MB dependency,
and the purpose of the model here is a *control experiment*, not a competitive
entry.

**Effect:** 🟢 The control worked and produced a usable result: MLP macro-F1
**0.5390** vs XGBoost **0.8689** on identical data. That is the empirical answer
to the charter's own viva question "why not just use deep learning for
everything" (Module 13D). A deeper network would likely close some of the gap,
which should be acknowledged — but the burden of proof is now on deep learning,
not on us.

---

## D-9 · Prevention actions are simulated, never executed 🟢

**Charter:** Module 6D — "Firewall rule injection (iptables concept)".

**Actual:** `ActionEngine.firewall_rule()` returns the rule string and never
executes it. Nothing in the codebase shells out to `iptables` or touches a
network interface.

**Reason:** Deliberate safety decision. Automatically executing firewall changes
from a model's output is exactly how a false positive becomes an outage, and it
is out of scope for an academic project on public benchmark data. The charter
itself says "iptables *concept*".

**Effect:** 🟢 None on results. The decision path, severity levels, action policy
and audit log are all fully implemented and measured — only the final syscall is
withheld, and `tests/unit/test_loader_and_engine.py` asserts that it stays
withheld.

---

## D-10 · Threshold semantics corrected during implementation 🟢

**Charter:** Module 6C — "Confidence thresholding (not just argmax)".

**Actual:** The engine uses **two** thresholds, not one:

- `allow_threshold` acts on **P(attack)** — the detection operating point chosen
  against the false-alarm budget;
- `block_threshold` acts on the **confidence of the predicted class** — whether
  the system is sure enough to enforce automatically.

**Reason:** A bug found during evaluation. The FAR-budget threshold (0.38 for
the ensemble) was initially passed in as the *confidence* threshold. Because
almost every prediction has top-class confidence above 0.38, the UNCERTAIN band
collapsed to zero — silently deleting the project's main contribution while
still producing plausible-looking numbers. The two quantities answer different
questions: *is this an attack?* and *do we know which attack?*

**Effect:** 🟢 Positive, and worth telling in the viva. After the fix, the
15-class engine routes 1.62 % of traffic to human review, misses 0.0149 % of
attacks and disrupts 0.0486 % of benign traffic. Before the fix, those numbers
were 0 %, 0.0462 % and 0.1337 % — i.e. the "simpler" configuration was worse on
both error types.

---

## D-11 · Additional data-integrity work not in the charter 🟢

**Charter:** Module 4C lists standard cleaning steps.

**Actual, beyond the charter:**

1. **Global duplicate removal before the split.** 329,896 exact duplicate flows
   (11.7 % of the corpus) removed using 64-bit row hashes across all eight
   files. Deduplicating *after* a split leaks identical rows into both sides.
2. **Label normalisation.** The three web-attack labels in the published CSVs
   contain bytes `EF BF BD` (UTF-8 for U+FFFD) — the dataset authors' export lost
   the original en-dash. No encoding choice recovers it, so matching is done on
   alphanumeric characters only. Without this, one class silently becomes two.
3. **Null-label rows dropped and counted** (1 row, Thursday-Infiltration).
4. **Leakage audit.** 439 test rows (0.0586 %) share features with a training row
   but carry a different label — inherent CICIDS2017 label noise. Quantified in
   `reports/leakage_audit.json`.
5. **Independent metric verification.** All 14 model/task records recomputed from
   stored prediction arrays with plain scikit-learn: 0 mismatches.

**Effect:** 🟢 Strengthens every downstream claim.

---

## D-12 · Cross-validation not performed 🔴

**Charter:** Module 4H — StratifiedKFold(k=5).

**Actual:** A single stratified 70/30 hold-out split (seed 42).

**Reason:** 5-fold CV means five full training runs per model per task — 70 fits
in total. Not feasible in the available compute.

**Effect:** 🔴 No confidence intervals are reported. With 749,394 test flows the
variance on aggregate metrics is small, but the rare classes (Heartbleed: 3 test
flows; SQL Injection: 6; Infiltration: 11) have essentially no statistical power
and a single flow shifts their F1 by 0.1–0.3. **Rare-class numbers must be
described as anecdotal in the report.** Repeated stratified splits with seed
variation are the cheapest remedy and are recommended as immediate future work.

---

## D-13 · Notebook workflow replaced by a package 🟢

**Charter:** Directory structure lists six exploratory notebooks
(`01_data_exploration.ipynb` … `06_explainability.ipynb`).

**Actual:** All logic lives in `src/` with `main.py` as a single entry point.
The pre-existing `notebooks/IPS_Project_Main.ipynb` is retained as exploration
history only and is **not** part of the pipeline.

**Reason:** That notebook could not be run top-to-bottom on a fresh kernel —
cell 6 referenced `X` and `y` before cell 8 defined them, so it only ever worked
through out-of-order execution. A result that cannot be reproduced by
"Restart & Run All" cannot go in a dissertation.

**Effect:** 🟢 Every number in the report is reproducible with one command and
a fixed seed. Notebooks can still be written for the viva demo, but they will
call into `src/` rather than reimplement it.

---

## Summary

| # | Deviation | Impact |
|---|---|---|
| D-1 | CICIDS2017 only; NSL-KDD not run | 🟡 limits the cross-dataset claim |
| D-2 | SMOTE capped, class weights used instead | 🟢 |
| D-3 | Custom SMOTE implementation | 🟢 verified by test |
| D-4 | Per-model training budgets | 🟡 disclosed in every table |
| D-5 | `lite` compute profile | 🟡 scores are lower bounds |
| D-6 | **No hyper-parameter tuning** | 🔴 results are untuned |
| D-7 | Chunked SVM scoring | 🟢 |
| D-8 | MLP instead of TensorFlow | 🟢 control experiment succeeded |
| D-9 | Firewall actions simulated | 🟢 deliberate safety choice |
| D-10 | Two-threshold semantics | 🟢 bug found and fixed |
| D-11 | Extra integrity work | 🟢 beyond charter |
| D-12 | **No cross-validation** | 🔴 no confidence intervals |
| D-13 | Package instead of notebooks | 🟢 reproducible |

**Two red items — D-6 (no tuning) and D-12 (no cross-validation) — are the
honest limitations of this submission.** Both are compute-bound, not
design-bound, and both are one command away once the pipeline runs on adequate
hardware. Stating them plainly is stronger than letting an examiner find them.
