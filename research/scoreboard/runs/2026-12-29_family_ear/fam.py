"""One ear for the families: 20 steps a second. Inputs: 32 bands, 11 low frequencies (54 to 162 Hz), 120 fine bands, each in ln minus the 3 s level, and the level. Memory (GRU).
Outputs, LATE steps after the moment: is there a bass / a voice / other instruments / drums (truth's rule on Demucs, where Open-Unmix agrees), and how loud is the voice (0..1).
Learned on the 49 folder songs and the Jamendo songs; folder and open songs graded by networks that never heard them (5 folds). fam.py name "dict(...)" """
import sys,os; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np, torch; from torch import nn; from scipy.signal import lfilter
from research.truth import measures as M
R=Path.cwd()/'research'; A=R/'analyzer_trials/output'; HERE=Path(__file__).resolve().parent; OPEN=[f'{i:02d}' for i in range(1,21,2)]; Q=np.exp(-1/60); K=('bass','vocals','other','drums')
third=lambda x:x[:len(x)//3*3].reshape(-1,3,*x.shape[1:]).mean(1)
def feat(b,l,n):
    m=min(map(len,(b,l,n))); b,l,n=b[:m],l[:m],n[:m]; lv=np.log(np.expm1(b).mean(1)+1); s=lfilter([1-Q],[1,-Q],lv,zi=[Q*lv[0]])[0]; return np.c_[b-s[:,None],l-2*s[:,None],n-s[:,None],lv-s,lv].astype(np.float32)
def jlow(t,starts):
    q=HERE/f'fn/low_{t}.npy'
    if q.exists(): return np.load(q)
    sys.path[:0]=['research/analyzer_trials']; from common import load_audio; I=A/'jamendo/jamendo/audio'; s=str(np.load(A/f'jamendo/seen/{t}.npz')['song']); y,_=load_audio(str(next(q for q in (I/(s+'.mp3'),I/(s+'.ogg')) if q.exists())),sr=44100); y=np.r_[np.zeros(2048),y[:2].mean(0),np.zeros(4096)]; w=np.hanning(4096); c=2/(4096*(w**2).sum()); o=[]
    for a in starts:
        k=int(round(a*60)); i=(np.arange(k,k+2400)[:,None]*735+np.arange(4096)).clip(0,len(y)-1); o.append(np.log(c*np.abs(np.fft.rfft(y[i]*w,axis=1))[:,5:16]**2+1e-10))
    o=np.stack(o).astype(np.float32); np.save(q,o); return o
def labels(c):
    L=c['loud_db']; n=len(L); au=L>M.SILENCE_DB; Y=np.zeros((n,5),np.float32); W=np.zeros((n,5),np.float32)
    for j,k in enumerate(K):
        a,b=(M.regions_to_mask(M.regions(M.stem_presence(c[f'stem_{k}_db{s}'],L,M.STEM_REL_DB[k]),min_s=M.STEM_MIN_S,bridge_s=M.STEM_BRIDGE_S),n) for s in('','_2')); Y[:,j],W[:,j]=a,(a==b)&au
    a,b=c['stem_vocals_db'],c['stem_vocals_db_2']; g=np.median((b-a)[au]) if au.any() else 0; Y[:,4]=np.clip((a+55)/45,0,1); W[:,4]=au&((np.abs(b-a-g)<=6)|((a<-50)&(b<-47))); return Y,W
def load():
    S={}
    for p in sorted((A/'bass_songs').glob('*.npz')):
        t=p.stem; d=np.load(p); c=d if t[0]=='x' else np.load(R/f'truth/tracks/{t}.curves.npz'); f=feat(third(np.log(d['band'].astype(float)+1)),third(d['low'].astype(float)[:,5:16]),np.load(A/f'fine/{t}.npz')['note'].astype(float)); y,w=labels(c); n=min(len(f),len(y)); S[t]=(f[:n],y[:n],w[:n])
    for p in sorted((A/'family_songs').glob('j*.npz')):
        c=np.load(p); z=np.load(R/f'scoreboard/output/snare/songs/{p.stem}.npz'); low=jlow(p.stem,c['start_s'])
        for i,a in enumerate(c['start_s']):
            k=int(round(a*60)); f=feat(third(z['band'][k:k+2400].astype(float)),third(low[i].astype(float)),third(z['note'][k:k+2400].astype(float))); y,w=labels({q:c[q][i] for q in c.files if q.endswith('_db') or q.endswith('_2')}); n=min(len(f),len(y)); S[f'{p.stem}_{i}']=(f[:n],y[:n],w[:n])
    return S
class Net(nn.Module):
    def __init__(s,D,h,drop): super().__init__(); s.i=nn.Linear(D,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,5); s.d=nn.Dropout(drop)
    def forward(s,x): return s.o(s.d(s.g(s.d(torch.tanh(s.i(s.d(x)))))[0]))
def train(S,hold,h=64,late=4,steps=2500,drop=.2,eq=.3,T=200,l2=1e-2,seed=0,batch=24,lr=6e-3,jam=.5,wt=(1,1,.7,.5,4),wrong=1.):
    rng=np.random.default_rng(seed); torch.manual_seed(seed); torch.set_num_threads(1); X_=[k for k in S if k not in hold and k[0]!='j']; J=[k for k in S if k[0]=='j']; X=np.concatenate([S[k][0][::4] for k in X_+J]); mu,sd=X.mean(0),X.std(0)+1e-6; D=X.shape[1]
    on=np.array([np.mean([S[k][1][S[k][2][:,j]>0,j].mean() for k in X_+J if S[k][2][:,j].any()]) for j in range(4)]); net=Net(D,h,drop); opt=torch.optim.AdamW(net.parameters(),lr=lr/2,weight_decay=l2); sch=torch.optim.lr_scheduler.OneCycleLR(opt,lr,steps); hz=np.r_[np.linspace(-1,.6,32),np.full(11,-.9),np.linspace(-.5,.7,120)]; wt=torch.tensor(wt,dtype=torch.float32)
    for _ in range(steps):
        B=[]
        while len(B)<batch:
            q=J if J and rng.random()<jam else X_; f,y,w=S[q[rng.integers(len(q))]]
            if len(f)<T+late+1: continue
            a=rng.integers(0,len(f)-T-late); x=f[a:a+T].copy(); e=rng.normal(0,eq)*hz+rng.normal(0,eq)*np.cos(np.pi*hz*rng.uniform(.5,3)+rng.uniform(0,6)); e[32:43]*=2; x[:,:163]+=e.astype(np.float32); y=y[a:a+T]; w=w[a:a+T].copy(); w[:,:4]*=np.where(y[:,:4]>0,.5/on,wrong*.5/(1-on+.05)); w[:20]=0; B.append(((x-mu)/sd,np.r_[np.zeros((late,5)),y[:T-late]],np.r_[np.zeros((late,5)),w[:T-late]]))
        x,y,w=(torch.from_numpy(np.stack(v).astype(np.float32)) for v in zip(*B)); o=net(x); l=torch.cat([nn.functional.binary_cross_entropy_with_logits(o[...,:4],y[...,:4],reduction='none'),5*(o[...,4:]-y[...,4:])**2],-1)*w
        opt.zero_grad(); (l.sum((0,1))/(w.sum((0,1))+1)*wt).sum().backward(); nn.utils.clip_grad_norm_(net.parameters(),1.); opt.step(); sch.step()
    net.eval(); return net,mu,sd
def run(m,f):
    with torch.no_grad(): return m[0](torch.from_numpy(((f-m[1])/m[2]).astype(np.float32))[None])[0].numpy()
def fold(a):
    c,i=a; S=load(); N=sorted(k for k in S if k[0]!='j'); hold=[n for n in N if n in OPEN][i::5]+[n for n in N if n not in OPEN][i::5]; m=train(S,hold,**c); return {t:run(m,S[t][0]) for t in hold}
def grade(P,S,N,j,th,late):
    r=[]
    for t in N:
        _,y,w=S[t]; e=np.r_[P[t][late:,j],np.full(late,P[t][-1,j])]>th; a,b=(y[:,j]>0)&(w[:,j]>0),(y[:,j]<=0)&(w[:,j]>0); r.append((1-e[a].mean() if a.sum()>=100 else np.nan,e[b].mean() if b.sum()>=100 else np.nan))
    r=100*np.array(r); return 100-np.nanmean(np.nanmean(r,1)),*np.nanmean(r,0),r
def report(P,S,late):
    F=[t for t in P if t[0]=='x']
    for j,k in enumerate(K):
        th=max(np.arange(-3,3.1,.25),key=lambda x:grade(P,S,F,j,x,late)[0]); print(' ',k,'over %.2f | folder %.1f missed %.0f wrongly on %.0f'%(th,*grade(P,S,F,j,th,late)[:3]),'| open %.1f missed %.0f wrongly on %.0f |'%grade(P,S,OPEN,j,th,late)[:3],' '.join('%.0f/%.0f'%tuple(x) for x in grade(P,S,OPEN,j,th,late)[3]),flush=True)
    c=[]
    for t in F+OPEN:
        y,w=S[t][1][:,4],S[t][2][:,4]>0; e=np.r_[P[t][late:,4],np.full(late,P[t][-1,4])].clip(0,1); ok=w&(y>=0); c.append((np.corrcoef(e[ok],y[ok])[0,1] if ok.sum()>200 and y[ok].std()>.05 else np.nan,(e[ok&(y<.1)]>.3).mean() if (ok&(y<.1)).sum()>200 else np.nan))
    c=100*np.array(c); n=len(F); print('  voice level: follows, over 0.3 with no voice | folder',np.round(np.nanmean(c[:n],0),1),'| open',np.round(np.nanmean(c[n:],0),1),np.round(c[n:,0]),np.round(c[n:,1]),flush=True)
if __name__=='__main__':
    c=eval(sys.argv[2]); S=load()
    with ProcessPoolExecutor(5) as p: P={}; [P.update(r) for r in p.map(fold,[(c,i) for i in range(5)])]
    np.savez(HERE/f'fn/P_{sys.argv[1]}.npz',**P); print(sys.argv[1],c,'jamendo pieces',sum(k[0]=='j' for k in S)); report(P,S,c.get('late',4))
