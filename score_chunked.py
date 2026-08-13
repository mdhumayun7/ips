#!/usr/bin/env python
"""
Chunked, resumable scoring for models with expensive inference.

A kernel SVM with 15 classes uses one-vs-one, i.e. 105 binary classifiers,
each evaluating the RBF kernel against thousands of support vectors. Scoring
750k test flows can take longer than a single execution window allows.

Rather than shrink the test set — which would make that model's numbers
incomparable with every other row of the results table — this script scores
a slice at a time, caches each slice, and merges when all slices exist.
Every model is therefore evaluated on the identical full test set.

    python score_chunked.py --model svc_rbf --task multiclass --chunk 0
    python score_chunked.py --model svc_rbf --task multiclass --chunk 1
    ...
    python score_chunked.py --model svc_rbf --task multiclass --merge
"""

from __future__ import annotations

import argparse

import numpy as np

from src.data.preprocessor import load_matrices
from src.evaluation.evaluator import evaluate_model, save_predictions
from src.models.base_model import BaseModel
from src.utils.config import CLASS_NAMES, MODELS_DIR, PROC_DIR
from src.utils.logger import Timer, get_logger

log = get_logger(__name__)

CHUNK_DIR = PROC_DIR / "score_chunks"
CHUNK_DIR.mkdir(parents=True, exist_ok=True)
BINARY_NAMES = ["BENIGN", "ATTACK"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--task", default="multiclass")
    ap.add_argument("--chunk", type=int)
    ap.add_argument("--size", type=int, default=250_000)
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()

    _, _, Xte, yte, _ = load_matrices()
    n = len(Xte)
    n_chunks = (n + args.size - 1) // args.size
    names = BINARY_NAMES if args.task == "binary" else list(CLASS_NAMES)
    y_task = (yte != 0).astype(np.int8) if args.task == "binary" else yte

    stem = f"{args.task}_{args.model}"

    if args.merge:
        parts = []
        for i in range(n_chunks):
            p = CHUNK_DIR / f"{stem}_{i}.npy"
            if not p.exists():
                raise SystemExit(f"Missing chunk {i} — run --chunk {i} first")
            parts.append(np.load(p))
        proba = np.vstack(parts)
        assert len(proba) == n, f"merged {len(proba)} rows, expected {n}"
        pred = np.argmax(proba, axis=1).astype(np.int8)
        save_predictions(args.model, args.task, pred, proba)

        m = BaseModel.load(MODELS_DIR / f"{stem}.pkl")
        evaluate_model(args.model, args.task, y_task, pred, proba, names,
                       n_train=m.n_train, train_time_s=m.train_time_s)
        log.info("Merged %d chunks and evaluated on the full test set", n_chunks)
        return

    i = args.chunk
    out = CHUNK_DIR / f"{stem}_{i}.npy"
    if out.exists():
        log.info("chunk %d already scored", i)
        return
    lo, hi = i * args.size, min((i + 1) * args.size, n)
    model = BaseModel.load(MODELS_DIR / f"{stem}.pkl")
    with Timer(f"scoring rows {lo:,}–{hi:,}", log):
        proba = model.predict_proba(np.asarray(Xte[lo:hi], np.float32))
    np.save(out, proba.astype(np.float32))
    log.info("chunk %d/%d done", i + 1, n_chunks)


if __name__ == "__main__":
    main()
