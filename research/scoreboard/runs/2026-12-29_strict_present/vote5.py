"""The strict answer and the level are 0.1 s earlier than today's two networks (learned to answer 0.2 s late, not 0.3): wait for them? Or average them over the last n steps?"""
import vote4; from vote4 import *
base={k:dict(L[k]) for k in('strict','level')}
for n,d in((1,0),(1,2),(3,0),(3,1),(5,0),(7,0)):
    for k in base: L[k]={t:np.convolve(np.r_[np.repeat(v[:1],n-1+d),v],np.ones(n)/n,'valid')[:len(v)] for t,v in base[k].items()}
    for gap in(0,.5):
        a,b=0,6
        for _ in range(9):
            m=(a+b)/2
            if ev(F,m,gap,X)[1]>6: a=m
            else: b=m
        print(f'mean of {n}, wait {d}, gap {gap}, on {m:.2f}','folder %.1f/%.1f %.0f a min'%tuple(ev(F,m,gap,X)),'open %.1f/%.1f %.0f a min'%tuple(ev(F,m,gap,OPEN)),flush=True)
