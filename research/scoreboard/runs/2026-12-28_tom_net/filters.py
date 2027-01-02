import sys,glob,os; from tc import *
def ev(P,late,th,rule):
    E={}
    for t in OPEN:
        p=P[t]; k=fire(p[:,2],th); w=[p[max(0,i-3):i+4].max(0) for i in k]
        if rule: k=np.array([i for i,x in zip(k,w) if x[2]>rule[0]*x[rule[1]]],int)
        E[t]=(np.asarray(k)-late)/60
    return E
for f in [D+'pred_band4h.npz']+sorted(glob.glob(os.path.join(sys.argv[1],'pred_a*.npz'))):
    z=np.load(f); P={t:z[t] for t in OPEN}; late=int(torch.load(f.replace('pred_','net_').replace('.npz','.pt'),weights_only=False)['c'].get('late',6)); r=[]
    for th in(.5,.6,.7,.8,.9,.95):
        for rule in(None,(1,[1]),(1.5,[1]),(1,[0]),(1,[0,1]),(2,[0,1]),(1,[0,1,3])):
            ru=None if rule is None else rule; E=ev(P,late,th,None) if ru is None else {t:v for t,v in ev(P,late,th,(ru[0],ru[1][0])).items()} if len(ru[1])==1 else None
            if E is None:
                E={}
                for t in OPEN: k=fire(P[t][:,2],th); E[t]=(np.array([i for i in k if P[t][max(0,i-3):i+4,2].max()>ru[0]*P[t][max(0,i-3):i+4][:,ru[1]].max()],int)-late)/60
            q=pooled(E,'tom',[t for t in OPEN if t!='03']); a=pooled(E,'tom',OPEN); r.append((q[0],a[0],q[1],q[2],th,rule,' '.join(q[3])))
    r.sort(key=lambda x:-x[0]); print(os.path.basename(f)); [print('  without 03 F1 %.0f, all %.0f, found %.0f right %.0f'%x[:4],*x[4:]) for x in r[:3]]
