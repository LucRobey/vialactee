"""F1, found, right for the hi-hat on the nine open songs where the two tools agree (not Come Together), from the networks saved by learn.py. Truth: hits both ADTOF (mix and stem) and DrumSep give; hits only one tool gives, and cymbals, are not graded.
strict = everything ADTOF does not call a hi-hat is a mistake, except unsure hi-hats. Usage: judge.py names..."""
import sys; from pathlib import Path; sys.path[:0]=[str(Path(__file__).parent)]
import numpy as np
from agree import adtof,near,hits; from research.scoreboard import grade
ids=[f'{i:02d}' for i in range(1,21,2) if i!=3]; D=Path('C:/Users/lucro/Desktop/vialactee/research/scoreboard/output/snare'); UNDER,RISE=20,9; MEMO={}
def fire(p,th,ref=.07):
    o=[];last=-9.
    for k in range(1,len(p)):
        if p[k-1]>th and p[k]<=p[k-1] and (k-last)/60>ref: o.append(k-1); last=k
    return np.array(o)
def truth(t,strict=False):
    if (t,strict) not in MEMO:
        q,s=adtof(t); h=hits(t,UNDER,RISE)[:,0]; x=q['hat']; a,ok=list(x),list(near(x,s['hat'])&near(x,h))
        for extra in ([s['hat']] if strict else [s['hat'],q['cymbal'],s['cymbal'],h]):
            e=extra[~near(extra,np.array(a))]; a+=list(e); ok+=[False]*len(e)
        i=np.argsort(a); MEMO[t,strict]=(np.array(a)[i],np.array(ok)[i])
    return MEMO[t,strict]
def table(P,late,ths,label):
    b=None; fl=[]
    for th in ths:
        r=[]
        for t in ids:
            e=(fire(P[t],th)-late)/60; a,ok=truth(t); g=grade.event_score(e,a,.05,ok); a,ok=truth(t,True); r.append([g['f1'],g['found'],g['right'],grade.event_score(e,a,.05,ok)['f1'],g['offset_ms']])
        r=np.array(r); fl.append(np.nanmean(r[:,0]))
        if b is None or fl[-1]>np.nanmean(b[1][:,0]): b=(th,r)
    print('%-18s over %.2f F1 %.1f found %.0f right %.0f strict %.1f offset %.0f ms |'%(label,b[0],*(100*np.nanmean(b[1][:,:4],0)),np.nanmedian(b[1][:,4])),' '.join('%.0f'%(100*v) for v in b[1][:,0]),'| flat',' '.join('%.0f'%(100*f) for f in fl),flush=True); return b
if __name__=='__main__':
    print('graded hats',[int(truth(t)[1].sum()) for t in ids])
    B={}; f=2595*np.log10(1+20/700); g=700*(10**(np.linspace(f,2595*np.log10(1+20000/700),34)[1:-1]/2595)-1)
    for lo in (5000,6500,9000):
        for t in ids: L=np.load(D/f'songs/{t}.npz')['band'].astype(float); B[t]=np.r_[0,0,np.maximum(L[2:]-L[:-2],0)[:,g>lo].mean(1)]
        table(B,0,np.arange(.1,1.5,.05),f'rise over {lo} Hz')
    for n in sys.argv[1:]:
        z=np.load(D/f'pred_{n}.npz'); late=int(__import__('torch').load(D/f'net_{n}.pt',weights_only=False)['c'].get('late',2)); table({t:z[t][:,3] for t in ids},late,np.arange(.3,.92,.05),n)
