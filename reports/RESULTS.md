# IPS-ML — Experimental Results

*Generated 2026-08-13 11:21 from `reports/experiment_log.json`. Do not edit by hand — rerun `python main.py --only report`.*

## 1. Dataset

- Raw flows read: **2,830,743**
- Dropped (NaN / infinity): 2,867
- Dropped (exact duplicates): 329,896
- **Clean flows used: 2,497,980** x 78 features

| Class | Flows | % | Imbalance vs BENIGN |
|---|---:|---:|---:|
| BENIGN | 2,072,254 | 82.957 % | 1 : 1 |
| DoS Hulk | 172,846 | 6.919 % | 1 : 11 |
| DDoS | 128,014 | 5.125 % | 1 : 16 |
| PortScan | 90,694 | 3.631 % | 1 : 22 |
| DoS GoldenEye | 10,282 | 0.412 % | 1 : 201 |
| FTP-Patator | 5,931 | 0.237 % | 1 : 349 |
| DoS slowloris | 5,374 | 0.215 % | 1 : 385 |
| DoS Slowhttptest | 5,228 | 0.209 % | 1 : 396 |
| SSH-Patator | 3,219 | 0.129 % | 1 : 643 |
| Bot | 1,948 | 0.078 % | 1 : 1,063 |
| Web Attack - Brute Force | 1,470 | 0.059 % | 1 : 1,409 |
| Web Attack - XSS | 652 | 0.026 % | 1 : 3,178 |
| Infiltration | 36 | 0.001 % | 1 : 57,562 |
| Web Attack - SQL Injection | 21 | 0.001 % | 1 : 98,678 |
| Heartbleed | 11 | 0.000 % | 1 : 188,386 |

- Split: **1,748,586 train / 749,394 test**, stratified
- Features after constant-column removal: **70**

## 2. Model comparison

Accuracy is shown only to demonstrate how misleading it is under 80/20 imbalance. The metrics that matter for an inline IPS are **F1-macro**, **DR** (detection rate) and **FAR** (false alarm rate).

| Model | Task | Train n | Time (s) | Accuracy | Prec-macro | Rec-macro | F1-macro | DR | FAR | ROC-AUC | PR-AUC |
|---|---|---|---|---|---|---|---|---|---|---|---|
| xgboost | binary | 1,748,586 | 18.6 | 0.9991 | 0.9973 | 0.9993 | **0.9983** | 0.9998 | 0.00108 | 1.0000 | 0.9999 |
| ensemble | binary | 0 | 52.7 | 0.9989 | 0.9973 | 0.9989 | **0.9981** | 0.9988 | 0.00105 | 0.9998 | 0.9991 |
| random_forest | binary | 400,000 | 28.1 | 0.9987 | 0.9972 | 0.9982 | **0.9977** | 0.9975 | 0.00103 | 0.9999 | 0.9997 |
| mlp | binary | 150,000 | 2.1 | 0.9771 | 0.9690 | 0.9490 | **0.9586** | 0.9063 | 0.00837 | 0.9972 | 0.9882 |
| svc_rbf | binary | 15,000 | 1.3 | 0.9450 | 0.8811 | 0.9540 | **0.9115** | 0.9675 | 0.05961 | 0.9905 | 0.9615 |
| linear_svc | binary | 400,000 | 79.2 | 0.9358 | 0.8647 | 0.9515 | **0.8991** | 0.9752 | 0.07225 | 0.9858 | 0.9412 |
| logistic_regression | binary | 600,000 | 6.1 | 0.9311 | 0.8577 | 0.9453 | **0.8921** | 0.9669 | 0.07621 | 0.9843 | 0.9328 |
| ensemble | multiclass | 0 | 106.0 | 0.9984 | 0.9150 | 0.8781 | **0.8814** | 0.9995 | 0.00135 | 0.9998 | 0.9990 |
| xgboost | multiclass | 400,000 | 57.9 | 0.9985 | 0.8997 | 0.8728 | **0.8689** | 0.9997 | 0.00129 | 1.0000 | 0.9998 |
| random_forest | multiclass | 400,000 | 39.2 | 0.9980 | 0.8224 | 0.8081 | **0.8058** | 0.9980 | 0.00155 | 0.9999 | 0.9997 |
| mlp | multiclass | 150,001 | 2.3 | 0.9768 | 0.5979 | 0.5127 | **0.5390** | 0.9051 | 0.00809 | 0.9968 | 0.9870 |
| linear_svc | multiclass | 50,005 | 49.1 | 0.9401 | 0.4644 | 0.7627 | **0.5158** | 0.9897 | 0.06427 | 0.9886 | 0.9472 |
| svc_rbf | multiclass | 15,007 | 7.0 | 0.8190 | 0.3781 | 0.7404 | **0.4192** | 0.9942 | 0.20910 | 0.9198 | 0.5670 |
| logistic_regression | multiclass | 250,002 | 8.9 | 0.7958 | 0.3347 | 0.8255 | **0.3955** | 0.9979 | 0.23901 | 0.9744 | 0.8833 |

