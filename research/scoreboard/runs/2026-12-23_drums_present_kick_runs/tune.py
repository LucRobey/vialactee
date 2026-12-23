"""Rules for drums_present on the ten OPEN songs, replayed from the recorded slots of production (kick, drums_level, no_beat).
A kick is steady when at least m kicks, itself included, fall within w s of it (real time: in the last w s). Drums are on between
steady kicks closer than G s (real time: until G s after the last one). Optional: mean of drums_level over D s above L; not no_beat.
Prints wrongly on % / missed %, mean over songs, with the look-ahead and in real time. PY <this file>"""
import sys,json,itertools; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.truth import measures as M
from research.scoreboard import grade
OPEN=[f'{i:02d}' for i in range(1,21,2)]
def truth(t):
    c=np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); d=json.load(open(REPO/f'research/truth/tracks/{t}.json',encoding='utf8')); mix=c['loud_db']; n=len(mix)
    g=lambda k: grade.regions_to_mask([(x['start'],x['end']) for x in d['regions'][k]],n,20); y=g('drums_present'); ok=mix>-50
    if not d.get('owner',{}).get('layers',{}).get('drums_present'): ok=ok&(M.presence_agreement(c['stem_drums_db'],c['stem_drums_db_2'],mix,M.STEM_REL_DB['drums'])>.5)&(g('kick_present')==y)
    return y,ok
def load(t):
    y,ok=truth(t); r=np.load(REPO/f'research/scoreboard/output/MultiBandOnsetAudioAnalyzer/{t}.npz',allow_pickle=True); f=lambda k:np.nan_to_num(r[k].astype(float))
    return dict(y=y,ok=ok,k=np.flatnonzero(f('kick')>0)/60,dl=np.r_[0,np.cumsum(f('drums_level'))],nb=f('no_beat')>0,br=f('breakdown')>0,ls=f('loudness'),n=len(r['kick']))
def score(e,s):
    y,ok=s['y'],s['ok']; no,yes=(~y&ok).sum(),(y&ok).sum(); return (100*e[~y&ok].mean() if no>=100 else np.nan,100*(~e)[y&ok].mean() if yes>=100 else np.nan)
def on(s,m,w,G,D=0,L=0,nb=False,live=False):
    T=np.arange(len(s['y']))/20; k=s['k']; hi=np.searchsorted(k,k if live else k+w,'right'); st=k[hi-np.searchsorted(k,k-w)>=m]
    if not len(st): return np.zeros(len(T),bool)
    i=np.searchsorted(st,T,'right'); b=np.where(i>0,st[np.maximum(i-1,0)],-99.); a=np.where(i<len(st),st[np.minimum(i,len(st)-1)],1e9)
    e=(T-b<G) if live else (np.minimum(a,T+5)-b<G)|((b>=0)&(T-b<.3))
    if D:
        q=(T*60).astype(int); h=int(D*60); lo=np.clip(q-(h if live else h//2),0,s['n']); u=np.clip(lo+h,0,s['n']) if not live else np.clip(q,0,s['n']); e=e&((s['dl'][u]-s['dl'][lo])/np.maximum(u-lo,1)>L)
    if nb: e=e&~s['nb'][np.clip((T*60).astype(int),0,s['n']-1)]
    return e
if __name__=='__main__':
    S={t:load(t) for t in OPEN}
    for live in (False,True):
        rows=[]
        for m,w,G,(D,L),nb in itertools.product((2,4,6,8),(2,4),(1.5,2,3,4),((0,0),(2,.05),(2,.1),(2,.15),(2,.2),(4,.1),(4,.2)),(False,True) if not live else (False,)):
            v=np.array([score(on(s,m,w,G,D,L,nb,live),s) for s in S.values()]); f,x=np.nanmean(v,0); rows.append((f+x,f,x,(m,w,G,D,L,nb),v))
        rows.sort(key=lambda r:r[0]); print('\nREAL TIME' if live else 'LOOK-AHEAD',len(rows),'rules')
        for r in rows[:8]: print('  bal %.1f  wrongly on %.1f missed %.1f '%(100-r[0]/2,r[1],r[2]),r[3])
        print('   best, per song',' '.join('%s %.0f/%.0f'%(t,*v) for t,v in zip(OPEN,rows[0][4])))
        for q in ((4,4,4,0,0,False),(2,2,2,0,0,False)): r=[r for r in rows if r[3]==q][0]; print('   plain',q,'%.1f/%.1f'%r[1:3],' '.join('%s %.0f/%.0f'%(t,*v) for t,v in zip(OPEN,r[4])))
