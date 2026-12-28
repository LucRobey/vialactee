import sys,json,numpy as np,collections; from pathlib import Path
S=Path(sys.argv[1]); lab={}
for f in (S/'meters').glob('*.json'):
    d=json.loads(f.read_text(encoding='utf-8')); b,w=map(np.array,d['bt']); c=[np.abs(b-x).argmin() for x in w] if len(b) else []; m,n=collections.Counter(np.diff(c).tolist()).most_common(1)[0] if len(c)>3 else (0,1); o=np.array(d['bn']); mn=int(o[:,1].max()) if len(o) else 0
    lab[f.stem]=(m,mn,round(n/max(1,len(c)-1),2),60/np.median(np.diff(b)) if len(b)>3 else 0)
def score(rows,feat=(0,1,2,3,4)):
    """similarity of the beat's accents k beats apart, k=2,3,4,6,8"""
    X=rows[:,3:8].copy(); X[X[:,4]<0,4]=np.nan; X=X[rows[:,2]>0]; X=(X-np.nanmean(X,0))/(np.nanstd(X,0)+1e-9); X=np.clip(np.nan_to_num(X),-2.5,2.5)[:,feat]; X-=X.mean(0)
    v=(X**2).mean(); return {k:float((X[k:]*X[:-k]).mean()/v) for k in(2,3,4,5,6,8)} if len(X)>40 else None
if __name__=='__main__':
    out=[]
    for f in sorted((S/'beatfeat').glob('*.npz')):
        z=np.load(f); r=z['rows']; a=score(r); 
        if a is None or f.stem not in lab: continue
        three=(a[3]+a[6])/2-(a[4]+a[2])/2 ; s=a[3]+.5*a[6]-a[4]-.5*a[8]; bp=60/(np.median(np.diff(r[:,0]))); out.append((s,f.stem,lab[f.stem],round(bp),{k:round(v,2) for k,v in a.items()}))
    out.sort(key=lambda x:-x[0]); print(len(out))
    for x in out[:22]: print('%.2f'%x[0],*x[1:])
    print('---- those a tracker calls 3 or 6'); [print('%.2f'%x[0],*x[1:]) for x in out if x[2][0] in(3,6) or x[2][1]==3]
