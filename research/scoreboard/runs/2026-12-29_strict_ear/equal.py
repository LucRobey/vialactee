"""Trainings compared at the same share of lost singing on the folder songs (each lowered or raised by d), songs never heard."""
import sys; sys.argv=sys.argv[:1]
from lev import *
D={n:dict(np.load(HERE/f'fn/P_{n}.npz')) for n in('g0','g1','h4','h12')}; m2=lambda a,b:{t:(D[a][t]+D[b][t])/2 for t in D[a]}
D['g1+g0']=m2('g1','g0'); D['g1+h4']=m2('g1','h4'); D['g1+h12']=m2('g1','h12'); D['h4+h12']=m2('h4','h12'); X=[t for t in D['g1'] if t[0]=='x']
for tgt in(3.,4.,5.):
    for n,P in D.items():
        a,b=-.2,.3
        for _ in range(11):
            m=(a+b)/2
            if ev(P,X,m)[2]<tgt: a=m
            else: b=m
        f,o=ev(P,X,m),ev(P,OPEN,m); print('lost %.0f %-7s d %+.3f | folder follows %.1f false %.1f | open follows %.1f false %.1f lost %.1f'%(tgt,n,m,f[0],f[1],*o),flush=True)
