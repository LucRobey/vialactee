"""per-beat features of the analyser's own beats, for every song -> beatfeat/<song>.npz"""
import sys,json,numpy as np; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).parent/'beatfeat'
def one(j):
    q=D/(Path(j).stem+'.npz')
    if q.exists(): return
    from music.BarPositionSignal import BarPositionSignal as B; from research.scoreboard.record import record_track; from research.analyzer_trials.common import load_audio; import music.BarPositionSignal as M
    rows=[]; old=B._beat
    def beat(self,now,ahead):
        old(self,now,ahead); a=self._speaker_entry(now)+int(round(ahead*60)); m=min(self._ngaps,8); h=int(min(60,max(12,np.median(self._gaps[:m]) if m else 30))); ok=self._features(a,h); rows.append([now+ahead,h,ok,*self._feat,self._notes,self.half,self._pos])
    B._beat=beat
    try:
        d=json.loads(Path(j).read_text(encoding='utf-8')); y,_=load_audio(d['file'],sr=44100,mono=True); y=y[0][:44100*150]; r=record_track(y); np.savez(q,rows=np.array(rows,float),bpm=r['bpm'][::60])
    except Exception as e: print(j,repr(e)[:200],flush=True)
    finally: B._beat=old
if __name__=='__main__':
    D.mkdir(exist_ok=True); F=sorted(map(str,(Path(__file__).parent/'meters').glob('*.json')))
    with ProcessPoolExecutor(5) as e: list(e.map(one,F))
