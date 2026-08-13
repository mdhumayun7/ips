# Research Analysis and Comparison with Published Work

**IPS-ML / ShieldNet** · Md Humayun · M.Tech CSE (Information Security & Privacy), SVNIT Surat

This document positions the IPS-ML results against the published literature on
CICIDS2017. Every internal number is taken from `reports/experiment_log.json`,
produced by the code in this repository. Every external number is attributed to
a specific paper and is quoted, not paraphrased into a different figure.

---

## 1. Our results, stated once

Trained on the cleaned CICIDS2017 corpus (2,497,980 flows × 70 features);
**every model evaluated on the identical held-out test set of 749,394 flows.**

| Task | Best model | Accuracy | Macro-F1 | Detection Rate | False Alarm Rate |
|---|---|---|---|---|---|
| 15-class | Soft-voting ensemble (RF + XGBoost + LR) | 0.9984 | **0.8814** | 0.9995 | 0.00135 |
| 15-class | XGBoost | 0.9985 | 0.8689 | 0.9997 | 0.00129 |
| Binary | XGBoost | 0.9991 | **0.9983** | 0.9998 | 0.00108 |

Inference latency (XGBoost, 15-class): median **0.432 ms**, p99 **0.886 ms** per
flow; 112,054 flows/s batched.

---

## 2. Comparison with the dataset's own benchmark

**Sharafaldin, Lashkari & Ghorbani (ICISSP 2018)** — the paper that introduced
CICIDS2017 — evaluated seven classifiers and reported *aggregated* precision,
recall and F1 over the whole test set. Their best results were **F1 = 0.98 for
ID3** and **F1 = 0.97 for Random Forest**, with Random Forest executing in about
one third of ID3's time.

| Source | Model | Metric reported | Value |
|---|---|---|---|
| Sharafaldin et al. 2018 | ID3 | aggregated F1 | 0.98 |
| Sharafaldin et al. 2018 | Random Forest | aggregated F1 | 0.97 |
| **This work** | Ensemble (15-class) | **weighted F1** | **0.9985** |
| **This work** | Ensemble (15-class) | **macro F1** | **0.8814** |

**The comparison must be read carefully, and this is itself a finding.** Our
weighted F1 of 0.9985 appears to beat the dataset authors' 0.97–0.98. It does
not mean our model is better in any way that matters. Weighted F1 is dominated
by BENIGN, which is 82.96 % of the corpus; a model can score 0.99 weighted F1
while failing completely on every rare attack. The honest comparison is our
**macro F1 of 0.8814**, which weights Heartbleed exactly as heavily as DoS Hulk
— and Engelen et al. (below) show precisely why the aggregated numbers in the
original benchmark cannot be used to judge a NIDS.

Engelen et al. state the criticism directly: *"the lack of per-class performance
measurements, such as a confusion matrix or per-class F1-score, does not allow
to fully assess utility of CICIDS2017 … Providing only aggregated precision,
recall and F1-score for a given highly imbalanced dataset obscures effectiveness
of the ML algorithms for different attack classes."*

This project reports per-class metrics, full confusion matrices, macro-F1 and
false alarm rate for every model precisely to avoid that failure.

---

## 3. Comparison with a recent multi-algorithm benchmark

**"Comparative Performance Evaluation of Machine Learning Algorithms for Cyber
Intrusion Detection" (Preprints.org, December 2024)** evaluated ten algorithms —
ANN, k-NN, Naive Bayes, Random Forest, Decision Tree, Logistic Regression, SVM,
Gradient Boosting, AdaBoost and XGBoost — on CICIDS2017. For XGBoost it reports
**accuracy 99.84 %** and **macro-average F1 = 0.83**.

This is the closest published comparison to our own configuration, because it
reports the macro average rather than only the weighted one.

| Source | Model | Accuracy | Macro-F1 |
|---|---|---|---|
| Preprints 2024 | XGBoost | 0.9984 | 0.83 |
| **This work** | XGBoost | **0.9985** | **0.8689** |
| **This work** | Soft-voting ensemble | 0.9984 | **0.8814** |

