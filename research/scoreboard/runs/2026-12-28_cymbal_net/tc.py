import torch; from lars import *; from judge import fire; from research.scoreboard import grade
D='C:/Users/lucro/Desktop/vialactee/research/scoreboard/output/snare/'; OPEN=IDS[::2]; COL={'tom':2,'cymbal':4}
def truth(t,piece):
    stem={'cymbal':'cymbals','tom':'toms'}[piece]; q,s=adtof(t); top=max(np.percentile(level(t,stem),99.5),max(np.percentile(level(t,p),99.5) for p in('toms','hihat','cymbals'))-15); h=hits(level(t,stem),top,20,6)[:,0]; a=list(q[piece]); k=list(near(q[piece],s[piece])&near(q[piece],h)); e=s[piece][~near(s[piece],np.array(a))] if len(a) else s[piece]; a+=list(e); k+=[False]*len(e); i=np.argsort(a) if a else []; return (np.array(a)[i],np.array(k)[i]) if a else (np.array([]),np.array([],bool))
def pooled(E,piece,ids):
    H=M_=F=0; rows=[]
    for t in ids:
        a,ok=truth(t,piece); g=grade.event_score(E[t],a,.05,ok); h=round(g['found']*ok.sum()) if ok.sum() else 0; pair=grade.match_events(np.array(E[t]),a,.05)[0]; f=len(E[t])-(pair>=0).sum(); H+=h;M_+=ok.sum();F+=f; rows.append(f"{t}:{100*g['f1']:.0f}({h}/{ok.sum()} f{f})" if ok.sum() else f"{t}:-(f{f})")
    r,p=H/max(1,M_),H/max(1,H+F); return 200*p*r/max(1e-9,p+r),100*r,100*p,rows
if __name__=='__main__':
    print('band4 predictions for',list(np.load(D+'pred_band4.npz'))[:30])
    for piece in('cymbal','tom'):
        for n in('band3','band4','band4h','both2'):
            z=np.load(D+f'pred_{n}.npz'); late=int(torch.load(D+f'net_{n}.pt',weights_only=False)['c'].get('late',2)); b=[]
            for th in(.1,.15,.2,.3,.4,.5,.6,.7,.8): E={t:(fire(z[t][:,COL[piece]],th)-late)/60 for t in OPEN}; b.append((*pooled(E,piece,OPEN),th))
            x=max(b,key=lambda v:v[0]); print(piece,n,'best th',x[4],'F1 %.0f found %.0f right %.0f'%x[:3],' '.join(x[3]))
