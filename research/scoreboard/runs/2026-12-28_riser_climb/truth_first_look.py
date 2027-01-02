"""second look at brightness: roll-off of the mix (85% of power above 100 Hz) vs centroid; a steady climb."""
import sys,json,numpy as np; from pathlib import Path; from research.truth import measures as M
sys.path.insert(0,'research/analyzer_trials'); from common import load_tracks
OUT=Path(sys.argv[1])/'rise.npz'
if not OUT.exists():
    R={}
    for t in load_tracks([]):
        y,sr=M.load_mono(str(t['path'])); P,f=M.spectra(y,sr); m=(f>=100)&(f<=16000); c=np.cumsum(P[:,m],1); k=(c>=.85*c[:,-1:]).argmax(1); R[t['id']+'_roll']=np.log2(f[m][k]); R[t['id']+'_cent']=M.centroid_oct(P,f)
        w=np.log(P[:,m]+1e-12); lf=np.log2(f[m]); R[t['id']+'_tilt']=((w*(lf-lf.mean())).sum(1)/((lf-lf.mean())**2).sum())   # slope of the log spectrum: not power weighted
        print(t['id'],flush=True)
    np.savez(OUT,**R)
R=np.load(OUT)
def climb(x,win=4.):
    """per 50 ms: rise over the window, and how steady it is (R2 of a line)"""
    b=M.smooth(np.nan_to_num(x,nan=np.nanmedian(x)),1.); w=int(win*20); n=len(b); t=np.arange(w)-(w-1)/2; st=(t**2).sum(); a=np.full(n,np.nan); r=np.full(n,0.)
    from numpy.lib.stride_tricks import sliding_window_view as V
    v=V(b,w); mu=v.mean(1); s=(v*t).sum(1)/st; ss=((v-mu[:,None])**2).sum(1); a[:n-w+1]=s*w; r[:n-w+1]=s*s*st/(ss+1e-9); return a,r
for t in range(1,21):
    i=f'{t:02d}'; T=json.load(open(f'research/truth/tracks/{i}.json',encoding='utf-8')); a1,r1=climb(R[i+'_cent']); a2,r2=climb(R[i+'_roll']); a3,r3=climb(R[i+'_tilt']); s3=np.nanstd(R[i+'_tilt']); s1=np.nanstd(R[i+'_cent'])
    A=(a1>.7)&(r1>.7); B=(a2>.7)&(r2>.7); C=(a3>s3/s1*.7)&(r3>.7); reg=lambda m:[(round(a),round(b+4)) for a,b in M.regions(m,min_s=.5,bridge_s=1.)]
    print(i,'rule today',[(round(x['start']),round(x['end'])) for x in T['regions']['riser']],'| steady centroid',reg(A),'| and roll-off',reg(A&B),'| and tilt',reg(A&C))
