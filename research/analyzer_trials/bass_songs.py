"""Songs to learn "is a bass line playing?" from: the 49 songs of the music folder outside the 20 of the truth (same three extracts of 32 s as voice_songs.py), and the ten open songs.

Per song: Demucs and Open-Unmix separate the four families, and their levels are kept (20 a second, as the truth measures them); what the live front end
sees is kept 60 times a second, for the song and for the song minus the bass of Demucs (the same music with no bass): `low` = ln power of the 96 lowest frequencies
(to 1023 Hz), `band` = the 32 bands. Writes output/bass_songs/<id>.npz (not committed), x.. folder songs, 01..19 open songs.
PY research/analyzer_trials/bass_songs.py <part> <parts>"""
import sys, time, types; from pathlib import Path
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np
OUT=HERE/'output'/'bass_songs'; SR=44100; PIECE_S=32
def seen(y,ing):
    n=len(y)//735; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); M=ing.multiband_weight_matrix.T*150/4; w=np.hanning(4096); L=np.empty((n,96),np.float32); B=np.empty((n,32),np.float32); c=2/(4096*(w**2).sum())
    for a in range(0,n,512):
        i=np.arange(a,min(n,a+512))[:,None]*735+np.arange(4096); X=np.abs(np.fft.rfft(yp[i]*w,axis=1)); L[a:a+len(i)]=np.log(c*X[:,:96]**2+1e-10); B[a:a+len(i)]=X@M
    return {'low':L.astype(np.float16),'band':B}
def main():
    import warnings; warnings.filterwarnings('ignore')
    import torch, soundfile as sf
    from research.truth import measures as M
    from research.scoreboard.scoreboard import TRACKS
    from music.AudioIngestion import AudioIngestion
    from common import load_audio
    from demucs.apply import apply_model; from demucs.pretrained import get_model
    sys.modules.setdefault('torchaudio',types.ModuleType('torchaudio')); import openunmix; from run_openunmix import separate
    part,parts=int(sys.argv[1]),int(sys.argv[2]); torch.set_num_threads(2); OUT.mkdir(parents=True,exist_ok=True); ing=AudioIngestion({}); A=REPO/TRACKS['audio_dir']
    model=get_model('htdemucs').eval(); names=['vocals','drums','bass','other']; sep=openunmix.umxhq(targets=names,device='cpu',niter=1,residual=False).eval()
    J=[(p.stem,A/str(np.load(p)['song_file'])) for p in sorted((HERE/'output'/'voice_songs').glob('x*.npz'))]+[(x['id'],A/x['file']) for x in TRACKS['tracks'] if int(x['id'])%2]
    for name,path in J[part::parts]:
        dest=OUT/f'{name}.npz'
        if dest.exists(): continue
        t0=time.time(); y,_=load_audio(path,sr=SR); y=np.repeat(y,2,axis=0) if y.shape[0]==1 else y[:2]; o={'song_file':path.name}
        if name[0]=='x':
            n=y.shape[1]; w=PIECE_S*SR; y=np.concatenate([y[:,int(q*max(n-w,0)):][:,:w] for q in (.02,.45,.8)],1) if n>3*w else y
            wav=torch.from_numpy(y.astype(np.float32)); r=wav.mean(0); mu,sd=r.mean(),r.std()+1e-8
            with torch.no_grad(): D=apply_model(model,((wav-mu)/sd)[None],device='cpu',split=True,overlap=.25,progress=False)[0]*sd
            U=separate(sep,y.astype(np.float32)); curve=lambda z:M.band_db(*M.spectra(z.astype(np.float32),SR),0.0,SR); mix=curve(y.mean(0)); o['loud_db']=mix
            for k in names:
                for tag,z in (('',D[model.sources.index(k)].numpy()),('_2',U[names.index(k)])): c=curve(z.mean(0))[:len(mix)]; o[f'stem_{k}_db{tag}']=np.pad(c,(0,len(mix)-len(c)),constant_values=-120)
            b=D[model.sources.index('bass')].numpy().mean(0)
        else:
            b,_=sf.read(HERE/'output'/'stems'/name/'bass.wav',dtype='float32',always_2d=True); b=b.mean(1)
        m=y.mean(0); n=min(len(b),len(m)); o.update(seen(m,ing)); o.update({f'back_{k}':q for k,q in seen(m[:n]-b[:n],ing).items()})
        np.savez(dest,**o); print(name,path.name[:40],round(time.time()-t0),'s',flush=True)
if __name__=='__main__': main()
