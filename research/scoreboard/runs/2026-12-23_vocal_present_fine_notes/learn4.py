"""learn3.py with finer notes. Input: 'band' (the 32 bands), 'mel96', 'note'; same songs, same 5 folds, no backing track of the folder songs in any of them (their voices were not kept)."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import learn3; from learn3 import *
FN=REPO/'research/analyzer_trials/output/fine'
def fine(kind):
    S=allseqs(); S={k:(v if k in ids else v[:1]) for k,v in S.items()}
    if kind=='band': return S
    q=np.exp(-1/60); T={}
    for k,v in S.items():
        o=[]
        for i,(f,y,w) in enumerate(v):
            L=np.load(FN/(('b' if i else '')+k+'.npz'))[kind]; lev=np.log(np.exp(L.astype(float)).mean(1)); g=(L-lfilter([1-q],[1,-q],lev,zi=[q*lev[0]])[0][:,None]).astype(np.float32); n=min(len(g),len(y)); assert abs(len(g)-len(y))<8,(k,len(g),len(y)); o.append((g[:n],y[:n],w[:n]))
        T[k]=o
    return T
def train4(S,hold,h,late,back,eq,steps,T=200,seed=0,drop=.2,mask=0,shift=0,l2=1e-2):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(1); names=[k for k in S if k not in hold]
    A=np.concatenate([S[k][0][0][::4] for k in names]); mu,sd=A.mean(0),A.std(0)+1e-6; D=A.shape[1]; net=Net(D,h,drop); opt=torch.optim.AdamW(net.parameters(),lr=4e-3,weight_decay=l2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,8e-3,steps)
    on=np.mean([S[k][0][1][S[k][0][2]].mean() for k in names]); z=np.linspace(-1,1,D)
    for _ in range(steps):
        X=[];Y=[];W=[]
        for k in rng.choice(names,16):
            b=len(S[k])>1 and rng.random()<back; f,y,w=S[k][1 if b else 0]; a=rng.integers(0,max(1,len(f)-T-late)); x=f[a:a+T].copy()
            if len(x)<T: continue
            if shift: x=np.roll(x,rng.integers(-shift,shift+1),1)
            x+=(rng.normal(0,eq)*z+rng.normal(0,eq)*np.cos(np.pi*z*rng.uniform(.5,2)+rng.uniform(0,6))).astype(np.float32); x=(x-mu)/sd
            for _m in range(mask): c=rng.integers(1,D//6); s=rng.integers(0,D-c); x[:,s:s+c]=0
            yy=np.r_[np.zeros(late,bool),y[a:a+T-late]]; ww=np.r_[np.zeros(late,bool),w[a:a+T-late]].astype(np.float32); ww[:20]=0; X.append(x);Y.append(yy);W.append(ww*np.where(yy,.5/on,.5/(1-on)))
        x=torch.from_numpy(np.stack(X).astype(np.float32)); y=torch.from_numpy(np.stack(Y).astype(np.float32)); w=torch.from_numpy(np.stack(W).astype(np.float32))
        opt.zero_grad(); (nn.functional.binary_cross_entropy_with_logits(net(x),y,reduction='none')*w).mean().backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
    net.eval(); return net,mu,sd
def fold4(a):
    kind,c,i=a; q=Path(__file__).parent/('f4_%s_%d.npz'%(__import__('hashlib').md5((kind+str(c)).encode()).hexdigest()[:8],i))
    if q.exists(): return dict(np.load(q))
    S=fine(kind); N=sorted(S); hold=ids[i::5]+[n for n in N if n not in ids][i::5]; m=train4(S,hold,**c); P={t:run(m,S[t][0][0]) for t in hold}; np.savez(q,**P); return P
if __name__=='__main__':
    C=[eval(x) for x in sys.argv[1:]]; J=[(k,c,i) for k,c in C for i in range(5)]
    with ProcessPoolExecutor(int(__import__('os').environ.get('W','12'))) as p: R=list(p.map(fold4,J))
    for j,(k,c) in enumerate(C):
        P={}; [P.update(r) for r in R[j*5:j*5+5]]; report(k+' '+str(c),P,{t:[(None,v[0][1][:len(P[t])],v[0][2][:len(P[t])])] for t,v in fine(k).items()})
