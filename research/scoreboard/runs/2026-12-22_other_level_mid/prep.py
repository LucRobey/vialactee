"""Records, for the open songs, at 60 Hz: the 32 bands and the 12 notes as the front end gives them, and both levels of the other
instruments (20 Hz), with the drums, bass and voice levels to explain the errors.  PY <this file>, from the repository root"""
import sys; sys.path.insert(0,'.')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
def job(t):
    from research.scoreboard.scoreboard import TRACKS,REPO
    from tools.choreography_probe import load_audio_mono
    from music.AudioIngestion import AudioIngestion
    ing=AudioIngestion({}); y=load_audio_mono(str(REPO/TRACKS['audio_dir']/next(x['file'] for x in TRACKS['tracks'] if x['id']==t)))
    n=len(y)//735; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); M=ing.multiband_weight_matrix.T*150/4; C=ing.chroma_matrix.T*150/4
    B=np.empty((n,32),np.float32); H=np.empty((n,12),np.float32); Q=np.empty((n,32),np.float32); K=np.empty((n,1),np.float32)
    E=(ing.multiband_weight_matrix>0).T.astype(float)
    for a in range(0,n,512):
        i=np.arange(a,min(n,a+512))[:,None]*735+np.arange(4096); X=np.abs(np.fft.rfft(yp[i]*ing.hanning_window,axis=1)); s=slice(a,a+len(i))
        B[s]=X@M; H[s]=X@C; Q[s]=(X**2)@E          # Q: energy of each band, what the front end does not keep
    c=np.load(f'research/truth/tracks/{t}.curves.npz'); o={'B':B,'H':H,'Q':Q,'mix':c['loud_db']}
    for k in ('stem_other_db','stem_other_db_2','other_agree','stem_vocals_db','stem_drums_db','stem_bass_db'): o[k]=c[k]
    np.savez(f'research/scoreboard/output/other/{t}.npz',**o)
if __name__=='__main__':
    import os; os.makedirs('research/scoreboard/output/other',exist_ok=True)
    with ProcessPoolExecutor(5) as p: list(p.map(job,[f'{i:02d}' for i in range(1,21,2)]))
