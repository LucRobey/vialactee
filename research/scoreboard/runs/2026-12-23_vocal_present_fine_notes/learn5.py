"""learn4.py with a network that looks for the same small patterns at every pitch: two layers of shared filters over (time, notes), causal in time, then the same memory."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import learn4, learn2; from learn4 import *
class ConvNet(nn.Module):
    ch=(12,16)
    def __init__(s,n,h,drop):
        super().__init__(); a,b=s.ch; s.c1=nn.Conv2d(1,a,(3,7),padding=(0,3)); s.c2=nn.Conv2d(a,b,(3,5),padding=(0,2)); m=n//3//4; s.m=m; s.i=nn.Linear(b*m,h); s.g=nn.GRU(h,h,batch_first=True); s.o=nn.Linear(h,1); s.d=nn.Dropout(drop); s.n1=nn.BatchNorm2d(a); s.n2=nn.BatchNorm2d(b)
    def forward(s,x):
        F=nn.functional; y=x[:,None]; y=F.max_pool2d(torch.relu(s.n1(s.c1(F.pad(y,(0,0,2,0))))),(1,3)); y=F.max_pool2d(torch.relu(s.n2(s.c2(F.pad(y,(0,0,2,0))))),(1,4))[...,:s.m]
        y=y.permute(0,2,1,3).flatten(2); return s.o(s.d(s.g(s.d(torch.tanh(s.i(s.d(y)))))[0]))[...,0]
def fold5(a):
    kind,c,i=a; q=Path(__file__).parent/('f5_%s_%d.npz'%(__import__('hashlib').md5((kind+str(c)).encode()).hexdigest()[:8],i))
    if q.exists(): return dict(np.load(q))
    learn4.Net=ConvNet; S=fine(kind); N=sorted(S); hold=ids[i::5]+[n for n in N if n not in ids][i::5]; m=train4(S,hold,**c); P={t:run(m,S[t][0][0]) for t in hold}; np.savez(q,**P); return P
if __name__=='__main__':
    C=[eval(x) for x in sys.argv[1:]]; J=[(k,c,i) for k,c in C for i in range(5)]
    if __import__('os').environ.get('TIME'):
        import time; learn4.Net=ConvNet; S=fine('note'); t=time.time(); train4(S,[],48,6,.2,.3,20); print('s a step',(time.time()-t)/20); sys.exit()
    with ProcessPoolExecutor(int(__import__('os').environ.get('W','10'))) as p: R=list(p.map(fold5,J))
    B={}; q=__import__('hashlib').md5(('band'+str(dict(h=48,late=6,back=.2,eq=.3,steps=1500))).encode()).hexdigest()[:8]; [B.update(np.load(Path(__file__).parent/f'f4_{q}_{i}.npz')) for i in range(5)]
    for j,(k,c) in enumerate(C):
        P={}; [P.update(r) for r in R[j*5:j*5+5]]; S={t:[(None,v[0][1][:min(len(P[t]),len(B[t]))],v[0][2][:min(len(P[t]),len(B[t]))])] for t,v in fine(k).items()}; P={t:P[t][:len(S[t][0][1])] for t in S}
        report('filters on '+k+' '+str(c),P,S); report('  averaged with the 32 bands',{t:(P[t]+B[t][:len(P[t])])/2 for t in S},S)
