"""Numbers quoted in FINDINGS.md, after the check: candidate, band_mid and the second tool per song, the lag, and whether the voice is
heard: mean of other_level where the voice is loud and the others are not, against where the others are loud.  PY <this file>"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
for name,ids in (("open",range(1,21,2)),("check",range(2,21,2))):
    rows=[]
    for i in ids:
        t=f"{i:02d}"; r=np.load(OUT/"OtherLevelAudioAnalyzer"/f"{t}.npz"); c=np.load(TRUTH/f"{t}.curves.npz"); a=c["other_agree"]>.5; loud=c["loud_db"]>-50
        g=lambda x:grade.follow_score(x,60.,c["stem_other_db"],20.,a)
        q=g(r["other_level"]); v=[100*q["corr"],100*g(r["band_mid"])["corr"],100*g(np.repeat(c["stem_other_db_2"],3))["corr"]]
        x=np.nan_to_num(r["other_level"][::3]); n=min(len(x),len(a)); x=x[:n]; o,z,k=c["stem_other_db"][:n],c["stem_vocals_db"][:n],a[:n]&loud[:n]
        alone=k&(z>o+10); inst=k&(o>z+10); m=lambda s:round(float(x[s].mean()),2) if s.sum()>40 else None
        print(name,t,"agree %",round(100*a[loud].mean()),"candidate, band_mid, second tool",np.round(v,1),"lag ms",q["lag_ms"],"| voice 10 dB over: s",round(alone.sum()/20),"reads",m(alone),"| instruments 10 dB over: s",round(inst.sum()/20),"reads",m(inst))
        rows.append(v)
    print(name,"mean of",len(rows),"songs",np.mean(rows,0).round(1))
