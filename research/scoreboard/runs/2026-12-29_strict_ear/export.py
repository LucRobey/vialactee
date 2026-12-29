"""strict.pt (fam_final.py) -> music/StrictEarNet.npz for the live code; then the live code hears song 09 and must answer as the network."""
import sys,types; from fam2 import *; H=Path(__file__).resolve().parent
d,mu,sd,c=torch.load(HERE/'fn/strict.pt',weights_only=False); g={k:v.numpy().astype(np.float64) for k,v in d.items()}; o={}
for k in('1','2'):
    s=g[f'n{k}.weight']/np.sqrt(g[f'n{k}.running_var']+1e-5); o[f'c{k}_w']=g[f'c{k}.weight']*s[:,None,None,None]; o[f'c{k}_b']=(g[f'c{k}.bias']-g[f'n{k}.running_mean'])*s+g[f'n{k}.bias']
o.update(mean=mu,scale=sd,in_w=g['i.weight'],in_b=g['i.bias'],u_w=g['g.weight_ih_l0'],u_b=g['g.bias_ih_l0'],h_w=g['g.weight_hh_l0'],h_b=g['g.bias_hh_l0'],out=g['o.weight'][0],out_b=g['o.bias'][:1],all_w=g['o.weight'],all_b=g['o.bias']); np.savez_compressed(H.parents[3]/"music/StrictEarNet.npz",**{k:v.astype(np.float32) for k,v in o.items()})
from candidate_as_graded import StrictEar
S=load2(); X=S['09'][0][:4000]; net=Net2(c['h'],0.); net.load_state_dict(d); net.eval(); want=run((net,mu,sd),norm(X)); fr=types.SimpleNamespace(multiband_fft_values=0,note_bands=0,bass_powers=0); fr.multiband_fft_values,fr.bass_powers,fr.note_bands=np.zeros(32),np.zeros(11),np.zeros(120); e=StrictEar(fr,None); got=[]
for x in X:
    fr.multiband_fft_values,fr.bass_powers,fr.note_bands=np.expm1(x[:32].astype(float)),np.maximum(np.exp(x[32:43].astype(float))-1e-10,0),np.expm1(x[43:].astype(float))
    for _ in range(3): e.listen(1/60)
    got.append(e.out.copy())
w=np.abs(np.array(got)-want).max(1); print("steps over 1e-3:",int((w>1e-3).sum()),"last at",int(np.flatnonzero(w>1e-3).max()) if (w>1e-3).any() else "-"); print('numbers',sum(v.size for v in o.values()),'KB',(H.parents[3]/"music/StrictEarNet.npz").stat().st_size//1024,'| largest difference live / network %.1e'%np.abs(np.array(got)-want).max())
