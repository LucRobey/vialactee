"""FALSE_VOICES.png: share of the time without a voice where vocal_level passes 0.3, before and with the candidate (reads facts_check.txt)."""
import re, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt; from pathlib import Path
H=Path(__file__).parent; L=[l for l in (H/'facts_check.txt').read_text(encoding='utf-8').splitlines() if 'level false' in l]; A,B=[{k:float(v) for k,v in re.findall(r'(\d\d):(\d+)',l)} for l in L]
N={'02':'Hotel California','04':'Where Is My Mind','06':'Bohemian Rhapsody','08':'Pumped Up Kicks','10':'Sugar','12':"Stayin' Alive",'14':'Nightcall','16':'Flashback','18':'Palladium','20':'Nobody Rules the Streets'}
f,a=plt.subplots(figsize=(9,5.4),dpi=150); y=range(len(N))
a.barh([i-.19 for i in y],[A[k] for k in N],.36,color='#f3722c',label='now in the main analyser (mean 5.5%)'); a.barh([i+.19 for i in y],[B[k] for k in N],.36,color='#277de0',label='tried in this run (mean 3.3%)')
for i,k in enumerate(N): a.text(A[k]+.3,i-.19,f'{A[k]:.0f}',va='center',fontsize=8); a.text(B[k]+.3,i+.19,f'{B[k]:.0f}',va='center',fontsize=8)
a.set_yticks(list(y),N.values()); a.invert_yaxis(); a.set_xlabel('% of the time without singing where vocal_level still shows a voice (over 0.3)'); a.set_title('False voices on the ten check songs',loc='left'); a.legend(frameon=False,loc='lower right'); [a.spines[s].set_visible(False) for s in('top','right')]; f.tight_layout(); f.savefig(H/'FALSE_VOICES.png')
