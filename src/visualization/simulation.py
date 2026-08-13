"""
Live traffic simulation — renders an MP4 showing IPS-ML judging real flows.

Nothing in the video is staged. Every flow shown is a real row of the held-out
test set; the probabilities are the ensemble's saved predictions for that row;
the action is what the real ActionEngine returns; and the explanation is a real
TreeSHAP attribution computed for that flow.

    python -m src.visualization.simulation
    python -m src.visualization.simulation --n 260 --fps 12 --out demo.mp4

Layout
------
    left    : the wire — flows arriving, coloured by the action taken
    centre  : the flow under inspection — its features, the two thresholds
    right   : decision, SHAP reason, and a scrolling audit log
    bottom  : live counters, recomputed from the flows shown so far
"""

from __future__ import annotations

import argparse
import contextlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                                     # noqa: E402
import matplotlib.patches as mp                           # noqa: E402
import matplotlib.pyplot as plt                           # noqa: E402
import numpy as np                                        # noqa: E402
from matplotlib.animation import FFMpegWriter             # noqa: E402

from src.data.preprocessor import load_matrices           # noqa: E402
from src.evaluation.evaluator import load_predictions     # noqa: E402
from src.models.base_model import BaseModel               # noqa: E402
from src.prevention.action_engine import ActionEngine     # noqa: E402
from src.utils.config import (                            # noqa: E402
    CLASS_NAMES, DEFAULT_CONFIDENCE_THRESHOLD, MODELS_DIR, REPORTS_DIR,
)
from src.utils.logger import Timer, get_logger            # noqa: E402

log = get_logger(__name__)

# ── palette ────────────────────────────────────────────────────────────────
BG = "#0E1A33"
PANEL = "#16264A"
PANEL2 = "#1B2E57"
INK = "#E8EEF8"
MUTED = "#8FA3C4"
NAVY_LINE = "#2C4A7B"
GREEN = "#2FBF71"
AMBER = "#F2A900"
RED = "#E5544B"
GREY = "#9AA5B5"
BLUE = "#5B9BD5"

ACTION_COLOUR = {
    "ALLOW": GREEN, "ALERT": AMBER, "BLOCK": RED, "UNCERTAIN": GREY,
}


def _panel(ax, x, y, w, h, fc=PANEL, ec="#2A3E6B", lw=1.2, r=0.012):
    ax.add_patch(mp.FancyBboxPatch(
        (x, y), w, h, boxstyle=f"round,pad=0.004,rounding_size={r}",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=1))


def _title(ax, x, y, text, size=10.5, colour=MUTED):
    ax.text(x, y, text, fontsize=size, color=colour, fontweight="bold",
            va="center", zorder=4, family="DejaVu Sans")


def pick_flows(y_true, proba, n, seed=7):
    """Choose flows to show: mostly benign, but every action type represented.

    The real traffic mix is 83 % benign, which would make a short video almost
    entirely green. We keep benign dominant so the ratio stays honest, but
    oversample attacks so the viewer actually sees the engine work, and we say
    so on screen.
    """
    rng = np.random.default_rng(seed)
    attack = np.flatnonzero(y_true != 0)
    benign = np.flatnonzero(y_true == 0)

    n_atk = int(n * 0.45)
    n_ben = n - n_atk
    idx = np.concatenate([
        rng.choice(attack, min(n_atk, len(attack)), replace=False),
        rng.choice(benign, min(n_ben, len(benign)), replace=False),
    ])
    rng.shuffle(idx)
    return idx


