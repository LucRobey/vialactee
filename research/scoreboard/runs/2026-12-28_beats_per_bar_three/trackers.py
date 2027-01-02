import json,sys,numpy as np,torch,collections; from pathlib import Path; from common import load_audio
torch.set_num_threads(4); k=int(sys.argv[1]); D=Path(sys.argv[2]); D.mkdir(exist_ok=True)
F=sorted(Path('assets/musics/mp3_files').glob('*.m*'))+sorted(Path('research/analyzer_trials/output/jamendo/jamendo/audio').glob('*.*'))
F=[f for f in F if f.suffix in('.mp3','.m4a','.ogg')]
from beat_this.inference import Audio2Beats; a2b=Audio2Beats(device='cpu',dbn=False)
bn=None
try:
    from BeatNet.BeatNet import BeatNet; import soundfile as sf; bn=BeatNet(1,mode='offline',inference_model='DBN',plot=[],thread=False)
except Exception as e: print('BeatNet not available:',str(e)[:200],flush=True)
for i,f in enumerate(F):
    if i%4!=k: continue
    q=D/(f.stem+'.json')
    if q.exists(): continue
    try:
        y,_=load_audio(f,sr=22050,mono=True); y=y[0]; b,d=a2b(y,22050); r={'file':str(f),'dur':len(y)/22050,'bt':[b.tolist(),d.tolist()]}
        if bn:
            w=D/f'_{k}.wav'; sf.write(w,y,22050,subtype='PCM_16'); o=np.asarray(bn.process(str(w))); r['bn']=o.tolist()
        q.write_text(json.dumps(r),encoding='utf-8')
    except Exception as e: print(f.name,repr(e)[:150],flush=True)