Our XGBoost reaches essentially the same accuracy (0.9985 vs 0.9984) with a
**+0.039 higher macro-F1**, and the ensemble adds a further +0.013. The accuracy
agreement is a useful sanity check that our pipeline is not producing anomalous
results; the macro-F1 gap is where the contribution lies, and it comes from
class-weighted training plus ensembling rather than from any change to the
feature set.

**Caveat we state openly:** published studies differ in preprocessing (duplicate
removal, which files are used, whether Destination Port is retained, how the
split is made), so a difference of a few points in macro-F1 is not by itself
proof of a better method. This is why Section 5 compares *per-class* results,
which are far harder to inflate by preprocessing choices.

---

## 4. The dataset-quality literature — and why it matters for our numbers

**Engelen, Rimmer & Joosen, "Troubleshooting an Intrusion Detection Dataset: the
CICIDS2017 Case Study" (WTMC 2021)** is the most important critical paper on
this dataset. Its findings, and how each one affects this project:

| Finding (Engelen et al. 2021) | Impact on IPS-ML |
|---|---|
| CICFlowMeter terminates a TCP flow on the **first** FIN, violating RFC 793. The leftover packets form "TCP appendices" — **25.9 % of the entire dataset** — carrying no attack semantics but inheriting the attack label. | Present in our data too, since we use the published CSVs. A share of our per-class performance on TCP-based attacks is therefore attributable to appendix artefacts rather than attack behaviour. Stated as a limitation; not correctable without regenerating flows from the PCAPs. |
| Labelling is purely IP + time-window based, so failed/empty connections are labelled as attacks. Web Brute Force and XSS *"largely consist of flows that have no data transfer in the forward direction, which means that the attacker never actually executes an attack within those flows."* | **Directly explains our weakest classes** — see Section 5. |
| Bot traffic: *"when the infected victims attempt to connect to the Botnet master, they are rejected in 2 out of 3 cases"*; the classifier learns to recognise failed TCP connections rather than botnet traffic. | Explains our Bot precision of 0.6386 despite recall 0.9863 — 326 BENIGN flows are pulled into the Bot class. |
| The DoS Hulk tool used is deprecated and sets `Connection: Close`, making the attack ineffective as implemented. | Our DoS Hulk F1 of 0.9985 should be read as "this traffic pattern is trivially separable", not "we detect DoS Hulk well in general". |
| Shortcut learning: Flow ID, source/destination IP and Timestamp must be excluded from features. | Handled by design — `src/data/loader.py` drops identifier columns explicitly (`IDENTIFIER_COLS`), and the published MachineLearningCSV distribution we use does not contain them. |

After correcting the dataset, Engelen et al. report Random Forest per-class
results on their *Final* (regenerated, relabelled) version. Those numbers are
**not comparable to ours**, because they are measured on different data — a
point many papers get wrong. We compare against their **Original** column, which
is the same published CSV distribution this project uses.

---

## 5. Per-class comparison — the honest benchmark

Engelen et al. (Table II, **Original** dataset, Random Forest, 75/25 split)
against our soft-voting ensemble (70/30 split, full test set). Both are measured
on the original published CICIDS2017 CSVs.

