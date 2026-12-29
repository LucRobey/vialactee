"""One ear for the bar: 20 steps a second, learned from Beat This on the 142 songs outside the truth: is this a beat, is this the first beat of a bar? dlearn.py name "dict" """
import sys,json,time,collections; from pathlib import Path; import numpy as np,torch; from torch import nn; from scipy.signal import lfilter
HERE=Path(__file__).parent; SN=Path('research/scoreboard/output/snare/songs'); OPEN=[f'{i:02d}' for i in range(1,21,2)]
Q=np.exp(-1/60)
def feat(z,kind='both'):
    n=len(z['band'])//3; b=z['band'][:n*3].astype(np.float32); lev=np.log(np.expm1(b).mean(1)+1).reshape(n,3).mean(1); slow=lfilter([1-Q],[1,-Q],lev,zi=[Q*lev[0]])[0][:,None]
    d=np.maximum(0,b-np.r_[b[:1],b[:-1]]).reshape(n,3,-1).max(1)*3; x=[b.reshape(n,3,-1).mean(1)-slow,d]
    if kind=='both': x.append(z['note'][:n*3].astype(np.float32).reshape(n,3,-1).mean(1)-slow)
    return np.concatenate(x,1).astype(np.float32)
def labels():
    L={}
    for f in (HERE/'meters').glob('*.json'): d=json.loads(f.read_text(encoding='utf-8')); L[Path(d['file']).name]=[np.array(v) for v in d['bt']]
    return L
def good(b,w):
    if len(w)<8: return False
    c=np.diff([np.abs(b-x).argmin() for x in w]); return collections.Counter(c.tolist()).most_common(1)[0][1]/len(c)>.6
class Net(nn.Module):
    def __init__(s,n,h,drop,out=2): super().__init__(); s.i=nn.Linear(n,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,out); s.d=nn.Dropout(drop)
    def forward(s,x): return s.o(s.d(s.g(s.d(torch.tanh(s.i(x))))[0]))
def train(h=96,late=6,kind='both',steps=4000,T=400,batch=16,seed=0,drop=.2,threads=4,eq=.3,shift=2,lr=6e-3):
    torch.set_num_threads(threads); torch.manual_seed(seed); r=np.random.default_rng(seed); A=[]; L=labels()
    for p in sorted(SN.glob('[xj]*.npz')):
        z=np.load(p); b,w=L[Path(str(z['song_file'])).name]
        if not good(b,w): continue
        x=feat(z,kind); Y=np.zeros((len(x),2),np.float32); 
        for c,t in((0,b),(1,w)):
            k=np.round(t*20).astype(int)+late; k=k[(k>0)&(k<len(x)-1)]; Y[k,c]=1; Y[k-1,c]=np.maximum(Y[k-1,c],.4); Y[k+1,c]=np.maximum(Y[k+1,c],.4)
        A.append((x.astype(np.float16),Y))
    print(len(A),'songs',flush=True); n=np.concatenate([a[0][::20] for a in A]).astype(np.float32); mu,sd=n.mean(0),n.std(0)+1e-3; N=n.shape[1]; net=Net(N,h,drop); o=torch.optim.AdamW(net.parameters(),lr=2e-3,weight_decay=2e-2); s=torch.optim.lr_scheduler.OneCycleLR(o,lr,steps); t0=time.time(); e=0
    ax=np.linspace(-1,1,32,dtype=np.float32); pos=torch.tensor([2.,4.])
    for q in range(steps):
        X=[];Y=[]
        for i in r.integers(len(A),size=batch):
            x,y=A[i]; a=r.integers(0,len(x)-T); u=x[a:a+T].astype(np.float32).copy(); u[:,:32]+=r.normal(0,eq)*ax+r.normal(0,eq)*np.cos(np.pi*ax*r.uniform(.5,2)+r.uniform(0,6))
            if kind=='both' and shift: u[:,64:]=np.roll(u[:,64:],r.integers(-shift*2,shift*2+1),1)
            X.append((u-mu)/sd); Y.append(y[a:a+T])
        X,Y=torch.from_numpy(np.stack(X)),torch.from_numpy(np.stack(Y)); l=(nn.functional.binary_cross_entropy_with_logits(net(X),Y,reduction='none')*(1+(pos-1)*Y))[:,60:].mean(); o.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); o.step(); s.step(); e=.99*e+.01*float(l)
        if q%500==499: print(q+1,round(e,4),round(time.time()-t0),'s',flush=True)
    net.eval(); return net,mu,sd
def run(m,x):
    with torch.no_grad(): return m[0](torch.from_numpy((x-m[1])/m[2])[None])[0].numpy()
if __name__=='__main__':
    c=eval(sys.argv[2]); m=train(**c); np.savez(HERE/f'dn/pred_{sys.argv[1]}.npz',**{t:run(m,feat(np.load(SN/f'{t}.npz'),c.get('kind','both'))) for t in OPEN}); torch.save({'c':c,'mu':m[1],'sd':m[2],'s':m[0].state_dict()},HERE/f'dn/net_{sys.argv[1]}.pt'); print('done',flush=True)
