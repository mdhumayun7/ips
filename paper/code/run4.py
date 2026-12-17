"""v2 consolidated experiments (fixes + new contributions).
 - Fix: LightGBM diverged (multiclass macro-F1 0.10). New stable config used everywhere.
 - Fix: single-detector thresholds now use the conformal (n+1) quantile, like the fused model.
 - New: Random-forest and random-score baselines under zero-day.
 - New: supervised-branch choice (XGB / LGB / RF) + density, and 3-way fusion.
 - New: branch attribution of each detection (which p-value fired).
 - New: drift-gated fusion under the temporal protocol.
"""
import sys,time,json;sys.path.insert(0,'scripts');from common import *
import xgboost as xgb, lightgbm as lgb
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import QuantileTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import f1_score, roc_auc_score, average_precision_score
import warnings; warnings.filterwarnings('ignore')
seed=int(sys.argv[1]); A=0.01; B=0.001; KAPPA=2.0
X,y,f,fid,feats=load(); yb=(y!='BENIGN').astype(int)
classes=sorted(np.unique(y)); cid={c:i for i,c in enumerate(classes)}; yc=np.array([cid[c] for c in y])
rows=[]; t0=time.time()
def log(**k): k['seed']=seed; rows.append(k); print({a:(round(b,4) if isinstance(b,float) else b) for a,b in k.items()},flush=True)
def bt(fn,ii,bs=200000): return np.concatenate([fn(ii[a:a+bs]) for a in range(0,len(ii),bs)])
LGBKW=dict(n_estimators=300,num_leaves=63,learning_rate=0.05,class_weight='balanced',min_sum_hessian_in_leaf=1e-2)
def fit(kind,ii,multi=False):
    yy=yc[ii] if multi else yb[ii]
    if kind=='XGBoost': m=xgb.XGBClassifier(n_estimators=200,max_depth=8,learning_rate=0.1,tree_method='hist',n_jobs=2,random_state=seed)
    if kind=='LightGBM': m=lgb.LGBMClassifier(n_jobs=2,random_state=seed,verbose=-1,**LGBKW)
    if kind=='RandomForest': m=RandomForestClassifier(100,n_jobs=2,random_state=seed,class_weight='balanced_subsample')
    m.fit(X[ii],yy); return m
def P(m,ii): return bt(lambda k: m.predict_proba(X[k]),ii)
class KM:
    def __init__(s,ii):
        b=ii[y[ii]=='BENIGN']; s.tf=QuantileTransformer(n_quantiles=200,subsample=200000,random_state=seed).fit(X[b][:200000])
        s.km=MiniBatchKMeans(1024,random_state=seed,batch_size=8192,n_init=1).fit(s.tf.transform(X[b]))
    def __call__(s,ii): return bt(lambda k: s.km.transform(s.tf.transform(X[k])).min(1),ii,100000)
def cq(t,a): n=len(t); k=int(np.ceil((n+1)*(1-a)))-1; return np.sort(t)[min(k,n-1)]   # conformal quantile
def nlp(cal,s): return -np.log(conf_p(cal,s))
# ================= R: LightGBM re-run with the stable config =================
tr,te=split(y,seed); trs,cal=subsample(tr,y,seed); calA,calB=cal[:50000],cal[50000:]
for multi in (False,True):
    t=time.time(); m=fit('LightGBM',trs,multi); tt=time.time()-t
    pr=P(m,te); pred=pr.argmax(1); yt=yc[te] if multi else yb[te]
    sc=1-pr[:,cid['BENIGN']] if multi else pr[:,1]; pc=P(m,cal); scal=1-pc[:,cid['BENIGN']] if multi else pc[:,1]
    thr=cq(scal,A); d=dict(protocol='R',task='multi' if multi else 'binary',model='LightGBM',F1macro=f1_score(yt,pred,average='macro'),
        AUROC=roc_auc_score(yb[te],sc),AUPRC=average_precision_score(yb[te],sc),DR_at_FAR1=(sc[yb[te]==1]>thr).mean(),FAR_real=(sc[yb[te]==0]>thr).mean(),train_s=tt)
    if multi: d['perclass']=f1_score(yt,pred,average=None,labels=range(len(classes))).tolist()
    log(**d)
