"""Numbers quoted in FINDINGS.md: a worked moment (open song 01), delay, share of the time on. PY <this file>"""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
lags=[]
for i in range(1,21,2):
    t=f"{i:02d}"; c=np.load(TRUTH/f"{t}.curves.npz"); r=np.load(OUT/"DrumsLevelAudioAnalyzer"/f"{t}.npz"); ok=(c["loud_db"]>-50)&(c["drums_agree"]>.5)
    lags.append(grade.follow_score(r["drums_level"],60.,c["stem_drums_db"],20.,ok)["lag_ms"])
print("lag ms",lags)
d=np.load(REPO/"research/scoreboard/output/drums/01.npz"); r=np.load(OUT/"DrumsLevelAudioAnalyzer"/"01.npz"); P=d["B"].astype(float)**2; w=np.arange(1,33.)**-.5
v=0.; V=[]; rs=[]
for k in range(2,len(P)):
    rise=(np.maximum(P[k]-P[k-2],0)*w).sum(); v=max(10*np.log10(rise+1),v-55/60); V.append(v); rs.append(rise)
V=np.r_[0,0,V]; rs=np.r_[0,0,rs]
k=int(np.argmax(rs[60*100:60*101]))+6000
for j in (k-3,k,k+6,k+12): print("t",round(j/60,3),"rise",f"{rs[j]:.3g}","dB",round(10*np.log10(rs[j]+1),1),"held",round(V[j],1),"level",round(float(np.clip((V[j]-50)/25,0,1)),2),"graded slot",r["drums_level"][j])
