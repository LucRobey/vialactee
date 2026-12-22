"""Numbers quoted in FINDINGS.md: candidate, band_bass and the second tool per song, and the lag.  PY <this file>"""
import sys, json; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
for name,ids in (("open",range(1,21,2)),("check",range(2,21,2))):
    rows=[]
    for i in ids:
        t=f"{i:02d}"; r=np.load(OUT/"BassLevelAudioAnalyzer"/f"{t}.npz"); c=np.load(TRUTH/f"{t}.curves.npz"); a=c["bass_agree"]>.5; share=a[c["loud_db"]>-50].mean()
        g=lambda x:grade.follow_score(x,60.,c["stem_bass_db"],20.,a)
        q=g(r["bass_level"]); v=[100*q["corr"],100*g(r["band_bass"])["corr"],100*g(np.repeat(c["stem_bass_db_2"],3))["corr"]]
        print(name,t,"agree %",round(100*share),"candidate, band_bass, second tool",np.round(v,1),"lag ms",q["lag_ms"])
        if share>=.25: rows.append(v)
    print(name,"mean of",len(rows),"songs",np.mean(rows,0).round(1))