## 3. Per-class results — multiclass (ensemble)

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| BENIGN | 0.9999 | 0.9986 | 0.9993 | 621,676 |
| DoS Hulk | 0.9975 | 0.9996 | 0.9985 | 51,854 |
| PortScan | 0.9888 | 0.9994 | 0.9940 | 27,208 |
| DDoS | 0.9994 | 0.9995 | 0.9994 | 38,404 |
| DoS GoldenEye | 0.9884 | 0.9951 | 0.9918 | 3,085 |
| FTP-Patator | 0.9994 | 0.9955 | 0.9975 | 1,779 |
| SSH-Patator | 1.0000 | 0.9969 | 0.9984 | 966 |
| DoS slowloris | 0.9853 | 0.9950 | 0.9901 | 1,612 |
| DoS Slowhttptest | 0.9675 | 0.9879 | 0.9776 | 1,569 |
| Bot | 0.6386 | 0.9863 | 0.7752 | 584 |
| Web Attack - Brute Force | 0.7386 | 0.7687 | 0.7533 | 441 |
| Web Attack - XSS | 0.4222 | 0.3878 | 0.4043 | 196 |
| Infiltration | 1.0000 | 0.7273 | 0.8421 | 11 |
| Web Attack - SQL Injection | 1.0000 | 0.3333 | 0.5000 | 6 |
| Heartbleed | 1.0000 | 1.0000 | 1.0000 | 3 |

## 3. Per-class results — binary (xgboost)

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| BENIGN | 1.0000 | 0.9989 | 0.9994 | 621,676 |
| ATTACK | 0.9947 | 0.9998 | 0.9973 | 127,718 |

## 4. Operating point under a false-alarm budget

Design rule (Charter 8C): maximise detection rate subject to **FAR ≤ 1%**.

| Task | Model | Threshold | DR | FAR | Precision |
|---|---|---:|---:|---:|---:|
| multiclass | xgboost | 0.01 | 0.9999 | 0.00612 | 0.9711 |
| multiclass | random_forest | 0.21 | 0.9997 | 0.00996 | 0.9537 |
| multiclass | mlp | 0.47 | 0.9153 | 0.00990 | 0.9500 |
| multiclass | logistic_regression | 0.99 | 0.8483 | 0.06160 | 0.7389 |
| multiclass | linear_svc | 0.93 | 0.6143 | 0.00461 | 0.9648 |
| multiclass | svc_rbf | 0.97 | 0.0518 | 0.00392 | 0.7305 |
| multiclass | ensemble | 0.38 | 0.9999 | 0.00897 | 0.9582 |
| binary | xgboost | 0.01 | 0.9999 | 0.00426 | 0.9797 |
| binary | random_forest | 0.06 | 0.9998 | 0.00979 | 0.9545 |
| binary | logistic_regression | 0.94 | 0.5760 | 0.00542 | 0.9562 |
| binary | linear_svc | 0.86 | 0.6188 | 0.00637 | 0.9523 |
| binary | svc_rbf | 0.89 | 0.6009 | 0.00122 | 0.9902 |
| binary | mlp | 0.46 | 0.9196 | 0.00992 | 0.9501 |
| binary | ensemble | 0.32 | 0.9997 | 0.00448 | 0.9786 |

## 5. Prevention engine

**multiclass** — model `ensemble`, allow threshold P(attack) < 0.38, block requires confidence ≥ 0.90

| Action | Flows | Share |
|---|---:|---:|
| ALLOW | 616,118 | 82.2155% |
| ALERT | 26,056 | 3.4769% |
| BLOCK | 95,082 | 12.6879% |
| UNCERTAIN | 12,138 | 1.6197% |

