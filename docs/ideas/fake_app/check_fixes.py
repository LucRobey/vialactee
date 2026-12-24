"""One check for each problem of the big test of 2026-12-23 ("Fix first" in the report), and for the owner's choices after it.
Give a folder to run it on another version of the app: on the version of before, these checks must fail."""
import pathlib, sys
from playwright.sync_api import sync_playwright
here = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parent
url = (here / 'index.html').resolve().as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge')
    good = bad = 0; e = []

    def page():
        cx = b.new_context(viewport={'width': 1440, 'height': 1000})
        cx.route('**/fonts.googleapis.com/**', lambda r: r.abort())
        pg = cx.new_page(); pg.set_default_timeout(2500)
        pg.on('pageerror', lambda x: e.append(str(x)))
        pg.goto(url, wait_until='domcontentloaded'); pg.wait_for_timeout(250)
        return pg
    pg = page()
    J = lambda q, *a: pg.evaluate(q, *a)
    C = lambda q: pg.click(q + ':visible')
    bar = lambda: pg.locator('#show').inner_text()
    msg = lambda: J("R.msg")
    lit = lambda: J("Math.max(...range(9,()=>{R.phase+=.13;step(performance.now());return R.frame.filter(c=>Math.max(...c)>12).length}))")  # the best moment of a beat
    run = lambda *a: J("a=>FAKE.run(...a)", list(a))
    live = lambda: J("deckPl(live())?.n")

    def new(deep=False):
        J("d=>{FAKE.reset();R.deep=d?{chan:1,list:1,build:1}:{};R.win='';render()}", deep)

    def end():  # the end of the fade, without waiting for it
        J("(()=>{if(R.fade)R.fade.t0=-1e9;step(performance.now());render()})()")

    def evening():  # cue 2, Warm-up, runs
        new(); C('#low [data-a=pp]'); end(); C('#low [data-a=go]'); end()

    def T(name, f):
        global good, bad
        try: r = f()
        except Exception as x: r = 'ERROR ' + str(x).split('\n')[0][:140]
        v = r is True
        good += v; bad += not v
        print('PASS' if v else 'FAIL', name, '' if v else r)

    def every(*a):
        return True if all(x is True for x in a) else [str(x)[:160] for x in a]

    print('Work is lost')
    def f():
        global pg
        pg = page(); C('.ch [data-a="openSetup|Classic chandelier"]'); C('[data-a="sec|build"]'); C('[data-a="sdel|1|8"]'); pg.keyboard.press('Control+s')
        n = J("allPlaces().length"); pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(250)
        return every(n == 9, J("D.name+allPlaces().length") == 'Classic chandelier9')
    T('Classic chandelier saved, page closed and opened again: the work is there', f)
    def f():
        global pg
        pg = page(); C('.ch [data-a="openSetup|Small chandelier"]'); C('[data-a="sec|build"]'); C('[data-a="sdel|1|3"]')
        a = pg.locator('#cnt').inner_text(); J("autosave();render()"); c = pg.locator('#cnt').inner_text(); pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(250)
        return every(a == 'Not saved yet', c.startswith('Saved at '), J("D.name+allPlaces().length") == 'Small chandelier2')
    T('saved without asking, says when, and the last chandelier comes back first', f)
    def f():
        global pg
        pg = page(); C('.ch [data-a="openSetup|Classic chandelier"]'); run('sec', 'build'); C('[data-a="sdel|1|8"]'); pg.reload(wait_until='domcontentloaded'); pg.wait_for_timeout(250)
        return J("allPlaces().length") == 9
    T('page closed one second after a change: the change is there', f)
    pg = page()
    def f():
        new(); run('sec', 'build'); run('edtab', 'effects'); run('eff', 'Power Bar'); a = J("json()"); q = pg.locator('[data-a=efftry],[data-a="effto|B"]').first; q.click()
        return every(J("json()") == a, J("deckPl('B').layers.map(l=>l.fx).join()") == 'Power Bar')
    T('an effect tried on a deck changes no scene', f)
    def f():
        new(); run('eff', 'Power Bar'); run('efftry'); run('fade', 'auto'); end(); a = live(); n = lit(); run('keepLook', J("live()"))
        return every(a == 'Power Bar', n > 20, J("D.st[1][9].n+D.st[1][9].layers[0].fx") == 'Power Bar lookPower Bar')
    T('  it can go on stage, and Keep look makes a scene of it', f)
    def f():
        new(True); a = J("[R.dk.A.pl,R.dk.B.pl].join()"); pg.click('#dA [data-a="pl|A|5"]', button='right'); C('#pop button:has-text("Clear")')
        one = J("[!!D.st[1][3],!!D.st[1][5]].join()"); pg.click('#dA [data-a="pl|A|7"]', button='right'); C('#pop button:has-text("Clear")')
        return every(one == 'true,false', J("!D.st[1][7]&&!!D.st[1][3]"), J("[R.dk.A.pl,R.dk.B.pl].join()") == a)
    T('right-click, Clear: the scene that was clicked goes, and no other', f)
    def f():
        new(); r = J("""(()=>{const o=[];for(let k=0;k<40;k++)for(const [s,i,p] of allPlaces().filter(x=>x[0]==1&&x[1]<9)){R.dk.A={st:s,pl:i,tab:0};R.cl={};R.clAll=k%2?'Neon Acid':'';rollPlace(p);const T=3,a=JSON.stringify(placePx(p,T,clOf('A'))),n=free(1)[0];A.keepLook('A');const q=D.st[1][n];if(JSON.stringify(placePx(q,T))!=a)o.push(p.n);rollPlace(q);if(JSON.stringify(placePx(q,T))!=a)o.push(p.n+' again');delete D.st[1][n]}return o.join()})()""")
        a = J("(()=>{A.keepLook('A');A.keepLook('A');const n=allPlaces().map(x=>x[2].n);return new Set(n).size==n.length})()")
        return every(r == '', a)
    T('Keep look: the same light on every pixel, tonight\'s colors included, 320 looks, and no name twice', f)

    print('The lights change without being asked')
    def f():
        evening(); d = J("live()"); C(f'#d{d} [data-a="pl|{d}|6|1"]'); a = bar()
        one = every('Peak' in a, 'paused at cue 2' in a, 'Resume' in a, J("R.play") is False)
        C('#show [data-a=pp]'); end()
        return every(one, live() == 'Warm-up', J("R.play") is True, J("R.cue") == 1)
    T('a click on the live deck pauses the Cue List, says it, and Resume brings it back', f)
    def f():
        evening(); J("R.prog=.4"); d = J("live()"); C(f'#d{d} [data-a="pl|{d}|6|1"]'); C('#show [data-a=pp]'); return abs(J("R.prog") - .4) < .01
    T('  with the time it had left', f)
    def f():
        evening(); a = J("[R.cue,deckPl(live()).n].join()"); pg.select_option('#low [data-k="R.list"]', '1'); one = every(J("R.play") is True, J("[R.cue,deckPl(live()).n].join()") == a, 'Friday night' in pg.locator('#low .mid').inner_text())
        run('view', 'Cue Lists'); C('[data-a="sel|D.lists|1"]'); C('[data-a="sel|D.lists|0"]'); C('[data-a="sel|D.lists|1"]')
        J("(()=>{R.prog=.9999;for(let i=0;i<40;i++){tlast=0;step(100)}})()")
        return every(one, J("R.play") is True, J("cueNow().n") == 'Rising bars')
    T('looking at another Cue List stops nothing, and the one that runs goes on', f)
    def f():
        evening(); pg.select_option('#low [data-k="R.list"]', '1'); C('#low [data-a="runlist|1"]'); end(); return every(live() == 'Christmas', J("R.play") is True)
    T('  the other one starts when asked', f)
    def f():
        new(True); a = J("[R.dk.A.pl,R.xf].join()"); pg.click('#dA [data-a="pl|A|6"]', button='right')
        return every(J("[R.dk.A.pl,R.xf].join()") == a, pg.locator('#pop').is_visible())
    T('right-click on the live deck opens a menu and changes no light', f)
    def f():
        new(True); C('#dA [data-a="pl|A|40"]'); one = every(J("R.dk.A.pl") == 3, lit() > 20, 'cannot go on stage' in msg())
        J("(()=>{setDeck('B',1,40);render()})()"); C('#out [data-a="fade|auto"]'); end(); two = every(J("live()") == 'A', lit() > 20)
        J("(()=>{const e=document.querySelector('#xf');e.value=1;e.dispatchEvent(new Event('input',{bubbles:true}))})()")
        return every(one, two, J("live()") == 'A', lit() > 20)
    T('an empty place never goes on stage: click, Auto Fade, crossfader', f)
    def f():
        new(True); pg.select_option('#dA .stsel', '7'); return every(J("R.dk.A.st+'.'+R.dk.A.pl") == '1.3', lit() > 20, pg.locator('#dA .st .occ').count() == 0)
    T('  and looking at another Storage changes no light', f)
    def f():
        new(); q = '#show [data-a="flag|bo"]'; C(q); C(q); pg.keyboard.press('Space'); pg.wait_for_timeout(60); one = every(J("R.bo") is False, J("R.beg") is True, J("R.cue") == 0)
        run('sec', 'build'); C('[data-a="edit|1|6"]'); n = J("json()"); q = pg.locator('[data-a=enofl]'); q.click(); q.click(); pg.keyboard.press('Space'); pg.wait_for_timeout(60)
        return every(one, J("json()") == n, J("R.cue") == 1)
    T('Space is Go, and never the last button', f)
    def f():
        new(); C('#show [data-a="flag|bo"]'); run('openSetup', 'Small chandelier'); one = every(J("R.bo") is True, lit() == 0, 'Blackout is still on' in msg())
        new(True); run('dflag', 'dbo', 'A'); run('openSetup', 'Small chandelier'); return every(one, lit() == 0)
    T('another chandelier opens: Blackout stays', f)
    def f():
        new(); run('chan', 'fixtures'); C('#show [data-a="flag|bo"]'); C('[data-a^="ident|"]'); one = J("(()=>{let m=0;for(let t=0;t<3000;t+=50){tlast=t-50;step(t);m=Math.max(m,...R.frame.flat())}return m})()") == 0
        C('#show [data-a="flag|bo"]'); run('ident', ''); run('ident', 'M1'); run('sec', 'list'); two = J("!!R.ident"); J("(()=>{for(let i=0;i<52;i++){tlast=0;step(100)}})()")
        return every(one, two, J("R.ident") == '')
    T('Identify obeys Blackout and stops after 5 seconds', f)
    def f():
        new(); r = J("""(()=>{const bad=[];const u=allPlaces().map(x=>x[2]);for(const q of u)rollPlace(q);R.clAll='';const T=3,see=()=>u.map(q=>JSON.stringify(placePx(q,T))),m=()=>D.moods.map(x=>palRGB(x.a)+'|'+palRGB(x.b)).join(),a=see(),b=m();D.pals.forEach((x,i)=>{const o=x.n;x.n='New '+i;refs('pals',o,x.n)});see().forEach((v,i)=>v!=a[i]&&bad.push(u[i].n));if(m()!=b)bad.push('music');return bad.join()})()""")
        return True if r == '' else r
    T('every color list renamed: no scene and no music mood changes color', f)
    def f():
        new(); run('edit', '1', '6'); J("(()=>{const l=deckPl(live()).look;window.lk=JSON.stringify(l)})()"); C('[data-a="etick|strip|Rainbow"]'); C('[data-a=undo]')
        return J("JSON.stringify(deckPl(live()).look)==lk")
    T('Undo leaves the look of the other scenes alone', f)
    def f():
        new(); [(pg.wait_for_timeout(0), J("(()=>{const o=performance.now;performance.now=()=>(window.tt=(window.tt||1e6)+1300);A.tap();performance.now=o})()")) for _ in range(4)]; J("render()"); a = J("R.bpm"); C('#out [data-a=autobpm]')
        return every(a < 50, J("R.bpm") == 126, pg.locator('[data-a=autobpm]').count() == 0)
    T('after a slow Tap, one button brings the automatic tempo back', f)
    def f():
        new(); a = J("Object.fromEntries(D.patch.map(f=>[f.id,f.uni+'.'+f.ch]))"); run('chan', 'fixtures'); C('[data-a="sel|D.patch|0"] rect:not(.hal)'); C('[data-a=frem]'); c = J("Object.fromEntries(D.patch.map(f=>[f.id,f.uni+'.'+f.ch]))")
        one = every(len(c) == len(a) - 1, all(a[k] == v for k, v in c.items())); run('win', 'Add Fixtures'); C('[data-a=fx1]'); d = J("Object.fromEntries(D.patch.map(f=>[f.id,f.uni+'.'+f.ch]))"); mv = [k for k in c if d[k] != c[k]]
        return every(one, all(k in msg() for k in mv), bool(mv) == ('moved for' in msg()))
    T('removing a fixture moves no address, and adding one names those that move', f)

    print('The screen says something false')
    def f():
        evening(); C('#low [data-a="flag|frz"]'); a = J("JSON.stringify((step(performance.now()),R.hold))"); run('go'); end(); t = bar()
        one = every('Frozen: the lights stay on Warm-up' in t, pg.locator('.pv .live:not(.hold)').count() == 0, 'Waits for Freeze' in pg.locator('#low, .pv').all_inner_texts().__str__(), J("JSON.stringify((step(performance.now()),R.hold))") == a, J("document.body.classList.contains('froz')"))
        C('#show [data-a="flag|bo"]'); two = every(lit() == 0, 'Blackout: the lights are off' in bar()); C('#show [data-a="flag|bo"]'); C('#show button:has-text("Release Freeze")')
        return every(one, two, 'On stage: Rising bars' in bar())
    T('Freeze then Go: a Frozen bar with the scene really seen, and Blackout still works', f)
    def f():
        new(); C('#low [data-a=pp]'); end(); o = []
        for i in range(9):
            o.append(J("(()=>{const l=runs(),n=l.cues[(R.cue+1)%l.cues.length];return deckPl(other(live())).n==place(n.st,n.pl).n})()")); C('#low [data-a=go]'); end()
        return every(*o)
    T('the Next deck holds the scene of the coming cue, 9 cues in a row', f)
    def f():
        evening(); C('#out [data-a="fade|auto"]'); end(); one = every(J("R.cue") == 2, J("R.play") is True, live() == 'Rising bars')
        d = J("other(live())"); C(f'#d{d} [data-a="pl|{d}|6|1"]'); two = J("R.play") is True; C('#out [data-a="fade|auto"]'); end()
        return every(one, two, live() == 'Peak', J("R.play") is False, 'paused at cue 3' in bar())
    T('Auto Fade to the coming cue starts it, Auto Fade to another scene pauses the list', f)
    def f():
        new(); r = J("""(()=>{let k=0;for(let i=0;i<40;i++){const d=other(live());setDeck(d,1,i%2?6:8);A.look(d);R.nl=999;const p=deckPl(d),s=sig2(p.look);A.fade('auto');R.fade.t0=-1e9;for(let j=0;j<20;j++){tlast=0;step(100)}if(live()==d&&sig2(deckPl(d).look)==s)k++}return k})()""")
        return True if r == 40 else f'{r} of 40'
    T('a look prepared on the Next deck arrives as it is, 40 of 40', f)
    def f():
        new(); run('sec', 'build'); run('edtab', 'effects'); run('eff', 'Power Bar'); C('label:has-text("The algorithm may choose it") input'); r = J("(()=>{const p=D.st[1][6];let k=0;for(let i=0;i<2000;i++){const l=drawLook(p,null);if(l.parts.some(x=>x.fx=='Power Bar'))k++}return k})()")
        lk = J("(()=>{const p=D.st[1][7];rollScene(p);return p.look.parts.some(x=>x.fx=='Power Bar')})()")
        return every(r == 0 or r, lk)
    T('"The algorithm may choose it" off: in none of 2000 looks, and a lock keeps it', f)
    def f():
        new(); J("(()=>{D.o.ftype='flash cut';D.o.ftime=2;FAKE.run('fade','auto');const t=R.fade.t0;step(t+20)})()"); return every(J("live()") == 'B', J("R.xf") == 1)
    T('Cut is at once', f)
    def f():
        evening(); run('sdel', 1, 4); C('#low [data-a=go]'); m = msg(); end()
        return every(J("R.cue") == 3, 'Cue 3 skipped: its scene was deleted' in m, live() == 'Friday groove', lit() > 20)
    T('a cue whose scene was deleted is skipped, with a warning', f)
    def f():
        new(); run('edit', '1', '8'); C('[data-a="epreset|Nothing"]'); C('[data-a=edgo]'); one = every('cannot go on stage: no effect is allowed' in msg(), live() == 'Friday groove'); run('sec', 'list')
        two = 'nothing allowed' in pg.locator('#dA [data-a="pl|A|8|1"]').inner_text(); C('#dA [data-a="pl|A|8|1"]')
        three = every(live() == 'Friday groove', lit() > 20); run('edit', '1', '3'); C('[data-a="epreset|Nothing"]'); J("D.st[1][3].a.comps=[];FAKE.run('enofl')")
        return every(one, two, three, lit() > 20)
    T('a scene with nothing allowed is named so, refused, and never darkens the stage while it is edited', f)
    def f():
        o = []
        for q in ("D.o.outmode='Off'", "R.dbo.A=true", "R.ms=0", "D.groups.forEach(g=>g.out=false)", "D.groups.at(-1).int=0", "D.st[1][3].sub=0"):
            new(); J("q=>{(0,eval)(q);render()}", q); x = pg.locator('#show button').first; t = bar(); dark = lit() == 0; red = J("document.body.classList.contains('dark')"); x.click()
            o.append(True if dark and red and 'the lights are off' in t and lit() > 20 else [q, dark, red, t[:60], lit()])
        return every(*o)
    T('six ways to be dark: each is named in the bar, and its button brings the light back', f)
    def f():
        new(); run('edtab', 'colors'); i = J("D.pals.findIndex(p=>p.n=='Cyberpunk')"); C(f'[data-a="sel|D.pals|{i}"]'); C('[data-a="rem|D.pals"]'); t = pg.locator('.win').inner_text()
        one = every(J("D.pals.length") == 6, all(x in t for x in ('Friday groove', 'Rising lines', 'Rising bars', 'Band intro', 'Groove'))); pg.select_option('.win [data-k="R.repl"]', 'Neon Acid'); C('[data-a="rem|D.pals|1"]')
        two = every(J("D.pals.length") == 5, J("D.st[1][4].pal+D.moods[1].a+D.st[1][7].a.pals") == 'Neon AcidNeon AcidNeon Acid')
        new(); run('chan', 'zones'); i = J("D.groups.findIndex(g=>g.n=='Top')"); C(f'[data-a="sel|D.groups|{i}"]'); C('[data-a="rem|D.groups"]'); t = pg.locator('.win').inner_text(); three = every('Friday groove' in t, 'combination "Rising"' in t, J("!!grp('Top')")); C('.wc [data-a=close]')
        return every(one, two, three, J("!!grp('Top')"))
    T('deleting a color list or a zone names what uses it first, and offers a replacement', f)
    def f():
        new(); r = J("""(()=>{let bad=0,n=0;const p=D.st[1][8];p.a.parts=['Standing','Left','Lying','Top',REST];for(let k=0;k<600;k++){p.a.locks=k%3?{[p.a.parts[k%5]]:'Power Bar'}:{};if(k%7==0)p.a.locks[p.a.parts[(k+2)%5]]='Off';if(!rollScene(p)||p.look.kind!='mix')continue;n++;const c={n:'x',parts:partsOf(p.look,p.a.parts)};const m=l=>JSON.stringify(lookPx({pal:'Cyberpunk',parts:l},3));if(m(compParts(c))!=m(p.look.parts))bad++}return n>200&&!bad||[n,bad]})()""")
        return r
    T('a saved look gives the same light as the stage, with locked zones and zones that share fixtures', f)

    def f():
        o = []
        for w, h in ((390, 844), (1280, 720), (1440, 900)):
            pg.set_viewport_size({'width': w, 'height': h}); new(); J("(()=>{R.play=true;R.beg=true;D.lists[0].cues[0].dur='';R.frzn.all='Opening blue';R.frz=true;render()})()")
            for k in ('frozen', 'dark and paused'):
                o.append(J("k=>{const b=[...document.querySelectorAll('#show button')],r=b.map(e=>e.getBoundingClientRect());return b.every((e,i)=>e.scrollWidth<=e.clientWidth+1&&r[i].right<=innerWidth&&r[i].bottom<=innerHeight&&r.every((q,j)=>j==i||q.right<=r[i].left+1||q.left>=r[i].right-1||q.bottom<=r[i].top+1||q.top>=r[i].bottom-1))||k+innerWidth}", k))
                J("(()=>{R.frz=false;R.play=false;R.paused={};R.dbo.A=true;render()})()")
        pg.set_viewport_size({'width': 1440, 'height': 1000}); return every(*o)
    T('the bottom bar holds all its buttons, whole and apart, on a phone and on a laptop', f)
    def f():
        new(); J("(()=>{D.comps.push({n:'T',parts:[{g:'M1',fx:'Power Bar',rev:false,p:{}},{g:'Top',fx:'Middle Bar',rev:false,p:{}}]});D.st[1][8].a.comps=['T'];R.sel['D.patch']=D.patch.findIndex(f=>f.id=='M1');FAKE.run('frem')})()")
        one = J("!/\"M1\"/.test(json())"); J("(()=>{D.o.autosave=false;store(D.name);render()})()"); run('chan', 'zones'); q = pg.locator('[data-k="D.name"]:visible').first; q.fill('My bar'); q.press('Tab')
        two = J("!!stored()['My bar']&&!stored()['Classic chandelier']"); run('undo'); return every(one, two, J("D.name") == 'My bar')
    T('a removed fixture is named nowhere, and a renamed setup keeps its saved file and its name after Undo', f)

    print("The owner's choices")
    def f():
        new(); run('sec', 'build'); run('edtab', 'effects'); run('eff', 'Band VU'); y = J("['Settings of this setup','What it reads in the music'].map(t=>[...document.querySelectorAll('.eff h3')].find(h=>h.textContent==t).getBoundingClientRect().top)"); t = pg.locator('.eff').inner_text()
        return every(y[0] < y[1], 'Reacts to: kick, bass, mid, high' in t)
    T('what an effect reads is below its settings, with a short line on top', f)
    def f():
        new(); o = []
        for i in (1, 2, 4, 5):
            J("i=>{FAKE.reset();rollAll();window.px=JSON.stringify(placePx(D.st[1][i],3))}", i); a = J("json()"); run('edit', '1', str(i)); o.append(pg.locator('.ed .prt').count() > 0 and pg.locator('[data-fx]').count() == 0 and J("json()") == a)
            J("(i=>{const p=edP();if(!p.a)toScene(p)})()"); o.append(J("i=>JSON.stringify(placePx(D.st[1][i],3))==px", i))
            o.append(J("i=>{rollPlace(D.st[1][i]);return D.st[1][i].look.parts.length>0}", i))
        return every(*o)
    T('scenes made of layers open in the same editor, opening changes nothing, and the light is the same after the change', f)
    def f():
        new(); run('edit', '1', '4'); pg.select_option('[data-lock="Standing"]', 'Off'); a = J("[D.st[1][4].a.locks.Standing,D.st[1][4].a.locks.Lying||D.st[1][4].a.locks[REST]].join()"); d = J("(()=>{const px=placePx(D.st[1][4],3),s=new Set(grp('Standing').segs);return PTS.every((q,i)=>!s.has(q.id)||Math.max(...px[i])==0)&&px.some(c=>Math.max(...c)>50)})()"); C('[data-a=undo]')
        return every(a.startswith('Off,'), d, J("D.st[1][4].layers.length") == 3)
    T('a zone can be Off: dark there only, and one Undo brings the layers back', f)
    def f():
        new(True); run('edit', '1', '4'); a = pg.locator('[data-fx]').count() == 1; new(); J("D.st[1][4].layers[1].mix='Add'"); run('edit', '1', '4'); t = pg.locator('#sec').inner_text()
        new(True); run('sec', 'build'); C('[data-a=npl]'); return every(a, 'mix or cover' in t, J("!edP().a&&edP().layers.length") == 2)
    T('layers stay in the deep settings, and can be built there', f)
    print(f'{good} pass, {bad} fail, page errors {len(e)}', e[:4])
    b.close()
