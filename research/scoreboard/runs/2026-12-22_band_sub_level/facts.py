"""Numbers quoted in FINDINGS.md (open songs only): stand-ins, how separate deep and bass are, a worked moment, leakage."""
import sys; from pathlib import Path
REPO=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(REPO))
import numpy as np
from research.scoreboard import grade
from research.scoreboard.scoreboard import TRUTH,OUT
ids=[f"{i:02d}" for i in range(1,21,2)]
sb,b0,cc,sil=[],[],[],[]
for t in ids:
    c=np.load(TRUTH/f"{t}.curves.npz"); r=np.load(OUT/"SubLevelAudioAnalyzer"/f"{t}.npz"); ok=c["loud_db"]>-50
    g=lambda e:100*grade.follow_score(e,60.,c["sub_db"],20.,ok)["corr"]
    sb.append(g(r["band_bass"])); b0.append(g(10*np.log10(r["cand_bands"][:,0].astype(float)+1e-6)))
    cc.append(100*np.corrcoef(c["sub_db"][ok],c["bass_db"][ok])[0,1])
    res=grade.follow_score(r["band_sub"],60.,c["sub_db"],20.,ok); sil.append(res["lag_ms"])
print("band_bass read as band_sub, mean",round(np.mean(sb),1),"| lowest of 16 bands, mean",round(np.mean(b0),1),[round(x) for x in b0])
print("truth: sub against bass, correlation",[round(x) for x in cc],"mean",round(np.mean(cc),1)); print("lag ms",sil)
t="19"; c=np.load(TRUTH/f"{t}.curves.npz"); r=np.load(OUT/"SubLevelAudioAnalyzer"/f"{t}.npz")
k=20; n=len(c["sub_db"])//k; s=c["sub_db"][:n*k].reshape(n,k).mean(1); b=c["bass_db"][:n*k].reshape(n,k).mean(1); l=c["loud_db"][:n*k].reshape(n,k).mean(1)
q=np.where((l>-30)&(s<-50))[0]; q2=np.where(s>-16)[0]
print("Plastic People seconds loud without deep:",len(q),q[:40]); print("deep:",len(q2),q2[:10])
for a in list(q[len(q)//2:len(q)//2+1])+list(q2[len(q2)//2:len(q2)//2+1]):
    f=slice(a*60,a*60+60); print("second",a,"truth sub/bass/loud dB",s[a].round(1),b[a].round(1),l[a].round(1),"slots sub/bass/loudness",*[round(float(np.nanmean(r[x][f])),2) for x in ("band_sub","band_bass","loudness")])
from research.experiments.models.SubLevelAudioAnalyzer import SubLevel
class I: buffer_size=4096; sample_rate=44100; hanning_window=np.hanning(4096)
i=I(); i.process_raw_audio=lambda a:None; m=SubLevel(i,0.0)
for f in (30,40,50,60,65,70,80,100,150):
    x=0.3*np.sin(2*np.pi*f*np.arange(4096)/44100); i.process_raw_audio(x); print(f"tone {f} Hz at -13.5 dB -> band_sub {m._level:.2f} = {m._level*50-60:.1f} dB")
import time; t0=time.perf_counter(); [m.hear(x) for _ in range(5000)]; print("cost us",(time.perf_counter()-t0)/5000*1e6)
