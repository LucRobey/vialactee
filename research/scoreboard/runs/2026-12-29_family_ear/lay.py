"""layers: ways to count, open songs, networks that never heard them"""
import sys,json; from fam2 import load2,OPEN; import numpy as np; from pathlib import Path; from bassrel import D; from scipy.ndimage import uniform_filter1d
from research.scoreboard import scoreboard as SB
H=Path(__file__).resolve().parent; P=dict(np.load(H/f'fn/P_{sys.argv[1]}.npz')); K=('bass','vocals','other','drums'); spec=next(s for s in SB.SPEC['signals'] if s['name']=='layers'); out=Path('research/scoreboard/output/MultiBandOnsetAudioAnalyzer')
def hyst(v,on,off):
    s=False;o=np.zeros(len(v),bool)
    for i,x in enumerate(v): s=x>(off if s else on); o[i]=s
    return o
X={}
for t in OPEN:
    z=np.load(out/f'{t}.npz'); L=np.r_[P[t][4:,:4],np.repeat(P[t][-1:,:4],4,0)]; now=np.stack([np.nan_to_num(z[k+'_present'].astype(float))[1::3] for k in('bass','vocal','other','drums')],1); m=np.r_[D[t][0][6:],np.full(6,D[t][0][-1])]; n=min(len(L),len(now),len(m)); b=hyst(m[:n]+.03*np.clip(L[:n,0],-4,4),.56,.41)
    T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); c=np.load(f'research/truth/tracks/{t}.curves.npz'); X[t]=(L[:n],now[:n],b,T,{k:c[k] for k in c.files},len(z['layers']))
def g(f):
    r=[]
    for t in OPEN:
        L,now,b,T,C,N=X[t]; e=np.repeat(f(L,now,b),3)[:N].astype(float); e=np.r_[e,np.full(N-len(e),e[-1])]; q=SB.grade_signal(spec,e,T,C,60.); d=q.get('detail') or {}; r.append((q['checked'],d.get('within_one',np.nan)))
    r=100*np.array(r,float); return '%.1f within one %.1f | '%tuple(np.nanmean(r,0))+' '.join('%.0f'%x for x in r[:,0])
th=np.array([-1.,.5,1.,0.]); sg=lambda x:1/(1+np.exp(-x)); bb=lambda now,b:np.c_[b,now[:,1:]]
if __name__=='__main__':
    print('today',g(lambda L,n,b:n.sum(1))); print('better bass',g(lambda L,n,b:bb(n,b).sum(1))); print('network',g(lambda L,n,b:(L>th).sum(1)))
    for w in(.3,.5,.7):
        for k in(.5,1,2): print(f'part network {w} slope {k}',g(lambda L,n,b:np.rint(((1-w)*bb(n,b)+w*sg(k*(L-th))).sum(1))),'| each',g(lambda L,n,b:(((1-w)*bb(n,b)+w*sg(k*(L-th)))>.5).sum(1)))
    for s in(10,20,40): print('smoothed',s,g(lambda L,n,b:np.rint(uniform_filter1d((.5*bb(n,b)+.5*sg(L-th)).sum(1),s))),'| today',g(lambda L,n,b:np.rint(uniform_filter1d(n.sum(1).astype(float),s))))
