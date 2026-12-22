"""After the check: per song, both levels, the plain level of the middle bands (no voice detection), the first other_level run, the second tool, the lag,
and what vocal_level reads with and without a voice.  PY <this file>"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from sklearn.metrics import roc_auc_score
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
for name,ids in (("open",range(1,21,2)),("check",range(2,21,2))):
    rows=[]
    for i in ids:
        t=f"{i:02d}"; r=np.load(OUT/"VoiceTimbreAudioAnalyzer"/f"{t}.npz"); old=np.load(OUT/"OtherLevelAudioAnalyzer"/f"{t}.npz"); c=np.load(TRUTH/f"{t}.curves.npz"); loud=c["loud_db"]>-50
        av,ao=c["vocals_agree"]>.5,c["other_agree"]>.5; f=lambda x,q,a:grade.follow_score(x,60.,c[f"stem_{q}_db"],20.,a); V=f(r["vocal_level"],"vocals",av); O=f(r["other_level"],"other",ao)
        v=[100*V["corr"],100*f(old["other_level"],"vocals",av)["corr"],100*f(r["band_mid"],"vocals",av)["corr"],100*f(np.repeat(c["stem_vocals_db_2"],3),"vocals",av)["corr"],100*O["corr"],100*f(old["other_level"],"other",ao)["corr"]]
        x=np.nan_to_num(r["vocal_level"][::3]); n=min(len(x),len(av)); x=x[:n]; vo,ot=c["stem_vocals_db"][:n],c["stem_other_db"][:n]; k=(av&loud)[:n]; on=k&(vo>ot-6)&(vo>-40); off=k&(vo<-55); m=lambda s:round(float(x[s].mean()),2) if s.sum()>40 else None
        print(name,t,"agree %",round(100*av[loud].mean()),"| voice: now, held middle, band_mid, second tool",np.round(v[:4],1),"lag",V["lag_ms"],"| others: now, first run",np.round(v[4:],1),"lag",O["lag_ms"],"| vocal_level with voice",m(on),"without",m(off)); rows.append(v)
    print(name,"means",np.mean(rows,0).round(1))
