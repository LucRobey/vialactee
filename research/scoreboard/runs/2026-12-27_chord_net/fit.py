"""The network of the candidate, learned from all the songs. Writes chord.npz, then plays the live code on song 09: same answers. Usage: fit.py h late steps"""
from learn import *; import types
if __name__=='__main__':
    h,late,steps=(int(x) for x in sys.argv[1:4]); S=seqs(); m=train(S,[],h=h,late=late,steps=steps); g={k:v.detach().numpy() for k,v in m[0].state_dict().items()}
    np.savez_compressed(HERE/'chord.npz',mean=m[1][:1],scale=m[2][:1],in_w=g['i.weight'],in_b=g['i.bias'],u_w=g['g.weight_ih_l0'],u_b=g['g.bias_ih_l0'],h_w=g['g.weight_hh_l0'],h_b=g['g.bias_hh_l0'],out=g['o.weight'],out_b=g['o.bias'])
    from research.experiments.models.ChordNetAudioAnalyzer import Chord,semitone_matrix; sys.path.insert(0,str(REPO/'research/analyzer_trials')); from chord_songs import bank
    c=Chord(0.); d=np.expm1(np.load(SONGS/'09.npz')['semi'].astype(float))[:2000]; o=[]
    for x in d:
        for _ in range(3): c.hear(x)
        o.append(c.scores.copy())
    print('songs',len(S),'| numbers in the network',sum(v.size for v in g.values()),'| largest difference live / network',np.abs(run(m,S['09'][0][:2000])-np.array(o)).max(),'| bands',np.abs(bank()-semitone_matrix(44100,4096)).max())