def build(n_flows=240, fps=12, out_name="ips_ml_simulation.mp4",
          seed=7, hold=2, frame_dir=None, start=0, end=None) -> str:
    """Render the simulation video.

    Args:
        n_flows: How many real test flows to stream through the system.
        fps: Frames per second; each flow occupies 2 frames plus a hold.
        out_name: File written into reports/.
        seed: Sampling seed.

    Returns:
        Path to the written MP4.
    """
    Xtr, ytr, Xte, yte, feats = load_matrices()
    _, proba = load_predictions("ensemble", "multiclass")
    if proba is None:
        raise SystemExit("No saved ensemble probabilities — run train.py first")

    op = 0.38          # allow threshold: the FAR-budgeted operating point
    engine = ActionEngine(block_threshold=DEFAULT_CONFIDENCE_THRESHOLD,
                          allow_threshold=op, class_names=list(CLASS_NAMES))

    idx = pick_flows(yte, proba, n_flows, seed)
    P = proba[idx]
    Y = yte[idx]
    X = np.asarray(Xte[idx], dtype=np.float32)

    # Real SHAP attributions for exactly these flows.
    contribs = None
    try:
        from src.explainability.shap_explainer import ShapExplainer
        ck = MODELS_DIR / "multiclass_xgboost.pkl"
        if ck.exists():
            m = BaseModel.load(ck)
            expl = ShapExplainer(m.model, feats)
            with Timer(f"TreeSHAP for {len(X)} simulated flows", log):
                contribs = expl._contribs(X)
    except Exception as exc:                              # noqa: BLE001
        log.warning("SHAP unavailable for the simulation (%s)", exc)

    def shap_top(i, cls_id, k=3):
        if contribs is None:
            return []
        c = contribs[i]
        vals = c[:, cls_id] if c.ndim == 2 else c
        vals = np.asarray(vals).ravel()[:len(feats)]
        order = np.argsort(-np.abs(vals))[:k]
        return [(feats[j], float(vals[j])) for j in order]

    # ── figure scaffold ────────────────────────────────────────────────────
    fig = plt.figure(figsize=(16, 9), dpi=120)
    fig.patch.set_facecolor(BG)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.set_facecolor(BG)

    counters = {"ALLOW": 0, "ALERT": 0, "BLOCK": 0, "UNCERTAIN": 0}
    stats = {"atk": 0, "atk_stopped": 0, "atk_missed": 0,
             "ben": 0, "ben_hit": 0, "review": 0}
    trail: list[tuple[float, str]] = []       # (y position, action) on the wire
    audit: list[str] = []

    writer = FFMpegWriter(fps=fps, bitrate=4200, codec="libx264",
                          metadata={"title": "IPS-ML live simulation",
                                    "artist": "Md Humayun, SVNIT Surat"})
    out = REPORTS_DIR / out_name

    def draw_static():
        ax.text(0.035, 0.955, "IPS-ML  ·  ShieldNet", fontsize=23,
                color=INK, fontweight="bold", va="center")
        ax.text(0.035, 0.917, "live traffic simulation — real held-out flows, "
                "real model output, real enforcement decisions",
                fontsize=11, color=MUTED, va="center", style="italic")
        ax.text(0.965, 0.955, "Md Humayun  ·  M.Tech CSE (Information "
                "Security & Privacy)  ·  SVNIT Surat",
                fontsize=10, color=MUTED, va="center", ha="right")
        ax.text(0.965, 0.918, "soft-voting ensemble  ·  macro-F1 0.8814  ·  "
                "FAR 0.00135  ·  0.432 ms per flow",
                fontsize=10, color=BLUE, va="center", ha="right")

    fdir = Path(frame_dir) if frame_dir else None
    if fdir:
        fdir.mkdir(parents=True, exist_ok=True)
    lo = start
    hi = end if end is not None else len(idx)
    ctx = (contextlib.nullcontext() if fdir
           else writer.saving(fig, str(out), dpi=120))

    with ctx:
        for i in range(len(idx)):
            p = P[i]
            cls_id = int(np.argmax(p))
            conf = float(p[cls_id])
            p_atk = float(1.0 - p[0])
            true_id = int(Y[i])
            d = engine.decide_one(p, flow_id=int(idx[i]))
            action = d.action

            counters[action] += 1
            is_attack = true_id != 0
            enforced = action in ("BLOCK", "ALERT")
            if is_attack:
                stats["atk"] += 1
                stats["atk_stopped"] += int(enforced)
                stats["atk_missed"] += int(action == "ALLOW")
            else:
                stats["ben"] += 1
                stats["ben_hit"] += int(enforced)
            stats["review"] += int(action == "UNCERTAIN")

            tops = shap_top(i, cls_id)
            audit.insert(0, f"{CLASS_NAMES[cls_id][:22]:<22} "
                            f"conf {conf:0.2f}  →  {action}")
            audit[:] = audit[:7]
            trail.insert(0, (0.0, action))
            trail[:] = [(t + 0.055, a) for t, a in trail][:14]

            if fdir is not None and not (lo <= i < hi):
                continue

            for phase in range(hold):
                ax.clear()
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
                ax.axis("off")
                ax.set_facecolor(BG)
                draw_static()

                # ── LEFT: the wire ──────────────────────────────────────────
                _panel(ax, 0.030, 0.135, 0.215, 0.735)
                _title(ax, 0.048, 0.845, "INCOMING TRAFFIC")
                ax.text(0.048, 0.815, "each dot is one real test flow",
                        fontsize=8.5, color=MUTED, style="italic")
                ax.plot([0.138, 0.138], [0.175, 0.785], color="#2A3E6B",
                        lw=2.2, zorder=2)
                for t, a in trail:
                    yy = 0.785 - t
                    if 0.17 < yy < 0.80:
                        ax.add_patch(mp.Ellipse(
                            (0.138, yy), width=0.0115,
                            height=0.0115 * 16 / 9,
                            facecolor=ACTION_COLOUR[a], edgecolor="none",
                            alpha=0.92, zorder=3))
                ax.text(0.138, 0.152, "to protected network", fontsize=8.5,
                        color=MUTED, ha="center")

                # ── CENTRE: the flow under inspection ───────────────────────
                _panel(ax, 0.265, 0.135, 0.345, 0.735)
                _title(ax, 0.283, 0.845, "FLOW UNDER INSPECTION")
                ax.text(0.283, 0.812, f"test-set row #{int(idx[i]):,}",
                        fontsize=9, color=MUTED, family="monospace")

                ax.text(0.283, 0.772, "ground truth", fontsize=9, color=MUTED)
                ax.text(0.283, 0.742, CLASS_NAMES[true_id], fontsize=13.5,
                        color=INK if not is_attack else "#FFD8D5",
                        fontweight="bold")

                # top features of this flow, scaled values
                ax.text(0.283, 0.700, "selected feature values (scaled)",
                        fontsize=9, color=MUTED)
                show = [("Destination Port", 0), ("Flow Duration", 0),
                        ("Init_Win_bytes_backward", 0)]
                names = [nm for nm, _ in show]
                rows = []
                for nm in names:
                    if nm in feats:
                        rows.append((nm, float(X[i][feats.index(nm)])))
                for r, (nm, v) in enumerate(rows):
                    yy = 0.668 - r * 0.032
                    ax.text(0.295, yy, nm[:26], fontsize=9, color=INK,
                            family="monospace")
                    ax.text(0.590, yy, f"{v:+.3f}", fontsize=9, color=BLUE,
                            family="monospace", ha="right")

                # gauges
                def gauge(y, label, value, threshold, note, invert=False):
                    ax.text(0.283, y + 0.042, label, fontsize=9.5, color=MUTED)
                    ax.add_patch(mp.FancyBboxPatch(
                        (0.283, y), 0.305, 0.026,
                        boxstyle="round,pad=0.001,rounding_size=0.008",
                        facecolor="#0E1A33", edgecolor="#2A3E6B", lw=1))
                    w = max(0.004, 0.305 * min(max(value, 0.0), 1.0))
                    hot = value >= threshold
                    col = (GREEN if hot else AMBER) if invert \
                        else (RED if hot else GREEN)
                    ax.add_patch(mp.FancyBboxPatch(
                        (0.283, y), w, 0.026,
                        boxstyle="round,pad=0.001,rounding_size=0.008",
                        facecolor=col, edgecolor="none", alpha=0.9))
                    tx = 0.283 + 0.305 * threshold
                    ax.plot([tx, tx], [y - 0.006, y + 0.032], color=AMBER,
                            lw=1.8, zorder=5)
                    ax.text(0.596, y + 0.013, f"{value:0.3f}", fontsize=10.5,
                            color=INK, va="center", family="monospace")
                    ax.text(0.283, y - 0.024, note, fontsize=8.2, color=MUTED,
                            style="italic")

                gauge(0.520, "① P(attack)   —   allow threshold 0.38",
                      p_atk, op, "below the line → ALLOW, no further checks")
                gauge(0.410, "② confidence in predicted class   —   "
                             "block threshold 0.90",
                      conf, DEFAULT_CONFIDENCE_THRESHOLD,
                      "below the line → UNCERTAIN, sent to human review",
                      invert=True)

                ax.text(0.283, 0.345, "predicted class", fontsize=9, color=MUTED)
                ax.text(0.283, 0.312, CLASS_NAMES[cls_id], fontsize=13,
                        color=INK, fontweight="bold")

                correct = (cls_id == true_id)
                ax.text(0.283, 0.268,
                        "prediction matches ground truth" if correct
                        else "prediction differs from ground truth",
                        fontsize=9, color=GREEN if correct else AMBER,
                        style="italic")
                ax.text(0.283, 0.196, "inference: 0.432 ms median, 0.886 ms p99",
                        fontsize=8.6, color=MUTED, style="italic")
                ax.text(0.283, 0.168, "(measured, XGBoost, two CPU cores)",
                        fontsize=8.2, color=MUTED, style="italic")

                # ── RIGHT: decision + audit ─────────────────────────────────
                _panel(ax, 0.630, 0.470, 0.340, 0.400)
                _title(ax, 0.648, 0.845, "ENFORCEMENT DECISION")

                col = ACTION_COLOUR[action]
                flash = (phase == 0)
                _panel(ax, 0.648, 0.700, 0.304, 0.105,
                       fc=col if flash else PANEL2, ec=col,
                       lw=2.6 if flash else 1.6)
                ax.text(0.800, 0.752, action, fontsize=27,
                        color=BG if flash else col, fontweight="bold",
                        ha="center", va="center")

                ax.text(0.648, 0.664, "reason", fontsize=9, color=MUTED)
                reason = d.reason
                ax.text(0.648, 0.632, reason[:62], fontsize=9, color=INK)
                if len(reason) > 62:
                    ax.text(0.648, 0.607, reason[62:124], fontsize=9, color=INK)

                ax.text(0.648, 0.567, "why — top SHAP contributions",
                        fontsize=9, color=MUTED)
                for r, (nm, v) in enumerate(tops):
                    yy = 0.535 - r * 0.026
                    ax.text(0.660, yy, f"{nm[:30]}", fontsize=8.8, color=INK,
                            family="monospace")
                    ax.text(0.950, yy, f"{v:+.2f}", fontsize=8.8,
                            color=RED if v > 0 else BLUE, ha="right",
                            family="monospace")
                if not tops:
                    ax.text(0.660, 0.535, "(SHAP unavailable)", fontsize=8.8,
                            color=MUTED, style="italic")

                _panel(ax, 0.630, 0.135, 0.340, 0.315)
                _title(ax, 0.648, 0.425, "AUDIT LOG  (append-only)")
                for r, line in enumerate(audit):
                    ax.text(0.648, 0.388 - r * 0.035, line, fontsize=8.8,
                            color=INK if r == 0 else MUTED,
                            family="monospace")

                # ── BOTTOM: live counters ───────────────────────────────────
                _panel(ax, 0.030, 0.028, 0.940, 0.085, fc=PANEL2)
                seen = i + 1
                cells = [
                    ("flows processed", f"{seen}", INK),
                    ("ALLOW", f"{counters['ALLOW']}", GREEN),
                    ("ALERT", f"{counters['ALERT']}", AMBER),
                    ("BLOCK", f"{counters['BLOCK']}", RED),
                    ("UNCERTAIN", f"{counters['UNCERTAIN']}", GREY),
                    ("attacks stopped",
                     f"{stats['atk_stopped']}/{stats['atk']}", GREEN),
                    ("attacks missed", f"{stats['atk_missed']}", RED),
                    ("benign disrupted",
                     f"{stats['ben_hit']}/{stats['ben']}", AMBER),
                ]
                for c, (lab, val, colr) in enumerate(cells):
                    cx = 0.062 + c * 0.1175
                    ax.text(cx, 0.083, val, fontsize=17, color=colr,
                            fontweight="bold", ha="center")
                    ax.text(cx, 0.050, lab, fontsize=8.6, color=MUTED,
                            ha="center")

                ax.text(0.5, 0.007,
                        "Attack flows are oversampled to 45 % so the engine "
                        "can be seen working; real traffic is 83 % benign. "
                        "Every decision shown is the real engine's output on a "
                        "real held-out flow.",
                        fontsize=8.4, color=MUTED, ha="center", style="italic")

                if fdir is None:
                    writer.grab_frame(facecolor=BG)
                else:
                    fig.savefig(fdir / f"f_{i * hold + phase:06d}.png",
                                facecolor=BG, dpi=120)

    plt.close(fig)
    log.info("Wrote %s (%d flows, %d fps)", out, len(idx), fps)

    summary = {
        "flows_shown": int(len(idx)),
        "actions": counters,
        "attacks_shown": stats["atk"],
        "attacks_stopped": stats["atk_stopped"],
        "attacks_missed": stats["atk_missed"],
        "benign_shown": stats["ben"],
        "benign_disrupted": stats["ben_hit"],
        "sent_to_review": stats["review"],
        "allow_threshold": op,
        "block_threshold": DEFAULT_CONFIDENCE_THRESHOLD,
    }
    (REPORTS_DIR / "simulation_summary.json").write_text(
        json.dumps(summary, indent=2))
    return str(out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Render the IPS-ML simulation")
    ap.add_argument("--n", type=int, default=240, help="flows to stream")
    ap.add_argument("--fps", type=int, default=12)
    ap.add_argument("--out", default="ips_ml_simulation.mp4")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--hold", type=int, default=2,
                    help="frames each flow stays on screen")
    ap.add_argument("--frame-dir", default=None,
                    help="write PNG frames here instead of an MP4 "
                         "(lets a long render be split across runs)")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--end", type=int, default=None)
    a = ap.parse_args()
    build(n_flows=a.n, fps=a.fps, out_name=a.out, seed=a.seed, hold=a.hold,
          frame_dir=a.frame_dir, start=a.start, end=a.end)
