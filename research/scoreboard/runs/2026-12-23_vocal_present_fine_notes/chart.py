"""The 10 check songs, detector in production against this one, in real time (facts.py of both runs)."""
import sys,json,importlib.util; from pathlib import Path
H=Path(__file__).resolve().parent
def mod(p): s=importlib.util.spec_from_file_location(p.parent.name.replace('-','_'),p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
new=mod(H/'facts.py'); old=mod(H.parent/'2026-12-23_vocal_present_more_songs'/'facts.py')
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T=json.load(open(new.REPO/'research/analyzer_trials/tracks.json',encoding='utf-8'))['tracks']; nm={x['id']:x['file'].rsplit('.',1)[0].split(' - ')[0].split(' (')[0].strip('_')[:26] for x in T}
B=[f'{i:02d}' for i in range(2,21,2)]; V=[{t:m.song(t)['live'] for t in B} for m in (old,new)]
f,ax=plt.subplots(1,2,figsize=(13,6.6),facecolor='#fcfcfb',sharey=True)
for q,tt in enumerate(('Voice reported when nobody sings (% of that time)','Singing missed (% of that time)')):
    a=ax[q]; a.set_facecolor('#fcfcfb')
    for i,t in enumerate(B+['mean']):
        for k,(dy,c,l) in enumerate(((-.2,'#b9b8b3','In the analyser now, 32 bands'),(.2,'#2a78d6','With finer notes added'))):
            v=np.nanmean([V[k][u][q] for u in B]) if t=='mean' else V[k][t][q]
            if np.isnan(v):
                if k: a.text(1,i,'under 10 s of singing',va='center',fontsize=9,color='#52514e')
                continue
            a.barh(i+dy,v,.36,color=c,label=l if i==0 else None); a.text(v+1,i+dy,f'{v:.0f}%',va='center',fontsize=9,color='#0b0b0b',bbox=dict(fc='#fcfcfb',ec='none',pad=.8))
    a.axvline((10,30)[q],color='#52514e',lw=1,ls=(0,(4,3))); a.text((10,30)[q]+.8,-.72,'my limit for the average',fontsize=8.5,color='#52514e',va='center')
    a.set_xlim(0,90); a.set_title(tt,loc='left',fontsize=11,color='#0b0b0b',pad=12); a.grid(axis='x',color='#e6e5e1',lw=.8); a.set_axisbelow(True); a.tick_params(length=0,colors='#0b0b0b')
    for s in a.spines.values(): s.set_visible(False)
ax[0].set_yticks(range(11),[nm[t] for t in B]+['Average']); ax[0].invert_yaxis(); ax[0].set_ylim(10.6,-1)
h,l=ax[0].get_legend_handles_labels(); f.legend(h,l,loc='upper left',bbox_to_anchor=(.01,.94),ncol=2,frameon=False,fontsize=10)
f.suptitle('Is someone singing? The 10 check songs, never used for learning, without look-ahead',x=.015,ha='left',fontsize=14,color='#0b0b0b'); f.tight_layout(rect=(0,0,1,.91)); f.savefig(H/'SONGS_vocal_present.png',dpi=150)
