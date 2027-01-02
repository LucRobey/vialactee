"""The strict network, learned from all the songs for learning (the ten open ones included). -> fn/strict.pt"""
from fam3 import *; import fam3
torch.set_num_threads(8); fam3.torch.set_num_threads=lambda n:None
S=load2(); c=dict(steps=3500,h=80,jam=.6,over=12.); m=train2(S,[],**c); torch.save((m[0].state_dict(),m[1],m[2],c),HERE/'fn/strict.pt'); print('songs',len(S),'done')
