"""Third pass, open songs: hold against lateness, then the two ends of the scale.  PY <this file>"""
from tune import *
def raw(d,a,b,w,tau,p=1.): return ema(np.log10((low(d['P'][:,a:b],w)**p).sum(1)+1)*10/p,tau)
def nolag(f,shift):
    z=[]
    for t in ids:
        x=f(D[t])[shift:][::3]; y=D[t]['stem_other_db']; n=min(len(x),len(y)); k=D[t]['other_agree'][:n]>.5; z.append(100*np.corrcoef(x[:n][k],y[:n][k])[0,1])
    return np.mean(z)
if __name__=='__main__':
    print(' '*62,'mean  |  '+'   '.join(ids))
    for b in (10,12,14):
        for w,tau in ((6,0),(6,.05),(9,0),(9,.05)):
            f=lambda d:raw(d,2,b,w,tau); sc(f'bands 3..{b}, smallest of {w}, smoothed {tau}',f); print('      on time (no lag allowed), released earlier by ticks:',{s:round(float(nolag(f,s)),1) for s in (0,2,3,4,5,6,8)})
    v=np.concatenate([raw(d,2,12,9,.05) for d in D.values()]); print('dB values, percentiles 1 5 25 50 75 95 99 100',np.percentile(v,[1,5,25,50,75,95,99,100]).round(1))
    print('per song, median and 99%',{t:np.percentile(raw(D[t],2,12,9,.05),[5,50,99]).round(0).tolist() for t in ids})
    for lo in (20,30,35,40,45,50):
        for hi in (70,75,80): sc(f'bands 3..12, smallest of 9, smoothed .05, scale {lo} to {hi} dB',lambda d:np.clip((raw(d,2,12,9,.05)-lo)/(hi-lo),0,1))
