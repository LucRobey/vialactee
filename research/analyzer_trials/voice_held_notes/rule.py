import sys,hashlib; from pathlib import Path; H=Path('research/scoreboard/output/voice').resolve(); sys.path[:0]=[str(H),'.','research/analyzer_trials']
import numpy as np
from learn4 import *
def get(pre,k,c): P={}; q=hashlib.md5((k+str(c)).encode()).hexdigest()[:8]; [P.update(np.load(H/f'{pre}_{q}_{i}.npz')) for i in range(5)]; return P
b=dict(h=48,late=6,back=.2,eq=.3); W=get('f4','band',{**b,'steps':1500}); F=get('f5','note',{**b,'steps':2400}); S0=fine('band')
S={t:(v[0][1][:(n:=min(len(W[t]),len(F[t]),len(v[0][1])))],v[0][2][:n]) for t,v in S0.items()}; z=np.load(REPO/'research/scoreboard/output/voice_late/probe.npz')
def e(sc,y,w): s=np.r_[np.full(0,0),sc]; s=s>0; y6=np.r_[np.zeros(6,bool),y[:-6]]; w6=np.r_[np.zeros(6,bool),w[:-6].astype(bool)]; return (100*s[~y6&w6].mean() if (~y6&w6).sum()>=100 else np.nan,100*(~s)[y6&w6].mean() if (y6&w6).sum()>=200 else np.nan)
R={'average > 1.5 (now)':lambda w,f:(w+f)/2-1.5,'1/3 bands, 2/3 notes > 1.5':lambda w,f:(w+2*f)/3-1.5,'finer notes alone > 1.5':lambda w,f:f-1.5,'finer notes alone > 2.5':lambda w,f:f-2.5,'average, bands never under -1':lambda w,f:(np.maximum(w,-1)+f)/2-1.5,'average, bands never under -1, > 2':lambda w,f:(np.maximum(w,-1)+f)/2-2}
from voice_truth import masks
T=np.arange(len(z['mix|w']))/20; import json
P=[(i['start'],i['end']) for i in json.load(open(REPO/'research/truth/labels/04.json',encoding='utf8'))['layers']['vocal_present']['items']]; y4=np.any([(T-.35>=a)&(T-.35<b_) for a,b_ in P],0)
print('rule | open songs false/missed | songs outside the truth false/missed | Where Is My Mind false/missed, missed after 160 s')
for n,r in R.items():
    o=np.array([e(r(W[t][:len(S[t][0])],F[t][:len(S[t][0])]),*S[t]) for t in S if t in ids]); x=np.array([e(r(W[t][:len(S[t][0])],F[t][:len(S[t][0])]),*S[t]) for t in S if t not in ids]); s=r(z['mix|w'],z['mix|f'])>0
    print('%-36s %4.1f/%4.1f | %4.1f/%4.1f | %4.1f/%4.1f, %3.0f'%(n,*np.nanmean(o,0),*np.nanmean(x,0),100*s[~y4].mean(),100*(~s)[y4].mean(),100*(~s)[y4&(T>160)].mean()))
