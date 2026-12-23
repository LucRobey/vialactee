"""The live candidate on a real song: same scores as the network that was trained (offline features, torch), and what a tick costs."""
import sys,time,types; from pathlib import Path
H=Path(__file__).resolve().parent; REPO=H.parents[3]; sys.path[:0]=[str(REPO),str(REPO/'research/analyzer_trials')]
import numpy as np
from common import load_audio
from music.AudioIngestion import AudioIngestion
from music.VocalPresentSignal import VocalPresentSignal
from research.experiments.models.VocalPresentFineAudioAnalyzer import VocalPresentFine
from research.scoreboard.scoreboard import TRACKS
f=next(x['file'] for x in TRACKS['tracks'] if x['id']=='09'); y,_=load_audio(str(REPO/TRACKS['audio_dir']/f),sr=44100); y=np.concatenate([np.zeros(2048),y[:2].mean(0),np.zeros(4096)])
def play(C,n):
    ing=AudioIngestion({}); v=C(ing,0.); r=types.SimpleNamespace(loudness=1.,vocal_present=None); s=[]; t=[]
    for k in range(n):
        a=time.perf_counter(); ing.process_raw_audio(y[k*735:k*735+4096]); v.update(k/60,1/60,r); t.append(time.perf_counter()-a)
        if k%3==2: s.append((getattr(v,'fine_score',0),v.score))
    return np.array(s),np.array(t)*1e6
n=6000; s,t=play(VocalPresentFine,n); o=np.load(REPO/'research/scoreboard/output/voice/fine_final_09.npz')['s'][:len(s)]
print('largest difference of the fine score, live / trained: %.2g'%np.abs(s[:,0]-o).max()); _,u=play(VocalPresentSignal,n)
print('front end and vocal_present, microseconds a tick: candidate mean %.0f, worst of 100 %.0f | production mean %.0f, worst of 100 %.0f'%(t.mean(),np.percentile(t,99),u.mean(),np.percentile(u,99)))
