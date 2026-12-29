"""bass: today's level and the shared network together; layers counted from the network, from today's signals, from both (open songs, networks that never heard them)"""
import sys,json; from fam2 import load2,A,R,OPEN,K,third,grade; import numpy as np; from bassrel import D
from scipy.ndimage import uniform_filter1d
Ps=[dict(np.load(f'{sys.path[0]}/fn/P_{n}.npz')) if 0 else dict(np.load(__file__.replace('fuse.py',f'fn/P_{n}.npz'))) for n in sys.argv[1:]]; P={t:sum(p[t] for p in Ps)/len(Ps) for t in Ps[0]}; S=load2(); F=[t for t in P if t[0]=='x']; late=4
sh=lambda x:np.concatenate([x[late:],np.repeat(x[-1:],late,0)])
def hyst(v,on,off):
    s=False;o=np.zeros(len(v),bool)
    for i,x in enumerate(v): s=x>(off if s else on); o[i]=s
    return o
def g(E,N,j=0):
    r=[]
    for t in N: _,y,w=S[t]; e=E[t][:len(y)]; n=len(e); a,b=(y[:n,j]>0)&(w[:n,j]>0),(y[:n,j]<=0)&(w[:n,j]>0); r.append((1-e[a].mean() if a.sum()>=100 else np.nan,e[b].mean() if b.sum()>=100 else np.nan))
    r=100*np.array(r); return 100-np.nanmean(np.nanmean(r,1)),*np.nanmean(r,0),r
def show(n,E): print('%-30s'%n,'folder %.1f missed %.0f wrong %.0f'%g(E,F)[:3],'| open %.1f missed %.0f wrong %.0f |'%g(E,OPEN)[:3],' '.join('%.0f/%.0f'%tuple(x) for x in g(E,OPEN)[3]),flush=True)
def mm(t): m=D[t][0]; return np.r_[m[6:],np.full(6,m[-1])]
best={}
for a in(0,.03,.05,.08,.12,.2,9):
    V={}
    for t in P: m=mm(t); l=np.clip(sh(P[t])[:,0],-4,4); n=min(len(m),len(l)); V[t]=(m[:n]+a*l[:n]) if a<9 else l[:n]
    ths=np.arange(.3,.9,.03) if a<9 else np.arange(-3,3,.3); gap=.12 if a<9 else 1.
    f=lambda th:{t:hyst(v,th,th-gap-(a*1. if a<9 else 0)) for t,v in V.items()}; th=max(ths,key=lambda th:g(f(th),F)[0]); show(f'rule + {a} x network, over {th:.2f}',f(th)); th2=max(ths,key=lambda th:g(f(th),F)[0]+g(f(th),OPEN)[0]); best[a]=(th2,f(th2)); show(f'   both sets, over {th2:.2f}',f(th2))
z={t:np.load(f'research/scoreboard/output/MultiBandOnsetAudioAnalyzer/{t}.npz') for t in OPEN}
def lay(C):
    r=[]
    for t in OPEN:
        _,y,w=S[t]; c=np.nan_to_num(C(t)); n=min(len(c),len(y)); ok=(w[:n,:4]>0).all(1); w1=y[:n,:4].sum(1); r.append(((c[:n]==w1)[ok].mean(),(np.abs(c[:n]-w1)<=1)[ok].mean()) if ok.sum()>400 else (np.nan,)*2)
    r=100*np.array(r); return 'exact %.1f within one %.1f | '%tuple(np.nanmean(r,0))+' '.join('%.0f'%x for x in r[:,0])
now={t:{k:z[t][k+'_present'].astype(float)[1::3] for k in('drums','bass','vocal','other')} for t in OPEN}
print('layers today      ',lay(lambda t:sum(now[t].values())))
T0=dict(zip(K,(-.25,.75,.75,0)))
print('layers network    ',lay(lambda t:(sh(P[t])[:,:4]>[-.25,.75,.75,0]).sum(1)))
def mixc(t,use):
    L=sh(P[t]); n=len(L); o=0
    for j,k in enumerate(K): q=now[t]['vocal' if k=='vocals' else k]; o=o+(np.nan_to_num(q[:n]) if k not in use else (L[:len(q),j]>T0[k]))[:min(n,len(q))]
    return o
for use in(['vocals'],['other'],['vocals','other'],['bass'],['drums']): print('  network for',use,lay(lambda t:mixc(t,use)))
