"""One set of constants for both clocks? And leave-one-song-out choice, to see how much the choice itself flatters the score. OPEN songs only."""
from tune import *
S={t:load(t) for t in OPEN}; P=list(itertools.product((2,4,6),(2,4),(1.5,2,3,4),((0,0),(2,.05),(2,.1),(2,.15),(2,.2)),(False,True)))
V={(p,l):np.array([score(on(s,p[0],p[1],p[2],*p[3],p[4] and not l,l),s) for s in S.values()]) for p in P for l in (False,True)}
c=lambda v:np.nansum(np.nanmean(v,0)); rows=sorted(P,key=lambda p:c(V[p,False])+c(V[p,True]))
print('same constants, look-ahead then real time (no_beat needs the look-ahead: left out in real time)')
for p in rows[:6]: print(' ',p,'%.1f/%.1f'%tuple(np.nanmean(V[p,False],0)),'| %.1f/%.1f'%tuple(np.nanmean(V[p,True],0)))
for l in (False,True):
    o=[]
    for i in range(len(OPEN)):
        q=[j for j in range(len(OPEN)) if j!=i]; b=min(P,key=lambda p:c(V[p,l][q])); o.append(V[b,l][i])
    print('real time' if l else 'look-ahead','chosen without the song: wrongly on %.1f missed %.1f'%tuple(np.nanmean(o,0)))
def late(e,s):
    y,ok=s['y'],s['ok']; o=[[],[]]
    for j in np.flatnonzero(np.diff(y.astype(int))):
        if j<60 or j>len(y)-120 or not ok[j-20:j+40].all() or y[j+1:j+60].mean()not in(0,1): continue
        w=np.flatnonzero(e[j-40:j+120]==y[j+1]); w=[x for x in w if e[j-40+x:j-40+x+20].mean()in(0,1)]
        if w: o[0 if y[j+1] else 1].append((w[0]-40)/20)
    return o
for nm,a in (('look-ahead',(6,4,4,2,.15,True,False)),('real time',(2,2,1.5,2,.15,False,True))):
    L=[late(on(s,*a),s) for s in S.values()]; print(nm,'late on/off (s, median)',*[(round(float(np.median(sum((l[q] for l in L),[]))),2),len(sum((l[q] for l in L),[]))) for q in (0,1)], 'switches',sum(int(np.abs(np.diff(on(s,*a).astype(int))).sum()) for s in S.values()),'truth',sum(int(np.abs(np.diff(s['y'].astype(int))).sum()) for s in S.values()))
