"""Weights of the candidate, fitted on the ten open songs (run prep.py first).  PY <this file>  prints them, and the size of the fitted error."""
from levels2 import *
N,TAU,TV,LATE,LAM=13,.1,.5,12,1000
X=[];y=[]
for t,d in D.items():
    g=np.clip(d['stem_vocals_db']-d['stem_other_db'],-25,25); f=tim(d,N,TAU,TV); i=np.arange(len(g))*3+LATE; k=int((i<len(f)).sum()); ok=((d['vocals_agree']>.5)&(d['other_agree']>.5)&(d['loud_db']>-50))[:k]; X.append(f[i[:k]][ok]); y.append(g[:k][ok])
X=np.concatenate(X); y=np.concatenate(y); mu,sd=X.mean(0),X.std(0)+1e-9; Z=(X-mu)/sd; w=np.linalg.solve(Z.T@Z+LAM*np.eye(Z.shape[1]),Z.T@(y-y.mean()))/sd; b=y.mean()-mu@w
print('WEIGHTS_SHAPE =',tuple(w[:N-1].round(3).tolist())); print('WEIGHTS_MOVE =',tuple(w[N-1:].round(3).tolist())); print('BIAS_DB =',round(float(b),2)); print('# error dB rms',round(float(np.sqrt(np.mean((X@w+b-y)**2))),1),'of',round(float(y.std()),1))
