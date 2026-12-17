# Protocol T-refresh (calibration refresh under drift) + two-level action layer (BLOCK/ALERT)
import sys,time,json;sys.path.insert(0,'scripts');from common import *
import xgboost as xgb
from sklearn.cluster import MiniBatchKMeans
from sklearn.preprocessing import QuantileTransformer
import warnings; warnings.filterwarnings('ignore')
seed=int(sys.argv[1]); ALPHA=0.01; BETA=0.001
X,y,f,fid,feats=load(); yb=(y!='BENIGN').astype(int); rows=[]
def log(**k): k['seed']=seed; rows.append(k); print(k,flush=True)
def bt(fn,ii,bs=200000): return np.concatenate([fn(ii[a:a+bs]) for a in range(0,len(ii),bs)])
def fitx(ii):
    m=xgb.XGBClassifier(n_estimators=200,max_depth=8,learning_rate=0.1,tree_method='hist',n_jobs=2,random_state=seed); m.fit(X[ii],yb[ii]); return lambda j: bt(lambda k:m.predict_proba(X[k])[:,1],j)
def fitk(ii):
    b=ii[y[ii]=='BENIGN']; qt=QuantileTransformer(n_quantiles=200,subsample=200000,random_state=seed).fit(X[b][:200000])
    km=MiniBatchKMeans(1024,random_state=seed,batch_size=8192,n_init=1).fit(qt.transform(X[b]))
    return lambda j: bt(lambda k: km.transform(qt.transform(X[k])).min(1),j,100000)
def stat(sA1,sA2,s1,s2): return np.maximum(-np.log(conf_p(sA1,s1)),-np.log(conf_p(sA2,s2)))+1e-9*s1
def qthr(t,a): n=len(t); k=int(np.ceil((n+1)*(1-a)))-1; return np.sort(t)[min(k,n-1)]
def actions(tq,s1q,thrA,thrB,s1thrB):
    blk=(tq>thrB)&(s1q>s1thrB); alr=(tq>thrA)&~blk; return blk,alr
# ---------- Protocol R action layer ----------
tr,te=split(y,seed); trs,cal=subsample(tr,y,seed); A_,B_=cal[:50000],cal[50000:]
g1=fitx(trs); g2=fitk(trs)
a1,a2=g1(A_),g2(A_); b1,b2=g1(B_),g2(B_); q1,q2=g1(te),g2(te)
tB=stat(a1,a2,b1,b2); tq=stat(a1,a2,q1,q2)
blk,alr=actions(tq,q1,qthr(tB,ALPHA),qthr(tB,BETA),np.quantile(b1,1-BETA))
ben=yb[te]==0
log(protocol='R-action',false_block=blk[ben].mean(),false_alert=alr[ben].mean(),atk_block=blk[~ben].mean(),atk_alert=alr[~ben].mean(),atk_miss=1-(blk|alr)[~ben].mean())
# ---------- Protocol T with calibration refresh ----------
past=np.where(fid<=4)[0]; fut=np.where(fid>=5)[0]   # parquet keeps file row order
trT,calT=subsample(past,y,seed); A_,B_=calT[:50000],calT[50000:]
g1=fitx(trT); g2=fitk(trT); a1,a2=g1(A_),g2(A_)
futben=fut[yb[fut]==0]
for W in (0,1000,5000,20000):
    if W==0: ref=B_; evalidx=fut
    else:
        ref=futben[:W]; cut=np.where(fut==ref[-1])[0][0]+1; evalidx=fut[cut:]
    r1,r2=g1(ref),g2(ref); e1,e2=g1(evalidx),g2(evalidx)
    lab=yb[evalidx]; bb=lab==0
    for name,sr,se in (('XGBoost',r1,e1),('KM-1024',r2,e2)):
        th=qthr(sr,ALPHA); p=se>th; log(protocol='T-refresh',W=W,model=name,DR=p[~bb].mean(),FAR=p[bb].mean())
    tB=stat(a1,a2,r1,r2); tq=stat(a1,a2,e1,e2)
    blk,alr=actions(tq,e1,qthr(tB,ALPHA),qthr(tB,BETA),np.quantile(r1,1-BETA))
    p=tq>qthr(tB,ALPHA)
    log(protocol='T-refresh',W=W,model='ShieldNet',DR=p[~bb].mean(),FAR=p[bb].mean(),false_block=blk[bb].mean(),atk_block=blk[~bb].mean(),
        **{f'DR_{c}':p[y[evalidx]==c].mean() for c in ['Bot','PortScan','DDoS']})
json.dump(rows,open(f'results/seed{seed}_run2.json','w'),default=float)
