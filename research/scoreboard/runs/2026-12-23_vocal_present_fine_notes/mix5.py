"""Averages of the shared-filter networks and the 32-band one, and what the threshold trades."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from learn4 import *
import hashlib
H=Path(__file__).parent
def get(pre,k,c): P={}; q=hashlib.md5((k+str(c)).encode()).hexdigest()[:8]; [P.update(np.load(H/f'{pre}_{q}_{i}.npz')) for i in range(5)]; return P
b=dict(h=48,late=6,back=.2,eq=.3); L={'band':get('f4','band',{**b,'steps':1500}),'n12':get('f5','note',{**b,'steps':1200}),'m12':get('f5','mel96',{**b,'steps':1200}),'n24':get('f5','note',{**b,'steps':2400}),'n24s':get('f5','note',{**b,'steps':2400,'shift':3})}
S0=fine('band'); S={t:[(None,*[z[:min(len(L[n][t]) for n in L)] for z in v[0][1:]])] for t,v in S0.items()}; L={n:{t:P[t][:len(S[t][0][1])] for t in S} for n,P in L.items()}
for c in (('n24','n24s'),('n24','m12'),('band','n24','m12'),('band','n24s','m12'),('band','n24','n24s'),('band','n24','n24s','m12')): report('+'.join(c),{t:np.mean([L[n][t] for n in c],0) for t in S},S)
T=[n for n in S if n not in ids]
for c in (('n24',),('band','n24')):
    P={t:np.mean([L[n][t] for n in c],0) for t in S}; print(c,'missed/false, songs outside the truth:',' '.join(f'{x}/{y}: {err(P,S,T,x,y)[1]:.0f}/{err(P,S,T,x,y)[2]:.1f}' for x,y in ((0,0),(.5,.5),(1,.5),(1,1),(1.5,1),(1.5,1.5),(2,1),(2,2))))
