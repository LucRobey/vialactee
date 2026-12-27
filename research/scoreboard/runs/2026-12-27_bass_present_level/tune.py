"""Real-time rules for bass_present on the ten open songs (nothing of the future is read). x is a level; m its mean over the last W seconds;
on when m > th, kept on H seconds after. Each row: best th for that (x, W, H), and the same graded song by song with th chosen on the nine others. Usage: tune.py"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).parent))
import numpy as np
from base import IDS,truth,rec,bal
def tail(x,s): k=max(1,int(s*60)); c=np.cumsum(np.r_[np.zeros(k),x]); return (c[k-1:]-np.r_[0,c[:-k]])[:len(x)]/k if k>1 else x
def held(e,h):
    i=np.where(e,np.arange(len(e)),-10**9); return np.arange(len(e))-np.maximum.accumulate(i)<=h*60
def peak(x,tau):
    y=np.empty(len(x)); p=0.; a=np.exp(-1/(60*tau))
    for i,v in enumerate(x): p=max(v,p*a); y[i]=p
    return y
LEV={'bass':lambda r:r['bass_level'],'bass - .5 loud':lambda r:r['bass_level']-.5*r['loudness'],'bass - .25 loud':lambda r:r['bass_level']-.25*r['loudness'],
     'bass - .5 own peak 60 s':lambda r:r['bass_level']-.5*peak(r['bass_level'],60),'bass - .3 kick':lambda r:r['bass_level']-.3*r['kick_level']}
if __name__=='__main__':
    X={t:rec(t) for t in IDS}; TR={b:{t:truth(t,b) for t in IDS} for b in (.6,2.)}
    for br in TR:
        T=TR[br]; print(f'--- rests filled up to {br} s'); rows=[]
        for name,f in LEV.items():
            L={t:f(X[t]) for t in IDS}
            for w in (.02,.25,.5,1.,2.):
                Y={t:tail(L[t],w) for t in IDS}; ths=np.quantile(np.concatenate(list(Y.values())),np.linspace(.04,.76,25))
                for h in (0,.4,.8,1.5):
                    A=np.array([[bal(held(Y[t]>th,h),*T[t]) for t in IDS] for th in ths]); B=np.nanmean(A,2); m=np.nanmean(B,1); k=int(m.argmax())
                    loo=np.nanmean([B[int(np.nanmean(np.delete(B,i,1),1).argmax()),i] for i in range(len(IDS))])
                    rows.append((m[k],loo,name,w,h,ths[k],A[k]))
        rows.sort(key=lambda r:-r[1])
        for name in LEV:
            for r in [r for r in rows if r[2]==name][:2]:
                print('%-24s mean of %.2f s, over %.3f, kept %.1f s | best %.1f, left-out %.1f | missed %.0f wrongly on %.0f |'%(*r[2:4],r[5],r[4],100*r[0],100*r[1],*(100-100*np.nanmean(r[6],0))),' '.join('%.0f/%.0f'%tuple(100-100*v) for v in r[6]))
