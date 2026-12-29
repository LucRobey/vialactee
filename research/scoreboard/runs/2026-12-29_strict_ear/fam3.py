"""fam.py with small patterns over the fine bands before the memory, two pieces played over each other, and the hand-marked singing of the whole Jamendo songs. fam2.py name "dict(...)" """
from fam import *; import fam,time
def raw(f): return f                                            # features are made after mixing: S holds (band,low,note) in ln
def load2():
    S={}; Z=lambda y,w:(y.astype(np.float32),w.astype(np.float32))
    for p in sorted((A/'bass_songs').glob('*.npz')):
        t=p.stem; d=np.load(p); c=d if t[0]=='x' else np.load(R/f'truth/tracks/{t}.curves.npz'); y,w=labels(c); r=(third(np.log(d['band'].astype(float)+1)),third(d['low'].astype(float)[:,5:16]),np.load(A/f'fine/{t}.npz')['note']); n=min(len(y),*map(len,r)); S[t]=(np.concatenate([q[:n] for q in r],1).astype(np.float32),y[:n],w[:n])
    for p in sorted((A/'family_songs').glob('j*.npz')):
        c=np.load(p); z=np.load(R/f'scoreboard/output/snare/songs/{p.stem}.npz'); low=jlow(p.stem,c['start_s'])
        for i,a in enumerate(c['start_s']):
            k=int(round(a*60)); r=(third(z['band'][k:k+2400].astype(float)),third(low[i].astype(float)),third(z['note'][k:k+2400].astype(float))); y,w=labels({q:c[q][i] for q in c.files if q.endswith('_db') or q.endswith('_2')}); n=min(len(y),*map(len,r)); S[f'{p.stem}_{i}']=(np.concatenate([q[:n] for q in r],1).astype(np.float32),y[:n],w[:n])
    return S
def norm(X):                                                      # X: ln values (…,163) -> same as fam.feat
    b=X[:,:32]; lv=np.log(np.expm1(b.astype(float)).mean(1)+1); s=lfilter([1-Q],[1,-Q],lv,zi=[Q*lv[0]])[0]; return np.c_[b-s[:,None],X[:,32:43]-2*s[:,None],X[:,43:]-s[:,None],lv-s,lv].astype(np.float32)
class Net2(nn.Module):
    def __init__(s,h,drop,a=12,b=16):
        super().__init__(); s.c1=nn.Conv2d(1,a,(3,7),padding=(0,3)); s.c2=nn.Conv2d(a,b,(3,5),padding=(0,2)); s.n1=nn.BatchNorm2d(a); s.n2=nn.BatchNorm2d(b); s.i=nn.Linear(b*10+45,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,5); s.d=nn.Dropout(drop)
    def forward(s,x):
        F=nn.functional; y=x[:,None,:,43:163]; y=F.max_pool2d(torch.relu(s.n1(s.c1(F.pad(y,(0,0,2,0))))),(1,3)); y=F.max_pool2d(torch.relu(s.n2(s.c2(F.pad(y,(0,0,2,0))))),(1,4)).permute(0,2,1,3).flatten(2)
        return s.o(s.d(s.g(s.d(torch.tanh(s.i(s.d(torch.cat([y,x[...,:43],x[...,163:]],-1))))))[0]))
def train2(S,hold,h=64,late=4,steps=2500,drop=.25,eq=.3,T=200,l2=2e-2,seed=0,batch=16,lr=5e-3,jam=.5,mix=.35,wt=(1,1,.7,.5,4),over=1.):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(2); X_=[k for k in S if k not in hold and k[0]!='j']; J=[k for k in S if k[0]=='j']; X=np.concatenate([norm(S[k][0])[::4] for k in X_+J]); mu,sd=X.mean(0),X.std(0)+1e-6
    on=np.array([np.mean([S[k][1][S[k][2][:,j]>0,j].mean() for k in X_+J if S[k][2][:,j].any()]) for j in range(4)]); on=on+mix*(1-on)*on*.8; net=Net2(h,drop); opt=torch.optim.AdamW(net.parameters(),lr=lr/2,weight_decay=l2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,steps); hz=np.r_[np.linspace(-1,.6,32),np.full(11,-.9),np.linspace(-.5,.7,120)]; wt=torch.tensor(wt,dtype=torch.float32); P=60
    def piece():
        while 1:
            q=J if J and rng.random()<jam else X_; f,y,w=S[q[rng.integers(len(q))]]
            if len(f)>=T+P: a=rng.integers(0,len(f)-T-P+1); return f[a:a+T+P],y[a:a+T+P],w[a:a+T+P].copy()
    t0=time.time()
    for it in range(steps):
        B=[]
        for _ in range(batch):
            f,y,w=piece()
            if rng.random()<mix:
                g,y2,w2=piece(); d=rng.uniform(-.7,.7); f=np.c_[np.logaddexp(f[:,:32],g[:,:32]+d),np.logaddexp(f[:,32:43],g[:,32:43]+2*d),np.logaddexp(f[:,43:],g[:,43:]+d)]; o=np.maximum(y,y2); w=w*w2; o[:,4]=np.clip(np.maximum(y[:,4],y2[:,4]+np.where(y2[:,4]>0,d*8.7/45,0)),0,1); y=o
            else: f=f+rng.normal(0,.4)*np.r_[np.ones(32),np.full(11,2.),np.ones(120)]; f[:,:32]=np.maximum(f[:,:32],1e-3)
            x=norm(f)[P:]; y,w=y[P:],w[P:]; e=rng.normal(0,eq)*hz+rng.normal(0,eq)*np.cos(np.pi*hz*rng.uniform(.5,3)+rng.uniform(0,6)); e[32:43]*=2; x[:,:163]+=e.astype(np.float32); w[:,:4]*=np.where(y[:,:4]>0,.5/on,.5/(1-on+.05)); w[:20]=0; B.append(((x-mu)/sd,np.r_[np.zeros((late,5)),y[:T-late]],np.r_[np.zeros((late,5)),w[:T-late]]))
        x,y,w=(torch.from_numpy(np.stack(v).astype(np.float32)) for v in zip(*B)); o=net(x); l=torch.cat([nn.functional.binary_cross_entropy_with_logits(o[...,:4],y[...,:4],reduction='none'),5*(o[...,4:]-y[...,4:])**2*torch.where((y[...,4:]<.11)&(o[...,4:]>y[...,4:]),over,1.)],-1)*w
        opt.zero_grad(); v=((l.sum((0,1))/(w.sum((0,1))+1)*wt).sum()); v.backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
        if it%250==0: print(it,'%.3f'%float(v),round(time.time()-t0),'s',flush=True)
    net.eval(); return net,mu,sd
def fold2(a):
    n,c,i=a; S=load2(); N=sorted(k for k in S if k[0]!='j'); hold=[n for n in N if n in OPEN][i::5]+[n for n in N if n not in OPEN][i::5]; m=train2(S,hold,**c); torch.save((m[0].state_dict(),m[1],m[2],c),HERE/f'fn/{n}_{i}.pt'); return {t:run(m,norm(S[t][0])) for t in hold}
if __name__=='__main__':
    n,c=sys.argv[1],eval(sys.argv[2]); S=load2()
    with ProcessPoolExecutor(5) as p: P={}; [P.update(r) for r in p.map(fold2,[(n,c,i) for i in range(5)])]
    np.savez(HERE/f'fn/P_{n}.npz',**P); print(n,c,'jamendo pieces',sum(k[0]=='j' for k in S)); report(P,S,c.get('late',4))
