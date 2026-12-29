import gate_first; from gate_first import *
print('--- vocal_present, missed/false: folder | open')
E={'band':.5,'n24':.5}; N={'band':1/3,'n24':1/3,'g1':1/3}
for n,M,ths in(('today',E,(1.5,)),('with the ear',N,(1.4,1.5,1.6,1.7,1.8,1.9,2.0))):
    for th in ths: a,b=np.nanmean(rates(M,T,th),0),np.nanmean(rates(M,O,th),0); print(n,th,'%.1f/%.1f | %.1f/%.1f'%(*a,*b))
print('--- level: gate as heard at the same moment (live), a softness')
for t in D:
    n=len(D[t][0]); o=(L['band'][t][4:4+n]+L['n24'][t][4:4+n])/2; v=(2*o+P[t][4:4+n,1])/3; D[t]=(*D[t][:5],o,v)
def ev2(f,N):
    for t in N: pass
for a in(-99,-4,-3,-2.5,-2):
    for b in(1.,1.5):
        for nm,i in(('today',5),('vote',6)):
            r=[]
            for NN in(T,O):
                q=[]
                for t in NN:
                    d=D[t]; e=d[0]*sg((d[i]-a)/b); y,w=d[3],d[4]; ok=w[:,4]>0; no=ok&(y[:,4]<.11); s=(y[:,1]>0)&(w[:,1]>0); q.append((100*np.corrcoef(e[ok],y[ok,4])[0,1] if s.sum()>=400 else np.nan,100*(e[no]>.3).mean() if no.sum()>200 else np.nan,100*(e[s]<.15).mean() if s.sum()>200 else np.nan))
                r+=list(np.nanmean(np.array(q),0))
            print(nm,a,b,'folder %.1f false %.1f lost %.1f | open %.1f false %.1f lost %.1f'%tuple(r))
