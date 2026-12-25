"""More facts on the candidate. PY facts.py open|check   Real time: look-ahead 0, hits compared as they come (tolerance 50, 100 and 150 ms).
strict: a hit that only one tool gives counts as a false alarm. no kick: hits a minute that neither tool hears, where drums_present of the truth is off (no kick, a snare may play)."""
import sys,json; from pathlib import Path
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRACKS,REPO
ids=[f'{i:02d}' for i in (range(1,21,2) if sys.argv[1]=='open' else range(2,21,2))]
def live(t):
    from research.benchmarks.run_benchmark import load_model_class; from research.scoreboard.record import record_track; from tools.choreography_probe import load_audio_mono
    f=next(x['file'] for x in TRACKS['tracks'] if x['id']==t); d=REPO/f'research/scoreboard/output/snare/live_{t}.npz'
    if not d.exists(): r=record_track(load_audio_mono(str(REPO/TRACKS['audio_dir']/f)),load_model_class('SnareNetAudioAnalyzer',str(REPO)),0.0); np.savez(d,snare=r['snare'])
    return t,np.load(d)['snare']
if __name__=='__main__':
    with ProcessPoolExecutor(10) as e: L=dict(e.map(live,ids))
    print('song | F1 found right | strict F1 | false a minute without kick | real time F1 at 50 100 150 ms, median lateness'); A=[]
    for t in ids:
        T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); rows=T['drums']['pieces']['snare']; x=[r[0] for r in rows]; ok=np.array([r[2]=='M2' for r in rows]); s=np.load(f'research/scoreboard/output/SnareNetAudioAnalyzer/{t}.npz')['snare']; h=grade.rising_edges(np.nan_to_num(s),60.)
        a=grade.event_score(h,x,.05,ok); st=grade.event_score(h,[r[0] for r in rows if r[2]=='M2'],.05); m=grade.regions_to_mask([(r['start'],r['end']) for r in T['regions'].get('drums_present',[])],len(s),60.); off=(~m).sum()/3600; u=np.array([np.abs(np.array(x)-k).min()>.05 for k in h]) if len(h) else np.zeros(0,bool); f=(~m[np.minimum((h*60).astype(int),len(s)-1)]&u).sum()/off if off>.08 else np.nan
        g=grade.rising_edges(np.nan_to_num(L[t]),60.); q=[grade.event_score(g,x,w,ok) for w in (.05,.1,.15)]; v=[100*a['f1'],100*a['found'],100*a['right'],100*st['f1'],f,*[100*k['f1'] for k in q],q[2]['offset_ms']]; A.append(v if ok.any() else [np.nan]*4+v[4:5]+[np.nan]*4)
        print(t,' '.join('%5.1f'%k for k in A[-1]))
    print('mean',' '.join('%5.1f'%k for k in np.nanmean(A,0)))
