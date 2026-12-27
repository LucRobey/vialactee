"""What the real analyser answered, song by song: bass missed / wrongly on where the two tools agree, for the candidate and for one threshold at 0.48; switches; the same in real time
(the answer moved 0.3 s later) and with rests up to 2 s filled in. Usage: facts.py open|check"""
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'2026-12-27_bass_present_level')); from learn import *; from tune import tail
ids=OPEN if sys.argv[1]=='open' else [f'{i:02d}' for i in range(2,21,2)]
def at(e,n): return e[(np.arange(n)*3).clip(0,len(e)-1)]
def g(e,y,w): a,b=y&w,~y&w; return (100*(1-e[a].mean()) if a.sum()>=100 else np.nan),(100*e[b].mean() if b.sum()>=100 else np.nan)
T={k:[] for k in ('candidate','simple rule','candidate, real time','candidate, long rests','simple rule, long rests')}
for t in ids:
    z=np.load(REPO/f'research/scoreboard/output/BassPresentAudioAnalyzer/{t}.npz'); e=np.nan_to_num(z['bass_present'].astype(float))>0; r=tail(np.nan_to_num(z['bass_level'].astype(float)),.5); r=np.r_[r[15:],np.full(15,r[-1])]>.48
    y,w,_=labels(t,None,.6); y2,w2,_=labels(t,None,2.); n=len(y); E,R=at(e,n),at(r,n); late=at(np.r_[np.zeros(18,bool),e[:-18]],n); v=(g(E,y,w),g(R,y,w),g(late,y,w),g(E,y2,w2),g(R,y2,w2))
    for k,x in zip(T,v): T[k].append(x)
    print(t,'candidate %.0f/%.0f | simple rule %.0f/%.0f'%(*v[0],*v[1]),'| agreed yes %.0f s no %.0f s | switches %d, truth %d'%((y&w).sum()/20,(~y&w).sum()/20,np.abs(np.diff(e.astype(int))).sum(),np.abs(np.diff(y.astype(int))).sum()))
for k,x in T.items(): x=np.array(x); print('%-26s missed %.1f wrongly on %.1f balanced %.1f'%(k,*np.nanmean(x,0),100-np.nanmean(np.nanmean(x,1))))
