"""every beat production counts, whole open songs: z of the five clues, step, half, entry time in the song, position; look-ahead 5 and 0 -> barrec/<id>_<la>.npz"""
import sys,numpy as np; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
D=Path(__file__).parent/'barrec'
def one(a):
    t,la=a; import music.BarPositionSignal as M; from research.scoreboard.record import record_track; from research.scoreboard.scoreboard import TRACKS,REPO; from tools.choreography_probe import load_audio_mono
    B=M.BarPositionSignal; rows=[]; ahead=[]; oldb,oldf,oldm,olde=B._beat,B._features,B._move,B._evidence; st={}
    def feats(self,a_,h): st['a'],st['h']=a_,h; st['ok']=oldf(self,a_,h); return st['ok']
    def ev(self): olde(self); z=self._z; f=self._feat; st['z'].append([st['a'],*(z[i].z(f[i]) for i in range(4)),self._nz.z(self._notes) if self._notes>=0 else np.nan])
    def mv(S,tmp,step): st['step']=step; oldm(S,tmp,step)
    def beat(self,now,ah):
        st.update(z=[],step=-1); last=self._last; st['first']=None; oldb(self,now,ah); a_=self.beat_entry; h=self.interval; here=[r for r in st['z'] if r[0]==a_][:1]; rows.append([self._t[a_%self._cap] if a_<self._n else (now+ah-self.lookahead_seconds),now+ah,h,st['step'],self.half,self._pos,*(here[0][1:] if here else [np.nan]*5)]); ahead.append(len([r for r in st['z'] if r[0]!=a_]))
    B._beat,B._features,B._move,B._evidence=beat,feats,staticmethod(mv),ev
    f=next(x['file'] for x in TRACKS['tracks'] if x['id']==t); r=record_track(load_audio_mono(str(REPO/TRACKS['audio_dir']/f)),lookahead=la); np.savez(D/f'{t}_{int(la)}.npz',rows=np.array(rows,float),ahead=ahead,pos=r['bar_position'])
if __name__=='__main__':
    D.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as e: list(e.map(one,[(f'{i:02d}',la) for i in range(1,21,2) for la in(5.,0.)]))
