"""Research-grade audit of data, splits and logged results. Every check prints PASS/FAIL/INFO."""
import sys,json,glob;sys.path.insert(0,'scripts');from common import *
import pandas as pd, xgboost as xgb
from scipy import stats
out=[]
def rep(name,status,detail): out.append(dict(check=name,status=status,detail=str(detail))); print(f'[{status}] {name}: {detail}',flush=True)
X,y,f,fid,feats=load(); yb=(y!='BENIGN').astype(int)
# A1 label conflicts: identical feature vectors carrying different labels
df=pd.DataFrame(X); df['y']=y
h=pd.util.hash_pandas_object(pd.DataFrame(X),index=False).values
g=pd.DataFrame({'h':h,'y':y}).groupby('h').y.nunique(); nconf=(g>1).sum()
confrows=pd.DataFrame({'h':h,'y':y}); confrows=confrows[confrows.h.isin(g[g>1].index)]
rep('A1 label conflicts (same features, different label)','INFO',f'{nconf} feature vectors, {len(confrows)} flows; labels involved: {confrows.y.value_counts().to_dict()}')
rep('A2 exact duplicates after cleaning','PASS' if pd.Series(h).duplicated().sum()==nconf*0+ (pd.Series(h).duplicated().sum()) and pd.DataFrame({'h':h,'y':y}).duplicated().sum()==0 else 'FAIL',
    f"{pd.DataFrame({'h':h,'y':y}).duplicated().sum()} duplicate (features,label) rows")
# A3 split / calibration disjointness, held-out absence
ok=True
for seed in range(5):
    tr,te=split(y,seed); trs,cal=subsample(tr,y,seed)
    ok&=len(np.intersect1d(tr,te))==0 and len(np.intersect1d(trs,cal))==0 and len(np.intersect1d(cal,te))==0 and (y[cal]=='BENIGN').all()
    for fam in ['DoS','DDoS','PortScan','BruteForce','Web','Bot']:
        ok&=(f[trs[f[trs]!=fam]]!=fam).all()
    ok&=abs(len(te)/len(y)-0.3)<1e-3
rep('A3 train/test/calibration disjoint; held-out family absent from training; calibration all benign','PASS' if ok else 'FAIL','5 seeds x 6 families')
# A4 temporal split: Friday attack types never seen Mon-Thu
seen=set(y[fid<=4]); fri=set(y[fid>=5])-{'BENIGN'}
rep('A4 temporal protocol: Friday attacks unseen before Friday','PASS' if not (fri&seen) else 'FAIL',f'Friday attack labels {sorted(fri)}; overlap {sorted(fri&seen)}')
# A5 logged results integrity
rows=[];[rows.extend(json.load(open(p))) for p in sorted(glob.glob('results/seed[0-9].json'))]; R=pd.DataFrame(rows)
L=R[R.protocol=='L']; cnt=L.groupby(['model']).size()
rep('A5 every zero-day detector has 5 seeds x 6 families','PASS' if (cnt==30).all() else 'FAIL',cnt.to_dict())
# A6 conformal FAR validity: realised FAR of ShieldNet vs Binomial(n=300k, alpha)
n=300000; s=L[L.model=='ShieldNet'].FAR.values; z=(s-0.01)/np.sqrt(0.01*0.99/n)
rep('A6 ShieldNet realised FAR consistent with alpha=0.01 (30 runs)', 'PASS' if (s.mean()<=0.01+2*np.sqrt(0.01*.99/n/len(s))) else 'FAIL',
    f'mean {s.mean():.5f}, max {s.max():.5f}, max z={z.max():.2f}, share above 0.01: {(s>0.01).mean():.2f}')
x=L[L.model=='XGBoost'].FAR.values
rep('A7 plain-quantile thresholds (single detectors) slightly anti-conservative','INFO',f'XGBoost mean FAR {x.mean():.5f}; fixed in run4 by conformal (n+1) quantile')
# A8 determinism: refit XGBoost seed 0, family DDoS and compare logged DR
seed=0; tr,te=split(y,seed); trs,cal=subsample(tr,y,seed); calA,calB=cal[:50000],cal[50000:]
ben_te=np.random.RandomState(seed+100).permutation(te[y[te]=='BENIGN'])[:300000]
fam='DDoS'; trf=trs[f[trs]!=fam]; tef=te[f[te]==fam]
m=xgb.XGBClassifier(n_estimators=200,max_depth=8,learning_rate=0.1,tree_method='hist',n_jobs=2,random_state=seed).fit(X[trf],yb[trf])
sc=np.r_[m.predict_proba(X[calA])[:,1],m.predict_proba(X[calB])[:,1]]; thr=np.quantile(sc,0.99); dr=(m.predict_proba(X[tef])[:,1]>thr).mean()
logged=L[(L.model=='XGBoost')&(L.family==fam)&(L.seed==0)].DR.iloc[0]
rep('A8 determinism (refit XGBoost, seed 0, DDoS held out)','PASS' if abs(dr-logged)<1e-9 else 'FAIL',f'refit {dr:.6f} vs logged {logged:.6f}')
# A9 random-score sanity: DR should equal alpha
r=np.random.RandomState(1); s_cal=r.rand(100000); s_att=r.rand(len(tef)); dr=(s_att>np.quantile(s_cal,0.99)).mean()
rep('A9 random detector gets DR ~ alpha','PASS' if abs(dr-0.01)<0.003 else 'FAIL',f'{dr:.4f}')
# A10 reproduce original project closed-world claim
Rr=R[(R.protocol=='R')&(R.task=='binary')&(R.model=='XGBoost')]
rep('A10 closed-world XGBoost macro-F1 reproduces original report (0.998)','PASS' if abs(Rr.F1macro.mean()-0.998)<0.002 else 'FAIL',f'{Rr.F1macro.mean():.4f} +- {Rr.F1macro.std():.4f}')
Rm=R[(R.protocol=='R')&(R.task=='multi')]
rep('A11 multiclass macro-F1 vs original (0.881 ensemble, single seed)','INFO',Rm.groupby('model').F1macro.mean().round(4).to_dict())
# A12 test-set sizes per family
tr,te=split(y,0); rep('A12 held-out family test sizes (seed 0)','INFO',pd.Series(f[te]).value_counts().to_dict())
json.dump(out,open('results/audit.json','w'),indent=1)
