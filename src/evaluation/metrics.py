"""
Evaluation metrics, defined in security terms (Charter Module 8).

The single most important idea in this file: **accuracy is not reported as a
headline number anywhere in this project**. On CICIDS2017, always predicting
BENIGN scores 80.3 % accuracy while detecting exactly zero attacks. Every
function here exists to make that failure mode visible instead of hiding it.

Metric hierarchy used throughout the report
-------------------------------------------
    PRIMARY   Recall / Detection Rate  — a missed attack is the failure the
                                         system exists to prevent
    PRIMARY   False Alarm Rate (FAR)   — an inline IPS that blocks legitimate
                                         traffic gets switched off, and a
                                         switched-off IPS protects nothing
    SECONDARY F1-macro                 — unweighted mean over classes, so
                                         Heartbleed counts as much as DoS Hulk
    CONTEXT   PR-AUC                   — the right ranking metric under
                                         extreme imbalance (Davis & Goadrich,
                                         2006); ROC-AUC looks flattering
                                         because TNR has a huge denominator
    REPORTED  Accuracy                 — included only so the reader can see
                                         how misleading it is
"""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    matthews_corrcoef,
    precision_score,
    recall_score,
    roc_auc_score,
)

BENIGN_ID = 0          # class id of BENIGN in config.CLASS_NAMES


def false_alarm_rate(y_true: np.ndarray, y_pred: np.ndarray,
                     benign_id: int = BENIGN_ID) -> float:
    """Fraction of benign flows that were classified as *any* attack.

    FAR = FP / (FP + TN), computed on benign traffic only.

    This is the operational cost metric of an inline IPS. On a link carrying
    10,000 flows/second, FAR = 0.01 means 100 legitimate connections dropped
    every second.

    Args:
        y_true: Ground-truth class ids.
        y_pred: Predicted class ids.
        benign_id: Class id representing benign traffic.

    Returns:
        FAR in [0, 1]; 0.0 if there are no benign samples.
    """
    benign = y_true == benign_id
    if not benign.any():
        return 0.0
    return float((y_pred[benign] != benign_id).mean())


def detection_rate(y_true: np.ndarray, y_pred: np.ndarray,
                   benign_id: int = BENIGN_ID) -> float:
    """Fraction of attack flows flagged as *some* attack (binary recall).

    Note this is deliberately lenient about *which* attack class was
    predicted: for prevention purposes, calling a DDoS a PortScan still
    results in the flow being blocked. Per-class recall is reported
    separately for the research analysis.
    """
    attack = y_true != benign_id
    if not attack.any():
        return 0.0
    return float((y_pred[attack] != benign_id).mean())


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray | None = None,
    benign_id: int = BENIGN_ID,
) -> dict:
    """Compute the full metric suite for one model.

    Args:
        y_true: Ground-truth class ids.
        y_pred: Predicted class ids.
        y_proba: Optional predicted probabilities, shape (n, n_classes),
            used for ROC-AUC and PR-AUC.
        benign_id: Class id for benign traffic.

    Returns:
        Dict of metric name → float. Keys are stable, so the model
        comparison table can be built by stacking these dicts.
    """
    out: dict[str, float] = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred,
                                                 average="macro",
                                                 zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro",
                                           zero_division=0)),
        "f1_macro": float(f1_score(y_true, y_pred, average="macro",
                                   zero_division=0)),
        "f1_weighted": float(f1_score(y_true, y_pred, average="weighted",
                                      zero_division=0)),
        "mcc": float(matthews_corrcoef(y_true, y_pred)),
        "detection_rate": detection_rate(y_true, y_pred, benign_id),
        "false_alarm_rate": false_alarm_rate(y_true, y_pred, benign_id),
    }

    # Binary attack-vs-benign view: precision and recall of "is an attack".
    yt_bin = (y_true != benign_id).astype(int)
    yp_bin = (y_pred != benign_id).astype(int)
    out["precision_attack"] = float(precision_score(yt_bin, yp_bin,
                                                    zero_division=0))
    out["recall_attack"] = float(recall_score(yt_bin, yp_bin,
                                              zero_division=0))
    out["f1_attack"] = float(f1_score(yt_bin, yp_bin, zero_division=0))

    if y_proba is not None and y_proba.ndim == 2:
        # Probability that a flow is an attack = 1 - P(benign).
        p_attack = 1.0 - y_proba[:, benign_id]
        try:
            out["roc_auc_attack"] = float(roc_auc_score(yt_bin, p_attack))
            out["pr_auc_attack"] = float(
                average_precision_score(yt_bin, p_attack))
        except ValueError:
            pass
        if y_proba.shape[1] > 2:
            try:
                out["roc_auc_ovr_macro"] = float(
                    roc_auc_score(y_true, y_proba, multi_class="ovr",
                                  average="macro"))
            except ValueError:
                pass
    return out


