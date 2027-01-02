import json,sys,numpy as np,soundfile as sf; from pathlib import Path
O=Path('research/analyzer_trials/output'); IDS=[f'{i:02d}' for i in range(1,21)]; M={}
def level(t,p):
    if (t,p) not in M: y,sr=sf.read(O/f'larsnet/{t}/{p}.flac',dtype='float32'); h=441; n=len(y)//h; M[t,p]=10*np.log10((y[:n*h].reshape(n,h)**2).mean(1)+1e-10)
    return M[t,p]
def hits(L,top,under,rise,apart=6):
    n=len(L); b=np.array([L[max(0,i-5):max(1,i)].min() for i in range(n)]); k=np.maximum.reduce([np.r_[L[j:],np.full(j,-100.)] for j in range(3)]); ok=(k-b>rise)&(k>top-under); d=np.diff(L,prepend=L[:1]); o=[]; i=0
    while i<n:
        if ok[i]: j=i+int(np.argmax(d[i:i+4])); o.append((j/100,k[i]-top)); i=j+apart
        else: i+=1
    return np.array(o).reshape(-1,2)
def near(a,b,tol=.05):
    b=np.sort(b); return np.zeros(len(a),bool) if not len(b) or not len(a) else np.minimum(np.abs(b[np.clip(np.searchsorted(b,a),0,len(b)-1)]-a),np.abs(b[np.clip(np.searchsorted(b,a)-1,0,len(b)-1)]-a))<=tol
def adtof(t): d=json.load(open(O/f'adtof/{t}.json')); return [{k:np.array([h[0] for h in v]) for k,v in d[w].items()} for w in ('mix','stem')]
if __name__=='__main__':
    alltop={t:max(np.percentile(level(t,p),99.5) for p in('toms','hihat','cymbals')) for t in IDS}
    for piece,stem in(('cymbal','cymbals'),('tom','toms')):
        for under,rise in((15,6),(20,6),(25,6),(20,9),(15,9),(30,9)):
            r=[]
            for t in IDS:
                q,s=adtof(t); a=q[piece]; both=a[near(a,s[piece])]; top=max(np.percentile(level(t,stem),99.5),alltop[t]-15); h=hits(level(t,stem),top,under,rise)[:,0]; r.append((len(a),len(both),near(both,h).sum(),near(both+.11,h).sum(),len(h),near(h,np.r_[a,s[piece]]).sum()))
            r=np.array(r); print(piece,under,rise,'| both ADTOF',r[:,1].sum(),'confirmed',r[:,2].sum(),'by chance',r[:,3].sum(),'| LarsNet hits',r[:,4].sum(),'known to ADTOF',r[:,5].sum()); 
            if (under,rise) in((20,6),(20,9)): print('   ',' '.join('%s:%d/%d(%d)'%(t,x[2],x[1],x[4]) for t,x in zip(IDS,r)))
