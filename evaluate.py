#!/usr/bin/env python
"""
Evaluation, figures, SHAP and prevention-engine simulation.

Runs entirely from artefacts already on disk — saved predictions,
probabilities and model checkpoints — so it can be rerun freely without
retraining anything.

Produces
--------
    reports/model_comparison.csv        headline table
    reports/RESULTS.md                  full write-up with every number
    reports/figures/*.png               the 10-figure visualization suite
    reports/shap/global_importance.json global SHAP ranking
    reports/decision_log.jsonl          audit trail from the action engine
    reports/latency.json                inline latency benchmark

Usage
-----
    python evaluate.py --task multiclass
    python evaluate.py --task multiclass --skip-shap    # much faster
"""

from __future__ import annotations

import argparse
import json

import numpy as np

from src.data.preprocessor import load_matrices
from src.evaluation.evaluator import (
    RESULTS_JSON,
    build_comparison_table,
    load_predictions,
    markdown_table,
    per_class_markdown,
)
from src.evaluation.metrics import best_threshold_under_far, threshold_sweep
from src.models.base_model import BaseModel
from src.prevention.action_engine import ActionEngine, benchmark_latency
from src.utils.config import (
    CLASS_NAMES,
    DEFAULT_CONFIDENCE_THRESHOLD,
    MAX_FALSE_ALARM_RATE,
    MODELS_DIR,
    REPORTS_DIR,
)
from src.utils.logger import Timer, get_logger
from src.visualization import plots

log = get_logger(__name__)

BINARY_NAMES = ["BENIGN", "ATTACK"]


def _records(task: str) -> list[dict]:
    if not RESULTS_JSON.exists():
        return []
    return [r for r in json.loads(RESULTS_JSON.read_text())
            if r.get("task") == task]


def make_figures(task: str, Xte, yte, class_names: list[str]) -> None:
    """Generate the full visualization suite for one task."""
    recs = _records(task)
    if not recs:
        log.warning("No results for task %s — run train.py first", task)
        return

    # 1. class distribution (from the split metadata)
    from src.utils.config import PROC_DIR
    split_meta = json.loads((PROC_DIR / "split_meta.json").read_text())
    plots.plot_class_distribution(split_meta["test_class_counts"],
                                  name=f"01_class_distribution_{task}.png")

    # 3. confusion matrices for every model
    for r in recs:
        plots.plot_confusion(np.array(r["confusion_matrix"]), class_names,
                             r["model"],
                             name=f"03_confusion_{task}_{r['model']}.png")

    # 4/5. ROC + PR curves
    curves = {}
    for r in recs:
        _, proba = load_predictions(r["model"], task)
        if proba is not None:
            curves[r["model"]] = (1.0 - proba[:, 0], None)
    if curves:
        yt_bin = (yte != 0).astype(int)
        plots.plot_roc_pr(curves, yt_bin,
                          name_roc=f"04_roc_curves_{task}.png",
                          name_pr=f"05_pr_curves_{task}.png")

    # 6. feature importances from the tree models
    _, _, _, _, feats = load_matrices()
    for name in ("xgboost", "random_forest"):
        ck = MODELS_DIR / f"{task}_{name}.pkl"
        if ck.exists():
            m = BaseModel.load(ck)
            imp = getattr(m.model, "feature_importances_", None)
            if imp is not None:
                plots.plot_feature_importance(
                    np.asarray(imp), feats, name,
                    name=f"06_feature_importance_{task}_{name}.png")

    # 8. model comparison
    plots.plot_model_comparison(
        sorted(recs, key=lambda r: -r["f1_macro"]),
        name=f"08_model_comparison_{task}.png")

    # 9. threshold sweep for the best model
    best = max(recs, key=lambda r: r["f1_macro"])
    if "threshold_sweep" in best:
        plots.plot_threshold_sweep(best["threshold_sweep"],
                                   MAX_FALSE_ALARM_RATE, best["model"],
                                   name=f"09_threshold_sweep_{task}.png")

    # 2. correlation heatmap (task-independent, generate once)
    from src.utils.config import FIGURES_DIR
    if not (FIGURES_DIR / "02_feature_correlation.png").exists():
        plots.plot_correlation(Xte, feats)


