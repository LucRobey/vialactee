"""One voice moment and one guitar moment of Come Together (open), taken through the formulas; and the cost of one tick.  PY <this file>"""
from levels import *
from research.experiments.models import VoiceTimbreAudioAnalyzer as V
import types,time
d=D['03']; fr=types.SimpleNamespace(multiband_fft_values=np.zeros(32)); s=V.VoiceTimbre(fr,0.0); r=types.SimpleNamespace(loudness=.5,vocal_level=None,other_level=None); T=[]; out=[]
for k in range(len(d['B'])):
    fr.multiband_fft_values[:]=d['B'][k]; a=time.perf_counter(); s.update(k/60,1/60,r); T.append(time.perf_counter()-a); out.append((s.gap_db,s._w_shape@s._shape,s._w_move@s._move,s._voice._db,s._others._db,r.vocal_level,r.other_level))
o=np.array(out); g=d['stem_vocals_db']-d['stem_other_db']; ok=(d['vocals_agree']>.5)&(d['other_agree']>.5)&(d['loud_db']>-50); n=min(len(g),len(o)//3-8)
for name,m in (('voice',ok&(g>10)),('guitar',ok&(g<-10))):
    c=np.convolve(m[:n],np.ones(20),'same'); j=int(np.argmax(c)); x=o[j*3+6]; print(name,f'{j/20:.2f} s: shape {x[1]:+.1f}, movement {x[2]:+.1f}, gap {x[0]:+.1f} dB (truth {g[j]:+.1f}), L voice bands {x[3]:.1f}, L others bands {x[4]:.1f}, vocal_level {x[5]:.2f}, other_level {x[6]:.2f}')
print('cost of a tick, microseconds, median',round(1e6*float(np.median(T)),1))
