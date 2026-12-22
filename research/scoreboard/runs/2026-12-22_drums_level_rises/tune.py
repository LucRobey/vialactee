"""Offline replay on the open songs (run prep.py first): families of drums_level, then drums_present.  PY <this file>"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from scipy.ndimage import minimum_filter1d
from research.scoreboard import grade
from research.scoreboard.scoreboard import OUT
ids=[f'{i:02d}' for i in range(1,21,2)]
D={t:dict(np.load(REPO/f'research/scoreboard/output/drums/{t}.npz')) for t in ids}
rec={t:np.load(OUT/'SubLevelAudioAnalyzer'/f'{t}.npz') for t in ids}
for d in D.values():
    ok=d['mix']>-50; df=d['d1']-d['d0']; d['ag']=ok&(np.abs(df-np.median(df[ok]))<=6); d['ok']=ok; d['P']=d['B'].astype(float)**2
def sc(name,f):
    r=[100*grade.follow_score(f(t,D[t]),60.,D[t]['d0'],20.,D[t]['ag'])['corr'] for t in ids]
    print(f'{name:46s} {np.mean(r):5.1f} |',*[f'{x:4.0f}' for x in r])
def fall(db,r): k=np.arange(len(db))*r/60.; return np.maximum.accumulate(db+k)-k
def rise(d,w): P=d['P']; return np.maximum(P-np.vstack([np.repeat(P[:1],w,0),P[:-w]]),0)
def floor(d,w): P=d['P']; return np.maximum(P-minimum_filter1d(P,w,axis=0,origin=w//2-1),0)
def level(X,tilt,r): return fall(10*np.log10((X*np.arange(1,33.)**tilt).sum(1)+1),r)
def clip(v,lo,hi): return np.clip((v-lo)/(hi-lo),0,1)
print('drums_level: correlation x100 where the two tools agree'); print(' '*46,'mean  |  '+'   '.join(ids))
sc('the second separation tool (what is possible)',lambda t,d:np.repeat(d['d1'],3))
for s in ('loudness','band_high','kick_level','beat_strength'): sc(f'slot {s}',lambda t,d:rec[t][s])
for r in (30,45,60): sc(f'above the last 12 ticks\' floor, fall {r} dB/s',lambda t,d:level(floor(d,12),0,r))
for w in (1,2,4): sc(f'rise over {w} ticks, fall 55',lambda t,d:level(rise(d,w),0,55))
for p in (-1,-.5,1,2): sc(f'rise over 2 ticks, band weight b^{p}, fall 55',lambda t,d:level(rise(d,2),p,55))
for r in (30,45,70,90): sc(f'rise over 2 ticks, weight b^-0.5, fall {r}',lambda t,d:level(rise(d,2),-.5,r))
best=lambda t,d:level(rise(d,2),-.5,55)
for lo,hi in ((40,75),(45,75),(50,70),(50,75),(50,80),(52,75),(55,75)): sc(f'... on a scale {lo}..{hi}',lambda t,d:clip(best(t,d),lo,hi))
def around(x,back,ahead):
    c=np.r_[0,np.cumsum(x)]; n=len(x); i=np.arange(n); a=np.maximum(0,i-int(back*60)); b=np.minimum(n,i+int(ahead*60)+1); return (c[b]-c[a])/(b-a)
print('\ndrums_present: mean of right-while-on and right-while-off x100, where the two tools give the same answer')
def pres(name,f,ths):
    top=None
    for th in ths:
        r=[]
        for t in ids:
            d=D[t]; e=f(t,d)[::3]; m=min(len(e),len(d['p0'])); a,b,o=d['p0'][:m],d['p1'][:m],d['ok'][:m]; k=o&(a==b); on,off=k&a,k&~a
            r.append(np.nan if off.sum()<0.03*k.sum() or on.sum()<20 else 50*((e[:m][on]>th).mean()+(e[:m][off]<=th).mean()))
        if top is None or np.nanmean(r)>top[0]: top=(np.nanmean(r),th,r)
    print(f'{name:40s} best threshold {top[1]:.2f} {top[0]:5.1f} |',*[f'{x:4.0f}' for x in top[2]])
L={t:clip(best(t,D[t]),50,75) for t in ids}
pres('slot kick_present',lambda t,d:np.nan_to_num(rec[t]['kick_present']),[.5])
for b,a in ((1,1),(2,2),(3,3),(2,0),(3,0)): pres(f'mean drums_level, -{b} s to +{a} s',lambda t,d:around(L[t],b,a),np.arange(.1,.75,.05))
print('share of audible time where the tools disagree on "drums are playing":',*[f"{t} {(D[t]['p0']!=D[t]['p1'])[D[t]['ok']].mean():.2f}" for t in ids])
