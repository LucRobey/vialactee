"""How loud is the voice, in real time, 20 times a second. x = fine bands (ln) - 3 s level, and the level now; memory; answer y = (voice dB + 55) / 45 in 0..1, LATE steps after the moment it speaks of.
kind 'gru': all bands straight into the memory. 'conv': first the small patterns of vocal_present (learn5.py of the fine_notes run), then the memory.
Learned from Demucs' voice level where Open-Unmix agrees within 6 dB or both hear nothing (49 folder songs, open songs), from backing tracks and the unsung parts of Jamendo as 0.
Each song graded by a network that never heard it (5 folds). Usage: learn.py "('gru',dict(h=48))" ..."""
import sys,hashlib,os; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[3]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np, torch; from torch import nn; from scipy.signal import lfilter
from research.scoreboard import grade as G
AT=REPO/'research/analyzer_trials/output'; OPEN=[f'{i:02d}' for i in range(1,21,2)]; OUT=REPO/'research/scoreboard/output/vocal_level_net'; Q=np.exp(-1/60); FLOOR,SPAN=-55.,45.
to01=lambda v:np.clip((v-FLOOR)/SPAN,0,1)
def feat(x):
    x=x.astype(float); lv=np.log(np.exp(x).mean(1)); s=lfilter([1-Q],[1,-Q],lv,zi=[Q*lv[0]])[0]; return np.c_[x-s[:,None],lv-s,lv].astype(np.float32)
def patterns(f):
    """kind 'shared': the pattern answers of the installed music/VocalPresentNotesNet.npz (it heard the open songs), and the two levels"""
    d={k:torch.from_numpy(v.astype(np.float32)) for k,v in np.load(REPO/'music/VocalPresentNotesNet.npz').items()}; F=nn.functional; x=((torch.from_numpy(f[:,:120])-d['mean'])/d['scale'])[None,None]
    with torch.no_grad(): y=F.max_pool2d(torch.relu(F.conv2d(F.pad(x,(3,3,2,0)),d['c1_w'],d['c1_b'])),(1,3)); y=F.max_pool2d(torch.relu(F.conv2d(F.pad(y,(2,2,2,0)),d['c2_w'],d['c2_b'])),(1,4))
    return np.c_[y[0].permute(1,0,2).flatten(1).numpy(),f[:,120:]].astype(np.float32)
def target(a,b,loud):
    au=loud>-50; gap=np.median((b-a)[au]) if au.any() else 0; none=(a<FLOOR+5)&(b<FLOOR+8); return to01(a),au&((np.abs(b-a-gap)<=6)|none)
def seqs(kind=''):
    S={}
    for p in sorted((AT/'fine').glob('*.npz')):
        t=p.stem; f=feat(np.load(p)['note'])
        if t[0]=='x': z=np.load(AT/f'voice_songs/{t}.npz'); y,w=target(z['voice_a_db'],z['voice_b_db'],z['loud_db'])
        elif t[0]=='j': s=np.load(AT/f'jamendo/seen/{t}.npz')['sung'].astype(float); y,w=np.zeros(len(s)),np.convolve(s!=0,np.ones(11),'same')<.5
        elif t[0]=='b': y,w=np.zeros(len(f)),f[:,-1]>np.log(2)
        else: z=np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); y,w=target(z['stem_vocals_db'],z['stem_vocals_db_2'],z['loud_db'])
        f=patterns(f) if kind=='shared' else f; n=min(len(f),len(y)); S[t]=(f[:n],y[:n].astype(np.float32),w[:n])
    return S
class Net(nn.Module):
    def __init__(s,kind,h,drop):
        super().__init__(); s.kind=kind; m=162 if kind=='shared' else 122
        if kind=='conv': a,b=12,16; s.c1=nn.Conv2d(1,a,(3,7),padding=(0,3)); s.c2=nn.Conv2d(a,b,(3,5),padding=(0,2)); s.n1=nn.BatchNorm2d(a); s.n2=nn.BatchNorm2d(b); m=b*10+2
        s.i=nn.Linear(m,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,1); s.d=nn.Dropout(drop)
    def forward(s,x):
        F=nn.functional; y=x
        if s.kind=='conv': y=x[:,None,:,:120]; y=F.max_pool2d(torch.relu(s.n1(s.c1(F.pad(y,(0,0,2,0))))),(1,3)); y=F.max_pool2d(torch.relu(s.n2(s.c2(F.pad(y,(0,0,2,0))))),(1,4)).permute(0,2,1,3).flatten(2); y=torch.cat([y,x[...,120:]],-1)
        return s.o(s.d(s.g(s.d(torch.tanh(s.i(s.d(y)))))[0]))[...,0]
