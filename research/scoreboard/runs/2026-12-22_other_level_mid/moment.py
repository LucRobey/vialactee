"""One moment worked through (Come Together, open) and the split by share of voice, all songs.  PY <this file>"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
d=np.load(REPO/'research/scoreboard/output/other/03.npz'); P=d['B'].astype(float)[:,2:12]**2
S=P.sum(1); L=np.stack([P[i-8:i+1].min(0).sum() if i>=8 else 0 for i in range(len(P))]); r=np.load(OUT/'OtherLevelAudioAnalyzer'/'03.npz')['other_level']
c=np.load(TRUTH/'03.curves.npz')
seg=slice(40*60,60*60); k=40*60+int(np.argmax(S[seg]/(L[seg]+1))); 
for j in (k-12,k,k+12): print(f't={j/60:.2f}s now {10*np.log10(S[j]+1):.1f} dB, held {10*np.log10(L[j]+1):.1f} dB, slot {r[j]:.2f}, truth other {c["stem_other_db"][j//3]:.1f} drums {c["stem_drums_db"][j//3]:.1f}')
v,n=[],[]
for i in range(1,21):
    t=f'{i:02d}'; c=np.load(TRUTH/f'{t}.curves.npz'); a=c['other_agree']>.5; s=100*grade.follow_score(np.load(OUT/'OtherLevelAudioAnalyzer'/f'{t}.npz')['other_level'],60.,c['stem_other_db'],20.,a)['corr']
    loud=c['loud_db']>-50; share=float((c['stem_vocals_db'][loud]>c['stem_other_db'][loud]-10).mean()); print(t,'voice within 10 dB of the others:',round(100*share),'% of the time, score',round(s,1)); (v if share>.3 else n).append(s)
print('voice over 30% of the time:',len(v),'songs, mean',np.mean(v).round(1),'| less:',len(n),'songs, mean',np.mean(n).round(1))
