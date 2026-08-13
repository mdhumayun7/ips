"""
Model evaluation and comparison (Charter Module 8).

Evaluation is separated from training on purpose. ``train.py`` writes each
model's test-set predictions and probabilities to disk; this module reads
those artefacts and computes every number in the report. Two benefits:

  * Metrics can be recomputed, corrected or extended without retraining.
  * The ensemble is built by averaging saved probabilities, so no member
    model is ever fitted twice.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.evaluation.metrics import (
    best_threshold_under_far,
    compute_metrics,
    confusion,
    per_class_report,
    threshold_sweep,
)
from src.utils.config import (
    CLASS_NAMES,
    MAX_FALSE_ALARM_RATE,
    REPORTS_DIR,
)
from src.utils.logger import get_logger

log = get_logger(__name__)

PRED_DIR = REPORTS_DIR / "predictions"
PRED_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_JSON = REPORTS_DIR / "experiment_log.json"
COMPARISON_CSV = REPORTS_DIR / "model_comparison.csv"

# Columns shown in the headline results table, in the order the report uses.
TABLE_COLUMNS = [
    "model", "task", "n_train", "train_time_s",
    "accuracy", "precision_macro", "recall_macro", "f1_macro",
    "detection_rate", "false_alarm_rate", "roc_auc_attack", "pr_auc_attack",
]


def save_predictions(model_name: str, task: str, y_pred: np.ndarray,
                     y_proba: np.ndarray | None) -> None:
    """Persist a model's test-set outputs for later (re)evaluation."""
    np.save(PRED_DIR / f"{task}_{model_name}_pred.npy",
            y_pred.astype(np.int8))
    if y_proba is not None:
        np.save(PRED_DIR / f"{task}_{model_name}_proba.npy",
                y_proba.astype(np.float32))


def load_predictions(model_name: str, task: str):
    """Load saved predictions and probabilities (probabilities may be None)."""
    pred = np.load(PRED_DIR / f"{task}_{model_name}_pred.npy")
    ppath = PRED_DIR / f"{task}_{model_name}_proba.npy"
    proba = np.load(ppath) if ppath.exists() else None
    return pred, proba


def evaluate_model(
    model_name: str,
    task: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    y_proba: np.ndarray | None,
    class_names: list[str],
    n_train: int = 0,
    train_time_s: float = 0.0,
) -> dict:
    """Compute every metric for one model and persist the result.

    Args:
        model_name: Registry name, used as the record key.
        task: ``"binary"`` or ``"multiclass"``.
        y_true: Ground-truth labels for the test set.
        y_pred: Predicted labels.
        y_proba: Predicted probabilities, or None.
        class_names: Names aligned with the label ids.
        n_train: Training-set size (reported — models trained on a subsample
            must be visibly flagged in the comparison table).
        train_time_s: Wall-clock training time.

    Returns:
        The full result record.
    """
    metrics = compute_metrics(y_true, y_pred, y_proba)
    record = {
        "model": model_name,
        "task": task,
        "n_train": int(n_train),
        "n_test": int(len(y_true)),
        "train_time_s": round(float(train_time_s), 2),
        **{k: round(v, 6) for k, v in metrics.items()},
        "per_class": per_class_report(y_true, y_pred, class_names),
        "confusion_matrix": confusion(y_true, y_pred,
                                      len(class_names)).tolist(),
    }

    if y_proba is not None:
        sweep = threshold_sweep(y_true, 1.0 - y_proba[:, 0])
        best = best_threshold_under_far(sweep, MAX_FALSE_ALARM_RATE)
        record["threshold_sweep"] = sweep
        record["operating_point"] = best
        log.info(
            "%-20s %-10s  F1-macro=%.4f  DR=%.4f  FAR=%.5f  "
            "| best-threshold %.2f → DR=%.4f @ FAR=%.5f",
            model_name, task, metrics["f1_macro"], metrics["detection_rate"],
            metrics["false_alarm_rate"], best["threshold"],
            best["detection_rate"], best["false_alarm_rate"],
        )
    else:
        log.info("%-20s %-10s  F1-macro=%.4f  DR=%.4f  FAR=%.5f",
                 model_name, task, metrics["f1_macro"],
                 metrics["detection_rate"], metrics["false_alarm_rate"])

    _append_record(record)
    return record


def _append_record(record: dict) -> None:
    """Insert or replace a record in experiment_log.json (keyed model+task)."""
    log_data = []
    if RESULTS_JSON.exists():
        try:
            log_data = json.loads(RESULTS_JSON.read_text())
        except json.JSONDecodeError:
            log.warning("experiment_log.json unreadable — starting fresh")
    log_data = [r for r in log_data
                if not (r.get("model") == record["model"]
                        and r.get("task") == record["task"])]
    log_data.append(record)
    RESULTS_JSON.write_text(json.dumps(log_data, indent=2))


def build_comparison_table() -> list[dict]:
    """Write reports/model_comparison.csv from the experiment log.

    Returns:
        The table rows, sorted by task then descending F1-macro.
    """
    if not RESULTS_JSON.exists():
        log.warning("No experiment log yet — nothing to compare.")
        return []

    records = json.loads(RESULTS_JSON.read_text())
    rows = []
    for r in records:
        rows.append({c: r.get(c, "") for c in TABLE_COLUMNS})
    rows.sort(key=lambda r: (r["task"], -float(r["f1_macro"] or 0)))

    import csv
    with open(COMPARISON_CSV, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=TABLE_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    log.info("Wrote %s (%d rows)", COMPARISON_CSV.name, len(rows))
    return rows


def markdown_table(rows: list[dict]) -> str:
    """Render the comparison rows as a Markdown table for the report."""
    if not rows:
        return "_no results yet_"
    head = ("| Model | Task | Train n | Time (s) | Accuracy | Prec-macro | "
            "Rec-macro | F1-macro | DR | FAR | ROC-AUC | PR-AUC |")
    sep = "|" + "---|" * 12
    lines = [head, sep]
    for r in rows:
        def f(k, nd=4):
            v = r.get(k, "")
            return f"{float(v):.{nd}f}" if v not in ("", None) else "—"
        lines.append(
            f"| {r['model']} | {r['task']} | "
            f"{int(r['n_train']):,} | {f('train_time_s', 1)} | "
            f"{f('accuracy')} | {f('precision_macro')} | {f('recall_macro')} "
            f"| **{f('f1_macro')}** | {f('detection_rate')} | "
            f"{f('false_alarm_rate', 5)} | {f('roc_auc_attack')} | "
            f"{f('pr_auc_attack')} |"
        )
    return "\n".join(lines)


def per_class_markdown(record: dict, class_names: list[str]) -> str:
    """Render one model's per-class precision/recall/F1 as Markdown."""
    pc = record.get("per_class", {})
    lines = ["| Class | Precision | Recall | F1 | Support |",
             "|---|---|---|---|---|"]
    for name in class_names:
        d = pc.get(name)
        if not d:
            continue
        lines.append(f"| {name} | {d['precision']:.4f} | {d['recall']:.4f} "
                     f"| {d['f1-score']:.4f} | {int(d['support']):,} |")
    return "\n".join(lines)


if __name__ == "__main__":
    rows = build_comparison_table()
    print(markdown_table(rows))
