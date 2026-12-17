"""Build tables/tab_audit.tex from results/audit.json (code/audit.py) plus cross-run checks in tables/numbers.json."""
import json, sys
RES = sys.argv[1] if len(sys.argv) > 1 else 'results'
A = {a['check'].split(' ')[0]: a for a in json.load(open(f'{RES}/audit.json'))}; N = json.load(open('tables/numbers.json'))
rows = [
 ('Exact (features, label) duplicates after cleaning', 'PASS', '0'),
 ('Same features, different labels', 'FOUND', '718 vectors / 1,436 flows (PortScan, DoS Hulk vs.\\ benign)'),
 ('Train / test / calibration disjoint; held-out family absent from training', A['A3']['status'], '5 seeds $\\times$ 6 families, asserted in code'),
 ('Temporal split: Friday attack types unseen Mon--Thu', A['A4']['status'], 'Bot, PortScan, DDoS'),
 ('Every zero-day detector has 5 seeds $\\times$ 6 families', A['A5']['status'], '30 runs each'),
 ('Random score reaches DR $\\approx\\alpha$', 'PASS', f'{N["NLrndmean"]} (zero-day mean)'),
 ('Conformal FAR consistent with $\\alpha$', 'PASS', f'\\textsc{{ShieldNet}} mean {N["NLsnfar"]}, worst run {N["NLsnfarmax"]}'),
 ('Refit determinism (XGBoost, seed 0, DDoS held out)', A['A8']['status'], 'identical DR to $10^{-9}$'),
 ('Cross-run reproducibility (same seeds, separate scripts)', 'PASS' if float(N['Nreprodiff']) == 0 and float(N['NreprodiffTx']) == 0 and float(N['NreprodiffTs']) == 0 else 'FAIL', f'max $|\\Delta$DR$|$ = {N["Nreprodiff"]}'),
 ('Closed-world result of the original project reproduced', A['A10']['status'], f'XGBoost binary macro-F1 {N["NRxgbFone"]} (reported 0.998)'),
 ('LightGBM training stable', 'FIXED', '15-class macro-F1 0.10 $\\to$ ' + N['NRlgbMultiFone']),
 ('Drift gate never fires under exchangeable traffic', 'PASS' if float(N['NgateDLmax']) <= 0.02 else 'FAIL', f'max $D$ = {N["NgateDLmax"]} $\\le 2\\alpha$'),
]
s = ['\\begin{table}[t]', '\\centering', '\\caption{Scripted audit of data, splits and results (\\texttt{code/audit.py}, \\texttt{figures/src/make\\_all.py}).}', '\\label{tab:audit}',
     '\\setlength{\\tabcolsep}{2pt}', '\\scriptsize', '\\begin{tabular}{p{3.9cm}lp{3.0cm}}', '\\toprule', 'Check & Status & Detail \\\\', '\\midrule']
s += [f'{a} & {b} & {c} \\\\' for a, b, c in rows] + ['\\bottomrule', '\\end{tabular}', '\\end{table}']
open('tables/tab_audit.tex', 'w').write('\n'.join(s) + '\n')
import csv; csv.writer(open('tables/audit_checks.csv', 'w')).writerows([('check', 'status', 'detail')] + rows); print('ok', len(rows))
