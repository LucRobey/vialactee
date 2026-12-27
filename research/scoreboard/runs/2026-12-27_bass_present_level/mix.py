"""Several networks, alone and averaged, and with the simple rule; one threshold for all 59 songs (chosen on them, so a little flattering for all alike)."""
from learn import *; from tune import tail
def get(k,c,W=15):
    with ProcessPoolExecutor(W) as p: R=list(p.map(fold,[(k,tuple(c.items()),i,None) for i in range(5)]))
    P={}; [P.update(r) for r in R]; return P
if __name__=='__main__':
    C={'few, no bass-less copies':('few',dict(h=16,steps=1200,back=0.)),'fewb':('fewb',dict(h=32,steps=1200)),'fewb, no bass-less copies':('fewb',dict(h=32,steps=1200,back=0.)),'fewb seed 1':('fewb',dict(h=32,steps=1200,seed=1)),'fewb seed 2':('fewb',dict(h=32,steps=1200,seed=2)),'fewb more dropout':('fewb',dict(h=32,steps=1200,drop=.5,l2=.1)),
       'low':('low',dict(h=32,steps=1200)),'few':('few',dict(h=16,steps=1200)),'fewb late 10':('fewb',dict(h=32,steps=1200,late=10))}
    P={n:get(*c) for n,c in C.items()}; RU={p.stem:(third(tail(level(np.load(p)),.5))-.5)*12 for p in sorted(SONGS.glob('*.npz'))}
    avg=lambda *q:{t:sum(x[t][:min(len(y[t]) for y in q)] for x in q)/len(q) for t in q[0]}
    P['rule']=RU; P['fewb x3']=avg(P['fewb'],P['fewb seed 1'],P['fewb seed 2']); P['fewb x3 + few + low']=avg(P['fewb x3'],P['few'],P['low']); P['fewb x3 + rule']=avg(P['fewb x3'],RU); P['few + rule']=avg(P['few'],RU); P['all + rule']=avg(P['fewb x3 + few + low'],RU)
    for br in (.6,2.):
        S=seqs('band',br); N=list(S); F=[t for t in N if t[0]=='x']; print('--- rests',br)
        for n,p in P.items():
            c=lambda th:grade(p,S,F,th)[0]*.5+grade(p,S,OPEN,th)[0]*.5; th=max(np.arange(-3,3.1,.25),key=c); print('%-28s over %5.2f | folder %.1f missed %.0f wrongly on %.0f'%(n,th,*grade(p,S,F,th)[:3]),'| open %.1f missed %.0f wrongly on %.0f |'%grade(p,S,OPEN,th)[:3],' '.join('%.0f/%.0f'%tuple(x) for x in grade(p,S,OPEN,th)[3]),flush=True)
