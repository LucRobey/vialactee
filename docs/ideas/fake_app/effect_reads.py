"""Which music variables change the light of each effect, found by running the real engine code.

  python effect_reads.py <checkout with every mode> <output.json> [effect names]

The 15 Christmas modes live on the branch christmas-antoine; its other modes are those of main (2026-12-23), so a
checkout of that branch covers the 44 effects. Every effect is played on its real segments over an invented 36 s song
(groove, build-up, drop, no kick, no beat, silence). Every variable it asks for is noted. The song is then played
again with that one variable changed: "yes" if a single pixel differs, "no" if none does (asked for, but only as a
spare, or in a case the song does not hold). Weak: a variable that only counts in a case outside the song reads "no".
Four passes: a clear beat, a doubtful beat, and both with the Rise look of the cast effects."""
import sys,os,random,json,collections
root=sys.argv[1];os.chdir(root);sys.path.insert(0,root)
import numpy as np
from types import SimpleNamespace as NS
from utils import heard
from core.Mode_master import Mode_master
from music.MusicSignals import MusicSignals,FIELDS
FPS=30;SECS=36
def truth(f,weak=False):
    """values of every variable at frame f: 0-10 s groove, 10-13 build-up, drop at 13, 13-22 full, 22-27 beat without kick, 27-31 no beat, 31-32 silence gap, 32-36 low"""
    t=f/FPS;r=np.random.RandomState(f)
    silent=30.5<=t<32.5;nobeat=26<=t<33;kickless=22<=t<33;build=10<=t<13;drop=13<=t<14.5
    beats=t*2.0;ph=beats%1;isb=ph<2/FPS-1e-9;kick=isb and not kickless
    e=0 if silent else(.45+.2*np.sin(t)+(.3 if 13<=t<22 else 0));e=float(np.clip(e,0,1))
    fft=np.clip(e*(.5+.5*np.sin(np.arange(16)*.7+t*3))+.05*r.rand(16),0,1.2)*(0 if silent else 1)
    flux=np.where(r.rand(16)>.93,40*r.rand(16),.1*r.rand(16));flux[:3]=(30. if kick else .05);flux=flux*(0 if silent else 1)
    prop=fft/max(fft.sum(),1e-6)
    sal=.8-.6*nobeat;trust=.1 if nobeat else .85
    if weak:nobeat=False;kickless=t>8;trust=.55+.35*float(np.sin(t*.9));sal=.6;kick=isb and not kickless
    real=isb if weak else kick
    L=dict(asserved_fft_band=fft,smoothed_fft_band_values=fft*.9,fft_band_values=fft*1.1,band_flux=flux,band_proportion=prop,band_means=fft*.5,
      chroma_values=r.rand(12),smoothed_chroma_values=r.rand(12),asserved_total_power=e,smoothed_total_power=e,live_asserved_total_power=e,
      beat_phase=ph,beat_count=int(beats),is_beat=isb,is_real_beat=real,is_dropped_beat=False,beat_tag=['Bass/Kick','Snare/Mid','Hi-hat/Cymbal'][int(beats)%3],beat_confidence=trust,beat_trust=trust,
      rhythm_salience=sal,live_rhythm_salience=.8,bpm=120.,is_song_change=False,is_verse_chorus_change=f==390,asserved_novelty=.2,flywheel_status='locked')
    C=dict(energy=e,power=e,tension=(t-10)/3 if build else .1,novelty=.2,salience=sal,beat_trust=trust,scene='BUILDUP' if build else 'DROP_IMPACT' if drop else 'GROOVE' if t<26 else 'CHILL',
      drop_progress=max(0,1-(t-13)/1.5) if drop else 0.,drop_countdown=max(0,13-t) if build else 0.,spectral_tilt=.5*np.sin(t),vertical_center=.5+.3*np.sin(t),salience_gradient=.1*np.sin(t),power_gradient=.1*np.cos(t),
      is_locked=trust>.5,is_syncopated=False,is_real_beat=real,is_silent=silent,is_drop_impact=f==390,is_drop_imminent=12<=t<13,is_structural_cut=f==390,is_rhythmic=not nobeat,is_ambient=t>=26,is_in_pocket=13<=t<22,is_buildup=build,is_power_high=e>.6,live_power=e,live_salience=.8,scene_blend=1.0)
    G={n:None for n in FIELDS}
    G.update(beat=isb,bpm=120.,no_beat=nobeat,bar_position=int(beats)%4+1,beat_strength=.7,kick=.8 if kick else 0.,kick_present=not kickless,kick_level=e*max(0,1-ph*3),drop=f==390,section_change=f==390,buildup=build,silence=silent,
      loudness=e,band_sub=e*.8,band_bass=e*(1-ph),band_mid=e*.6,band_high=e*(.5+.4*np.sin(5*t)),brightness=.5+.3*np.sin(t),fullness=e*.8,drums_level=e*max(0,1-ph*3),bass_level=e*.7,breakdown=22<=t<26)
    return L,C,G
