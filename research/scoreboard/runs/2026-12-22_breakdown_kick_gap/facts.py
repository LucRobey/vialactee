"""Numbers quoted in FINDINGS.md, open songs only: what the candidate says outside the breakdowns, and its edges. PY <this file>"""
import sys, json; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
def spans(e): 
    x=np.flatnonzero(np.diff(np.r_[0,e.astype(int),0])); return [(round(a/60,1),round(b/60,1)) for a,b in zip(x[::2],x[1::2])]
tot=[]
for i in range(1,21,2):
    t=f"{i:02d}"; r=np.load(OUT/"BreakdownAudioAnalyzer"/f"{t}.npz"); d=json.load(open(TRUTH/f"{t}.json",encoding="utf-8")); e=np.nan_to_num(r["breakdown"])>0; n=len(e)
    reg=[(q["start"],q["end"]) for q in d["regions"]["breakdown"]]; m=grade.regions_to_mask(reg,n,60.); s=grade.state_score(e,m,60.)
    kp=d["regions"]["kick_present"]; last=int(kp[-1]["end"]*60); k=np.nan_to_num(r["kick_present"])<=0; k&=np.cumsum(np.nan_to_num(r["kick"])>0)>3
    w=100*(e&~m).mean(); o=100*(e&~m)[last:].sum()/n; tot.append((w,o,100*(k&~m).mean()))
    print(t,"truth",[(round(a,1),round(b,1)) for a,b in reg],"candidate",spans(e),"| on %",round(100*s["when_on"],0) if reg else "-","off %",round(100*s["when_off"],0),"delay",round(s["edge_delay_s"],2),"| wrongly on, % of the song",round(w,1),"of which after the last kick",round(o,1),"| 'not kick_present'",round(tot[-1][2],1))
print("means",np.mean(tot,axis=0).round(1))
