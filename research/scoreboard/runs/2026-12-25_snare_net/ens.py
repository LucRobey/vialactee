from judge import *
def lg(p): return np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
for N in (['band4'],['band4','band4s'],['band4','band4h'],['band4','band4e'],['band4','band4s','band4e'],['band4','band4s','band4h','band4e']):
    Z=[np.load(D/f'pred_{n}.npz') for n in N]; P={t:1/(1+np.exp(-np.mean([lg(z[t][:,1]) for z in Z],0))) for t in ids}; o=[]
    for th in np.arange(.4,.92,.04):
        r=np.array([[e[k] for k in ('f1','found','right')] for e in (grade.event_score((fire(P[t],th)-4)/60,truth(t)[0],.05,truth(t)[1]) for t in ids)]); o.append((th,r))
    b=max(o,key=lambda x:x[1][:,0].mean()); print(N,'over %.2f'%b[0],(100*b[1].mean(0)).round(1),(100*b[1][:,0]).round(),'| flat:',' '.join('%.0f'%(100*x[1][:,0].mean()) for x in o))
