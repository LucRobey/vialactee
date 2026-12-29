"""More songs to learn "which families play?" from: the 93 Jamendo songs, separated by Demucs and Open-Unmix as bass_songs.py does for the music folder.

Per song, three extracts of 40 s: the level of each of the four families by both tools, 20 a second, and where each extract starts (s) in the song, so that it lines
up with what the live front end sees of the whole song (runs/2026-12-25_snare_net/prep.py). Writes output/family_songs/<id>.npz (not committed).
PY research/analyzer_trials/family_songs.py <part> <parts>"""
import sys, time, types; from pathlib import Path
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np
OUT=HERE/'output'/'family_songs'; SR=44100; PIECE_S=40; NAMES=('vocals','drums','bass','other')
def main():
    import warnings; warnings.filterwarnings('ignore')
    import torch
    from research.truth import measures as M
    from common import load_audio
    from demucs.apply import apply_model; from demucs.pretrained import get_model
    sys.modules.setdefault('torchaudio',types.ModuleType('torchaudio')); import openunmix; from run_openunmix import separate
    part,parts=int(sys.argv[1]),int(sys.argv[2]); torch.set_num_threads(3); OUT.mkdir(parents=True,exist_ok=True); I=HERE/'output'/'jamendo'/'jamendo'/'audio'
    model=get_model('htdemucs').eval(); sep=openunmix.umxhq(targets=list(NAMES),device='cpu',niter=1,residual=False).eval(); curve=lambda z:M.band_db(*M.spectra(z.astype(np.float32),SR),0.0,SR)
    for p in sorted((HERE/'output'/'jamendo'/'seen').glob('j*.npz'))[part::parts]:
        dest=OUT/f'{p.stem}.npz'
        if dest.exists(): continue
        t0=time.time(); s=str(np.load(p)['song']); y,_=load_audio(str(next(q for q in (I/(s+'.mp3'),I/(s+'.ogg')) if q.exists())),sr=SR); y=np.repeat(y,2,axis=0) if y.shape[0]==1 else y[:2]; n=y.shape[1]; w=PIECE_S*SR; o={'song':s,'start_s':[]}; C={}
        for q in (.1,.5,.85):
            a=int(q*max(n-w,0))//2205*2205; x=y[:,a:a+w].astype(np.float32); wav=torch.from_numpy(x); r=wav.mean(0); mu,sd=r.mean(),r.std()+1e-8
            with torch.no_grad(): D=apply_model(model,((wav-mu)/sd)[None],device='cpu',split=True,overlap=.1,progress=False)[0]*sd
            U=separate(sep,x); mix=curve(x.mean(0)); o['start_s'].append(a/SR); C.setdefault('loud_db',[]).append(mix)
            for k in NAMES:
                for tag,z in (('',D[model.sources.index(k)].numpy()),('_2',U[NAMES.index(k)])): c=curve(z.mean(0))[:len(mix)]; C.setdefault(f'stem_{k}_db{tag}',[]).append(np.pad(c,(0,len(mix)-len(c)),constant_values=-120))
        np.savez(dest,**o,**{k:np.stack([v[:min(map(len,V))] for v in V]) for k,V in C.items()}); print(p.stem,round(time.time()-t0),'s',flush=True)
if __name__=='__main__': main()
