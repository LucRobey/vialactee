"""The network of the candidate, learned from all the songs -> net.npz; then the live code hears the fine bands of song 09: same answers."""
from learn import *; import types
if __name__=='__main__':
    S=seqs('shared'); m=train(S,[],'shared',h=48,steps=1500); g={k:v.detach().numpy() for k,v in m[0].state_dict().items()}
    np.savez_compressed(HERE/'net.npz',mean=m[1],scale=m[2],in_w=g['i.weight'],in_b=g['i.bias'],u_w=g['g.weight_ih_l0'],u_b=g['g.bias_ih_l0'],h_w=g['g.weight_hh_l0'],h_b=g['g.bias_hh_l0'],out=g['o.weight'][0],out_b=g['o.bias'])
    from research.experiments.models.VocalLevelNetAudioAnalyzer import VocalLevel; from music.VocalPresentSignal import VocalPresentSignal
    X=np.expm1(np.load(AT/'fine/09.npz')['note'].astype(float))[:3000]; fr=types.SimpleNamespace(multiband_fft_values=np.zeros(32),note_bands=X[0]); v=VocalPresentSignal(fr,0.); c=VocalLevel(v,0.); r=types.SimpleNamespace(loudness=.5,vocal_present=None,vocal_level=None); o=[]; k=0
    for x in X:
        for _ in range(3): fr.note_bands=x; v.update(k/60,1/60,r); c.update(k/60,1/60,r); k+=1
        o.append(c.target)
    print('songs',len(S),'| numbers',sum(q.size for q in g.values()),'| largest difference live / network %.1e'%np.abs(run(m,S['09'][0][:3000])-np.array(o)).max())
