"""How much of the network, how much of the simple rule, and how early the answer can be released while there is a look-ahead."""
from mix import *
if __name__=='__main__':
    P=get('fewb',dict(h=32,steps=1200)); RU={p.stem:(third(tail(level(np.load(p)),.5))-.5)*12 for p in sorted(SONGS.glob('*.npz'))}
    for wt in (.35,.5,.65):
        Q={t:wt*P[t][:min(len(P[t]),len(RU[t]))]+(1-wt)*RU[t][:min(len(P[t]),len(RU[t]))] for t in P}
        for sh in (0,4,6,8,10):
            q={t:np.r_[v[sh:],np.full(sh,v[-1])] for t,v in Q.items()}; o=[]
            for br in (.6,2.):
                S=seqs('band',br); F=[t for t in S if t[0]=='x']; c=lambda th:(grade(q,S,F,th)[0]*49+grade(q,S,OPEN,th)[0]*10)/59; th=max(np.arange(-3,2,.25),key=c); o.append('over %5.2f folder %.1f (%.0f/%.0f) open %.1f (%.0f/%.0f)'%(th,*grade(q,S,F,th)[:3],*grade(q,S,OPEN,th)[:3]))
            print('weight',wt,'earlier',sh/20,'s |',' || '.join(o),flush=True)
