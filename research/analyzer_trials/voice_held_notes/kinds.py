"""Seconds of singing by kind, and the share heard. Open songs: networks that never heard the song (5 folds). 04: production."""
import sys,hashlib; from pathlib import Path; sys.path[:0]=['.','research/analyzer_trials']
import numpy as np,soundfile as sf,librosa
from concurrent.futures import ProcessPoolExecutor
from voice_truth import masks
H=Path('research/scoreboard/output/voice')
def get(pre,k,c): P={}; q=hashlib.md5((k+str(c)).encode()).hexdigest()[:8]; [P.update(np.load(H/f'{pre}_{q}_{i}.npz')) for i in range(5)]; return P
def one(t):
    v,sr=sf.read(f'research/analyzer_trials/output/stems/{t}/vocals.wav',dtype='float32',always_2d=True); v=v.mean(1); a,b,ok,_=masks(t); y=a&b&ok
    f0,_,_=librosa.pyin(v,fmin=80,fmax=1000,sr=sr,frame_length=4096,hop_length=2205); X=np.abs(librosa.stft(v,n_fft=4096,hop_length=2205))**2; f=librosa.fft_frequencies(sr=sr,n_fft=4096)
    n=min(len(y),len(f0),X.shape[1]); o=[]
    for i in range(0,n-20,20):
        if y[i:i+20].mean()<.9: continue
        q=f0[i:i+20]; q=q[np.isfinite(q)]; x=X[:,i:i+20].sum(1)
        o.append((i,np.median(q) if len(q)>9 else np.nan,12*np.log2(np.percentile(q,90)/np.percentile(q,10)) if len(q)>9 else np.nan,10*np.log10(x[f>1000].sum()/x.sum())))
    return t,np.array(o)
if __name__=='__main__':
    ids=[f'{i:02d}' for i in range(1,21,2)]+['04']; b=dict(h=48,late=6,back=.2,eq=.3); W=get('f4','band',{**b,'steps':1500}); F=get('f5','note',{**b,'steps':2400})
    with ProcessPoolExecutor(8) as e: R=dict(e.map(one,ids))
    z=np.load('research/scoreboard/output/voice_late/probe.npz'); W['04'],F['04']=z['mix|w'],z['mix|f']
    al={'held and dark':[],'held, bright':[],'moving, dark':[],'moving, bright':[],'no clear pitch':[]}
    for t in ids:
        if not len(R[t]): print(t,'no singing'); continue
        r=R[t]; n=min(len(W[t]),len(F[t])); w,f=W[t][:n],F[t][:n]; g=lambda s,th:np.array([(s[int(i)+7:int(i)+27]>th).mean() if i+27<=n else np.nan for i in r[:,0]]); h=np.c_[g((w+f)/2,1.5),g(w,1.5),g(f,1.5)]
        held,dark=r[:,2]<1.5,r[:,3]<-10; np_=np.isnan(r[:,1]); L=[]
        for k,m in (('held and dark',held&dark&~np_),('held, bright',held&~dark&~np_),('moving, dark',~held&dark&~np_),('moving, bright',~held&~dark&~np_),('no clear pitch',np_)):
            L.append('%s %3d s %3.0f%%'%(k,m.sum(),100*np.nanmean(h[m,0]) if m.any() else np.nan)); 
            if t!='04': al[k].append(h[m])
        print(t,' | '.join(L))
    print('all open songs together: seconds, heard by the average / 32 bands / finer notes')
    for k,v in al.items(): v=np.concatenate(v); print('  %-15s %4d s  %3.0f%% / %3.0f%% / %3.0f%%'%(k,len(v),*(100*np.nanmean(v,0) if len(v) else [np.nan]*3)))
