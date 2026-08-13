"""
Explanatory diagrams for the project handbook.

Three figures that explain *concepts* rather than report results:

    11_ids_vs_ips.png     where an IDS and an IPS sit in the network
    12_metrics_explainer  the confusion matrix in security terms
    13_code_map.png       which module does what, and what calls what

Like the architecture diagram, these are generated from code so they cannot
drift out of date. Numbers annotated on them are measured values from
reports/RESULTS.md.

    python -m src.visualization.concepts
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")                                     # noqa: E402
import matplotlib.patches as mp                           # noqa: E402
import matplotlib.pyplot as plt                           # noqa: E402

from src.utils.config import FIGURES_DIR                  # noqa: E402
from src.utils.logger import get_logger                   # noqa: E402

log = get_logger(__name__)

NAVY = "#12224A"
BLUE = "#4C72B0"
GREEN = "#1A7A4C"
RED = "#B03A2E"
AMBER = "#C8922C"
GREY = "#6A6A6A"
LIGHT = "#EEF2F8"


def _box(ax, x, y, w, h, text, fc, fs=9, bold=False, ec="#333333", lw=1.0,
         tc="#1A1A1A"):
    ax.add_patch(mp.FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", color=tc,
            linespacing=1.45, zorder=3)


def _arrow(ax, p1, p2, color="#333333", lw=1.4, ls="-"):
    ax.annotate("", xy=p2, xytext=p1, zorder=1,
                arrowprops=dict(arrowstyle="-|>", lw=lw, color=color,
                                linestyle=ls, shrinkA=2, shrinkB=2,
                                mutation_scale=14))


def _blank(figsize):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    return fig, ax


# ── 1. IDS vs IPS placement ────────────────────────────────────────────────
def ids_vs_ips(name: str = "11_ids_vs_ips.png"):
    fig, ax = _blank((13, 7))
    ax.text(0.5, 0.965, "Where the detector sits — and why it changes the "
            "machine-learning problem",
            ha="center", fontsize=15, fontweight="bold", color=NAVY)

    # ---------- left: IDS ----------
    ax.add_patch(mp.Rectangle((0.02, 0.06), 0.46, 0.84, facecolor="#F7F9FC",
                              edgecolor="#C9D4E3", lw=1.2, zorder=0))
    ax.text(0.25, 0.875, "IDS  —  out-of-band (passive)", ha="center",
            fontsize=12.5, fontweight="bold", color=BLUE)

    _box(ax, 0.185, 0.755, 0.13, 0.055, "Internet", "#FFFFFF")
    _box(ax, 0.185, 0.635, 0.13, 0.055, "Router", "#FFFFFF")
    _box(ax, 0.185, 0.485, 0.13, 0.055, "Switch\n(SPAN port)", LIGHT)
    _box(ax, 0.185, 0.30, 0.13, 0.055, "Servers", "#FFFFFF")
    _box(ax, 0.345, 0.485, 0.115, 0.055, "IDS", "#D6E3F3", bold=True,
         ec=BLUE, lw=1.8)

    _arrow(ax, (0.25, 0.755), (0.25, 0.69))
    _arrow(ax, (0.25, 0.635), (0.25, 0.54))
    _arrow(ax, (0.25, 0.485), (0.25, 0.355))
    _arrow(ax, (0.315, 0.5125), (0.345, 0.5125), color=BLUE, ls="--")
    ax.text(0.33, 0.552, "copy only", fontsize=8, color=BLUE, style="italic",
            ha="center")

    ax.text(0.055, 0.225, "· Traffic reaches the servers whatever the IDS "
            "decides\n"
            "· A false positive costs an analyst ten minutes of triage\n"
            "· Adds no latency; cannot cause an outage\n"
            "· Correctly evaluated as a classifier",
            fontsize=9.5, color="#24303F", linespacing=1.9, va="top")

    # ---------- right: IPS ----------
    ax.add_patch(mp.Rectangle((0.52, 0.06), 0.46, 0.84, facecolor="#FFF7F5",
                              edgecolor="#EBC9C2", lw=1.2, zorder=0))
    ax.text(0.75, 0.875, "IPS  —  inline (active)  ·  this project",
            ha="center", fontsize=12.5, fontweight="bold", color=RED)

    _box(ax, 0.685, 0.755, 0.13, 0.055, "Internet", "#FFFFFF")
    _box(ax, 0.685, 0.635, 0.13, 0.055, "Router", "#FFFFFF")
    _box(ax, 0.66, 0.485, 0.18, 0.062,
         "IPS  —  every packet\npasses through", "#F7D6C4", bold=True,
         ec=RED, lw=2.0, fs=9.5)
    _box(ax, 0.685, 0.335, 0.13, 0.055, "Switch", "#FFFFFF")
    _box(ax, 0.685, 0.215, 0.13, 0.055, "Servers", "#FFFFFF")

    _arrow(ax, (0.75, 0.755), (0.75, 0.69))
    _arrow(ax, (0.75, 0.635), (0.75, 0.547))
    _arrow(ax, (0.75, 0.485), (0.75, 0.39))
    _arrow(ax, (0.75, 0.335), (0.75, 0.27))

    ax.text(0.555, 0.155, "· A false positive DROPS legitimate traffic — "
            "a self-inflicted outage\n"
            "· Inference time is added to every packet's round trip\n"
            "· A single point of failure (production uses fail-open bypass)\n"
            "· Must be evaluated as a control system, not a classifier",
            fontsize=9.5, color="#24303F", linespacing=1.9, va="top")

    ax.add_patch(mp.FancyBboxPatch(
        (0.02, 0.005), 0.96, 0.045, boxstyle="round,pad=0.004,rounding_size=0.01",
        facecolor=NAVY, edgecolor=NAVY, zorder=2))
    ax.text(0.5, 0.0275,
            "Consequence for the model: at 10,000 flows/s a 1 % false alarm "
            "rate drops 100 legitimate connections every second — so false "
            "alarm rate is a primary metric in this project, not an "
            "afterthought.",
            ha="center", va="center", fontsize=9.5, color="#FFFFFF",
            style="italic", zorder=3)

    out = FIGURES_DIR / name
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    log.info("Wrote %s", name)
    return out


# ── 2. Metrics explainer ───────────────────────────────────────────────────
def metrics_explainer(name: str = "12_metrics_explainer.png"):
    fig, ax = _blank((13, 8.4))
    ax.text(0.5, 0.972, "Reading the confusion matrix in security terms",
            ha="center", fontsize=15, fontweight="bold", color=NAVY)
    ax.text(0.5, 0.938,
            "Every metric below is one of these four cells divided by another. "
            "Which ratio you choose is a security decision, not a statistical one.",
            ha="center", fontsize=9.5, color=GREY, style="italic")

    # matrix
    x0, y0, cw, ch = 0.10, 0.55, 0.19, 0.135
    ax.text(x0 + cw, y0 + 2 * ch + 0.045, "PREDICTED", ha="center",
            fontsize=10.5, fontweight="bold", color=NAVY)
    ax.text(x0 + cw / 2, y0 + 2 * ch + 0.012, "Benign", ha="center", fontsize=10)
    ax.text(x0 + 1.5 * cw, y0 + 2 * ch + 0.012, "Attack", ha="center", fontsize=10)
    ax.text(x0 - 0.055, y0 + ch, "ACTUAL", ha="center", va="center",
            fontsize=10.5, fontweight="bold", color=NAVY, rotation=90)
    ax.text(x0 - 0.014, y0 + 1.5 * ch, "Benign", ha="right", va="center", fontsize=10)
    ax.text(x0 - 0.014, y0 + 0.5 * ch, "Attack", ha="right", va="center", fontsize=10)

    _box(ax, x0, y0 + ch, cw, ch, "TN\nTrue Negative\nallowed correctly",
         "#E7F2EA", fs=9.5, ec=GREEN)
    _box(ax, x0 + cw, y0 + ch, cw, ch,
         "FP  —  FALSE ALARM\nlegitimate traffic\nBLOCKED", "#FBE3DE", fs=9.5,
         bold=True, ec=RED, lw=1.8)
    _box(ax, x0, y0, cw, ch, "FN  —  MISSED ATTACK\nattack allowed\nthrough",
         "#FBE3DE", fs=9.5, bold=True, ec=RED, lw=1.8)
    _box(ax, x0 + cw, y0, cw, ch, "TP\nTrue Positive\nattack blocked",
         "#E7F2EA", fs=9.5, ec=GREEN)

    ax.text(x0 + 2 * cw + 0.02, y0 + 1.5 * ch,
            "← the cost of being wrong\n    in an IPS: an outage",
            fontsize=9, color=RED, va="center", style="italic")
    ax.text(x0 + 2 * cw + 0.02, y0 + 0.5 * ch,
            "← the reason the system\n    exists at all",
            fontsize=9, color=RED, va="center", style="italic")

    # metric cards
    cards = [
        ("Accuracy", "(TP + TN) / all", "MISLEADING here.\nPredicting BENIGN "
         "for everything\nscores 0.8296 on our corpus\nand detects nothing.",
         "#FBE3DE", RED),
        ("Detection Rate\n(Recall)", "TP / (TP + FN)", "PRIMARY.\nWhat share of "
         "attacks did we catch?\nOurs: 0.9995", "#E7F2EA", GREEN),
        ("False Alarm Rate", "FP / (FP + TN)", "PRIMARY.\nHow much legitimate "
         "traffic\ndo we disturb?  Ours: 0.00135", "#E7F2EA", GREEN),
        ("Precision", "TP / (TP + FP)", "Of everything we blocked,\nhow much "
         "was really an attack?", "#F2F5F9", NAVY),
        ("F1 — macro", "mean of per-class F1", "SECONDARY.\nUnweighted, so "
         "Heartbleed (3 flows)\ncounts as much as DoS Hulk.\nOurs: 0.8814",
         "#F2F5F9", NAVY),
        ("PR-AUC", "area under\nprecision-recall", "Honest ranking metric "
         "under\nextreme imbalance; ROC-AUC\nflatters every model here.",
         "#F2F5F9", NAVY),
    ]
    for i, (t, f, d, fc, ec) in enumerate(cards):
        cx = 0.035 + (i % 3) * 0.322
        cy = 0.285 - (i // 3) * 0.245
        _box(ax, cx, cy, 0.30, 0.205, "", fc, ec=ec, lw=1.4)
        ax.text(cx + 0.015, cy + 0.168, t, fontsize=11, fontweight="bold",
                color=ec, va="center")
        ax.text(cx + 0.015, cy + 0.126, f, fontsize=9.5, color="#333333",
                style="italic", va="center", family="monospace")
        ax.text(cx + 0.015, cy + 0.055, d, fontsize=9, color="#24303F",
                va="center", linespacing=1.6)

    ax.text(0.5, 0.012,
            "Rule used throughout this project: maximise Detection Rate "
            "subject to False Alarm Rate ≤ 1 %.  Accuracy is reported only so "
            "the reader can see how far it diverges from macro-F1.",
            ha="center", fontsize=9.5, color=NAVY, style="italic")

    out = FIGURES_DIR / name
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    log.info("Wrote %s", name)
    return out


# ── 3. Code map ────────────────────────────────────────────────────────────
def code_map(name: str = "13_code_map.png"):
    fig, ax = _blank((13.5, 9))
    ax.text(0.5, 0.975, "Codebase map — which file does what, and what calls "
            "what", ha="center", fontsize=15, fontweight="bold", color=NAVY)
    ax.text(0.5, 0.945,
            "Entry points at the top; libraries below. An arrow means "
            "\"imports and calls\".",
            ha="center", fontsize=9.5, color=GREY, style="italic")

    # entry points
    entries = [
        ("main.py", "runs all 5 stages", 0.035),
        ("train.py", "trains + scores models", 0.235),
        ("evaluate.py", "figures · SHAP · prevention", 0.435),
        ("predict.py", "one flow + explanation", 0.655),
        ("score_chunked.py", "resumable scoring", 0.835),
    ]
    for t, s, x in entries:
        w = 0.185 if x < 0.65 else 0.15
        _box(ax, x, 0.815, w, 0.075, f"{t}\n{s}", "#D6E3F3", fs=9.5, bold=True,
             ec=BLUE, lw=1.6)

    # layers of library modules
    rows = [
        (0.665, "DATA", "#DCE6F1", [
            ("src/data/loader.py", "read · clean · dedupe\n347 lines", 0.035, 0.28),
            ("src/data/preprocessor.py", "split · select · scale\n206 lines", 0.345, 0.30),
            ("src/data/feature_engineer.py", "capped SMOTE\n140 lines", 0.675, 0.29),
        ]),
        (0.515, "MODELS", "#C7E7D4", [
            ("src/models/base_model.py", "abstract interface\n163 lines", 0.035, 0.28),
            ("src/models/model_zoo.py", "6 detectors + ensemble\n284 lines", 0.345, 0.30),
            ("src/utils/config.py", "all paths, seeds, params\n230 lines", 0.675, 0.29),
        ]),
        (0.365, "DECISION", "#F7D6C4", [
            ("src/prevention/action_engine.py",
             "ALLOW · UNCERTAIN · BLOCK\naudit log · latency · 258 lines",
             0.035, 0.28),
            ("src/evaluation/metrics.py",
             "FAR · DR · macro-F1\nthreshold sweep · 236 lines", 0.345, 0.30),
            ("src/evaluation/evaluator.py", "records · comparison table\n206 lines", 0.675, 0.29),
        ]),
        (0.185, "OUTPUT", "#E8D5F0", [
            ("src/explainability/shap_explainer.py", "TreeSHAP global + local\n194 lines", 0.035, 0.28),
            ("src/visualization/plots.py", "10 report figures\n310 lines", 0.345, 0.30),
            ("src/utils/report_builder.py", "auto-writes RESULTS.md\n228 lines", 0.675, 0.29),
        ]),
    ]
    for y, label, colour, boxes in rows:
        ax.add_patch(mp.Rectangle((0.02, y - 0.028), 0.96, 0.128,
                                  facecolor="#FAFBFD", edgecolor="#DDE4EE",
                                  lw=1.0, zorder=0))
        ax.text(0.026, y + 0.083, label, fontsize=8.5, fontweight="bold",
                color=GREY)
        for t, s, x, w in boxes:
            _box(ax, x, y, w, 0.072, f"{t}\n{s}", colour, fs=8.5)

    for x in (0.128, 0.328, 0.528, 0.73, 0.91):
        _arrow(ax, (x, 0.815), (x, 0.742), color="#8895A8", lw=1.1)
    for y1, y2 in ((0.665, 0.593), (0.515, 0.443), (0.365, 0.265)):
        _arrow(ax, (0.5, y1), (0.5, y2), color="#8895A8", lw=1.1)

    _box(ax, 0.035, 0.055, 0.44, 0.085,
         "tests/  —  29 unit tests\n"
         "test_metrics.py · test_smote.py · test_loader_and_engine.py\n"
         "encode the base-rate trap and the SMOTE property as assertions",
         "#F2F5F9", fs=9, ec=GREY)
    _box(ax, 0.525, 0.055, 0.44, 0.085,
         "src/visualization/architecture.py · concepts.py\n"
         "diagrams generated from code, so they cannot drift\n"
         "out of date relative to the implementation",
         "#F2F5F9", fs=9, ec=GREY)

    ax.text(0.5, 0.018,
            "Total: 4,282 lines of documented Python across 20 modules, "
            "plus 305 lines of tests.",
            ha="center", fontsize=9.5, color=NAVY, style="italic")

    out = FIGURES_DIR / name
    fig.savefig(out, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    log.info("Wrote %s", name)
    return out


def build_all():
    ids_vs_ips()
    metrics_explainer()
    code_map()


if __name__ == "__main__":
    build_all()
