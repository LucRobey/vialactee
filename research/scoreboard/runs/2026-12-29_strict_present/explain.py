"""After the check. 1: which signals move on the 20 songs. 2: `layers` exact share on the check songs. 3: check songs really heard with live sound (look-ahead 0), false / missed / changes a minute, and the candidate made 0.1 s later: how much of the gain is speed? 4: seconds of singing in the truth, per song."""
import json,numpy as np; from concurrent.futures import ProcessPoolExecutor; from research.scoreboard import scoreboard as SB, grade as G
N=('MultiBandOnsetAudioAnalyzer','StrictPresentAudioAnalyzer')
def rec(a):
    m,x=a; from tools.choreography_probe import load_audio_mono; from research.benchmarks.run_benchmark import load_model_class; from research.scoreboard.record import record_track
    return m,x['id'],np.nan_to_num(np.asarray(record_track(load_audio_mono(str(SB.REPO/SB.TRACKS['audio_dir']/x['file'])),load_model_class(m,str(SB.REPO)),0.0)['vocal_present'],float))>0
def truth(t,n):
    z=np.load(f'research/truth/tracks/{t}.curves.npz'); C={k:z[k] for k in z.files}; T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); mk=G.regions_to_mask([(x['start'],x['end']) for x in T['regions'].get('vocal_present',[]) if x.get('level')!='W'],n,60.); return mk,SB._two_tools_agree('vocal_present',mk,T,C,60.)
def rates(v,t):
    mk,ok=truth(t,len(v)); a,b=ok&~mk,ok&mk; return (100*v[a].mean() if a.sum()>600 else np.nan,100*(~v[b]).mean() if b.sum()>600 else np.nan,3600*np.abs(np.diff(v.astype(int))).sum()/len(v))
if __name__=='__main__':
    d={}
    for i in range(1,21):
        a,b=(np.load(f'research/scoreboard/output/{m}/{i:02d}.npz') for m in N)
        for k in a.files:
            if k!='frame_ms': q=a[k]!=b[k]; q=q&~((a[k]!=a[k])&(b[k]!=b[k])); d[k]=d.get(k,0)+int(np.sum(q))
    print('1. moments that differ:',{k:v for k,v in d.items() if v})
    spec={s['name']:s for s in (SB.SPEC if isinstance(SB.SPEC,list) else SB.SPEC['signals'])}
    for m in N:
        r=[]
        for i in range(2,21,2):
            t=f'{i:02d}'; z=np.load(f'research/truth/tracks/{t}.curves.npz'); g=SB.grade_signal(spec['layers'],np.load(f'research/scoreboard/output/{m}/{t}.npz')['layers'],json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')),{k:z[k] for k in z.files},60.); r.append(np.nan if not g or g.get('checked') is None else 100*g['checked'])
        print('2. layers, check songs',m,'%.1f'%np.nanmean(r))
    X=[x for x in SB.TRACKS['tracks'] if int(x['id'])%2==0]
    with ProcessPoolExecutor(5) as p: V={(m,t):v for m,t,v in p.map(rec,[(m,x) for m in N for x in X])}
    I=[x['id'] for x in X]
    for n,f in((N[0],lambda t:V[N[0],t]),(N[1],lambda t:V[N[1],t]),(N[1]+' 0.1 s later',lambda t:np.r_[np.zeros(6,bool),V[N[1],t][:-6]])):
        q=np.array([rates(f(t),t) for t in I]); print('3. live',n,'false %.1f missed %.1f changes %.1f'%tuple(np.nanmean(q,0)),' '.join(f'{t}:{a:.0f}/{b:.0f}' for t,(a,b,_) in zip(I,q)))
    print('4. seconds sung / not, where the tools agree',{t:(int((mk&ok).sum()/60),int((~mk&ok).sum()/60)) for t in I for mk,ok in [truth(t,len(V[N[0],t]))]})
