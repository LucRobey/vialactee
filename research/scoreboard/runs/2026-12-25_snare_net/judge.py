"""F1, found, right on the ten open songs. Truth: hits both ADTOF (mix and stem) and DrumSep give; hits only one tool gives are not graded. late: ticks taken off, as the look-ahead does."""
import sys; from pathlib import Path; sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import numpy as np
from ds import adtof,near,hits; from research.scoreboard import grade
ids=[f'{i:02d}' for i in range(1,21,2)]; D=Path(__file__).parent
def fire(p,th,ref=.1):
    """fires on the first tick over the threshold once the curve stops rising, then waits ref"""
    o=[];last=-9.
    for k in range(1,len(p)):
        if p[k-1]>th and p[k]<=p[k-1] and (k-last)/60>ref: o.append(k-1); last=k
    return np.array(o)
MEMO={}
def truth(t):
    if t not in MEMO:
        q,s=adtof(t); h=hits(t,9,9)[:,0]; x=q['snare']; e=s['snare'][~near(s['snare'],x)]; d=h[~near(h,np.r_[x,e])]; a=np.r_[x,e,d]; ok=np.r_[near(x,s['snare'])&near(x,h),np.zeros(len(e)+len(d),bool)]; i=np.argsort(a); MEMO[t]=(a[i],ok[i])
    return MEMO[t]
if __name__=='__main__':
    for n in sys.argv[1:]:
        z=np.load(D/f'pred_{n}.npz'); late=int(__import__('torch').load(D/f'net_{n}.pt',weights_only=False)['c'].get('late',2)); b=None
        for th in np.arange(.2,.85,.05):
            r=[]
            for t in ids: a,ok=truth(t); e=grade.event_score((fire(z[t][:,1],th)-late)/60,a,.05,ok); r.append((e['f1'],e['found'],e['right'],e['offset_ms']))
            r=np.array(r)
            if b is None or r[:,0].mean()>b[1][:,0].mean(): b=(th,r)
        [print('     over %.2f: found %.0f right %.0f'%(q,*w)) for q,w in ()]; print('%-10s over %.2f F1 %.1f found %.1f right %.1f offset %.0f ms |'%(n,b[0],*(100*b[1][:,:3].mean(0)),np.median(b[1][:,3])),' '.join('%.0f'%(100*v) for v in b[1][:,0]))
