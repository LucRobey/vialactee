"""Songs to learn chords from: the 49 folder songs outside the truth (three extracts of 32 s, as voice_songs.py), the 91 Jamendo songs, the ten open songs. Per song: the chords of BTC (run_chords.py), and what the live front end can see,
20 times a second: `semi` = ln(1 + energy) of 80 bands, one per semitone from E1 (41 Hz) to B7 (3951 Hz), each at least one frequency of the 4096-sample spectrum wide.
Moving `semi` by one band is the same music one semitone higher. -> output/chord_songs/<id>.npz (not committed)      PY research/analyzer_trials/chord_songs.py"""
import sys; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent; REPO=HERE.parents[1]; sys.path[:0]=[str(REPO),str(HERE)]
import numpy as np
OUT=HERE/'output'/'chord_songs'; SR=44100; LOW=28; NB=80; F=np.arange(2049)*SR/4096
def bank():
    c=440*2**((np.arange(LOW-1,LOW+NB+1)-69)/12); M=np.zeros((NB,2049))
    for i in range(NB):
        a,b,d=c[i],c[i+1],c[i+2]; a,d=min(a,b-SR/4096),max(d,b+SR/4096); M[i]=np.maximum(0,np.minimum((F-a)/(b-a),(d-F)/(d-b))); M[i]/=M[i].sum()
    return M
def see(y):
    B=bank(); n=len(y)//735; n-=n%3; yp=np.concatenate([np.zeros(2048),y,np.zeros(4096)]); w=np.hanning(4096); o=[]
    for k in range(0,n,768): j=np.arange(k,min(n,k+768))[:,None]*735+np.arange(4096); o.append(np.log(np.abs(np.fft.rfft(yp[j]*w,axis=1))*150/4@B.T+1).reshape(-1,3,NB).mean(1).astype(np.float32))
    return np.concatenate(o)
def btc(pieces):
    """Chords of BTC for each piece of sound (22.05 kHz), as run_chords.py."""
    import torch, yaml, run_chords as R
    torch.set_num_threads(1); c=R.HParams(**yaml.safe_load((R.BTC/'run_config.yaml').read_text(encoding='utf-8'))); c.feature['large_voca']=True; c.model['num_chords']=170; names=R.idx2voca_chord(); m=R.BTC_model(config=c.model); k=R.torch.load(R.BTC/'test'/'btc_model_large_voca.pt',map_location='cpu',weights_only=False); m.load_state_dict(k['model']); m.eval(); n=c.model['timestep']; out=[]
    for y in pieces:
        f,u=R.features(y,c); f=(f.T-k['mean'])/k['std']; t=len(f); f=np.pad(f,((0,n-t%n),(0,0))); x=torch.tensor(f,dtype=torch.float32)[None]; q=[]
        with torch.no_grad():
            for i in range(x.shape[1]//n): a,_=m.self_attn_layers(x[:,n*i:n*(i+1)]); p,_=m.output_layer(a); q+=p.squeeze().tolist()
        s=len(y)//1102; out.append([names[q[min(int((i+.5)/20/u),t-1)]] for i in range(s)])
    return out
def one(a):
    name,path,kind=a; dest=OUT/f'{name}.npz'
    if dest.exists(): return 0
    from common import load_audio; import librosa
    y,_=load_audio(str(path),sr=SR); y=y[:2].mean(0); w=32*SR; n=len(y); P=[y[int(q*(n-w)):][:w] for q in (.02,.45,.8)] if kind=='x' and n>3*w else [y]
    L=btc([librosa.resample(p,orig_sr=SR,target_sr=22050) for p in P]); o=[see(p) for p in P]; k=[min(len(x),len(l)) for x,l in zip(o,L)]
    np.savez(dest,semi=np.concatenate([x[:m] for x,m in zip(o,k)]),chord=np.concatenate([np.array(l[:m],dtype='<U10') for l,m in zip(L,k)]),cut=np.cumsum(k)); return 1
if __name__=='__main__':
    from research.scoreboard.scoreboard import TRACKS
    OUT.mkdir(exist_ok=True); A=REPO/TRACKS['audio_dir']; J=[(p.stem,A/str(np.load(p)['song_file']),'x') for p in sorted((HERE/'output'/'voice_songs').glob('x*.npz'))]+[(x['id'],A/x['file'],'o') for x in TRACKS['tracks'] if int(x['id'])%2]
    I=HERE/'output'/'jamendo'/'jamendo'/'audio'
    for p in sorted((HERE/'output'/'jamendo'/'seen').glob('j*.npz')): s=str(np.load(p)['song']); J.append((p.stem,next(q for q in (I/(s+'.mp3'),I/(s+'.ogg')) if q.exists()),'o'))
    with ProcessPoolExecutor(8) as e: print(sum(e.map(one,J)),'of',len(J))
