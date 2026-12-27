"""A second opinion on the chords, of another design than BTC (run_chords.py, a trained transformer): no training at all.

The drums are taken out (Demucs stems bass + vocals + other). On this sound: energy of the 12 notes, 10 times a second, in the bass (32 to 130 Hz) and above (130 to 2100 Hz), from a constant-Q transform tuned to the song.
Each of the 24 major and minor chords is a pattern of notes: the three notes of the chord above, its root in the bass. "N" when the notes do not stand out or the music is quiet. The path that fits best, with a cost for each change, is found over the whole song (Viterbi).
-> output/chords_by_notes/<id>.json {"chords": [[start_s, end_s, "G#:min"], ...]}      PY research/analyzer_trials/chords_by_notes.py [track ids...]"""
import json, sys; from concurrent.futures import ProcessPoolExecutor
import numpy as np
from common import HERE, OUT, load_tracks, parse_only
NOTES=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']; NAMES=NOTES+[n+':min' for n in NOTES]+['N']; HZ=10; CHANGE=8.; BASS=.35; NONE=.22; SHARP=12.
def patterns():
    T=np.zeros((24,12)); 
    for r in range(12): T[r,[r,(r+4)%12,(r+7)%12]]=1,.9,.9; T[12+r,[r,(r+3)%12,(r+7)%12]]=1,.9,.9
    return T/np.linalg.norm(T,axis=1,keepdims=True)
def chords(y,sr):
    import librosa
    tun=librosa.estimate_tuning(y=y,sr=sr); hop=sr//HZ//2//32*32; fps=sr/hop
    C=np.abs(librosa.cqt(y,sr=sr,hop_length=hop,fmin=librosa.note_to_hz('C1'),n_bins=72,tuning=tun)); lv=20*np.log10(np.sqrt((C**2).sum(0))+1e-9); C=np.log1p(200*C/np.percentile(C.max(0),95))
    k=int(fps*.4)|1; C=np.apply_along_axis(lambda x:np.convolve(x,np.ones(k)/k,'same'),1,C)
    f=lambda a,b:C[a:b].reshape(-1,12,C.shape[1]).sum(0); lo,hi=f(0,24),f(24,72); hi=hi-hi.min(0); lo=lo-lo.min(0); hi/=np.linalg.norm(hi,axis=0)+1e-9; lo/=np.linalg.norm(lo,axis=0)+1e-9
    s=patterns()@hi; s+=BASS*np.r_[lo,lo]*.7+BASS*.3*(patterns()@lo); none=np.where(lv<lv.max()-45,2.,NONE+BASS*.7*.5+.25); E=SHARP*np.r_[s,none[None]]
    n=E.shape[1]; P=np.zeros((25,n),np.int16); v=E[:,0].copy()
    for i in range(1,n): j=int(v.argmax()); stay=v>=v[j]-CHANGE; P[:,i]=np.where(stay,np.arange(25),j); v=np.where(stay,v,v[j]-CHANGE)+E[:,i]
    q=np.empty(n,int); q[-1]=v.argmax()
    for i in range(n-1,0,-1): q[i-1]=P[q[i],i]
    e=np.r_[0,np.flatnonzero(np.diff(q))+1,n]; return [[round(a/fps,3),round(b/fps,3),NAMES[q[a]]] for a,b in zip(e[:-1],e[1:])]
def one(tid):
    import soundfile as sf, librosa
    y=0
    for s in ('bass','vocals','other'): x,sr=sf.read(OUT/'stems'/tid/f'{s}.wav',dtype='float32',always_2d=True); y=y+x.mean(1)
    y=librosa.resample(y,orig_sr=sr,target_sr=22050); d=OUT/'chords_by_notes'; d.mkdir(exist_ok=True); (d/f'{tid}.json').write_text(json.dumps({'chords':chords(y,22050)})); return tid
if __name__=='__main__':
    ids=[t['id'] for t in load_tracks(parse_only(sys.argv[1:]))]
    with ProcessPoolExecutor(8) as p: print(list(p.map(one,ids)))
