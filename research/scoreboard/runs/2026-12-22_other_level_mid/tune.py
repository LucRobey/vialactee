"""Offline replay on the open songs (run prep.py first): families of other_level.  PY <this file>"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from scipy.ndimage import minimum_filter1d
from scipy.signal import lfilter
from research.scoreboard import grade
from music.BandKickSignals import band_centres_hz
ids=[f'{i:02d}' for i in range(1,21,2)]
D={t:dict(np.load(REPO/f'research/scoreboard/output/other/{t}.npz')) for t in ids}
for d in D.values(): d['P']=d['B'].astype(float)**2; d['Q']=d['Q'].astype(float)
HZ=band_centres_hz(32)
def sc(name,f,show=True):
    q=[grade.follow_score(f(D[t]),60.,D[t]['stem_other_db'],20.,D[t]['other_agree']>.5) for t in ids]; r=[100*x['corr'] for x in q]
    if show: print(f'{name:62s} {np.mean(r):5.1f} |',*[f'{x:4.0f}' for x in r],'| lag',*[f"{x['lag_ms']:.0f}" for x in q])
    return np.mean(r)
db=lambda x:10*np.log10(np.maximum(x,0)+1)
def low(d,w): return minimum_filter1d(d,w,axis=0,origin=(w-1)//2) if w>1 else d       # smallest value of the last w ticks
def ema(x,tau,axis=0):
    if tau<=0: return x
    a=np.exp(-1/60/tau); return lfilter([1-a],[1,-a],x,axis=axis)
if __name__=='__main__':
    print('band centres, Hz:',dict(zip(range(1,33),HZ.round().astype(int)))); print('agree %',{t:round(100*float((D[t]['other_agree'][D[t]['mix']>-50]>.5).mean())) for t in ids})
    print(' '*62,'mean  |  '+'   '.join(ids))
    sc('the second separation tool (what is possible)',lambda d:np.repeat(d['stem_other_db_2'],3))
    sc('the whole mix (exact level)',lambda d:np.repeat(d['mix'],3))
    for a,b in ((0,32),(0,4),(1,32),(2,32),(3,32),(4,32),(1,8),(2,8),(2,12),(3,12),(3,16),(4,16),(4,20),(6,20),(8,24),(12,32)): sc(f'level of bands {a+1}..{b} ({HZ[a]:.0f} to {HZ[b-1]:.0f} Hz)',lambda d:db(d['P'][:,a:b].sum(1)))
    for a,b in ((1,12),(2,12),(3,16)): 
        for w in (3,6,9,12,18): sc(f'bands {a+1}..{b}, smallest of the last {w} ticks per band',lambda d:db(low(d['P'][:,a:b],w).sum(1)))
    for a,b in ((2,12),(3,16)):
        for tau in (.05,.1,.2,.4): sc(f'bands {a+1}..{b}, smoothed {tau} s in dB',lambda d:ema(db(d['P'][:,a:b].sum(1)),tau))
    for a,b in ((2,12),(3,16),(1,24)): sc(f'mean of the dB of bands {a+1}..{b}',lambda d:db(d['P'][:,a:b]).mean(1))
    for a,b in ((2,12),(3,16),(1,24)):
        for w in (6,12): sc(f'mean of the dB of bands {a+1}..{b}, smallest of {w} ticks',lambda d:db(low(d['P'][:,a:b],w)).mean(1))
    for i in range(0,32,2): sc(f'band {i+1} alone ({HZ[i]:.0f} Hz)',lambda d:db(d['P'][:,i]))
