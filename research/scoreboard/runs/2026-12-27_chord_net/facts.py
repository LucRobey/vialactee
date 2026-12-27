"""What the real analyser answered: right share of the time where both tools agree, against BTC alone, right root only, the commonest chord of the song always said, real time (the answer 0.3 s later), changes a minute. Usage: facts.py open|check"""
from learn import *; from collections import Counter
from research.scoreboard import grade as G
ids=OPEN if sys.argv[1]=='open' else [f'{i:02d}' for i in range(2,21,2)]; r=[]
for t in ids:
    e=np.load(REPO/f'research/scoreboard/output/ChordNetAudioAnalyzer/{t}.npz')['chord'].astype(object); n=len(e); T=json.loads((REPO/f'research/truth/tracks/{t}.json').read_text(encoding='utf-8'))['chords']; a,b=(G.chord_track(T[k],n,60.) for k in ('items','second')); said=e!=''; ok=(a==b)&said; late=np.r_[np.full(18,'',object),e[:-18]]; root=lambda v:np.array([x.split(':')[0] for x in v],object)
    top=Counter(a[ok]).most_common(1)[0]; ch=lambda v:(v[1:]!=v[:-1]).sum()/n*3600; w=Counter((x,y) for x,y in zip(a[ok],e[ok]) if x!=y).most_common(2); r.append([100*(e==a)[ok].mean(),100*(e==a)[said].mean(),100*(root(e)==root(a))[said].mean(),100*top[1]/ok.sum(),100*(late==a)[ok].mean(),ch(e),ch(a),100*ok.sum()/said.sum()])
    print(t,'two tools %.0f | BTC %.0f | root %.0f | commonest %.0f | real time %.0f | changes a minute %.0f, BTC %.0f | tools agree %.0f%%'%tuple(r[-1]),'|',', '.join(f'{x} heard as {y} {k/60:.0f} s' for (x,y),k in w))
print('mean two tools %.1f | BTC %.1f | root %.1f | commonest %.1f | real time %.1f | changes a minute %.0f, BTC %.0f | tools agree %.0f%%'%tuple(np.mean(r,0)))
