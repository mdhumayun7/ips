import sys,time,json,pickle,os;sys.path.insert(0,'scripts');from common import *
import xgboost as xgb, lightgbm as lgb
from sklearn.cluster import MiniBatchKMeans
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler, QuantileTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import f1_score, roc_auc_score, average_precision_score
import warnings; warnings.filterwarnings('ignore')
seed=int(sys.argv[1]); A=0.01; os.makedirs('results',exist_ok=True)
X,y,f,fid,feats=load(); yb=(y!='BENIGN').astype(int); P=len(feats)
PORT=feats.index('Destination Port'); NOP=[i for i in range(P) if i!=PORT]; ALL=list(range(P))
classes=sorted(np.unique(y)); cid={c:i for i,c in enumerate(classes)}; yc=np.array([cid[c] for c in y])
rows=[]
def log(**k): k['seed']=seed; rows.append(k); print(k,flush=True)
def batched(fn,ii,bs=200000): return np.concatenate([fn(ii[a:a+bs]) for a in range(0,len(ii),bs)])
# ---------- model builders ----------
def fit_xgb(ii,cols=ALL,multi=False,n=200,d=8):
    yy=yc[ii] if multi else yb[ii]
    m=xgb.XGBClassifier(n_estimators=n,max_depth=d,learning_rate=0.1,tree_method='hist',n_jobs=2,random_state=seed)
    m.fit(X[ii][:,cols],yy); m.cols=cols; return m
def fit_lgb(ii,cols=ALL,multi=False):
    yy=yc[ii] if multi else yb[ii]
    m=lgb.LGBMClassifier(n_estimators=300,num_leaves=127,learning_rate=0.1,n_jobs=2,random_state=seed,verbose=-1)
    m.fit(X[ii][:,cols],yy); m.cols=cols; return m
def proba(m,ii): return batched(lambda j: m.predict_proba(X[j][:,m.cols]),ii)
class KM:
    def __init__(s,ii,K=1024,cols=ALL,qt=True):
        b=ii[y[ii]=='BENIGN']; s.cols=cols; s.qt=qt
        s.tf=(QuantileTransformer(n_quantiles=200,subsample=200000,random_state=seed) if qt else StandardScaler()).fit((X if qt else slogX)[b][:,cols][:200000])
        s.km=MiniBatchKMeans(K,random_state=seed,batch_size=8192,n_init=1).fit(s.tf.transform((X if qt else slogX)[b][:,cols]))
    def score(s,ii): return batched(lambda j: s.km.transform(s.tf.transform((X if s.qt else slogX)[j][:,s.cols])).min(1),ii,100000)
class ISO:
    def __init__(s,ii):
        b=ii[y[ii]=='BENIGN']; s.tf=StandardScaler().fit(slogX[b]); s.m=IsolationForest(n_estimators=200,max_samples=4096,random_state=seed,n_jobs=2).fit(s.tf.transform(slogX[b]))
    def score(s,ii): return batched(lambda j: -s.m.score_samples(s.tf.transform(slogX[j])),ii)
slogX=slog(X)
# ---------- ShieldNet fusion ----------
def fuse(s1,s2,calA,calB,mode='recal'):
    """s* = dict(name->score arrays for keys 'A','B','q'); returns fused stat for q and threshold"""
    def T(k): return np.maximum(-np.log(conf_p(s1['A'],s1[k])),-np.log(conf_p(s2['A'],s2[k])))
    if mode=='bonf':
        p=lambda k: np.minimum(2*np.minimum(conf_p(np.r_[s1['A'],s1['B']],s1[k]),conf_p(np.r_[s2['A'],s2['B']],s2[k])),1)
        return -np.log(p('q')), -np.log(A)
    tB=T('B'); tq=T('q') + 1e-9*(s1['q']/ (s1['q'].max()+1e-12))   # tie-break
    n=len(tB); thr=np.sort(tB)[int(np.ceil((n+1)*(1-A)))-1]
    return tq,thr
def metr(stat,thr,lab):
    pred=(stat>thr).astype(int); ben=lab==0
    return dict(DR=pred[~ben].mean() if (~ben).any() else np.nan, FAR=pred[ben].mean(),
                AUROC=roc_auc_score(lab,stat) if (~ben).any() and ben.any() else np.nan)
