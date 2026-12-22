import sys; sys.path.insert(0,'.')
import json,numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import OUT,TRUTH
ids=[f'{i:02d}' for i in range(1,21,2)]
R={t:np.load(OUT/'MultiBandOnsetAudioAnalyzer'/f'{t}.npz') for t in ids}; T={t:json.load(open(TRUTH/f'{t}.json',encoding='utf-8')) for t in ids}
def run(name,f):
    r=[];fa=[];de=[]
    for t in ids:
        rec=R[t]; e=f(rec); n=len(e); reg=[(q['start'],q['end']) for q in T[t]['regions']['breakdown']]
        m=grade.regions_to_mask(reg,n,60.); s=grade.state_score(e,m,60.); 
        r.append(100*s['balanced'] if reg else np.nan); de.append(s['edge_delay_s']); fa.append(100*e[~m].mean())
    print(f'{name:44s} {np.nanmean(r):5.1f} |',*[f'{x:4.0f}' for x in r],'| wrong on %',*[f'{x:3.0f}' for x in fa],'| delay',np.round(np.nanmedian(de),1))
kt=lambda rec:np.flatnonzero(np.nan_to_num(rec['kick'])>0)/60.
def rule(G,look,n=1,W=4.,start=4,audible=True):
    def f(rec):
        k=kt(rec); N=len(rec['kick']); 
        if n>1: # keep kicks that have n within a window W around the past (dense)
            k=np.array([x for i,x in enumerate(k) if (np.abs(k-x)<=W).sum()>=n])
        s=np.arange(N)/60.; i=np.searchsorted(k,s,side='right'); last=np.where(i>0,k[np.maximum(i-1,0)],-1); nxt=np.where(i<len(k),k[np.minimum(i,len(k)-1)],1e9)
        known=np.minimum(nxt,s+look)   # no kick known before this
        e=(i>=start)&(known-last>=G)&(s>last+.3)
        if audible: e&=np.nan_to_num(rec['silence'])<=0
        return e
    return f
print(' '*50,' '.join(ids))
run('not kick_present, after the first kick',lambda rec:(np.nan_to_num(rec['kick_present'])<=0)&(np.cumsum(np.nan_to_num(rec['kick'])>0)>3))
run('no_beat',lambda rec:np.nan_to_num(rec['no_beat'])>0)
for look in (5.,0.):
    for G in (2,3,4,5,6):
        for n in (1,4,6): run(f'look {look} gap {G} dense {n}',rule(G,look if look<G or True else G,n))
