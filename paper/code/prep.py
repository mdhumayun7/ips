import pandas as pd, numpy as np, glob, os, gc
RAW='/mnt/user-data/uploads/IPS_Project/data/raw'
order=['Monday','Tuesday','Wednesday','Thursday-WorkingHours-Morning','Thursday-WorkingHours-Afternoon','Friday-WorkingHours-Morning','Friday-WorkingHours-Afternoon-PortScan','Friday-WorkingHours-Afternoon-DDos']
parts=[];nbad=0
for i,k in enumerate(order):
    f=[p for p in glob.glob(RAW+'/*.csv') if os.path.basename(p).startswith(k)][0]
    d=pd.read_csv(f,encoding='latin-1',low_memory=False); d.columns=[c.strip() for c in d.columns]
    lab=d.pop('Label').astype(str).str.strip().str.replace('\x96','-').str.replace('–','-').str.replace(r'\s+',' ',regex=True).values
    d=d.drop(columns=['Fwd Header Length.1'],errors='ignore')
    X=d.apply(pd.to_numeric,errors='coerce').values.astype('float64'); cols=list(d.columns); del d
    ok=np.isfinite(X).all(1); nbad+=(~ok).sum()
    p=pd.DataFrame(X[ok].astype('float32'),columns=cols); p['label']=lab[ok]; p['file_id']=np.int8(i)
    parts.append(p); del X; gc.collect(); print(k,len(p),flush=True)
out=pd.concat(parts,ignore_index=True); del parts; gc.collect()
n0=len(out); out=out.drop_duplicates(subset=[c for c in out.columns if c!='file_id']); print('nan',nbad,'dups',n0-len(out))
out.reset_index(drop=True).to_parquet('cache/cic2017.parquet'); print(out.shape); print(out.label.value_counts())
