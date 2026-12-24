"""Makes the extra examples: held voices and held instruments, 6 s each, as the front end sees them (32 bands and 120 fine bands, 20 times a second, linear, mean level 1).
kinds: 'vowel' a sung vowel of an open song held by repeating its spectrum with random phases, darkened; 'ooh' computed voice (harmonics through the resonances of u, o, m);
'inst' flute, organ, synth, whistle-like and string-like notes. Writes output/voice/held.npz (not committed). PY <this file> from the repository root."""
import sys; from pathlib import Path; sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/'research/analyzer_trials')]
import numpy as np,soundfile as sf
from scipy.signal import lfilter,butter,sosfilt
from concurrent.futures import ProcessPoolExecutor
SR=44100; N=6*SR; ids=[f'{i:02d}' for i in range(1,21,2)]; OUT=Path('research/scoreboard/output/voice/held.npz')
def smooth_noise(r,n,hz): m=max(3,int(n/SR*hz)+3); return np.interp(np.linspace(0,m-1,n),np.arange(m),r.normal(size=m))
def pitch(r,f0,voice):
    """notes of 0.6 to 5 s, slides between them, vibrato that comes in late, small random drift"""
    c=np.zeros(N); i=0; s=0.
    while i<N:
        d=int(r.uniform(.6,5)*SR); c[i:i+d]=s; i+=d; s=s+r.choice([0,-2,2,-1,3,-3,5]) if r.random()<.7 else s; s=np.clip(s,-7,7)
    k=int((r.uniform(.03,.12) if voice else r.uniform(.002,.05))*SR); c=np.convolve(np.pad(c,k,'edge'),np.ones(k)/k,'same')[k:-k]
    t=np.arange(N)/SR; v=(r.uniform(0,.45) if voice else r.choice([0,0,r.uniform(0,.3)]))*np.clip(t/r.uniform(.3,2)-.3,0,1)*np.sin(2*np.pi*r.uniform(4.5,6.5)*t); c=c+v+(r.uniform(.03,.12) if voice else r.uniform(0,.02))*smooth_noise(r,N,6)
    return f0*2**(c/12)
def env(r,atk):
    e=np.ones(N); i=0
    while i<N:
        d=int(r.uniform(1,5.5)*SR); g=int(r.uniform(.05,.6)*SR); e[i+d:i+d+g]=0; i+=d+g
    k=max(2,int(atk*SR)); return np.convolve(e,np.hanning(k)/np.hanning(k).sum(),'same')*(1+.15*smooth_noise(r,N,2))
def harm(f,amp):
    ph=2*np.pi*np.cumsum(f)/SR; y=np.zeros(N)
    for h in range(1,40):
        a=amp(h,h*f); y+=np.where(h*f<16000,a,0)*np.sin(h*ph)
    return y
def reverb(r,y):
    n=int(r.uniform(.2,2)*SR); h=r.normal(size=n)*np.exp(-6.9*np.arange(n)/n); h[0]=0; w=np.fft.irfft(np.fft.rfft(y,N+n)*np.fft.rfft(h,N+n))[:N]; return y+r.uniform(0,.7)*w*np.std(y)/(np.std(w)+1e-9)
def ooh(r):
    f0=np.exp(r.uniform(np.log(130),np.log(800))); F=[(300,800,2300),(380,850,2500),(450,900,2600),(260,1100,2200)][r.integers(4)]; k=r.uniform(.9,1.2); F=[q*k for q in F]; F[0]=max(F[0],f0*r.uniform(.95,1.1)); B=(r.uniform(50,110),r.uniform(80,160),200); tilt=r.uniform(6,14)/6; y=0
    for _ in range(r.integers(1,5)):
        f=pitch(r,f0*2**(r.normal(0,.08)/12),True); res=lambda q:sum(g/np.sqrt(1+((q-c)/b)**2) for c,b,g in zip(F,B,(1,.35,.08)))+.01
        y=y+harm(f,lambda h,q:h**-tilt*res(q)); f0*=r.choice([1,1,1,1.26,1.5])if f0<550 else 1
    s=sosfilt(butter(2,[max(150,F[0]*.7),2500],'band',fs=SR,output='sos'),r.normal(size=N)); y=y+s/np.std(s)*np.std(y)*10**(-r.uniform(18,40)/20)
    return reverb(r,y*env(r,r.uniform(.05,.4)))
