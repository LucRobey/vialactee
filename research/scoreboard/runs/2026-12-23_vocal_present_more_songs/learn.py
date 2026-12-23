"""Learn "is someone singing?" on the extra songs only; the ten open songs are the exam. Cost of a song = (2 x wrongly on + missed)/3."""
import sys,glob; from pathlib import Path
REPO=Path.cwd(); sys.path[:0]=[str(REPO),str(REPO/'research/analyzer_trials')]
import numpy as np, torch
from concurrent.futures import ProcessPoolExecutor
from scipy.signal import lfilter
from scipy.fft import dct
from research.truth import measures as M
from voice_truth import masks
ids=[f'{i:02d}' for i in range(1,21,2)]; VS=REPO/'research/analyzer_trials/output/voice_songs'
def ema(x,tau): a=np.exp(-1/60/tau); return lfilter([1-a],[1,-a],x,axis=0)
def sd(x,tau): return np.sqrt(np.maximum(ema(x**2,tau)-ema(x,tau)**2,0))
def feats(B,p3,p6,pk,which='svp'):
    m=dct(np.log(B.astype(float)+1),axis=1,norm='ortho')[:,1:13]; dm=np.abs(np.diff(m,axis=0,prepend=m[:1])); o=[]
    if 's' in which: o+=[ema(m,.3),ema(m,1.5)]
    if 'v' in which: o+=[sd(m,.5),sd(m,2.),ema(dm,.7)]
    if 'p' in which: o+=[ema(p.astype(float),u) for p in (p3,p6) for u in (.4,1.5)]+[ema(pk.astype(float),u)[:,None] for u in (.4,1.5)]
    return np.concatenate(o,1).astype(np.float32)
def pres(v,mix):
    m=np.zeros(len(mix),bool)
    for a,b in M.regions(M.stem_presence(v,mix,M.STEM_REL_DB['vocals']),min_s=M.STEM_MIN_S,bridge_s=M.STEM_BRIDGE_S): m[int(round(a*20)):int(round(b*20))]=True
    return m
def at(f,n,late): return f[np.minimum(np.arange(n)*3+late,len(f)-1)]
def load(a):
    p,which,late=a; d=np.load(p); o=[]; g=lambda k:[d[f'{k}_{q}'] for q in ('B','pitch3','pitch6','peaky')]
    if 'loud_db' in d.files:
        mix=d['loud_db']; y,z=pres(d['voice_a_db'],mix),pres(d['voice_b_db'],mix); k=(mix>M.SILENCE_DB)&(y==z); o.append((at(feats(*g('song'),which),len(mix),late)[k],y[k]))
    B=d['back_B']; n=len(B)//3; loud=(B[::3][:n].astype(float)**2).sum(1)>1e4; o.append((at(feats(*g('back'),which),n,late)[loud],np.zeros(loud.sum(),bool)))
    return Path(p).stem,o
def exam(which,late):
    E={}
    for t in ids:
        d=np.load(REPO/f'research/scoreboard/output/voice/{t}.npz'); a,b,ok,_=masks(t); E[t]=(at(feats(d['B'],d['pitch3'],d['pitch6'],d['peaky'],which),len(a),late),a&b,ok&(a==b))
    return E
def fit(L,hidden,back,seed=0,epochs=12,l2=1e-3):
    torch.manual_seed(seed); torch.set_num_threads(2); X=[];y=[];w=[]
    for n,o in L:
        for j,(f,t) in enumerate(o):
            b=(j==len(o)-1)
            if b and not back: continue
            f,t=f[::2],t[::2]; X.append(f); y.append(t); w.append(np.full(len(t),(back if b else 1.)*2000/max(len(t),1)))
    X=np.concatenate(X); y=np.concatenate(y).astype(np.float32); w=np.concatenate(w).astype(np.float32); w[y>0]*=w[y<1].sum()/w[y>0].sum(); mu,s=X.mean(0),X.std(0)+1e-6
    X=torch.from_numpy((X-mu)/s); y=torch.from_numpy(y); w=torch.from_numpy(w/w.mean()); n=X.shape[1]
    net=torch.nn.Linear(n,1) if not hidden else torch.nn.Sequential(torch.nn.Linear(n,hidden),torch.nn.Tanh(),torch.nn.Linear(hidden,1))
    opt=torch.optim.AdamW(net.parameters(),lr=3e-3,weight_decay=l2*30)
    for e in range(epochs):
        for i in torch.randperm(len(X)).split(1024):
            opt.zero_grad(); (torch.nn.functional.binary_cross_entropy_with_logits(net(X[i])[:,0],y[i],reduction='none')*w[i]).mean().backward(); opt.step()
        for q in opt.param_groups: q['lr']*=.8
    return lambda f:net(torch.from_numpy((f-mu)/s))[:,0].detach().numpy()
def judge(P,E,late=0):
    best=None
    for w in (1,10,20,40):
        S={t:np.convolve(P[t],np.ones(w)/w)[:len(P[t])] for t in E}
        for th in np.arange(-1.5,3.6,.25):
            r=np.array([[100*(~(S[t]>th))[y&k].mean() if (y&k).sum()>100 else np.nan,100*(S[t]>th)[~y&k].mean() if (~y&k).sum()>100 else np.nan] for t,(f,y,k) in E.items()])
            c=(np.nanmean(r[:,0])+2*np.nanmean(r[:,1]))/3
            if best is None or c<best[0]: best=(c,w,th,r)
    return best
def line(n,b): return f'{n:44s} cost {b[0]:4.1f} | mean of {b[1]:2d}, over {b[2]:+.2f} | missed {np.nanmean(b[3][:,0]):3.0f} wrongly on {np.nanmean(b[3][:,1]):3.0f} | '+' '.join('/'.join('-' if np.isnan(x) else f'{x:.0f}' for x in q) for q in b[3])
def job(a):
    which,late,hidden,back=a; L=[load((p,which,late)) for p in sorted(glob.glob(str(VS/'x*.npz')))]; E=exam(which,late); f=fit(L,hidden,back); return line(str(a),judge({t:f(E[t][0]) for t in E},E))
if __name__=='__main__':
    A=[('svp',20,h,b) for h in (0,16,32) for b in (0,.5)]+[(w,20,16,.5) for w in ('sv','vp','p')]+[('svp',l,16,.5) for l in (0,60)]
    print('signs, late ticks, hidden, backing weight || per song missed/wrongly on',ids)
    with ProcessPoolExecutor(3) as p:
        for r in p.map(job,A): print(r,flush=True)
