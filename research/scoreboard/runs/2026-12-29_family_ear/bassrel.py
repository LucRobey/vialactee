"""bass: today's rule, and a limit that follows the song: on when m > max(ON, ref - d), ref = loudest m heard lately (half-life H s)"""
import numpy as np; from pathlib import Path; from research.truth import measures as M
A=Path('research/analyzer_trials/output/bass_songs'); OPEN=[f'{i:02d}' for i in range(1,21,2)]
from learn import level,third,labels
D={}
for p in sorted(A.glob('*.npz')):
    d=np.load(p); y,w,au=labels(p.stem,d,.6); l=third(level(d)); k=np.cumsum(np.r_[0,l]); i=np.arange(len(l)); m=(k[i+1]-k[np.maximum(0,i-9)])/(i-np.maximum(0,i-9)+1); mix=(d if p.stem[0]=='x' else np.load(f'research/truth/tracks/{p.stem}.curves.npz'))['loud_db']; n=min(len(m),len(y)); D[p.stem]=(m[:n],y[:n],w[:n],mix[:n])
def rule(m,on=.54,gap=.12,d=9.,H=60.,late=6):
    s=False;r=0.;o=np.zeros(len(m),bool);q=.5**(1/20/H)
    for i,v in enumerate(m): r=max(v,r*q); t=max(on,r-d); s=v>(t-gap if s else t); o[i]=s
    return np.r_[o[late:],np.full(late,o[-1])]
def grade(f,N):
    r=[]
    for t in N: m,y,w,_=D[t]; e=f(m); a,b=y&w,~y&w; r.append((1-e[a].mean() if a.sum()>=100 else np.nan,e[b].mean() if b.sum()>=100 else np.nan))
    r=100*np.array(r); return 100-np.nanmean(np.nanmean(r,1)),*np.nanmean(r,0),r
F=[t for t in D if t[0]=='x']
if __name__=='__main__':
    for t in OPEN:
        m,y,w,mix=D[t]; e=rule(m); b=~y&w; a=y&w; print(t,'no-bass %3.0f s, wrongly on %3.0f s | m with bass p10/50/90'%(b.sum()/20,(e&b).sum()/20),np.round(np.percentile(m[a],[10,50,90]),2),'| m when wrong',np.round(np.percentile(m[e&b],[10,50,90]),2) if (e&b).sum()>20 else '-','| stretches',[(round(s),round(z)) for s,z in M.regions(e&b,min_s=2.,bridge_s=1.)][:12])
    P=lambda n,f:print('%-26s'%n,'folder %.1f missed %.1f wrong %.1f'%grade(f,F)[:3],'| open %.1f missed %.1f wrong %.1f |'%grade(f,OPEN)[:3],' '.join('%.0f/%.0f'%tuple(x) for x in grade(f,OPEN)[3]),flush=True)
    P('today',rule)
    for on in(.54,.6):
        for d in(.05,.1,.15,.2,.25): P(f'on {on} ref-{d}',lambda m:rule(m,on=on,d=d))
    for on in(.5,.58,.62,.66,.7): P(f'on {on}',lambda m:rule(m,on=on))
