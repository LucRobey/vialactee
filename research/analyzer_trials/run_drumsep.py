"""Splits the Demucs drum stem into kick, snare, cymbals and toms with DrumSep -> output/drumsep/<id>/<piece>.flac (not committed).

DrumSep (I. Goyeneche, thesis of the Universidad Nacional de Quilmes, 2022, MIT licence, https://github.com/inagoy/drumsep) is a Hybrid Demucs
network. Its file 49469ca8.th (167,400,043 bytes, SHA-256 below) comes from the Google Drive link of the author's install script; put it in
output/drumsep_model/. It is read with weights_only: nothing in the file can run, only the Demucs class HDemucs is allowed.

Then the hits of the snare part -> output/drumsep/<id>.json, read by research/truth/build_truth.py: the level over 10 ms rises by RISE_DB in 30 ms above
the mean of the 50 ms before, up to at most UNDER_TOP_DB under the loud hits of the song (99.5th percentile). The limits were chosen on the agreement
with ADTOF over the 20 songs. The hits of the metal part (hi-hats, rides and crashes together: DrumSep does not tell them apart) are found the same way,
with limits of their own chosen the same way (scoreboard/runs/2026-12-27_hat_net/agree.py).

PY research/analyzer_trials/run_drumsep.py <processes> [track ids...]"""
from __future__ import annotations
import hashlib,json,sys,time; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent; OUT=HERE/'output'; FILE=OUT/'drumsep_model'/'49469ca8.th'
SHA='aefaa8543c9b9c75e22f5f32b53ab86dfe416457849af1383ff1aef83401423f'; NAMES={'bombo':'kick','redoblante':'snare','platillos':'cymbals','toms':'toms'}

RISE_DB=9.0; UNDER_TOP_DB=9.0; APART=8

def snare_hits(y,sr):
    """[[time in s, level in dB against the loud hits of the song]] of one separated part."""
    h=sr//100; n=len(y)//h; L=10*np.log10((y[:n*h].reshape(n,h)**2).mean(1)+1e-10); top=np.percentile(L,99.5)
    before=np.array([L[max(0,i-6):max(1,i-1)].mean() for i in range(n)]); peak=np.maximum.reduce([np.r_[L[k:],np.full(k,-100.0)] for k in range(4)]); ok=(peak-before>RISE_DB)&(peak>top-UNDER_TOP_DB); step=np.diff(L,prepend=L[:1]); o=[]; i=0
    while i<n:
        if ok[i]: j=i+int(np.argmax(step[i:i+6])); o.append([j/100,round(float(peak[i]-top),1)]); i=j+APART
        else: i+=1
    return o

def metal_hits(y,sr,rise=9.0,under=20.0,apart=6):
    """The same for the metal part, whose hits are closer together: 9 dB over the lowest level of the 50 ms before, up to 20 dB under the loud hits."""
    h=sr//100; n=len(y)//h; L=10*np.log10((y[:n*h].reshape(n,h)**2).mean(1)+1e-10); top=np.percentile(L,99.5)
    before=np.array([L[max(0,i-5):max(1,i)].min() for i in range(n)]); peak=np.maximum.reduce([np.r_[L[k:],np.full(k,-100.0)] for k in range(3)]); ok=(peak-before>rise)&(peak>top-under); step=np.diff(L,prepend=L[:1]); o=[]; i=0
    while i<n:
        if ok[i]: j=i+int(np.argmax(step[i:i+4])); o.append([j/100,round(float(peak[i]-top),1)]); i=j+apart
        else: i+=1
    return o

def load():
    import torch; from demucs.hdemucs import HDemucs
    if hashlib.sha256(FILE.read_bytes()).hexdigest()!=SHA: raise SystemExit('49469ca8.th is not the file that was inspected')
    with torch.serialization.safe_globals([HDemucs]): p=torch.load(FILE,map_location='cpu',weights_only=True)
    m=p['klass'](*p['args'],**p['kwargs']); m.load_state_dict({k:v.float() for k,v in p['state'].items()}); return m.eval()

def one(t):
    import torch,soundfile as sf; from demucs.apply import apply_model
    d=OUT/'drumsep'/t; torch.set_num_threads(2)
    if (d/'snare.flac').exists(): return write_hits(t)
    t0=time.time(); m=load(); y,sr=sf.read(OUT/'stems'/t/'drums.wav',dtype='float32',always_2d=True); assert sr==m.samplerate; x=torch.from_numpy(y.T.copy()); r=x.mean(0); mu,sd=r.mean(),r.std()+1e-8
    with torch.no_grad(): v=(apply_model(m,((x-mu)/sd)[None],device='cpu',split=True,overlap=.25,progress=False)[0]*sd).numpy()
    d.mkdir(parents=True,exist_ok=True)
    for i,s in enumerate(m.sources): sf.write(d/f'{NAMES.get(s,s)}.flac',np.clip(v[i].mean(0),-1,1),sr,subtype='PCM_16')
    write_hits(t); print(t,m.sources,round(time.time()-t0),'s',flush=True)

def write_hits(t):
    import soundfile as sf
    y,sr=sf.read(OUT/'drumsep'/t/'snare.flac',dtype='float32'); c,_=sf.read(OUT/'drumsep'/t/'cymbals.flac',dtype='float32')
    (OUT/'drumsep'/f'{t}.json').write_text(json.dumps({'id':t,'snare':snare_hits(y,sr),'cymbals':metal_hits(c,sr)}),encoding='utf-8')

if __name__=='__main__':
    ids=sys.argv[2:] or [f'{i:02d}' for i in range(1,21)]
    with ProcessPoolExecutor(int(sys.argv[1])) as e: list(e.map(one,ids))
