"""What costs nothing: vocal_present x loudness, band_mid, from the recordings of the main analyser (it learned from the open songs: flattering)."""
from learn import *; ids=OPEN if sys.argv[1]=='open' else [f'{i:02d}' for i in range(2,21,2)]
for name,f in (('vocal_present x loudness',lambda r:np.nan_to_num(r['vocal_present'].astype(float))*np.nan_to_num(r['loudness'])),('band_mid',lambda r:np.nan_to_num(r['band_mid'])),('loudness',lambda r:np.nan_to_num(r['loudness']))):
    q=[]
    for t in ids: e=f(np.load(REPO/f'research/scoreboard/output/MultiBandOnsetAudioAnalyzer/{t}.npz')); n=len(e)//3; q.append(score(e[:n*3].reshape(-1,3).mean(1),t))
    q=np.array(q); print(name,sys.argv[1],'%.1f late %.0f ms | no voice reads %.0f, voice %.0f |'%tuple(np.nanmean(q,0)),' '.join('%.0f'%x for x in q[:,0]))
