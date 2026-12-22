"""Third pass: does waiting for the voice decision help, and how late are the levels? PY research/scoreboard/runs/2026-12-22_voice_timbre/levels3.py"""
from levels2 import *
def res(x,t,q): return grade.follow_score(x,60.,D[t][f'stem_{q}_db'],20.,D[t][{'vocals':'vocals_agree','other':'other_agree'}[q]]>.5)
def go(k):
    P=gap((13,.1,.5,False,12,1000)); o=[]
    for q,sg,s,b,w in (('vocals',-1,1.,16,4),('other',1,.5,12,9)):
        r=[]
        for t in ids:
            L=held(D[t],2,b,w); L=np.concatenate([np.zeros(k),L[:len(L)-k]]); r.append(res(np.maximum(L-10*np.log10(1+10**(sg*s*P[t]/10)),25),t,q))
        r=[x for x,t in zip(r,ids) if not(q=='vocals' and t=='17')]; o.append((q,round(100*np.mean([x['corr'] for x in r]),1),[int(x['lag_ms']) for x in r]))
    P2=np.concatenate([np.maximum(held(D[t],2,16,4)-10*np.log10(1+10**(-P[t]/10)),0) for t in ids]); return k,o,np.percentile(P2,[1,5,25,50,75,95,99,100]).round(0).tolist()
if __name__=='__main__':
    with ProcessPoolExecutor(4) as p:
        for r in p.map(go,(0,4,8,12)): print('level delayed by',r[0],'ticks',r[1],'voice dB percentiles',r[2])
