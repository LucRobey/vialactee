"""Today and candidate, per song: share of the time without a voice where the level passes 0.3; `vocal_present` false and missed, as with live sound (0.35 s later than the recording) and as recorded.  facts.py open|check"""
import sys,json; import numpy as np; from pathlib import Path; from research.scoreboard import scoreboard as SB, grade as G
ids=[f'{i:02d}' for i in (range(1,21,2) if sys.argv[1]=='open' else range(2,21,2))]; O=Path('research/scoreboard/output')
for m in('MultiBandOnsetAudioAnalyzer','StrictPresentAudioAnalyzer'):
    q=[]
    for t in ids:
        r=np.load(O/m/f'{t}.npz'); z=np.load(f'research/truth/tracks/{t}.curves.npz'); C={k:z[k] for k in z.files}; T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); d=lambda x:np.nan_to_num(x[:len(x)//3*3].astype(float)).reshape(-1,3).mean(1); e=d(r['vocal_level']); n=min(len(e),len(C['loud_db'])); a,b,l=(C[k][:n] for k in('stem_vocals_db','stem_vocals_db_2','loud_db')); no=(l>-50)&(a<-50)&(b<-47); e=e[:n]; yes=(l>-50)&(a>-30)&(b>-30)
        N=len(r['vocal_present']); mk=G.regions_to_mask([(x['start'],x['end']) for x in T['regions'].get('vocal_present',[]) if x.get('level')!='W'],N,60.); ok=SB._two_tools_agree('vocal_present',mk,T,C,60.); v=np.nan_to_num(r['vocal_present'].astype(float))>0; row=[100*(e[no]>.3).mean() if no.sum()>200 else np.nan,100*(e[yes]<.15).mean() if yes.sum()>200 else np.nan]
        for s in(0,21): w=np.r_[np.zeros(s,bool),v[:N-s]]; row+=[100*w[ok&~mk].mean() if (ok&~mk).sum()>600 else np.nan,100*(~w[ok&mk]).mean() if (ok&mk).sum()>600 else np.nan]
        q.append(row)
    q=np.array(q); print(m,'| level: over 0.3 with no voice %.1f%%, under 0.15 while sung %.1f%% | present: false %.1f missed %.1f | live: false %.1f missed %.1f'%tuple(np.nanmean(q,0)))
    for j,k in enumerate(('level false','level lost','present false','present missed')): print('   %-15s'%k,' '.join(f'{i}:{x:.0f}' for i,x in zip(ids,q[:,j])))
