"""facts.py open|check : all songs together, live too. By chance: the same answers moved by 3 to 11 s."""
import sys,json; from pathlib import Path; sys.path.insert(0,str(Path.cwd()))
import numpy as np; from concurrent.futures import ProcessPoolExecutor; from research.scoreboard import grade; from research.scoreboard.scoreboard import TRACKS,REPO
ids=[f'{i:02d}' for i in (range(1,21,2) if sys.argv[1]=='open' else range(2,21,2))]; C='CymbalNetAudioAnalyzer'
def live(t):
    from tools.choreography_probe import load_audio_mono; from research.benchmarks.run_benchmark import load_model_class; from research.scoreboard.record import record_track; f=next(x['file'] for x in TRACKS['tracks'] if x['id']==t); return t,record_track(load_audio_mono(str(REPO/TRACKS['audio_dir']/f)),load_model_class(C,str(REPO)),0.0)['cymbal']
def pool(E,T,tol=.05,show=False):
    H=N=F=0; o=[]
    for t,h in E.items():
        x=np.array([r[0] for r in T[t]]); ok=np.array([r[2]=='M2' for r in T[t]],bool); p=grade.match_events(h,x,tol)[0] if len(x) and len(h) else np.full(len(x),-1); a=int(((p>=0)&ok).sum()) if len(x) else 0; f=len(h)-int((p>=0).sum()); H+=a;N+=int(ok.sum());F+=f; o.append(f'{t}: {a}/{int(ok.sum())} false {f}')
    s,r=H/max(N,1),H/max(H+F,1); return 200*s*r/max(s+r,1e-9),100*s,100*r,N,F,o
if __name__=='__main__':
    T={t:json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8'))['drums']['pieces']['cymbal'] for t in ids}; S={t:np.nan_to_num(np.load(f'research/scoreboard/output/{C}/{t}.npz')['cymbal'].astype(float)) for t in ids}; E={t:grade.rising_edges(s,60.) for t,s in S.items()}; m=sum(len(s) for s in S.values())/3600
    p=pool(E,T); print('F1 %.0f found %.0f%% right %.0f%% of %d hits; %d answers no tool hears, %.1f a minute'%(*p[:5],p[4]/m)); print(' | '.join(p[5])); print('by chance F1 %.0f'%np.mean([pool({t:h+d for t,h in E.items()},T)[0] for d in(3.3,5.7,8.1,11.3)]))
    with ProcessPoolExecutor(5) as e: L=dict(e.map(live,ids))
    G={t:grade.rising_edges(np.nan_to_num(v.astype(float)),60.) for t,v in L.items()}; q=pool({t:g-5/60 for t,g in G.items()},T); print('live, 83 ms later: F1 %.0f found %.0f%% right %.0f%%'%q[:3])
    hat={t:np.array([r[0] for r in json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8'))['drums']['pieces']['hat']]) for t in ids}; a=[(np.abs(hat[t]-h).min()<.05) for t in ids for h in E[t] if len(hat[t]) and (not len(T[t]) or np.abs(np.array([r[0] for r in T[t]])-h).min()>.05)]; print('answers no tool hears as a cymbal: %.0f%% fall on a hi-hat of ADTOF'%(100*np.mean(a)))
