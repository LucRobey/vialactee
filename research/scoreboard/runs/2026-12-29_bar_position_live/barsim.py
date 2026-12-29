"""replay of the count from barrec, with the network's answer as one more clue. barsim.py net..."""
import sys,json,math,numpy as np,torch; from pathlib import Path
HERE=Path(__file__).parent; OPEN=[f'{i:02d}' for i in range(1,21,2)]
from research.truth import measures as _M
def ones(t): return json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8'))
TR={t:[(b['t'],b['bar_pos'],b['bar_pos_level'] in ('H','A','M2','X')) for b in ones(t)['beats'] if b['main'] and not b['no_beat']] for t in OPEN}
R={}
def rec(t,la):
    if (t,la) not in R: z=np.load(HERE/f'barrec/{t}_{la}.npz'); R[t,la]=(z['rows'],z['ahead'],z['pos'])
    return R[t,la]
def move(S,step,eps=.01):
    n=len(S); tot=np.logaddexp.reduce(S); T=np.roll(S,step)+math.log(1-eps); S=np.logaddexp(T,math.log(eps/(n-1))+tot); return S-S.max()
def sim(t,la,L,w,old=1.,hab=8.,cap=12.,lim=3.,mode='add'):
    """L: per beat, log odds that it is a first beat"""
    r,ah,_=rec(t,la); n=len(r); z=np.nan_to_num(r[:,6:11]); zl=z[:,0]; back=1.5*np.tanh((z[:,1]+.5*z[:,2]-np.maximum(0,zl))/1.5); chg=.4*z[:,3]+.2*z[:,4]; low=.3*zl; e=np.stack([-back+chg+low,back,-back-chg,back],1).clip(-3,3)*old; e[np.isnan(r[:,6])]=0
    l=np.clip(L,-lim,lim)*w; e[:,0]+=.75*l; e[:,1:]-=.25*l[:,None]
    S=np.zeros(4);S8=np.zeros(8);H=np.zeros(4);H8=np.zeros(8); out=np.zeros(n,int); k1=1-1/64
    for i in range(n):
        s=int(r[i,3])
        if s<0: S[:]=0;S8[:]=0;H[:]=0;H8[:]=0
        else: S,S8=move(S,s),move(S8,s); H,H8=np.roll(H,s)*k1,np.roll(H8,s)*k1
        S=S+e[i]; S=np.maximum(S,S.max()-cap); S8[::2]+=e[i]; S8=np.maximum(S8,S8.max()-cap); H=H+e[i]/64; H8[::2]+=e[i]/64
        half=r[i,4]>0; m=8 if half else 4; look=(S8 if half else S)+(16 if half else 8)*0+ (2*hab*H8 if half else hab*H)
        if la:
            for k in range(1,int(ah[i])+1):
                if i+k>=n: break
                q=(np.arange(m)+k)%m
                if m==4: look=look+.5*e[i+k][q]
                else: look=look+np.where(q%2==0,.5*e[i+k][q//2],0)
        a=int(np.argmax(look)); out[i]=a//2+1 if half else a+1
    return out
def score(t,la,pos,T0):
    r=rec(t,la)[0]; bt=r[:,1]-T0-la; ok=n=0
    for tb,p,g in TR[t]:
        if not g or not p: continue
        i=np.searchsorted(bt,tb+.06)-1; n+=1; ok+=i>=0 and pos[i]==p
    return ok/max(1,n) if n else np.nan
def t0(t,la):
    r=rec(t,la)[0]; tb=np.array([x[0] for x in TR[t]]); best=None
    return 1000.