def train(S,hold,kind='gru',h=48,late=3,steps=2000,drop=.2,eq=.3,T=200,l2=1e-2,none=.35,over=1.,seed=0,batch=16,lr=6e-3):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(int(os.environ.get('TH','1'))); N=[k for k in S if k not in hold]; V=[k for k in N if k[0] not in 'jb']; Z=[k for k in N if k[0] in 'jb']; A=np.concatenate([S[k][0][::4] for k in V]); mu,sd=A.mean(0),A.std(0)+1e-6
    net=Net(kind,h,drop); opt=torch.optim.AdamW(net.parameters(),lr=lr/2,weight_decay=l2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,steps); z=np.linspace(-1,1,120)
    for _ in range(steps):
        X=[];Y=[];W=[]
        while len(X)<batch:
            q=Z if rng.random()<none else V; f,y,w=S[q[rng.integers(len(q))]]
            if len(f)<T+late+1: continue
            a=rng.integers(0,len(f)-T-late); x=f[a:a+T].copy(); g=rng.normal(0,eq); x[:,:120]+=(rng.normal(0,eq)*z+rng.normal(0,eq)*np.cos(np.pi*z*rng.uniform(.5,3)+rng.uniform(0,6))).astype(np.float32) if kind!='shared' else 0; X.append((x-mu)/sd); ww=np.r_[np.zeros(late),w[a:a+T-late]]; ww[:20]=0; Y.append(np.r_[np.zeros(late),y[a:a+T-late]]); W.append(ww)
        x,y,w=(torch.from_numpy(np.stack(v).astype(np.float32)) for v in (X,Y,W)); e=net(x)-y; opt.zero_grad(); ((e**2)*w*(1+(over-1)*(e>0))).sum().div(w.sum()+1).mul(10).backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
    net.eval(); return net,mu,sd
def run(m,f):
    with torch.no_grad(): return m[0](torch.from_numpy(((f-m[1])/m[2]).astype(np.float32))[None])[0].numpy().clip(0,1)
def fold(a):
    kind,c,i=a; q=OUT/('%s_%d.npz'%(hashlib.md5(str(a[:2]).encode()).hexdigest()[:10],i))
    if q.exists(): return dict(np.load(q))
    S=seqs(kind); N=sorted(S); O=OPEN[i::5]; hold=O+['b'+t for t in O]+[n for n in N if n[0]in'xj'][i::5]; m=train(S,hold,kind,**dict(c)); P={t:run(m,S[t][0]) for t in hold if t[0]!='j'}; OUT.mkdir(parents=True,exist_ok=True); np.savez(q,**P); return P
def score(e,t):
    """as the scoreboard: correlation with the dB curve where the tools agree; delay; mean reading where no tool hears a voice, and where both do"""
    z=np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); a,b,l,g=(z[k] for k in('stem_vocals_db','stem_vocals_db_2','loud_db','vocals_agree')); n=min(len(e),len(a)); e=e[:n]; a,b,l,g=a[:n],b[:n],l[:n],g[:n]; au=l>-50; ok=au&(g>.5); r=G.follow_score(e,20.,a,20.,ok if ok.sum()>=.25*au.sum() else au); no=au&(a<-50)&(b<-47); yes=au&(a>-30)&(b>-30); return 100*r['corr'],r['lag_ms'],100*e[no].mean() if no.sum()>200 else np.nan,100*e[yes].mean() if yes.sum()>200 else np.nan
def report(name,P):
    r=np.array([score(P[t],t) for t in OPEN]); sung=[t not in('15','17') for t in OPEN]; print(name,'| eight sung songs %.1f |'%r[sung,0].mean(),'open %.1f late %.0f ms | no voice reads %.0f, voice %.0f |'%tuple(np.nanmean(r,0)),' '.join('%.0f'%x for x in r[:,0]),'| no voice',' '.join('%.0f'%x for x in r[:,2]),flush=True)
if __name__=='__main__':
    C=[eval(x) for x in sys.argv[1:]]; J=[(k,tuple(c.items()),i) for k,c in C for i in range(5)]
    with ProcessPoolExecutor(int(os.environ.get('W','10'))) as p: P_=list(p.map(fold,J))
    for j,(k,c) in enumerate(C):
        P={}; [P.update(r) for r in P_[j*5:j*5+5]]; report(k+' '+str(c),P)
