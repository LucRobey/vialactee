"""More facts on the graded candidate. PY facts.py open|check
strict: every hit ADTOF does not call a hi-hat is a mistake, rides and crashes included (its unsure hi-hats, and those DrumSep does not confirm, count for nothing).
cym: share of ADTOF's rides and crashes, away from a hi-hat, on which it answers. nodrum: answers a minute that no tool hears, where the truth has no drums.
live: look-ahead 0, hits compared as they come (tolerance 100 ms), median lateness. s25 s50 s75: quartiles of the strength."""
import sys,json; from pathlib import Path; sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from agree import adtof,near; from research.scoreboard import grade; from research.scoreboard.scoreboard import TRACKS,REPO
ids=[f'{i:02d}' for i in (range(1,21,2) if sys.argv[1]=='open' else range(2,21,2))]
def lv(t):
    from tools.choreography_probe import load_audio_mono; from research.benchmarks.run_benchmark import load_model_class; from research.scoreboard.record import record_track; f=next(x['file'] for x in TRACKS['tracks'] if x['id']==t)
    return t,record_track(load_audio_mono(str(REPO/TRACKS['audio_dir']/f)),load_model_class('HatNetAudioAnalyzer',str(REPO)),0.0)['hat']
if __name__=='__main__':
    with ProcessPoolExecutor(5) as e: L=dict(e.map(lv,ids))
    print('song   F1 found right | strict | cym | nodrum | live late | s25 s50 s75 | hits'); A=[]
    for t in ids:
        T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); rows=T['drums']['pieces']['hat']; x=np.array([r[0] for r in rows]); ok=np.array([r[2]=='M2' for r in rows]); s=np.nan_to_num(np.load(f'research/scoreboard/output/HatNetAudioAnalyzer/{t}.npz')['hat']); h=grade.rising_edges(s,60.)
        q,z=adtof(t); a=grade.event_score(h,x,.05,ok); y=np.r_[q['hat'],z['hat'][~near(z['hat'],q['hat'])]]; i=np.argsort(y); y=y[i]; st=grade.event_score(h,y,.05,near(y,x[ok],.001) if ok.any() else np.zeros(len(y),bool)); c=q['cymbal'][~near(q['cymbal'],y)]
        m=grade.regions_to_mask([(r['start'],r['end']) for r in T['regions'].get('drums_present',[])],len(s),60.); off=(~m).sum()/3600; f=(~m[np.minimum((h*60).astype(int),len(s)-1)]&~near(h,x)).sum()/off if off>.08 else np.nan
        g=grade.event_score(grade.rising_edges(np.nan_to_num(L[t]),60.),x,.1,ok); k=np.percentile(s[s>0],[25,50,75]); n=np.nan
        v=[100*a['f1'],100*a['found'],100*a['right'],100*st['f1'],100*near(c,h).mean() if len(c)>20 else n,f,100*g['f1'],g['offset_ms'],*(100*k)]; v=v if ok.any() else [n]*4+v[4:6]+[n]*2+v[8:]; A.append(v); print(t,' '.join('%5.1f'%w for w in v),len(h))
    print('mean',' '.join('%5.1f'%w for w in np.nanmean(A,0)))
