"""The network of the candidate, learned from all 59 songs (`fewb`, 32 values, 1200 steps). Writes bass.npz, then plays the live code on song 09: same answers."""
from learn import *; import types
if __name__=='__main__':
    S=seqs('fewb'); m=train(S,[],h=32,steps=1200); g={k:v.detach().numpy() for k,v in m[0].state_dict().items()}
    np.savez_compressed(HERE/'bass.npz',mean=m[1],scale=m[2],in_w=g['i.weight'],in_b=g['i.bias'],u_w=g['g.weight_ih_l0'],u_b=g['g.bias_ih_l0'],h_w=g['g.weight_hh_l0'],h_b=g['g.bias_hh_l0'],out=g['o.weight'][0],out_b=g['o.bias'])
    from candidate_as_graded import BassPresent
    d=np.load(SONGS/'09.npz'); fr=types.SimpleNamespace(multiband_fft_values=np.zeros(32),bass_powers=np.zeros(11)); v=BassPresent(fr,0.); r=types.SimpleNamespace(loudness=1.,bass_present=None); o=[]
    for k in range(6000):
        fr.multiband_fft_values[:]=d['band'][k]; fr.bass_powers[:]=np.exp(d['low'][k,5:16].astype(float)); v.update(k/60,1/60,r)
        if k%3==2: o.append(v.net)
    e=np.abs(run(m,S['09'][0][0])[:2000]-np.array(o)); print('songs',len(S),'| largest difference live / network',e.max(),'after the first 10 s',e[200:].max())
