"""Records, for the open songs: 32 bands at 60 Hz and both levels of the bass, voice and other stems at 20 Hz."""
import sys,json; sys.path.insert(0,'.')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from research.truth.measures import *
from research.truth.measures import stem_presence
def job(t):
    from research.scoreboard.scoreboard import TRACKS,REPO
    from tools.choreography_probe import load_audio_mono
    from music.AudioIngestion import AudioIngestion
    ing=AudioIngestion({}); y=load_audio_mono(str(REPO/TRACKS['audio_dir']/next(x['file'] for x in TRACKS['tracks'] if x['id']==t)))
    n=len(y)//735; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); M=ing.multiband_weight_matrix.T*150/4
    B=np.empty((n,32),np.float32)
    for a in range(0,n,512):
        i=np.arange(a,min(n,a+512))[:,None]*735+np.arange(4096); B[a:a+len(i)]=np.abs(np.fft.rfft(yp[i]*ing.hanning_window,axis=1))@M
    c=np.load(f'research/truth/tracks/{t}.curves.npz'); mix=c['loud_db']; m=len(mix); o={'B':B,'mix':mix}
    for q in ('bass','vocals','other'):
        for k in (f'stem_{q}_db',f'stem_{q}_db_2',f'{q}_agree'): o[k]=c[k]
    F=np.empty((n,60),np.float32)          # power of FFT bins 0..59 (10.8 Hz apart): what a finer look at the low end could give
    for a in range(0,n,512):
        i=np.arange(a,min(n,a+512))[:,None]*735+np.arange(4096); F[a:a+len(i)]=np.abs(np.fft.rfft(yp[i]*ing.hanning_window,axis=1))[:,:60]**2
    o['F']=F
    np.savez(f'research/scoreboard/output/bass/{t}.npz',**o)
if __name__=='__main__':
    with ProcessPoolExecutor(5) as p: list(p.map(job,[f'{i:02d}' for i in range(1,21,2)]))
