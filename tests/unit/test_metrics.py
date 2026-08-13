"""
Tests for the security metrics.

The first test is the most important one in the repository: it encodes, as
an executable assertion, the argument the whole project rests on — that a
model can score 80 % accuracy while detecting literally zero attacks.
"""

from __future__ import annotations

import numpy as np

from src.evaluation.metrics import (
    best_threshold_under_far,
    compute_metrics,
    detection_rate,
    false_alarm_rate,
    threshold_sweep,
)


def test_always_benign_classifier_scores_high_accuracy_and_zero_recall():
    """The base-rate trap, as a test.

    800 benign + 200 attack flows. A model that predicts BENIGN for
    everything gets 80 % accuracy — and would be reported as "80 % accurate"
    by any paper that leads with accuracy — while catching no attacks at all.
    """
    y_true = np.array([0] * 800 + [1] * 200)
    y_pred = np.zeros_like(y_true)

    m = compute_metrics(y_true, y_pred)

    assert m["accuracy"] == 0.80
    assert m["detection_rate"] == 0.0
    assert m["recall_attack"] == 0.0
    assert m["false_alarm_rate"] == 0.0        # it never blocks anything
    assert m["f1_macro"] < 0.5                 # macro-F1 exposes the failure


def test_false_alarm_rate_counts_only_benign_rows():
    y_true = np.array([0, 0, 0, 0, 1, 1])
    y_pred = np.array([0, 1, 0, 2, 1, 0])      # 2 of 4 benign misfired
    assert false_alarm_rate(y_true, y_pred) == 0.5


def test_detection_rate_is_lenient_about_which_attack_class():
    """Predicting DDoS for a PortScan still blocks the flow.

    For prevention purposes any attack label triggers an action, so binary
    detection rate must not penalise a confusion between two attack classes.
    Per-class recall is reported separately for the research analysis.
    """
    y_true = np.array([0, 1, 2, 3])
    y_pred = np.array([0, 3, 1, 2])            # all attacks mislabelled...
    assert detection_rate(y_true, y_pred) == 1.0   # ...but all detected


def test_threshold_sweep_is_monotone_in_the_right_direction():
    rng = np.random.default_rng(0)
    y_true = np.concatenate([np.zeros(900, int), np.ones(100, int)])
    p = np.concatenate([rng.beta(2, 8, 900), rng.beta(8, 2, 100)])

    sweep = threshold_sweep(y_true, p)
    drs = [r["detection_rate"] for r in sweep]
    fars = [r["false_alarm_rate"] for r in sweep]

    # Raising the threshold can only reduce both rates.
    assert all(a >= b - 1e-12 for a, b in zip(drs, drs[1:]))
    assert all(a >= b - 1e-12 for a, b in zip(fars, fars[1:]))


def test_best_threshold_respects_the_far_budget():
    rng = np.random.default_rng(1)
    y_true = np.concatenate([np.zeros(9000, int), np.ones(1000, int)])
    p = np.concatenate([rng.beta(2, 20, 9000), rng.beta(20, 2, 1000)])

    sweep = threshold_sweep(y_true, p)
    best = best_threshold_under_far(sweep, max_far=0.01)

    assert best["false_alarm_rate"] <= 0.01
    # and it should be the highest-recall point that satisfies the budget
    feasible = [r for r in sweep if r["false_alarm_rate"] <= 0.01]
    assert best["detection_rate"] == max(r["detection_rate"]
                                         for r in feasible)


def test_perfect_classifier():
    y = np.array([0, 1, 2, 0, 1, 2])
    m = compute_metrics(y, y.copy())
    assert m["accuracy"] == 1.0
    assert m["f1_macro"] == 1.0
    assert m["false_alarm_rate"] == 0.0
    assert m["detection_rate"] == 1.0