SONGS=[[truth(f,w) for f in range(FPS*SECS)] for w in(False,True)];TR=SONGS[0];LOOK={}
class Rec:
    def __init__(s,name):object.__setattr__(s,'_n',name);object.__setattr__(s,'_v',{})
    def __getattr__(s,k):
        if k.startswith('__'):raise AttributeError(k)
        SEEN.add((s._n,k))
        try:return s._v[k]
        except KeyError:MISS.add((s._n,k));raise AttributeError(k)
SEEN=set();MISS=set()
class Lis(Rec):pass
lis=Lis('listener');ctx=Rec('context');sig=Rec('signals')
def load(f,force=None):
    L,C,G=TR[f];L=dict(L);C=dict(C);G=dict(G)
    if force:
        w,k,v=force;d=dict(listener=L,context=C,signals=G)[w];o=d[k];d[k]=v(o,f)
    ctx.__dict__['_v']=C;sig.__dict__['_v']=G
    lis.__dict__['_v']=dict(L,context=ctx,signals=sig,dt=1/FPS,fps_ratio=2.,nb_of_fft_band=16,luminosite=.8,sensi=.5)
load(0)
infos={"onRaspberry":False,"HARDWARE_MODE":"simulation","printCpuFpsInfo":False,"auto_transition_time":25.0}
mm=Mode_master(lis,infos,np.zeros((785,3),dtype=np.int32),np.zeros((519,3),dtype=np.int32))
cfg=json.load(open('config/modes.json',encoding='utf8'));names=[e['name'] for k in('standard_modes','global_modes') for e in cfg[k]]
def play(name,force=None):
    import zlib;out=[]
    for i,s in enumerate(mm.segments_list):
        if name not in s.modes:continue
        m=s.modes[name];random.seed(i);np.random.seed(i);h=0
        base=type(m)
        try:m=base(m.name,m.segment_name,lis,None,m.indexes,np.zeros_like(m.rgb_list),dict(m.infos,**LOOK))
        except Exception as x:print('ctor',name,x);continue
        for a in('bind_segment_geometry',):
            pass
        if hasattr(m,'bind_segment_geometry'):m.bind_segment_geometry(s.id,s.orientation,s.tags,s.coords_array)
        load(0,force);random.seed(i);np.random.seed(i);m.start();
        if hasattr(m,'_started'):m._started=None
        for f in range(len(TR)):
            load(f,force);m.run();h=zlib.crc32(m.rgb_list.tobytes(),h)
        out.append(h)
    return out
def alts(w,k):
    o=TR[0][dict(listener=0,context=1,signals=2)[w]].get(k)
    if k in('scene',):return[lambda o,f:'GROOVE',lambda o,f:'CHILL',lambda o,f:'BUILDUP',lambda o,f:'DROP_IMPACT']
    if isinstance(o,str):return[lambda o,f:'Bass/Kick',lambda o,f:'Hi-hat/Cymbal',lambda o,f:'Snare/Mid']
    if isinstance(o,np.ndarray):return[lambda o,f:o*0,lambda o,f:o*2+.1]
    if isinstance(o,(bool,np.bool_)):return[lambda o,f:False,lambda o,f:True,lambda o,f:f%20==0]
    if k=='bpm':return[lambda o,f:80.,lambda o,f:170.]
    if k=='beat_count':return[lambda o,f:0,lambda o,f:f//9]
    return[lambda o,f:0.,lambda o,f:1.,lambda o,f:(f%37)/37]
res={}
CON=('dt','fps_ratio','nb_of_fft_band','luminosite','sensi','context','signals')
only=sys.argv[3:]
for n in names:
    if only and n not in only:continue
    yes=set();asked=set();MISS.clear()
    for song in SONGS:
        for look in({},{'look':'rise'}):
            if look and not hasattr(mm.segments_list[0].modes[n],'look'):continue
            TR,LOOK=song,look;SEEN.clear();b=play(n)
            if b!=play(n):print('NOT REPEATABLE',n)
            new={x for x in SEEN if x[1] not in CON and x not in MISS};asked|=new
            for w,k in new-yes:
                if any(play(n,(w,k,a))!=b for a in alts(w,k)):yes.add((w,k))
    yes,no=(sorted(map('.'.join,x)) for x in(yes,asked-yes))
    res[n]=dict(yes=yes,no=no,miss=sorted(map('.'.join,MISS)),segs=len(b));print(n,json.dumps(res[n]),flush=True)
json.dump(res,open(sys.argv[2],'w'),indent=1)
