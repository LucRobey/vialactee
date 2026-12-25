"""What the analyser has today, against the same truth: the beat tag, and the rise of 1.8-5 kHz that Stalagmites uses (best threshold)."""
from judge import *; from learn import S
from research.scoreboard.record import TAG_CODES
r=[]
for t in ids:
    z=np.load(f'research/scoreboard/output/MultiBandOnsetAudioAnalyzer/{t}.npz',allow_pickle=True); a,ok=truth(t); h=grade.rising_edges((z['cand_beat_tag']==TAG_CODES['Snare/Mid']).astype(float),60.); e=grade.event_score(h,a,.05,ok); r.append((e['f1'],e['found'],e['right']))
print('beat tag',(100*np.nanmean(r,0)).round(1),[round(100*x[0]) for x in r])
B={}
for t in ids:
    b=np.expm1(np.load(S/f'{t}.npz')['band'].astype(float)); L=np.log1p(b); f=2595*np.log10(1+20/700); g=700*(10**(np.linspace(f,2595*np.log10(1+20000/700),34)[1:-1]/2595)-1); m=(g>1800)&(g<5000); d=np.maximum(L[2:]-L[:-2],0)[:,m].mean(1); B[t]=np.r_[0,0,d]
best=max(((np.mean([grade.event_score((fire(B[t],th))/60,*truth(t)[:1],.05,truth(t)[1])['f1'] for t in ids]),th) for th in np.arange(.1,1.6,.05))); r=[grade.event_score(fire(B[t],best[1])/60,truth(t)[0],.05,truth(t)[1]) for t in ids]
print('rise 1.8-5 kHz over %.2f'%best[1],[round(100*np.mean([x[k] for x in r]),1) for k in ('f1','found','right')],[round(100*x['f1']) for x in r])
