"""Snares according to DrumSep: peaks of the rise of its snare part. Compared with ADTOF."""
import json,sys; from pathlib import Path
import numpy as np, soundfile as sf
O=Path('research/analyzer_trials/output')
def env(p):
    y,sr=sf.read(p,dtype='float32'); h=441; n=len(y)//h; e=np.array([0.]); P=(y[:n*h].reshape(n,h)**2).mean(1); return 10*np.log10(P+1e-10)        # 100 a second
def hits(t,over=18,rise=9,piece='snare'):
    L=env(O/f'drumsep/{t}/{piece}.flac'); top=np.percentile(L,99.5); m=np.array([L[max(0,i-6):max(1,i-1)].mean() for i in range(len(L))]); r=np.maximum.reduce([np.r_[L[k:],np.full(k,-100)] for k in range(4)])-m
    pk=np.maximum.reduce([np.r_[L[k:],np.full(k,-100)] for k in range(4)]); ok=(r>rise)&(pk>top-over); o=[]; d=np.diff(L,prepend=L[:1])
    i=0
    while i<len(L):
        if ok[i]: j=i+int(np.argmax(d[i:i+6])); o.append((j/100,pk[i]-top)); i=j+8
        else: i+=1
    return np.array(o)
def near(a,b,tol=.05): return np.array([np.abs(b-x).min()<tol if len(b) else False for x in a])
def adtof(t): d=json.load(open(O/f'adtof/{t}.json')); return {k:np.array([h[0] for h in v]) for k,v in d['mix'].items()},{k:np.array([h[0] for h in v]) for k,v in d['stem'].items()}
if __name__=='__main__':
    for t in sys.argv[1:]:
        q,s=adtof(t); a=q['snare'][near(q['snare'],s['snare'])]
        for ov,ri in ((12,9),(18,9),(24,9),(18,15)):
            h=hits(t,ov,ri)[:,0]; k=q['kick'][~near(q['kick'],q['snare'])&~near(q['kick'],s['snare'])]
            print(t,(ov,ri),'DrumSep',len(h),'ADTOF',len(a),'| ADTOF snares confirmed %.0f%%'%(100*near(a,h).mean()),'| DrumSep snares confirmed %.0f%%'%(100*near(h,np.r_[q['snare'],s['snare']]).mean()),'| kicks alone called snare %.0f%%'%(100*near(k,h).mean()))
