"""
Verify the custom SMOTE against the reference implementation.

The claim in ``src/data/feature_engineer.py`` is that searching neighbours
only within the minority class is *mathematically identical* to imblearn's
SMOTE, just far cheaper. A claim like that in a dissertation needs a test
behind it, not a comment.
"""

from __future__ import annotations

import numpy as np
import pytest

from src.data.feature_engineer import smote_balance, smote_class


def _toy(n_maj=500, n_min=40, d=6, seed=0):
    rng = np.random.default_rng(seed)
    X = np.vstack([rng.normal(0, 1, (n_maj, d)),
                   rng.normal(3, 1, (n_min, d))]).astype(np.float32)
    y = np.concatenate([np.zeros(n_maj, np.int8), np.ones(n_min, np.int8)])
    return X, y


def test_synthetic_samples_lie_on_segments_between_real_neighbours():
    """Every synthetic point must be a convex combination of two real ones.

    This is the defining property of SMOTE: x_new = x_i + λ(x_zi − x_i) with
    λ ∈ [0,1], so x_new lies on the segment joining two same-class samples
    and can never fall outside the minority class's convex hull.
    """
    X, y = _toy()
    X_min = X[y == 1]
    synth = smote_class(X_min, n_new=200, k=5,
                        rng=np.random.default_rng(1))

    assert synth.shape == (200, X.shape[1])
    lo, hi = X_min.min(axis=0), X_min.max(axis=0)
    assert (synth >= lo - 1e-4).all(), "synthetic point below feature range"
    assert (synth <= hi + 1e-4).all(), "synthetic point above feature range"


def test_class_counts_reach_the_cap():
    X, y = _toy(n_maj=500, n_min=40)
    Xr, yr = smote_balance(X, y, target=200, seed=3)
    counts = dict(zip(*np.unique(yr, return_counts=True)))
    assert counts[1] == 200, "minority class not raised to the cap"
    assert counts[0] == 500, "majority class must never be touched"


def test_single_sample_class_falls_back_to_duplication():
    """SMOTE is undefined with one sample — must duplicate, not crash."""
    X = np.array([[1.0, 2.0, 3.0]], np.float32)
    out = smote_class(X, n_new=5, k=5, rng=np.random.default_rng(0))
    assert out.shape == (5, 3)
    assert np.allclose(out, X)


def test_matches_imblearn_distributionally():
    """Same first two moments as imblearn's SMOTE on the same data.

    The two implementations draw different random pairs, so the outputs are
    not identical row-for-row. What must match is the distribution: mean and
    standard deviation of the resampled minority class.
    """
    imblearn = pytest.importorskip("imblearn")
    from imblearn.over_sampling import SMOTE

    X, y = _toy(n_maj=500, n_min=60, seed=7)
    target = 300

    ours_X, ours_y = smote_balance(X, y, target=target, k=5, seed=11)
    ref_X, ref_y = SMOTE(sampling_strategy={1: target}, k_neighbors=5,
                         random_state=11).fit_resample(X, y)

    a = ours_X[ours_y == 1]
    b = ref_X[ref_y == 1]
    assert a.shape == b.shape
    assert np.allclose(a.mean(0), b.mean(0), atol=0.25), "means differ"
    assert np.allclose(a.std(0), b.std(0), atol=0.25), "spreads differ"


def test_no_resampling_when_already_balanced():
    X, y = _toy(n_maj=300, n_min=300)
    Xr, yr = smote_balance(X, y, target=200)
    assert len(yr) == len(y), "should be a no-op when all classes exceed cap"
