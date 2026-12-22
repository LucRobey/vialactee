"""Second look, open songs: smoothing, scale, taking the middle out, and what a fitted mix of features reaches.  PY <this file>"""
from tune import *
def held(d,a=4,b=20,w=6): return low(d['F'][:,a:b],w).sum(1)
print(' '*60,'mean  |  '+'   '.join(graded))
for w in (4,6,8):
    for tau in (0,.05,.1,.2): sc(f'bins 4..19, smallest of {w}, smoothed {tau} s (dB)',lambda d:ema(db(held(d,w=w)),tau))
for w in (4,6,8): 
    for tau in (.05,.1,.2): sc(f'bins 4..19, smallest of {w}, smoothed {tau} s (power)',lambda d:db(ema(held(d,w=w),tau)))
for a,b in ((3,14),(4,12),(4,14),(4,16),(4,24),(5,16)): sc(f'bins {a}..{b-1}, smallest of 6, smoothed 0.1',lambda d:ema(db(held(d,a,b)),.1))
for lo,hi in ((30,70),(35,70),(40,70),(40,75),(45,75),(50,75),(45,70),(50,80)): sc(f'... bins 4..19 on a scale {lo}..{hi}',lambda d:np.clip((ema(db(held(d)),.1)-lo)/(hi-lo),0,1))
mid=lambda d,a,b,w=6:ema(db(low(d['P'][:,a:b],w).sum(1)),.1)
for k in (.2,.35,.5,.7,1): sc(f'low minus {k} x level of bands 5..12',lambda d:ema(db(held(d)),.1)-k*mid(d,4,12))
for k in (.2,.35,.5): sc(f'low minus {k} x level of bands 9..32',lambda d:ema(db(held(d)),.1)-k*mid(d,8,32))
print('what the features could give: least squares fitted on the other songs, tested on the one left out')
def feats(d): return np.column_stack([ema(db(low(d['F'][:,a:b],6).sum(1)),.1) for a,b in ((2,4),(4,6),(6,8),(8,11),(11,15),(15,20),(20,28))]+[mid(d,a,b) for a,b in ((3,6),(6,10),(10,16),(16,24),(24,32))])
X={t:feats(D[t]) for t in graded}
def yy(t): 
    d=D[t]; n=min(len(d['stem_bass_db']),len(X[t])//3); k=(d['bass_agree'][:n]>.5); return X[t][::3][:n][k],d['stem_bass_db'][:n][k]
use=[t for t in graded if t!='07']; W={}
for t in graded:
    A=[];Y=[]
    for u in use:
        if u==t: continue
        x,y=yy(u); A.append((x-x.mean(0))/len(y)**.5); Y.append(np.maximum(y,-70)); Y[-1]=(Y[-1]-Y[-1].mean())/len(y)**.5
    A=np.vstack(A);Y=np.concatenate(Y); W[t]=np.linalg.solve(A.T@A+3*np.eye(A.shape[1]),A.T@Y)
r=[100*grade.follow_score(X[t]@W[t],60.,D[t]['stem_bass_db'],20.,D[t]['bass_agree']>.5)['corr'] for t in graded]
print(f'{"fitted mix of 12 features":60s} {np.mean(r):5.1f} |',*[f'{x:4.0f}' for x in r]); print('weights',np.mean([W[t] for t in graded],0).round(2))
