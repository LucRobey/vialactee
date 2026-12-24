import json,numpy as np,soundfile as sf,librosa
v,sr=sf.read('research/analyzer_trials/output/stems/04/vocals.wav',dtype='float32',always_2d=True); v=v.mean(1)
P=[(i['start'],i['end']) for i in json.load(open('research/truth/labels/04.json',encoding='utf8'))['layers']['vocal_present']['items']]
z=np.load('research/scoreboard/output/voice_late/probe.npz'); sw,sf_=z['mix|w'],z['mix|f']; T=np.arange(len(sw))/20
print('phrase | heard% wide fine | pitch Hz, moves (semitones, 10-90%) | level under own max | share of energy above 1 kHz, 2 kHz (dB) | how fast the shape changes')
R=[]
for a,b in P:
    y=v[int(a*sr):int(b*sr)]; m=(T-.35>=a)&(T-.35<b); X=np.abs(librosa.stft(y,n_fft=4096,hop_length=1024))**2; f=librosa.fft_frequencies(sr=sr,n_fft=4096); E=X.sum(0); k=E>E.max()*.02
    f0,vd,_=librosa.pyin(y,fmin=80,fmax=1000,sr=sr,frame_length=4096,hop_length=1024); q=f0[np.isfinite(f0)]
    L=librosa.power_to_db(librosa.feature.melspectrogram(y=y,sr=sr,n_mels=40,n_fft=4096,hop_length=2205)+1e-6); L=L-L.mean(0); fl=np.abs(np.diff(L,axis=1)).mean()
    r=(100*((sw[m]+sf_[m])/2>1.5).mean(),np.median(sw[m]),np.median(sf_[m]),np.median(q) if len(q) else np.nan,12*np.log2(np.percentile(q,90)/np.percentile(q,10)) if len(q) else np.nan,10*np.log10((y**2).mean()+1e-12),10*np.log10(X[f>1000].sum()/X.sum()),10*np.log10(X[f>2000].sum()/X.sum()),fl); R.append(r)
    print('%3d-%3d | %3.0f %5.1f %5.1f | %4.0f %4.1f | %5.1f | %5.1f %5.1f | %.2f'%(a,b,*r))
R=np.array(R); h=R[:,0]
for n,q in (('heard over 40%',h>40),('heard under 20%',h<20)): print(n,q.sum(),'phrases: median pitch %.0f Hz moves %.1f level %.1f above1k %.1f above2k %.1f change %.2f'%tuple(np.nanmedian(R[q][:,3:],0)))
