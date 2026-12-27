"""A small network with memory for "is a bass line playing?", in real time. 20 steps a second (mean of 3 ticks); inputs:
  band   the 32 bands, ln(1 + B) minus the 3 s level        bass   those and the 11 frequencies of bass_powers (54 to 162 Hz), ln power minus the same kind of level
  low    the 32 bands and the 40 lowest frequencies (to 430 Hz)
v = tanh(A x + a), h = GRU(v, h), score = c.h + d, read LATE steps after the moment it speaks of. Yes when Demucs' bass plays (the truth's rule), learned and graded only
where Open-Unmix says the same. Songs without their bass (mix minus Demucs' bass) are learned from as "no". Every song is graded by a network that never heard it (5 folds).
Usage: learn.py "('bass',dict(h=32,late=4,back=.25,steps=1500))" ..."""
import sys,hashlib,os; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np, torch; from torch import nn; from scipy.signal import lfilter
from research.truth import measures as M
SONGS=REPO/'research/analyzer_trials/output/bass_songs'; OPEN=[f'{i:02d}' for i in range(1,21,2)]; OUT=REPO/'research/scoreboard/output/bass_net'; Q=np.exp(-1/60)
third=lambda x:x[:len(x)//3*3].reshape(-1,3,*x.shape[1:]).mean(1)
def slow(l): return lfilter([1-Q],[1,-Q],l,zi=[Q*l[0]])[0][:,None]
def level(d,pre=''):
    """bass_level as music/BassLevelSignal.py makes it, 60 a second."""
    P=np.exp(d[pre+'low'].astype(float)[:,5:16]); h=P.copy()
    for k in (1,2,3): h[k:]=np.minimum(h[k:],P[:-k])
    a=np.exp(-1/3); return np.clip((lfilter([1-a],[1,-a],np.maximum(-55,10*np.log10(h.sum(1)+1e-12)))+55)/45,0,1)
def feat(d,kind,pre=''):
    if kind[:3]=='few':                                              # a few measures only, on their own scale: levels are not taken off
        x=level(d,pre); B=third(np.log(d[pre+'band'].astype(float)+1)); L=third(d[pre+'low'].astype(float))[:,5:16]; o=[third(x)[:,None]*4]
        m=lambda q:lfilter([1-(k:=np.exp(-.05/q))],[1,-k],third(x))[:,None]*4
        o+=[m(.5),m(3.),B[:,::4] if kind=='few' else B,L.max(1,keepdims=True)-L.mean(1,keepdims=True)]+([L] if kind=='fewb' else []); return np.concatenate(o,1).astype(np.float32)
    B=d[pre+'band'].astype(float); X=third(np.log(B+1)); lev=slow(np.log(third(B).mean(1)+1)); o=[X-lev]
    if kind!='band':
        L=d[pre+'low'].astype(float); L=L[:,5:16] if kind=='bass' else L[:,1:41]; P=third(L); o+=[P-2*lev]
    return np.concatenate(o,1).astype(np.float32)
def labels(t,d,bridge):
    c=d if t[0]=='x' else np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); L=c['loud_db']; n=len(L)
    a,b=(M.regions_to_mask(M.regions(M.stem_presence(c[k],L,M.STEM_REL_DB['bass']),min_s=M.STEM_MIN_S,bridge_s=bridge),n) for k in('stem_bass_db','stem_bass_db_2')); return a,(a==b)&(L>M.SILENCE_DB),L>M.SILENCE_DB
def seqs(kind,bridge=.6,only=None):
    S={}
    for p in sorted(SONGS.glob('*.npz')):
        if only and p.stem not in only: continue
        d=np.load(p); y,w,au=labels(p.stem,d,bridge); f=feat(d,kind); g=feat(d,kind,'back_'); n=min(len(f),len(y)); m=min(len(g),n); S[p.stem]=[(f[:n],y[:n],w[:n]),(g[:m],np.zeros(m,bool),au[:m])]
    return S
class Net(nn.Module):
    def __init__(s,n,h,drop): super().__init__(); s.i=nn.Linear(n,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,1); s.d=nn.Dropout(drop)
    def forward(s,x): return s.o(s.d(s.g(s.d(torch.tanh(s.i(x))))[0]))[...,0]
