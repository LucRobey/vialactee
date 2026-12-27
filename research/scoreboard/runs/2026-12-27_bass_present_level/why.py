"""Open songs: at the moments the simple rule (mean of bass_level over 0.5 s over 0.54) says bass and both tools say none, what do the tools hear? Medians in dB; `short` = share of those moments inside a rest of under 3 s;
`gap` = how far the bass of each tool is under the mix (18 = the limit of the truth). Then the same for bass missed."""
from learn import *; from tune import tail
for t in OPEN:
    d=np.load(SONGS/f'{t}.npz'); c=np.load(REPO/f'research/truth/tracks/{t}.curves.npz'); y,w,au=labels(t,d,.6); e=third(tail(level(d),.5))>.54; n=min(len(e),len(y)); e,y,w=e[:n],y[:n],w[:n]
    r=M.regions(~y); sh=M.regions_to_mask([x for x in r if x[1]-x[0]<3],n); g=lambda k,m:np.median(M.smooth(c['loud_db'],.5)[:n][m]-M.smooth(c[k],.5)[:n][m]) if m.any() else np.nan
    f,m=e&~y&w,~e&y&w; print(t,'wrongly on %4.0f s of %4.0f, short %3.0f%%, gap %2.0f / %2.0f, other %2.0f, drums %2.0f, bass now %.0f dB'%(f.sum()/20,(~y&w).sum()/20,100*sh[f].mean() if f.any() else 0,g('stem_bass_db',f),g('stem_bass_db_2',f),g('stem_other_db',f),g('stem_drums_db',f),np.median(c['stem_bass_db'][:n][f]) if f.any() else 0),'| missed %4.0f s of %4.0f, gap %2.0f / %2.0f, bass now %.0f dB'%(m.sum()/20,(y&w).sum()/20,g('stem_bass_db',m),g('stem_bass_db_2',m),np.median(c['stem_bass_db'][:n][m]) if m.any() else 0))
