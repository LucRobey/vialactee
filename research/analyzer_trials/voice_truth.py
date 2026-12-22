"""When does someone sing? What two separation tools say (Demucs, Open-Unmix), per song: both yes, both no, or they disagree.
Same rule as regions.vocal_present for each tool (level against the mix, stretches of 1 value in 20 a second, short gaps bridged).
Changes no file. PY research/analyzer_trials/voice_truth.py [threshold in dB under the mix]"""
import sys, json; from pathlib import Path
REPO=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(REPO))
import numpy as np
from research.truth import measures as M
def masks(t,rel=None):
    c=np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); mix=c['loud_db']; o=[]
    for k in ('stem_vocals_db','stem_vocals_db_2'):
        m=np.zeros(len(mix),bool)
        for u,v in M.regions(M.stem_presence(c[k],mix,rel or M.STEM_REL_DB.get('vocals',18.)),min_s=M.STEM_MIN_S,bridge_s=M.STEM_BRIDGE_S): m[int(round(u*20)):int(round(v*20))]=True
        o.append(m)
    return o[0],o[1],mix>M.SILENCE_DB,c
def spans(m,least):
    e=np.flatnonzero(np.diff(np.r_[0,m.astype(int),0])); return [(round(a/20,1),round(b/20,1)) for a,b in zip(e[::2],e[1::2]) if b-a>=least*20]
if __name__=='__main__':
    rel=float(sys.argv[1]) if len(sys.argv)>1 else None; print('rule',{k:getattr(M,k) for k in ('STEM_REL_DB','STEM_HYST_DB','STEM_FLOOR_DB','STEM_MIN_S','STEM_BRIDGE_S')})
    names={x['id']:x.get('title',x['file'])[:26] for x in json.load(open(REPO/'research/scoreboard/../truth/tracks.json',encoding='utf-8'))['tracks']} if (REPO/'research/truth/tracks.json').exists() else {}
    for i in range(1,21):
        t=f'{i:02d}'; a,b,ok,c=masks(t,rel); n=ok.sum(); l=json.load(open(REPO/f'research/truth/tracks/{t}.json',encoding='utf-8')); nm=str(l.get('title') or l.get('file') or l.get('track',''))[:24]
        print(t,f'{nm:24s} yes {100*(a&b&ok).sum()/n:3.0f}%  no {100*(~a&~b&ok).sum()/n:3.0f}%  Demucs only {100*(a&~b&ok).sum()/n:3.0f}%  Open-Unmix only {100*(~a&b&ok).sum()/n:3.0f}% | longest doubtful',sorted(spans((a^b)&ok,2),key=lambda s:s[0]-s[1])[:4])
