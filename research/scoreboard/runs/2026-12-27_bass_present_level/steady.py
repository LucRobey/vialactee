"""Fewer switches: on above th + g, off below th - g. Songs graded by networks that never heard them, in real time; 0.35 network + 0.65 rule."""
from mix import *
def hy(p,on,off):
    a=np.where(p>on,1,np.where(p<off,0,-1)); i=np.where(a>=0,np.arange(len(a)),0); np.maximum.accumulate(i,out=i); return (a[i]==1)*1.
if __name__=='__main__':
    P=get('fewb',dict(h=32,steps=1200)); Q={}
    for p in sorted(SONGS.glob('*.npz')): r=(third(tail(level(np.load(p)),.5))-.5)*12; f=P[p.stem]; n=min(len(r),len(f)); Q[p.stem]=.35*f[:n]+.65*r[:n]
    SS={b:seqs('band',b) for b in (.6,2.)}; F=[t for t in Q if t[0]=='x']; sw=lambda q,N:np.mean([np.abs(np.diff(q[t])).sum()/len(q[t])*1200 for t in N])
    print('switches a minute, truth: folder %.1f open %.1f'%tuple(np.mean([np.abs(np.diff(SS[.6][t][0][1]*1.)).sum()/len(SS[.6][t][0][1])*1200 for t in N]) for N in (F,OPEN)))
    for g in (0,.25,.5,.75,1.,1.5):
        for th in (-1.,-.75,-.5):
            q={t:hy(v,th+g,th-g) for t,v in Q.items()}; print(f'th {th} g {g}','| switches folder %.1f open %.1f'%(sw(q,F),sw(q,OPEN)),*('| rests %s folder %.1f (%.0f/%.0f) open %.1f (%.0f/%.0f)'%(b,*grade(q,S,F,.5)[:3],*grade(q,S,OPEN,.5)[:3]) for b,S in SS.items()))
