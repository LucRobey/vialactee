"""Splits the Demucs drum stem with LarsNet -> output/larsnet/<id>/{toms,hihat,cymbals}.flac (not committed). Unlike DrumSep it tells the
hi-hat from the crash and the ride, so it is the second opinion for `drums.pieces.cymbal` and `drums.pieces.tom`.

LarsNet (Mezza et al., "Toward deep drum source separation", Pattern Recognition Letters 183, 2024, https://github.com/polimi-ispl/larsnet)
is five U-Nets, one per piece. Its weights are CC BY-NC 4.0: NOT FOR COMMERCIAL USE. They only check our answers here; nothing of theirs
goes into the product, and nothing is trained on what they say. The owner approved the download on 2026-12-28. pretrained.zip
(539,739,454 bytes, SHA-256 below) comes from the Google Drive link of the authors' README, unzipped in output/larsnet/models/; their
unet.py is in output/larsnet/code/. The weights are read with weights_only: nothing in the files can run.

The five masks share the sound between them (the authors' Wiener filter, exponent 1), which leaves less of one piece in another.

PY research/analyzer_trials/run_larsnet.py <processes> [track ids...]"""
from __future__ import annotations
import hashlib,sys,time; from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE=Path(__file__).resolve().parent; OUT=HERE/'output'; L=OUT/'larsnet'
SHA='dd785d77f66413c5acbd3a4cedac02951578c838496d059930c43f159647c907'; PIECES=('kick','snare','toms','hihat','cymbals'); KEEP=('toms','hihat','cymbals')

def load():
    import torch,yaml; sys.path.insert(0,str(L/'code')); from unet import UNet
    c=yaml.safe_load((L/'code'/'config.yaml').read_text()); m={}
    for p in PIECES:
        n=UNet(input_size=(2,c[p]['F'],c[p]['T']),device='cpu'); n.load_state_dict(torch.load(L/'models'/'pretrained_larsnet_models'/p/f'pretrained_{p}_unet.pth',map_location='cpu',weights_only=True)['model_state_dict']); m[p]=n.eval()
    return m

def one(t):
    import torch,soundfile as sf; from math import gcd; from scipy.signal import resample_poly
    d=L/t; torch.set_num_threads(3)
    if (d/'cymbals.flac').exists(): return
    t0=time.time(); m=load(); u=next(iter(m.values())).utils; y,sr=sf.read(OUT/'stems'/t/'drums.wav',dtype='float32',always_2d=True)
    if sr!=44100: g=gcd(sr,44100); y=resample_poly(y,44100//g,sr//g,axis=0).astype('float32')
    x=torch.from_numpy(y.T.copy())[None]
    with torch.no_grad():
        mag,phase=u.batch_stft(x); g={}
        for p,n in m.items(): g[p]=n(mag)[1]*mag
        s=sum(g.values())+1e-7; d.mkdir(parents=True,exist_ok=True)
        for p in KEEP: sf.write(d/f'{p}.flac',np.clip(u.batch_istft(mag*g[p]/s,phase,trim_length=x.size(-1))[0].mean(0).numpy(),-1,1),44100,subtype='PCM_16')
    print(t,round(time.time()-t0),'s',flush=True)

if __name__=='__main__':
    if hashlib.sha256((L/'download'/'pretrained.zip').read_bytes()).hexdigest()!=SHA: raise SystemExit('pretrained.zip is not the file that was inspected')
    with ProcessPoolExecutor(int(sys.argv[1])) as e: list(e.map(one,sys.argv[2:] or [f'{i:02d}' for i in range(1,21)]))
