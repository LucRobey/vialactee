"""After the check, run frozen: the simple stand-in on the five check songs, and why Pumped Up Kicks is missed. PY <this file>"""
import sys, json; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
S=[];W=[]
for i in range(2,21,2):
    t=f"{i:02d}"; r=np.load(OUT/"BreakdownAudioAnalyzer"/f"{t}.npz"); d=json.load(open(TRUTH/f"{t}.json",encoding="utf-8")); e=np.nan_to_num(r["breakdown"])>0
    reg=[(q["start"],q["end"]) for q in d["regions"]["breakdown"]]; m=grade.regions_to_mask(reg,len(e),60.); k=(np.nan_to_num(r["kick_present"])<=0)&(np.cumsum(np.nan_to_num(r["kick"])>0)>3)
    W.append((100*(e&~m).mean(),100*(k&~m).mean()))
    if reg: S.append((100*grade.state_score(e,m,60.)["balanced"],100*grade.state_score(k,m,60.)["balanced"])); print(t,"candidate, stand-in",np.round(S[-1],1))
print("mean",np.mean(S,axis=0).round(1),"wrongly on, % of the song",np.mean(W,axis=0).round(1))
r=np.load(OUT/"BreakdownAudioAnalyzer"/"08.npz"); k=np.flatnonzero(np.nan_to_num(r["kick"])>0)/60.; c=np.load(TRUTH/"08.curves.npz")
q=(k>192)&(k<206.8); print("Pumped Up Kicks 192-207 s: kicks heard",q.sum(),"strength",np.round(np.nan_to_num(r["kick"])[(k[q]*60).round().astype(int)].mean(),2),"song",np.round(np.nan_to_num(r["kick"])[(k*60).round().astype(int)].mean(),2),"times",np.round(k[q],2)[:12])
for a,b in ((176,191),(192.5,206),(208,222)): x=slice(int(a*20),int(b*20)); print(a,b,{n:round(float(np.percentile(c[n][x],95)),1) for n in ("kick_db","stem_drums_db","stem_bass_db","loud_db","sub_db")})
