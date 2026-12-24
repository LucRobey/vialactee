"""Click every control of every page from a fresh start. A control passes if something visible changed.
Choosing what is already chosen (the open tab, the selected row) changes nothing and is listed too."""
import sys,pathlib
from playwright.sync_api import sync_playwright
url=pathlib.Path(__file__).with_name('index.html').resolve().as_uri()
FP="""()=>{const c=document.body.cloneNode(true);c.querySelectorAll('script,canvas').forEach(e=>e.remove());c.querySelectorAll('[data-l]').forEach(e=>{e.textContent='';e.removeAttribute('style')});c.querySelectorAll('#xf').forEach(e=>e.remove());const v=[...document.querySelectorAll('input:not(#xf),select')].map(e=>e.type=='checkbox'?e.checked:e.value).join('|');return c.innerHTML+v+document.documentElement.className}"""
part,parts=(int(sys.argv[1]),int(sys.argv[2])) if len(sys.argv)>2 else (0,1)  # "0 4" runs the first of four parts
with sync_playwright() as p:
    b=p.chromium.launch(channel='msedge'); pg=b.new_page(viewport={'width':1440,'height':900})
    pg.route('**/fonts.googleapis.com/**',lambda r:r.abort())  # a slow font server must not fail the check
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('dialog',lambda d:d.dismiss())
    pg.goto(url,wait_until='domcontentloaded'); pg.wait_for_timeout(300)
    pages=[('view',v) for v in pg.evaluate('FAKE.views')]+[('win',w) for w in pg.evaluate('FAKE.windows')]+[('sec','build'),('sec','music'),('sec','guide'),('chan','fixtures'),('chan','zones')]
    tabs={'build':['lib','scene','comp','look','rules','colors','effects'],'Device Manager':['DMX Devices','Output','Input','Time Code'],'Remote Control':['Incoming','Outgoing','Activity','HTTP'],'Options':['Startup','General','User Interface','Previews','Performance']}
    jobs=[(k,n,t) for k,n in pages for t in tabs.get(n,[None])]+[('chan','fixtures','DMX Map'),('layers','',None),('main','',None),('bar','',None),('show','',None),('menu','',None)]
    jobs=[(k,n,t,d) for k,n,t in jobs for d in ((True,False) if k in('view','sec','chan','layers','main','bar') and (n,t)not in(('build','comp'),('build','look'),('build','rules'),('fixtures','DMX Map')) else (True,))]  # with and without the deep settings
    total=0;bad=[]
    for k,n,t,d in jobs[part::parts]:
        def go():
            pg.evaluate("()=>{let s=7;Math.random=()=>(s=(s*16807)%2147483647)/2147483647;FAKE.reset();FAKE.R.play=false}"); pg.evaluate("d=>{FAKE.R.deep={chan:d,list:d,build:d,music:d};FAKE.run('say','')}",d)  # same looks each time, so the same controls
            if k in('view','win','sec','chan'): pg.evaluate("([k,n])=>FAKE.run(k,n)",[k,n])
            if k=='layers': pg.evaluate("()=>FAKE.run('edit','1','2')")
            if n=='build' and t=='scene': pg.evaluate("()=>FAKE.run('edit','1','3')")
            elif t in('look','rules'): pg.evaluate("k=>FAKE.run('copen',D.comps.findIndex(c=>!!c.rules==(k=='rules')),1)",t)
            elif n=='build': pg.evaluate("t=>FAKE.run('edtab',t)",t)
            elif t: pg.evaluate("([w,t])=>FAKE.run('wtab',w,t)",['patch' if t=='DMX Map' else n,t])
        go()
        sel={'view':'#low','win':'#win','sec':'#sec','chan':'#sec','layers':'#sec','bar':'#bar','show':'#show','main':'.top','menu':'#menus'}[k]
        q=f"{sel} :is(button,select,input,[role=button]):not(:disabled)"
        cnt=pg.evaluate("q=>document.querySelectorAll(q).length",q)
        for i in range(cnt):
            go(); info=pg.evaluate("""([q,i])=>{const e=document.querySelectorAll(q)[i];return[e.tagName,e.type||'',(e.dataset.a||e.dataset.k||e.dataset.t||e.dataset.hit||e.dataset.al||e.dataset.fx||e.dataset.n||e.id||'')+' '+(e.textContent||'').slice(0,25)]}""",[q,i])
            if info[2].startswith('pl|') and int(info[2].split('|')[2].split()[0])>9: continue
            if 'full' in info[2].split()[:1]: continue
            total+=1; a=pg.evaluate(FP)
            how=pg.evaluate("""async([q,i])=>{const e=document.querySelectorAll(q)[i],f=t=>e.dispatchEvent(new Event(t,{bubbles:true}));
              if(e.dataset.hit){e.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));dispatchEvent(new PointerEvent('pointerup'));return'hit'}
              if(e.tagName=='SELECT'){const o=[...e.options].filter(o=>!o.selected&&!o.disabled);if(!o.length)return'one';e.value=o[0].value;f('change');return'sel'}
              if(e.tagName=='INPUT'&&e.type!='checkbox'){e.value=e.type=='range'?(+e.value>(+e.min+ +e.max)/2?e.min:e.max):e.type=='number'?+e.value+1:e.type=='color'?'#123456':'zz9';f('input');f('change');return'inp'}
              e.dispatchEvent(new MouseEvent('click',{bubbles:true,clientX:200,clientY:200}));return'click'}""",[q,i])
            pg.wait_for_timeout(5)
            if info[2].startswith('sel|') or 'tab|' in info[2] or 'big|' in info[2]:
                pass
            if how!='one' and pg.evaluate(FP)==a: bad.append((n or k,t,'deep' if d else 'everyday',info))
            if errs: bad.append((n or k,t,'deep' if d else 'everyday',info,'ERROR',errs.pop()));errs.clear()
    print('part',part,'controls',total,'unchanged/errors',len(bad))
    for x in bad: print('  ',x)
    b.close()