print('R done',time.time()-t0,flush=True)
# ================= L: zero-day =================
ben_te=np.random.RandomState(seed+100).permutation(te[y[te]=='BENIGN'])[:300000]
rr=np.random.RandomState(seed+7)
for fam in ['DoS','DDoS','PortScan','BruteForce','Web','Bot']:
    trf=trs[f[trs]!=fam]; assert not (f[trf]==fam).any()
    tef=te[f[te]==fam]; q=np.r_[ben_te,tef]; lab=np.r_[np.zeros(len(ben_te)),np.ones(len(tef))].astype(int)
    S={}
    for kind in ('XGBoost','LightGBM','RandomForest'):
        m=fit(kind,trf); S[kind]={k:P(m,v)[:,1] for k,v in (('A',calA),('B',calB),('q',q))}
    km=KM(trf); S['KM-1024']={k:km(v) for k,v in (('A',calA),('B',calB),('q',q))}
    S['Random']={k:rr.rand(len(v)) for k,v in (('A',calA),('B',calB),('q',q))}
    for name,s in S.items():   # single detectors, conformal threshold on A∪B
        thr=cq(np.r_[s['A'],s['B']],A); p=s['q']>thr
        log(protocol='L4',family=fam,model=name,DR=p[lab==1].mean(),FAR=p[lab==0].mean(),AUROC=roc_auc_score(lab,s['q']))
    for name,parts in {'ShieldNet':['XGBoost','KM-1024'],'ShieldNet-LGB':['LightGBM','KM-1024'],'ShieldNet-RF':['RandomForest','KM-1024'],
                       'ShieldNet-3':['XGBoost','LightGBM','KM-1024'],'XGB+LGB':['XGBoost','LightGBM']}.items():
        TB=np.max([nlp(S[c]['A'],S[c]['B']) for c in parts],0); Tq=np.max([nlp(S[c]['A'],S[c]['q']) for c in parts],0)
        Tq=Tq+1e-9*S[parts[0]]['q']; thr=cq(TB,A); p=Tq>thr
        d=dict(protocol='L4',family=fam,model=name,DR=p[lab==1].mean(),FAR=p[lab==0].mean(),AUROC=roc_auc_score(lab,Tq))
        if name=='ShieldNet':   # attribution: which branch carried the alarm (larger -log p)
            sup=nlp(S['XGBoost']['A'],S['XGBoost']['q']); den=nlp(S['KM-1024']['A'],S['KM-1024']['q'])
            hit=p&(lab==1); fa=p&(lab==0)
            d.update(attr_density_TP=(den[hit]>sup[hit]).mean() if hit.any() else np.nan, attr_density_FP=(den[fa]>sup[fa]).mean() if fa.any() else np.nan,
                     gate_D=(nlp(S['KM-1024']['A'],S['KM-1024']['B'])>-np.log(A)).mean())   # density-only static FAR on fresh benign (gate statistic)
        log(**d)
    print('fam',fam,time.time()-t0,flush=True)
# ================= T: drift-gated fusion (rolling refresh) =================
past=np.where(fid<=4)[0]; fut=np.where(fid>=5)[0]
trT,calT=subsample(past,y,seed); cA=calT[:50000]
m=fit('XGBoost',trT); km=KM(trT)
a1,a2=P(m,cA)[:,1],km(cA); f1_=P(m,fut)[:,1]; f2_=km(fut)
n1,n2=nlp(a1,f1_),nlp(a2,f2_); T=np.maximum(n1,n2)+1e-9*f1_
lab=yb[fut]; ben=lab==0; benpos=np.where(ben)[0]; CH=10000
for W in (1000,5000,20000):
    res={k:np.zeros(len(fut),bool) for k in ('XGBoost','ShieldNet','ShieldNet-gated')}; gates=[]; start=None
    for c0 in range(0,len(fut),CH):
        prev=benpos[benpos<c0][-W:]
        if len(prev)<W: continue
        start=c0 if start is None else start; sl=slice(c0,c0+CH)
        res['XGBoost'][sl]=f1_[sl]>cq(f1_[prev],A); res['ShieldNet'][sl]=T[sl]>cq(T[prev],A)
        D=(n2[prev]>-np.log(A)).mean(); g=D<=KAPPA*A; gates.append(g)
        res['ShieldNet-gated'][sl]=res['ShieldNet'][sl] if g else res['XGBoost'][sl]
    ev=np.arange(len(fut))>=start
    for k,p in res.items():
        log(protocol='T4',W=W,model=k,FAR=p[ev&ben].mean(),DR=p[ev&~ben].mean(),gate_open_frac=np.mean(gates) if k=='ShieldNet-gated' else np.nan,
            **{f'DR_{c}':p[ev&(y[fut]==c)].mean() for c in ['Bot','PortScan','DDoS']})
json.dump(rows,open(f'results/seed{seed}_run4.json','w'),default=float)
print('ALL done',time.time()-t0,flush=True)
