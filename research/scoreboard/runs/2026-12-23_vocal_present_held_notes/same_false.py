"""Fair comparison: every version at the threshold that gives today's false voices (mean over the 140 songs outside the truth). Copy next to judge6.py, then PY <this file>."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'research/scoreboard/output/voice'))
from judge6 import *
if __name__=='__main__':
    W0=old('f4','band',{**b,'steps':1500}); F0=old('f5','note',{**b,'steps':2400}); W0['04'],F0['04']=z['mix|w'],z['mix|f']
    g=lambda n,**q:get6('gru' if n=='band' else 'conv',n,{**b,'steps':1500 if n=='band' else 2400,**q})
    Wc,W1,W3=g('band',pv=0,pi=0),g('band'),g('band',pv=.3,pi=.3); F1,F3,F4=g('note'),g('note',pv=.3,pi=.3),g('note',pv=.3,pi=.1)
    A={'today: 32 bands + fine notes':[W0,F0],'same, 32 bands trained again':[Wc,F0],'fine notes of today alone':[F0],'32 bands with held sounds + fine of today':[W1,F0],'32 bands with twice as many + fine of today':[W3,F0],'fine notes with held sounds alone':[F1],'... twice as many':[F3],'... twice as many voices, fewer instruments':[F4],'both with held sounds':[W1,F1],'both, twice as many':[W3,F3],'both, 32 bands normal, fine more voices':[W1,F4]}
    ths=np.arange(.75,3.3,.125); nx=sum(t[0]=='x' for t in S0); nj=sum(t[0]=='j' for t in S0); out=lambda r:(nx*r[:,3]+nj*r[:,5])/(nx+nj)
    base=out(np.array(table([W0,F0],(1.5,),show=False)))[0]; print('false voices outside the truth today: %.2f%%'%base); print('| version | threshold | open false/missed | outside missed | dark singing heard | 04 false/missed | 04 end heard |\n|---|---|---|---|---|---|---|')
    for n,N in A.items():
        r=np.array(table(N,ths,show=False)); o=out(r); q=lambda c:np.interp(-base,-o,c); m=(nx*r[:,4]+nj*r[:,6])/(nx+nj)
        print('| %s | %.2f | %.1f/%.1f | %.1f | %.0f%% | %.1f/%.1f | %.0f%% |'%(n,q(ths),q(r[:,1]),q(r[:,2]),q(m),q(r[:,7]),q(r[:,8]),q(r[:,9]),q(r[:,10])))
    i=slice(int(207.35*20),int(209.35*20)); print('04, 207 to 209 s, mean scores:',{k:round(float(p['04'][i].mean()),1) for k,p in dict(W0=W0,F0=F0,W1=W1,F1=F1).items()})
