"""Around the best line of vote2.py: weights of the strict answer (s, today's two share the rest) and of the level (k). At the threshold giving 6% false on the folder songs. Then the share of songs that gain, against today at the same false rate; and the number of changes a minute."""
from vote2 import *
def at(M,f):
    a,o=table(M,X),table(M,OPEN); i=int(np.argmin(abs(np.nanmean(a,0)[:,1]-f))); return TH[i] if i<len(TH) else 0,a[:,i],o[:,i]
t0,a0,o0=at(C['today'],6); print('today th %.2f folder %.1f/%.1f open %.1f/%.1f'%(t0,*np.nanmean(a0,0),*np.nanmean(o0,0)))
for s in(0,1/3,1/2,2/3):
    for k in(0,.17,.33,.5):
        t,a,o=at(dict(band=(1-s)/2,note=(1-s)/2,strict=s,level=k),6); d=a[:,0]-a0[:,0]; print('strict %.2f level %.2f th %.2f | folder %.1f/%.1f open %.1f/%.1f | songs with less missed %d, more %d'%(s,k,t,*np.nanmean(a,0),*np.nanmean(o,0),(d<-1).sum(),(d>1).sum()))
F=dict(band=1/3,note=1/3,strict=1/3,level=1/3)
for th in(1.6,1.8,2.0,2.2,2.4,2.6):
    i=int(np.argmin(abs(TH-th))); a,o=table(F,X)[:,i],table(F,OPEN)[:,i]; f=lambda M,th,N:np.mean([1200*np.abs(np.diff((sum(w*L[k][t][:min(len(L[q][t]) for q in M)] for k,w in M.items())>th).astype(int))).sum()/len(L['band'][t]) for t in N]); print('chosen, th %.1f folder %.1f/%.1f open %.1f/%.1f changes/min %.1f (today %.1f)'%(th,*np.nanmean(a,0),*np.nanmean(o,0),f(F,th,X),f(C['today'],1.5,X)),[ '%.0f/%.0f'%tuple(x) for x in o])
i=int(np.argmin(abs(TH-1.5))); print('today open',['%.0f/%.0f'%tuple(x) for x in table(C['today'],OPEN)[:,i]])
