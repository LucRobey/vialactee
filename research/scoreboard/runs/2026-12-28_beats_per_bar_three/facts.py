"""The real analyser on the first 150 s of the songs with a known count: share of the time it says 3. facts.py <folder of trackers.py> <folder of songs looked at> <out> [processes]"""
import sys,json,collections; import numpy as np; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
def label(d):
    b,w=map(np.array,d['bt']); c=np.diff([np.abs(b-x).argmin() for x in w]) if len(b) and len(w)>3 else []
    if not len(c): return 0
    m,n=collections.Counter(np.asarray(c).tolist()).most_common(1)[0]; o=np.array(d['bn']); q=int(o[:,1].max()) if len(o) else 0; return 3 if m==3 or (m==6 and n/len(c)>=.7) else 4 if m==4 and q==4 else 0
def one(a):
    j,out,live=a; q=Path(out)/(Path(j).stem+('_live' if live else '')+'.npy')
    if not q.exists():
        from research.scoreboard.record import record_track; from research.analyzer_trials.common import load_audio; from research.experiments.models.BeatsPerBarAudioAnalyzer import BeatsPerBarAudioAnalyzer
        y,_=load_audio(json.loads(Path(j).read_text(encoding='utf-8'))['file'],sr=44100,mono=True); np.save(q,record_track(y[0][:44100*150],analyzer_class=BeatsPerBarAudioAnalyzer,**({'lookahead':0.} if live else {}))['beats_per_bar'])
    return Path(j).stem,np.load(q)
if __name__=='__main__':
    L={str(f):label(json.loads(f.read_text(encoding='utf-8'))) for f in sorted(Path(sys.argv[1]).glob('*.json'))}; Path(sys.argv[3]).mkdir(exist_ok=True); seen={p.stem for p in Path(sys.argv[2]).glob('*.npz')}; J=[(j,sys.argv[3],False) for j,v in L.items() if v]+[(j,sys.argv[3],True) for j,v in L.items() if v==3]
    with ProcessPoolExecutor(int(sys.argv[4])) as e: V=list(e.map(one,J))
    lab={Path(j).stem:v for j,v in L.items()}; n=sum(1 for v in L.values() if v)
    for name,rows in(('songs in three, share of the time it says 3',[(s,100*np.nanmean(v==3)) for s,v in V[:n] if lab[s]==3]),('the same with live sound (no look-ahead)',[(s,100*np.nanmean(v==3)) for s,v in V[n:]])): print(name,'mean %.0f |'%np.mean([x for _,x in rows]),', '.join('%s %.0f%s'%(s,x,'' if s in seen else ' (check)') for s,x in rows))
    for name,k in(('looked at',True),('CHECK',False)):
        r=[(100*np.nanmean(v==3),s) for s,v in V[:n] if lab[s]==4 and (s in seen)==k]; print('songs in four,',name,len(r),'songs: says 3 %.1f%% of the time; over 10%% of the time in %d:'%(np.mean([x for x,_ in r]),sum(x>10 for x,_ in r)),', '.join('%s %.0f'%(s,x) for x,s in sorted(r,reverse=True)[:8] if x>0))
