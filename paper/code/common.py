import numpy as np, pandas as pd, time
from sklearn.model_selection import train_test_split
FAM={'DoS Hulk':'DoS','DoS GoldenEye':'DoS','DoS slowloris':'DoS','DoS Slowhttptest':'DoS','DDoS':'DDoS','PortScan':'PortScan',
 'FTP-Patator':'BruteForce','SSH-Patator':'BruteForce','Bot':'Bot','Web Attack - Brute Force':'Web','Web Attack - XSS':'Web',
 'Web Attack - Sql Injection':'Web','Infiltration':'Other','Heartbleed':'Other','BENIGN':'BENIGN'}
def load():
    df=pd.read_parquet('cache/cic2017.parquet')
    df['label']=df.label.str.replace('ï¿½','-',regex=False).str.replace('\ufffd','-',regex=False)
    df['label']=df.label.str.replace(r'\s+',' ',regex=True)
    df['family']=df.label.map(FAM); assert df.family.notna().all(), df.label[df.family.isna()].unique()
    feats=[c for c in df.columns if c not in('label','file_id','family')]
    X=df[feats].values.astype('float32'); const=X.std(0)>0
    feats=[f for f,c in zip(feats,const) if c]; X=X[:,const]
    return X,df.label.values,df.family.values,df.file_id.values,feats
def slog(X): return np.sign(X)*np.log1p(np.abs(X))
def split(y,seed):  # 70/30 stratified
    idx=np.arange(len(y)); return train_test_split(idx,test_size=0.3,stratify=y,random_state=seed)
def subsample(idx,y,seed,nben=300000,cap=50000,ncal=100000):
    r=np.random.RandomState(seed); b=idx[y[idx]=='BENIGN']; r.shuffle(b)
    cal=b[:ncal]; tr=[b[ncal:ncal+nben]]
    for c in np.unique(y[idx]):
        if c=='BENIGN': continue
        ii=idx[y[idx]==c]; tr.append(r.permutation(ii)[:cap])
    return np.concatenate(tr),cal
def conf_p(cal,s):  # one-sided conformal p-value, higher score = more anomalous
    cs=np.sort(cal); n=len(cs)
    return (n-np.searchsorted(cs,s,side='left')+1)/(n+1)
def dr_at_far(sb,sa,far=0.01):
    t=np.quantile(sb,1-far); return (sa>t).mean()
