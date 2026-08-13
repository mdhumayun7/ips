"""
SHAP explainability (Charter Module 11A) — research contribution #2.

Two uses, and the distinction matters for the report:

  * **Global** — which features drive detection across the whole test set.
    This is the figure in the paper.
  * **Local** — why *this* flow was blocked. This is the artefact written
    into the audit log next to each enforcement decision, so an analyst can
    review a block without access to the model.

Why TreeSHAP specifically
-------------------------
Shapley values are the unique attribution satisfying local accuracy,
missingness and consistency (Lundberg & Lee, 2017), but computing them
exactly is exponential in the number of features. TreeSHAP exploits tree
structure to do it in O(TLD^2), which is what makes per-flow explanation
affordable inside an inline system rather than an offline curiosity.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from src.utils.config import FIGURES_DIR, REPORTS_DIR
from src.utils.logger import Timer, get_logger

log = get_logger(__name__)

SHAP_DIR = REPORTS_DIR / "shap"
SHAP_DIR.mkdir(parents=True, exist_ok=True)


class ShapExplainer:
    """Wraps ``shap.TreeExplainer`` for a fitted tree model.

    Args:
        model: A fitted tree-based estimator (XGBoost / RandomForest).
        feature_names: Names aligned with the model's input columns.
    """

    def __init__(self, model, feature_names: list[str]) -> None:
        self.feature_names = list(feature_names)
        self.model = model
        self.explainer = None
        self.mode = "shap"

        try:
            import shap
            self.explainer = shap.TreeExplainer(model)
            self._shap = shap
        except Exception as exc:                          # noqa: BLE001
            # shap's XGBoost model loader cannot parse a per-class vector
            # ``base_score`` (XGBoost >= 2.1 multi-class models), so it fails
            # on exactly the model we care about most. XGBoost implements the
            # same TreeSHAP algorithm internally via ``pred_contribs=True``,
            # so we fall back to that: identical values, no dependency on
            # shap's model reader.
            if not hasattr(model, "get_booster"):
                raise
            log.warning("shap.TreeExplainer unavailable (%s) — using "
                        "XGBoost's native TreeSHAP (pred_contribs)", exc)
            self.mode = "xgb_contribs"
            self.booster = model.get_booster()

    def _contribs(self, X: np.ndarray) -> np.ndarray:
        """Raw SHAP contributions, shape (n, d) or (n, d, k).

        The bias/base term that TreeSHAP appends as a final column is
        dropped: it is constant per class and carries no feature attribution.
        """
        if self.mode == "shap":
            return np.asarray(self.explainer.shap_values(X))

        import xgboost as xgb
        raw = self.booster.predict(xgb.DMatrix(X), pred_contribs=True)
        raw = np.asarray(raw)
        if raw.ndim == 3:            # (n, k, d+1) multi-class
            return np.transpose(raw[:, :, :-1], (0, 2, 1))     # -> (n, d, k)
        return raw[:, :-1]                                     # (n, d)

    # ── global ──────────────────────────────────────────────────────────────
    def global_importance(self, X: np.ndarray, n_sample: int = 5_000,
                          seed: int = 42) -> list[tuple[str, float]]:
        """Mean |SHAP| per feature over a random sample of flows.

        A sample is used because exact TreeSHAP over 800k test flows is
        unnecessary — the ranking stabilises within a few thousand rows, and
        the sample size is reported alongside the figure.

        Returns:
            ``[(feature_name, mean_abs_shap), ...]`` sorted descending.
        """
        rng = np.random.default_rng(seed)
        idx = np.sort(rng.choice(len(X), min(n_sample, len(X)),
                                 replace=False))
        Xs = np.asarray(X[idx], dtype=np.float32)

        with Timer(f"TreeSHAP over {len(Xs):,} flows", log):
            arr = self._contribs(Xs)

        # Multi-class contributions come back as (n, d, k): average the
        # magnitude over both flows and classes to get one number per
        # feature. Binary is (n, d).
        if arr.ndim == 3:
            mean_abs = np.abs(arr).mean(axis=(0, 2))
        else:
            mean_abs = np.abs(arr).mean(axis=0)
        mean_abs = np.asarray(mean_abs).ravel()[:len(self.feature_names)]

        ranked = sorted(zip(self.feature_names, mean_abs.tolist()),
                        key=lambda t: -t[1])
        (SHAP_DIR / "global_importance.json").write_text(
            json.dumps({"n_sample": int(len(Xs)),
                        "ranking": [{"feature": f, "mean_abs_shap": v}
                                    for f, v in ranked]}, indent=2))
        log.info("Top 10 features by mean |SHAP|: %s",
                 ", ".join(f for f, _ in ranked[:10]))
        return ranked

    # ── local ───────────────────────────────────────────────────────────────
    def explain_flow(self, x: np.ndarray, top_k: int = 5
                     ) -> list[tuple[str, float]]:
        """Explain a single flow.

        Args:
            x: One flow, shape (d,) or (1, d).
            top_k: How many attributions to return.

        Returns:
            ``[(feature_name, signed_shap_value), ...]``, largest magnitude
            first. The sign matters: positive pushed the prediction towards
            the predicted class, negative pushed away from it.
        """
        x = np.asarray(x, dtype=np.float32).reshape(1, -1)
        sv = self._contribs(x)
        if sv.ndim == 3:                      # (1, d, k) -> most-driven class
            k = int(np.abs(sv[0]).sum(axis=0).argmax())
            vals = sv[0, :, k]
        elif sv.ndim == 2:
            vals = sv[0]
        else:
            vals = sv.ravel()
        vals = np.asarray(vals).ravel()[:len(self.feature_names)]
        order = np.argsort(-np.abs(vals))[:top_k]
        return [(self.feature_names[i], float(vals[i])) for i in order]

    @staticmethod
    def to_sentence(pred_class: str, confidence: float,
                    attributions: list[tuple[str, float]]) -> str:
        """Turn attributions into the sentence an analyst actually reads.

        This is the "explain this detection" feature from Charter 11A. The
        audit log stores the numbers; this renders them for a human.
        """
        if not attributions:
            return f"Classified as {pred_class} (confidence {confidence:.2f})."
        parts = [f"{name} ({'+' if v > 0 else ''}{v:.3f})"
                 for name, v in attributions]
        return (f"Classified as {pred_class} with confidence "
                f"{confidence:.2f}. Main contributing features: "
                + ", ".join(parts) + ".")


def plot_summary(model, X: np.ndarray, feature_names: list[str],
                 out_path: Path | None = None, n_sample: int = 3_000) -> Path:
    """Write the SHAP beeswarm summary plot used in the report."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import shap

    out_path = out_path or (FIGURES_DIR / "07_shap_summary.png")
    rng = np.random.default_rng(42)
    idx = np.sort(rng.choice(len(X), min(n_sample, len(X)), replace=False))
    Xs = np.asarray(X[idx], dtype=np.float32)

    arr = ShapExplainer(model, feature_names)._contribs(Xs)
    if arr.ndim == 3:
        # For multi-class, summarise by aggregating magnitude across classes.
        arr = np.abs(arr).mean(axis=-1)

    plt.figure(figsize=(12, 8))
    shap.summary_plot(arr, Xs, feature_names=feature_names, show=False,
                      max_display=20)
    plt.title("SHAP feature attributions — XGBoost detector", fontsize=13)
    plt.tight_layout()
    plt.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close()
    log.info("Wrote %s", out_path.name)
    return out_path