| Class | Engelen RF (Original) P / R / F1 | **IPS-ML ensemble** P / R / F1 | Δ F1 |
|---|---|---|---|
| BENIGN | 0.99 / 0.99 / 0.99 | 0.9999 / 0.9986 / **0.9993** | +0.009 |
| FTP-Patator | 0.99 / 0.99 / 0.99 | 0.9994 / 0.9955 / **0.9975** | +0.008 |
| SSH-Patator | 0.99 / 0.98 / 0.99 | 1.0000 / 0.9969 / **0.9984** | +0.008 |
| DoS GoldenEye | 0.99 / 0.99 / 0.99 | 0.9884 / 0.9951 / **0.9918** | +0.002 |
| DoS Hulk | 0.99 / 0.99 / 0.99 | 0.9975 / 0.9996 / **0.9985** | +0.009 |
| DoS Slowhttptest | 0.98 / 0.99 / 0.98 | 0.9675 / 0.9879 / **0.9776** | −0.002 |
| DoS slowloris | 0.99 / 0.99 / 0.99 | 0.9853 / 0.9950 / **0.9901** | ≈ 0 |
| **Heartbleed** | 1.00 / 0.67 / 0.77 | 1.00 / 1.00 / **1.0000** | **+0.23** |
| **Web Brute Force** | 0.70 / 0.85 / 0.77 | 0.7386 / 0.7687 / **0.7533** | −0.017 |
| **Web Attack XSS** | 0.52 / 0.11 / 0.18 | 0.4222 / 0.3878 / **0.4043** | **+0.224** |
| **Web Attack SQL** | 0.33 / 0.07 / 0.11 | 1.00 / 0.3333 / **0.5000** | **+0.39** |
| **Infiltration** | 0.96 / 0.70 / 0.81 | 1.00 / 0.7273 / **0.8421** | +0.032 |
| **Bot** | 0.92 / 0.45 / 0.60 | 0.6386 / 0.9863 / **0.7752** | **+0.175** |
| PortScan | 0.99 / 0.99 / 0.99 | 0.9888 / 0.9994 / **0.9940** | +0.004 |
| DDoS | 0.99 / 0.99 / 0.99 | 0.9994 / 0.9995 / **0.9994** | +0.009 |

### What this table actually shows

1. **On the easy majority classes the two systems are indistinguishable** (all
   ≈ 0.99). This is expected and is not a contribution — those classes are
   saturated in the literature.

2. **The gains are concentrated in the rare, hard classes**: Heartbleed
   (+0.23), Web SQL Injection (+0.39), XSS (+0.224), Bot (+0.175). This is the
   direct, measurable effect of the class-imbalance strategy — balanced class
   weights in every model plus soft-voting — rather than of any new architecture.

3. **The Bot result shows the precision/recall trade the design makes
   deliberately.** Engelen's RF has precision 0.92, recall 0.45: it misses more
   than half of all botnet flows. Ours has precision 0.6386, recall 0.9863: it
   catches 98.6 % and pays with false positives. **For an IPS this is the correct
   direction** — a missed C&C beacon is a live compromise, a false positive is
   a reviewable alert — and it is exactly why our prevention engine routes
   low-confidence decisions to human review instead of blocking them.

4. **Caveats on the tiny classes.** Heartbleed has 3 test flows, SQL Injection
   6, Infiltration 11. A single flow moves those F1 scores by 0.1–0.3. These
   rows are reported for completeness and must be described as anecdotal in any
   write-up. Both papers being compared face the same limit — Engelen et al.
   explicitly mark these classes with *"Test sets of these classes are extremely
   small."*

5. **Our two worst classes are the two that Engelen et al. proved are broken in
   the source data.** Web Brute Force ↔ XSS confusion dominates our error budget:
   of 441 true Brute Force flows, 98 are predicted XSS; of 196 true XSS flows,
   115 are predicted Brute Force. Engelen et al. found that both classes consist
   largely of flows with no forward payload — i.e. **the two classes are
   genuinely indistinguishable at flow level in the published data**. Our
   confusion matrix independently reproduces their finding from a completely
   different direction. No model operating on these CSVs can fix this; only
   regenerating the flows can.

---

## 6. Where this work differs from the literature

The comparison above is about detection accuracy, which is where nearly all
published CICIDS2017 work stops. The distinguishing claims of this project are
operational, and the literature is largely silent on them.

| Dimension | Typical published CICIDS2017 study | IPS-ML |
|---|---|---|
| Decision output | `argmax` class label | Three-way **ALLOW / UNCERTAIN / BLOCK** with a confidence band |
| Threshold selection | implicit (0.5 or argmax) | Chosen by **sweeping the threshold against a stated FAR budget** (≤ 1 %); the operating point is a reported design decision, not a default |
| False alarm rate | rarely reported | **Primary metric**, reported for every model: best 0.00135 |
| Explainability | post-hoc SHAP figure, if any | SHAP attributions attached to **every enforcement decision** and written to an append-only audit log (`reports/decision_log.jsonl`) |
| Latency | rarely measured | Measured per flow: median **0.432 ms**, p99 **0.886 ms**, against a stated 1 ms inline budget |
| Operational cost | not modelled | Quantified: **0.0149 %** of attacks missed, **0.0486 %** of benign traffic disrupted, **1.62 %** of traffic sent to analyst review |
| Dataset integrity | assumed | Audited and reported: 329,896 duplicates removed pre-split, 439 residual label-conflicting rows quantified |

