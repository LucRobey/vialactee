"""Does a measure tell a voice from an instrument? Open songs only (run prep.py first).  PY research/scoreboard/runs/2026-12-22_voice_timbre/separate.py
Two groups of moments, where both separation tools agree and the mix is audible: the voice at least 6 dB over the other instruments, and
the reverse. Number: how often a random voice moment reads higher than a random instrument moment. 50 = a coin, 100 = always.
Inside one song (songs with 3 s of each at least), and over all songs together (a fixed threshold needs that one)."""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from scipy.signal import lfilter
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingClassifier
ids=[f'{i:02d}' for i in range(1,21,2)]
D={t:dict(np.load(REPO/f'research/scoreboard/output/voice/{t}.npz')) for t in ids}
def ema(x,tau): a=np.exp(-1/60/tau); return lfilter([1-a],[1,-a],x,axis=0)
Y={}
for t,d in D.items():
    a=(d['vocals_agree']>.5)&(d['other_agree']>.5)&(d['loud_db']>-50); g=d['stem_vocals_db']-d['stem_other_db']; n=min(len(g),len(d['B'])//3); y=np.zeros(n,int); y[(a&(g>6))[:n]]=1; y[(a&(g<-6))[:n]]=-1; Y[t]=y
def at20(x,n,late): i=np.minimum(np.arange(n)*3+late,len(x)-1); return x[i]
def test(name,f,late=0):
    S=[];r=[]
    for t in ids:
        x=at20(f(D[t]),len(Y[t]),late); k=Y[t]!=0; S.append((x[k],Y[t][k])); y=Y[t][k]; r.append(100*roc_auc_score(y>0,x[k]) if min((y>0).sum(),(y<0).sum())>=60 else np.nan)
    p=100*roc_auc_score(np.concatenate([s[1] for s in S])>0,np.concatenate([s[0] for s in S])); print(f'{name:58s} in a song {np.nanmean(r):5.1f} | all together {p:5.1f} |',*[f'{x:4.0f}' for x in r]); return np.nanmean(r),p
def mvar(x,tau): return np.maximum(ema(x**2,tau)-ema(x,tau)**2,0)
if __name__=='__main__':
    print('seconds of voice / instrument:',{t:(round((Y[t]>0).sum()/20),round((Y[t]<0).sum()/20)) for t in ids})
    test('control: plain level of bands 3..12',lambda d:np.log10((d['B'][:,2:12].astype(float)**2).sum(1)+1))
    test('the two tools (what is possible)',lambda d:np.repeat(d['stem_vocals_db_2'],3)-np.repeat(d['stem_other_db'],3))
    for k in (3,6):
        for j,q in enumerate(('mean shift of the pitches','share of the power that slides','slides all together','peaks without partner')):
            for tau in (.2,.5,1.5): test(f'{q}, over {k*16.7:.0f} ms, averaged {tau} s',lambda d:ema(d[f'pitch{k}'][:,j].astype(float),tau),int(tau*60*.7))
        test(f'slide x together, over {k*16.7:.0f} ms, averaged 0.5 s',lambda d:ema((d[f'pitch{k}'][:,1]*d[f'pitch{k}'][:,2]).astype(float),.5),21)
    for tau in (.2,.5): test(f'peakiness, averaged {tau} s',lambda d:ema(d['peaky'].astype(float),tau),int(tau*42))
    for tau in (.5,1.5): test(f'change of timbre (variance of MFCC 2..5), {tau} s',lambda d:mvar(d['mfcc'][:,1:5].astype(float),tau).sum(1),int(tau*42))
    def feats(d,which):
        o=[]
        if 'p' in which: o+= [ema(d[f'pitch{k}'].astype(float),tau) for k in (3,6) for tau in (.2,.5,1.5)]+[ema(d['peaky'].astype(float),.5)[:,None]]
        if 'm' in which: o+=[ema(d['mfcc'][:,1:].astype(float),.2),np.sqrt(mvar(d['mfcc'][:,1:].astype(float),.5))]
        return np.concatenate(o,1)
    from sklearn.base import clone
    for which,wn in (('p','pitch only'),('m','timbre only'),('pm','pitch and timbre')):
        F={t:at20(feats(D[t],which),len(Y[t]),12) for t in ids}
        for mn,mo in (('straight-line',make_pipeline(StandardScaler(),LogisticRegression(C=.01,max_iter=2000,class_weight='balanced'))),('trees',HistGradientBoostingClassifier(max_iter=120,max_depth=4,l2_regularization=10,class_weight='balanced'))):
            P={}
            for t in ids:
                m=clone(mo).fit(np.concatenate([F[u][Y[u]!=0] for u in ids if u!=t]),np.concatenate([Y[u][Y[u]!=0]>0 for u in ids if u!=t])); P[t]=np.repeat(m.predict_proba(F[t])[:,1],3)
            for t in ids: D[t]['fit']=P[t]
            test(f'learned, {wn}, {mn}, song left out',lambda d:d['fit'])
