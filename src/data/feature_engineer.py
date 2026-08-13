"""
Class-imbalance handling (Charter Module 4G).

Why a custom SMOTE
------------------
``imblearn.over_sampling.SMOTE`` materialises the entire feature matrix and
runs a nearest-neighbour search over all classes at once. On 1.9 M training
flows x 70 features that needs several GB and many minutes.

But SMOTE's actual algorithm (Chawla et al., 2002) only ever looks *within*
one minority class:

    for each minority sample x_i:
        pick one of its k nearest neighbours x_zi (same class only)
        x_new = x_i + lambda * (x_zi - x_i),   lambda ~ U(0, 1)

So the majority class never participates. Running the search per class over
that class's own rows is mathematically identical and costs almost nothing.
``tests/unit/test_smote.py`` verifies our implementation against imblearn on
a small dataset.

Design decision worth defending in the viva
-------------------------------------------
We do NOT oversample every class up to the majority count (1.59 M). Turning
11 real Heartbleed flows into 1.59 M synthetic ones would mean 99.9993 % of
that class is invention — the model would learn the interpolation geometry,
not the attack. We cap each minority class at
``config.SMOTE_TARGET_PER_CLASS`` (20,000) and additionally rely on class
weights inside the models. Classes with fewer than k+1 real samples are
oversampled by random duplication, because SMOTE is undefined when a sample
has fewer than k same-class neighbours.
"""

from __future__ import annotations

import numpy as np
from sklearn.neighbors import NearestNeighbors

from src.utils.config import (
    RANDOM_SEED,
    SMOTE_K_NEIGHBOURS,
    SMOTE_TARGET_PER_CLASS,
)
from src.utils.logger import get_logger

log = get_logger(__name__)


def smote_class(X_min: np.ndarray, n_new: int, k: int = SMOTE_K_NEIGHBOURS,
                rng: np.random.Generator | None = None) -> np.ndarray:
    """Generate ``n_new`` synthetic samples for one minority class.

    Args:
        X_min: Real samples of this class, shape (m, d).
        n_new: How many synthetic samples to create.
        k: Number of nearest neighbours to interpolate towards.
        rng: Optional random generator (for reproducibility).

    Returns:
        Array of shape (n_new, d), dtype float32.
    """
    rng = rng or np.random.default_rng(RANDOM_SEED)
    m = len(X_min)
    if n_new <= 0 or m == 0:
        return np.empty((0, X_min.shape[1]), np.float32)

    # SMOTE needs at least 2 samples to interpolate between. With fewer
    # same-class neighbours than k, fall back to random duplication —
    # honest resampling instead of fabricated geometry.
    if m < 2:
        idx = rng.integers(0, m, n_new)
        return X_min[idx].astype(np.float32)

    k_eff = min(k, m - 1)
    nn = NearestNeighbors(n_neighbors=k_eff + 1).fit(X_min)
    _, neigh = nn.kneighbors(X_min)          # column 0 is the point itself

    base_idx = rng.integers(0, m, n_new)
    pick = rng.integers(1, k_eff + 1, n_new)
    partner_idx = neigh[base_idx, pick]
    lam = rng.random((n_new, 1)).astype(np.float32)

    base = X_min[base_idx].astype(np.float32)
    partner = X_min[partner_idx].astype(np.float32)
    return base + lam * (partner - base)


def smote_balance(
    X: np.ndarray,
    y: np.ndarray,
    target: int = SMOTE_TARGET_PER_CLASS,
    k: int = SMOTE_K_NEIGHBOURS,
    seed: int = RANDOM_SEED,
) -> tuple[np.ndarray, np.ndarray]:
    """Oversample every class that has fewer than ``target`` samples.

    Classes already at or above ``target`` are left untouched — we never
    undersample the majority, so no real traffic is discarded.

    Args:
        X: Training features (TRAIN ONLY — never call this on test data).
        y: Training labels.
        target: Minimum samples per class after resampling.
        k: SMOTE neighbourhood size.
        seed: Random seed.

    Returns:
        ``(X_res, y_res)`` with the synthetic rows appended and the whole
        array shuffled.
    """
    rng = np.random.default_rng(seed)
    X = np.asarray(X)
    new_X: list[np.ndarray] = []
    new_y: list[np.ndarray] = []

    for c in np.unique(y):
        mask = y == c
        m = int(mask.sum())
        if m >= target:
            continue
        n_new = target - m
        X_min = np.asarray(X[mask], dtype=np.float32)
        synth = smote_class(X_min, n_new, k, rng)
        new_X.append(synth)
        new_y.append(np.full(len(synth), c, dtype=y.dtype))
        log.info("  class %-3s: %7s real  -> +%7s synthetic (%s)",
                 c, f"{m:,}", f"{len(synth):,}",
                 "duplication" if m < 2 else f"SMOTE k={min(k, m - 1)}")

    if not new_X:
        return X, y

    X_res = np.vstack([X.astype(np.float32), *new_X])
    y_res = np.concatenate([y, *new_y])

    perm = rng.permutation(len(y_res))
    X_res, y_res = X_res[perm], y_res[perm]
    log.info("Resampled training set: %s -> %s rows",
             f"{len(y):,}", f"{len(y_res):,}")
    return X_res, y_res