The last row deserves emphasis. Sommer & Paxson (IEEE S&P 2010) argued that ML
underperforms in operational intrusion detection largely because the cost of
errors and the difficulty of evaluation are not modelled. The three-way action
policy, the FAR budget and the review-load measurement in this project are a
direct, if partial, response to that critique.

---

## 7. Results in context — what we can and cannot claim

**Can claim, with evidence in this repository:**

- A soft-voting ensemble reaches **macro-F1 0.8814** on 15-class CICIDS2017 with
  a false alarm rate of **0.135 %**, evaluated on 749,394 held-out flows.
- This exceeds the macro-F1 of 0.83 reported for XGBoost by the 2024 comparative
  benchmark at comparable accuracy, and substantially improves per-class F1 on
  the rare classes relative to the Random Forest baseline reported by Engelen et
  al. on the same published dataset.
- The system meets a **sub-millisecond** inline inference budget on commodity
  hardware.
- A confidence-aware action policy reduces missed attacks to **0.0149 %** and
  benign disruption to **0.0486 %** at a review cost of **1.62 %** of traffic.
- Every metric was **independently recomputed** from stored predictions with
  scikit-learn: 0 mismatches across 14 model/task records.

**Cannot claim, and must not be written as if we could:**

- That this generalises to real enterprise traffic. CICIDS2017 is a simulated
  testbed, and Engelen et al. document substantial artefacts in it.
- That the rare-class results are statistically meaningful. Heartbleed = 3 test
  flows.
- That the system is robust to an adversary who knows the model. No adversarial
  evaluation was performed.
- Cross-dataset generalisation. NSL-KDD validation is designed and scripted but
  **not yet executed** — the dataset has not been downloaded. Until it is run,
  the generalisation claim in the project's research-gap statement remains a
  stated objective, not a result.

---

## 8. Reference list

1. I. Sharafaldin, A. H. Lashkari, A. A. Ghorbani, "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization," *ICISSP*, 2018, pp. 108–116.
2. G. Engelen, V. Rimmer, W. Joosen, "Troubleshooting an Intrusion Detection Dataset: the CICIDS2017 Case Study," *IEEE Security & Privacy Workshops (WTMC)*, 2021.
3. "Comparative Performance Evaluation of Machine Learning Algorithms for Cyber Intrusion Detection," Preprints.org, December 2024, doi:10.20944/preprints202412.0497.v1.
4. T. Chen, C. Guestrin, "XGBoost: A Scalable Tree Boosting System," *KDD*, 2016, pp. 785–794.
5. N. V. Chawla, K. W. Bowyer, L. O. Hall, W. P. Kegelmeyer, "SMOTE: Synthetic Minority Over-sampling Technique," *JAIR*, vol. 16, 2002, pp. 321–357.
6. S. M. Lundberg, S.-I. Lee, "A Unified Approach to Interpreting Model Predictions," *NeurIPS*, 2017.
7. R. Sommer, V. Paxson, "Outside the Closed World: On Using Machine Learning for Network Intrusion Detection," *IEEE Symposium on Security and Privacy*, 2010.
8. M. Tavallaee, E. Bagheri, W. Lu, A. A. Ghorbani, "A Detailed Analysis of the KDD CUP 99 Data Set," *IEEE CISDA*, 2009.
9. H.-J. Liao, C.-H. R. Lin, Y.-C. Lin, K.-Y. Tung, "Intrusion Detection System: A Comprehensive Review," *Journal of Network and Computer Applications*, vol. 36, no. 1, 2013, pp. 16–24.
10. J. Davis, M. Goadrich, "The Relationship Between Precision-Recall and ROC Curves," *ICML*, 2006.

**Verification note.** References 1–3 were retrieved and their reported figures
read directly during preparation of this document. References 4–10 are standard
methodological citations for techniques used in the implementation; their
figures are not quoted in any comparison table here.