def per_class_report(y_true: np.ndarray, y_pred: np.ndarray,
                     class_names: list[str]) -> dict:
    """Per-class precision / recall / F1 / support as a plain dict.

    Per-class recall is where the honest story lives: aggregate F1 can look
    excellent while Heartbleed recall is 0.00 because the class has three
    test samples.
    """
    labels = list(range(len(class_names)))
    rep = classification_report(
        y_true, y_pred, labels=labels, target_names=class_names,
        output_dict=True, zero_division=0,
    )
    return rep


def confusion(y_true: np.ndarray, y_pred: np.ndarray,
              n_classes: int) -> np.ndarray:
    """Raw confusion matrix with a fixed label set.

    ``labels=range(n_classes)`` is not optional: without it, a class that is
    never predicted silently disappears from the matrix and every subsequent
    row index shifts.
    """
    return confusion_matrix(y_true, y_pred, labels=list(range(n_classes)))


def threshold_sweep(
    y_true: np.ndarray,
    p_attack: np.ndarray,
    benign_id: int = BENIGN_ID,
    grid: np.ndarray | None = None,
) -> list[dict]:
    """Sweep the attack-probability threshold and record DR against FAR.

    This produces the evidence for the project's central design decision
    (Module 8C): choose the operating point that maximises detection rate
    subject to FAR < 1 %. A single argmax classifier has exactly one
    operating point; an IPS should choose its own.

    Args:
        y_true: Ground-truth class ids.
        p_attack: P(flow is an attack), shape (n,).
        benign_id: Class id for benign traffic.
        grid: Thresholds to evaluate. Defaults to 0.01 … 0.99.

    Returns:
        List of ``{threshold, detection_rate, false_alarm_rate, precision,
        f1}`` dicts, one per threshold.
    """
    if grid is None:
        grid = np.round(np.arange(0.01, 1.00, 0.01), 2)
    yt_bin = (y_true != benign_id).astype(int)
    rows = []
    for t in grid:
        yp_bin = (p_attack >= t).astype(int)
        tp = int(((yp_bin == 1) & (yt_bin == 1)).sum())
        fp = int(((yp_bin == 1) & (yt_bin == 0)).sum())
        fn = int(((yp_bin == 0) & (yt_bin == 1)).sum())
        tn = int(((yp_bin == 0) & (yt_bin == 0)).sum())
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        rows.append({
            "threshold": float(t),
            "detection_rate": rec,
            "false_alarm_rate": fp / (fp + tn) if fp + tn else 0.0,
            "precision": prec,
            "f1": 2 * prec * rec / (prec + rec) if prec + rec else 0.0,
            "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        })
    return rows


def best_threshold_under_far(rows: list[dict], max_far: float) -> dict:
    """Pick the threshold maximising detection rate subject to FAR ≤ max_far.

    Args:
        rows: Output of :func:`threshold_sweep`.
        max_far: False alarm budget, e.g. 0.01 for 1 %.

    Returns:
        The best row. Falls back to the minimum-FAR row if the budget cannot
        be met at any threshold — and that fallback is itself a finding worth
        reporting.
    """
    feasible = [r for r in rows if r["false_alarm_rate"] <= max_far]
    if not feasible:
        return min(rows, key=lambda r: r["false_alarm_rate"])
    return max(feasible, key=lambda r: r["detection_rate"])
