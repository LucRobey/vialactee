from fam2 import *; import fam2
torch.set_num_threads(8); fam2.torch.set_num_threads=lambda n:None
S=load2(); c=dict(steps=3500,h=80,jam=.6); m=train2(S,[],**c); torch.save((m[0].state_dict(),m[1],m[2],c),HERE/'fn/final.pt'); print('songs',len(S),'done')
