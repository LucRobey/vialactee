"""Independent look at snares: bursts of the drum stem (either separator), rise per band. Compares hits by the class ADTOF gives them."""
import json,sys; from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import stft
from concurrent.futures import ProcessPoolExecutor
O=Path('research/analyzer_trials/output'); B=((40,120),(150,400),(400,1500),(2000,6000),(7000,15000)); H=220
def bands(p):
    y,sr=sf.read(p,dtype='float32',always_2d=True); y=y.mean(1); f,t,Z=stft(y,sr,nperseg=1024,noverlap=1024-H,window='hann'); P=np.abs(Z)**2
    return np.stack([P[(f>=a)&(f<b)].sum(0) for a,b in B],1),sr/H
def rise(E,fps,ts):
    L=10*np.log10(E+1e-9); g=np.percentile(L,99,0); o=[]
    for t in ts:
        i=int(t*fps); a=slice(max(0,i-14),max(1,i-6)); b=slice(max(0,i-5),i+9); m=L[b].max(0); o.append(np.r_[m-L[a].mean(0),m-g])
    return np.array(o)
def one(t):
    d=json.load(open(O/f'adtof/{t}.json')); q={k:np.array([h[0] for h in v]) for k,v in d['mix'].items()}; s={k:np.array([h[0] for h in v]) for k,v in d['stem'].items()}
    near=lambda a,x,tol=.05:len(a)>0 and np.abs(a-x).min()<tol
    G={'snare':[x for x in q['snare'] if near(s['snare'],x)],'snare mix only':[x for x in q['snare'] if not near(s['snare'],x)],'snare stem only':[x for x in s['snare'] if not near(q['snare'],x)],
       'kick alone':[x for x in q['kick'] if near(s['kick'],x) and not near(q['snare'],x) and not near(s['snare'],x)],'hat alone':[x for x in q['hat'] if not near(q['kick'],x) and not near(q['snare'],x) and not near(s['snare'],x)],'tom alone':[x for x in q['tom'] if not near(q['kick'],x) and not near(q['snare'],x)]}
    r={}
    for m,p in (('demucs',O/f'stems/{t}/drums.wav'),('umx',O/f'stems_umx/{t}/drums.wav')):
        E,fps=bands(p); r[m]={k:rise(E,fps,v) for k,v in G.items() if len(v)>=8}
    return t,r,{k:len(v) for k,v in G.items()}
if __name__=='__main__':
    with ProcessPoolExecutor(8) as e: R=list(e.map(one,[f'{i:02d}' for i in range(1,21,2)]))
    np.set_printoptions(precision=0,suppress=True,linewidth=160)
    for t,r,n in R:
        print(t,n)
        for k in ('snare','snare stem only','kick alone','hat alone','tom alone'):
            print('   %-16s'%k,*['%s rise %s level %s |'%(m,np.median(r[m][k],0)[:5],np.median(r[m][k],0)[5:]) for m in r if k in r[m]])
