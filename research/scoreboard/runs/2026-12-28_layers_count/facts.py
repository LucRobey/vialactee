"""The real analyser while two tools agree on all four families (songs where that is a quarter of the time): exact number, always the commonest number of the song, within one, exact with every answer 0.5 s later (about live sound), changes a minute; then other_present: right while on / off (5 s of both). facts.py open|check"""
import sys; from agree import *; from collections import Counter
q=[]
for i in (range(1,21,2) if sys.argv[1]=='open' else range(2,21,2)):
    t=f'{i:02d}'; R,A,au,_=truth(t); r=np.load(f'research/scoreboard/output/LayersCountAudioAnalyzer/{t}.npz'); d=lambda k:r[k][::3].astype(float); e,o=d('layers'),d('other_present'); n=min(len(e),len(au)); e,o=e[:n],o[:n]; ok=(au&A['drums']&A['bass']&A['vocal']&A['other'])[:n]; L=sum(R[k].astype(int) for k in FAM)[:n]; g=(au&A['other'])[:n]; y,z=g&R['other'][:n],g&~R['other'][:n]; nan=np.nan
    graded=ok.sum()>=.25*au.sum(); late=np.r_[e[:1].repeat(10),e[:-10]]; both=min(y.sum(),z.sum())>=100
    w=Counter(zip(L[ok],e[ok].astype(int))); w=[(a,b,c) for (a,b),c in w.most_common() if a!=b][:2]
    q.append([100*(e==L)[ok].mean() if graded else nan,100*np.bincount(L[ok]).max()/ok.sum() if graded else nan,100*(abs(e-L)<=1)[ok].mean() if graded else nan,100*(late==L)[ok].mean() if graded else nan,(np.diff(e)!=0).sum()/n*1200,100*o[y].mean() if both else nan,100*(1-o[z]).mean() if both else nan])
    print(t,'exact %.0f, commonest %.0f, within one %.0f, 0.5 s later %.0f, changes a minute %.0f | other on %.0f off %.0f'%tuple(q[-1]),'|',', '.join(f'{a} said {b}: {c/20:.0f} s' for a,b,c in w))
q=np.array(q); print('mean exact %.1f, commonest %.1f, within one %.1f, 0.5 s later %.1f, changes a minute %.0f | other on %.0f off %.0f'%tuple(np.nanmean(q,0)),'| other balanced %.1f'%np.nanmean(q[:,5:].mean(1)))
