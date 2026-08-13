"""
Confidence-aware prevention engine (Charter Modules 6C–6E).

This module is what makes the project an IPS rather than an IDS, and it is
research contribution #1: the detector does not simply take ``argmax`` and
act on it. It has three outcomes, not two.

    P(attack) < allow_threshold            -> ALLOW      (auto)
    allow_threshold <= conf < block_thresh -> UNCERTAIN   (human review)
    conf >= block_threshold                -> BLOCK/ALERT (auto, per policy)

Why the middle band matters
---------------------------
An inline IPS that acts on every prediction converts every model error into
an operational event: a false positive becomes a dropped customer
connection. Most published IDS work implicitly assumes a two-way decision
because it is evaluated as a classifier, not as a control system. Declining
to decide — and routing that flow to an analyst queue instead — bounds the
damage of the model's least reliable predictions at the cost of a small
review workload, which we measure and report.

Every decision is written to an append-only audit log with the SHAP
attributions that drove it, so a security analyst can answer "why was this
blocked?" without access to the model.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from src.utils.config import (
    ACTION_POLICY,
    CLASS_NAMES,
    DEFAULT_CONFIDENCE_THRESHOLD,
    REPORTS_DIR,
)
from src.utils.logger import get_logger

log = get_logger(__name__)

AUDIT_LOG = REPORTS_DIR / "decision_log.jsonl"

# Severity attached to each action, for SIEM integration.
SEVERITY = {"ALLOW": "INFO", "ALERT": "WARNING",
            "UNCERTAIN": "WARNING", "BLOCK": "CRITICAL"}


@dataclass
class Decision:
    """One enforcement decision, as written to the audit log."""

    flow_id: int
    predicted_class: str
    confidence: float
    p_attack: float
    action: str
    severity: str
    reason: str
    top_features: list[tuple[str, float]] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

    def to_json(self) -> str:
        return json.dumps(asdict(self))


class ActionEngine:
    """Maps model output to an enforcement action.

    Args:
        block_threshold: Minimum confidence in an attack class required to
            act automatically. Below it the flow is UNCERTAIN.
        allow_threshold: Maximum P(attack) below which a flow is allowed
            without review.
        class_names: Class id → name mapping.
        policy: Class name → action ("ALLOW" / "ALERT" / "BLOCK").
        audit_path: Where to append the decision log.
    """

    def __init__(
        self,
        block_threshold: float = DEFAULT_CONFIDENCE_THRESHOLD,
        allow_threshold: float = 0.50,
        class_names: Sequence[str] = CLASS_NAMES,
        policy: dict[str, str] | None = None,
        audit_path: Path = AUDIT_LOG,
    ) -> None:
        self.block_threshold = block_threshold
        self.allow_threshold = allow_threshold
        self.class_names = list(class_names)
        self.policy = policy or dict(ACTION_POLICY)
        self.audit_path = Path(audit_path)
        self.counters: dict[str, int] = {
            "ALLOW": 0, "ALERT": 0, "BLOCK": 0, "UNCERTAIN": 0}

    # ── core decision logic ─────────────────────────────────────────────────
    def decide_one(self, proba: np.ndarray, flow_id: int = -1,
                   top_features: list[tuple[str, float]] | None = None
                   ) -> Decision:
        """Decide the action for a single flow.

        Args:
            proba: Class probabilities for one flow, shape (n_classes,).
            flow_id: Identifier written to the audit log.
            top_features: Optional SHAP attributions [(name, value), ...].

        Returns:
            The :class:`Decision`.
        """
        cls_id = int(np.argmax(proba))
        conf = float(proba[cls_id])
        p_attack = float(1.0 - proba[0])
        name = self.class_names[cls_id]

        if cls_id == 0 and p_attack < self.allow_threshold:
            action, reason = "ALLOW", "benign with high confidence"
        elif conf < self.block_threshold:
            action = "UNCERTAIN"
            reason = (f"top-class confidence {conf:.3f} below block "
                      f"threshold {self.block_threshold:.2f} — human review")
        else:
            action = self.policy.get(name, "ALERT")
            reason = f"{name} predicted with confidence {conf:.3f}"

        self.counters[action] = self.counters.get(action, 0) + 1
        return Decision(
            flow_id=flow_id, predicted_class=name, confidence=conf,
            p_attack=p_attack, action=action,
            severity=SEVERITY.get(action, "INFO"), reason=reason,
            top_features=top_features or [],
        )

    def decide_batch(self, proba: np.ndarray) -> np.ndarray:
        """Vectorised action assignment for a batch of flows.

        Args:
            proba: Probabilities, shape (n, n_classes).

        Returns:
            Array of action strings, shape (n,).
        """
        cls_id = proba.argmax(axis=1)
        conf = proba.max(axis=1)
        p_attack = 1.0 - proba[:, 0]

        actions = np.empty(len(proba), dtype=object)
        actions[:] = "UNCERTAIN"

        allow = (cls_id == 0) & (p_attack < self.allow_threshold)
        actions[allow] = "ALLOW"

        confident = (~allow) & (conf >= self.block_threshold)
        policy_by_id = np.array(
            [self.policy.get(n, "ALERT") for n in self.class_names],
            dtype=object)
        actions[confident] = policy_by_id[cls_id[confident]]

        for a, c in zip(*np.unique(actions, return_counts=True)):
            self.counters[a] = self.counters.get(a, 0) + int(c)
        return actions

    # ── audit trail ─────────────────────────────────────────────────────────
    def write_audit(self, decisions: Sequence[Decision]) -> None:
        """Append decisions to the JSONL audit log (append-only by design)."""
        self.audit_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.audit_path, "a", encoding="utf-8") as fh:
            for d in decisions:
                fh.write(d.to_json() + "\n")

    # ── enforcement (simulated) ─────────────────────────────────────────────
    @staticmethod
    def firewall_rule(src_ip: str, action: str) -> str | None:
        """Return the iptables rule an enforcement action would install.

        SIMULATION ONLY. This function returns a string; it never executes
        anything. Automatically shelling out to iptables from a model's
        output is exactly how a false positive becomes an outage, and it is
        out of scope for an academic project on public benchmark data.
        """
        if action == "BLOCK":
            return f"iptables -A INPUT -s {src_ip} -j DROP"
        if action == "ALERT":
            return (f"iptables -A INPUT -s {src_ip} -m limit "
                    f"--limit 10/min -j ACCEPT")
        return None

    def summary(self, total: int | None = None) -> dict[str, Any]:
        """Action counts plus the analyst review load implied by UNCERTAIN."""
        n = total or sum(self.counters.values())
        return {
            "counts": dict(self.counters),
            "fractions": {k: (v / n if n else 0.0)
                          for k, v in self.counters.items()},
            "review_load_fraction": (self.counters.get("UNCERTAIN", 0) / n
                                     if n else 0.0),
            "block_threshold": self.block_threshold,
            "allow_threshold": self.allow_threshold,
        }


# ── latency benchmark (Charter Module 11B) ──────────────────────────────────
def benchmark_latency(model, X: np.ndarray, n_samples: int = 2_000,
                      warmup: int = 100) -> dict:
    """Measure per-flow inference latency for the inline latency budget.

    Measures single-sample inference — the realistic inline case, where a
    flow must be judged as it arrives and cannot wait to be batched.
    Batched throughput is measured separately because it is the relevant
    number for offline analysis of captured traffic.

    Args:
        model: Any object with ``predict_proba``.
        X: Feature matrix to sample from.
        n_samples: Number of single-sample inferences to time.
        warmup: Untimed calls first, so lazy allocations and JIT warmup do
            not contaminate the measurement.

    Returns:
        Dict of latency statistics in milliseconds plus batch throughput.
    """
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(X), n_samples + warmup)
    rows = np.asarray(X[np.sort(idx)], dtype=np.float32)

    for i in range(warmup):
        model.predict_proba(rows[i:i + 1])

    times = np.empty(n_samples)
    for i in range(n_samples):
        r = rows[warmup + i:warmup + i + 1]
        t0 = time.perf_counter()
        model.predict_proba(r)
        times[i] = (time.perf_counter() - t0) * 1000.0

    batch = np.asarray(X[:100_000], dtype=np.float32)
    t0 = time.perf_counter()
    model.predict_proba(batch)
    batch_s = time.perf_counter() - t0

    out = {
        "n_samples": n_samples,
        "mean_ms": float(times.mean()),
        "median_ms": float(np.median(times)),
        "p95_ms": float(np.percentile(times, 95)),
        "p99_ms": float(np.percentile(times, 99)),
        "max_ms": float(times.max()),
        "batch_throughput_flows_per_s": float(len(batch) / batch_s),
        "meets_1ms_budget": bool(np.percentile(times, 99) < 1.0),
    }
    log.info("Latency: median %.3f ms, p99 %.3f ms, batch %s flows/s",
             out["median_ms"], out["p99_ms"],
             f"{out['batch_throughput_flows_per_s']:,.0f}")
    return out
