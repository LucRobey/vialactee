"""The lag: correlation (best over lags) and how late the signal is, open songs, song 07 left out of nothing.  PY <this file>"""
from tune import *
def f(d,a,b,w,tau): return ema(db(low(d['F'][:,a:b],w).sum(1)),tau)
def lag(name,g):
    r=[grade.follow_score(g(D[t]),60.,D[t]['stem_bass_db'],20.,D[t]['bass_agree']>.5) for t in graded]
    z=[]
    for t in graded:
        x=g(D[t])[::3]; y=D[t]['stem_bass_db']; n=min(len(x),len(y)); k=D[t]['bass_agree'][:n]>.5; z.append(np.corrcoef(x[:n][k],y[:n][k])[0,1])
    print(f'{name:44s} best {100*np.mean([q["corr"] for q in r]):5.1f}  no lag allowed {100*np.mean(z):5.1f}',{k:[round(q[k],2) for q in r] for k in r[0] if 'delay' in k or 'lag' in k})
for w,tau in ((1,0),(3,0),(4,0),(6,0),(3,.05),(4,.05),(4,.1),(6,.05),(6,.1),(1,.1)): lag(f'bins 5..15, smallest of {w}, smoothed {tau}',lambda d:f(d,5,16,w,tau))
lag('band 1, smallest of 6, smoothed .1',lambda d:ema(db(low(d['P'][:,:1],6).sum(1)),.1))