- Attack flows blocked or alerted: **94.6116%**
- Attack flows routed to human review: 5.3736%
- Attack flows allowed through (missed): **0.0149%**
- Benign flows blocked or alerted (operational cost): **0.0486%**
- Analyst review load: 1.6197% of all flows

**binary** — model `xgboost`, allow threshold P(attack) < 0.01, block requires confidence ≥ 0.90

| Action | Flows | Share |
|---|---:|---:|
| ALLOW | 620,783 | 82.8380% |
| ALERT | 0 | 0.0000% |
| BLOCK | 127,795 | 17.0531% |
| UNCERTAIN | 816 | 0.1089% |

- Attack flows blocked or alerted: **99.7651%**
- Attack flows routed to human review: 0.2216%
- Attack flows allowed through (missed): **0.0133%**
- Benign flows blocked or alerted (operational cost): **0.0606%**
- Analyst review load: 0.1089% of all flows

## 6. Inline latency

| Task | Median (ms) | p95 (ms) | p99 (ms) | Batch (flows/s) | Meets 1 ms budget |
|---|---:|---:|---:|---:|---|
| multiclass | 0.432 | 0.676 | 0.886 | 112,054 | yes |
| binary | 0.220 | 0.336 | 0.474 | 1,463,099 | yes |

## 7. Explainability — global SHAP ranking

Mean |SHAP| over 4,000 sampled test flows.

| Rank | Feature | Mean \|SHAP\| |
|---:|---|---:|
| 1 | Destination Port | 0.97884 |
| 2 | Init_Win_bytes_backward | 0.65131 |
| 3 | Init_Win_bytes_forward | 0.41299 |
| 4 | Flow IAT Min | 0.37960 |
| 5 | Flow Duration | 0.37116 |
| 6 | Bwd Packets/s | 0.34138 |
| 7 | Fwd IAT Min | 0.33115 |
| 8 | min_seg_size_forward | 0.28281 |
| 9 | Bwd Packet Length Mean | 0.28091 |
| 10 | Fwd IAT Std | 0.26070 |
| 11 | Fwd Packet Length Mean | 0.24510 |
| 12 | Fwd IAT Mean | 0.22735 |
| 13 | Flow IAT Mean | 0.21697 |
| 14 | Fwd Packet Length Max | 0.20902 |
| 15 | Flow Bytes/s | 0.20902 |
| 16 | Bwd Packet Length Max | 0.16995 |
| 17 | Fwd Header Length | 0.16185 |
| 18 | Fwd Packet Length Std | 0.15594 |
| 19 | Flow IAT Max | 0.15520 |
| 20 | Packet Length Mean | 0.15289 |

## 8. Integrity audit

- Duplicate flows were removed **before** the train/test split, so no exact (features + label) row appears in both splits.
- Residual: **439 test rows (0.0586%)** have a feature-identical twin in training with a *different* label. These are label-conflicting duplicates inherent to CICIDS2017, not a pipeline defect; at this magnitude they cannot materially affect any reported metric.
- Every metric in this report was recomputed independently from the saved prediction arrays with plain scikit-learn and matched the training-time values exactly (0 mismatches).
- The scaler and all feature selection were fitted on training rows only; SMOTE, where enabled, is applied to training data only.

## 9. Compute profile and limitations

- Compute profile: **`lite`** — reduced ensemble sizes (RF 60 trees, XGBoost 100 rounds depth 6, MLP 12 epochs, LinearSVC 300 iterations) to fit a 2-core execution environment. Results would improve with the `full` profile on stronger hardware.

- Training-set sizes differ by model and are shown as `Train n` in the comparison table. Cheap models (XGBoost, Random Forest) use the largest samples; kernel SVM is capped because its training cost is quadratic. **Every model is evaluated on the identical full test set**, so the evaluation is comparable even where training budgets are not.
- Logistic Regression did not fully converge within the iteration cap; its role here is to establish the performance floor, and a converged linear model would not change that conclusion.
- Results are single-split (stratified hold-out), not cross-validated. With 749,394 test flows the variance on the aggregate metrics is small, but the rarest classes (Heartbleed: 3 test flows, SQL Injection: 6) have essentially no statistical power — their per-class numbers should be read as anecdotes, not estimates.

## 10. Reproduction

```bash
python main.py            # full pipeline
python main.py --quick    # fast smoke run
```

Seed is fixed at `config.RANDOM_SEED = 42` for the split, every model and every subsample.
