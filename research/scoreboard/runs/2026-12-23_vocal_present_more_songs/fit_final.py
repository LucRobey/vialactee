"""The network of the candidate, learned from all 150 songs. Writes music/VocalPresentNet.npz, then replays the live code on a song: same answers."""
import sys,time,types; from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from learn3 import *
if __name__=='__main__':
    t=time.time(); S=allseqs(); net,mu,sd=train(S,[],48,6,.2,.3,steps=2500); g={k:v.detach().numpy() for k,v in net.state_dict().items()}
    np.savez_compressed(REPO/'music/VocalPresentNet.npz',mean=mu,scale=sd,in_w=g['i.weight'],in_b=g['i.bias'],u_w=g['g.weight_ih_l0'],u_b=g['g.bias_ih_l0'],h_w=g['g.weight_hh_l0'],h_b=g['g.bias_hh_l0'],out=g['o.weight'][0],out_b=g['o.bias'])
    from music.VocalPresentSignal import VocalPresentSignal as VocalPresentMore
    d=np.load(REPO/'research/scoreboard/output/voice/09.npz'); fr=types.SimpleNamespace(multiband_fft_values=np.zeros(32)); v=VocalPresentMore(fr,0.); r=types.SimpleNamespace(loudness=1.,vocal_present=None); o=[]
    for k in range(6000):
        fr.multiband_fft_values[:]=d['B'][k]; v.update(k/60,1/60,r)
        if k%3==2: o.append(v.score)
    print('songs',len(S),'| largest difference live / network',np.abs(run((net,mu,sd),S['09'][0][0])[:len(o)]-np.array(o)).max(),'| seconds',round(time.time()-t))
