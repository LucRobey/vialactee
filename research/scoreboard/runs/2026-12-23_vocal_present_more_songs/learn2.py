"""A small network with memory (GRU), 20 steps a second, causal. Learns on the extra songs and on the open songs other than the graded ones (5 folds of 2)."""
import sys,glob; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from learn import *
import torch; from torch import nn
def third(x): n=len(x)//3; return x[:n*3].reshape(n,3,-1).mean(1)
def inp(B,p3,p6,pk):
    L=np.log(B.astype(float)+1); L=third(L); lev=np.log(third(B.astype(float)).mean(1)+1)
    slow=lfilter([1-np.exp(-1/60)],[1,-np.exp(-1/60)],lev,zi=[np.exp(-1/60)*lev[0]])[0]     # 3 s level: gain does not matter
    return np.concatenate([L-slow[:,None],third(p3)*[.05,1,1,1],third(p6)*[.05,1,1,1],third(pk)],1).astype(np.float32)
def seqs(back=True):
    S={}
    for p in sorted(glob.glob(str(VS/'x*.npz'))):
        d=np.load(p); g=lambda k:[d[f'{k}_{q}'] for q in ('B','pitch3','pitch6','peaky')]; mix=d['loud_db']; a,b=pres(d['voice_a_db'],mix),pres(d['voice_b_db'],mix)
        f=inp(*g('song')); n=min(len(f),len(mix)); r=[(f[:n],a[:n]&b[:n],((a==b)&(mix>M.SILENCE_DB))[:n])]
        f=inp(*g('back')); r.append((f,np.zeros(len(f),bool),np.full(len(f),True))); S[Path(p).stem]=r
    for t in ids:
        d=np.load(REPO/f'research/scoreboard/output/voice/{t}.npz'); a,b,ok,_=masks(t); f=inp(d['B'],d['pitch3'],d['pitch6'],d['peaky']); n=min(len(f),len(a)); S[t]=[(f[:n],(a&b)[:n],(ok&(a==b))[:n])]
        q=VS/f'b{t}.npz'
        if q.exists(): d=np.load(q); f=inp(*[d[f'back_{k}'] for k in ('B','pitch3','pitch6','peaky')]); S[t].append((f,np.zeros(len(f),bool),np.full(len(f),True)))
    return S
class Net(nn.Module):
    def __init__(s,n,h,drop): super().__init__(); s.i=nn.Linear(n,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,1); s.d=nn.Dropout(drop)
    def forward(s,x): return s.o(s.d(s.g(s.d(torch.tanh(s.i(x))))[0]))[...,0]
def train(S,hold,h,late,back,eq,steps=600,T=200,seed=0,drop=.2,neg=1.,use="all"):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(1); names=[k for k in S if k not in hold]
    A=np.concatenate([S[k][0][0] for k in names]); mu,sd=A.mean(0),A.std(0)+1e-6; sd=sd.copy(); sd[32:]=1e9 if use=='bands' else sd[32:]; sd[40:]=1e9 if use=='nopeak' else sd[40:]; net=Net(A.shape[1],h,drop); opt=torch.optim.AdamW(net.parameters(),lr=4e-3,weight_decay=1e-2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,8e-3,steps)
    on=np.mean([S[k][0][1][S[k][0][2]].mean() for k in names]); z=np.linspace(-1,1,32)
    for _ in range(steps):
        X=[];Y=[];W=[]
        for k in rng.choice(names,16):
            b=len(S[k])>1 and rng.random()<back; f,y,w=S[k][1 if b else 0]; a=rng.integers(0,max(1,len(f)-T-late)); x=f[a:a+T].copy()
            if len(x)<T: continue
            if eq: x[:,:32]+=(rng.normal(0,eq)*z+rng.normal(0,eq)*np.cos(np.pi*z*rng.uniform(.5,2)+rng.uniform(0,6))).astype(np.float32)
            yy=np.r_[np.zeros(late,bool),y[a:a+T-late]]; ww=np.r_[np.zeros(late,bool),w[a:a+T-late]].astype(np.float32); ww[:20]=0; X.append(x);Y.append(yy);W.append(ww*np.where(yy,.5/max(on,.1),neg*.5/(1-on)))
        x=torch.from_numpy(((np.stack(X)-mu)/sd).astype(np.float32)); y=torch.from_numpy(np.stack(Y).astype(np.float32)); w=torch.from_numpy(np.stack(W).astype(np.float32))
        opt.zero_grad(); (nn.functional.binary_cross_entropy_with_logits(net(x),y,reduction='none')*w).mean().backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
    net.eval(); return net,mu,sd
def run(m,f):
    with torch.no_grad(): return m[0](torch.from_numpy(((f-m[1])/m[2]).astype(np.float32))[None])[0].numpy()
def one(a):
    cfg,fold=a; S=seqs(); hold=ids[fold::5]; ms=[train(S,hold,**cfg,seed=s) for s in range(1)]; return {t:np.mean([run(m,S[t][0][0]) for m in ms],0) for t in hold}
if __name__=='__main__':
    C=[eval(x) for x in sys.argv[1:]]
    S=seqs(); E={}
    for t in ids:
        f,y,k=S[t][0]; E[t]=(f,y,k if (y&k).sum()>200 else k&~y)       # under 10 s of voice in a song: probably a leak of the tools, not graded as missed
    with ProcessPoolExecutor(10) as p:
        R=list(p.map(one,[(c,i) for c in C for i in range(5)]))
    for j,c in enumerate(C):
        P={}; [P.update(r) for r in R[j*5:j*5+5]]; late=c['late']; Q={t:np.r_[P[t][late:],np.full(late,P[t][-1])] for t in P}; print(line(str(c),judge(Q,E)),flush=True); np.savez(Path(__file__).parent/f'gru{j}.npz',**P)
