"""The simple matching (simple.py of the first run: mean 0.5 s, no lead, the best of its settings) on the check songs, in real time and with its answer moved 0.3 s earlier as the candidate's is under the look-ahead."""
import sys,json; from pathlib import Path
R=Path(__file__).resolve().parents[1]/'2026-12-27_chord_net'; sys.path[:0]=[str(R),str(R.parents[2]/'analyzer_trials')]
from learn import *; from chords_by_notes import patterns; from chord_songs import see; from common import load_audio; from research.scoreboard.scoreboard import TRACKS
T=np.roll(patterns().reshape(2,12,12),0,2).reshape(24,12); r=[]
def notes(X,w=.5):
    x=np.expm1(X.astype(float)); q=np.exp(-.05/w); x=lfilter([1-q],[1,-q],x,axis=0); x=np.log1p(20*x/(x.max(1,keepdims=True)+1e-9)); f=lambda a,b:x[:,a:b].reshape(len(x),-1,12).sum(1); u=lambda v:(v-v.min(1,keepdims=True))/(np.linalg.norm(v-v.min(1,keepdims=True),axis=1,keepdims=True)+1e-9); hi,lo=u(f(24,72)),u(f(0,24)); return np.c_[hi@T.T+.35*np.c_[lo,lo],np.full(len(x),.5)]
for t in TRACKS['tracks']:
    if int(t['id'])%2: continue
    y,_=load_audio(str(REPO/TRACKS['audio_dir']/t['file']),sr=44100); e=notes(see(y[:2].mean(0))).argmax(1); n=len(e); a=spread(json.loads((REPO/f"research/truth/tracks/{t['id']}.json").read_text(encoding='utf-8'))['chords']['items'],n)[:n]; ok=a==second(t['id'],n)[:n]; s=np.r_[e[6:],np.full(6,e[-1])]; r.append((100*(e==a)[ok].mean(),100*(s==a)[ok].mean()))
print('simple matching, check songs: real time %.1f, moved 0.3 s earlier %.1f |'%tuple(np.mean(r,0)),' '.join('%.0f'%x[1] for x in r))
