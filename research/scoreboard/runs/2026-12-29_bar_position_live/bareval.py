from barsim import *
def answer(P,late,t,la):
    r=rec(t,la)[0]; tb=r[:,1]-1000-la; k=np.clip(np.round(tb*20).astype(int)+late,1,len(P)-2); g=P[:,1]; return np.maximum.reduce([g[k-1],g[k],g[k+1]])
def live(t,L,w,old,D=2,Dn=1,hab=8.,cap=12.,lim=3.):
    """as with no look-ahead: old clues heard D beats later, the network Dn beats later (recorded with the look-ahead's beats)"""
    r,_,_=rec(t,5); n=len(r); z=np.nan_to_num(r[:,6:11]); zl=z[:,0]; back=1.5*np.tanh((z[:,1]+.5*z[:,2]-np.maximum(0,zl))/1.5); chg=.4*z[:,3]+.2*z[:,4]; low=.3*zl; e=np.stack([-back+chg+low,back,-back-chg,back],1).clip(-3,3)*old; e[np.isnan(r[:,6])]=0
    l=np.clip(L,-lim,lim)*w; q=np.stack([.75*l,-.25*l,-.25*l,-.25*l],1)
    S=np.zeros(4);S8=np.zeros(8);H=np.zeros(4);H8=np.zeros(8);out=np.zeros(n,int);k1=1-1/64; st=np.maximum(r[:,3].astype(int),0)
    for i in range(n):
        s=int(r[i,3])
        if s<0: S[:]=0;S8[:]=0;H[:]=0;H8[:]=0
        else: S,S8=move(S,s),move(S8,s); H,H8=np.roll(H,s)*k1,np.roll(H8,s)*k1
        for ev,d in((e,D),(q,Dn)):
            if i>=d:
                sh=st[i-d+1:i+1].sum() if d else 0; v=np.roll(ev[i-d],sh); v8=np.zeros(8); v8[::2]=ev[i-d]; v8=np.roll(v8,sh); S=S+v; H=H+v/64; S8=S8+v8; H8=H8+v8/64
        S=np.maximum(S,S.max()-cap); S8=np.maximum(S8,S8.max()-cap); half=r[i,4]>0; a=int(np.argmax(S8+2*hab*H8 if half else S+hab*H)); out[i]=a//2+1 if half else a+1
    return out
if __name__=='__main__':
    print('today, 5 s ahead',np.round(100*np.array([score(t,5,rec(t,5)[0][:,5],1000.) for t in OPEN])))
    f=lambda x:'%.1f'%(100*np.nanmean(x))+' '+' '.join('%.0f'%(100*v) for v in x)
    print('old clues alone, late (live)  ',f([score(t,5,live(t,np.zeros(len(rec(t,5)[0])),0,1.),1000.) for t in OPEN]))
    for n in sys.argv[1:]:
        z=np.load(HERE/f'dn/pred_{n}.npz'); late=torch.load(HERE/f'dn/net_{n}.pt',weights_only=False)['c'].get('late',6); A={t:answer(z[t],late,t,5) for t in OPEN}
        for bias in(1.,):
            for w,old in((1.,0.),(.5,1.),(1.,1.),(2.,1.),(1.,.5)):
                a=[score(t,5,sim(t,5,A[t]+bias,w,old),1000.) for t in OPEN]; b=[score(t,5,live(t,A[t]+bias,w,old),1000.) for t in OPEN]; print(n,'w',w,'old',old,'| 5 s ahead',f(a),'| live',f(b),flush=True)