# =============== Protocol R: random stratified split ===============
t0=time.time(); tr,te=split(y,seed); trs,cal=subsample(tr,y,seed); calA,calB=cal[:50000],cal[50000:]
eff={}
def closed(name,fit_fn,multi):
    t=time.time(); m=fit_fn(); tt=time.time()-t
    pr=proba(m,te); pred=pr.argmax(1)
    yt=yc[te] if multi else yb[te]
    sc=1-pr[:,cid['BENIGN']] if multi else pr[:,1]
    scal=1-proba(m,cal)[:,cid['BENIGN']] if multi else proba(m,cal)[:,1]
    thr=np.quantile(scal,1-A)
    d=dict(protocol='R',task='multi' if multi else 'binary',model=name,F1macro=f1_score(yt,pred,average='macro'),
        AUROC=roc_auc_score(yb[te],sc),AUPRC=average_precision_score(yb[te],sc),DR_at_FAR1=(sc[yb[te]==1]>thr).mean(),FAR_real=(sc[yb[te]==0]>thr).mean(),train_s=tt)
    if multi:
        d['perclass']=f1_score(yt,pred,average=None,labels=range(len(classes))).tolist()
    log(**d); return m
sub_lin=np.random.RandomState(seed).permutation(trs)[:200000]
Zs=StandardScaler().fit(slogX[sub_lin])
class Lin:
    def __init__(s,m): s.m=m; s.cols=ALL
    def predict_proba(s,Xs): return s.m.predict_proba(Zs.transform(slog(Xs)))
for multi in (False,True):
    yy=(yc if multi else yb)
    closed('LogReg',lambda: Lin(LogisticRegression(max_iter=300,class_weight='balanced').fit(Zs.transform(slogX[sub_lin]),yy[sub_lin])),multi)
    closed('MLP',lambda: Lin(MLPClassifier((128,64),max_iter=30,early_stopping=True,random_state=seed).fit(Zs.transform(slogX[sub_lin]),yy[sub_lin])),multi)
    closed('RandomForest',lambda: (lambda m:(setattr(m,'cols',ALL),m)[1])(RandomForestClassifier(100,n_jobs=2,random_state=seed,class_weight='balanced_subsample',min_samples_leaf=1).fit(X[trs],yy[trs])),multi)
    closed('LightGBM',lambda: fit_lgb(trs,multi=multi),multi)
    mx=closed('XGBoost',lambda: fit_xgb(trs,multi=multi),multi)
    if not multi: xgbR=mx
# ShieldNet on R (binary)
km=KM(trs); s1={k:proba(xgbR,v)[:,1] for k,v in (('A',calA),('B',calB),('q',te))}; s2={k:km.score(v) for k,v in (('A',calA),('B',calB),('q',te))}
st,thr=fuse(s1,s2,calA,calB); mm=metr(st,thr,yb[te]); log(protocol='R',task='binary',model='ShieldNet',F1macro=f1_score(yb[te],(st>thr).astype(int),average='macro'),AUROC=mm['AUROC'],AUPRC=average_precision_score(yb[te],st),DR_at_FAR1=mm['DR'],FAR_real=mm['FAR'])
# efficiency (seed 0 only)
if seed==0:
    import io
    q=te[:2000]
    for name,m in (('XGBoost',xgbR),):
        b=io.BytesIO(); pickle.dump(m,b); size=len(b.getvalue())
    def lat(fn):
        ts=[]
        for j in q[:1000]:
            t=time.perf_counter(); fn(np.array([j])); ts.append((time.perf_counter()-t)*1e3)
        t=time.perf_counter(); fn(te[:200000]); thr_=200000/(time.perf_counter()-t)
        return np.median(ts),np.percentile(ts,99),thr_
    def sz(o): b=io.BytesIO(); pickle.dump(o,b); return len(b.getvalue())/1e6
    eff['XGBoost']=lat(lambda j: xgbR.predict_proba(X[j]))+(sz(xgbR),)
    eff['KM-1024']=lat(lambda j: km.score(j))+(sz(km.km)+sz(km.tf),)
    eff['ShieldNet']=lat(lambda j:(xgbR.predict_proba(X[j]),km.score(j)))+(eff['XGBoost'][3]+eff['KM-1024'][3],)
    json.dump(eff,open('results/eff_seed0.json','w'))
    # tree node counts
    nodes=sum(len(t) for t in xgbR.get_booster().get_dump()); json.dump({'xgb_dump_trees':len(xgbR.get_booster().get_dump())},open('results/xgb_meta.json','w'))
