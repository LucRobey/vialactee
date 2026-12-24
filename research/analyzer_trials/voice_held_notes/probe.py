import sys,json,types; sys.path.insert(0,'.')
import numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
from music.AudioIngestion import AudioIngestion
from music.VocalPresentSignal import VocalPresentSignal
S='research/analyzer_trials/output/stems/04/'
def rd(p): y,sr=sf.read(p,dtype='float32',always_2d=True); assert sr==44100,sr; return y.mean(1)
def run(a):
    nm,gv,gi=a; mix=rd('assets/musics/mp3_files/Where Is My Mind_.mp3'); v=rd(S+'vocals.wav'); n=min(len(mix),len(v)); y=gv*v[:n]+gi*(mix[:n]-v[:n])
    y=np.r_[np.zeros(2048,np.float32),y,np.zeros(4096,np.float32)]; f=AudioIngestion({}); s=VocalPresentSignal(f,0.); r=types.SimpleNamespace(loudness=.5,vocal_present=None); W=[];F=[]
    ow,of=s._wide_step,s._fine_step
    def w(): W.append(ow()); return W[-1]
    def g(): F.append(of()); return F[-1]
    s._wide_step,s._fine_step=w,g
    for k in range(n//735): f.process_raw_audio(y[k*735:k*735+4096]); s.update(k/60,1/60,r)
    return nm,np.array(W),np.array(F)
if __name__=='__main__':
    J=[('mix',1,1),('instruments -6 dB',1,.5),('instruments -12 dB',1,.25),('voice alone',1,0),('voice +6 dB',2,1),('instruments alone',0,1)]
    P=[(i['start'],i['end']) for i in json.load(open('research/truth/labels/04.json',encoding='utf8'))['layers']['vocal_present']['items']]
    G=[('phrases to 105 s',[p for p in P if p[1]<105]),('105-160',[p for p in P if 105<p[0]<160]),('after 160',[p for p in P if p[0]>160])]
    with ProcessPoolExecutor(6) as e: R=list(e.map(run,J))
    np.savez('research/scoreboard/output/voice_late/probe.npz',**{f'{n}|{q}':x for n,w,f in R for q,x in (('w',w),('f',f))})
    for n,w,f in R:
        s=(w+f)/2; T=np.arange(len(s))/20
        print('%-20s'%n,' | '.join('%s heard %3.0f%% (median score wide %.1f fine %.1f)'%(g,100*(s[m]>1.5).mean(),np.median(w[m]),np.median(f[m])) for g,ps in G for m in [np.any([(T-.35>=a)&(T-.35<b) for a,b in ps],0)]))
    n,w,f=R[0]; s=(w+f)/2; s2=dict((r[0],(r[1]+r[2])/2) for r in R)['voice alone']; T=np.arange(len(s))/20
    print('phrase: mix heard% / voice-alone heard%'); print(' '.join('%d-%d:%.0f/%.0f'%(a,b,100*(s[m]>1.5).mean(),100*(s2[m]>1.5).mean()) for a,b in P for m in [(T-.35>=a)&(T-.35<b)]))
