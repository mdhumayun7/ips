#!/usr/bin/env python
"""
Single-flow prediction with an explanation — the live demo for the viva.

Takes one flow (from the test set by index, or from a CSV row), runs it
through the deployed pipeline exactly as an inline IPS would, and prints
the enforcement decision together with the SHAP attributions that produced
it.

    python predict.py --index 12345
    python predict.py --index 12345 --task binary
    python predict.py --random-attack          # pick a random attack flow

Example output
--------------
    ── IPS-ML decision ─────────────────────────────────────────
    flow            : test index 12345  (true class: DoS Hulk)
    predicted       : DoS Hulk
    confidence      : 0.998
    P(attack)       : 0.999
    action          : BLOCK        severity: CRITICAL
    latency         : 0.412 ms
    firewall rule   : iptables -A INPUT -s <src> -j DROP

    why:
      Classified as DoS Hulk with confidence 1.00. Main contributing
      features: Flow IAT Max (+2.113), Bwd Packet Length Std (-1.204), ...
"""

from __future__ import annotations

import argparse
import time

import numpy as np

from src.data.preprocessor import load_matrices
from src.models.base_model import BaseModel
from src.prevention.action_engine import ActionEngine
from src.utils.config import CLASS_NAMES, MODELS_DIR
from src.utils.logger import get_logger

log = get_logger(__name__)

BINARY_NAMES = ["BENIGN", "ATTACK"]


def main() -> None:
    ap = argparse.ArgumentParser(description="Explain one flow's decision")
    ap.add_argument("--index", type=int, default=None,
                    help="row index in the test set")
    ap.add_argument("--random-attack", action="store_true")
    ap.add_argument("--task", choices=["binary", "multiclass"],
                    default="multiclass")
    ap.add_argument("--model", default="xgboost")
    ap.add_argument("--threshold", type=float, default=0.90)
    ap.add_argument("--top-k", type=int, default=5)
    args = ap.parse_args()

    _, _, Xte, yte, feats = load_matrices()
    names = BINARY_NAMES if args.task == "binary" else list(CLASS_NAMES)
    y_task = (yte != 0).astype(np.int8) if args.task == "binary" else yte

    if args.random_attack:
        rng = np.random.default_rng()
        idx = int(rng.choice(np.flatnonzero(y_task != 0)))
    elif args.index is not None:
        idx = args.index
    else:
        idx = 0

    ckpt = MODELS_DIR / f"{args.task}_{args.model}.pkl"
    if not ckpt.exists():
        raise SystemExit(f"No trained model at {ckpt}. Run train.py first.")
    model = BaseModel.load(ckpt)

    x = np.asarray(Xte[idx: idx + 1], dtype=np.float32)

    t0 = time.perf_counter()
    proba = model.predict_proba(x)[0]
    latency_ms = (time.perf_counter() - t0) * 1000

    # Local explanation (tree models only).
    attributions: list[tuple[str, float]] = []
    try:
        from src.explainability.shap_explainer import ShapExplainer
        expl = ShapExplainer(model.model, feats)
        attributions = expl.explain_flow(x, top_k=args.top_k)
        sentence = ShapExplainer.to_sentence(
            names[int(np.argmax(proba))], float(proba.max()), attributions)
    except Exception as exc:                              # noqa: BLE001
        sentence = f"(explanation unavailable: {exc})"

    engine = ActionEngine(block_threshold=args.threshold, class_names=names)
    decision = engine.decide_one(proba, flow_id=idx,
                                 top_features=attributions)
    engine.write_audit([decision])

    rule = ActionEngine.firewall_rule("<src-ip>", decision.action)

    print("\n── IPS-ML decision " + "─" * 46)
    print(f"flow            : test index {idx}  "
          f"(true class: {names[int(y_task[idx])]})")
    print(f"predicted       : {decision.predicted_class}")
    print(f"confidence      : {decision.confidence:.3f}")
    print(f"P(attack)       : {decision.p_attack:.3f}")
    print(f"action          : {decision.action:<12s} "
          f"severity: {decision.severity}")
    print(f"latency         : {latency_ms:.3f} ms")
    if rule:
        print(f"firewall rule   : {rule}   (simulated — not executed)")
    print(f"\nwhy:\n  {sentence}\n")
    print(f"appended to reports/decision_log.jsonl")


if __name__ == "__main__":
    main()
