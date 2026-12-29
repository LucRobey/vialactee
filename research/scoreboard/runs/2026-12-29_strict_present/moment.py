"""One moment of Where Is My Mind with its numbers: the longest stretch of singing that today's answer misses and the candidate finds."""
import numpy as np, research.experiments.models.StrictPresentAudioAnalyzer as Q; from explain import truth,SB
from tools.choreography_probe import load_audio_mono; from research.scoreboard.record import record_track
W=[]; old=Q.PresentWithEars._listen
def spy(self,dt):
    old(self,dt); L=.5*(self._ear.voice_level+self._strict.voice_level); W.append((self.score,float(self._strict.out[1]),L,(2*self.score+float(self._strict.out[1])+10*(L-.3))/3,self.on))
Q.PresentWithEars._listen=spy; x=[x for x in SB.TRACKS['tracks'] if x['id']=='04'][0]; record_track(load_audio_mono(str(SB.REPO/SB.TRACKS['audio_dir']/x['file'])),Q.StrictPresentAudioAnalyzer,0.0)
w=np.array(W,float); mk,ok=truth('04',len(w)); g=(w[:,4]>0)&(w[:,0]<=1.5)&mk&ok; e=np.flatnonzero(np.diff(np.r_[0,g.astype(int),0])).reshape(-1,2); a,b=max(e,key=lambda q:q[1]-q[0]); i=(a+b)//2; print('from %.1f to %.1f s; at %.1f s: s %.2f e %.2f L %.2f vote %.2f'%(a/60,b/60,i/60,*w[i,:4]))
