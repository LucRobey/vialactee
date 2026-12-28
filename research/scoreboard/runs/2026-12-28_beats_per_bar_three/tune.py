import sys; from live_rule import *
Z={k:v for k,v in Z.items() if (S/'beatfeat_seen'/(k+'.npz')).exists()}; FOUR=[k for k in FOUR if k in Z]
for tau,first in itertools.product((48,64),(16,24,32)):
    L={k:live(Z[k],tau,64,first) for k in Z}
    for on,off in((.15,0),(.2,.05),(.2,0),(.2,-.05),(.2,-.1),(.25,0),(.25,-.05)):
        O={k:switch(L[k],on,off) for k in Z}; t=[100*O[k].mean() for k in SURE3 if k in Z]; f=[100*O[k].mean() for k in FOUR]; ch=np.mean([(np.diff(O[k].astype(int))!=0).sum() for k in SURE3 if k in Z]); print(tau,first,on,off,'threes %.0f%%'%np.mean(t),np.round(t),'changes %.1f'%ch,'| fours wrong %.1f%%, over 10%%: %d of %d'%(np.mean(f),(np.array(f)>10).sum(),len(f)))
