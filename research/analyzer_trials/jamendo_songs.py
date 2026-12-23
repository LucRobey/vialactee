"""The Jamendo corpus for singing voice detection (93 songs, voice marked by people; CC BY 4.0, https://zenodo.org/records/2585988, downloaded with the
owner's approval on 2026-12-23 into output/jamendo/, not committed): what the live front end sees 60 times a second, and "someone sings" 20 times a second.
Writes output/jamendo/seen/<n>.npz (B, sung, song). PY research/analyzer_trials/jamendo_songs.py"""
import sys; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np
IN=HERE/'output'/'jamendo'/'jamendo'; OUT=HERE/'output'/'jamendo'/'seen'
def one(a):
    i,p=a; from common import load_audio; from music.AudioIngestion import AudioIngestion
    y,_=load_audio(str(p),sr=44100,mono=True); y=y[0]; n=len(y)//735; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); M=AudioIngestion({}).multiband_weight_matrix.T*150/4; w=np.hanning(4096); B=np.empty((n,32),np.float32)
    for k in range(0,n,1024): j=np.arange(k,min(n,k+1024))[:,None]*735+np.arange(4096); B[k:k+len(j)]=np.abs(np.fft.rfft(yp[j]*w,axis=1))@M
    s=np.zeros(n//3,bool); end=0.
    for l in open(IN/'labels'/(p.stem+'.lab'),encoding='utf-8',errors='replace'):
        q=l.split()
        if len(q)==3: end=float(q[1]); s[int(round(float(q[0])*20)):int(round(end*20))]=q[2]=='sing'
    np.savez(OUT/f'j{i:02d}.npz',B=B,sung=s,song=p.stem); return p.stem,round(n/60),round(end),round(100*s.mean())
if __name__=='__main__':
    OUT.mkdir(exist_ok=True); F=sorted(p for p in (IN/'audio').iterdir() if p.suffix in ('.mp3','.ogg'))
    with ProcessPoolExecutor(10) as e: R=list(e.map(one,enumerate(F)))
    print(len(R),'songs',round(sum(r[1] for r in R)/3600,1),'h, sung',round(np.mean([r[3] for r in R])),'% | lengths that differ by over 3 s:',[r for r in R if abs(r[1]-r[2])>3])
