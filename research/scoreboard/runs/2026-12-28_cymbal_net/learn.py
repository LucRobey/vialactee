"""As runs/2026-12-25_snare_net/learn.py, aimed at toms and cymbals: their outputs weigh more, and the songs that have them are drawn more often. tclearn.py name "dict" """
import sys,time; from pathlib import Path; import numpy as np,torch; from torch import nn
from learn import feat,target,Net,run,peaks; import learn
S=Path('C:/Users/lucro/Desktop/vialactee/research/scoreboard/output/snare/songs'); OUT=Path(sys.argv[3]); ids=[f'{i:02d}' for i in range(1,21,2)]
def train(h=80,late=6,kind='band',steps=5000,eq=.3,pos=4.,T=300,seed=0,drop=.2,threads=3,wt=(.5,.5,3,1,2),draw=True,event=.7):
    torch.set_num_threads(threads); torch.manual_seed(seed); r=np.random.default_rng(seed); A=[];E=[]
    for p in sorted(S.glob('[xj]*.npz')):
        z=np.load(p); x=feat(z,kind).astype(np.float16); y,w=target(z['act'],len(x),late); A.append((x,y,w)); E.append([np.flatnonzero((y[:,c]==1)) for c in (2,4)])
    n=np.concatenate([a[0][::50] for a in A]).astype(np.float32); mu,sd=n.mean(0),n.std(0)+1e-3; N=n.shape[1]; H=N//2; ax=np.linspace(-1,1,H,dtype=np.float32); net=Net(N,h,drop); o=torch.optim.AdamW(net.parameters(),lr=3e-3,weight_decay=2e-2); c=torch.optim.lr_scheduler.OneCycleLR(o,8e-3,steps); t0=time.time(); L=0; V=torch.tensor(wt,dtype=torch.float32)
    P=[np.array([min(len(e[k]),150) for e in E],float)**.5 for k in(0,1)]; P=[p/p.sum() for p in P]
    for q in range(steps):
        X=[];Y=[];W=[]
        for b in range(24):
            k=b%4
            if draw and k<2: i=r.choice(len(A),p=P[k]); a=int(np.clip(r.choice(E[i][k])-r.integers(40,T-10),0,len(A[i][0])-T))
            else: i=r.integers(len(A)); a=r.integers(0,len(A[i][0])-T)
            x,y,w=A[i]; u=x[a:a+T].astype(np.float32); u[:,:H]+=r.normal(0,eq)*ax+r.normal(0,eq)*np.cos(np.pi*ax*r.uniform(.5,2)+r.uniform(0,6)); X.append((u-mu)/sd); Y.append(y[a:a+T]); W.append(w[a:a+T]*(np.arange(T)>=30)[:,None])
        X,Y,W=(torch.from_numpy(np.stack(v).astype(np.float32)) for v in (X,Y,W)); l=(nn.functional.binary_cross_entropy_with_logits(net(X),Y,reduction='none')*W*V*(1+(pos-1)*Y)).mean(); o.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); o.step(); c.step(); L=.99*L+.01*float(l)
        if q%1000==999: print(q+1,round(L,4),round(time.time()-t0),'s',flush=True)
    net.eval(); return net,mu,sd
if __name__=='__main__':
    c=eval(sys.argv[2]); m=train(**c); np.savez(OUT/f'pred_{sys.argv[1]}.npz',**{t:run(m,feat(np.load(S/f'{t}.npz'),c.get('kind','band'))) for t in ids}); torch.save({'c':c,'mu':m[1],'sd':m[2],'s':m[0].state_dict()},OUT/f'net_{sys.argv[1]}.pt'); print('done',flush=True)
