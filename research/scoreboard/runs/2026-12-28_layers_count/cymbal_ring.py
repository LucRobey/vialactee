import numpy as np; from agree import adtof,near,level,hits
IDS=[f'{i:02d}' for i in range(1,21)]
def crashes(t,ring,under=12,rise=9):
    L=level(t); top=np.percentile(L,99.5); o=[]
    for k,p in hits(t,under,rise,apart=20):
        i=int(round(k*100)); a=L[i+25:i+50]
        if len(a)==25 and np.median(a)-top>-ring and np.median(a)-L[max(0,i-30):max(1,i-2)].mean()>6: o.append(k)
    return np.array(o)
for ring in (12,16,20,25):
    r=[]
    for t in IDS:
        c=crashes(t,ring); q,s=adtof(t); a=q['cymbal']; al=np.r_[a,s['cymbal']]; r.append((len(c),near(c,al).sum() if len(c) else 0,near(c,q['hat']).sum() if len(c) else 0,len(a),near(a,c).sum() if len(a) else 0))
    r=np.array(r); print('ring',ring,'crashes, of them ADTOF cymbal, ADTOF hat | ADTOF cymbals, confirmed'); print('  '+' '.join('%s:%d,%d,%d|%d,%d'%(t,*x) for t,x in zip(IDS,r))); print('  all',r.sum(0))
