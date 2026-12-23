"""The fine-note network of the candidate, learned from all 150 songs. Writes net.npz beside this file (batch normalisation folded into the filters)."""
import sys,time; from pathlib import Path
H=Path(__file__).resolve().parent; sys.path.insert(0,str(H.parents[1]/'output'/'voice'))
import torch; torch.set_num_threads(6); torch.set_num_threads=lambda n:None
import learn4; from learn5 import *
def learn4_bank():
    sys.path.insert(0,str(REPO/"research/analyzer_trials")); import fine_songs; return fine_songs.BANKS["note"]
if __name__=='__main__':
    t=time.time(); learn4.Net=ConvNet; S=fine('note'); net,mu,sd=train4(S,[],48,6,.2,.3,2400); torch.save((net.state_dict(),mu,sd),Path(H.parents[1]/'output'/'voice'/'fine_final.pt'))
    g={k:v.detach().numpy().astype(np.float64) for k,v in net.state_dict().items()}; o={}
    for c,b in (('c1','n1'),('c2','n2')):
        q=g[b+'.weight']/np.sqrt(g[b+'.running_var']+1e-5); o[c+'_w']=g[c+'.weight']*q[:,None,None,None]; o[c+'_b']=g[c+'.bias']*q+g[b+'.bias']-g[b+'.running_mean']*q
    np.savez_compressed(H/'net.npz',bank=learn4_bank().astype(np.float32),mean=mu,scale=sd,**{k:v.astype(np.float32) for k,v in o.items()},in_w=g['i.weight'].astype(np.float32),in_b=g['i.bias'].astype(np.float32),u_w=g['g.weight_ih_l0'].astype(np.float32),u_b=g['g.bias_ih_l0'].astype(np.float32),h_w=g['g.weight_hh_l0'].astype(np.float32),h_b=g['g.bias_hh_l0'].astype(np.float32),out=g['o.weight'][0].astype(np.float32),out_b=g['o.bias'].astype(np.float32))
    np.savez(H.parents[1]/'output'/'voice'/'fine_final_09.npz',s=run((net,mu,sd),S['09'][0][0])); print('songs',len(S),'seconds',round(time.time()-t))
