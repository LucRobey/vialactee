import sys,itertools; sys.argv=['x',sys.argv[1]]; from truth_four import *; from music.BandKickSignals import band_centres_hz
OPEN=[f'{i:02d}' for i in range(1,21,2)]; D=O/'bass_songs'; c=band_centres_hz(32); print(np.round(c[:12]),c[-1])
def truth(t,win=4,mn=.7,loose=.35):
    q=[];l=[]
    for d in('stems','stems_umx'):
        for k in('p','a'): a,r=climb(R[f'{t}_{d}_{k}'],win); z=1 if k=='p' else .6; q.append((a>mn*z)&(r>.75)); l.append((a>loose*z)&(r>.6))
    n=min(map(len,q)); db=np.minimum(R[f'{t}_stems_db'][:n],R[f'{t}_stems_umx_db'][:n]); st=np.logical_and.reduce([x[:n] for x in q])&(db>-45); un=np.logical_or.reduce([x[:n] for x in q])|(sum(x[:n].astype(int) for x in l)>=2)
    w=int(win*20); sp=lambda m:np.convolve(m.astype(float),np.ones(w))[:n]>0; on=sp(st); return on,(on|~sp(un))
def cent(t,lo):
    B=np.load(D/f'{t}.npz')['band'].astype(float); B=B[:len(B)//3*3].reshape(-1,3,32).mean(1); m=(c>=lo)&(c<16000); B=B[:,m]; lf=np.log2(c[m]); p=B**2; return (B*lf).sum(1)/(B.sum(1)+1e-9),(p*lf).sum(1)/(p.sum(1)+1e-9),np.log(B.sum(1)+1)
def past(x,win):   # causal: climb over the last win seconds
    a=1-np.exp(-.05/.3); y=np.empty(len(x)); s=x[0]
    for i,v in enumerate(x): s+=a*(v-s); y[i]=s
    w=int(win*20); t=np.arange(w)-(w-1)/2; st=(t**2).sum(); v=V(y,w); mu=v.mean(1); s=(v*t).sum(1)/st; ss=((v-mu[:,None])**2).sum(1); return np.r_[np.zeros(w-1),s*w],np.r_[np.zeros(w-1),s*s*st/(ss+1e-9)]
T={t:truth(t) for t in OPEN}; print({t:(len(M.regions(on,min_s=.1)),int(on.sum()/20),'uncertain %.0f%%'%(100*(1-ok.mean()))) for t,(on,ok) in T.items()})
X={(t,lo):cent(t,lo) for t in OPEN for lo in(300,600,1000)}
res=[]
for lo,k,win in itertools.product((300,600,1000),(0,1),(2.,3.,4.)):
    P={t:past(X[t,lo][k],win) for t in OPEN}
    for mn,r2 in itertools.product((.15,.2,.3,.4,.5,.7),(.5,.7,.8)):
        f=n=fa=0;mins=0;lat=[];on_=off_=0;no=nf=0
        for t in OPEN:
            on,ok=T[t]; a,r=P[t]; e=(a>mn)&(r>r2); m=min(len(e),len(on)); e,on,ok=e[:m],on[:m],ok[:m]
            for x,y in M.regions(on,min_s=.1):
                i,j=int(x*20),int(y*20); h=np.flatnonzero(e[i+10:j+10]); n+=1; f+=len(h)>0
                if len(h): lat.append(h[0]/20+.5)
            z=ok&~on; fa+=len(M.regions(e&z,min_s=.1,bridge_s=2.)); mins+=z.sum()/1200; on_+=e[on].sum(); no+=on.sum(); off_+=(~e[z]).sum(); nf+=z.sum()
        res.append((50*(on_/no+off_/nf),lo,'power' if k else 'ampl',win,mn,r2,f'found {f}/{n}, false {fa/mins:.1f}/min, heard after {np.median(lat) if lat else 0:.1f} s, on {100*on_/no:.0f}% off {100*off_/nf:.0f}%'))
res.sort(key=lambda x:-x[0]); [print(*x) for x in res[:15]]
print('few false:'); [print(*x) for x in [r for r in res if float(r[6].split('false ')[1].split('/')[0])<.5][:8]]
