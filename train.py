#!/usr/bin/env python
"""
Training orchestrator for IPS-ML.

Each model is trained, saved, scored on the test set, and evaluated in one
independent step. Steps are resumable: rerunning skips any model whose
artefacts already exist, so training can be spread across sessions or
interrupted without losing work.

Examples
--------
    # everything, both tasks
    python train.py --task both

    # just the primary model, multiclass
    python train.py --task multiclass --models xgboost

    # heavy models on a documented subsample
    python train.py --task multiclass --models svc_rbf mlp

    # rebuild the ensemble from already-saved member probabilities
    python train.py --task multiclass --ensemble-only

Design notes
------------
* SMOTE is applied to the TRAINING SET ONLY, after the split and after
  scaling. Applying it before the split would place synthetic copies of test
  rows into training — the classic leakage that inflates IDS results.
* Models whose training cost is super-linear (RBF-SVM, MLP) are trained on a
  stratified subsample. Every model is evaluated on the FULL test set, and
  ``n_train`` is reported in the comparison table so the reader can see
  exactly what each number was produced from.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from src.data.feature_engineer import smote_balance
from src.data.preprocessor import load_matrices
from src.evaluation.evaluator import (
    build_comparison_table,
    evaluate_model,
    markdown_table,
    save_predictions,
)
from src.models import model_zoo
from src.models.base_model import BaseModel
from src.utils.config import CLASS_NAMES, MODELS_DIR, RANDOM_SEED
from src.utils.logger import Timer, get_logger

log = get_logger(__name__)

ALL_MODELS = list(model_zoo.MODEL_REGISTRY)
BINARY_NAMES = ["BENIGN", "ATTACK"]


def stratified_subsample(y: np.ndarray, n: int,
                         seed: int = RANDOM_SEED) -> np.ndarray:
    """Indices of a stratified subsample of size ~n.

    Every class keeps at least ``min(class_count, 2)`` samples so that no
    class is silently dropped from training — losing a class entirely would
    make the model structurally incapable of ever predicting it.
    """
    rng = np.random.default_rng(seed)
    classes, counts = np.unique(y, return_counts=True)
    frac = min(1.0, n / len(y))
    picks = []
    for c, cnt in zip(classes, counts):
        idx = np.flatnonzero(y == c)
        k = max(min(cnt, 2), int(round(cnt * frac)))
        picks.append(rng.choice(idx, size=min(k, cnt), replace=False))
    out = np.sort(np.concatenate(picks))
    log.info("Stratified subsample: %s → %s rows", f"{len(y):,}",
             f"{len(out):,}")
    return out


def load_task(task: str):
    """Load matrices and map labels for the requested task.

    Args:
        task: ``"binary"`` (BENIGN vs ATTACK) or ``"multiclass"`` (15 class).

    Returns:
        ``(X_train, y_train, X_test, y_test, feature_names, class_names)``
    """
    Xtr, ytr, Xte, yte, feats = load_matrices()
    if task == "binary":
        ytr = (ytr != 0).astype(np.int8)
        yte = (yte != 0).astype(np.int8)
        names = BINARY_NAMES
    else:
        names = list(CLASS_NAMES)
    log.info("Task=%s | train %s x %d | test %s | classes %d",
             task, f"{Xtr.shape[0]:,}", Xtr.shape[1], f"{Xte.shape[0]:,}",
             len(names))
    return Xtr, ytr, Xte, yte, feats, names


def train_one(model_name: str, task: str, Xtr, ytr, Xte, yte,
              class_names: list[str], use_smote: bool,
              train_cap: int | None, resume: bool) -> BaseModel | None:
    """Train, save, score and evaluate a single model.

    Returns:
        The fitted model, or None if it was skipped because artefacts exist.
    """
    ckpt = MODELS_DIR / f"{task}_{model_name}.pkl"
    if resume and ckpt.exists():
        log.info("%s (%s) already trained — loading checkpoint",
                 model_name, task)
        return BaseModel.load(ckpt)

    # A model with its own cost-driven cap (RBF-SVM, MLP) keeps the tighter
    # of the two limits — a global --train-cap must never *raise* it.
    caps = [c for c in (train_cap, model_zoo.SUBSAMPLED.get(model_name))
            if c]
    cap = min(caps) if caps else None
    if cap and cap < len(ytr):
        idx = stratified_subsample(ytr, cap)
        Xfit, yfit = np.asarray(Xtr[idx], np.float32), ytr[idx]
    else:
        Xfit, yfit = np.asarray(Xtr, np.float32), np.asarray(ytr)

    if use_smote:
        with Timer(f"SMOTE for {model_name}", log):
            Xfit, yfit = smote_balance(Xfit, yfit)

    model = model_zoo.build(model_name)
    with Timer(f"training {model_name} ({task}) on {len(yfit):,} rows", log):
        model.train(Xfit, yfit)
    del Xfit, yfit

    model.save(ckpt)

    with Timer(f"scoring {model_name} on {len(yte):,} test flows", log):
        proba = model.predict_in_batches(Xte, proba=True)
        pred = np.argmax(proba, axis=1).astype(np.int8)
    save_predictions(model_name, task, pred, proba)

    evaluate_model(model_name, task, yte, pred, proba, class_names,
                   n_train=model.n_train, train_time_s=model.train_time_s)
    return model


def build_ensemble(task: str, yte: np.ndarray, class_names: list[str],
                   members: tuple[str, ...] = model_zoo.ENSEMBLE_MEMBERS
                   ) -> None:
    """Soft-vote the saved member probabilities — no refitting.

    Averaging stored probabilities is mathematically identical to a
    ``VotingClassifier(voting='soft')`` over the same fitted estimators, and
    costs seconds instead of retraining three models.
    """
    from src.evaluation.evaluator import load_predictions

    probas, used = [], []
    for m in members:
        try:
            _, p = load_predictions(m, task)
        except FileNotFoundError:
            log.warning("Ensemble: %s has no saved probabilities — skipping", m)
            continue
        if p is None:
            continue
        probas.append(p)
        used.append(m)

    if len(probas) < 2:
        log.warning("Ensemble needs >= 2 members with probabilities; got %d",
                    len(probas))
        return

    avg = np.mean(probas, axis=0)
    pred = np.argmax(avg, axis=1).astype(np.int8)
    save_predictions("ensemble", task, pred, avg)

    total_time = 0.0
    for m in used:
        ck = MODELS_DIR / f"{task}_{m}.pkl"
        if ck.exists():
            total_time += BaseModel.load(ck).train_time_s

    log.info("Ensemble members: %s", ", ".join(used))
    evaluate_model("ensemble", task, yte, pred, avg, class_names,
                   n_train=0, train_time_s=total_time)

    (MODELS_DIR / f"{task}_ensemble_meta.json").write_text(
        json.dumps({"members": used, "voting": "soft",
                    "weights": [1 / len(used)] * len(used)}, indent=2))


def run_task(task: str, models: list[str], use_smote: bool,
             train_cap: int | None, resume: bool,
             ensemble_only: bool) -> None:
    """Run the full training sweep for one task."""
    Xtr, ytr, Xte, yte, feats, names = load_task(task)

    if not ensemble_only:
        for m in models:
            try:
                train_one(m, task, Xtr, ytr, Xte, yte, names, use_smote,
                          train_cap, resume)
            except Exception as exc:                     # noqa: BLE001
                log.exception("Model %s failed on task %s: %s", m, task, exc)

    build_ensemble(task, yte, names)


def main() -> None:
    ap = argparse.ArgumentParser(description="Train IPS-ML detectors")
    ap.add_argument("--task", choices=["binary", "multiclass", "both"],
                    default="both")
    ap.add_argument("--models", nargs="*", default=ALL_MODELS,
                    help=f"subset of {ALL_MODELS}")
    ap.add_argument("--smote", action="store_true",
                    help="apply SMOTE to the training set (train only)")
    ap.add_argument("--train-cap", type=int, default=None,
                    help="cap training rows (stratified) for every model")
    ap.add_argument("--resume", action="store_true", default=True,
                    help="skip models that already have a checkpoint")
    ap.add_argument("--no-resume", dest="resume", action="store_false")
    ap.add_argument("--ensemble-only", action="store_true")
    args = ap.parse_args()

    tasks = ["binary", "multiclass"] if args.task == "both" else [args.task]
    for t in tasks:
        run_task(t, args.models, args.smote, args.train_cap, args.resume,
                 args.ensemble_only)

    rows = build_comparison_table()
    print("\n" + markdown_table(rows) + "\n")


if __name__ == "__main__":
    main()
