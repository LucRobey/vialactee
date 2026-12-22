"""Second pass, open songs: how the bands are added up, the hold per fine frequency, and what a fitted mix could reach.  PY <this file>"""
from tune import *
from concurrent.futures import ProcessPoolExecutor
def spec(t):
    from research.scoreboard.scoreboard import TRACKS
    from tools.choreography_probe import load_audio_mono
    y=load_audio_mono(str(REPO/TRACKS['audio_dir']/next(x['file'] for x in TRACKS['tracks'] if x['id']==t)))
    n=len(y)//735; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); F=np.empty((n,300),np.float32); w=np.hanning(4096)
    for a in range(0,n,512):
        i=np.arange(a,min(n,a+512))[:,None]*735+np.arange(4096); F[a:a+len(i)]=np.abs(np.fft.rfft(yp[i]*w,axis=1))[:,:300]**2
    return F
def fine(t):
    F=spec(t); d=D[t]; o={}
    for a,b in ((20,165),(26,165),(26,100),(35,165),(35,280)):
        for w in (1,4,6,9,12,18,24): o[f'fine frequencies {a*10.77:.0f} to {b*10.77:.0f} Hz, smallest of the last {w} ticks each']=db(low(F[:,a:b],w).sum(1))
        for w in (4,6,9,12,18): 
            o[f'fine {a*10.77:.0f} to {b*10.77:.0f} Hz, smallest of {w}, magnitudes added']=20*np.log10(np.sqrt(low(F[:,a:b],w)).sum(1)+1)
    return o
if __name__=='__main__':
    print(' '*62,'mean  |  '+'   '.join(ids))
    for a,b in ((2,12),(2,16),(3,12)):
        for p in (.25,.5,1.): 
            for w in (9,12): sc(f'bands {a+1}..{b}, smallest of {w}, power {p} added',lambda d:np.log10((low(d['P'][:,a:b],w)**p).sum(1)+1)/p)
    for a,b in ((2,12),(2,16)):
        for w,tau in ((6,.05),(9,.05),(12,.05),(9,.1)): sc(f'bands {a+1}..{b}, smallest of {w}, power .5 added, smoothed {tau}',lambda d:ema(np.log10((low(d['P'][:,a:b],w)**.5).sum(1)+1),tau))
    with ProcessPoolExecutor(3) as p: R=dict(zip(ids,p.map(fine,ids)))
    for i,t in enumerate(ids): D[t]['fine']=R[t]
    for k in R['01']: sc(k,lambda d:d['fine'][k])
    # what a fitted mix of many features could reach: ridge regression, each song predicted from the nine others
    from numpy.linalg import solve
    X={};Y={};K={}
    for t in ids:
        d=D[t]; f=[db(d['P'][:,i]) for i in range(0,24,1)]+[db(low(d['P'][:,i:i+1],12)[:,0]) for i in range(0,24,1)]; f=np.stack(f,1)[::3]; y=d['stem_other_db']; n=min(len(f),len(y)); k=(d['other_agree'][:n]>.5)&(y[:n]>-70)
        X[t]=f[:n]; Y[t]=y[:n]; K[t]=k
    for lam in (10,1000,30000):
        r=[]
        for t in ids:
            A=np.concatenate([(X[u][K[u]]-X[u][K[u]].mean(0)) for u in ids if u!=t]); y=np.concatenate([Y[u][K[u]]-Y[u][K[u]].mean() for u in ids if u!=t])
            w=solve(A.T@A+lam*np.eye(A.shape[1]),A.T@y); z=X[t]@w; r.append(100*grade.follow_score(np.repeat(z,3),60.,D[t]['stem_other_db'],20.,D[t]['other_agree']>.5)['corr'])
        print(f'{"fitted mix of 48 levels, song left out, lambda "+str(lam):62s} {np.mean(r):5.1f} |',*[f'{x:4.0f}' for x in r])
