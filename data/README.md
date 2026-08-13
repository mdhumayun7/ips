# Datasets

Raw datasets are **not committed to git** (see `.gitignore`). This file is the reproduction contract: anyone with it should be able to recreate `data/raw/` exactly.

---

## CICIDS2017 — present in this repo ✔

**Source:** Canadian Institute for Cybersecurity, University of New Brunswick
https://www.unb.ca/cic/datasets/ids-2017.html
Use the **`MachineLearningCSV.zip`** distribution (CICFlowMeter-extracted flow features), *not* the raw PCAPs.

**Citation:** Sharafaldin, I., Lashkari, A.H., Ghorbani, A.A. — *"Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization"*, ICISSP 2018.

### Verified integrity (checked 2026-08-13)

| File | Rows | Cols |
|---|---:|---:|
| Monday-WorkingHours.pcap_ISCX.csv | 529,918 | 79 |
| Tuesday-WorkingHours.pcap_ISCX.csv | 445,909 | 79 |
| Wednesday-workingHours.pcap_ISCX.csv | 692,703 | 79 |
| Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv | 170,366 | 79 |
| Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv | 288,602 | 79 |
| Friday-WorkingHours-Morning.pcap_ISCX.csv | 191,033 | 79 |
| Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv | 286,467 | 79 |
| Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv | 225,745 | 79 |
| **TOTAL** | **2,830,743** | 78 features + 1 label |

✔ Matches the row count published in Sharafaldin et al. (2018). The dataset on disk is complete and unmodified.

### Class distribution (all 8 files combined)

| Label | Count | % of total | Imbalance ratio vs BENIGN |
|---|---:|---:|---:|
| BENIGN | 2,273,097 | 80.300 % | 1 : 1 |
| DoS Hulk | 231,073 | 8.163 % | 10 : 1 |
| PortScan | 158,930 | 5.614 % | 14 : 1 |
| DDoS | 128,027 | 4.523 % | 18 : 1 |
| DoS GoldenEye | 10,293 | 0.364 % | 221 : 1 |
| FTP-Patator | 7,938 | 0.280 % | 286 : 1 |
| SSH-Patator | 5,897 | 0.208 % | 385 : 1 |
| DoS slowloris | 5,796 | 0.205 % | 392 : 1 |
| DoS Slowhttptest | 5,499 | 0.194 % | 413 : 1 |
| Bot | 1,966 | 0.069 % | 1,156 : 1 |
| Web Attack – Brute Force | 1,507 | 0.053 % | 1,508 : 1 |
| Web Attack – XSS | 652 | 0.023 % | 3,486 : 1 |
| Infiltration | 36 | 0.001 % | 63,141 : 1 |
| Web Attack – SQL Injection | 21 | 0.001 % | 108,242 : 1 |
| Heartbleed | 11 | 0.000 % | **206,645 : 1** |

**Total: 15 classes, 2,830,743 flows, 19.7 % attack traffic.**

Reproduce this table with `python -m src.data.loader --audit` (Phase 1).

---

## Known data-quality traps in CICIDS2017

Every one of these has silently broken a published paper. Handle them in `src/data/preprocessor.py`, not ad hoc in a notebook.

1. **Leading spaces in column names.** The label column is `' Label'`, not `'Label'`. Most feature columns are also space-prefixed. **Fix once, centrally:** `df.columns = df.columns.str.strip()`. Never hard-code `' Label'` — it is a bug waiting to happen when you switch files.

2. **Non-UTF-8 bytes in the web-attack labels.** The three web-attack labels contain a CP1252 en-dash (`0x96`) that decodes to `�` under UTF-8: `Web Attack – Brute Force`. Read with `encoding='latin-1'` (or `cp1252`), then normalise the label strings. If you skip this, `Web Attack – XSS` and `Web Attack � XSS` become two distinct classes and your class count silently goes wrong.

3. **Infinity values.** `Flow Bytes/s` and `Flow Packets/s` contain `inf` where flow duration is 0. `df.isnull()` does **not** catch these. Replace `[np.inf, -np.inf]` with `NaN` *before* any missing-value handling.

4. **NaN values.** `Flow Bytes/s` has a small number of genuine NaNs. Do not blanket-drop rows before checking which classes you are dropping — with 11 Heartbleed samples in the entire dataset, losing 3 of them matters.

5. **Duplicate rows.** Substantial numbers of exact duplicates exist. Dropping them before the train/test split is correct; dropping them *after* creates leakage (an identical row in both splits inflates test scores).

6. **All-zero / constant columns.** `Bwd PSH Flags`, `Fwd URG Flags`, and several others are constant across the entire dataset. They contribute nothing and should be removed by a variance threshold.

7. **The eight files are one dataset, not eight.** Monday is benign-only. Analysing a single file (e.g. only the DDoS file) gives a nearly balanced binary problem that does *not* reflect the real task, and results from it are not comparable to published work. Concatenate all eight for any reported result.

---

## NSL-KDD — not yet downloaded ✘

**Source:** https://www.unb.ca/cic/datasets/nsl.html
**Files needed:** `KDDTrain+.txt`, `KDDTest+.txt`, `KDDTest-21.txt`, and the field-names file.
**Expected:** 125,973 train / 22,544 test rows, 41 features + label + difficulty column.
**Note:** the `.txt` files have **no header row** — column names must be supplied manually from the field-names file.
**Citation:** Tavallaee, M., Bagheri, E., Lu, W., Ghorbani, A.A. — *"A Detailed Analysis of the KDD CUP 99 Data Set"*, IEEE CISDA 2009.

Place in `data/raw/NSL_KDD/`.

---

## UNSW-NB15 — optional, future work ✘

**Source:** https://research.unsw.edu.au/projects/unsw-nb15-dataset
2,540,044 records, 49 features, 9 attack categories.
**Citation:** Moustafa, N., Slay, J. — *"UNSW-NB15: a comprehensive data set for network intrusion detection systems"*, MilCIS 2015.

---

## Directory layout

```
data/
├── raw/            # original, never modified  (8 CICIDS2017 CSVs present)
├── processed/      # X_train.npy, X_test.npy, y_train.npy, y_test.npy
└── README.md       # this file
```

**Rule:** nothing in `data/raw/` is ever written to. Every transformation produces a new artefact in `data/processed/`. This is what makes the pipeline reproducible.
