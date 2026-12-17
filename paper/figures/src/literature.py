"""Literature comparison table. Values transcribed from the papers (re-checked 2026-12-17).
These are NOT a head-to-head: dataset version, sampling, families and seeds differ (see 'Setting')."""
import pandas as pd, json, sys
RES=sys.argv[1] if len(sys.argv)>1 else 'results'
lit=[
 ('Zaro 2026 [arXiv:2611.00713]','RF','Corrected CIC-IDS2017 (Liu et al.); 6 fam.; 5 seeds; 1\\% FPR',0.762),
 ('Zaro 2026','XGBoost','same',0.402),('Zaro 2026','1D-CNN','same',0.258),('Zaro 2026','FT-Transformer','same',0.228),
 ('Zaro 2026','Isolation Forest','same',0.105),('Zaro 2026','Autoencoder','same',0.046),
 ('Hadi 2026 (CoFIDS) [JAIC 10(6)]','XGB-$\\alpha$','Original MLCVE, 570k sampled; 7 fam.\\ (incl.\\ Infiltration); 3 seeds; $\\alpha{=}0.01$',0.393),
 ('Hadi 2026 (CoFIDS)','AE-$\\alpha$','same',0.331),('Hadi 2026 (CoFIDS)','CoFIDS-XGB','same',0.486),
]
pd.DataFrame(lit,columns=['source','method','setting','mean_heldout_DR']).to_csv('tables/literature_comparison.csv',index=False)
L=pd.read_csv('tables/raw_protocol_L4.csv')
ours=[(m,L[L.model==m].groupby('seed').DR.mean()) for m in ['RandomForest','XGBoost','LightGBM','KM-1024','ShieldNet','ShieldNet-LGB','ShieldNet-RF','ShieldNet-gated'] if m in L.model.unique()]
body=[]
cur=None
for src,m,setting,v in lit:
    if src.split(' [')[0].split(' (')[0]!=cur:
        cur=src.split(' [')[0].split(' (')[0]; body.append(f'\\multicolumn{{3}}{{l}}{{\\textit{{{src.split(" [")[0]}: {setting}}}}} \\\\')
    body.append(f'\\quad {m} & {v:.3f} & reported \\\\')
body.append('\\midrule'); body.append('\\multicolumn{3}{l}{\\textit{This work: original MLCVE, 2.50M flows; 6 fam.; 5 seeds; $\\alpha{=}0.01$}} \\\\')
best=max(s.mean() for _,s in ours)
for m,s in ours:
    txt=f'{s.mean():.3f} $\\pm$ {s.std(ddof=1):.3f}'; txt=f'\\textbf{{{txt}}}' if s.mean()==best else txt
    body.append(f'\\quad {m.replace("ShieldNet","\\textsc{ShieldNet}").replace("KM-1024","$k$-means density")} & {txt} & measured \\\\')
s='\n'.join(['\\begin{table}[t]','\\centering','\\caption{Mean held-out-family detection rate at a 1\\% false-alarm budget: published 2026 results vs.\\ this work. \\emph{Not a head-to-head comparison}: dataset version, sampling, held-out families and seeds differ, and e.g.\\ unseen DDoS is detected perfectly by every supervised model on the corrected release but not on the original one. Only rows within one block are comparable.}','\\label{tab:literature}','\\setlength{\\tabcolsep}{4pt}','\\resizebox{\\columnwidth}{!}{%','\\begin{tabular}{lcc}','\\toprule','Method & Mean DR $\\uparrow$ & Source \\\\','\\midrule']+body+['\\bottomrule','\\end{tabular}}','\\end{table}'])
open('tables/tab_literature.tex','w').write(s+'\n'); print('ok')
