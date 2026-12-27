"""The simple rule (mean of bass_level over the last W seconds over th, kept on H s), on the 49 folder songs and the ten open songs, with the songs' own low frequencies."""
from learn import *
from tune import tail,held
S0={p.stem:level(np.load(p)) for p in sorted(SONGS.glob('*.npz'))}
for w,h in ((.25,0),(.5,0),(1,0),(.25,.4)):
    P={t:third(tail(x,w)) for t,x in S0.items()}
    for br in (.6,2.):
        S=seqs('band',br); F=[t for t in S if t[0]=='x']; f=lambda x:{t:held(v>x,h/3)*1. for t,v in P.items()}
        th=max(np.arange(.2,.8,.02),key=lambda x:grade(f(x),S,F,.5)[0]); print(f'mean {w} s kept {h} s rests {br} over {th:.2f} | folder %.1f missed %.0f wrongly on %.0f'%grade(f(th),S,F,.5)[:3],'| open %.1f missed %.0f wrongly on %.0f'%grade(f(th),S,OPEN,.5)[:3],flush=True)
