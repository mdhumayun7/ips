#!/usr/bin/env python
"""
Single entry point — runs the whole IPS-ML pipeline end to end.

    python main.py                    # everything, default settings
    python main.py --quick            # 300k-row training cap, no SHAP
    python main.py --from preprocess  # resume from a later stage

Stages, in order:
    1. build      raw CSVs → clean deduplicated memmap
    2. preprocess split → feature selection → scaling (train-only)
    3. train      6 detectors + soft-voting ensemble, both tasks
    4. evaluate   metrics, figures, SHAP, prevention engine, latency
    5. report     reports/RESULTS.md

Every stage is idempotent and resumable: rerunning skips completed work
unless ``--force`` is given.
"""

from __future__ import annotations

import argparse
import sys
import time

from src.utils.logger import get_logger

log = get_logger(__name__)

STAGES = ["build", "preprocess", "train", "evaluate", "report"]


def stage_build(force: bool) -> None:
    from src.data.loader import clean_file, merge_parts
    from src.utils.config import CICIDS_FILES
    for i in range(len(CICIDS_FILES)):
        clean_file(i, force=force)
    merge_parts(force=force)


def stage_preprocess(force: bool) -> None:
    from src.data.preprocessor import X_TRAIN_S, run
    if X_TRAIN_S.exists() and not force:
        log.info("Scaled matrices already exist — skipping preprocessing.")
        return
    run()


def stage_train(quick: bool, smote: bool) -> None:
    import train
    cap = 300_000 if quick else None
    for task in ("binary", "multiclass"):
        train.run_task(task, list(train.ALL_MODELS), use_smote=smote,
                       train_cap=cap, resume=True, ensemble_only=False)


def stage_evaluate(quick: bool) -> None:
    import numpy as np

    import evaluate as ev
    from src.data.preprocessor import load_matrices
    from src.utils.config import CLASS_NAMES

    _, _, Xte, yte_full, feats = load_matrices()
    for task in ("binary", "multiclass"):
        names = ev.BINARY_NAMES if task == "binary" else list(CLASS_NAMES)
        yte = (yte_full != 0).astype(np.int8) if task == "binary" else yte_full
        ev.make_figures(task, Xte, yte, names)
        ev.run_prevention(task, yte, names)
        if not quick:
            ev.run_shap(task, Xte, feats)
        ev.run_latency(task, Xte)


def stage_report(_: bool = False) -> None:
    from src.utils.report_builder import build_results_report
    build_results_report()


def main() -> None:
    ap = argparse.ArgumentParser(description="Run the IPS-ML pipeline")
    ap.add_argument("--from", dest="start", choices=STAGES, default="build")
    ap.add_argument("--only", choices=STAGES)
    ap.add_argument("--quick", action="store_true",
                    help="300k training cap and no SHAP — for smoke tests")
    ap.add_argument("--smote", action="store_true",
                    help="apply SMOTE to the training set")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    todo = ([args.only] if args.only
            else STAGES[STAGES.index(args.start):])

    t0 = time.perf_counter()
    for st in todo:
        log.info("=" * 70)
        log.info("STAGE: %s", st.upper())
        log.info("=" * 70)
        try:
            if st == "build":
                stage_build(args.force)
            elif st == "preprocess":
                stage_preprocess(args.force)
            elif st == "train":
                stage_train(args.quick, args.smote)
            elif st == "evaluate":
                stage_evaluate(args.quick)
            elif st == "report":
                stage_report()
        except Exception as exc:                          # noqa: BLE001
            log.exception("Stage %s failed: %s", st, exc)
            sys.exit(1)

    log.info("Pipeline finished in %.1f min", (time.perf_counter() - t0) / 60)


if __name__ == "__main__":
    main()
