"""The learning songs seen with finer notes than the 32 bands, 20 times a second: ln(band value + 1), mean of 3 ticks, from the same spectrum (4096 samples) as the live front end.
  mel96: 96 mel bands from 80 to 10000 Hz        note: 108 bands of a quarter tone from 180 to 4070 Hz, then 12 wide ones up to 12000 Hz
Same extracts as voice_songs.py (x..), whole songs for the ten open songs and Jamendo (j..), backing tracks of the open songs (b..).
Writes output/fine/<id>.npz (not committed). PY research/analyzer_trials/fine_songs.py"""
import sys; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np
OUT=HERE/'output'/'fine'; SR=44100; F=np.arange(2049)*SR/4096
def tri(p):
    """Triangles on the edges p (Hz), each at least one frequency of the spectrum wide, area 1."""
    M=np.zeros((len(p)-2,2049))
    for i in range(len(p)-2):
        a,b,c=p[i],p[i+1],p[i+2]; a,c=min(a,b-SR/4096),max(c,b+SR/4096); M[i]=np.maximum(0,np.minimum((F-a)/(b-a),(c-F)/(c-b))); M[i]/=M[i].sum()
    return M
mel=lambda f:2595*np.log10(1+f/700); hz=lambda m:700*(10**(m/2595)-1)
BANKS={'mel96':tri(hz(np.linspace(mel(80),mel(10000),98))),'note':np.concatenate([tri(180*2**(np.arange(110)/24)),tri(4070*(12000/4070)**(np.arange(14)/13))])}
def see(y):
    n=len(y)//735; n-=n%3; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); w=np.hanning(4096); o={k:[] for k in BANKS}; lv=[]
    for k in range(0,n,768):
        j=np.arange(k,min(n,k+768))[:,None]*735+np.arange(4096); X=np.abs(np.fft.rfft(yp[j]*w,axis=1))*150/4
        for q,M in BANKS.items(): o[q].append(np.log(X@M.T+1).reshape(-1,3,len(M)).mean(1).astype(np.float32))
    return {q:np.concatenate(v) for q,v in o.items()}
def one(a):
    name,path,kind=a; dest=OUT/f'{name}.npz'
    if dest.exists(): return 0
    from common import load_audio
    y,_=load_audio(str(path),sr=SR); y=y[:2]
    if kind=='x': n=y.shape[1]; w=32*SR; y=np.concatenate([y[:,int(q*max(n-w,0)):][:,:w] for q in (.02,.45,.8)],1) if n>3*w else y
    y=y.mean(0)
    if kind=='b':
        import soundfile as sf; v,_=sf.read(HERE/'output'/'stems'/name[1:]/'vocals.wav',dtype='float32',always_2d=True); v=v.mean(1); n=min(len(v),len(y)); y=y[:n]-v[:n]
    np.savez(dest,**see(y)); return 1
if __name__=='__main__':
    from research.scoreboard.scoreboard import TRACKS
    OUT.mkdir(exist_ok=True); A=REPO/TRACKS['audio_dir']; J=[]
    for p in sorted((HERE/'output'/'voice_songs').glob('x*.npz')): J.append((p.stem,A/str(np.load(p)['song_file']),'x'))
    for x in TRACKS['tracks']:
        if int(x['id'])%2: J+=[(x['id'],A/x['file'],'o'),('b'+x['id'],A/x['file'],'b')]
    I=HERE/'output'/'jamendo'/'jamendo'/'audio'
    for p in sorted((HERE/'output'/'jamendo'/'seen').glob('j*.npz')): s=str(np.load(p)['song']); J.append((p.stem,next(q for q in (I/(s+'.mp3'),I/(s+'.ogg')) if q.exists()),'o'))
    with ProcessPoolExecutor(8) as e: print(sum(e.map(one,J)),'of',len(J))
