import json,sys,numpy as np; from research.truth import measures as M; from research.scoreboard import grade as G
FAM={'drums':'drums','bass':'bass','vocal':'vocals','other':'other'}; P='research/scoreboard/output/MultiBandOnsetAudioAnalyzer/'
def truth(t):
    T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); c=np.load(f'research/truth/tracks/{t}.curves.npz'); l=c['loud_db']; n=len(l); R={};A={}
    for k,s in FAM.items():
        r=[x for x in T['regions'].get(k+'_present',[]) if x.get('level')!='W']; R[k]=G.regions_to_mask([(x['start'],x['end']) for x in r],n,20.)
        ear=T.get('owner',{}).get('layers',{}).get(k+'_present',{}).get('reviewed',False)
        a=np.ones(n,bool) if ear else M.presence_agreement(c[f'stem_{s}_db'],c[f'stem_{s}_db_2'],l,M.STEM_REL_DB[s])>.5
        if k=='drums' and not ear: a&=G.regions_to_mask([(x['start'],x['end']) for x in T['regions'].get('kick_present',[])],n,20.)==R[k]
        A[k]=a
    return R,A,l>-50,c
if __name__=='__main__':
    q=[]
    for i in range(1,21):
        t=f'{i:02d}'; R,A,au,c=truth(t); all_=au&A['drums']&A['bass']&A['vocal']&A['other']; L=sum(R[k].astype(int) for k in FAM); r=np.load(P+t+'.npz'); n=len(au); d=lambda x:np.nan_to_num(x[::3].astype(float))[:n]; pad=lambda x:np.r_[x,np.zeros(n-len(x))]
        o=pad(d(r['other_level'])); no=au&A['other']&~R['other']; yes=au&A['other']&R['other']
        three=sum(pad(d(r[k+'_present']))>0 for k in('drums','bass','vocal')); 
        out=[100*all_.sum()/au.sum(),no.sum()/20,yes.sum()/20,o[no].mean() if no.any() else np.nan,o[yes].mean(),100*np.bincount(L[all_],minlength=5).max()/max(1,all_.sum())]
        for th in (.2,.3,.4,.5): out.append(100*(three+(o>th)==L)[all_].mean() if all_.any() else np.nan)
        q.append(out)
        if i%2: print(t,'all four agree %.0f%% | other off %.0f s on %.0f s, level %.2f / %.2f | commonest %.0f | three + (level > .2 .3 .4 .5): %.0f %.0f %.0f %.0f'%tuple(out),'| in truth',np.round(np.bincount(L[all_],minlength=5)/max(1,all_.sum()),2))
        else: print(t,'all four agree %.0f%% | other off %.0f s on %.0f s'%tuple(out[:3]))
    print('open mean',np.round(np.nanmean(np.array(q)[::2],0),1))
