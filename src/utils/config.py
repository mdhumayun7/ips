"""
Central configuration for IPS-ML (ShieldNet).

Every path, constant, and hyper-parameter used anywhere in the project is
defined here exactly once. No module hard-codes a path. This is what makes
the pipeline portable across machines and reproducible for the report.

Author : MD Humayun, SVNIT Surat
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Final

# ── Project paths ───────────────────────────────────────────────────────────
# config.py lives at <root>/src/utils/config.py → root is three parents up.
ROOT: Final[Path] = Path(__file__).resolve().parents[2]

# The intermediate artefacts (memmaps, scaled matrices) are several GB and are
# written and re-read many times. If the project lives on a slow or networked
# volume, point IPSML_SCRATCH at a fast local disk — nothing there is a
# deliverable, everything is regenerable from data/raw + this code.
_scratch = os.environ.get("IPSML_SCRATCH")
SCRATCH: Final[Path] = Path(_scratch).resolve() if _scratch else ROOT

DATA_DIR: Final[Path] = ROOT / "data"
RAW_DIR: Final[Path] = Path(os.environ.get("IPSML_RAW", DATA_DIR / "raw"))
PROC_DIR: Final[Path] = SCRATCH / "data" / "processed"
REPORTS_DIR: Final[Path] = ROOT / "reports"
FIGURES_DIR: Final[Path] = REPORTS_DIR / "figures"
MODELS_DIR: Final[Path] = ROOT / "models_saved"
LOGS_DIR: Final[Path] = ROOT / "reports" / "logs"

for _d in (PROC_DIR, REPORTS_DIR, FIGURES_DIR, MODELS_DIR, LOGS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# ── Reproducibility ─────────────────────────────────────────────────────────
RANDOM_SEED: Final[int] = 42
TEST_SIZE: Final[float] = 0.30

# ── CICIDS2017 ──────────────────────────────────────────────────────────────
# The CSVs are encoded in CP1252, not UTF-8: the three web-attack labels
# contain byte 0x96 (en-dash). Reading as UTF-8 mangles them into U+FFFD and
# silently splits one class into two.
CSV_ENCODING: Final[str] = "latin-1"

CICIDS_FILES: Final[tuple[str, ...]] = (
    "Monday-WorkingHours.pcap_ISCX.csv",
    "Tuesday-WorkingHours.pcap_ISCX.csv",
    "Wednesday-workingHours.pcap_ISCX.csv",
    "Thursday-WorkingHours-Morning-WebAttacks.pcap_ISCX.csv",
    "Thursday-WorkingHours-Afternoon-Infilteration.pcap_ISCX.csv",
    "Friday-WorkingHours-Morning.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv",
    "Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv",
)

BENIGN_LABEL: Final[str] = "BENIGN"

# Canonical 15-class label set. Index == integer class id used everywhere.
# Order: BENIGN first (id 0), then attacks by descending frequency.
CLASS_NAMES: Final[tuple[str, ...]] = (
    "BENIGN",
    "DoS Hulk",
    "PortScan",
    "DDoS",
    "DoS GoldenEye",
    "FTP-Patator",
    "SSH-Patator",
    "DoS slowloris",
    "DoS Slowhttptest",
    "Bot",
    "Web Attack - Brute Force",
    "Web Attack - XSS",
    "Infiltration",
    "Web Attack - SQL Injection",
    "Heartbleed",
)

# Raw label strings (after CP1252 decoding) → canonical name.
# The en-dash in the web-attack labels is normalised to a plain hyphen.
LABEL_ALIASES: Final[dict[str, str]] = {
    "web attack \x96 brute force": "Web Attack - Brute Force",
    "web attack \x96 xss": "Web Attack - XSS",
    "web attack \x96 sql injection": "Web Attack - SQL Injection",
    "web attack – brute force": "Web Attack - Brute Force",
    "web attack – xss": "Web Attack - XSS",
    "web attack – sql injection": "Web Attack - SQL Injection",
}

# ── Attack → prevention action policy (Module 6C) ───────────────────────────
# Maps each class to the enforcement action taken when the model is confident.
ACTION_POLICY: Final[dict[str, str]] = {
    "BENIGN": "ALLOW",
    # Binary task: a single generic attack class, which must block rather
    # than fall through to the default ALERT.
    "ATTACK": "BLOCK",
    "DoS Hulk": "BLOCK",
    "DoS GoldenEye": "BLOCK",
    "DoS slowloris": "BLOCK",
    "DoS Slowhttptest": "BLOCK",
    "DDoS": "BLOCK",
    "PortScan": "ALERT",           # reconnaissance → alert + rate-limit
    "FTP-Patator": "BLOCK",
    "SSH-Patator": "BLOCK",
    "Bot": "BLOCK",
    "Web Attack - Brute Force": "BLOCK",
    "Web Attack - XSS": "BLOCK",
    "Web Attack - SQL Injection": "BLOCK",
    "Infiltration": "BLOCK",
    "Heartbleed": "BLOCK",
}

# Confidence below this → UNCERTAIN → human review instead of auto-block.
DEFAULT_CONFIDENCE_THRESHOLD: Final[float] = 0.90

# Operational constraint from the threat model: false alarm budget.
MAX_FALSE_ALARM_RATE: Final[float] = 0.01     # 1 %

# ── Processed-data artefact names ───────────────────────────────────────────
X_CLEAN = PROC_DIR / "X_clean.npy"            # float32 memmap  (n, n_features)
Y_CLEAN = PROC_DIR / "y_clean.npy"            # int8            (n,)
FEATURES_JSON = PROC_DIR / "feature_names.json"
DATASET_META = PROC_DIR / "dataset_meta.json"

IDX_TRAIN = PROC_DIR / "idx_train.npy"
IDX_TEST = PROC_DIR / "idx_test.npy"
SCALER_PKL = MODELS_DIR / "scaler.pkl"

# ── Model hyper-parameters (Module 5) ───────────────────────────────────────
N_JOBS: Final[int] = -1

RF_PARAMS = dict(
    n_estimators=100,
    max_depth=None,
    min_samples_leaf=2,
    max_features="sqrt",
    class_weight="balanced_subsample",
    n_jobs=N_JOBS,
    random_state=RANDOM_SEED,
)

XGB_PARAMS = dict(
    n_estimators=300,
    max_depth=8,
    learning_rate=0.20,
    subsample=0.8,
    colsample_bytree=0.8,
    tree_method="hist",
    n_jobs=N_JOBS,
    random_state=RANDOM_SEED,
    eval_metric="mlogloss",
)

LR_PARAMS = dict(
    C=1.0,
    max_iter=200,
    solver="lbfgs",
    class_weight="balanced",
    n_jobs=N_JOBS,
    random_state=RANDOM_SEED,
)

LINEAR_SVC_PARAMS = dict(
    C=1.0,
    class_weight="balanced",
    max_iter=2000,
    dual="auto",
    random_state=RANDOM_SEED,
)

SVC_RBF_PARAMS = dict(
    C=1.0,
    kernel="rbf",
    gamma="scale",
    class_weight="balanced",
    cache_size=500,
    random_state=RANDOM_SEED,
)
# RBF-SVM is O(n^2)–O(n^3); training on 2 M flows is computationally
# infeasible. Charter Module 5E explicitly permits a subsample.
SVC_RBF_SUBSAMPLE: Final[int] = 50_000

# Platt scaling (``probability=True``) fits an internal 5-fold CV on top of
# an already O(n^2) fit, i.e. roughly 5x the cost. Disabling it makes the
# model report a softmaxed decision function instead: the ranking is
# identical, the confidences are uncalibrated, and the results table flags
# this. Enabled on the full profile, disabled on lite.
SVC_PROBABILITY: bool = True

MLP_PARAMS = dict(
    hidden_layer_sizes=(128, 64),
    activation="relu",
    alpha=1e-4,
    batch_size=1024,
    learning_rate_init=1e-3,
    max_iter=30,
    early_stopping=True,
    n_iter_no_change=3,
    validation_fraction=0.1,
    random_state=RANDOM_SEED,
)
MLP_SUBSAMPLE: Final[int] = 600_000

# ── Class balancing (Module 4G) ─────────────────────────────────────────────
# Full SMOTE to the majority count (1.6 M per class × 15) is neither
# tractable nor sound — it would synthesise ~1.6 M neighbours from 11 real
# Heartbleed flows. We cap each minority class instead.
SMOTE_TARGET_PER_CLASS: Final[int] = 20_000
SMOTE_K_NEIGHBOURS: Final[int] = 5

# ── Compute profile ─────────────────────────────────────────────────────────
# Set IPSML_PROFILE=lite on a small machine (few cores, limited RAM, or a
# per-command time limit). It shrinks the ensembles rather than the dataset,
# so the pipeline still runs end to end on the full data — the models are
# just smaller. Any results produced under this profile MUST be reported as
# such: the report generator reads PROFILE back out of the metadata.
PROFILE: Final[str] = os.environ.get("IPSML_PROFILE", "full").lower()

if PROFILE == "lite":
    RF_PARAMS.update(n_estimators=60, min_samples_leaf=4, max_depth=24)
    XGB_PARAMS.update(n_estimators=100, max_depth=6, learning_rate=0.3)
    LR_PARAMS.update(max_iter=60)
    LINEAR_SVC_PARAMS.update(max_iter=300)
    MLP_PARAMS.update(max_iter=12, hidden_layer_sizes=(64, 32))
    SVC_RBF_SUBSAMPLE = 15_000
    MLP_SUBSAMPLE = 150_000
    SVC_PROBABILITY = False
