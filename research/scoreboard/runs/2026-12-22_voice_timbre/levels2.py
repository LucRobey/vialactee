"""Second pass of levels.py: timbre only (no pitch following, nothing new to compute in the front end). PY research/scoreboard/runs/2026-12-22_voice_timbre/levels2.py"""
from levels import *
from scipy.fft import dct
def tim(d,n,tau,tv,raw=False):
    L=np.log(d['B'].astype(float)+1); m=(L-L.mean(1,keepdims=True)) if raw else dct(L,axis=1,norm='ortho')[:,1:n]
    return np.concatenate([ema(m,tau)]+([np.sqrt(mvar(m,tv))] if tv else []),1)
def gap(arg):
    n,tau,tv,raw,late,lam=arg; F={};G={};K={};Q={}
    for t,d in D.items():
        g=np.clip(d['stem_vocals_db']-d['stem_other_db'],-25,25); Q[t]=f=tim(d,n,tau,tv,raw); i=np.arange(len(g))*3+late; k=int((i<len(f)).sum()); F[t],G[t]=f[i[:k]],g[:k]; K[t]=((d['vocals_agree']>.5)&(d['other_agree']>.5)&(d['loud_db']>-50))[:k]
    P={}
    for t in ids:
        X=np.concatenate([F[u][K[u]] for u in ids if u!=t]); y=np.concatenate([G[u][K[u]] for u in ids if u!=t]); mu,sd=X.mean(0),X.std(0)+1e-9; Z=(X-mu)/sd
        P[t]=((Q[t]-mu)/sd)@np.linalg.solve(Z.T@Z+lam*np.eye(Z.shape[1]),Z.T@(y-y.mean()))+y.mean()
    return P
def score(P,sv,so,av,bv,w,floor=20):
    v=[follow(np.maximum(held(D[t],av,bv,w)-10*np.log10(1+10**(-sv*P[t]/10)),floor),t,'vocals') for t in ids]; o=[follow(np.maximum(held(D[t],2,12,9)-10*np.log10(1+10**(so*P[t]/10)),floor),t,'other') for t in ids]; return v,o
def one(a):
    P=gap(a); return a,score(P,1.,.5,2,12,9)
def two(a): return a,score(gap((13,.1,.5,False,12,1000)),*a)
if __name__=='__main__':
    def show(n,v,o): print(f'{n:62s} voice {np.mean([x for x,t in zip(v,ids) if t!="17"]):5.1f} |',*[f'{x:4.0f}' for x in v],f'|| others {np.mean(o):5.1f} |',*[f'{x:4.0f}' for x in o])
    base=(13,.1,.5,False,12,1000); A=[base]+[(n,.1,.5,False,12,1000) for n in (6,9,20)]+[(13,t,.5,False,12,1000) for t in (.05,.2,.5)]+[(13,.1,v,False,12,1000) for v in (0,.25,1.,2.)]+[(0,.1,.5,True,12,1000)]+[(13,.1,.5,False,l,1000) for l in (4,20)]+[(13,.1,.5,False,12,l) for l in (100,10000,30000)]
    S=[(s,.5,2,12,9) for s in (.7,1.,1.4)]+[(1.,s,2,12,9) for s in (.3,.7)]+[(1.,.5,a,b,w) for a,b,w in ((2,12,1),(2,12,4),(2,16,4),(3,16,4),(3,20,4),(1,12,4),(4,16,4))]+[(1.,.5,2,12,9,f) for f in (30,35,40)]
    with ProcessPoolExecutor(4) as p:
        print('cepstral values, average s, spread s, plain bands, late ticks, lambda')
        for a,(v,o) in p.map(one,A): show(str(a),v,o)
        print('sharpness voice, sharpness others, voice bands from, to, hold ticks (, floor dB)')
        for a,(v,o) in p.map(two,S): show(str(a),v,o)
