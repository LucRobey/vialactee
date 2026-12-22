"""More songs to learn "is someone singing?" from: every song of the music folder that is not one of the 20 of the truth.

Per song, on three extracts of 32 s (near the start, the middle and the end; Demucs takes as long as the music lasts): Demucs and Open-Unmix separate the voice; the same rule as regions.vocal_present says when each hears one; and what the live front end
would see is recorded 60 times a second, for the song and for its backing track (the song minus the voice of Demucs: the same music with nobody
singing). Nothing is kept but these numbers: output/voice_songs/<n>.npz (not committed). The ten open songs of the truth get their backing track too.

PY research/analyzer_trials/voice_songs.py <part> <parts>      runs one part of the list (six parts at once fit in 16 GB)"""
from __future__ import annotations
import sys, time, json, types; from pathlib import Path
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np
OUT=HERE/'output'/'voice_songs'; SR=44100; HZ=SR/4096; LO,HI=int(200/HZ),int(4000/HZ); LINKS=(3,6); PIECE_S=32
SAME={'01 Plastic People.m4a','Money For Nothing_1.mp3'}          # second copies

def peaks(L):
    i=np.flatnonzero((L[1:-1]>L[:-2])&(L[1:-1]>=L[2:]))+1; i=i[(i>=LO)&(i<HI)]
    if not len(i): return i.astype(float),i.astype(float)
    i=i[L[i]>L[LO:HI].max()-40]; a,b,c=L[i-1],L[i],L[i+1]; d=.5*(a-c)/(a-2*b+c-1e-9)
    return (i+d)*HZ,10**((b-.25*(a-c)*d)/10)

def seen(y,ing,shift=2048):
    """What the front end gives, and the pitch movement of runs/2026-12-22_voice_timbre/prep.py."""
    n=len(y)//735; yp=np.concatenate([np.zeros(shift),y,np.zeros(4096)]); M=ing.multiband_weight_matrix.T*150/4; w=np.hanning(4096)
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
    return {'B':B,'pitch3':V[3],'pitch6':V[6],'peaky':pk}

def main():
    import warnings; warnings.filterwarnings('ignore')
    import torch, soundfile as sf
    from research.truth import measures as M
    from research.scoreboard.scoreboard import TRACKS
    from music.AudioIngestion import AudioIngestion
    from common import load_audio
    from demucs.apply import apply_model; from demucs.pretrained import get_model
    sys.modules.setdefault('torchaudio',types.ModuleType('torchaudio')); import openunmix; from run_openunmix import separate
    part,parts=int(sys.argv[1]),int(sys.argv[2]); torch.set_num_threads(2); OUT.mkdir(parents=True,exist_ok=True)
    model=get_model('htdemucs').eval(); sep=openunmix.umxhq(targets=['vocals'],device='cpu',niter=1,residual=True).eval(); ing=AudioIngestion({})
    folder=REPO/TRACKS['audio_dir']; used={x['file']:x['id'] for x in TRACKS['tracks']}
    extra=sorted(p.name for p in folder.iterdir() if p.suffix.lower() in ('.mp3','.m4a','.wav','.flac') and p.name not in used and p.name not in SAME)
    jobs=[(f'x{i:02d}',f) for i,f in enumerate(extra)]+[(f'b{v}',k) for k,v in used.items() if int(v)%2==1]
    for name,file in jobs[part::parts]:
        dest=OUT/f'{name}.npz'
        if dest.exists(): continue
        t0=time.time(); y,_=load_audio(folder/file,sr=SR); y=np.repeat(y,2,axis=0) if y.shape[0]==1 else y[:2]
        if name[0]=='x': n=y.shape[1]; w=PIECE_S*SR; y=np.concatenate([y[:,int(q*max(n-w,0)):][:,:w] for q in (.02,.45,.8)],1) if n>3*w else y
        mono=y.mean(0); o={'song_file':file}
        if name[0]=='x':
            wav=torch.from_numpy(y.astype(np.float32)); r=wav.mean(0); mu,sd=r.mean(),r.std()+1e-8
            with torch.no_grad(): v=apply_model(model,((wav-mu)/sd)[None],device='cpu',split=True,overlap=.25,progress=False)[0][model.sources.index('vocals')]*sd
            v=v.numpy().mean(0); u=separate(sep,y.astype(np.float32))[0].mean(0)
            curve=lambda z:M.band_db(*M.spectra(z.astype(np.float32),SR),0.0,SR); mix=curve(mono); o['loud_db']=mix
            for k,z in (('a',v),('b',u)): c=curve(z)[:len(mix)]; o[f'voice_{k}_db']=np.pad(c,(0,len(mix)-len(c)),constant_values=-120)
            o.update({f'song_{k}':q for k,q in seen(mono,ing).items()})
        else:
            v,_=sf.read(HERE/'output'/'stems'/name[1:]/'vocals.wav',dtype='float32',always_2d=True); v=v.mean(1)
        n=min(len(v),len(mono)); o.update({f'back_{k}':q for k,q in seen(mono[:n]-v[:n],ing).items()})
        np.savez(dest,**o); print(name,file[:40],round(len(mono)/SR),'s audio',round(time.time()-t0),'s',flush=True)
if __name__=='__main__': main()
