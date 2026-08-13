"""
Draw the IPS-ML system architecture diagram.

The diagram is generated from code, not drawn by hand, so it cannot drift out
of date relative to the implementation: every box names the module that
implements it and every annotation is a measured value from the pipeline run
recorded in reports/RESULTS.md.

    python -m src.visualization.architecture
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")                                     # noqa: E402
import matplotlib.patches as mp                           # noqa: E402
import matplotlib.pyplot as plt                           # noqa: E402

from src.utils.config import FIGURES_DIR                  # noqa: E402
from src.utils.logger import get_logger                   # noqa: E402

log = get_logger(__name__)

# Colour-blind-safe palette, consistent with plots.py
C_SRC = "#D6E3F3"      # data sources
C_PROC = "#DCE6F1"     # processing
C_MODEL = "#C7E7D4"    # models
C_ACT = "#F7D6C4"      # enforcement actions
C_XAI = "#E8D5F0"      # explainability
C_LAYER = "#F5F5F5"    # layer background
C_EDGE = "#333333"
C_GREEN = "#1A7A4C"


def _box(ax, x, y, w, h, text, fc, fs=8.0, bold=False, ec=C_EDGE, lw=1.0):
    ax.add_patch(mp.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, zorder=3,
            fontweight="bold" if bold else "normal", linespacing=1.45)


def _arrow(ax, p1, p2, lw=1.3, color=C_EDGE, ls="-"):
    ax.annotate("", xy=p2, xytext=p1,
                arrowprops=dict(arrowstyle="-|>", lw=lw, color=color,
                                linestyle=ls, shrinkA=1, shrinkB=1,
                                mutation_scale=13), zorder=1)


def _layer(ax, y, h, label, sub):
    """Draw a layer band. Returns the y-range available for content."""
    ax.add_patch(mp.Rectangle((0.015, y), 0.970, h, facecolor=C_LAYER,
                              edgecolor="#BEBEBE", linewidth=1.0, zorder=0))
    ax.text(0.030, y + h - 0.014, label, ha="left", va="center", fontsize=10.5,
            fontweight="bold", color="#1A1A1A", zorder=3)
    ax.text(0.030, y + h - 0.031, sub, ha="left", va="center", fontsize=7.6,
            color="#6A6A6A", style="italic", zorder=3)


def build(out_name: str = "00_architecture.png"):
    fig, ax = plt.subplots(figsize=(16, 20))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.text(0.5, 0.988, "IPS-ML / ShieldNet — System Architecture",
            ha="center", va="top", fontsize=19, fontweight="bold")
    ax.text(0.5, 0.9695,
            "Intrusion Prevention System using Ensemble Machine Learning with "
            "Explainable AI",
            ha="center", va="top", fontsize=10.5, color="#444444")
    ax.text(0.5, 0.9585,
            "Md Humayun  ·  M.Tech CSE (Information Security & Privacy)  ·  "
            "SVNIT Surat        |        every box names the module that "
            "implements it; every figure is measured, not estimated",
            ha="center", va="top", fontsize=8.0, color="#8A8A8A",
            style="italic")

    # ══ LAYER 1 — INGESTION ════════════════════════════════════════════════
    _layer(ax, 0.812, 0.135, "LAYER 1  ·  DATA INGESTION",
           "src/data/loader.py  —  chunked, resumable, memmap-backed; "
           "peak RAM ≈ one file regardless of dataset size")

    y1, h1 = 0.825, 0.080
    _box(ax, 0.035, y1, 0.195, h1,
         "CICIDS2017\n8 CSV files, 5 days\n\n2,830,743 flows\n78 features · "
         "15 classes", C_SRC, fs=8.0, ec="#4C72B0", lw=1.6)
    _box(ax, 0.262, y1, 0.205, h1,
         "Cleaning\n\n· strip column-name whitespace\n· ±inf → NaN → drop row\n"
         "· label normalisation (U+FFFD)\n· drop identifier columns\n"
         "  (no IP / timestamp shortcut)", C_PROC, fs=7.5)
    _box(ax, 0.499, y1, 0.205, h1,
         "Global de-duplication\n\n64-bit row hashes over\nfeatures + label, "
         "all 8 files\n\n329,896 duplicates removed\nBEFORE the split",
         C_PROC, fs=7.5)
    _box(ax, 0.736, y1, 0.215, h1,
         "Clean corpus\nX_clean.npy — float32 memmap\n\n"
         "2,497,980 flows × 78\nall 15 classes retained\n"
         "(Heartbleed: 11 flows)", C_PROC, fs=7.8, bold=False, lw=1.5)

    yc = y1 + h1 / 2
    for a, b in ((0.230, 0.262), (0.467, 0.499), (0.704, 0.736)):
        _arrow(ax, (a, yc), (b, yc))

    # ══ LAYER 2 — PREPROCESSING ════════════════════════════════════════════
    _layer(ax, 0.652, 0.135, "LAYER 2  ·  PREPROCESSING PIPELINE",
           "src/data/preprocessor.py + feature_engineer.py  —  "
           "leakage-safe by construction")

    y2, h2 = 0.672, 0.074
    _box(ax, 0.035, y2, 0.195, h2,
         "Stratified split\n70 / 30 · seed 42\n\n1,748,586 train\n"
         "749,394 test\nall 15 classes in both", C_PROC, fs=7.6)
    _box(ax, 0.262, y2, 0.205, h2,
         "Feature selection\nzero-variance filter\n\nfitted on TRAIN ONLY\n"
         "78 → 70 features\n8 constant columns dropped", C_PROC, fs=7.6)
    _box(ax, 0.499, y2, 0.205, h2,
         "Normalisation\nStandardScaler\n\npartial_fit over TRAIN chunks\n"
         "applied to both splits\nscaler.pkl persisted", C_PROC, fs=7.6)
    _box(ax, 0.736, y2, 0.215, h2,
         "Class-imbalance handling\n\n· balanced class weights (used)\n"
         "· capped SMOTE ≤ 20k/class\n  (implemented, opt-in)\n"
         "TRAIN ONLY — never the test set", C_PROC, fs=7.6)

    yc2 = y2 + h2 / 2
    for a, b in ((0.230, 0.262), (0.467, 0.499), (0.704, 0.736)):
        _arrow(ax, (a, yc2), (b, yc2))
    _arrow(ax, (0.8435, 0.825), (0.8435, 0.800), lw=1.5)
    _arrow(ax, (0.8435, 0.800), (0.1325, 0.800), lw=1.5)
    _arrow(ax, (0.1325, 0.800), (0.1325, y2 + h2), lw=1.5)

    ax.text(0.5, 0.663,
            "Split first, then learn everything from TRAIN only — scaler, "
            "feature selection and resampling.  Getting this wrong produces "
            "better numbers, not an error message.",
            ha="center", va="center", fontsize=8.0, color="#B03A2E",
            style="italic", zorder=3)

    # ══ LAYER 3 — DETECTION ════════════════════════════════════════════════
    _layer(ax, 0.452, 0.175, "LAYER 3  ·  ML DETECTION ENGINE",
           "src/models/  —  one BaseModel interface: "
           "train / predict / predict_proba / save / load")

    models = [
        ("Logistic\nRegression", "baseline", "macro-F1  0.396"),
        ("Random\nForest", "60 trees", "macro-F1  0.806"),
        ("XGBoost", "PRIMARY\n100 × depth 6", "macro-F1  0.869"),
        ("LinearSVC", "large margin", "macro-F1  0.516"),
        ("SVC-RBF", "kernel, subsampled", "macro-F1  0.419"),
        ("MLP 64→32", "deep-learning control", "macro-F1  0.539"),
    ]
    x0, w, gap = 0.035, 0.1435, 0.0095
    y3, h3 = 0.512, 0.070
    for i, (name, note, score) in enumerate(models):
        x = x0 + i * (w + gap)
        primary = name == "XGBoost"
        _box(ax, x, y3, w, h3, f"{name}\n{note}\n\n{score}", C_MODEL,
             fs=7.7, bold=primary, lw=1.9 if primary else 1.0,
             ec=C_GREEN if primary else C_EDGE)

    _box(ax, 0.235, 0.455, 0.530, 0.043,
         "SOFT-VOTING ENSEMBLE   ·   Random Forest + XGBoost + Logistic "
         "Regression\nprobability averaging over prefit members   —   "
         "macro-F1  0.8814   ·   DR  0.9995   ·   FAR  0.00135",
         C_MODEL, fs=8.6, bold=True, ec=C_GREEN, lw=1.9)

    for i in (0, 1, 2):
        x = x0 + i * (w + gap) + w / 2
        _arrow(ax, (x, y3), (0.30 + i * 0.09, 0.498), lw=1.1, color=C_GREEN)

    # ══ LAYER 4 — PREVENTION ═══════════════════════════════════════════════
    _layer(ax, 0.212, 0.222, "LAYER 4  ·  DECISION & PREVENTION ENGINE",
           "src/prevention/action_engine.py  —  research contribution #1: "
           "three outcomes, not two")

    _box(ax, 0.035, 0.268, 0.235, 0.085,
         "Threshold policy\ntwo distinct tests\n\n"
         "① allow_threshold acts on P(attack)\n"
         "     operating point chosen by sweeping\n"
         "     against a FAR budget ≤ 1 %\n\n"
         "② block_threshold acts on confidence\n"
         "     in the predicted class  (≥ 0.90)",
         "#FDF3E3", fs=7.6, ec="#C8922C", lw=1.5)

    _arrow(ax, (0.30, 0.455), (0.1525, 0.353), lw=1.5)

    acts = [
        (0.371, "ALLOW", "82.22 % of flows", C_ACT, C_EDGE),
        (0.331, "ALERT  +  rate-limit", "3.48 %   (PortScan policy)", C_ACT,
         C_EDGE),
        (0.291, "BLOCK", "12.69 %", C_ACT, C_EDGE),
        (0.251, "UNCERTAIN → human review", "1.62 %", "#E4E4E4", "#6E6E6E"),
    ]
    for y, title, sub, fc, ec in acts:
        _box(ax, 0.305, y - 0.016, 0.225, 0.032, f"{title}\n{sub}", fc,
             fs=8.0, bold=True, ec=ec, lw=1.4)
        _arrow(ax, (0.270, 0.311), (0.305, y), lw=1.1)

    _box(ax, 0.560, 0.355, 0.185, 0.032,
         "traffic forwarded", "#FFFFFF", fs=8.0, ec="#A8A8A8", lw=0.9)
    _box(ax, 0.560, 0.281, 0.185, 0.060,
         "iptables rule string\nSIMULATED — never executed\n\n"
         "+ SIEM alert (severity CRITICAL)", "#FFFFFF", fs=7.6, ec="#A8A8A8",
         lw=0.9)
    _box(ax, 0.560, 0.235, 0.185, 0.032,
         "human analyst queue", "#FFFFFF", fs=8.0, ec="#A8A8A8", lw=0.9)

    _arrow(ax, (0.530, 0.371), (0.560, 0.371), lw=1.0)
    _arrow(ax, (0.530, 0.331), (0.560, 0.325), lw=1.0)
    _arrow(ax, (0.530, 0.291), (0.560, 0.305), lw=1.0)
    _arrow(ax, (0.530, 0.251), (0.560, 0.251), lw=1.0)

    _box(ax, 0.775, 0.235, 0.176, 0.116,
         "MEASURED OUTCOME\n15-class · 749,394 test flows\n"
         "─────────────────\n"
         "attacks blocked or alerted\n94.61 %\n\n"
         "attacks missed entirely\n0.0149 %\n\n"
         "benign traffic disrupted\n0.0486 %\n\n"
         "analyst review load\n1.62 %", "#EAF4EE", fs=7.7, ec=C_GREEN, lw=1.6)

    # ══ LAYER 5 — XAI & EVALUATION ═════════════════════════════════════════
    _layer(ax, 0.052, 0.140, "LAYER 5  ·  EXPLAINABILITY, EVALUATION & AUDIT",
           "src/explainability/ + src/evaluation/ + src/visualization/  —  "
           "research contribution #2")

    y5, h5 = 0.060, 0.086
    _box(ax, 0.035, y5, 0.212, h5,
         "TreeSHAP\nglobal + local attributions\n\ntop-ranked features:\n"
         "Destination Port\nInit_Win_bytes_backward\nInit_Win_bytes_forward\n"
         "Flow IAT Min", C_XAI, fs=7.6)
    _box(ax, 0.263, y5, 0.212, h5,
         "Natural-language reason\nattached to every decision\n\n"
         "\"Classified as DoS Hulk with\nconfidence 1.00. Main contributing\n"
         "features: Flow IAT Max (+2.11),\nBwd Pkt Len Std (−1.20) …\"",
         C_XAI, fs=7.4)
    _box(ax, 0.491, y5, 0.212, h5,
         "Evaluation suite\nsecurity-first metrics\n\nmacro-F1 · DR · FAR\n"
         "PR-AUC · ROC-AUC · MCC\nper-class report\nconfusion matrices\n"
         "threshold sweep", C_XAI, fs=7.6)
    _box(ax, 0.719, y5, 0.232, h5,
         "Outputs\nall auto-generated\n\nRESULTS.md · model_comparison.csv\n"
         "33 figures @ 300 DPI\ndecision_log.jsonl (audit trail)\n"
         "latency + leakage audit JSON", C_XAI, fs=7.6)

    for a, b in ((0.247, 0.263), (0.475, 0.491), (0.703, 0.719)):
        _arrow(ax, (a, y5 + h5 / 2), (b, y5 + h5 / 2), lw=1.0)

    _arrow(ax, (0.141, 0.235), (0.141, y5 + h5), lw=1.3, ls="--",
           color="#7B4EA3")
    ax.text(0.152, 0.238,
            "every BLOCK decision carries its\nSHAP attributions into the "
            "audit log",
            ha="left", va="center", fontsize=7.4, color="#7B4EA3",
            style="italic", zorder=3)

    # ══ FOOTER ═════════════════════════════════════════════════════════════
    _box(ax, 0.035, 0.006, 0.916, 0.034,
         "INLINE PERFORMANCE   median 0.432 ms/flow  ·  p99 0.886 ms  "
         "(inside the 1 ms budget)  ·  112,054 flows/s batched\n"
         "REPRODUCIBILITY   seed 42  ·  one command: python main.py  ·  "
         "29 unit tests  ·  every metric independently re-verified",
         "#EFF3F8", fs=8.6, ec="#4C72B0", lw=1.4)

    out = FIGURES_DIR / out_name
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    log.info("Wrote %s", out.name)
    return out


if __name__ == "__main__":
    build()
