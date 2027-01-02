import sys; from explore import *
# events: found = the answer is on at some moment of a sure climb (0.5 s after its start to 1 s after its end); false = a stretch of answers that touches no climb, sure or unsure
def ev(E,shift=0,per=False):
    f=n=fa=0;mins=0;rows=[]
    for t in OPEN:
        on,ok=T[t]; e=np.roll(E[t],shift); m=min(len(e),len(on)); e,on_,ok_=e[:m],on[:m],ok[:m]; un=np.convolve((~ok_|on_).astype(float),np.ones(41),'same')>0; g=k=0
        for x,y in M.regions(on_,min_s=.1): n+=1;k+=1; h=e[int(x*20)+10:int(y*20)+20].any(); f+=h; g+=h
        z=sum(not un[int(a*20):max(int(b*20),int(a*20)+1)].any() for a,b in M.regions(e,min_s=0,bridge_s=2.)); fa+=z; mins+=m/1200; rows.append((g,k,z))
    p=f/(f+fa) if f+fa else 0; r=f/n; return 200*p*r/(p+r) if p+r else 0,f,n,fa,mins,rows
def answer(X_,win,mn,r2):
    E={}
    for t in OPEN: a,r=past(X_[t],win); E[t]=(a>mn)&(r>r2)
    return E
if len(sys.argv)<9:
    res=[]
    for lo,k,win in itertools.product((300,600),(0,1),(2.5,3.,3.5,4.)):
        X_={t:X[t,lo][k] for t in OPEN}
        for mn,r2 in itertools.product((.2,.3,.4,.5,.6,.7),(.6,.7,.75,.8,.85,.9)):
            E=answer(X_,win,mn,r2); a=ev(E); res.append((a[0],np.mean([ev(E,s)[0] for s in(400,900,1500,2300)]),lo,k,win,mn,r2,a[1:5],a[5]))
    res.sort(key=lambda x:-x[0])
    for x in res[:14]: print('F1 %.0f (by chance %.0f)'%x[:2],*x[2:])