def train(S,hold,h=32,late=4,back=.25,steps=1500,drop=.2,eq=.3,T=200,l2=1e-2,seed=0):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(1); N=[k for k in S if k not in hold]; A=np.concatenate([S[k][0][0][::4] for k in N]); mu,sd=A.mean(0),A.std(0)+1e-6; D=A.shape[1]
    net=Net(D,h,drop); opt=torch.optim.AdamW(net.parameters(),lr=4e-3,weight_decay=l2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,8e-3,steps); on=np.mean([S[k][0][1][S[k][0][2]].mean() for k in N])*(1-back); z=np.linspace(-1,1,D)
    for _ in range(steps):
        X=[];Y=[];W=[]
        for k in rng.choice(N,16):
            f,y,w=S[k][int(rng.random()<back)]; a=rng.integers(0,max(1,len(f)-T-late)); x=f[a:a+T].copy()
            if len(x)<T: continue
            x+=(rng.normal(0,eq)*z+rng.normal(0,eq)*np.cos(np.pi*z*rng.uniform(.5,2)+rng.uniform(0,6))).astype(np.float32); x=(x-mu)/sd
            yy=np.r_[np.zeros(late,bool),y[a:a+T-late]]; ww=np.r_[np.zeros(late,bool),w[a:a+T-late]].astype(np.float32); ww[:20]=0; X.append(x);Y.append(yy);W.append(ww*np.where(yy,.5/on,.5/(1-on)))
        x,y,w=(torch.from_numpy(np.stack(v).astype(np.float32)) for v in (X,Y,W)); opt.zero_grad(); (nn.functional.binary_cross_entropy_with_logits(net(x),y,reduction='none')*w).mean().backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
    net.eval(); return net,mu,sd
def run(m,f):
    with torch.no_grad(): return m[0](torch.from_numpy(((f-m[1])/m[2]).astype(np.float32))[None])[0].numpy()
def fold(a):
    kind,c,i,only=a; c=dict(c); br=c.pop('bridge',.6); q=OUT/('%s_%d.npz'%(hashlib.md5(str(a).encode()).hexdigest()[:10],i))
    if q.exists(): return dict(np.load(q))
    S=seqs(kind,br,only); N=sorted(S); hold=[n for n in N if n in OPEN][i::5]+[n for n in N if n not in OPEN][i::5]; m=train(S,hold,**c); P={t:run(m,S[t][0][0]) for t in hold}; OUT.mkdir(parents=True,exist_ok=True); np.savez(q,**P); return P
def grade(P,S,N,th):
    r=[]
    for t in N:
        _,y,w=S[t][0]; e=P[t][:len(y)]>th; a,b=y&w,~y&w; r.append((1-e[a].mean() if a.sum()>=100 else np.nan,e[b].mean() if b.sum()>=100 else np.nan))
    r=100*np.array(r); return 100-np.nanmean(np.nanmean(r,1)),*np.nanmean(r,0),r
def report(name,P,kind):
    for br in (.6,2.):
        S=seqs('band',br,list(P)); F=[n for n in P if n[0]=='x'] or OPEN; O=[n for n in OPEN if n in P]; th=max(np.arange(-3,3.1,.25),key=lambda x:grade(P,S,F,x)[0])
        print(name,f'| rests {br} s | over {th:.2f} | folder %.1f, missed %.0f wrongly on %.0f'%grade(P,S,F,th)[:3],'| open %.1f, missed %.0f wrongly on %.0f |'%grade(P,S,O,th)[:3],' '.join('%.0f/%.0f'%tuple(x) for x in grade(P,S,O,th)[3]),flush=True)
if __name__=='__main__':
    only=OPEN if os.environ.get('OPEN') else None; C=[eval(x) for x in sys.argv[1:]]; J=[(k,tuple(c.items()),i,only) for k,c in C for i in range(5)]
    with ProcessPoolExecutor(int(os.environ.get('W','6'))) as p: R=list(p.map(fold,J))
    for j,(k,c) in enumerate(C):
        P={}; [P.update(r) for r in R[j*5:j*5+5]]; report(k+' '+str(c),P,k)
