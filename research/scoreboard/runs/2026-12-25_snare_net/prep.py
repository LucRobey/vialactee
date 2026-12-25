"""Learning songs for the snare: whole songs of the folder outside the 20 (x..) and Jamendo (j..), plus the ten open songs. Per song: the 32 bands and the 120 fine bands
of the live front end, 60 times a second (float16 of ln(1+b)), and what the drum model ADTOF says (activation 100 times a second for the five pieces). -> output/snare/songs/<id>.npz"""
import sys,time; from pathlib import Path
R=Path.cwd(); sys.path[:0]=[str(R),str(R/'research/analyzer_trials')]
import numpy as np
from concurrent.futures import ProcessPoolExecutor
A=R/'research/analyzer_trials/output'; OUT=R/'research/scoreboard/output/snare/songs'
def one(a):
    n,p=a; d=OUT/f'{n}.npz'
    if d.exists(): return 0
    import torch,warnings; warnings.filterwarnings('ignore'); torch.set_num_threads(1)
    from common import load_audio; from music.AudioIngestion import AudioIngestion; import run_adtof as Q
    t0=time.time(); y,_=load_audio(str(p),sr=44100); y=y[:2].mean(0).astype(np.float32); m=len(y)//735; z=np.r_[np.zeros(2048,np.float32),y,np.zeros(4096,np.float32)]; f=AudioIngestion({}); B=[];C=[]
    for k in range(m): f.process_raw_audio(z[k*735:k*735+4096]); B.append(np.log1p(f.multiband_fft_values)); C.append(np.log1p(f.note_bands))
    g=Q.create_frame_rnn_model(Q.calculate_n_bins()); g.eval(); g=Q.load_pytorch_weights(g,Q.get_default_weights_path(),strict=False)
    with torch.no_grad(): act=g(Q.load_audio_for_model(str(p))).numpy()[0]
    np.savez(d,band=np.array(B,np.float16),note=np.array(C,np.float16),act=act.astype(np.float16),song_file=str(p)); print(n,round(m/60),'s audio',round(time.time()-t0),'s',flush=True); return 1
if __name__=='__main__':
    from research.scoreboard.scoreboard import TRACKS
    OUT.mkdir(exist_ok=True,parents=True); D=R/TRACKS['audio_dir']; J=[(x['id'],D/x['file']) for x in TRACKS['tracks'] if int(x['id'])%2]
    J+=[(p.stem,D/str(np.load(p)['song_file'])) for p in sorted((A/'voice_songs').glob('x*.npz'))]; I=A/'jamendo/jamendo/audio'
    for p in sorted((A/'jamendo/seen').glob('j*.npz')): s=str(np.load(p)['song']); J.append((p.stem,next(q for q in (I/(s+'.mp3'),I/(s+'.ogg')) if q.exists())))
    with ProcessPoolExecutor(int(sys.argv[1])) as e: print(sum(e.map(one,J)),'of',len(J))
