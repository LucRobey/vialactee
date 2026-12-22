"""From "is it a voice?" to two levels. Open songs only, each song predicted by weights fitted on the nine others.
PY research/scoreboard/runs/2026-12-22_voice_timbre/levels.py
g = predicted gap voice minus instruments in dB (ridge regression on pitch, peakiness, timbre); L = held power of the middle bands.
  share = 1 / (1 + 10^(-s*g/10));   voice = 10log10(L * share);   others = 10log10(L * (1 - share))"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import minimum_filter1d
from scipy.signal import lfilter
from research.scoreboard import grade
ids=[f'{i:02d}' for i in range(1,21,2)]
D={t:dict(np.load(REPO/f'research/scoreboard/output/voice/{t}.npz')) for t in ids}
def ema(x,tau): a=np.exp(-1/60/tau); return lfilter([1-a],[1,-a],x,axis=0)
def mvar(x,tau): return np.maximum(ema(x**2,tau)-ema(x,tau)**2,0)
def held(d,a,b,w,tau=.05): return ema(10*np.log10(minimum_filter1d(d['B'][:,a:b].astype(float)**2,w,axis=0,origin=(w-1)//2).sum(1)+1) if w>1 else 10*np.log10((d['B'][:,a:b].astype(float)**2).sum(1)+1),tau)
LATE=12
def feats(d,which,fast):
    o=[]; m=d['mfcc'][:,1:].astype(float)
    if 'p' in which: o+=[ema(d[f'pitch{k}'].astype(float),tau) for k in (3,6) for tau in ((.1,.3) if fast else (.2,.5,1.5))]+[ema(d['peaky'].astype(float),.1 if fast else .5)[:,None]]
    if 'm' in which: o+=[ema(m,.1 if fast else .2),np.sqrt(mvar(m,.5))]
    return np.concatenate(o,1)
def follow(x,t,q): return 100*grade.follow_score(x,60.,D[t][f'stem_{q}_db'],20.,D[t][{'vocals':'vocals_agree','other':'other_agree'}[q]]>.5)['corr']
def run(arg):
    which,fast,lam=arg; F={};G={};K={}
    for t,d in D.items():
        g=np.clip(d['stem_vocals_db']-d['stem_other_db'],-25,25); f=feats(d,which,fast); i=np.arange(len(g))*3+LATE; n=int((i<len(f)).sum())
        F[t],G[t]=f[i[:n]],g[:n]; K[t]=((d['vocals_agree']>.5)&(d['other_agree']>.5)&(d['loud_db']>-50))[:n]
    out=[]; P={}
    for t in ids:
        X=np.concatenate([F[u][K[u]] for u in ids if u!=t]); y=np.concatenate([G[u][K[u]] for u in ids if u!=t]); mu,sd=X.mean(0),X.std(0)+1e-9; Z=(X-mu)/sd
        w=np.linalg.solve(Z.T@Z+lam*np.eye(Z.shape[1]),Z.T@(y-y.mean())); P[t]=((feats(D[t],which,fast)-mu)/sd)@w+y.mean()
    head=f'{which:2s} {"fast" if fast else "slow"} lambda {lam}'
    out.append((f'{head}: the predicted gap alone',[follow(P[t],t,'vocals') for t in ids],[follow(-P[t],t,'other') for t in ids]))
    for s in (.5,1.,2.):
        for w in (1,9):
            v,o=[],[]
            for t in ids:
                L=held(D[t],2,12,w); g=np.clip(s*P[t],-60,60); v.append(follow(np.maximum(L-10*np.log10(1+10**(-g/10)),20),t,'vocals')); o.append(follow(np.maximum(L-10*np.log10(1+10**(g/10)),20),t,'other'))
            out.append((f'{head}: share of the level, s={s}, smallest of {w}',v,o))
    return out
if __name__=='__main__':
    show=lambda n,v,o:print(f'{n:58s} voice {np.mean([x for x,t in zip(v,ids) if t!="17"]):5.1f} |',*[f'{x:4.0f}' for x in v],f'|| others {np.mean(o):5.1f} |',*[f'{x:4.0f}' for x in o])
    print('voice mean leaves out 17 (its truth does not pass)')
    show('second tool',[follow(np.repeat(D[t]['stem_vocals_db_2'],3),t,'vocals') for t in ids],[0]*10)
    for w in (1,9): show(f'no voice detection, bands 3..12, smallest of {w}',*[[follow(held(D[t],2,12,w),t,q) for t in ids] for q in ('vocals','other')])
    with ProcessPoolExecutor(4) as p:
        for r in p.map(run,[(a,f,l) for a in ('p','m','pm') for f in (True,False) for l in (300,)]+[('pm',False,30),('pm',False,3000)]): [show(*x) for x in r]
