"""A small causal network, 60 steps a second, learned from ADTOF on the 142 songs outside the truth; five outputs (kick, snare, tom, hat, cymbal), the snare is the one used.
Input: ln(1+bands) minus its own 3 s level, and its rise over 3 ticks. Usage: learn.py name "dict" """
import sys,time; from pathlib import Path
import numpy as np, torch; from torch import nn; from scipy.signal import lfilter
R=Path.cwd(); D=R/'research/scoreboard/output/snare'; S=D/'songs'; Q=np.exp(-1/180); ids=[f'{i:02d}' for i in range(1,21,2)]
def feat(z,kind):
    X=[z[k].astype(np.float32) for k in (('band',) if kind=='band' else ('note',) if kind=='note' else ('band','note'))]; b=z['band'].astype(np.float32); lev=np.log(np.expm1(b).mean(1)+1)
    slow=lfilter([1-Q],[1,-Q],lev,zi=[Q*lev[0]])[0][:,None]; x=np.concatenate(X,1)-slow; d=x-np.concatenate([np.repeat(x[:1],3,0),x[:-3]]); return np.concatenate([x,d],1).astype(np.float32)
def peaks(a,th):
    m=np.maximum.reduce([np.roll(a,k) for k in range(-3,4)]); i=np.flatnonzero((a>=m)&(a>th)); return i[np.diff(i,prepend=-99)>3]
def target(act,n,late):
    Y=np.zeros((n,5),np.float32); W=np.ones((n,5),np.float32)
    for c in range(5):
        a=act[:,c].astype(np.float32)
        for i in peaks(a,.1):
            k=int(round(i*.6))+late
            if k+2>=n: continue
            if a[i]<.3: W[max(0,k-2):k+3,c]=0; continue
            Y[k,c]=1; Y[k+1,c]=max(Y[k+1,c],.6); Y[k-1,c]=max(Y[k-1,c],.3) if k else 0
    return Y,W
class Net(nn.Module):
    def __init__(s,n,h,drop): super().__init__(); s.i=nn.Linear(n,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,5); s.d=nn.Dropout(drop)
    def forward(s,x): return s.o(s.d(s.g(torch.tanh(s.i(x)))[0]))
def train(h=48,late=2,kind='band',steps=4000,eq=.3,pos=4.,T=240,seed=0,drop=.1,threads=3):
    torch.set_num_threads(threads); torch.manual_seed(seed); r=np.random.default_rng(seed); A=[]
    for p in sorted(S.glob('[xj]*.npz')):
        z=np.load(p); x=feat(z,kind).astype(np.float16); A.append((x,*target(z['act'],len(x),late)))
    n=np.concatenate([a[0][::50] for a in A]).astype(np.float32); mu,sd=n.mean(0),n.std(0)+1e-3; N=n.shape[1]; H=N//2; ax=np.linspace(-1,1,H,dtype=np.float32); net=Net(N,h,drop); o=torch.optim.AdamW(net.parameters(),lr=3e-3,weight_decay=1e-2); c=torch.optim.lr_scheduler.OneCycleLR(o,8e-3,steps); t0=time.time(); L=0
    for q in range(steps):
        X=[];Y=[];W=[]
        for i in r.integers(len(A),size=24):
            x,y,w=A[i]; a=r.integers(0,len(x)-T); u=x[a:a+T].astype(np.float32); u[:,:H]+=r.normal(0,eq)*ax+r.normal(0,eq)*np.cos(np.pi*ax*r.uniform(.5,2)+r.uniform(0,6)); X.append((u-mu)/sd); Y.append(y[a:a+T]); W.append(w[a:a+T]*(np.arange(T)>=30)[:,None])
        X,Y,W=(torch.from_numpy(np.stack(v).astype(np.float32)) for v in (X,Y,W)); l=(nn.functional.binary_cross_entropy_with_logits(net(X),Y,reduction='none')*W*(1+(pos-1)*Y)).mean(); o.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); o.step(); c.step(); L=.99*L+.01*float(l)
        if q%1000==999: print(q+1,round(L,4),round(time.time()-t0),'s',flush=True)
    net.eval(); return net,mu,sd
def run(m,x):
    with torch.no_grad(): return torch.sigmoid(m[0](torch.from_numpy((x-m[1])/m[2])[None])[0]).numpy()
if __name__=='__main__':
    c=eval(sys.argv[2]); m=train(**c); P={}
    for t in ids: P[t]=run(m,feat(np.load(S/f'{t}.npz'),c.get('kind','band')))
    np.savez(D/f'pred_{sys.argv[1]}.npz',**P); torch.save({'c':c,'mu':m[1],'sd':m[2],'s':m[0].state_dict()},D/f'net_{sys.argv[1]}.pt'); print('done')