print('R done',time.time()-t0,flush=True)
# =============== Protocol L: leave-one-family-out (zero-day) ===============
FAMS=['DoS','DDoS','PortScan','BruteForce','Web','Bot']
ben_te=np.random.RandomState(seed+100).permutation(te[y[te]=='BENIGN'])[:300000]
for fam in FAMS:
    trf=trs[f[trs]!=fam]; tef=te[f[te]==fam]; q=np.r_[ben_te,tef]; lab=np.r_[np.zeros(len(ben_te)),np.ones(len(tef))].astype(int)
    S={}
    m=fit_xgb(trf); S['XGBoost']={k:proba(m,v)[:,1] for k,v in (('A',calA),('B',calB),('q',q))}
    m=fit_xgb(trf,cols=NOP); S['XGBoost-noport']={k:proba(m,v)[:,1] for k,v in (('A',calA),('B',calB),('q',q))}
    m=fit_lgb(trf); S['LightGBM']={k:proba(m,v)[:,1] for k,v in (('A',calA),('B',calB),('q',q))}
    for K in (256,1024,2048):
        kmf=KM(trf,K=K); S[f'KM-{K}']={k:kmf.score(v) for k,v in (('A',calA),('B',calB),('q',q))}
    kmf=KM(trf,K=1024,cols=NOP); S['KM-1024-noport']={k:kmf.score(v) for k,v in (('A',calA),('B',calB),('q',q))}
    kmf=KM(trf,K=1024,qt=False); S['KM-1024-zscore']={k:kmf.score(v) for k,v in (('A',calA),('B',calB),('q',q))}
    iso=ISO(trf); S['IsoForest']={k:iso.score(v) for k,v in (('A',calA),('B',calB),('q',q))}
    for name,s in S.items():
        thr=np.quantile(np.r_[s['A'],s['B']],1-A); mm=metr(s['q'],thr,lab); log(protocol='L',family=fam,model=name,**mm)
    for name,(a,b,mode) in {'ShieldNet':('XGBoost','KM-1024','recal'),'ShieldNet-bonf':('XGBoost','KM-1024','bonf'),
        'ShieldNet-K256':('XGBoost','KM-256','recal'),'ShieldNet-K2048':('XGBoost','KM-2048','recal'),
        'ShieldNet-noport':('XGBoost-noport','KM-1024-noport','recal'),'ShieldNet-zscore':('XGBoost','KM-1024-zscore','recal'),
        'ShieldNet-IF':('XGBoost','IsoForest','recal'),'XGB+LGB':('XGBoost','LightGBM','recal')}.items():
        st,thr=fuse(S[a],S[b],calA,calB,mode); log(protocol='L',family=fam,model=name,**metr(st,thr,lab))
print('L done',time.time()-t0,flush=True)
# =============== Protocol T: temporal (train Mon-Thu, test Fri) ===============
r=np.random.RandomState(seed); past=np.where(fid<=4)[0]; fut=np.where(fid>=5)[0]
trT,calT=subsample(past,y,seed); cA,cB=calT[:50000],calT[50000:]
futs=np.r_[r.permutation(fut[yb[fut]==0])[:300000],fut[yb[fut]==1]]; lab=yb[futs]
S={}
m=fit_xgb(trT); S['XGBoost']={k:proba(m,v)[:,1] for k,v in (('A',cA),('B',cB),('q',futs))}
m=fit_lgb(trT); S['LightGBM']={k:proba(m,v)[:,1] for k,v in (('A',cA),('B',cB),('q',futs))}
kmT=KM(trT); S['KM-1024']={k:kmT.score(v) for k,v in (('A',cA),('B',cB),('q',futs))}
iso=ISO(trT); S['IsoForest']={k:iso.score(v) for k,v in (('A',cA),('B',cB),('q',futs))}
for name,s in S.items():
    thr=np.quantile(np.r_[s['A'],s['B']],1-A); mm=metr(s['q'],thr,lab); log(protocol='T',model=name,**mm,**{f'DR_{c}':((s['q']>thr)[y[futs]==c]).mean() for c in ['Bot','PortScan','DDoS']})
st,thr=fuse(S['XGBoost'],S['KM-1024'],cA,cB); mm=metr(st,thr,lab); log(protocol='T',model='ShieldNet',**mm,**{f'DR_{c}':((st>thr)[y[futs]==c]).mean() for c in ['Bot','PortScan','DDoS']})
json.dump(rows,open(f'results/seed{seed}.json','w'),default=float); json.dump(classes,open('results/classes.json','w'))
print('ALL done',time.time()-t0,flush=True)
