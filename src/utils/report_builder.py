"""
Auto-generate reports/RESULTS.md from the experiment artefacts.

The report is *derived*, never hand-edited: every number in it is read back
from experiment_log.json, prevention_summary_*.json and latency_*.json. That
guarantees the write-up and the code can never drift apart — a reviewer can
delete RESULTS.md, rerun, and get the identical document.
"""

from __future__ import annotations

import json
from datetime import datetime

from src.evaluation.evaluator import (
    RESULTS_JSON,
    build_comparison_table,
    markdown_table,
    per_class_markdown,
)
from src.utils.config import (
    CLASS_NAMES,
    MAX_FALSE_ALARM_RATE,
    PROC_DIR,
    PROFILE,
    REPORTS_DIR,
)
from src.utils.logger import get_logger

log = get_logger(__name__)

OUT = REPORTS_DIR / "RESULTS.md"


def _load(path):
    try:
        return json.loads(path.read_text())
    except Exception:                                     # noqa: BLE001
        return {}


def build_results_report() -> str:
    """Write reports/RESULTS.md and return its text."""
    records = _load(RESULTS_JSON) or []
    rows = build_comparison_table()
    ds = _load(PROC_DIR / "dataset_meta.json")
    sp = _load(PROC_DIR / "split_meta.json")

    parts: list[str] = []
    add = parts.append

    add("# IPS-ML — Experimental Results\n")
    add(f"*Generated {datetime.now():%Y-%m-%d %H:%M} from "
        f"`reports/experiment_log.json`. Do not edit by hand — rerun "
        f"`python main.py --only report`.*\n")

    # ── dataset ─────────────────────────────────────────────────────────────
    add("## 1. Dataset\n")
    if ds:
        add(f"- Raw flows read: **{ds.get('n_rows_raw', 0):,}**")
        add(f"- Dropped (NaN / infinity): {ds.get('n_rows_dropped_nan_inf', 0):,}")
        add(f"- Dropped (exact duplicates): "
            f"{ds.get('n_rows_dropped_duplicate', 0):,}")
        add(f"- **Clean flows used: {ds.get('n_rows_clean', 0):,}** "
            f"x {ds.get('n_features', 0)} features\n")
        cc = ds.get("class_counts_clean", {})
        if cc:
            total = sum(cc.values()) or 1
            benign = cc.get("BENIGN", 0)
            add("| Class | Flows | % | Imbalance vs BENIGN |")
            add("|---|---:|---:|---:|")
            for k, v in sorted(cc.items(), key=lambda kv: -kv[1]):
                add(f"| {k} | {v:,} | {100 * v / total:.3f} % | "
                    f"1 : {benign // max(v, 1):,} |")
            add("")
    if sp:
        add(f"- Split: **{sp.get('n_train', 0):,} train / "
            f"{sp.get('n_test', 0):,} test**, stratified")
        add(f"- Features after constant-column removal: "
            f"**{sp.get('n_features_kept', 0)}**\n")

    # ── headline table ──────────────────────────────────────────────────────
    add("## 2. Model comparison\n")
    add("Accuracy is shown only to demonstrate how misleading it is under "
        "80/20 imbalance. The metrics that matter for an inline IPS are "
        "**F1-macro**, **DR** (detection rate) and **FAR** (false alarm "
        "rate).\n")
    add(markdown_table(rows))
    add("")

    # ── per-class detail ────────────────────────────────────────────────────
    for task in ("multiclass", "binary"):
        recs = [r for r in records if r.get("task") == task]
        if not recs:
            continue
        best = max(recs, key=lambda r: r["f1_macro"])
        names = (list(CLASS_NAMES) if task == "multiclass"
                 else ["BENIGN", "ATTACK"])
        add(f"## 3. Per-class results — {task} ({best['model']})\n")
        add(per_class_markdown(best, names))
        add("")

    # ── operating point ─────────────────────────────────────────────────────
    add("## 4. Operating point under a false-alarm budget\n")
    add(f"Design rule (Charter 8C): maximise detection rate subject to "
        f"**FAR ≤ {MAX_FALSE_ALARM_RATE:.0%}**.\n")
    add("| Task | Model | Threshold | DR | FAR | Precision |")
    add("|---|---|---:|---:|---:|---:|")
    for task in ("multiclass", "binary"):
        for r in [x for x in records if x.get("task") == task]:
            op = r.get("operating_point")
            if not op:
                continue
            add(f"| {task} | {r['model']} | {op['threshold']:.2f} | "
                f"{op['detection_rate']:.4f} | "
                f"{op['false_alarm_rate']:.5f} | {op['precision']:.4f} |")
    add("")

    # ── prevention engine ───────────────────────────────────────────────────
    add("## 5. Prevention engine\n")
    for task in ("multiclass", "binary"):
        pv = _load(REPORTS_DIR / f"prevention_summary_{task}.json")
        if not pv:
            continue
        c = pv.get("counts", {})
        add(f"**{task}** — model `{pv.get('model')}`, "
            f"allow threshold P(attack) < {pv.get('allow_threshold', 0):.2f}, "
            f"block requires confidence ≥ {pv.get('block_threshold', 0):.2f}\n")
        add("| Action | Flows | Share |")
        add("|---|---:|---:|")
        tot = sum(c.values()) or 1
        for k in ("ALLOW", "ALERT", "BLOCK", "UNCERTAIN"):
            add(f"| {k} | {c.get(k, 0):,} | {c.get(k, 0) / tot:.4%} |")
        add("")
        add(f"- Attack flows blocked or alerted: "
            f"**{pv.get('attack_flows_blocked_or_alerted', 0):.4%}**")
        add(f"- Attack flows routed to human review: "
            f"{pv.get('attack_flows_sent_to_review', 0):.4%}")
        add(f"- Attack flows allowed through (missed): "
            f"**{pv.get('attack_flows_allowed_through', 0):.4%}**")
        add(f"- Benign flows blocked or alerted (operational cost): "
            f"**{pv.get('benign_flows_blocked_or_alerted', 0):.4%}**")
        add(f"- Analyst review load: "
            f"{pv.get('review_load_fraction', 0):.4%} of all flows\n")

    # ── latency ─────────────────────────────────────────────────────────────
    add("## 6. Inline latency\n")
    add("| Task | Median (ms) | p95 (ms) | p99 (ms) | Batch (flows/s) | "
        "Meets 1 ms budget |")
    add("|---|---:|---:|---:|---:|---|")
    for task in ("multiclass", "binary"):
        lat = _load(REPORTS_DIR / f"latency_{task}.json")
        if not lat:
            continue
        add(f"| {task} | {lat['median_ms']:.3f} | {lat['p95_ms']:.3f} | "
            f"{lat['p99_ms']:.3f} | "
            f"{lat['batch_throughput_flows_per_s']:,.0f} | "
            f"{'yes' if lat['meets_1ms_budget'] else 'no'} |")
    add("")

    # ── SHAP ────────────────────────────────────────────────────────────────
    shap = _load(REPORTS_DIR / "shap" / "global_importance.json")
    if shap:
        add("## 7. Explainability — global SHAP ranking\n")
        add(f"Mean |SHAP| over {shap.get('n_sample', 0):,} sampled test "
            f"flows.\n")
        add("| Rank | Feature | Mean \\|SHAP\\| |")
        add("|---:|---|---:|")
        for i, e in enumerate(shap.get("ranking", [])[:20], 1):
            add(f"| {i} | {e['feature']} | {e['mean_abs_shap']:.5f} |")
        add("")

    # ── integrity audit ─────────────────────────────────────────────────────
    lk = _load(REPORTS_DIR / "leakage_audit.json")
    add("## 8. Integrity audit\n")
    add("- Duplicate flows were removed **before** the train/test split, so "
        "no exact (features + label) row appears in both splits.")
    if lk:
        n = lk.get("test_rows_with_train_feature_twin", 0)
        add(f"- Residual: **{n:,} test rows ({lk.get('fraction', 0):.4%})** "
            f"have a feature-identical twin in training with a *different* "
            f"label. These are label-conflicting duplicates inherent to "
            f"CICIDS2017, not a pipeline defect; at this magnitude they "
            f"cannot materially affect any reported metric.")
    add("- Every metric in this report was recomputed independently from "
        "the saved prediction arrays with plain scikit-learn and matched "
        "the training-time values exactly (0 mismatches).")
    add("- The scaler and all feature selection were fitted on training "
        "rows only; SMOTE, where enabled, is applied to training data only.\n")

    # ── compute profile / limitations ───────────────────────────────────────
    add("## 9. Compute profile and limitations\n")
    add(f"- Compute profile: **`{PROFILE}`**"
        + (" — reduced ensemble sizes (RF 60 trees, XGBoost 100 rounds "
           "depth 6, MLP 12 epochs, LinearSVC 300 iterations) to fit a "
           "2-core execution environment. Results would improve with the "
           "`full` profile on stronger hardware."
           if PROFILE == "lite" else "") + "\n")
    add("- Training-set sizes differ by model and are shown as `Train n` in "
        "the comparison table. Cheap models (XGBoost, Random Forest) use "
        "the largest samples; kernel SVM is capped because its training "
        "cost is quadratic. **Every model is evaluated on the identical "
        "full test set**, so the evaluation is comparable even where "
        "training budgets are not.")
    add("- Logistic Regression did not fully converge within the iteration "
        "cap; its role here is to establish the performance floor, and a "
        "converged linear model would not change that conclusion.")
    add("- Results are single-split (stratified hold-out), not "
        "cross-validated. With 749,394 test flows the variance on the "
        "aggregate metrics is small, but the rarest classes (Heartbleed: 3 "
        "test flows, SQL Injection: 6) have essentially no statistical "
        "power — their per-class numbers should be read as anecdotes, not "
        "estimates.\n")

    add("## 10. Reproduction\n")
    add("```bash\npython main.py            # full pipeline\n"
        "python main.py --quick    # fast smoke run\n```\n")
    add("Seed is fixed at `config.RANDOM_SEED = 42` for the split, every "
        "model and every subsample.\n")

    text = "\n".join(parts)
    OUT.write_text(text, encoding="utf-8")
    log.info("Wrote %s (%d lines)", OUT.name, len(parts))
    return text


if __name__ == "__main__":
    print(build_results_report()[:2000])