def run_prevention(task: str, yte, class_names: list[str]) -> dict:
    """Simulate the prevention engine over the whole test set."""
    best = max(_records(task), key=lambda r: r["f1_macro"])
    _, proba = load_predictions(best["model"], task)
    if proba is None:
        log.warning("No probabilities for %s — skipping prevention engine",
                    best["model"])
        return {}

    # Two different thresholds, and conflating them is a real modelling
    # error worth stating explicitly:
    #   * allow_threshold acts on P(attack) — it is the detection operating
    #     point chosen against the false-alarm budget (Module 8C);
    #   * block_threshold acts on the confidence of the predicted class — it
    #     decides whether the system is sure enough to enforce at all.
    # A flow can be confidently an attack (high P(attack)) while the model is
    # unsure *which* attack; that flow should be reviewed, not silently
    # actioned under the wrong policy.
    op = best.get("operating_point", {})
    allow_threshold = op.get("threshold", 0.50)

    engine = ActionEngine(block_threshold=DEFAULT_CONFIDENCE_THRESHOLD,
                          allow_threshold=allow_threshold,
                          class_names=class_names)
    actions = engine.decide_batch(proba)
    summary = engine.summary(total=len(proba))

    # What did the engine do to actual attacks vs actual benign traffic?
    attack = yte != 0
    blocked = np.isin(actions, ["BLOCK", "ALERT"])
    summary["attack_flows_blocked_or_alerted"] = float(
        blocked[attack].mean()) if attack.any() else 0.0
    summary["benign_flows_blocked_or_alerted"] = float(
        blocked[~attack].mean()) if (~attack).any() else 0.0
    summary["attack_flows_sent_to_review"] = float(
        (actions[attack] == "UNCERTAIN").mean()) if attack.any() else 0.0
    summary["attack_flows_allowed_through"] = float(
        (actions[attack] == "ALLOW").mean()) if attack.any() else 0.0
    summary["model"] = best["model"]

    # Audit log sample: 200 decisions, biased towards attacks so the log is
    # actually informative rather than 200 identical ALLOW records.
    rng = np.random.default_rng(0)
    atk_idx = np.flatnonzero(attack)
    ben_idx = np.flatnonzero(~attack)
    sample = np.concatenate([
        rng.choice(atk_idx, min(150, len(atk_idx)), replace=False),
        rng.choice(ben_idx, min(50, len(ben_idx)), replace=False)])
    decisions = [engine.decide_one(proba[i], flow_id=int(i)) for i in sample]
    engine.write_audit(decisions)

    (REPORTS_DIR / f"prevention_summary_{task}.json").write_text(
        json.dumps(summary, indent=2))
    plots.plot_action_distribution(
        summary, name=f"10_action_distribution_{task}.png")
    log.info("Prevention engine: %s", summary["counts"])
    return summary


def run_shap(task: str, Xte, feats: list[str]) -> list[tuple[str, float]]:
    """Global + local SHAP for the primary tree model."""
    ck = MODELS_DIR / f"{task}_xgboost.pkl"
    if not ck.exists():
        log.warning("No XGBoost checkpoint for %s — skipping SHAP", task)
        return []
    from src.explainability.shap_explainer import ShapExplainer, plot_summary

    m = BaseModel.load(ck)
    expl = ShapExplainer(m.model, feats)
    with Timer("global SHAP", log):
        ranking = expl.global_importance(Xte)
    try:
        plot_summary(m.model, Xte, feats,
                     out_path=None if task == "multiclass" else None)
    except Exception as exc:                             # noqa: BLE001
        log.warning("SHAP summary plot failed (non-fatal): %s", exc)
    return ranking


def run_latency(task: str, Xte) -> dict:
    """Benchmark inline inference latency for the primary model."""
    ck = MODELS_DIR / f"{task}_xgboost.pkl"
    if not ck.exists():
        return {}
    m = BaseModel.load(ck)
    out = benchmark_latency(m, Xte)
    (REPORTS_DIR / f"latency_{task}.json").write_text(json.dumps(out, indent=2))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", choices=["binary", "multiclass", "both"],
                    default="both")
    ap.add_argument("--skip-shap", action="store_true")
    ap.add_argument("--skip-latency", action="store_true")
    args = ap.parse_args()

    tasks = ["binary", "multiclass"] if args.task == "both" else [args.task]
    _, _, Xte, yte_full, feats = load_matrices()

    for task in tasks:
        names = BINARY_NAMES if task == "binary" else list(CLASS_NAMES)
        yte = (yte_full != 0).astype(np.int8) if task == "binary" else yte_full

        make_figures(task, Xte, yte, names)
        run_prevention(task, yte, names)
        if not args.skip_shap:
            run_shap(task, Xte, feats)
        if not args.skip_latency:
            run_latency(task, Xte)

    rows = build_comparison_table()
    print("\n" + markdown_table(rows) + "\n")


if __name__ == "__main__":
    main()
