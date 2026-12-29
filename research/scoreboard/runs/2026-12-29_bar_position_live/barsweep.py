from bareval import *
Z={t:np.zeros(len(rec(t,5)[0])) for t in OPEN}
g=lambda **k:[score(t,5,live(t,Z[t],0,1.,**k),1000.) for t in OPEN]
for D in(1,2,3): print('late',D,'%.1f'%(100*np.mean(g(D=D))))
for hab in(4,8,16,32,64):
    for cap in(6,12,24): x=g(hab=hab,cap=cap); print('habit',hab,'cap',cap,'%.1f'%(100*np.mean(x)),np.round(100*np.array(x)))
