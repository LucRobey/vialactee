"""Per song: % wrongly on, % missed (moments where both tools agree), as graded (released early by the look-ahead) and in real time (LAG_S later), switches, lateness."""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path[:0]=[str(REPO),str(REPO/'research/analyzer_trials')]
import numpy as np
from voice_truth import masks
LAG=.35
def song(t):
    a,b,ok,_=masks(t); d=np.load(REPO/f'research/scoreboard/output/VocalPresentMoreAudioAnalyzer/{t}.npz'); v=np.nan_to_num(d['vocal_present'].astype(float))>0; n=len(a); y=a&b; k=ok&(a==b); r={}
    for name,s in (('early',0.),('live',LAG)):
        i=np.clip(np.round((np.arange(n)/20-s)*60).astype(int),0,len(v)-1); e=v[i]; late=[[],[]]
        for j in np.flatnonzero(np.diff(y.astype(int))):
            up=y[j+1]
            if j<20 or not k[j-20:j+40].all() or e[j-5]==up: continue
            w=np.flatnonzero(e[j-5:j+60]==up)
            if len(w): late[0 if up else 1].append((w[0]-5)/20)
        r[name]=(100*e[~y&k].mean() if (~y&k).sum()>=100 else np.nan,100*(~e)[y&k].mean() if (y&k).sum()>=200 else np.nan,int(np.abs(np.diff(e.astype(int))).sum()),int(np.abs(np.diff(y.astype(int))).sum()),late)
    return r
if __name__=='__main__':
    R={t:song(t) for t in sys.argv[1:]}
    for m in ('early','live'):
        print(m,'| song: wrongly on % / missed % / switches (truth)'); [print(' ',t,'%5.1f %5.1f %4d (%d)'%R[t][m][:4]) for t in R]
        print('  mean wrongly on %.1f missed %.1f | late on %.2f s off %.2f s'%(np.nanmean([R[t][m][0] for t in R]),np.nanmean([R[t][m][1] for t in R]),*[np.median(sum((R[t][m][4][q] for t in R),[]) or [np.nan]) for q in (0,1)]))
