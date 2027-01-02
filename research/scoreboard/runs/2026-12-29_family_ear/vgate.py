"""vocal_level closed where vocal_present says no: open songs"""
import json,numpy as np; from pathlib import Path; from research.scoreboard import scoreboard as SB, grade; from research.truth import measures as M
OPEN=[f'{i:02d}' for i in range(1,21,2)]; out=Path('research/scoreboard/output/MultiBandOnsetAudioAnalyzer')
spec={s['name']:s for s in SB.SPEC} if isinstance(SB.SPEC,list) else {s['name']:s for s in SB.SPEC['signals']}
def smooth(g,up,down):
    y=np.empty(len(g));s=0.
    for i,v in enumerate(g): s+=(v-s)*(1-np.exp(-1/60/(up if v>s else down))); y[i]=s
    return y
def curves(t): z=np.load(f'research/truth/tracks/{t}.curves.npz'); return {k:z[k] for k in z.files}
R={}
for t in OPEN:
    z=np.load(out/f'{t}.npz',allow_pickle=True); T=json.load(open(f'research/truth/tracks/{t}.json',encoding='utf-8')); C=curves(t); l,p=np.nan_to_num(z['vocal_level'].astype(float)),np.nan_to_num(z['vocal_present'].astype(float)); n=len(l)
    mask=grade.regions_to_mask([(r['start'],r['end']) for r in T['regions']['vocal_present'] if r.get('level')!='W'],n,60.); ok=SB._two_tools_agree('vocal_present',mask,T,C,60.); R[t]=(l,p,mask,ok,T,C)
def hold(p,H):
    q=np.zeros(len(p));last=-1e9
    for i,v in enumerate(p):
        if v: last=i
        q[i]=(i-last)<=H*60
    return q
for name,f in (('today',lambda l,p:l),*((f'heard in the last {H} s, else x{k}',(lambda H,k:lambda l,p:l*(k+(1-k)*smooth(hold(p,H),.05,.3)))(H,k)) for H in(.5,1,2,4,8) for k in(0,.33))):
    row=[]
    for t in OPEN:
        l,p,m,ok,T,C=R[t]; e=f(l,p); g=SB.grade_signal(spec['vocal_level'],e,T,C,60.); off=ok&~m; row.append((100*g['checked'],100*(e[off]>.3).mean() if off.sum()>300 else np.nan,e[ok&m].mean() if (ok&m).sum()>300 else np.nan))
    a=np.array(row,float); print('%-34s'%name,'score %.1f'%np.nanmean(a[:,0]),np.round(a[:,0]),'| over 0.3 with no voice %.1f%%'%np.nanmean(a[:,1]),np.round(a[:,1]),'| level when sung %.2f'%np.nanmean(a[:,2]))
