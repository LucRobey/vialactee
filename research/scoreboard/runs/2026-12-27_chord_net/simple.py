"""No learning, in real time: the 12 notes (semitone bands from 130 to 2100 Hz folded, and the bass below 130 Hz), averaged over the last W s, matched to the 24 patterns of chords_by_notes.py; the chord said changes when another leads by `lead`."""
from learn import *; sys.path.insert(0,str(REPO/'research/analyzer_trials')); from chords_by_notes import patterns
S=seqs(); T=np.roll(patterns().reshape(2,12,12),0,2).reshape(24,12)      # note 0 = E on both sides
for w in (.5,1.,2.):
    P={}
    for t in OPEN:
        x=np.expm1(np.load(SONGS/f'{t}.npz')['semi'].astype(float)); q=np.exp(-.05/w); x=lfilter([1-q],[1,-q],x,axis=0); x=np.log1p(20*x/(x.max(1,keepdims=True)+1e-9)); f=lambda a,b:x[:,a:b].reshape(len(x),-1,12).sum(1); hi,lo=f(24,72),f(0,24); hi=hi-hi.min(1,keepdims=True); lo=lo-lo.min(1,keepdims=True); hi/=np.linalg.norm(hi,axis=1,keepdims=True)+1e-9; lo/=np.linalg.norm(lo,axis=1,keepdims=True)+1e-9
        P[t]=np.c_[hi@T.T+.35*np.c_[lo,lo],np.full(len(x),.5)]
    for lead in (0,.05,.1,.2):
        E={t:steady(p,lead) for t,p in P.items()}; g=grade(E,S,OPEN); print(f'mean {w} s lead {lead} | open, two tools {g.mean():.1f}, BTC {grade(E,S,OPEN,False).mean():.1f} |',' '.join('%.0f'%v for v in g),'| changes a minute %.0f'%np.mean([(np.diff(E[t])!=0).mean()*1200 for t in OPEN]))
