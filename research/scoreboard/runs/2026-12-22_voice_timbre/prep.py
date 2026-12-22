"""Records, for the ten open songs, what could tell a voice from an instrument, 60 times a second, from the last 4096 samples only.
PY research/scoreboard/runs/2026-12-22_voice_timbre/prep.py   (from the repository root). Output: research/scoreboard/output/voice/<id>.npz (not committed)

Pitch movement. In each spectrum the peaks between 200 and 4000 Hz are found and placed finely (parabola through three dB values).
Each peak is linked with the nearest peak LINK ticks later, if within 80 cents. m = its shift in cents, e = its power.
  move   = sum e * |m| / sum e          mean shift, all linked peaks
  slide  = sum e [|m| > 12] / sum e      share of the power that slides
  common = |sum e*m| / sum e|m|          1 when every peak slides the same way: the harmonics of one voice do
  lost   = share of the peaks' power with no partner
Shape: 13 cepstral values (MFCC) of the 32 bands. Peakiness: peaks' power / all power, 200-4000 Hz."""
import sys; sys.path.insert(0,'.')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.fft import dct
HZ=44100/4096; LO,HI=int(200/HZ),int(4000/HZ); LINKS=(3,6)
def peaks(L):
    i=np.flatnonzero((L[1:-1]>L[:-2])&(L[1:-1]>=L[2:]))+1; i=i[(i>=LO)&(i<HI)]
    if not len(i): return i.astype(float),i.astype(float)
    i=i[L[i]>L[LO:HI].max()-40]; a,b,c=L[i-1],L[i],L[i+1]; d=.5*(a-c)/(a-2*b+c-1e-9)
    return (i+d)*HZ,10**((b-.25*(a-c)*d)/10)
def job(t):
    from research.scoreboard.scoreboard import TRACKS,REPO
    from tools.choreography_probe import load_audio_mono
    from music.AudioIngestion import AudioIngestion
    ing=AudioIngestion({}); y=load_audio_mono(str(REPO/TRACKS['audio_dir']/next(x['file'] for x in TRACKS['tracks'] if x['id']==t)))
    n=len(y)//735; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); M=ing.multiband_weight_matrix.T*150/4; w=np.hanning(4096)
    B=np.empty((n,32),np.float32); V={k:np.zeros((n,4),np.float32) for k in LINKS}; pk=np.zeros(n,np.float32); past=[]
    for a in range(0,n,512):
        i=np.arange(a,min(n,a+512))[:,None]*735+np.arange(4096); X=np.abs(np.fft.rfft(yp[i]*w,axis=1)); B[a:a+len(i)]=X@M; L=20*np.log10(X[:,:HI+3]+1e-6); E=(X[:,LO:HI]**2).sum(1)
        for j in range(len(i)):
            f,e=peaks(L[j]); past.append((f,e)); q=a+j; pk[q]=e.sum()/(E[j]+1e-9)
            for k in LINKS:
                if len(past)<=k or not len(f) or not len(past[-1-k][0]): continue
                g,h=past[-1-k]; z=np.searchsorted(g,f); z0=np.clip(z-1,0,len(g)-1); z1=np.clip(z,0,len(g)-1); near=np.where(np.abs(g[z0]-f)<np.abs(g[z1]-f),z0,z1)
                m=1200*np.log2(f/g[near]); ok=np.abs(m)<80; p=np.minimum(e,h[near]); s=p[ok].sum()+1e-9; mm=m[ok]; pp=p[ok]
                V[k][q]=((pp*np.abs(mm)).sum()/s,pp[np.abs(mm)>12].sum()/s,abs((pp*mm).sum())/((pp*np.abs(mm)).sum()+1e-9),e[~ok].sum()/(e.sum()+1e-9))
        past=past[-8:]
    c=np.load(f'research/truth/tracks/{t}.curves.npz'); o={'B':B,'mfcc':dct(np.log(B+1),axis=1,norm='ortho')[:,:13],'peaky':pk}
    for k in LINKS: o[f'pitch{k}']=V[k]
    for k in ('loud_db','stem_other_db','other_agree','stem_vocals_db','stem_vocals_db_2','vocals_agree','stem_drums_db'): o[k]=c[k]
    np.savez(f'research/scoreboard/output/voice/{t}.npz',**o)
if __name__=='__main__':
    with ProcessPoolExecutor(5) as p: list(p.map(job,[f'{i:02d}' for i in range(1,21,2)]))
