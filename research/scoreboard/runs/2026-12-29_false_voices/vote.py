"""vocal_present: today's two networks, with and without the voice answer of the ear; every song by networks that never heard it; as with live sound (no shift). missed / false at the threshold where the two rates cost least, and missed at equal false."""
import hashlib,numpy as np,sys; from pathlib import Path; from fam2 import load2,OPEN,HERE
V=Path('research/scoreboard/output/voice')
def get(pre,k,c): P={}; q=hashlib.md5((k+str(c)).encode()).hexdigest()[:8]; [P.update(np.load(V/f'{pre}_{q}_{i}.npz')) for i in range(5)]; return P
b=dict(h=48,late=6,back=.2,eq=.3); L={'band':get('f4','band',{**b,'steps':1500}),'n24':get('f5','note',{**b,'steps':2400})}; S=load2()
for g in sys.argv[1:]: P=dict(np.load(HERE/f'fn/P_{g}.npz')); L[g]={t:P[t][:,1] for t in P}
T=[t for t in S if t[0]=='x' and all(t in L[k] for k in L)]; O=OPEN; print(len(T),'folder songs')
def rates(M,N,th):
    r=[]
    for t in N:
        n=min([len(S[t][1])]+[len(L[k][t]) for k in M]); e=sum(w*L[k][t][:n] for k,w in M.items())>th; y,w=S[t][1][:n,1]>0,S[t][2][:n,1]>0; a,b=y&w,~y&w; r.append((100*(~e[a]).mean() if a.sum()>=200 else np.nan,100*e[b].mean() if b.sum()>=200 else np.nan))
    return np.array(r)
g=sys.argv[1:]; C={'today':{'band':.5,'n24':.5},'ear alone':{k:1/len(g) for k in g},**{f'today {1-w:.2f} ear {w}':{'band':(1-w)/2,'n24':(1-w)/2,**{k:w/len(g) for k in g}} for w in(.33,.5,.67)}}
for n,M in C.items():
    TH=np.arange(-3,5,.05); A=[np.nanmean(rates(M,T,x),0) for x in TH]; out=[]
    for f in(7.5,5.,3.5):
        i=int(np.argmin([abs(a[1]-f) for a in A])); o=rates(M,O,TH[i]); m=np.nanmean(o,0); out.append(f'th {TH[i]:.2f}: folder {A[i][0]:.0f}/{A[i][1]:.1f} open {m[0]:.0f}/{m[1]:.1f}')
    print('%-24s'%n,' | '.join(out),'|',' '.join('%.0f/%.0f'%tuple(x) for x in o),flush=True)
