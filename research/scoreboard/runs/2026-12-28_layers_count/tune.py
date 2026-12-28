from agree import *; from scipy.signal import lfilter
OPEN=[f'{i:02d}' for i in range(1,21,2)]; T={t:truth(t) for t in OPEN}; Z={t:np.load(P+t+'.npz') for t in OPEN}
D={}
for t in OPEN:
    n=len(T[t][2]); f=lambda k:np.r_[(g:=np.nan_to_num(Z[t][k][::3].astype(float))[:n]),np.zeros(n-len(g))]; D[t]={k:f(k) for k in('drums_present','bass_present','vocal_present','other_level')}
def other(x,w,on,off,late):
    k=int(w*20); c=np.cumsum(np.r_[np.zeros(k),x]); m=(c[k:]-c[:-k])/k if k else x; o=np.zeros(len(x),bool); s=False
    for i,v in enumerate(m): s=v>(off if s else on); o[i]=s
    return np.r_[o[late:],np.repeat(o[-1:],late)] if late else o
def hold(L,h):
    if not h: return L
    o=L.copy(); now=L[0]; c=0
    for i,v in enumerate(L):
        c=0 if v==now else c+1
        if c>=h: now=v; c=0
        o[i]=now
    return o
def score(cfg,h=0):
    b=[];e=[];w=[];ch=[]
    for t in OPEN:
        R,A,au,_=T[t]; d=D[t]; o=other(d['other_level'],*cfg); g=au&A['other']; y,n=g&R['other'],g&~R['other']; 
        if n.sum()>=100 and y.sum()>=100: b.append((100*o[y].mean(),100*(~o[n]).mean()))
        ok=au&A['drums']&A['bass']&A['vocal']&A['other']; L=sum(R[k].astype(int) for k in FAM); c=hold(sum((d[k+'_present']>0).astype(int) for k in('drums','bass','vocal'))+o,h)
        if ok.sum()>=.25*au.sum(): e.append(100*(c==L)[ok].mean()); w.append(100*(abs(c-L)<=1)[ok].mean())
        ch.append((np.diff(c)!=0).sum()/len(c)*1200)
    b=np.array(b); return [b.mean(),b[:,0].mean(),b[:,1].mean(),np.mean(e),np.mean(w),np.mean(ch),e]
r=[]
for w in (0,.5,1.,2.):
    for on in (.2,.25,.3,.35,.4,.45,.5,.55):
        for gap in (0,.08,.15):
            if on-gap<.08: continue
            cfg=(w,on,on-gap,int(w*10)); s=score(cfg); r.append((s[0]+s[3],cfg,s))
r.sort(key=lambda x:-x[0])
for q in r[:14]: print(q[1],'other balanced %.1f (on %.0f off %.0f) | layers exact %.1f within one %.0f changes %.0f'%tuple(q[2][:6]))
for h in (0,4,6,10,16): print('hold',h/20,'s: layers exact %.1f within %.0f changes %.0f'%tuple(score(r[0][1],h)[3:6]),np.round(score(r[0][1],h)[6]))
cm=[]
for t in OPEN:
    R,A,au,_=T[t]; ok=au&A['drums']&A['bass']&A['vocal']&A['other']; L=sum(R[k].astype(int) for k in FAM)
    if ok.sum()>=.25*au.sum(): cm.append(100*np.bincount(L[ok]).max()/ok.sum())
print('commonest number always',np.mean(cm))
