"""Chords in real time from 80 semitone bands. `one`: the same network for the 12 roots (bands from the root up), 32 values of memory each. `all`: one network on all bands, songs moved by -5..6 semitones while learning.
Songs learned from what BTC says; each graded by a network that never heard it (5 folds). Usage: learn.py "('one',dict(h=32,late=6,steps=2000))" ..."""
import sys,hashlib,os,json; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np, torch; from torch import nn; from scipy.signal import lfilter
AT=REPO/'research/analyzer_trials/output'; SONGS=AT/'chord_songs'; OPEN=[f'{i:02d}' for i in range(1,21,2)]; OUT=REPO/'research/scoreboard/output/chord_net'; Q=np.exp(-1/60)
NOTES=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']; NB=80; SPAN=69          # band 0 is an E
MINOR=('min','min7','min6','dim','dim7','hdim7','minmaj7')
def code(n):
    """0..11 major from E up, 12..23 minor, 24 none"""
    if n in('N','X',''): return 24
    r,_,q=n.partition(':'); return (NOTES.index(r)-4)%12+(12 if q in MINOR else 0)
def spread(items,n):
    o=np.full(n,24)
    for a,b,k in items: o[int(round(a*20)):int(round(b*20))]=code(k)
    return o
def seqs():
    S={}
    for p in sorted(SONGS.glob('*.npz')):
        d=np.load(p); X=d['semi'].astype(float); lev=np.log(np.expm1(X).mean(1)+1); f=(X-lfilter([1-Q],[1,-Q],lev,zi=[Q*lev[0]])[0][:,None]).astype(np.float32); c={k:code(str(k)) for k in np.unique(d['chord'])}; S[p.stem]=(f,np.array([c[k] for k in d['chord']]))
    return S
def second(t,n): return spread(json.loads((AT/'chords_by_notes'/f'{t}.json').read_text())['chords'],n)
class One(nn.Module):
    def __init__(s,h,drop): super().__init__(); s.i=nn.Linear(SPAN,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,3); s.d=nn.Dropout(drop)
    def forward(s,x):
        b,t,_=x.shape; y=torch.stack([x[...,r:r+SPAN] for r in range(12)],1).reshape(b*12,t,SPAN); y=s.o(s.d(s.g(s.d(torch.tanh(s.i(y))))[0])).reshape(b,12,t,3); return torch.cat([y[...,0].transpose(1,2),y[...,1].transpose(1,2),y[...,2].mean(1)[...,None]],-1)
class All(nn.Module):
    def __init__(s,h,drop): super().__init__(); s.i=nn.Linear(NB,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,25); s.d=nn.Dropout(drop)
    def forward(s,x): return s.o(s.d(s.g(s.d(torch.tanh(s.i(x))))[0]))
def move(x,y,k):
    if k==0: return x,y
    z=np.empty_like(x)
    if k>0: z[:,k:]=x[:,:-k]; z[:,:k]=x[:,:1]
    else: z[:,:k]=x[:,-k:]; z[:,k:]=x[:,-1:]
    return z,np.where(y==24,24,y//12*12+(y%12+k)%12)
def train(S,hold,kind='one',h=32,late=6,steps=2000,drop=.2,eq=.3,T=200,l2=1e-2,seed=0,batch=16,lr=8e-3):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(1); N=[k for k in S if k not in hold]; A=np.concatenate([S[k][0][::8] for k in N]); mu=A.mean(0); mu,sd=(mu,A.std(0)+1e-6) if kind=='all' else (np.full(NB,A.mean()),np.full(NB,A.std()))
    net=(One if kind=='one' else All)(h,drop); opt=torch.optim.AdamW(net.parameters(),lr=lr/2,weight_decay=l2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,steps); z=np.linspace(-1,1,NB)
    for _ in range(steps):
        X=[];Y=[]
        for k in rng.choice(N,batch):
            f,y=S[k]; a=rng.integers(0,max(1,len(f)-T-late)); x,yy=f[a:a+T],y[a:a+T]
            if len(x)<T: continue
            if kind=='all': x,yy=move(x,yy,int(rng.integers(-5,7)))
            x=x+(rng.normal(0,eq)*z+rng.normal(0,eq)*np.cos(np.pi*z*rng.uniform(.5,3)+rng.uniform(0,6))).astype(np.float32); X.append((x-mu)/sd); Y.append(np.r_[np.full(late+10,-100),yy[10:T-late]])
        x=torch.from_numpy(np.stack(X).astype(np.float32)); y=torch.from_numpy(np.stack(Y)).long(); opt.zero_grad(); nn.functional.cross_entropy(net(x).reshape(-1,25),y.reshape(-1),ignore_index=-100).backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
    net.eval(); return net,mu,sd
def run(m,f):
    with torch.no_grad(): return m[0](torch.from_numpy(((f-m[1])/m[2]).astype(np.float32))[None])[0].numpy()
def fold(a):
    kind,c,i=a; q=OUT/('%s_%d.npz'%(hashlib.md5(str(a[:2]).encode()).hexdigest()[:10],i))
    if q.exists(): return dict(np.load(q))
    S=seqs(); N=sorted(S); hold=OPEN[i::5]+[n for n in N if n not in OPEN][i::5]; m=train(S,hold,kind,**dict(c)); P={t:run(m,S[t][0]).astype(np.float16) for t in hold}; OUT.mkdir(parents=True,exist_ok=True); np.savez(q,**P); return P
def steady(p,lead):
    """The chord said changes only when another one leads by `lead`."""
    b=p.argmax(1); now=24; o=np.empty(len(p),int)
    for i in range(len(p)):
        if b[i]!=now and p[i,b[i]]>p[i,now]+lead: now=b[i]
        o[i]=now
    return o
def grade(E,S,N,two=True):
    r=[]
    for t in N:
        e,y=E[t],S[t][1]; n=min(len(e),len(y)); ok=second(t,n)==y[:n] if two else np.ones(n,bool); r.append(100*(e[:n]==y[:n])[ok].mean())
    return np.array(r)
def report(name,P,S):
    F=[t for t in S if t[0]=='x']; J=[t for t in S if t[0]=='j']
    for lead in (0,.5,1.,2.):
        E={t:steady(p.astype(float),lead) for t,p in P.items()}; o=grade(E,S,OPEN); ch=np.mean([(np.diff(E[t])!=0).mean()*1200 for t in OPEN]); print(name,f'lead {lead} | against BTC: folder {grade(E,S,F,False).mean():.1f} Jamendo {grade(E,S,J,False).mean():.1f} open {grade(E,S,OPEN,False).mean():.1f} | open, two tools {o.mean():.1f} |',' '.join('%.0f'%x for x in o),'| changes a minute %.0f'%ch,flush=True)
if __name__=='__main__':
    S=seqs(); r=[[100*np.bincount(S[t][1][(k:=second(t,len(S[t][1]))==S[t][1]) if two else slice(None)]).max()/(k.sum() if two else len(S[t][1])) for t in OPEN] for two in (True,False)]; print('always the commonest chord: two tools %.1f, BTC %.1f'%tuple(np.mean(r,1)),'| BTC changes a minute %.0f'%np.mean([(np.diff(S[t][1])!=0).mean()*1200 for t in OPEN]))
    C=[eval(x) for x in sys.argv[1:]]; J=[(k,tuple(c.items()),i) for k,c in C for i in range(5)]
    with ProcessPoolExecutor(int(os.environ.get('W','10'))) as p: R=list(p.map(fold,J))
    for j,(k,c) in enumerate(C):
        P={}; [P.update(r) for r in R[j*5:j*5+5]]; report(k+' '+str(c),P,S)
