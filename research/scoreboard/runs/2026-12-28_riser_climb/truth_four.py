import sys,json,numpy as np; from pathlib import Path; from research.truth import measures as M; from numpy.lib.stride_tricks import sliding_window_view as V
O=Path('research/analyzer_trials/output'); OUT=Path(sys.argv[1])/'rise2.npz'; LO=300.
def novoice(t,d):
    k=sorted((O/d/t).glob('*.*')); y=0
    for f in k:
        if f.stem in('drums','bass','other'): a,sr=M.load_mono(str(f)); y=y+a
    return y,sr
if not OUT.exists():
    R={}
    for i in range(1,21):
        t=f'{i:02d}'
        for d in('stems','stems_umx'):
            y,sr=novoice(t,d); P,f=M.spectra(y,sr); m=(f>=LO)&(f<=16000); lf=np.log2(f[m]); R[f'{t}_{d}_p']=M.centroid_oct(P,f,LO); w=np.sqrt(P[:,m]); R[f'{t}_{d}_a']=(w*lf).sum(1)/(w.sum(1)+1e-9); R[f'{t}_{d}_db']=10*np.log10(P[:,m].sum(1)+1e-12)
    np.savez(OUT,**R)
R=np.load(OUT)
def climb(x,win):
    b=M.smooth(x,1.); b=np.nan_to_num(b,nan=np.nanmedian(b)); w=int(win*20); n=len(b); t=np.arange(w)-(w-1)/2; st=(t**2).sum(); a=np.full(n,np.nan); r=np.zeros(n); v=V(b,w); mu=v.mean(1); s=(v*t).sum(1)/st; ss=((v-mu[:,None])**2).sum(1); a[:n-w+1]=s*w; r[:n-w+1]=s*s*st/(ss+1e-9); return a,r
if __name__=='__main__':
  for win,mn in((4,.5),(4,.7),(6,.7)):
    tot=0
    for i in range(1,21):
        t=f'{i:02d}'; q=[]
        for d in('stems','stems_umx'):
            for k in('p','a'): a,r=climb(R[f'{t}_{d}_{k}'],win); q.append((a>(mn if k=='p' else mn*.6))&(r>.75))
        db=np.minimum(M.smooth(R[f'{t}_stems_db'],1.),M.smooth(R[f'{t}_stems_umx_db'],1.)); q0=[M.regions(x,min_s=.3,bridge_s=1.) for x in q]; n=min(map(len,q)); al=np.logical_and.reduce([x[:n] for x in q])&(db[:n]>-45); g=M.regions(al,min_s=.2,bridge_s=1.); tot+=len(g)
        print(win,mn,t,'each alone',[len(x) for x in q0],'all four:',[(round(a),round(b+win)) for a,b in g])
    print('total',tot)
