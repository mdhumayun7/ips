"""
Visualization suite (Charter Module 9).

Every figure is a function that takes data and writes one 300-DPI PNG into
reports/figures/. No plotting happens inside training or evaluation code, so
figures can be regenerated from saved predictions without retraining.

House style (applied by :func:`set_style`)
------------------------------------------
  * colour-blind-safe palette
  * every axis labelled, every figure titled
  * 300 DPI, tight bounding box — drops straight into the report
  * log scale wherever class counts span five orders of magnitude, because
    on a linear axis Heartbleed (11 flows) is invisible next to BENIGN
    (2.27 M) and the imbalance story disappears
"""

from __future__ import annotations

from pathlib import Path

import matplotlib
matplotlib.use("Agg")                                    # noqa: E402
import matplotlib.pyplot as plt                          # noqa: E402
import numpy as np                                       # noqa: E402

from src.utils.config import FIGURES_DIR                 # noqa: E402
from src.utils.logger import get_logger                  # noqa: E402

log = get_logger(__name__)

PALETTE = ["#0173B2", "#DE8F05", "#029E73", "#CC78BC", "#CA9161",
           "#FBAFE4", "#949494", "#ECE133", "#56B4E9", "#D55E00"]


def set_style() -> None:
    """Apply the project-wide matplotlib style."""
    plt.rcParams.update({
        "figure.figsize": (12, 8),
        "figure.dpi": 110,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
        "axes.grid": True,
        "grid.alpha": 0.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlesize": 14,
        "axes.labelsize": 12,
        "font.size": 11,
        "legend.frameon": False,
    })


def _save(fig, name: str) -> Path:
    path = FIGURES_DIR / name
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    log.info("Wrote %s", name)
    return path


# ── 1. class distribution ───────────────────────────────────────────────────
def plot_class_distribution(counts: dict[str, int],
                            counts_after: dict[str, int] | None = None,
                            name: str = "01_class_distribution.png") -> Path:
    """Class counts on a log axis, optionally before/after resampling."""
    set_style()
    names = list(counts.keys())
    vals = [counts[n] for n in names]
    fig, ax = plt.subplots(figsize=(12, 7))
    y = np.arange(len(names))
    h = 0.38 if counts_after else 0.7
    ax.barh(y + (h / 2 if counts_after else 0), vals, h,
            color=PALETTE[0], label="original")
    if counts_after:
        ax.barh(y - h / 2, [counts_after.get(n, 0) for n in names], h,
                color=PALETTE[1], label="after SMOTE (train)")
        ax.legend()
    ax.set_yticks(y)
    ax.set_yticklabels(names)
    ax.set_xscale("log")
    ax.set_xlabel("number of flows (log scale)")
    ax.set_title("CICIDS2017 class distribution — 206,645:1 worst-case "
                 "imbalance")
    for i, v in enumerate(vals):
        ax.text(v * 1.1, i + (h / 2 if counts_after else 0), f"{v:,}",
                va="center", fontsize=9)
    return _save(fig, name)


# ── 2. correlation heatmap ──────────────────────────────────────────────────
def plot_correlation(X: np.ndarray, feature_names: list[str],
                     n_sample: int = 50_000,
                     name: str = "02_feature_correlation.png") -> Path:
    """Feature correlation heatmap on a random subsample of rows."""
    set_style()
    rng = np.random.default_rng(42)
    idx = np.sort(rng.choice(len(X), min(n_sample, len(X)), replace=False))
    corr = np.corrcoef(np.asarray(X[idx], np.float64), rowvar=False)
    corr = np.nan_to_num(corr)

    fig, ax = plt.subplots(figsize=(13, 11))
    im = ax.imshow(corr, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(feature_names)))
    ax.set_yticks(range(len(feature_names)))
    ax.set_xticklabels(feature_names, rotation=90, fontsize=5)
    ax.set_yticklabels(feature_names, fontsize=5)
    ax.grid(False)
    fig.colorbar(im, ax=ax, shrink=0.8, label="Pearson r")
    ax.set_title(f"Feature correlation matrix (n={len(idx):,} sampled flows)")
    return _save(fig, name)


