"""Aggregate per-seed results -> CSV + LaTeX tables + publication figures (v2).
Run from the package root:  python figures/src/make_all.py <results_dir>

Data sources (all 5 seeds, identical splits):
  seed*.json       run.py   : protocol R (except LightGBM), ablations (L), temporal (T), efficiency
  seed*_run2.json  run2.py  : one-shot calibration refresh, two-level action policy
  seed*_run3.json  run3.py  : rolling refresh, exchangeable reference
  seed*_run4.json  run4.py  : v2 fixes + new contributions -> LightGBM (R), main zero-day table (L4),
                              attribution, drift-gated fusion (T4)
"""
import json, glob, sys, re, numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
RES = sys.argv[1] if len(sys.argv) > 1 else 'results'; T = 'tables'; F = 'figures'
C = {'blue': '#257de0', 'orange': '#f47230', 'aqua': '#00b894', 'yellow': '#f2a600', 'violet': '#6a4ce2', 'red': '#ec4647', 'grey': '#666666'}
plt.rcParams.update({'font.size': 8, 'axes.titlesize': 8.5, 'axes.labelsize': 8, 'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5, 'legend.fontsize': 7.5,
                     'font.family': 'serif', 'font.serif': ['DejaVu Serif'], 'mathtext.fontset': 'dejavuserif', 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.edgecolor': '#666', 'axes.grid': True, 'grid.color': '#e5e5e5', 'grid.linewidth': 0.5, 'axes.axisbelow': True, 'pdf.fonttype': 42, 'svg.fonttype': 'none'})

def save(fig, name):
    for ext in ('pdf', 'svg'): fig.savefig(f'{F}/{name}.{ext}', bbox_inches='tight')
    fig.savefig(f'{F}/{name}.png', dpi=300, bbox_inches='tight'); plt.close(fig)

def load(pat):
    rows = []
    for p in sorted(glob.glob(f'{RES}/{pat}')): rows.extend(json.load(open(p)))
    return pd.DataFrame(rows)

df, d2, d3, d4 = load('seed[0-9].json'), load('seed[0-9]_run2.json'), load('seed[0-9]_run3.json'), load('seed[0-9]_run4.json')
NS = df.seed.nunique(); assert NS == 5 and d4.seed.nunique() == 5, 'expected 5 seeds everywhere'
classes = json.load(open(f'{RES}/classes.json'))
FAMS = ['DoS', 'DDoS', 'PortScan', 'BruteForce', 'Web', 'Bot']
FAMLAB = ['DoS', 'DDoS', 'PortScan', 'Brute force', 'Web', 'Bot']
SN = '\\textsc{ShieldNet}'
def nice(m):
    return (m.replace('ShieldNet-gated', SN + '-gated').replace('ShieldNet-LGB', SN + '-LGB').replace('ShieldNet-RF', SN + '-RF')
             .replace('ShieldNet-3', SN + '-3').replace('ShieldNet', SN).replace('KM-1024', '$k$-means density').replace('RandomForest', 'Random forest')
             .replace('IsoForest', 'Isolation Forest$^\\dagger$').replace('Random', 'Random score') if m != 'RandomForest' else 'Random forest')
def ms(s, p=4): return f'{s.mean():.{p}f} $\\pm$ {s.std(ddof=1):.{p}f}'
def rank_marks(vals, higher=True):
    o = np.argsort(vals)[::-1] if higher else np.argsort(vals); r = {}
    if len(o): r[o[0]] = 'b'
    if len(o) > 1: r[o[1]] = 'u'
    return r
def cell(t, m): return f'\\textbf{{{t}}}' if m == 'b' else (f'\\underline{{{t}}}' if m == 'u' else t)
def latex_table(path, cap, label, header, body, colspec, note='', star=False):
    env = 'table*' if star else 'table'; width = '\\textwidth' if star else '\\columnwidth'
    s = [f'\\begin{{{env}}}[t]', '\\centering', '\\caption{' + cap + '}', '\\label{' + label + '}', '\\setlength{\\tabcolsep}{3pt}',
         f'\\resizebox{{{width}}}{{!}}{{%', '\\begin{tabular}{' + colspec + '}', '\\toprule', header + ' \\\\', '\\midrule'] + body + ['\\bottomrule', '\\end{tabular}}']
    if note: s.append('\\\\[2pt]\\parbox{' + width + '}{\\footnotesize ' + note + '}')
    s.append(f'\\end{{{env}}}'); open(path, 'w').write('\n'.join(s) + '\n')
N = {'nseeds': NS}

# ======================= Table 1: closed world (R) =======================
R = df[(df.protocol == 'R') & (df.model != 'LightGBM')]
R = pd.concat([R, d4[d4.protocol == 'R']], ignore_index=True)       # LightGBM from the fixed v2 run
R.drop(columns=[c for c in R.columns if c == 'perclass']).to_csv(f'{T}/raw_protocol_R.csv', index=False)
mets = [('F1macro', 'Macro-F1'), ('AUROC', 'AUROC'), ('AUPRC', 'AUPRC'), ('DR_at_FAR1', 'DR@1\\%FAR')]
body = []
for task in ('binary', 'multi'):
    sub = R[R.task == task]; models = [m for m in ['LogReg', 'MLP', 'RandomForest', 'LightGBM', 'XGBoost', 'ShieldNet'] if m in sub.model.unique()]
    marks = {k: rank_marks([sub[sub.model == m][k].mean() for m in models]) for k, _ in mets}
    body.append(f'\\multicolumn{{5}}{{l}}{{\\textit{{{"Binary (benign vs.\\ attack)" if task == "binary" else "15-class"}}}}} \\\\')
    for i, m in enumerate(models):
        g = sub[sub.model == m]; body.append(nice(m) + ' & ' + ' & '.join(cell(ms(g[k]), marks[k].get(i, '')) for k, _ in mets) + ' \\\\')
    if task == 'binary': body.append('\\midrule')
latex_table(f'{T}/tab_protocol_R.tex', f'Closed-world results (random stratified 70/30 split), mean $\\pm$ std over {NS} seeds; all metrics $\\uparrow$. Tree ensembles are saturated and within noise of each other. Bold: best, underline: second.', 'tab:R',
            'Model & ' + ' & '.join(f'{n} $\\uparrow$' for _, n in mets), body, 'lcccc')
for m in ('XGBoost', 'LightGBM', 'RandomForest'):
    pc = R[(R.task == 'multi') & (R.model == m)].perclass.dropna()
    if len(pc):
        a = np.array(pc.tolist()); pd.DataFrame({'class': classes, 'f1_mean': a.mean(0), 'f1_std': a.std(0, ddof=1)}).to_csv(f'{T}/perclass_{m}_multiclass.csv', index=False)
g = R[(R.task == 'binary') & (R.model == 'XGBoost')]; N['RxgbFone'] = f'{g.F1macro.mean():.4f}'; N['RxgbDR'] = f'{g.DR_at_FAR1.mean():.4f}'
for m, k in (('XGBoost', 'Rxgb'), ('LightGBM', 'Rlgb'), ('RandomForest', 'Rrf')):
    N[k + 'MultiFone'] = f'{R[(R.task == "multi") & (R.model == m)].F1macro.mean():.3f}'

# ======================= Table 2: zero-day (L4, authoritative) =======================
L4 = d4[d4.protocol == 'L4'].copy(); L4.to_csv(f'{T}/raw_protocol_L4.csv', index=False)
Lold = df[df.protocol == 'L'].copy(); Lold.to_csv(f'{T}/raw_protocol_L_ablation.csv', index=False)
iso = Lold[Lold.model == 'IsoForest'].copy(); Z = pd.concat([L4, iso], ignore_index=True)
def fam_stats(D, m):
    g = D[D.model == m]; o = {fa: g[g.family == fa].DR for fa in FAMS}
    o['Mean'] = g.groupby('seed').DR.mean(); o['FAR'] = g.groupby('seed').FAR.mean(); o['FARmax'] = g.groupby('seed').FAR.max(); return o
main = ['Random', 'IsoForest', 'KM-1024', 'RandomForest', 'XGBoost', 'LightGBM', 'XGB+LGB', 'ShieldNet', 'ShieldNet-RF', 'ShieldNet-LGB', 'ShieldNet-3']
main = [m for m in main if m in Z.model.unique()]; ft = {m: fam_stats(Z, m) for m in main}
cols = FAMS + ['Mean']; marks = {c: rank_marks([ft[m][c].mean() for m in main]) for c in cols}
body = []
for i, m in enumerate(main):
    if m == 'ShieldNet': body.append('\\midrule')
    body.append(nice(m) + ' & ' + ' & '.join(cell(f'{ft[m][c].mean():.3f}', marks[c].get(i, '')) for c in cols) + f' & {ft[m]["FAR"].mean():.4f} \\\\')
# --- significance, Holm-corrected over the family of pre-declared comparisons
pairs = [('ShieldNet', 'XGBoost'), ('ShieldNet', 'LightGBM'), ('ShieldNet', 'RandomForest'), ('ShieldNet-LGB', 'LightGBM'), ('ShieldNet-RF', 'RandomForest'), ('ShieldNet-3', 'LightGBM')]
pairs = [p for p in pairs if p[0] in ft and p[1] in ft]; sig = []
for a, b in pairs:
    x, y_ = ft[a]['Mean'].sort_index().values, ft[b]['Mean'].sort_index().values; d = x - y_
    ci = stats.t.interval(0.95, len(d) - 1, loc=d.mean(), scale=stats.sem(d)) if d.std() > 0 else (d.mean(), d.mean())
    sig.append(dict(a=a, b=b, diff=d.mean(), lo=ci[0], hi=ci[1], p=stats.ttest_rel(x, y_).pvalue, wins=int((d > 0).sum()), n=len(d)))
S = pd.DataFrame(sig).sort_values('p'); k = len(S); adj = []; run = 0
for i, p in enumerate(S.p.values): run = max(run, min(1, (k - i) * p)); adj.append(run)
S['p_holm'] = adj; S = S.sort_index(); S.to_csv(f'{T}/significance_zero_day.csv', index=False)
note = 'Paired $t$-tests on per-seed mean DR, Holm-corrected over the six pre-declared comparisons: ' + '; '.join(
    f'{nice(r.a)}$-${nice(r.b)} {r["diff"]:+.3f} [{r.lo:+.3f},{r.hi:+.3f}], $p_\\mathrm{{Holm}}{{=}}{r.p_holm:.2g}$' for _, r in S.iterrows()) + '. $^\\dagger$From the ablation run (plain-quantile threshold).'
latex_table(f'{T}/tab_lofo.tex', f'Zero-day protocol (leave-one-family-out): detection rate of the held-out family at a 1\\% benign false-alarm budget, mean over {NS} seeds; all thresholds are conformal quantiles of benign calibration scores. FAR: realised benign false-alarm rate averaged over families (target 0.01; binomial s.e.\\ $\\approx$0.0005 including calibration). Bold: best, underline: second.', 'tab:lofo',
            'Detector & ' + ' & '.join(f'{c} $\\uparrow$' for c in ['DoS', 'DDoS', 'PortScan', 'BruteF.', 'Web', 'Bot', 'Mean']) + ' & FAR $\\downarrow$', body, 'l' + 'c' * 8, note=note, star=True)
pd.DataFrame({m: {c: ft[m][c].mean() for c in cols + ['FAR', 'FARmax']} for m in main}).T.to_csv(f'{T}/lofo_summary.csv')
# per-family Wilson 95% CIs on pooled counts are not possible without counts per seed -> report seed-level std
pd.DataFrame({m: {fa: f'{ft[m][fa].mean():.3f}+-{ft[m][fa].std(ddof=1):.3f}' for fa in FAMS} for m in main}).T.to_csv(f'{T}/lofo_per_family_mean_std.csv')
for m, kk in [('XGBoost', 'Lxgb'), ('LightGBM', 'Llgb'), ('RandomForest', 'Lrf'), ('KM-1024', 'Lkm'), ('IsoForest', 'Liso'), ('Random', 'Lrnd'),
              ('ShieldNet', 'Lsn'), ('ShieldNet-LGB', 'Lsnlgb'), ('ShieldNet-RF', 'Lsnrf'), ('ShieldNet-3', 'Lsnthree'), ('XGB+LGB', 'Lxl')]:
    if m in ft:
        N[kk + 'mean'] = f'{ft[m]["Mean"].mean():.3f}'; N[kk + 'far'] = f'{ft[m]["FAR"].mean():.4f}'; N[kk + 'farmax'] = f'{ft[m]["FARmax"].max():.4f}'
        for fa in FAMS: N[kk + fa] = f'{ft[m][fa].mean():.3f}'
for _, r in S.iterrows():
    kk = 'sig' + re.sub(r'[^A-Za-z]', '', (r.a.replace('ShieldNet', 'SN') + 'vs' + r.b).replace('3', 'three'))
    N[kk + 'd'] = f'{r["diff"]:+.3f}'; N[kk + 'lo'] = f'{r.lo:+.3f}'; N[kk + 'hi'] = f'{r.hi:+.3f}'; N[kk + 'p'] = f'{r.p_holm:.2g}'; N[kk + 'w'] = f'{r.wins}'
# cross-run reproducibility: run.py ShieldNet vs run4 ShieldNet (same seeds, same models)
a = Lold[Lold.model == 'ShieldNet'].set_index(['seed', 'family']).DR; b = L4[L4.model == 'ShieldNet'].set_index(['seed', 'family']).DR
N['reprodiff'] = f'{(a - b.reindex(a.index)).abs().max():.1e}'

# ======================= Table 3: ablation (run.py L) =======================
abl = [('ShieldNet', 'Full model (XGB + $k$-means, $K{=}1024$, quantile space, recalibrated max-$p$)'),
       ('XGBoost', '\\quad $-$ density branch (supervised only)'), ('KM-1024', '\\quad $-$ supervised branch (density only)'),
       ('ShieldNet-bonf', '\\quad recalibration $\\to$ Bonferroni min-$p$'), ('ShieldNet-zscore', '\\quad quantile space $\\to$ z-scored log space'),
       ('ShieldNet-K256', '\\quad $K{=}1024 \\to 256$'), ('ShieldNet-K2048', '\\quad $K{=}1024 \\to 2048$ (sensitivity only)'),
       ('ShieldNet-IF', '\\quad density $\\to$ Isolation Forest'), ('ShieldNet-noport', '\\quad $-$ Destination Port feature')]
ab = {m: fam_stats(Lold, m) for m, _ in abl}; full = ab['ShieldNet']['Mean'].sort_index().values; body = []
for m, desc in abl:
    v = ab[m]['Mean'].sort_index(); dl = '' if m == 'ShieldNet' else f'{(v.values - full).mean():+.3f}'
    pv = '' if m == 'ShieldNet' else f'{stats.ttest_rel(full, v.values).pvalue:.2g}'
    body.append(f'{desc} & {ms(v, 3)} & {dl} & {pv} & {ab[m]["FAR"].mean():.4f} \\\\')
latex_table(f'{T}/tab_ablation.tex', f'Ablation under the zero-day protocol (mean held-out-family DR at $\\alpha{{=}}0.01$, mean $\\pm$ std over {NS} seeds; $p$: paired $t$-test vs.\\ full model, uncorrected).', 'tab:ablation',
            'Variant & Mean DR $\\uparrow$ & $\\Delta$ & $p$ & FAR $\\downarrow$', body, 'lcccc')
pd.DataFrame({m: {'mean_DR': ab[m]['Mean'].mean(), 'std': ab[m]['Mean'].std(ddof=1), 'FAR': ab[m]['FAR'].mean()} for m, _ in abl}).T.to_csv(f'{T}/ablation.csv')
N['ablKtwo'] = f'{ab["ShieldNet-K2048"]["Mean"].mean():.3f}'; N['ablnoport'] = f'{ab["ShieldNet-noport"]["Mean"].mean():.3f}'
N['ablzs'] = f'{ab["ShieldNet-zscore"]["Mean"].mean():.3f}'; N['ablbonf'] = f'{ab["ShieldNet-bonf"]["Mean"].mean():.3f}'
N['Lxgbnpmean'] = f'{fam_stats(Lold, "XGBoost-noport")["Mean"].mean():.3f}'

# ======================= Table: branch attribution =======================
A = L4[L4.model == 'ShieldNet']; body = []
for fa, fl in zip(FAMS, FAMLAB):
    g = A[A.family == fa]; body.append(f'{fl} & {g.attr_density_TP.mean():.2f} & {g.attr_density_FP.mean():.2f} & {g.DR.mean():.3f} \\\\')
latex_table(f'{T}/tab_attribution.tex', 'Branch attribution of \\textsc{ShieldNet} alarms in the zero-day protocol: share of true detections (TP) and false alarms (FP) whose fused statistic was set by the density branch ($-\\log p_2 > -\\log p_1$), mean over seeds.', 'tab:attr',
            'Held-out family & Density share of TP & Density share of FP & DR $\\uparrow$', body, 'lccc')
A[['seed', 'family', 'attr_density_TP', 'attr_density_FP', 'gate_D']].to_csv(f'{T}/attribution.csv', index=False)
N['attrFP'] = f'{A.attr_density_FP.mean():.2f}'; N['attrTPDDoS'] = f'{A[A.family == "DDoS"].attr_density_TP.mean():.2f}'
N['attrTPBF'] = f'{A[A.family == "BruteForce"].attr_density_TP.mean():.2f}'; N['attrTPWeb'] = f'{A[A.family == "Web"].attr_density_TP.mean():.2f}'
N['gateDL'] = f'{A.gate_D.mean():.4f}'; N['gateDLmax'] = f'{A.gate_D.max():.4f}'; assert A.gate_D.max() <= 0.02, 'gate would close under exchangeability; Fig 5 assumption invalid'

# ======================= Table 4: temporal =======================
Tp = df[df.protocol == 'T']; Tp.to_csv(f'{T}/raw_protocol_T.csv', index=False)
tm = [m for m in ['IsoForest', 'KM-1024', 'LightGBM', 'XGBoost', 'ShieldNet'] if m in Tp.model.unique()]
tc = [('DR', 'DR (all)', True), ('DR_Bot', 'Bot', True), ('DR_PortScan', 'PortScan', True), ('DR_DDoS', 'DDoS', True), ('FAR', 'FAR', False)]
marks = {k: rank_marks([Tp[Tp.model == m][k].mean() for m in tm], h) for k, _, h in tc}; body = []
for i, m in enumerate(tm):
    g = Tp[Tp.model == m]; body.append(nice(m).replace('$^\\dagger$', '') + ' & ' + ' & '.join(cell(f'{g[k].mean():.3f}', marks[k].get(i, '')) for k, _, _ in tc) + ' \\\\')
latex_table(f'{T}/tab_temporal.tex', f'Temporal protocol: train Monday--Thursday, test Friday (Bot, PortScan, DDoS all unseen). Static thresholds from Monday--Thursday benign calibration at $\\alpha{{=}}0.01$; mean over {NS} seeds. LightGBM here uses the original (pre-fix) configuration.', 'tab:temporal',
            'Detector & ' + ' & '.join(f'{n} {"$\\uparrow$" if h else "$\\downarrow$"}' for _, n, h in tc), body, 'lccccc')
for m, kk in (('XGBoost', 'Txgb'), ('ShieldNet', 'Tsn'), ('KM-1024', 'Tkm')):
    g = Tp[Tp.model == m]; N[kk + 'far'] = f'{g.FAR.mean():.4f}'; N[kk + 'dr'] = f'{g.DR.mean():.3f}'

# ======================= Table 5: refresh + gating =======================
d2.to_csv(f'{T}/raw_run2.csv', index=False); d3.to_csv(f'{T}/raw_run3.csv', index=False)
TR = d2[d2.protocol == 'T-refresh']; T4 = d4[d4.protocol == 'T4']; T4.to_csv(f'{T}/raw_protocol_T4_gated.csv', index=False)
def row(desc, g): return f'{desc} & {ms(g.FAR, 4)} & {ms(g.DR, 3)}'
body = []
for model in ('XGBoost', 'ShieldNet'):
    body.append(f'\\multicolumn{{3}}{{l}}{{\\textit{{{nice(model)}}}}} \\\\')
    body.append(row('\\quad Static (Mon--Thu calibration)', TR[(TR.W == 0) & (TR.model == model)]) + ' \\\\')
    for W in (1000, 5000, 20000): body.append(row(f'\\quad One-shot, first {W // 1000}k Friday benign', TR[(TR.W == W) & (TR.model == model)]) + ' \\\\')
    for W in (1000, 5000, 20000): body.append(row(f'\\quad Rolling, last {W // 1000}k benign', d3[(d3.protocol == 'T-rolling') & (d3.W == W) & (d3.model == model)]) + ' \\\\')
    body.append(row('\\quad Reference: random 5k Friday benign', d3[(d3.protocol == 'T-random5k') & (d3.model == model)]) + ' \\\\')
body.append(f'\\multicolumn{{3}}{{l}}{{\\textit{{{SN}-gated (density branch disabled when its drift statistic $D>2\\alpha$)}}}} \\\\')
for W in (1000, 5000, 20000):
    g = T4[(T4.W == W) & (T4.model == 'ShieldNet-gated')]; body.append(row(f'\\quad Rolling, last {W // 1000}k benign (gate open {g.gate_open_frac.mean():.0%})', g).replace('%', '\\%') + ' \\\\')
latex_table(f'{T}/tab_refresh.tex', 'Calibration refresh and drift gating under the temporal protocol (train Mon--Thu, test Fri; models frozen). One-shot: thresholds re-estimated once on the first $W$ benign Friday flows. Rolling: each 10k-flow chunk is thresholded on the last $W$ verified benign flows. Gated: same rolling thresholds, but the density branch is switched off for a chunk when its own false-alarm rate on the recent benign window exceeds $2\\alpha$. Target FAR 0.01.', 'tab:refresh',
            'Calibration & FAR $\\downarrow$ & DR $\\uparrow$', body, 'lcc')
for W in (0, 1000, 5000, 20000):
    for mdl, kk in (('XGBoost', 'x'), ('ShieldNet', 's')): N[f'one{kk}FAR{W // 1000}k'] = f'{TR[(TR.W == W) & (TR.model == mdl)].FAR.mean():.4f}'
for W in (1000, 5000, 20000):
    for mdl, kk in (('XGBoost', 'x'), ('ShieldNet', 's')):
        g = d3[(d3.protocol == 'T-rolling') & (d3.W == W) & (d3.model == mdl)]; N[f'rol{kk}FAR{W // 1000}k'] = f'{g.FAR.mean():.4f}'; N[f'rol{kk}DR{W // 1000}k'] = f'{g.DR.mean():.3f}'
    g = T4[(T4.W == W) & (T4.model == 'ShieldNet-gated')]; N[f'gatFAR{W // 1000}k'] = f'{g.FAR.mean():.4f}'; N[f'gatDR{W // 1000}k'] = f'{g.DR.mean():.3f}'; N[f'gatOpen{W // 1000}k'] = f'{100 * g.gate_open_frac.mean():.0f}'
for mdl, kk in (('XGBoost', 'x'), ('ShieldNet', 's')):
    g = d3[(d3.protocol == 'T-random5k') & (d3.model == mdl)]; N[f'rnd{kk}FAR'] = f'{g.FAR.mean():.4f}'; N[f'rnd{kk}DR'] = f'{g.DR.mean():.3f}'
# consistency: run3 rolling vs run4 rolling (same models & seeds) must match
for mdl in ('XGBoost', 'ShieldNet'):
    a = d3[(d3.protocol == 'T-rolling') & (d3.model == mdl)].set_index(['seed', 'W']).DR; b = T4[T4.model == mdl].set_index(['seed', 'W']).DR
    N['reprodiffT' + ('x' if mdl == 'XGBoost' else 's')] = f'{(a - b.reindex(a.index)).abs().max():.1e}'

# ======================= Table 6: action policy =======================
RA = d2[d2.protocol == 'R-action']
body = [f'{n} & {ms(RA[k], 5)} \\\\' for k, n in [('false_block', 'Benign flows blocked ($\\downarrow$, budget 0.001)'), ('false_alert', 'Benign flows alerted only ($\\downarrow$)'),
        ('atk_block', 'Attack flows blocked ($\\uparrow$)'), ('atk_alert', 'Attack flows alerted only'), ('atk_miss', 'Attack flows allowed ($\\downarrow$)')]]
latex_table(f'{T}/tab_action.tex', f'Two-level prevention policy (BLOCK at $\\beta{{=}}0.001$, ALERT at $\\alpha{{=}}0.01$) on the closed-world test set, mean $\\pm$ std over {RA.seed.nunique()} seeds.', 'tab:action', 'Quantity & Value', body, 'lc')
N['actFB'] = f'{RA.false_block.mean():.5f}'; N['actBlk'] = f'{RA.atk_block.mean():.4f}'; N['actMiss'] = f'{RA.atk_miss.mean():.5f}'

# ======================= Table 7: efficiency =======================
eff = json.load(open(f'{RES}/eff_seed0.json')); body = []
for m, (med, p99, thr, mb) in eff.items():
    body.append(f'{nice(m).replace("$k$-means density", "$k$-means ($K{=}1024$)")} & {med:.3f} & {p99:.3f} & {thr / 1e3:,.0f} & {mb:.2f} \\\\')
latex_table(f'{T}/tab_efficiency.tex', 'Inference cost on 2 CPU cores (no GPU), seed 0. Single-flow latency in ms, batch throughput in thousand flows/s, serialized size in MB.', 'tab:eff',
            'Component & Median $\\downarrow$ & p99 $\\downarrow$ & Throughput $\\uparrow$ & Size $\\downarrow$', body, 'lcccc')
pd.DataFrame(eff, index=['median_ms', 'p99_ms', 'flows_per_s', 'size_MB']).T.to_csv(f'{T}/efficiency.csv')
R[R.task == 'binary'].groupby('model').train_s.mean().to_csv(f'{T}/train_time_binary_s.csv')
N['effXmed'] = f'{eff["XGBoost"][0]:.3f}'; N['effSmed'] = f'{eff["ShieldNet"][0]:.3f}'; N['effSthr'] = f'{eff["ShieldNet"][2] / 1e3:,.0f}'; N['effSmb'] = f'{eff["ShieldNet"][3]:.2f}'

# ======================= Figures =======================
# Fig 2: zero-day gap (L4)
fig, ax = plt.subplots(figsize=(7.16, 2.35))
ms_ = [('RandomForest', C['violet'], 'Random forest'), ('XGBoost', C['blue'], 'XGBoost'), ('KM-1024', C['orange'], '$k$-means density (benign-only)'), ('ShieldNet', C['aqua'], 'ShieldNet (fused)')]
x = np.arange(len(FAMS)); w = 0.2
for j, (m, c, l) in enumerate(ms_):
    g = L4[L4.model == m]; mu = [g[g.family == fa].DR.mean() for fa in FAMS]; sd = [g[g.family == fa].DR.std(ddof=1) for fa in FAMS]
    ax.bar(x + (j - 1.5) * w, mu, w - 0.03, yerr=sd, color=c, label=l, error_kw=dict(lw=0.7, capsize=1.5, ecolor='#333'))
xr = R[(R.model == 'XGBoost') & (R.task == 'binary')].DR_at_FAR1.mean()
ax.axhline(xr, color=C['grey'], ls='--', lw=0.8); ax.text(-0.45, xr + 0.015, f'closed-world XGBoost DR = {xr:.3f}', ha='left', va='bottom', fontsize=7, color='#333')
ax.set_xticks(x); ax.set_xticklabels(FAMLAB); ax.set_ylabel('DR of held-out family\n@ FAR = 1%'); ax.set_ylim(0, 1.12)
ax.legend(ncol=4, loc='upper center', bbox_to_anchor=(0.5, 1.22), frameon=False); save(fig, 'fig2_zero_day_gap')
# Fig 3: FAR control
fig, axs = plt.subplots(1, 2, figsize=(7.16, 2.5), gridspec_kw=dict(wspace=0.38))
ax = axs[0]
for j, (m, c, l) in enumerate([('XGBoost', C['blue'], 'XGBoost'), ('ShieldNet', C['aqua'], 'ShieldNet')]):
    g = L4[L4.model == m]; ax.scatter(np.arange(len(FAMS)) + (j - .5) * 0.25, [g[g.family == fa].FAR.mean() for fa in FAMS], s=22, color=c, label=l, zorder=3, edgecolor='white', linewidth=0.8)
ax.axhline(0.01, color=C['red'], lw=0.8, ls='--'); ax.text(5.45, 0.00915, 'budget $\\alpha$', ha='right', va='bottom', fontsize=7, color=C['red'])
ax.set_xticks(range(len(FAMS))); ax.set_xticklabels(['DoS', 'DDoS', 'PS', 'BF', 'Web', 'Bot']); ax.set_ylabel('Realised benign FAR'); ax.set_ylim(0.009, 0.011)
ax.set_title('(a) Exchangeable split: FAR held', loc='left'); ax.legend(frameon=False, loc='upper center', ncol=2, bbox_to_anchor=(0.5, -0.18))
ax = axs[1]; Ws = [1000, 5000, 20000]; xs = np.arange(len(Ws))
for model, c, mk in (('XGBoost', C['blue'], 'o'), ('ShieldNet', C['aqua'], 's')):
    st = TR[(TR.W == 0) & (TR.model == model)].FAR.mean()
    ax.plot(xs, [TR[(TR.W == W) & (TR.model == model)].FAR.mean() for W in Ws], ls='--', marker=mk, color=c, lw=1.2, ms=4, mfc='white', label=f'{model}: one-shot')
    ax.plot(xs, [d3[(d3.protocol == 'T-rolling') & (d3.W == W) & (d3.model == model)].FAR.mean() for W in Ws], ls='-', marker=mk, color=c, lw=2, ms=4, label=f'{model}: rolling')
    ax.scatter([-0.6], [st], marker=mk, color=c, s=18, zorder=3)
ax.axhline(0.01, color=C['red'], lw=0.8, ls=':'); ax.text(-0.75, 0.0093, 'budget', color=C['red'], fontsize=7, ha='left', va='top')
ax.set_xticks([-0.6] + list(xs)); ax.set_xticklabels(['static'] + [f'{W // 1000}k' for W in Ws]); ax.set_xlabel('Benign calibration flows $W$ (Friday)')
ax.set_ylabel('Realised benign FAR'); ax.set_yscale('log'); ax.set_yticks([0.008, 0.01, 0.02, 0.04, 0.08]); ax.set_yticklabels(['0.008', '0.01', '0.02', '0.04', '0.08']); ax.minorticks_off(); ax.set_ylim(0.007, 0.1)
ax.legend(frameon=False, fontsize=6.3, ncol=2, loc='upper center', bbox_to_anchor=(0.5, -0.32)); ax.set_title('(b) Temporal drift: refresh strategies', loc='left')
save(fig, 'fig3_far_control')
# Fig 4: ablation
fig, ax = plt.subplots(figsize=(3.5, 2.6))
lab = {'ShieldNet': 'Full ShieldNet', 'XGBoost': '– density branch', 'KM-1024': '– supervised branch', 'ShieldNet-bonf': 'Bonferroni fusion', 'ShieldNet-zscore': 'z-score space',
       'ShieldNet-K256': 'K = 256', 'ShieldNet-K2048': 'K = 2048', 'ShieldNet-IF': 'Isolation Forest density', 'ShieldNet-noport': '– Destination Port'}
names = [a for a, _ in abl][::-1]; mu = [ab[n]['Mean'].mean() for n in names]; sd = [ab[n]['Mean'].std(ddof=1) for n in names]
ax.barh(range(len(names)), mu, xerr=sd, color=[C['aqua'] if n == 'ShieldNet' else C['blue'] for n in names], height=0.62, error_kw=dict(lw=0.7, capsize=1.5))
for i, (v, e) in enumerate(zip(mu, sd)): ax.text(v + e + 0.012, i, f'{v:.3f}', va='center', fontsize=7)
ax.set_yticks(range(len(names))); ax.set_yticklabels([lab[n] for n in names]); ax.set_xlabel('Mean held-out-family DR @ FAR = 1%'); ax.set_xlim(0, max(mu) * 1.3); ax.grid(axis='y', visible=False)
save(fig, 'fig4_ablation')
# Fig 5: accuracy under drift vs. stationarity (the gating contribution)
fig, ax = plt.subplots(figsize=(3.5, 2.3))
W = 5000; items = [('XGBoost', C['blue'], 'XGBoost'), ('ShieldNet', C['aqua'], 'ShieldNet'), ('ShieldNet-gated', C['violet'], 'ShieldNet-gated')]
zero = {'XGBoost': ft['XGBoost']['Mean'], 'ShieldNet': ft['ShieldNet']['Mean'], 'ShieldNet-gated': ft['ShieldNet']['Mean']}   # gate stays open under exchangeability (see gate_D)
for j, (m, c, l) in enumerate(items):
    drift = T4[(T4.W == W) & (T4.model == m)].DR
    ax.bar([j * 0.27, 1.2 + j * 0.27], [zero[m].mean(), drift.mean()], 0.24, yerr=[zero[m].std(ddof=1), drift.std(ddof=1)], color=c, label=l, error_kw=dict(lw=0.7, capsize=1.5))
ax.set_xticks([0.27, 1.47]); ax.set_xticklabels(['Zero-day\n(stationary benign)', 'Friday, rolling refresh\n(drifting benign, W = 5k)']); ax.set_ylabel('Detection rate @ FAR ≈ 1%'); ax.set_ylim(0, 0.75)
ax.legend(frameon=False, ncol=3, loc='upper center', bbox_to_anchor=(0.5, 1.2), fontsize=6.5); save(fig, 'fig5_gating')

# ======================= numbers.tex =======================
def mac(k): return 'N' + re.sub(r'[^A-Za-z]', '', k.replace('0', 'Z').replace('1', 'O').replace('5', 'F').replace('2', 'T'))
seen = {}
for k in N:
    mk = mac(k); assert mk not in seen, f'macro clash {k} vs {seen[mk]}'; seen[mk] = k
with open(f'{T}/numbers.tex', 'w') as fh:
    for k, v in N.items(): fh.write(f'\\newcommand{{\\{mac(k)}}}{{{v}}}\n')
json.dump({mac(k): v for k, v in N.items()}, open(f'{T}/numbers.json', 'w'), indent=1, default=str)
print('done; seeds =', NS, '; macros =', len(N))
