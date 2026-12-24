"""Where Is My Mind: when someone sings (the owner's ear), what the detector hears, and how the two networks disagree. After probe.py. PY <this file> from the repository root."""
import json,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
z=np.load('research/scoreboard/output/voice_late/probe.npz'); w,f=z['mix|w'],z['mix|f']; T=np.arange(len(w))/20-.35; on=(w+f)/2>1.5
P=[(i['start'],i['end']) for i in json.load(open('research/truth/labels/04.json',encoding='utf8'))['layers']['vocal_present']['items']]
sm=lambda x:np.convolve(x,np.ones(20)/20,'same')
g,(a,b)=plt.subplots(2,1,figsize=(12,5.6),sharex=True,height_ratios=(1,2.4),dpi=130)
for s,e in P:
    h=on[(T>=s)&(T<e)].mean(); a.barh(1,e-s,left=s,height=.7,color='#8c939c'); b.axvspan(s,e,color='#8c939c',alpha=.18,lw=0)
q=np.flatnonzero(np.diff(np.r_[0,on.astype(int),0]))
for s,e in zip(q[::2],q[1::2]): a.barh(0,(e-s)/20,left=T[s],height=.7,color='#2a78d6')
a.set_yticks([0,1],['detector says voice','someone sings (your ear)']); a.set_ylim(-.6,1.6); a.set_title('Where Is My Mind: the singing after 2:40 is a held "ooh", and it is missed',loc='left',fontsize=13)
b.plot(T,sm(f),color='#1a9e77',lw=1.8,label='network on the finer notes'); b.plot(T,sm(w),color='#d9622b',lw=1.8,label='network on the 32 bands'); b.axhline(1.5,color='#444',lw=1,ls='--'); b.text(1,1.75,'voice above this line (average of the two)',fontsize=9,color='#444')
b.set_ylabel('score (1 s average)'); b.set_ylim(-9,8); b.legend(loc='upper center',ncol=2,frameon=False); b.set_xlim(0,229); b.set_xticks(range(0,229,20),[f'{t//60}:{t%60:02d}' for t in range(0,229,20)])
for x in (a,b): [x.spines[k].set_visible(False) for k in ('top','right')]
plt.tight_layout(); plt.savefig('research/analyzer_trials/voice_held_notes/where_is_my_mind.png')