def inst(r):
    f0=np.exp(r.uniform(np.log(130),np.log(1000))); k=r.integers(6); y=0; chord=[0] if k in(0,3,4) or r.random()<.5 else [0,r.choice([3,4]),7]
    for s in chord:
        f=pitch(r,f0*2**(s/12),False)*(1+r.normal(0,.001)); c=r.uniform(300,5000)
        if k==0: a=r.uniform(.05,.5); b=r.uniform(.02,.2); y=y+harm(f,lambda h,q:(1,a,b,b/3,b/6)[h-1] if h<6 else 0)                                       # flute
        elif k==1: g=r.uniform(0,1,9); y=y+harm(f,lambda h,q:dict(zip((1,2,3,4,6,8,10,12,16),g)).get(h,0))                                                # organ
        elif k==2: y=y+sum(harm(f*2**(d/1200),lambda h,q:1/h/(1+(q/c)**4)) for d in (-r.uniform(2,14),r.uniform(2,14)))                                      # synth pad, saw
        elif k==3: y=y+harm(f,lambda h,q:(h%2)/h**r.choice([1,2])/(1+(q/c)**4))                                                                            # square or triangle lead
        elif k==4: y=y+harm(f,lambda h,q:1. if h==1 else .01/h)                                                                                             # pure tone, whistle
        else: y=y+harm(f,lambda h,q:1/h*(.3+np.abs(np.sin(q/r.uniform(350,900))))/(1+(q/3500)**2))                                                       # strings
    if k==0: s=sosfilt(butter(1,[f0*.8,min(f0*4,9000)],'band',fs=SR,output='sos'),r.normal(size=N)); y=y+s/np.std(s)*np.std(y)*10**(-r.uniform(15,40)/20)
    return reverb(r,y*env(r,r.uniform(.005,.3)))
VOX={}
def vowel(r,t):
    if t not in VOX:
        v,_=sf.read(f'research/analyzer_trials/output/stems/{t}/vocals.wav',dtype='float32',always_2d=True); VOX[t]=v.mean(1)
    v=VOX[t]; n=8192; hop=2048; w=np.hanning(n); lv=np.sqrt(np.convolve(v[::64]**2,np.ones(128)/128,'same')); good=np.flatnonzero(lv>np.percentile(lv,80))*64; y=np.zeros(N+2*n)
    for _ in range(60):                                                                      # a frame with a clear pitch: strong peak in the autocorrelation
        i=int(r.choice(good)); x=v[i:i+n]
        if len(x)<n: continue
        A=np.fft.irfft(np.abs(np.fft.rfft(x*w,2*n))**2); q=A[SR//900:SR//110].max()/A[0]
        if q>.75: break
    else: return None
    X=np.abs(np.fft.rfft(x*w)); f=np.fft.rfftfreq(n,1/SR); i=0; g=r.uniform(6,24); c=r.uniform(400,1500); X=X*10**(-g*np.maximum(np.log2(np.maximum(f,1)/c),0)/20)
    ph=r.uniform(0,2*np.pi,len(X)); step=2*np.pi*f*hop/SR
    for j in range(0,N+n,hop):                                                                 # held: same spectrum, phases running, a little unsteady
        y[j:j+n]+=np.fft.irfft(X*np.exp(1j*ph))*w; ph=ph+step*(1+r.normal(0,.0015))+r.normal(0,.12,len(X))
    y=y[n//2:n//2+N]; p=2**(np.cumsum(r.normal(size=N//2048+2))*.01*r.uniform(0,1)/12); idx=np.cumsum(np.interp(np.arange(N),np.arange(len(p))*2048,p)); return reverb(r,np.interp(np.minimum(idx,N-1),np.arange(N),y)*env(r,r.uniform(.05,.4)))
def job(a):
    kind,seed=a; r=np.random.default_rng(seed); t=ids[seed%10]
    y=ooh(r) if kind=='ooh' else inst(r) if kind=='inst' else vowel(r,t)
    if y is None or not np.std(y)>0: return None
    from music.AudioIngestion import AudioIngestion
    f=AudioIngestion({}); y=np.r_[np.zeros(2048),y/np.std(y)*.1,np.zeros(4096)]; B=[];C=[]
    for k in range(N//735): f.process_raw_audio(y[k*735:k*735+4096]); B.append(f.multiband_fft_values.copy()); C.append(f.note_bands.copy())
    m=lambda z:np.array(z)[:360].reshape(120,3,-1).mean(1); B,C=m(B),m(C); return kind,t if kind=='vowel' else '-',(B/B.mean()).astype(np.float32),(C/C.mean()).astype(np.float32)
if __name__=='__main__':
    K=int(sys.argv[1]); J=[('vowel',i) for i in range(K)]+[('ooh',10000+i) for i in range(K)]+[('inst',20000+i) for i in range(2*K)]
    with ProcessPoolExecutor(14) as e: R=[x for x in e.map(job,J,chunksize=8) if x]
    np.savez(OUT,kind=np.array([x[0] for x in R]),song=np.array([x[1] for x in R]),band=np.stack([x[2] for x in R]),note=np.stack([x[3] for x in R])); print({k:sum(x[0]==k for x in R) for k in ('vowel','ooh','inst')})
