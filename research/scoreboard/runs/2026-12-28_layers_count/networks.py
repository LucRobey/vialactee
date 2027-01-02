import sys,os; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
import numpy as np,torch; from torch import nn; from scipy.signal import lfilter
from agree import *; K=list(FAM); OPEN=[f'{i:02d}' for i in range(1,21,2)]; D=Path('research/analyzer_trials/output/bass_songs'); Q=np.exp(-1/60)
third=lambda x:x[:len(x)//3*3].reshape(-1,3,*x.shape[1:]).mean(1)
def feat(z):
    B=z['band'].astype(float); X=third(np.log(B+1)); L=third(z['low'].astype(float))[:,1:41]; lv=np.log(third(B).mean(1)+1); s=lfilter([1-Q],[1,-Q],lv,zi=[Q*lv[0]])[0][:,None]; return np.c_[X-s,L-2*s,lv[:,None]-s,lv].astype(np.float32)
def seqs():
    S={}
    for p in sorted(D.glob('*.npz')):
        z=np.load(p); f=feat(z); t=p.stem
        if t[0]=='x':
            l=z['loud_db']; n=len(l); R={}; A={}
            for k,s in FAM.items():
                a=[M.regions_to_mask(M.regions(M.stem_presence(z[f'stem_{s}_db{x}'],l,M.STEM_REL_DB[s]),min_s=1.,bridge_s=.6),n) for x in('','_2')]; R[k]=a[0]; A[k]=a[0]==a[1]
            au=l>-50
        else: R,A,au,_=truth(t)
        n=min(len(f),len(au)); S[t]=(f[:n],np.stack([R[k][:n] for k in K],1).astype(np.float32),np.stack([(A[k]&au)[:n] for k in K],1).astype(np.float32))
    return S
class Net(nn.Module):
    def __init__(s,n,h,drop): super().__init__(); s.i=nn.Linear(n,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,4); s.d=nn.Dropout(drop)
    def forward(s,x): return s.o(s.d(s.g(s.d(torch.tanh(s.i(x))))[0]))
def train(S,hold,h=48,late=6,steps=1500,drop=.3,eq=.3,T=300,seed=0):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(1); N=[k for k in S if k not in hold]; A=np.concatenate([S[k][0][::4] for k in N]); mu,sd=A.mean(0),A.std(0)+1e-6; net=Net(A.shape[1],h,drop); o=torch.optim.AdamW(net.parameters(),lr=3e-3,weight_decay=2e-2); c=torch.optim.lr_scheduler.OneCycleLR(o,6e-3,steps); ax=np.linspace(-1,1,A.shape[1])
    for _ in range(steps):
        X=[];Y=[];W=[]
        for k in rng.choice(N,16):
            f,y,w=S[k]; a=rng.integers(0,max(1,len(f)-T-late)); x=f[a:a+T]
            if len(x)<T: continue
            X.append((x+(rng.normal(0,eq)*ax+rng.normal(0,eq)*np.cos(np.pi*ax*rng.uniform(.5,3)+rng.uniform(0,6)))[None].astype(np.float32)-mu)/sd); ww=np.r_[np.zeros((late,4)),w[a:a+T-late]]; ww[:20]=0; Y.append(np.r_[np.zeros((late,4)),y[a:a+T-late]]); W.append(ww)
        x,y,w=(torch.from_numpy(np.stack(v).astype(np.float32)) for v in(X,Y,W)); l=(nn.functional.binary_cross_entropy_with_logits(net(x),y,reduction='none')*w).mean(); o.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); o.step(); c.step()
    net.eval(); return net,mu,sd
def run(m,f):
    with torch.no_grad(): return torch.sigmoid(m[0](torch.from_numpy(((f-m[1])/m[2]).astype(np.float32))[None])[0]).numpy()
def fold(a):
    c,i=a; q=Path(__file__).parent/'ln'/('%s_%d.npz'%('_'.join(f'{k}{v}' for k,v in c),i))
    if q.exists(): return dict(np.load(q)),c
    S=seqs(); N=sorted(S); m=train(S,OPEN[i::5]+[n for n in N if n not in OPEN][i::5],**dict(c)); r={t:run(m,S[t][0]) for t in OPEN[i::5]}; np.savez(q,**r); return r,c
if __name__=='__main__':
    late=6; C=[dict(h=48),dict(h=96,drop=.4)]
    with ProcessPoolExecutor(10) as e: R_=list(e.map(fold,[(tuple(c.items()),i) for c in C for i in range(5)]))
    shift=lambda x:np.r_[x[late:],np.repeat(x[-1:],late,0)]; rows=[]
    T={t:truth(t) for t in OPEN}
    prod={}
    for t in OPEN:
        r=np.load(P+t+'.npz'); n=len(T[t][2]); prod[t]=np.stack([np.r_[(g:=np.nan_to_num(r[k][::3].astype(float))[:n]),np.zeros(n-len(g))]>th for k,th in(('drums_present',0),('bass_present',0),('vocal_present',0),('other_level',.3))],1)
    def rep(name,E):
        r=[]
        for t in OPEN:
            R,A,au,_=T[t]; ok=au&A['drums']&A['bass']&A['vocal']&A['other']; L=sum(R[k].astype(int) for k in K); n=min(len(E[t]),len(ok)); e=E[t][:n]; ok=ok[:n]; c=e if e.ndim==1 else e.sum(1); r.append([100*(c==L[:n])[ok].mean(),100*(abs(c-L[:n])<=1)[ok].mean(),(np.diff(c)!=0).sum()/n*1200]+([100*(e[:,j]==R[k][:n])[ok].mean() for j,k in enumerate(K)] if e.ndim==2 else [np.nan]*4))
        r=np.array(r); print(name,'exact %.1f within one %.0f changes a minute %.0f | right on drums %.0f bass %.0f voice %.0f other %.0f |'%tuple(np.nanmean(r,0)),' '.join('%.0f'%x for x in r[:,0]),flush=True)
    rep('installed signals + other_level > .3',prod); q=dict(prod)
    for t in OPEN: q[t]=prod[t].copy(); n=len(q[t]); q[t][:,3]=T[t][0]['other'][:n]
    rep('  the same with a perfect other_present',q)
    for j,c in enumerate(C):
        E={}; [E.update(r[0]) for r in R_[j*5:j*5+5]]; E={t:shift(x) for t,x in E.items()}; rep(str(c),{t:x>.5 for t,x in E.items()})
        rep('  rounded sum',{t:np.rint(x.sum(1)).astype(int) for t,x in E.items()})
        mix={t:(x[:(n:=min(len(x),len(prod[t])))]+prod[t][:n])/2 for t,x in E.items()}; rep('  mean with the installed',{t:x>.5 for t,x in mix.items()})
        a=np.exp(-.05/.5); sm={t:np.rint(lfilter([1-a],[1,-a],x.sum(1))).astype(int) for t,x in mix.items()}; rep('  mean, sum smoothed .5 s',sm)
