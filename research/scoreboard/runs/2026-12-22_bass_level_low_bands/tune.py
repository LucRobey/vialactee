"""Offline replay on the open songs (run prep.py first): families of bass_level.  PY <this file>"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from scipy.ndimage import minimum_filter1d
from research.scoreboard import grade
from music.BandKickSignals import band_centres_hz
ids=[f'{i:02d}' for i in range(1,21,2)]
D={t:dict(np.load(REPO/f'research/scoreboard/output/bass/{t}.npz')) for t in ids}
for d in D.values(): d['P']=d['B'].astype(float)**2; d['ok']=d['mix']>-50
HZ=band_centres_hz(32); print('band centres, Hz:',HZ[:12].round())
graded=[t for t in ids if D[t]['bass_agree'][D[t]['ok']].mean()>=.25]
def sc(name,f,show=True):
    r=[100*grade.follow_score(f(D[t]),60.,D[t]['stem_bass_db'],20.,D[t]['bass_agree']>.5)['corr'] for t in graded]
    if show: print(f'{name:60s} {np.mean(r):5.1f} |',*[f'{x:4.0f}' for x in r])
    return np.mean(r)
db=lambda x:10*np.log10(np.maximum(x,0)+1)
def low(d,w): return minimum_filter1d(d,w,axis=0,origin=(w-1)//2) if w>1 else d       # smallest value of the last w ticks
def ema(x,tau):
    if tau<=0: return x
    from scipy.signal import lfilter
    a=np.exp(-1/60/tau); return lfilter([1-a],[1,-a],x)
if __name__=='__main__':
    print('correlation x100 where the two tools agree'); print(' '*60,'mean  |  '+'   '.join(graded))
    sc('the second separation tool (what is possible)',lambda d:np.repeat(d['stem_bass_db_2'],3))
    for n in (2,3,4,5,6,8,10): sc(f'level of bands 1..{n}',lambda d:db(d['P'][:,:n].sum(1)))
    for a,b in ((1,3),(1,4),(1,5),(2,4),(2,5),(2,6),(3,6)): sc(f'level of bands {a+1}..{b}',lambda d:db(d['P'][:,a:b].sum(1)))
    for w in (3,6,9,12,18,24): sc(f'bands 1..4, smallest of the last {w} ticks per band',lambda d:db(low(d['P'][:,:4],w).sum(1)))
    for w in (6,12): sc(f'bands 2..5, smallest of the last {w} ticks per band',lambda d:db(low(d['P'][:,1:5],w).sum(1)))
    for a,b in ((3,8),(3,12),(3,20),(4,20),(5,20),(6,24),(8,24)): sc(f'FFT bins {a}..{b-1} ({a*10.77:.0f} to {b*10.77:.0f} Hz)',lambda d:db(d['F'][:,a:b].sum(1)))
    for w in (3,6,9,12): sc(f'FFT bins 4..19, smallest of the last {w} ticks per bin',lambda d:db(low(d['F'][:,4:20],w).sum(1)))
    for w in (3,6,9,12): sc(f'FFT bins 4..19, smallest of {w} ticks, loudest bin',lambda d:db(low(d['F'][:,4:20],w).max(1)))
    for tau in (.05,.1,.2,.4): sc(f'bands 1..4 dB, smoothed {tau} s',lambda d:ema(db(d['P'][:,:4].sum(1)),tau))
