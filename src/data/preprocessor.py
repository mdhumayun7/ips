"""
Preprocessing pipeline — split, feature selection, scaling.

The order of operations here is the single most important correctness
property of the whole project, because getting it wrong produces *better*
numbers, not an error message. The rule is:

    SPLIT FIRST, THEN LEARN EVERYTHING FROM TRAIN ONLY.

Concretely:
  1. Stratified train/test split on row indices (nothing learned yet).
  2. Constant / near-zero-variance features identified using TRAIN ONLY,
     then dropped from both splits.
  3. StandardScaler fitted with partial_fit over TRAIN chunks only,
     then applied to both splits.
  4. SMOTE (src/data/feature_engineer.py) applied to TRAIN ONLY.

If the scaler saw test rows, the test set's mean and variance would leak
into training — the classic silent inflation in IDS papers.

Usage
-----
    python -m src.data.preprocessor
"""

from __future__ import annotations

import json

import joblib
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from src.data.loader import load_clean
from src.utils.config import (
    CLASS_NAMES,
    IDX_TEST,
    IDX_TRAIN,
    PROC_DIR,
    RANDOM_SEED,
    SCALER_PKL,
    TEST_SIZE,
)
from src.utils.logger import Timer, get_logger

log = get_logger(__name__)

CHUNK = 200_000

KEPT_FEATURES_JSON = PROC_DIR / "kept_features.json"
X_TRAIN_S = PROC_DIR / "X_train_scaled.npy"
X_TEST_S = PROC_DIR / "X_test_scaled.npy"
Y_TRAIN = PROC_DIR / "y_train.npy"
Y_TEST = PROC_DIR / "y_test.npy"


def make_splits(y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Stratified train/test split over row indices.

    Stratification is mandatory here: with 11 Heartbleed flows in the entire
    dataset, an unstratified 70/30 split has a ~4 % chance of putting zero
    Heartbleed rows in the test set, which would make that class silently
    unevaluable.

    Args:
        y: Integer class labels, shape (n,).

    Returns:
        ``(idx_train, idx_test)`` index arrays.
    """
    idx = np.arange(len(y))
    idx_train, idx_test = train_test_split(
        idx, test_size=TEST_SIZE, random_state=RANDOM_SEED, stratify=y
    )
    idx_train.sort()
    idx_test.sort()
    np.save(IDX_TRAIN, idx_train)
    np.save(IDX_TEST, idx_test)
    log.info("Split: %s train / %s test (stratified, seed=%d)",
             f"{len(idx_train):,}", f"{len(idx_test):,}", RANDOM_SEED)
    return idx_train, idx_test


def select_features(
    X: np.ndarray, idx_train: np.ndarray, names: list[str]
) -> list[int]:
    """Drop constant / near-zero-variance columns using TRAIN rows only.

    A column that never varies carries zero information but still costs
    memory, inflates the feature-importance plot with zeros, and breaks
    StandardScaler (division by a zero standard deviation).

    Args:
        X: Full feature memmap.
        idx_train: Training row indices.
        names: Feature names, aligned with X's columns.

    Returns:
        Sorted list of column indices to keep.
    """
    n_feat = X.shape[1]
    total = np.zeros(n_feat, np.float64)
    total_sq = np.zeros(n_feat, np.float64)
    n = 0
    for i in range(0, len(idx_train), CHUNK):
        block = np.asarray(X[idx_train[i:i + CHUNK]], dtype=np.float64)
        total += block.sum(0)
        total_sq += (block ** 2).sum(0)
        n += len(block)
    mean = total / n
    var = np.maximum(total_sq / n - mean ** 2, 0.0)

    keep = [j for j in range(n_feat) if var[j] > 1e-8]
    dropped = [names[j] for j in range(n_feat) if j not in keep]
    log.info("Feature selection: kept %d / %d (dropped %d constant columns)",
             len(keep), n_feat, len(dropped))
    if dropped:
        log.info("Dropped: %s", ", ".join(dropped))
    KEPT_FEATURES_JSON.write_text(
        json.dumps({"kept_idx": keep,
                    "kept_names": [names[j] for j in keep],
                    "dropped_names": dropped}, indent=2)
    )
    return keep


def fit_scaler(X: np.ndarray, idx_train: np.ndarray,
               keep: list[int]) -> StandardScaler:
    """Fit a StandardScaler on TRAIN rows only, in chunks.

    ``partial_fit`` accumulates mean/variance incrementally, so the full
    training matrix never has to exist in RAM at once.
    """
    scaler = StandardScaler()
    for i in range(0, len(idx_train), CHUNK):
        block = np.asarray(X[idx_train[i:i + CHUNK]][:, keep], np.float64)
        scaler.partial_fit(block)
    joblib.dump(scaler, SCALER_PKL)
    log.info("Scaler fitted on %s train rows and saved to %s",
             f"{len(idx_train):,}", SCALER_PKL.name)
    return scaler


def _write_scaled(X, idx, keep, scaler, out_path) -> None:
    """Apply the fitted scaler to `idx` rows and stream to a .npy memmap."""
    out = np.lib.format.open_memmap(
        out_path, mode="w+", dtype=np.float32, shape=(len(idx), len(keep))
    )
    for i in range(0, len(idx), CHUNK):
        block = np.asarray(X[idx[i:i + CHUNK]][:, keep], np.float64)
        out[i:i + CHUNK] = scaler.transform(block).astype(np.float32)
    out.flush()
    del out


def run() -> dict:
    """Execute the full preprocessing pipeline and persist all artefacts."""
    X, y, names = load_clean()
    log.info("Loaded clean data: %s x %d", f"{X.shape[0]:,}", X.shape[1])

    idx_train, idx_test = make_splits(y)
    keep = select_features(X, idx_train, names)

    with Timer("fitting scaler (train only)", log):
        scaler = fit_scaler(X, idx_train, keep)

    with Timer("writing scaled train matrix", log):
        _write_scaled(X, idx_train, keep, scaler, X_TRAIN_S)
    with Timer("writing scaled test matrix", log):
        _write_scaled(X, idx_test, keep, scaler, X_TEST_S)

    np.save(Y_TRAIN, y[idx_train])
    np.save(Y_TEST, y[idx_test])

    dist_tr = np.bincount(y[idx_train], minlength=len(CLASS_NAMES))
    dist_te = np.bincount(y[idx_test], minlength=len(CLASS_NAMES))
    log.info("%-28s %9s %9s", "class", "train", "test")
    for i, name in enumerate(CLASS_NAMES):
        log.info("  %-28s %9s %9s", name, f"{dist_tr[i]:,}", f"{dist_te[i]:,}")

    meta = {
        "n_train": int(len(idx_train)),
        "n_test": int(len(idx_test)),
        "n_features_kept": len(keep),
        "train_class_counts": {CLASS_NAMES[i]: int(dist_tr[i])
                               for i in range(len(CLASS_NAMES))},
        "test_class_counts": {CLASS_NAMES[i]: int(dist_te[i])
                              for i in range(len(CLASS_NAMES))},
    }
    (PROC_DIR / "split_meta.json").write_text(json.dumps(meta, indent=2))
    return meta


def load_matrices():
    """Load the scaled train/test matrices as memmaps plus their labels."""
    Xtr = np.load(X_TRAIN_S, mmap_mode="r")
    Xte = np.load(X_TEST_S, mmap_mode="r")
    ytr = np.load(Y_TRAIN)
    yte = np.load(Y_TEST)
    kept = json.loads(KEPT_FEATURES_JSON.read_text())["kept_names"]
    return Xtr, ytr, Xte, yte, kept


if __name__ == "__main__":
    run()
