"""Weights of one trained network -> cymbal.npz. export.py net_x.pt threshold(probability). (torch keeps the gates of a GRU in the order reset, update, new.)"""
import sys,math; from pathlib import Path; import numpy as np,torch
d=torch.load(sys.argv[1],weights_only=False); s={k:v.numpy() for k,v in d['s'].items()}; p=float(sys.argv[2])
np.savez(Path(__file__).parent/'cymbal.npz',**{k:np.asarray(v,np.float32) for k,v in dict(mean=d['mu'],scale=d['sd'],in_w=s['i.weight'],in_b=s['i.bias'],u_w=s['g.weight_ih_l0'],u_b=s['g.bias_ih_l0'],h_w=s['g.weight_hh_l0'],h_b=s['g.bias_hh_l0'],out=s['o.weight'][4],out_b=[s['o.bias'][4]],late=[d['c'].get('late',6)],threshold=[math.log(p/(1-p))]).items()})
