"""Do two drum tools agree on the hi-hat? ADTOF names the hi-hat; DrumSep only separates all the metal (hi-hats, rides, crashes). Usage: agree.py [ids]"""
import json,sys; from pathlib import Path
import numpy as np, soundfile as sf
O=Path('research/analyzer_trials/output'); IDS=[f'{i:02d}' for i in range(1,21)]; M={}
def level(t):
    if t not in M: y,sr=sf.read(O/f'drumsep/{t}/cymbals.flac',dtype='float32'); h=sr//100; n=len(y)//h; M[t]=10*np.log10((y[:n*h].reshape(n,h)**2).mean(1)+1e-10)
    return M[t]
def hits(t,under,rise,apart=6):
    L=level(t); n=len(L); top=np.percentile(L,99.5); before=np.array([L[max(0,i-5):max(1,i)].min() if i else L[0] for i in range(n)]); peak=np.maximum.reduce([np.r_[L[k:],np.full(k,-100.)] for k in range(3)]); ok=(peak-before>rise)&(peak>top-under); d=np.diff(L,prepend=L[:1]); o=[]; i=0
    while i<n:
        if ok[i]: j=i+int(np.argmax(d[i:i+4])); o.append((j/100,peak[i]-top)); i=j+apart
        else: i+=1
    return np.array(o).reshape(-1,2)
def near(a,b,tol=.05): b=np.sort(b); return np.zeros(len(a),bool) if not len(b) else np.minimum(np.abs(b[np.clip(np.searchsorted(b,a),0,len(b)-1)]-a),np.abs(b[np.clip(np.searchsorted(b,a)-1,0,len(b)-1)]-a))<=tol
def adtof(t): d=json.load(open(O/f'adtof/{t}.json')); return [{k:np.array([h[0] for h in v]) for k,v in d[w].items()} for w in ('mix','stem')]
def pair(t,under,rise):
    q,s=adtof(t); h=hits(t,under,rise)[:,0]; a=q['hat'][near(q['hat'],s['hat'])]; metal=np.r_[q['hat'],s['hat'],q['cymbal'],s['cymbal']]
    x,y=near(a,h).mean() if len(a) else np.nan,near(h,metal).mean() if len(h) else np.nan
    # chance: the same hits moved by 0.11 s
    return x,y,len(a),len(h),near(a+.11,h).mean() if len(a) else np.nan
if __name__=='__main__':
    for u in (15,20,25,30,40):
        for r in (3,4.5,6,9):
            v=np.array([pair(t,u,r) for t in IDS]); f=2*v[:,0]*v[:,1]/(v[:,0]+v[:,1]); print('under %d rise %.1f'%(u,r),'ADTOF hats heard by DrumSep %.0f, DrumSep hits known to ADTOF %.0f, F1 %.1f, moved by 0.11 s %.0f |'%tuple(100*np.nanmean(q) for q in (v[:,0],v[:,1],f,v[:,4])),' '.join('%.0f'%(100*x) for x in f))
