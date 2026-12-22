"""False voice and missed singing, song by song, in real time (facts.py)."""
import sys,json; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); from facts import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T=json.load(open(REPO/'research/analyzer_trials/tracks.json',encoding='utf-8'))['tracks']; nm={x['id']:x['file'].rsplit('.',1)[0].split(' - ')[0].split(' (')[0].strip('_')[:26] for x in T}
A=[f'{i:02d}' for i in range(1,21,2)]; B=[f'{i:02d}' for i in range(2,21,2)]; V={t:song(t)['live'] for t in A+B}
f,ax=plt.subplots(1,2,figsize=(13,7),facecolor='#fcfcfb',sharex=True)
for q,(ids,tt) in enumerate(((B,'10 check songs, never used for learning'),(A,'10 tuning songs, learned from: flattering'))):
    a=ax[q]; a.set_facecolor('#fcfcfb')
    for i,t in enumerate(ids):
        for v,dy,c,l in ((V[t][0],-.2,'#e34948','Voice reported when nobody sings (% of that time)'),(V[t][1],.2,'#2a78d6','Singing missed (% of that time)')):
            if np.isnan(v): a.text(1,i+dy,'under 10 s of singing' if dy>0 else 'sung almost throughout',va='center',fontsize=9,color='#52514e'); continue
            a.barh(i+dy,v,.36,color=c,label=l if i==0 else None); a.text(v+1,i+dy,f'{v:.0f}%',va='center',fontsize=9,color='#0b0b0b')
    a.set_yticks(range(10),[nm[t] for t in ids]); a.invert_yaxis(); a.set_xlim(0,100); a.set_title(tt,loc='left',fontsize=11,color='#0b0b0b'); a.grid(axis='x',color='#e6e5e1',lw=.8); a.set_axisbelow(True); a.tick_params(length=0,colors='#0b0b0b')
    for s in a.spines.values(): s.set_visible(False)
h,l=ax[0].get_legend_handles_labels(); f.legend(h,l,loc='upper left',bbox_to_anchor=(.01,.94),ncol=2,frameon=False,fontsize=10)
f.suptitle('Is someone singing? The new detector, song by song, without look-ahead',x=.015,ha='left',fontsize=14,color='#0b0b0b'); f.tight_layout(rect=(0,0,1,.92)); f.savefig(Path(__file__).with_name('SONGS_vocal_present.png'),dpi=150)
