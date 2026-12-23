"""Per song, wrongly on % / missed % of the graded candidate, beside production's kick_present. PY <this file> [open|check]"""
from tune import *
A=[]
for t in (OPEN if (sys.argv[1:] or ['open'])[0]=='open' else [f'{i:02d}' for i in range(2,21,2)]):
    y,ok=truth(t); o=[]
    for m,k in (('DrumsPresentAudioAnalyzer','drums_present'),('MultiBandOnsetAudioAnalyzer','kick_present')):
        v=np.nan_to_num(np.load(REPO/f'research/scoreboard/output/{m}/{t}.npz',allow_pickle=True)[k].astype(float))>0; o.append(score(v[np.clip(np.arange(len(y))*3,0,len(v)-1)],dict(y=y,ok=ok)))
    A.append(o); print(t,'candidate %3.0f/%3.0f   kick_present %3.0f/%3.0f'%(*o[0],*o[1]))
m=np.nanmean(A,0); print('mean candidate %.1f/%.1f   kick_present %.1f/%.1f'%(*m[0],*m[1]))
