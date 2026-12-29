"""LIVE.png: bar_position with live sound, today and candidate, on the 20 songs (numbers of live.py)"""
import re,json; from pathlib import Path; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt, numpy as np
H=Path(__file__).resolve().parent; T={x['id']:x['title'] if 'title' in x else x['file'].rsplit('.',1)[0] for x in json.loads((H.parents[1].parent/'analyzer_trials/tracks.json').read_text(encoding='utf-8'))['tracks']} if (H.parents[1].parent/'analyzer_trials/tracks.json').exists() else {}
fig,ax=plt.subplots(1,2,figsize=(13,5),sharex=True)
for a,f,n in zip(ax,('live_open.txt','live_check.txt'),('Songs used for tuning','Songs never looked at')):
    L=(H/f).read_text(encoding='utf-8').splitlines(); ids=L[0].split()[1:-1]; v=[[float(x) for x in l.split()[2:]] for l in L if ' bar_ ' in l]; y=np.arange(len(ids))[::-1]
    a.hlines(y,v[0][:-1],v[1][:-1],color='#cccccc',lw=3,zorder=1); a.scatter(v[0][:-1],y,s=70,color='#f47230',label=f'today (mean {v[0][-1]:.0f})',zorder=2); a.scatter(v[1][:-1],y,s=70,color='#257de0',label=f'new (mean {v[1][-1]:.0f})',zorder=3)
    a.set_yticks(y,[T.get(i,i)[:30] for i in ids]); a.set_xlim(0,104); a.set_title(n); a.set_xlabel('beats with the right number, %'); a.grid(axis='x',alpha=.3); a.legend(loc='lower center',bbox_to_anchor=(.5,-.32),ncol=2,frameon=False)
    for s in('top','right','left'): a.spines[s].set_visible(False)
fig.suptitle('bar_position with live sound'); fig.tight_layout(); fig.savefig(H/'LIVE.png',dpi=130)
