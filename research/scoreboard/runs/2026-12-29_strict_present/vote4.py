"""Two limits instead of one (yes above ON, no again below ON - gap), at the same false rate on the folder songs: does it switch less, and what does it cost? The truth changes this often too."""
from vote2 import *
F=dict(band=1/3,note=1/3,strict=1/3,level=1/3)
def E(M,t): n=min([len(S[t][1])]+[len(L[k][t]) for k in M]); return sum(w*L[k][t][:n] for k,w in M.items())
def hy(e,on,off):
    c=np.where(e>on,1,np.where(e<=off,0,-1)); i=np.where(c>=0,np.arange(len(c)),0); np.maximum.accumulate(i,out=i); return np.maximum(c[i],0)>0
def ev(M,on,gap,N):
    r=[]
    for t in N:
        o=hy(E(M,t),on,on-gap); n=len(o); y,w=S[t][1][:n,1]>0,S[t][2][:n,1]>0; a,b=y&w,~y&w; r.append((100*(~o[a]).mean() if a.sum()>=200 else np.nan,100*o[b].mean() if b.sum()>=200 else np.nan,1200*np.abs(np.diff(o.astype(int))).sum()/n))
    return np.nanmean(np.array(r),0)
if __name__=='__main__':
    print('truth changes/min folder %.1f open %.1f'%tuple(np.mean([1200*np.abs(np.diff((S[t][1][:,1]>0).astype(int))).sum()/len(S[t][1]) for t in N]) for N in(X,OPEN)))
    print('today','folder %.1f/%.1f %.0f a min'%tuple(ev(C['today'],1.5,0,X)),'open %.1f/%.1f %.0f a min'%tuple(ev(C['today'],1.5,0,OPEN)))
    for f in(6.,5.):
        for gap in(0,.5,1,1.5,2,3):
            a,b=0,6
            for _ in range(9):
                m=(a+b)/2
                if ev(F,m,gap,X)[1]>f: a=m
                else: b=m
            print(f'false {f} gap {gap} on {m:.2f}','folder %.1f/%.1f %.0f a min'%tuple(ev(F,m,gap,X)),'open %.1f/%.1f %.0f a min'%tuple(ev(F,m,gap,OPEN)),flush=True)
