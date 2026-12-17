# Rolling calibration refresh under temporal drift (Friday streamed in time order)
import sys,json;sys.path.insert(0,'scripts');from common import *
import xgboost as xgb
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import QuantileTransformer
import warnings; warnings.filterwarnings('ignore')
seed=int(sys.argv[1]); ALPHA=0.01; BETA=0.001
X,y,f,fid,feats=load(); yb=(y!='BENIGN').astype(int); rows=[]
def log(**k): k['seed']=seed; rows.append(k); print(k,flush=True)
def bt(fn,ii,bs=200000): return np.concatenate([fn(ii[a:a+bs]) for a in range(0,len(ii),bs)])
past=np.where(fid<=4)[0]; fut=np.where(fid>=5)[0]
trT,calT=subsample(past,y,seed); A_=calT[:50000]
m=xgb.XGBClassifier(n_estimators=200,max_depth=8,learning_rate=0.1,tree_method='hist',n_jobs=2,random_state=seed).fit(X[trT],yb[trT])
s1=lambda j: bt(lambda k:m.predict_proba(X[k])[:,1],j)
b=trT[y[trT]=='BENIGN']; qt=QuantileTransformer(n_quantiles=200,subsample=200000,random_state=seed).fit(X[b][:200000])
km=MiniBatchKMeans(1024,random_state=seed,batch_size=8192,n_init=1).fit(qt.transform(X[b]))
s2=lambda j: bt(lambda k: km.transform(qt.transform(X[k])).min(1),j,100000)
a1,a2=np.sort(s1(A_)),np.sort(s2(A_))
f1,f2=s1(fut),s2(fut); T=np.maximum(-np.log(conf_p(a1,f1)),-np.log(conf_p(a2,f2)))+1e-9*f1
lab=yb[fut]; ben=lab==0; ylab=y[fut]
def qthr(t,a): n=len(t); k=int(np.ceil((n+1)*(1-a)))-1; return np.sort(t)[min(k,n-1)]
CH=10000
for W in (1000,5000,20000):
    for name,sc in (('XGBoost',f1),('ShieldNet',T)):
        pred=np.zeros(len(fut),bool); blk=np.zeros(len(fut),bool); start=None
        benpos=np.where(ben)[0]
        for c0 in range(0,len(fut),CH):
            prev=benpos[benpos<c0][-W:]
            if len(prev)<W: continue
            if start is None: start=c0
            th=qthr(sc[prev],ALPHA); sl=slice(c0,c0+CH); pred[sl]=sc[sl]>th
            if name=='ShieldNet': blk[sl]=(sc[sl]>qthr(sc[prev],BETA))&(f1[sl]>np.quantile(f1[prev],1-BETA))
        ev=np.arange(len(fut))>=start
        log(protocol='T-rolling',W=W,model=name,FAR=pred[ev&ben].mean(),DR=pred[ev&~ben].mean(),false_block=blk[ev&ben].mean() if name=='ShieldNet' else np.nan,
            **{f'DR_{c}':pred[ev&(ylab==c)].mean() for c in ['Bot','PortScan','DDoS']})
# exchangeable reference: random 5k Friday benign as calibration, evaluate on the rest
r=np.random.RandomState(seed); bi=r.permutation(np.where(ben)[0]); cal=bi[:5000]; ev=np.ones(len(fut),bool); ev[cal]=False
for name,sc in (('XGBoost',f1),('ShieldNet',T)):
    p=sc>qthr(sc[cal],ALPHA); log(protocol='T-random5k',model=name,FAR=p[ev&ben].mean(),DR=p[ev&~ben].mean())
# static (no refresh) for reference on identical eval set
for name,sc,ref in (('XGBoost',f1,s1(calT[50000:])),):
    pass
json.dump(rows,open(f'results/seed{seed}_run3.json','w'),default=float)
