"""vocal_present: which networks should vote? band, note = the two of today; ear, strict = voice answers of music/FamilyEar.py and its strict copy; level = mean voice level of these two, (level - 0.3) x 10. Every song judged by networks that never heard it. missed/false (%) at the threshold giving the named false rate on the folder songs, as with live sound."""
import hashlib,numpy as np,sys; from pathlib import Path; from fam2 import load2,OPEN,HERE
V=Path('research/scoreboard/output/voice')
def get(pre,k,c): P={}; q=hashlib.md5((k+str(c)).encode()).hexdigest()[:8]; [P.update(np.load(V/f'{pre}_{q}_{i}.npz')) for i in range(5)]; return P
b=dict(h=48,late=6,back=.2,eq=.3); L={'band':get('f4','band',{**b,'steps':1500}),'note':get('f5','note',{**b,'steps':2400})}; S=load2()
g,h=(dict(np.load(HERE/f'fn/P_{n}.npz')) for n in('g1','h12'))
L['ear']={t:g[t][:,1] for t in g}; L['strict']={t:h[t][:,1] for t in h}; L['level']={t:10*((g[t][:,4].clip(0,1)+h[t][:,4].clip(0,1))/2-.3) for t in g}
X=[t for t in S if t[0]=='x' and all(t in L[k] for k in L)]; TH=np.arange(-4,6,.05)
def table(M,N):
    o=np.full((len(N),len(TH),2),np.nan)
    for q,t in enumerate(N):
        n=min([len(S[t][1])]+[len(L[k][t]) for k in M]); e=sum(w*L[k][t][:n] for k,w in M.items()); y,w=S[t][1][:n,1]>0,S[t][2][:n,1]>0
        for j,m in enumerate((y&w,~y&w)):
            if m.sum()>=200: s=np.searchsorted(np.sort(e[m]),TH,side='right')/m.sum(); o[q,:,j]=100*(s if j==0 else 1-s)
    return o
C={'today':dict(band=.5,note=.5),'+ear 1/3':dict(band=1/3,note=1/3,ear=1/3),'+strict 1/3':dict(band=1/3,note=1/3,strict=1/3),'+strict 1/2':dict(band=.25,note=.25,strict=.5),'+ear+strict 1/4 each':dict(band=.25,note=.25,ear=.25,strict=.25),'+ear+strict 1/3 each':dict(band=1/6,note=1/6,ear=1/3,strict=1/3),'strict alone':dict(strict=1.),'ear+strict':dict(ear=.5,strict=.5),'+strict 1/3, level':dict(band=1/3,note=1/3,strict=1/3,level=1/3),'ear+strict+level':dict(ear=1/3,strict=1/3,level=1/3)}
if __name__=='__main__':
    print(len(X),'folder songs')
    for n,M in C.items():
        a,o=table(M,X),table(M,OPEN); A=np.nanmean(a,0); O=np.nanmean(o,0); r=[]
        for f in(9,7,5,3.5): i=int(np.argmin(abs(A[:,1]-f))); r.append(f'{f}%: th {TH[i]:.2f} missed {A[i,0]:.1f} open {O[i,0]:.1f}/{O[i,1]:.1f}')
        i=int(np.argmin(abs(TH-1.5))); print('%-22s'%n,' | '.join(r),'| best sum %.1f'%A.sum(1).min(),'(at 1.5: %.1f/%.1f open %.1f/%.1f)'%(*A[i],*O[i]) if n=='today' else '',flush=True)
