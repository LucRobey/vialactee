"""Never-heard songs: false / missed, by group; Where Is My Mind before and after 160 s; held and dark singing of the open songs. Same songs, same moments for every line."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'research/scoreboard/output/voice'))
from learn6 import *
import json
b=dict(h=48,late=6,back=.2,eq=.3)
def old(pre,k,c): P={}; q=hashlib.md5((k+str(c)).encode()).hexdigest()[:8]; [P.update(np.load(V/f'{pre}_{q}_{i}.npz')) for i in range(5)]; return P
z=np.load(V.parent/'voice_late/probe.npz')
S0=fine('band'); pr=[(i['start'],i['end']) for i in json.load(open(REPO/'research/truth/labels/04.json',encoding='utf8'))['layers']['vocal_present']['items']]
def shift(y,k=6): return np.r_[np.zeros(k,bool),y[:-k].astype(bool)]
def held():
    p=V/'held_open.npz'
    if p.exists(): return dict(np.load(p))
    sys.path.insert(0,str(REPO/'research/analyzer_trials/voice_held_notes')); import kinds
    with ProcessPoolExecutor(8) as e: r={t:o for t,o in e.map(kinds.one,ids) if len(o)}
    np.savez(p,**r); return r
def table(nets,ths,rule=lambda a:np.mean(a,0),show=True):
    n04=min(len(p['04']) for p in nets); s04=rule([p['04'][:n04] for p in nets]); T=np.arange(n04)/20-.35; y4=np.any([(T>=a)&(T<c) for a,c in pr],0); SC={}
    for t,v in S0.items():
        n=min([len(p[t]) for p in nets]+[len(v[0][1])]); SC[t]=(rule([p[t][:n] for p in nets]),shift(v[0][1][:n]),shift(v[0][2][:n]))
    HK=held(); out=[]
    for th in ths:
        r={}
        for t,(s,y,w) in SC.items():
            e=s>th; r[t]=(100*e[~y&w].mean() if (~y&w).sum()>200 else np.nan,100*(~e)[y&w].mean() if (y&w).sum()>200 else np.nan)
        g=lambda k:np.nanmean([r[t] for t in r if k(t)],0); hd=np.concatenate([[(SC[t][0][int(i)+7:int(i)+27]>th).mean() for i in q[(q[:,3]<-10)&np.isfinite(q[:,1]),0]] for t,q in HK.items() if ((q[:,3]<-10)&np.isfinite(q[:,1])).any()]); e=s04>th
        o=(th,*g(lambda t:t in ids),*g(lambda t:t[0]=='x'),*g(lambda t:t[0]=='j'),100*np.nanmean(hd),100*e[~y4].mean(),100*(~e)[y4].mean(),100*e[y4&(T>160)].mean()); out.append(o)
        if show: print('  over %4.2f | open %4.1f/%4.1f | folder %4.1f/%4.1f | jamendo %4.1f/%4.1f | dark singing heard %3.0f%% | 04: %4.1f/%4.1f, end heard %3.0f%%'%o)
    return out
if __name__=='__main__':
    print('false/missed'); W0=old('f4','band',{**b,'steps':1500}); F0=old('f5','note',{**b,'steps':2400}); W0['04'],F0['04']=z['mix|w'],z['mix|f']
    print('today, both networks (threshold 1.5)'); table([W0,F0],(1.5,)); print('today, 32 bands alone'); table([W0],(1,1.5,2))
    for q in ({**b,'steps':1500,'pv':0,'pi':0},{**b,'steps':1500},{**b,'steps':1500,'pv':.3,'pi':.3}):
        w=get6('gru','band',q); print('32 bands',q); table([w],(1,1.5,2)); print(' ...averaged with the fine network of today'); table([w,F0],(1,1.5,2))
