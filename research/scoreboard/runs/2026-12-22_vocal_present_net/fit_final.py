"""The network of the candidate, learned from all the learning songs (49 extra + 10 open, and their backing tracks). Writes VocalPresentNet.npz."""
import sys,time; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from learn2 import *
if __name__=='__main__':
    t=time.time(); S=seqs(); net,mu,sd=train(S,[],48,6,.3,.15,steps=1000,use='bands'); g={k:v.detach().numpy() for k,v in net.state_dict().items()}
    np.savez_compressed(REPO/'research/experiments/models/VocalPresentNet.npz',mean=mu[:32],scale=sd[:32],in_w=g['i.weight'][:,:32],in_b=g['i.bias'],u_w=g['g.weight_ih_l0'],u_b=g['g.bias_ih_l0'],h_w=g['g.weight_hh_l0'],h_b=g['g.bias_hh_l0'],out=g['o.weight'][0],out_b=g['o.bias'])
    # the live code, replayed on a song, must give the same answer as the network
    from research.experiments.models.VocalPresentAudioAnalyzer import VocalPresent; import types
    d=np.load(REPO/'research/scoreboard/output/voice/09.npz'); fr=types.SimpleNamespace(multiband_fft_values=np.zeros(32)); v=VocalPresent(fr,0.); r=types.SimpleNamespace(loudness=1.,vocal_present=None); o=[]
    for k in range(6000):
        fr.multiband_fft_values[:]=d['B'][k]; v.update(k/60,1/60,r)
        if k%3==2: o.append(v.score)
    q=run((net,mu,sd),S['09'][0][0])[:len(o)]; print('largest difference live / network',np.abs(q-np.array(o)).max(),'| seconds',round(time.time()-t))
