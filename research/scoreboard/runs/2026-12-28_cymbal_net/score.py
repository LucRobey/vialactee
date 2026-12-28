import sys; from tc import *; import glob,os
if __name__=='__main__':
    for piece in('cymbal','tom'):
        for f in [D+'pred_band4.npz',D+'pred_band4h.npz']+sorted(glob.glob(os.path.join(sys.argv[1],'pred_*.npz'))):
            z=np.load(f); late=int(torch.load(f.replace('pred_','net_').replace('.npz','.pt'),weights_only=False)['c'].get('late',2 if 'snare' in f else 6)); b=[]
            for th in(.2,.3,.4,.5,.6,.7,.8,.9): E={t:(fire(z[t][:,COL[piece]],th)-late)/60 for t in OPEN}; p=pooled(E,piece,OPEN); q=pooled(E,piece,[t for t in OPEN if t!='03']); m=[float(x.split(':')[1].split('(')[0]) for x in p[3] if ':-' not in x and int(x.split('/')[1].split()[0])>=8]; b.append((np.mean(m),*p,q[0],th))
            x=max(b,key=lambda v:v[0]+v[1]); print(piece,os.path.basename(f)[5:-4],'th',x[6],'songs %.0f pooled %.0f (found %.0f right %.0f) without 03 %.0f |'%(x[0],x[1],x[2],x[3],x[5]),' '.join(x[4]))
