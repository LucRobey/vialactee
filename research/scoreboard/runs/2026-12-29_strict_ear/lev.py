"""vocal_level of several trainings on songs none of them heard: follows / false voice (over 0.3 with none) / sung but under 0.15; and each lowered by d until it follows no better, to compare at the same false voice."""
import sys,numpy as np; from fam2 import load2,OPEN,HERE
S=load2()
def ev(P,N,d):
    r=[]
    for t in N:
        p=P[t]; _,y,w=S[t]; e=np.r_[p[4:,4],np.repeat(p[-1:,4],4)][:len(y)]; e=np.clip((e-d)/(1-d),0,1); ok=w[:,4]>0; no=ok&(y[:,4]<.11); s=(y[:,1]>0)&(w[:,1]>0); r.append((100*np.corrcoef(e[ok],y[ok,4])[0,1] if s.sum()>=400 and e[ok].std()>0 else np.nan,100*(e[no]>.3).mean() if no.sum()>200 else np.nan,100*(e[s]<.15).mean() if s.sum()>200 else np.nan))
    return np.nanmean(np.array(r),0)
for n in sys.argv[1:]:
    P=dict(np.load(HERE/f'fn/P_{n}.npz')); X=[t for t in P if t[0]=='x']
    for d in(0,.05,.1,.15): print(n,'lowered',d,'| folder follows %.1f false %.1f lost %.1f'%tuple(ev(P,X,d)),'| open follows %.1f false %.1f lost %.1f'%tuple(ev(P,OPEN,d)),flush=True)
