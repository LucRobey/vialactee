"""bar_position with live sound (no look-ahead), today and candidate; same grading as the scoreboard. live.py open|check"""
import sys,json; from pathlib import Path; sys.path.insert(0,str(Path.cwd()))
import numpy as np; from concurrent.futures import ProcessPoolExecutor; from research.scoreboard.scoreboard import TRACKS,REPO,SPEC,grade_signal
ids=[f'{i:02d}' for i in (range(1,21,2) if sys.argv[1]=='open' else range(2,21,2))]
def one(a):
    t,name=a; from tools.choreography_probe import load_audio_mono; from research.benchmarks.run_benchmark import load_model_class; from research.scoreboard.record import record_track
    f=next(x['file'] for x in TRACKS['tracks'] if x['id']==t); r=record_track(load_audio_mono(str(REPO/TRACKS['audio_dir']/f)),load_model_class(name,str(REPO)),0.0); T=json.loads((REPO/f'research/truth/tracks/{t}.json').read_text(encoding='utf-8')); z=np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); C={k:z[k] for k in z.files}
    return [100*grade_signal(next(s for s in SPEC['signals'] if s['name']==k),r[k],T,C,60.)['checked'] for k in('bar_position','beat')]
if __name__=='__main__':
    print('song   '+' '.join(f'{t:>4}' for t in ids)+'  mean')
    with ProcessPoolExecutor(5) as e:
        for n in('MultiBandOnsetAudioAnalyzer','BarLiveAudioAnalyzer'):
            V=np.array(list(e.map(one,[(t,n) for t in ids])),float)
            for j,k in enumerate(('bar_position','beat')): print(n[:9],k[:4],' '.join('%4.0f'%v for v in V[:,j]),' %.1f'%np.nanmean(V[:,j]),flush=True)
