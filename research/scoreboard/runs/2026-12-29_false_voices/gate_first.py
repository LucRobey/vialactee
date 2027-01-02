"""vocal_level lowered by the vote of the three networks (or a slow mean of it); vocal_present with two limits. Songs never heard by the networks. Shown at equal loss of real singing."""
import sys; sys.argv=['x','g1']; from vote import *; from scipy.signal import lfilter
P=dict(np.load(HERE/'fn/P_g1.npz')); sg=lambda x:1/(1+np.exp(-x)); D={}
for t in T+O:
    n=min(len(S[t][1]),len(L['band'][t]),len(L['n24'][t]))-6; sh=lambda x,k:x[k:k+n]; v=(sh(L['band'][t],6)+sh(L['n24'][t],6)+sh(P[t][:,1],4))/3; D[t]=(sh(P[t][:,4],4).clip(0,1),v,sh(P[t][:,1],4),S[t][1][:n],S[t][2][:n],(sh(L['band'][t],6)+sh(L['n24'][t],6))/2)
def sm(x,s): a=np.exp(-.05/s); return lfilter([1-a],[1,-a],x)
def ev(f,N):
    r=[]
    for t in N:
        l,v,e1,y,w,o=D[t]; e=f(l,v,e1,o); ok=w[:,4]>0; no=ok&(y[:,4]<.11); sung=(y[:,1]>0)&(w[:,1]>0); r.append((100*np.corrcoef(e[ok],y[ok,4])[0,1] if sung.sum()>=400 and e[ok].std()>0 else np.nan,100*(e[no]>.3).mean() if no.sum()>200 else np.nan,100*(e[sung]<.15).mean() if sung.sum()>200 else np.nan))
    return np.array(r)
F=[('as now',lambda l,v,e,o:l)]+[(f'minus {d}',(lambda d:lambda l,v,e,o:np.clip((l-d)/(1-d),0,1))(d)) for d in(.1,.15)]
F+=[(f'x vote from {a} soft {b}',(lambda a,b:lambda l,v,e,o:l*sg((v-a)/b))(a,b)) for a in(-2,-1,0) for b in(.5,1.)]+[(f'x today from {a} soft {b}',(lambda a,b:lambda l,v,e,o:l*sg((o-a)/b))(a,b)) for a in(-2,-1,0) for b in(1.,)]+[(f'x slow vote {s} s from {a} soft {b}',(lambda s,a,b:lambda l,v,e,o:l*sg((np.maximum(v,sm(v,s))-a)/b))(s,a,b)) for s in(2.,6.) for a in(-1,0) for b in(1.,)]
for n,f in F:
    a,b=ev(f,T),ev(f,O); print('%-34s'%n,'folder follows %.1f false %.1f lost %.1f | open follows %.1f false %.1f lost %.1f |'%(*np.nanmean(a,0),*np.nanmean(b,0)),np.round(b[:,1]),flush=True)
