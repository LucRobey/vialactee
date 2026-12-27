"""The simple rule with two thresholds: m = mean of bass_level over W s; on above a, off below b. 49 folder songs and ten open songs, in real time."""
from mix import *; from steady import hy
if __name__=='__main__':
    SS={b:seqs('band',b) for b in (.6,2.)}; L={p.stem:level(np.load(p)) for p in sorted(SONGS.glob('*.npz'))}; F=[t for t in L if t[0]=='x']; r=[]
    sw=lambda q,N:np.mean([np.abs(np.diff(q[t])).sum()/len(q[t])*1200 for t in N])
    for w in (.25,.5,1.):
        M_={t:third(tail(x,w)) for t,x in L.items()}
        for mid in np.arange(.40,.57,.02):
            for g in (0,.02,.04,.06,.08,.1):
                q={t:hy(v,mid+g,mid-g) for t,v in M_.items()}; G=[(grade(q,S,F,.5),grade(q,S,OPEN,.5)) for S in SS.values()]; r.append((np.mean([(49*a[0]+10*b[0])/59 for a,b in G[:1]]),w,mid,g,sw(q,F),sw(q,OPEN),G))
    for g in (0,.02,.04,.06,.08,.1):
        for x in sorted([x for x in r if x[3]==g],key=lambda x:-x[0])[:3]: print('all %.1f | W %.2f middle %.2f half gap %.2f | switches a minute folder %.1f open %.1f'%x[:6],*('| rests %s folder %.1f (%.0f/%.0f) open %.1f (%.0f/%.0f)'%(b,*G[0][:3],*G[1][:3]) for b,G in zip(SS,x[6])))
