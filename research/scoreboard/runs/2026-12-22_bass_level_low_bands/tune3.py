"""Last look, open songs: front-end bands instead of FFT bins, bin limits, and the scale.  PY <this file>"""
from tune import *
print(' '*60,'mean  |  '+'   '.join(graded))
def f(d,a,b,w,tau): return ema(db(low(d['F'][:,a:b],w).sum(1)),tau)
for n in (1,2,3,4):
    for w in (6,9): sc(f'front-end bands 1..{n}, smallest of {w}, smoothed 0.1',lambda d:ema(db(low(d['P'][:,:n],w).sum(1)),.1))
for a,b in ((5,12),(5,14),(5,16),(5,18),(6,14),(6,16),(6,18)): sc(f'bins {a}..{b-1} ({a*10.77:.0f}-{(b-1)*10.77:.0f} Hz), smallest of 6, 0.1',lambda d:f(d,a,b,6,.1))
for w in (5,6,7,8): 
    for tau in (.1,.15): sc(f'bins 5..15, smallest of {w}, smoothed {tau}',lambda d:f(d,5,16,w,tau))
v=np.concatenate([f(D[t],5,16,6,.1) for t in ids]); print('dB percentiles 1 5 25 50 75 95 99 100:',np.percentile(v,[1,5,25,50,75,95,99,100]).round(1))
for lo in (0,5,10,15,20,25,30):
    for hi in (50,55,60): sc(f'bins 5..15, 6, 0.1, scale {lo}..{hi}',lambda d:np.clip((f(d,5,16,6,.1)-lo)/(hi-lo),0,1))
