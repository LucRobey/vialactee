"""The Music Analyser page: what is heard, what is seen and what is written must be the same music, at the same moment."""
import pathlib
from playwright.sync_api import sync_playwright
url = pathlib.Path(__file__).with_name('index.html').resolve().as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge', args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])
    pg = b.new_page(viewport={'width': 1440, 'height': 900}); pg.set_default_timeout(4000); e = []; bad = 0
    pg.on('pageerror', lambda x: e.append(str(x))); pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    pg.goto(url, wait_until='domcontentloaded'); pg.wait_for_timeout(300); J = lambda q, *a: pg.evaluate(q, *a)

    def ok(n, v, more=''):
        global bad
        bad += v is not True; print('PASS' if v is True else 'FAIL', n, more)
    new = lambda: J("FAKE.reset();R.win='';FAKE.run('sec','music')")
    # time runs by hand: n seconds, 60 pictures a second
    J("void(window.go=(s,f)=>{const o=[];for(let i=0;i<s*60;i++){window.CLK=(window.CLK||1e7)+1000/60;tlast=CLK-1000/60;step(CLK);f&&o.push(f())}tlast=performance.now();return o})")
    # the sound itself
    ms = J("async()=>{const t=performance.now();await drawSong();return performance.now()-t}"); ok('the song is ready in less than 2 seconds', ms < 2000, f'{ms:.0f} ms')
    r = J("""async()=>{const b=SND.buf=await drawSong(),x=b.getChannelData(0),sr=b.sampleRate,sp=60/SBPM,peak=x.reduce((m,v)=>Math.max(m,Math.abs(v)),0),
      rms=(a,z)=>{let s=0;a=Math.max(0,a*sr|0);z=z*sr|0;for(let i=a;i<z;i++)s+=x[i]*x[i];return Math.sqrt(s/(z-a))},
      hits=NOTES.filter(n=>n[1]=='kick'&&n[0]>16).map(n=>n[0]*sp);let best=[-1,0];for(let l=-60;l<=60;l+=2){const v=hits.reduce((s,t)=>s+rms(t+l/1000,t+l/1000+.02)-rms(t+l/1000-.02,t+l/1000),0);if(v>best[0])best=[v,l]}
      return{peak,len:b.duration-SLEN*sp,lag:best[1],lv:Object.fromEntries(PARTS.map(q=>[q.n,+rms(q.at*sp,(q.at+q.len)*sp).toFixed(3)]))}}""")
    ok('the drums leave the speakers where the notes say, within 15 ms', abs(r['lag']) <= 15, f"{r['lag']} ms over all kicks")
    ok('the sound does not saturate, and loops without a gap', r['peak'] < 1 and abs(r['len']) < .001, f"peak {r['peak']:.2f}")
    ok('the Drop is the loudest part, the Intro and the Breakdown are the softest', max(r['lv'], key=r['lv'].get) == 'Drop' and set(sorted(r['lv'], key=r['lv'].get)[:2]) == {'Intro', 'Breakdown'}, r['lv'])
    # the picture
    new(); J("FAKE.run('part','Groove')"); d = J("(()=>{const o=go(14,()=>[R.phase,R.sb,TR.at(-1).beat,TR.at(-1).kick]);const m=[];o.forEach((q,i)=>{if(q[3]&&i>60&&i<o.length-60){let k=99;o.forEach((z,j)=>{if(z[2])k=Math.min(k,Math.abs(i-j))});m.push(k)}});return m})()")
    ok('every ball of the drums is on a beat line', len(d) > 20 and max(d) <= 1, f'{len(d)} kicks, at most {max(d)} picture apart')
    J("(()=>{R.bpm=100;R.hand=true})()"); d = J("(()=>{const o=go(8,()=>Math.abs(R.sb-R.phase-Math.round(R.sb-R.phase)));return Math.max(...o)})()"); J("render()")
    ok('a wrong tempo by hand moves the lines off the drums', d > .3); pg.click('[data-a=autobpm]:visible'); d = J("go(3,()=>Math.abs(R.sb-R.phase-Math.round(R.sb-R.phase))).at(-1)")
    ok('Automatic tempo puts them back', d < .02, f'{d:.3f} beat')
    new(); J("FAKE.run('part','Drop');go(1);FAKE.run('resync');go(1)"); ok('Resync leaves the lines on the drums', J("Math.abs(R.sb-R.phase-Math.round(R.sb-R.phase))") < .05)
    # the words
    new(); J("sig.nok=99"); w = {}
    for part in ('Intro', 'Groove', 'Voice', 'Breakdown', 'Build-up', 'Drop'):
        J("n=>{FAKE.run('part',n);go(4)}", part); w[part] = J("[LIVE.mood(),LIVE.words()]")
    ok('the words name who plays', 'voice' not in w['Groove'][1] and 'a voice' in w['Voice'][1] and 'drums' not in w['Breakdown'][1] and all(x in w['Drop'][1] for x in ('drums', 'bass', 'Loud')), {k: v[1] for k, v in w.items()})
    ok('and the moment', [w[k][0] for k in w] == ['Calm', 'Groove', 'Groove', 'Breakdown', 'Build-up?', 'Full power'], [v[0] for v in w.values()])
    m = J("(()=>{R.sb=0;R.phase=0;sig.nok=99;go(3);return go(68,()=>sig.mark).filter(Boolean)})()"); ok('one song, one name for each change, no flicker', m == ['Groove', 'Breakdown', 'Build-up?', 'Full power', 'Breakdown', 'Groove'] or m == ['Groove', 'Breakdown', 'Build-up?', 'Full power', 'Breakdown'] or m == ['Groove', 'Breakdown', 'Build-up?', 'Full power'], m)
    J("(()=>{D.o.agc=false;D.o.gain=0;go(1)})()"); ok('no input: it says Silence, and nothing moves', J("LIVE.mood()") == 'Silence' and J("sig.loud+sig.drums+sig.voice") == 0)
    # the sound and the picture together, in real time
    new(); a = J("JSON.stringify(D.st)"); J("FAKE.run('part','Groove')"); pg.click('[data-a=sound]:visible'); pg.wait_for_function("SND.on", timeout=20000); pg.wait_for_timeout(1500)
    v = J("""async()=>{const o=[];for(let i=0;i<60;i++){await new Promise(requestAnimationFrame);const heard=((SND.ctx.currentTime-SND.t0-(SND.ctx.outputLatency||0))*SBPM/60);const x=R.phase-heard;o.push(Math.abs(x-Math.round(x))*60/SBPM*1000)}return o.sort((a,b)=>a-b)}""")
    ok('sound on: the beat seen is the beat heard, within 40 ms, 9 times in 10', v[53] < 40, f'middle {v[30]:.0f} ms, 9 in 10 under {v[53]:.0f} ms')
    J("FAKE.run('sec','list')"); ok('it goes on when another page opens', J("SND.on") is True); J("FAKE.run('sec','music')")
    J("FAKE.run('part','Intro')"); pg.wait_for_timeout(900); lo = J("sig.en"); J("FAKE.run('part','Drop')"); pg.wait_for_timeout(1500); ok('the lights breathe with the song', J("sig.en") > lo + .4 and J("partAt(R.sb).n") == 'Drop')
    pg.click('[data-a=sound]:visible'); ok('Sound off stops it at once, and no scene was changed', J("SND.on") is False and J("JSON.stringify(D.st)") == a)
    # sizes
    for w_, h in ((390, 844), (768, 1024), (1280, 720), (1440, 900)):
        pg.set_viewport_size({'width': w_, 'height': h})
        for deep in (0, 1):
            new(); J("d=>{R.deep={music:d};render()}", deep); ok(f'{w_} wide, {"deep" if deep else "everyday"}: nothing is cut', J("document.querySelector('.page').scrollWidth<=innerWidth&&[...document.querySelectorAll('.mus button')].every(q=>q.scrollWidth<=q.clientWidth+1)"))
    pg.set_viewport_size({'width': 1440, 'height': 900}); new(); ok('everyday: no table and no score', J("document.querySelectorAll('.mus table').length") == 0)
    ms = J("(()=>{const t=performance.now();go(5);return(performance.now()-t)/300})()"); ok('drawing takes less than 8 ms a picture', ms < 8, f'{ms:.1f} ms')
    print('bad', bad, 'errors', e[:3]); b.close()
