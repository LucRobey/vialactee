"""All the climbs of the songs together, as the real analyser hears them, with and without the look-ahead, and by chance (moved in time). facts.py open|check"""
import json,sys; import numpy as np; from research.scoreboard import grade; from research.experiments.models.RiserClimbAudioAnalyzer import LAG_S
def total(shift):
    f=n=z=0;mins=0;late=[];rows=[]
    for i in (range(1,21,2) if sys.argv[1]=='open' else range(2,21,2)):
        t=f'{i:02d}'; T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); e=np.nan_to_num(np.load(f'research/scoreboard/output/RiserClimbAudioAnalyzer/{t}.npz')['riser'].astype(float))>0; e=np.roll(e,int(shift*60)) if shift else e
        s=grade.climb_score(e,T['regions']['riser'],60.); f+=s['n_found'];n+=s['n_truth'];z+=s['n_false'];mins+=len(e)/3600;late.append(s['heard_after_s']);rows.append(f"{t} {s['n_found']}/{s['n_truth']} false {s['n_false']} answers {s['n_est']}")
    p,r=f/max(1,f+z),f/n; return 200*p*r/max(1e-9,p+r),f,n,z,mins,np.nanmedian(late),rows
a=total(0); print('F1 %.0f: %d of %d found, %d false alarms in %.0f minutes, heard %.1f s after the start'%a[:6]); print(' | '.join(a[6]))
b=total(LAG_S); print('with live sound (%.1f s later): F1 %.0f: %d of %d, %d false'%(LAG_S,*b[:4])); print('by chance (moved by 20 to 115 s): F1 %.0f'%np.mean([total(s)[0] for s in (20,45,75,115)]))
