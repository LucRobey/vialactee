import sys,itertools; from whole_song import *
F=[f for f in sorted((S/'beatfeat').glob('*.npz')) if f.stem in lab]; Z={f.stem:np.load(f)['rows'] for f in F}; Z={k:v for k,v in Z.items() if len(v)>40}
THREE=[k for k in Z if lab[k][0] in(3,6) or lab[k][1]==3]; SURE3=[k for k in Z if lab[k][0]==3 or (lab[k][0]==6 and lab[k][2]>=.7)]; FOUR=[k for k in Z if lab[k][0]==4 and lab[k][1]==4]
def live(rows,tau=64,zt=64,first=24):
    m=np.zeros(5);v=np.ones(5);n=np.zeros(5);H=np.zeros((9,5));P=np.zeros(9);E=0.;s=[];last=None;c=0
    for r in rows:
        if last is not None and r[0]-last>2.5: H[:]=0;P[:]=0;E=0.;c=0
        last=r[0]
        if not r[2]: s.append(s[-1] if s else 0.); continue
        x=r[3:8].copy(); ok=np.ones(5,bool); ok[4]=x[4]>=0; z=np.zeros(5)
        for j in range(5):
            if ok[j]:
                n[j]+=1; a=max(1/zt,1/n[j]); d=x[j]-m[j]; m[j]+=a*d; v[j]=(1-a)*(v[j]+a*d*d); z[j]=np.clip((x[j]-m[j])/(np.sqrt(v[j])+1e-6),-2.5,2.5) if n[j]>3 else 0
        g=1-1/tau
        for k in(3,4,6,8): P[k]=g*P[k]+z@H[k-1]
        E=g*E+z@z; H[1:]=H[:-1].copy(); H[0]=z; c+=1; s.append((P[3]+.5*P[6]-P[4]-.5*P[8])/(E+1e-9) if c>=first else 0.)
    return np.array(s)
def switch(s,on,off):
    o=np.zeros(len(s),bool);q=False
    for i,x in enumerate(s): q=x>(off if q else on); o[i]=q
    return o
if __name__=='__main__':
    print(len(Z),'songs; threes',SURE3,'fours',len(FOUR))
    for tau,first in itertools.product((32,64,128),(24,)):
        L={k:live(Z[k],tau,64,first) for k in Z}
        for on,off in((.1,.0),(.15,.05),(.2,.05),(.2,.1),(.25,.1),(.3,.1)):
            O={k:switch(L[k],on,off) for k in Z}; t=[100*O[k].mean() for k in SURE3]; f=[100*O[k].mean() for k in FOUR]; print(tau,on,off,'says 3 on threes %.0f%%'%np.mean(t),np.round(t),'| on fours %.1f%%, songs over 10%%: %d of %d'%(np.mean(f),(np.array(f)>10).sum(),len(f)))
