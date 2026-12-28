"""The real analyser: correlation (as graded), without the 20 s rule, delay left; real time: the delay with no look-ahead (LAG_S added); mean reading where no tool hears a voice / where both do; share of the no-voice time over 0.3; `vocal_present` x loudness on the same song. facts.py open|check"""
from learn import *; ids=OPEN if sys.argv[1]=='open' else [f'{i:02d}' for i in range(2,21,2)]; q=[]; import json
P=REPO/'research/scoreboard/output'
for t in ids:
    r=np.load(P/f'VocalLevelNetAudioAnalyzer/{t}.npz'); d=lambda x:x[:len(x)//3*3].reshape(-1,3).mean(1); e=d(np.nan_to_num(r['vocal_level'])); s=score(e,t); b=score(d(np.nan_to_num(r['vocal_present'].astype(float))*np.nan_to_num(r['loudness'])),t); z=np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); n=min(len(e),len(z['loud_db'])); no=((z['loud_db']>-50)&(z['stem_vocals_db']<-50)&(z['stem_vocals_db_2']<-47))[:n]
    sung=sum(x['end']-x['start'] for x in json.loads((REPO/f'research/truth/tracks/{t}.json').read_text(encoding='utf-8'))['regions'].get('vocal_present',[]))>=20
    q.append([s[0] if sung else np.nan,s[0],s[1] if sung else np.nan,s[2],s[3],100*(e[:n][no]>.3).mean() if no.sum()>200 else np.nan,b[0] if sung else np.nan]); print(t,'graded %.0f | without the rule %.0f | late %.0f ms | reads without a voice %.0f, with %.0f | over 0.3 without a voice %.0f%% | vocal_present x loudness %.0f'%tuple(q[-1]))
print('mean graded %.1f | without the rule %.1f | late %.0f ms | reads without a voice %.0f, with %.0f | over 0.3 without a voice %.0f%% | vocal_present x loudness %.1f'%tuple(np.nanmean(q,0)))