# ── 3. confusion matrix ─────────────────────────────────────────────────────
def plot_confusion(cm: np.ndarray, class_names: list[str], model_name: str,
                   normalise: bool = True, name: str | None = None) -> Path:
    """Confusion matrix with counts and row-normalised colouring.

    Row normalisation is the right choice for an imbalanced problem: it
    shows, for each true class, where its flows actually went. An
    unnormalised matrix is dominated by BENIGN and shows nothing else.
    """
    set_style()
    cm = np.asarray(cm, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        cmn = np.nan_to_num(cm / cm.sum(axis=1, keepdims=True))
    shown = cmn if normalise else cm

    fig, ax = plt.subplots(figsize=(11, 9))
    im = ax.imshow(shown, cmap="Blues", vmin=0, vmax=1 if normalise else None)
    ax.set_xticks(range(len(class_names)))
    ax.set_yticks(range(len(class_names)))
    ax.set_xticklabels(class_names, rotation=45, ha="right", fontsize=8)
    ax.set_yticklabels(class_names, fontsize=8)
    ax.set_xlabel("predicted class")
    ax.set_ylabel("true class")
    ax.set_title(f"Confusion matrix — {model_name} (row-normalised)")
    ax.grid(False)
    n = len(class_names)
    for i in range(n):
        for j in range(n):
            if cm[i, j] > 0:
                ax.text(j, i, f"{cmn[i, j]:.2f}", ha="center", va="center",
                        fontsize=6.5,
                        color="white" if cmn[i, j] > 0.5 else "black")
    fig.colorbar(im, ax=ax, shrink=0.8, label="fraction of true class")
    return _save(fig, name or f"03_confusion_{model_name}.png")


# ── 4 & 5. ROC and PR curves ────────────────────────────────────────────────
def plot_roc_pr(curves: dict[str, tuple[np.ndarray, np.ndarray]],
                y_true_bin: np.ndarray,
                name_roc: str = "04_roc_curves.png",
                name_pr: str = "05_pr_curves.png") -> tuple[Path, Path]:
    """Overlay ROC and Precision-Recall curves for every model.

    Args:
        curves: ``{model_name: (p_attack, _)}`` — attack probabilities.
        y_true_bin: Binary ground truth (1 = attack).

    Note:
        PR-AUC is the metric to quote under this level of imbalance. ROC-AUC
        is computed too, but its false-positive-rate axis has a 2.27 M
        denominator, so it looks excellent for almost any model.
    """
    from sklearn.metrics import (average_precision_score, precision_recall_curve,
                                 roc_auc_score, roc_curve)
    set_style()

    fig, ax = plt.subplots(figsize=(9, 8))
    for i, (mname, (p, _)) in enumerate(curves.items()):
        fpr, tpr, _ = roc_curve(y_true_bin, p)
        auc = roc_auc_score(y_true_bin, p)
        ax.plot(fpr, tpr, color=PALETTE[i % len(PALETTE)], lw=1.8,
                label=f"{mname} (AUC={auc:.4f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1, alpha=0.5, label="random")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate (Detection Rate)")
    ax.set_title("ROC curves — attack vs benign")
    ax.legend(loc="lower right", fontsize=9)
    p_roc = _save(fig, name_roc)

    fig, ax = plt.subplots(figsize=(9, 8))
    for i, (mname, (p, _)) in enumerate(curves.items()):
        prec, rec, _ = precision_recall_curve(y_true_bin, p)
        ap = average_precision_score(y_true_bin, p)
        ax.plot(rec, prec, color=PALETTE[i % len(PALETTE)], lw=1.8,
                label=f"{mname} (AP={ap:.4f})")
    base = float(y_true_bin.mean())
    ax.axhline(base, ls="--", c="k", alpha=0.5,
               label=f"random baseline ({base:.3f})")
    ax.set_xlabel("Recall (Detection Rate)")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-Recall curves — the honest view under imbalance")
    ax.legend(loc="lower left", fontsize=9)
    p_pr = _save(fig, name_pr)
    return p_roc, p_pr


# ── 6. feature importance ───────────────────────────────────────────────────
def plot_feature_importance(importances: np.ndarray,
                            feature_names: list[str], model_name: str,
                            top_k: int = 20,
                            name: str | None = None) -> Path:
    """Top-k feature importances as a horizontal bar chart."""
    set_style()
    order = np.argsort(importances)[::-1][:top_k][::-1]
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.barh(range(len(order)), importances[order], color=PALETTE[2])
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([feature_names[i] for i in order], fontsize=9)
    ax.set_xlabel("importance")
    ax.set_title(f"Top {top_k} features — {model_name}")
    return _save(fig, name or f"06_feature_importance_{model_name}.png")


# ── 8. model comparison ─────────────────────────────────────────────────────
def plot_model_comparison(rows: list[dict],
                          metrics: tuple[str, ...] = (
                              "f1_macro", "recall_macro", "detection_rate"),
                          name: str = "08_model_comparison.png") -> Path:
    """Grouped bar chart of the headline metrics across models."""
    set_style()
    models = [r["model"] for r in rows]
    x = np.arange(len(models))
    w = 0.8 / len(metrics)
    fig, ax = plt.subplots(figsize=(12, 7))
    for i, m in enumerate(metrics):
        vals = [float(r.get(m) or 0) for r in rows]
        ax.bar(x + i * w - 0.4 + w / 2, vals, w, label=m.replace("_", " "),
               color=PALETTE[i % len(PALETTE)])
        for xi, v in zip(x + i * w - 0.4 + w / 2, vals):
            ax.text(xi, v + 0.005, f"{v:.3f}", ha="center", fontsize=7,
                    rotation=90)
    ax.set_xticks(x)
    ax.set_xticklabels(models, rotation=20, ha="right")
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("score")
    ax.set_title("Model comparison — security-relevant metrics "
                 "(accuracy deliberately excluded)")
    ax.legend()
    return _save(fig, name)


# ── 11. threshold / operating-point curve (project-specific) ────────────────
def plot_threshold_sweep(sweep: list[dict], max_far: float = 0.01,
                         model_name: str = "xgboost",
                         name: str = "09_threshold_sweep.png") -> Path:
    """Detection rate and false alarm rate against the decision threshold.

    This figure is the evidence for the project's central design decision:
    an IPS should pick its operating point against a false-alarm budget
    rather than accept whatever ``argmax`` happens to give.
    """
    set_style()
    t = [r["threshold"] for r in sweep]
    dr = [r["detection_rate"] for r in sweep]
    far = [r["false_alarm_rate"] for r in sweep]

    fig, ax = plt.subplots(figsize=(11, 7))
    ax.plot(t, dr, color=PALETTE[0], lw=2, label="Detection Rate (recall)")
    ax.plot(t, far, color=PALETTE[3], lw=2, label="False Alarm Rate")
    ax.axhline(max_far, ls="--", c="red", alpha=0.7,
               label=f"FAR budget ({max_far:.0%})")

    feasible = [r for r in sweep if r["false_alarm_rate"] <= max_far]
    if feasible:
        best = max(feasible, key=lambda r: r["detection_rate"])
        ax.axvline(best["threshold"], ls=":", c="green", alpha=0.8)
        ax.annotate(
            f"chosen operating point\nthreshold={best['threshold']:.2f}\n"
            f"DR={best['detection_rate']:.4f}, "
            f"FAR={best['false_alarm_rate']:.5f}",
            xy=(best["threshold"], best["detection_rate"]),
            xytext=(0.35, 0.45), textcoords="axes fraction", fontsize=10,
            arrowprops=dict(arrowstyle="->", color="green"))
    ax.set_xlabel("attack-probability threshold")
    ax.set_ylabel("rate")
    ax.set_title(f"Operating-point selection under a false-alarm budget "
                 f"— {model_name}")
    ax.legend()
    return _save(fig, name)


# ── 10. action distribution (prevention engine) ─────────────────────────────
def plot_action_distribution(summary: dict,
                             name: str = "10_action_distribution.png") -> Path:
    """Bar chart of ALLOW / ALERT / BLOCK / UNCERTAIN volumes."""
    set_style()
    counts = summary["counts"]
    order = ["ALLOW", "ALERT", "BLOCK", "UNCERTAIN"]
    vals = [counts.get(k, 0) for k in order]
    colors = [PALETTE[2], PALETTE[1], PALETTE[3], PALETTE[6]]

    fig, ax = plt.subplots(figsize=(9, 6))
    bars = ax.bar(order, vals, color=colors)
    total = sum(vals) or 1
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, max(v, 1) * 1.05,
                f"{v:,}\n({v / total:.2%})", ha="center", fontsize=10)
    # A log axis cannot represent a zero-count action (e.g. ALERT never
    # fires on the binary task). Setting an explicit positive floor keeps
    # the bar visible as "zero" instead of sending the axis to -inf, which
    # makes matplotlib allocate an unbounded canvas.
    ax.set_yscale("log")
    ax.set_ylim(0.5, max(max(vals), 1) * 3)
    ax.set_ylabel("flows (log scale)")
    ax.set_title("Prevention engine actions on the test set "
                 f"(block threshold = {summary['block_threshold']:.2f})")
    return _save(fig, name)
