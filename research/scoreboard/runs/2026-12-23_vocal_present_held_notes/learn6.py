"""train4 (learn4.py) with the extra sounds of held_sounds.py mixed in. Powers add: ln B' = ln(e^2x + (g s)^2)/2, x = ln B - level, s the sound, g its level against the mix; then the 3 s level is taken again.
Every song is graded by a network that never heard it (5 folds), nor a vowel of it. Where Is My Mind (04) is never learned from. Usage: learn6.py net kind steps "dict" ; net = gru or conv"""
import sys; from pathlib import Path
V=Path.cwd()/'research/scoreboard/output/voice'; sys.path.insert(0,str(V))
import learn4,learn5,hashlib; from learn4 import *
GRU=learn4.Net
def feat04(kind):
    p=V/'feat04.npz'
    if not p.exists():
        import soundfile as sf; from music.AudioIngestion import AudioIngestion
        y,_=sf.read(REPO/'assets/musics/mp3_files/Where Is My Mind_.mp3',dtype='float32',always_2d=True); y=y.mean(1); n=len(y)//735; y=np.r_[np.zeros(2048),y,np.zeros(4096)]; f=AudioIngestion({}); B=[];C=[]
        for k in range(n): f.process_raw_audio(y[k*735:k*735+4096]); B.append(f.multiband_fft_values.copy()); C.append(f.note_bands.copy())
        np.savez(p,band=np.array(B),note=np.array(C))
    B=np.load(p)[kind]; L=third(np.log(B+1)); q=np.exp(-1/60); lev=np.log(third(B).mean(1)+1) if kind=='band' else np.log(np.exp(L).mean(1)); return (L-lfilter([1-q],[1,-q],lev,zi=[q*lev[0]])[0][:,None]).astype(np.float32)
def mixin(rng,x,y,w,H,voice,lo,hi):
    """x: T x bands; returns the mix, and the answer where the added voice can be heard"""
    i=rng.integers(len(H)); s=H[i]; T=len(x); a=int(rng.integers(-40,T-60)); S=np.zeros_like(x); u=slice(max(a,0),min(a+120,T)); S[u]=s[u.start-a:u.stop-a]; g=10**(rng.uniform(lo,hi)/20)*np.exp(x).mean()
    z=.5*np.log(np.exp(2*x)+(g*S)**2); d=np.log(np.exp(z).mean(1))-np.log(np.exp(x).mean(1)); q=np.exp(-1/60); z=z-lfilter([1-q],[1,-q],d)[:,None]
    if voice:
        r=g*S.mean(1)/np.exp(x).mean(1); y=y|(r>.25); w=np.where(r>.25,1.,np.where((r>.08)&~y,0.,w))
    return z.astype(np.float32),y,w.astype(np.float32)
def train6(S,hold,kind,h,late,back,eq,steps,pv=.15,pi=.15,lo=-10,hi=4,T=200,seed=0,drop=.2,l2=1e-2):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(1); names=[k for k in S if k not in hold]; D_=np.load(V/'held.npz'); K,G=D_['kind'],D_['song']; HV=D_[kind][(K!='inst')&~np.isin(G,hold)]; HI=D_[kind][K=='inst']
    A=np.concatenate([S[k][0][0][::4] for k in names]); mu,sd=A.mean(0),A.std(0)+1e-6; D=A.shape[1]; net=learn4.Net(D,h,drop); opt=torch.optim.AdamW(net.parameters(),lr=4e-3,weight_decay=l2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,8e-3,steps)
    on=np.mean([S[k][0][1][S[k][0][2]].mean() for k in names]); z=np.linspace(-1,1,D)
    for _ in range(steps):
        X=[];Y=[];W=[]
        for k in rng.choice(names,16):
            b=len(S[k])>1 and rng.random()<back; f,y,w=S[k][1 if b else 0]; a=rng.integers(0,max(1,len(f)-T-late)); x=f[a:a+T].copy(); y=y[a:a+T].copy(); w=w[a:a+T].astype(np.float32)
            if len(x)<T or len(y)<T: continue
            u=rng.random()
            if u<pv: x,y,w=mixin(rng,x,y,w,HV,True,lo,hi)
            elif u<pv+pi: x,y,w=mixin(rng,x,y,w,HI,False,lo,hi)
            x+=(rng.normal(0,eq)*z+rng.normal(0,eq)*np.cos(np.pi*z*rng.uniform(.5,2)+rng.uniform(0,6))).astype(np.float32); x=(x-mu)/sd
            yy=np.r_[np.zeros(late,bool),y[:T-late]]; ww=np.r_[np.zeros(late),w[:T-late]].astype(np.float32); ww[:20]=0; X.append(x);Y.append(yy);W.append(ww*np.where(yy,.5/on,.5/(1-on)))
        x=torch.from_numpy(np.stack(X).astype(np.float32)); y=torch.from_numpy(np.stack(Y).astype(np.float32)); w=torch.from_numpy(np.stack(W).astype(np.float32))
        opt.zero_grad(); (nn.functional.binary_cross_entropy_with_logits(net(x),y,reduction='none')*w).mean().backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
    net.eval(); return net,mu,sd
def name(net,kind,c,i): return V/('f6_%s_%d.npz'%(hashlib.md5((net+kind+str(c)).encode()).hexdigest()[:8],i))
def fold6(a):
    net,kind,c,i=a; q=name(*a)
    if q.exists(): return
    learn4.Net=learn5.ConvNet if net=='conv' else GRU; S=fine(kind); N=sorted(S); hold=ids[i::5]+[n for n in N if n not in ids][i::5]; m=train6(S,hold,kind,**c); P={t:run(m,S[t][0][0]) for t in hold}; P['04']=run(m,feat04(kind)); np.savez(q,**P); print(net,kind,i,'done',flush=True)
def get6(net,kind,c):
    P={}; W=[]
    for i in range(5): d=dict(np.load(name(net,kind,c,i))); W.append(d.pop('04')); P.update(d)
    P['04']=np.mean(W,0); return P
if __name__=='__main__':
    feat04('band'); J=[(n,k,c,i) for n,k,c in map(eval,sys.argv[2:]) for i in range(5)]
    with ProcessPoolExecutor(int(sys.argv[1])) as p: list(p.map(fold6,J))
