"""Averages of the networks of learn3.py, and what different settings trade. Real time."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from learn3 import *
H=REPO/'research/scoreboard/output/voice'; S=allseqs(); L={n:dict(np.load(H/f'l3_{n}.npz')) for n in ('a0','b0','b1','b2','b3')}
for c in (('b0','b1'),('b1','b2'),('b0','b1','b2'),('b0','b1','b2','b3'),('a0','b0','b1','b2')): report('+'.join(c),{t:np.mean([L[n][t] for n in c],0) for t in S},S)
T=[n for n in S if n not in ids]
for n in ('b1','b2'):
    print(n,'on/off: missed/false, songs outside the truth;',' '.join(f'{on}/{off}: {err(L[n],S,T,on,off)[1]:.0f}/{err(L[n],S,T,on,off)[2]:.1f}' for on,off in ((0,0),(.5,.5),(1,0),(1,1),(1.5,0),(1.5,1),(2,1),(2.5,1),(3,1.5))))
