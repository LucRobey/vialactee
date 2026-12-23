"""The network of learn2.py on bands only, learned from 49 songs of the folder, 10 open songs and 93 Jamendo songs. Every song is graded by a network that never heard it (5 folds over
the 152 songs), and in real time. ON / OFF are chosen on the 142 songs that are not open songs, then read on the open songs."""
import sys,glob; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from learn2 import *
JS=REPO/'research/analyzer_trials/output/jamendo/seen'
def allseqs():
    S={k:[(f[:,:32],y,w) for f,y,w in v] for k,v in seqs().items()}
    for p in sorted(JS.glob('j*.npz')):
        if str(np.load(p)['song']) in ('03 - Say me Good Bye','03 - Si Dieu'): continue      # the marks do not fit the recording
        d=np.load(p); L=third(np.log(d['B'].astype(float)+1)); lev=np.log(third(d['B'].astype(float)).mean(1)+1); q=np.exp(-1/60); f=(L-lfilter([1-q],[1,-q],lev,zi=[q*lev[0]])[0][:,None]).astype(np.float32); y=d['sung'][:len(f)]
        # 0.2 s around a hand-made mark is not graded
        w=np.full(len(y),True); [w.__setitem__(slice(max(0,i-4),i+5),False) for i in np.flatnonzero(np.diff(y.astype(int)))]; S[p.stem]=[(f[:len(y)],y,w)]
    return S
def hyst(p,on,off):
    a=np.where(p>on,1,np.where(p<=off,0,-1)); i=np.where(a>=0,np.arange(len(a)),0); np.maximum.accumulate(i,out=i); return a[i]==1
def err(P,S,names,on,off):
    r=[]
    for t in names:
        f,y,k=S[t][0]; e=hyst(P[t],on,off); r.append((100*(~e)[y&k].mean() if (y&k).sum()>200 else np.nan,100*e[~y&k].mean() if (~y&k).sum()>200 else np.nan))
    r=np.array(r); a,b=np.nanmean(r,0); return (a+2*b)/3,a,b,r
def fold(a):
    c,i=a; q=Path(__file__).parent/('fold_%s_%d.npz'%(__import__('hashlib').md5(str(c).encode()).hexdigest()[:8],i))
    if q.exists(): return dict(np.load(q))
    P=fold_run(c,i); np.savez(q,**P); print('fold',i,'done',flush=True); return P
def fold_run(c,i):
    S=allseqs(); N=sorted(S); hold=ids[i::5]+[n for n in N if n not in ids][i::5]; m=train(S,hold,**c); return {t:run(m,S[t][0][0]) for t in hold}
def report(name,P,S):
    G={'folder':[n for n in S if n[0]=='x'],'jamendo':[n for n in S if n[0]=='j'],'open':ids}; T=G['folder']+G['jamendo']
    on,off=min(((x,y) for x in np.arange(-.5,3.1,.25) for y in np.arange(-1,2.1,.5) if y<=x),key=lambda q:err(P,S,T,*q)[0]); print(name,f'| on {on} off {off} |',' | '.join('%s cost %.1f missed %.0f false %.1f'%(g,*err(P,S,n,on,off)[:3]) for g,n in G.items()),'| open songs',' '.join('/'.join('-' if np.isnan(x) else f'{x:.0f}' for x in q) for q in err(P,S,ids,on,off)[3]),flush=True)
if __name__=='__main__':
    C=[eval(x) for x in sys.argv[2:]]; S=allseqs()
    J=[(c,i) for c in C for i in range(5)]; W=int(__import__('os').environ.get('W','6'))
    if W==1: R=[fold(x) for x in J]
    else:
        with ProcessPoolExecutor(W) as p: R=list(p.map(fold,J))
    for j,c in enumerate(C):
        P={}; [P.update(r) for r in R[j*5:j*5+5]]; np.savez(Path(__file__).parent/f'l3_{sys.argv[1]}{j}.npz',**P); report(str(c),P,S)
