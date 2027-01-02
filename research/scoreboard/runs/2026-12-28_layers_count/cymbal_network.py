import numpy as np,torch,sys; from agree import adtof,near,hits,level; from judge import fire; from research.scoreboard import grade
D='C:/Users/lucro/Desktop/vialactee/research/scoreboard/output/snare/'; OPEN=[f'{i:02d}' for i in range(1,21,2)]
def truth(t):
    q,s=adtof(t); h=hits(t,20,9)[:,0]; c=q['cymbal']; ok=near(c,s['cymbal'])&near(c,h); a=list(c); k=list(ok)
    e=s['cymbal'][~near(s['cymbal'],np.array(a))] if len(a) else s['cymbal']; a+=list(e); k+=[False]*len(e); i=np.argsort(a) if a else []; return np.array(a)[i] if a else np.array([]),np.array(k)[i] if a else np.array([],bool)
print('graded',{t:(int(truth(t)[1].sum()),len(truth(t)[0])) for t in [f'{i:02d}' for i in range(1,21)]})
for n in ('band3','band4','band4h','both2'):
    z=np.load(D+f'pred_{n}.npz'); late=int(torch.load(D+f'net_{n}.pt',weights_only=False)['c'].get('late',2)); 
    if n=='band3': print(z['01'].shape)
    for th in (.2,.3,.4,.5,.6,.7):
        r=[]
        for t in OPEN:
            a,ok=truth(t); e=(fire(z[t][:,4],th)-late)/60; g=grade.event_score(e,a,.05,ok) if ok.sum()>=5 else dict(f1=np.nan,found=np.nan,right=np.nan); hat=adtof(t)[0]['hat']; r.append([100*g['f1'],100*g['found'],100*g['right'],len(e)])
        r=np.array(r); print(n,th,'F1 %.0f found %.0f right %.0f |'%tuple(np.nanmean(r[:,:3],0)),' '.join('%.0f/%.0f/%.0f(%d)'%tuple(x) for x in r))
