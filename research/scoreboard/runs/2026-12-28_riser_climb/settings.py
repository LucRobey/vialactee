import json,itertools,numpy as np; from research.scoreboard import grade; from research.truth import measures as M
sys_path=0
from numpy.lib.stride_tricks import sliding_window_view as V
from music.BandKickSignals import band_centres_hz; c=band_centres_hz(32); OPEN=[f'{i:02d}' for i in range(1,21,2)]
T={t:json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8'))['regions']['riser'] for t in OPEN}
def cent(t):
    B=np.load(f'research/analyzer_trials/output/bass_songs/{t}.npz')['band'].astype(float); B=B[:len(B)//3*3].reshape(-1,3,32).sum(1); m=(c>=300)&(c<16000); return (B[:,m]*np.log2(c[m])).sum(1)/(B[:,m].sum(1)+1e-9)
X={t:cent(t) for t in OPEN}
def past(x,win,sm):
    a=1-np.exp(-.05/sm); y=np.empty(len(x)); s=x[0]
    for i,v in enumerate(x): s+=a*(v-s); y[i]=s
    w=int(win*20); t=np.arange(w)-(w-1)/2; st=(t**2).sum(); v=V(y,w); mu=v.mean(1); s=(v*t).sum(1)/st; ss=((v-mu[:,None])**2).sum(1); return np.r_[np.zeros(w-1),s*w],np.r_[np.zeros(w-1),s*s*st/(ss+1e-9)]
r=[]
for win,sm in itertools.product((3.,3.5,4.),(.3,.5,.8)):
    P={t:past(X[t],win,sm) for t in OPEN}
    for mn,r2 in itertools.product((.3,.4,.5,.6),(.7,.75,.8,.85)):
        for shift in (0,):
            f=n=z=0
            for t in OPEN: a,q=P[t]; s=grade.climb_score((a>mn)&(q>r2),T[t],20.); f+=s['n_found'];n+=s['n_truth'];z+=s['n_false']
            r.append((200*f/(n+f+z),win,sm,mn,r2,f,n,z))
r.sort(reverse=True); [print(*(round(v,2) for v in x)) for x in r[:12]]
a=np.array(r); [print(n,v,'mean F1 %.0f'%a[a[:,k]==v,0].mean()) for k,n in((1,'win'),(2,'smooth'),(3,'rise'),(4,'steady')) for v in np.unique(a[:,k])]
