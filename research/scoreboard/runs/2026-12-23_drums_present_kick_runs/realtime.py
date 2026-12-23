"""The graded rule replayed without the look-ahead (no_beat left out, it needs the future), on the 20 songs once the run is checked. PY <this file>"""
from tune import *
for nm,ids in (('open',OPEN),('check',[f'{i:02d}' for i in range(2,21,2)])):
    v=[score(on(s,2,2,2,2,.15,False,True),s) for s in map(load,ids)]; print(nm,'real time: wrongly on %.1f missed %.1f'%tuple(np.nanmean(v,0)),' '.join('%s %.0f/%.0f'%(t,*x) for t,x in zip(ids,v)))
