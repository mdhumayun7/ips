# ShieldNet paper package

Submission package for the paper *"Outside the Random Split: False-Alarm-Controlled Intrusion Prevention for Unseen Attack Families and Drifting Traffic"*, built from the IPS-ML / ShieldNet project (CIC-IDS2017).

## Contents

| Folder | What is inside |
|---|---|
| `manuscript/` | `main.tex` (IEEE conference format, anonymised for double-blind review), `refs.bib`, compiled `main.pdf` |
| `report/` | `technical_report.md` (dataset audit, 2026 SOTA gap analysis, improvement log, reviewer-proofing checklist, venue advice) |
| `figures/` | Every figure as PDF (vector), SVG and 300-DPI PNG; `src/` holds the plotting scripts |
| `tables/` | Raw per-seed results (`raw_*.csv`), summary CSVs, booktabs LaTeX tables (`tab_*.tex`), `numbers.tex` (every number quoted in the prose) and `significance_shieldnet_vs_xgb.json` |
| `code/` | Every script that produced a number: `prep.py`, `common.py`, `run.py` (protocols R/L/T, ablations, efficiency), `run2.py` (one-shot refresh, action policy), `run3.py` (rolling refresh), `run4.py` (v2: fixed LightGBM, RF/random baselines, branch variants, attribution, drift gate), `audit.py` (scripted audit), `build_report.py` |

## Version 2 changes (17 Dec 2026)

- Scripted 12-point audit (`code/audit.py`, Table I of the paper)
- **Bug fixed:** LightGBM configuration diverged (15-class macro-F1 0.10). All LightGBM results re-run with a stable configuration
- Conformal (n+1) thresholds for every single detector
- New baselines: random forest and random score under zero-day
- New variants: ShieldNet with LightGBM / random-forest branch, three-way fusion
- New contribution: branch attribution of every alarm
- New contribution: drift-gated fusion under the temporal protocol
- Holm-corrected significance over six pre-declared comparisons
- Literature comparison table (re-verified published numbers, clearly marked as not head-to-head)
- One false sentence about the z-score ablation corrected

## How the numbers flow

```
data/raw/*.csv ──prep.py──> cache/cic2017.parquet
                 run.py <seed>  ──> results/seed<k>.json        (protocols R, L, T; ablations; efficiency)
                 run2.py <seed> ──> results/seed<k>_run2.json   (calibration refresh, two-level action policy)
figures/src/make_all.py results/ ──> tables/*.csv, tables/*.tex, tables/numbers.tex, figures/fig2-4
figures/src/fig1_architecture.py   ──> figures/fig1_architecture.*
```

The manuscript does not contain hand-typed result numbers. Every value comes from `tables/numbers.tex` or the `tab_*.tex` files, so re-running the pipeline updates the paper automatically.

## Reproduce

```bash
pip install pandas pyarrow scikit-learn xgboost lightgbm scipy matplotlib
# put the 8 CIC-IDS2017 MachineLearningCVE CSVs in data/raw/ (edit RAW in code/prep.py if needed)
python code/prep.py
for s in 0 1 2 3 4; do python code/run.py $s; done     # ~25 min per seed on 2 CPU cores
for s in 0 1 2 3 4; do python code/run2.py $s; python code/run3.py $s; done  # ~8 min per seed
for s in 0 1 2 3 4; do python code/run4.py $s; done    # ~21 min per seed
python code/audit.py                                    # writes results/audit.json
python figures/src/make_all.py results && python figures/src/literature.py && python figures/src/audit_table.py results
python figures/src/fig1_architecture.py && python code/build_report.py
cd manuscript && latexmk -pdf main.tex
```

The scripts expect to run from a working folder that contains `scripts/` (= `code/`), `cache/` and `results/`.

## Before you submit: checklist

1. **Read `report/technical_report.md` §1 and §6 first.** The fusion rule is already published (CoFIDS, JAIC, Nov 2026). ShieldNet significantly improves XGBoost and random forest but is statistically tied with a tuned LightGBM. Its density advantage disappears under drift unless the drift gate is used. The paper says all of this plainly. Do not soften them; reviewers will find them.
2. **Replicate on a second dataset.** Any strong security venue will ask for this. The minimum is the corrected CIC-IDS2017 release (Engelen et al. / Liu et al. 2022). Better is to add CSE-CIC-IDS2018 or CICIoT2023 too. The code is dataset-agnostic apart from the family map in `code/common.py`.
3. **Pick the venue and template.** The manuscript uses `IEEEtran` conference style. For ACM venues (CCS, AISec, RAID), switch to `acmart` with `sigconf,anonymous,review`. The tables and figures are already sized for both (3.5 in / 7.16 in).
4. **Check the page limit.** Move the hyperparameter table (appendix) or Table `tab:action` into supplementary material if needed.
5. **Anonymisation.** The PDF contains no names, no institution, no repository URL and no self-citation. Before uploading, also strip PDF metadata (`exiftool -all= main.pdf` or `qpdf`). Do not link the GitHub repo `mdhumayun7/ips` until camera-ready. Use an anonymous mirror (e.g. anonymous.4open.science) for code during review.
6. **Camera-ready.** Restore the author block, acknowledgement (supervisor, SVNIT) and code URL at the marked comment at the end of `main.tex`.

## Environment used

2 vCPU, 8 GB RAM, no GPU · Python 3.13 · scikit-learn 1.9.1 · XGBoost · LightGBM · pandas 3.0 · matplotlib 3.11 · TeX Live (pdflatex).
