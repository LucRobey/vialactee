"""Simple rules for bass_present, replayed on the ten open songs from what the analyser records. Two ways to read the truth: rests of at most 0.6 s bridged (as written), or 2 s.
Score = mean of "yes when the bass plays" and "no when it does not", where the two separation tools agree. Usage: base.py"""
import json; import numpy as np
from research.truth import measures as M
IDS=[f'{i:02d}' for i in range(1,21,2)]; REL=M.STEM_REL_DB['bass']
def truth(t,bridge):
    c=np.load(f'research/truth/tracks/{t}.curves.npz'); L=c['loud_db']; n=len(L); m=[]
    for k in ('stem_bass_db','stem_bass_db_2'): m.append(M.regions_to_mask(M.regions(M.stem_presence(c[k],L,REL),min_s=1.0,bridge_s=bridge),n))
    return m[0],(m[0]==m[1])&(L>M.SILENCE_DB)
def rec(t):
    z=np.load(f'research/scoreboard/output/MultiBandOnsetAudioAnalyzer/{t}.npz'); return {k:np.nan_to_num(z[k].astype(float)) for k in ('bass_level','loudness','band_bass','band_sub','kick_level')}
def ma(x,s): k=max(1,int(s*60)); c=np.cumsum(np.r_[0,np.pad(x,(k//2,k-k//2-1),mode='edge')]); return (c[k:]-c[:-k])/k
def bal(e,m,ok):
    e=e[(np.arange(len(m))*3).clip(0,len(e)-1)]; a,b=m&ok,~m&ok; return (e[a].mean() if a.sum()>=100 else np.nan),(1-e[b].mean() if b.sum()>=100 else np.nan)
def closed(e,s):
    return M.regions_to_mask(M.regions(e,hz=60,min_s=.5,bridge_s=s),len(e),60)
if __name__=='__main__':
    X={t:rec(t) for t in IDS}
    for br in (.6,2.,3.):
        T={t:truth(t,br) for t in IDS}; print('truth bridged',br,'agree',[int(100*T[t][1].mean()) for t in IDS],'on',[int(100*T[t][0].mean()) for t in IDS])
        for name,f in (('bass_level',lambda x:x['bass_level']),('bass_level - .5 loudness',lambda x:x['bass_level']-.5*x['loudness']),('bass_level - loudness',lambda x:x['bass_level']-x['loudness']),('band_bass',lambda x:x['band_bass'])):
            b=None
            for w in (.5,1,2):
                Y={t:ma(f(X[t]),w) for t in IDS}
                for th in np.quantile(np.concatenate(list(Y.values())),np.linspace(.05,.75,29)):
                    for g in (0,1.5):
                        r=np.array([bal(closed(Y[t]>th,g) if g else Y[t]>th,*T[t]) for t in IDS]); s=np.nanmean(np.nanmean(r,1))
                        if b is None or s>b[0]: b=(s,w,th,g,r)
            print('  %-26s %.1f window %.1f over %.2f bridge %.1f | yes %.0f no %.0f |'%(name,100*b[0],*b[1:4],*(100*np.nanmean(b[4],0))),' '.join('%.0f/%.0f'%(100*u,100*v) for u,v in b[4]))
