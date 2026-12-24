"""The fine-notes network learned with the held sounds, alone and averaged with either 32-band network. Same table as judge6.py."""
import sys; from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'research/scoreboard/output/voice'))
from judge6 import *
if __name__=='__main__':
    W0=old('f4','band',{**b,'steps':1500}); F0=old('f5','note',{**b,'steps':2400}); W0['04'],F0['04']=z['mix|w'],z['mix|f']; W1=get6('gru','band',{**b,'steps':1500})
    print('false/missed\ntoday, both networks'); table([W0,F0],(1.5,)); print('today, fine alone'); table([F0],(1.5,2,2.5))
    for q in map(eval,sys.argv[1:]):
        f=get6('conv','note',{**b,'steps':2400,**q}); print('fine network, held sounds',q); table([f],(1.5,2,2.5)); print(' ...with the 32 bands of today'); table([W0,f],(1.25,1.5,1.75,2)); print(' ...with the 32 bands, held sounds'); table([W1,f],(1.25,1.5,1.75,2))
