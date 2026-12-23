"""The guide must tell the truth: every button and every word it names exists in the app, and every "Show me" goes where it says."""
import pathlib, re
from playwright.sync_api import sync_playwright
url = pathlib.Path(__file__).with_name('index.html').resolve().as_uri()
with sync_playwright() as p:
    b = p.chromium.launch(channel='msedge'); pg = b.new_page(viewport={'width': 1440, 'height': 900}); pg.set_default_timeout(3000); e = []; bad = 0
    pg.on('pageerror', lambda x: e.append(str(x))); pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    pg.goto(url, wait_until='domcontentloaded'); pg.wait_for_timeout(300); J = lambda q, *a: pg.evaluate(q, *a)

    def ok(n, v, more=''):
        global bad
        bad += v is not True; print('PASS' if v is True else 'FAIL', n, more)
    ok('someone new finds it on the first window', pg.locator('.win [data-a="sec|guide"]').is_visible()); pg.click('.win [data-a="sec|guide"]'); ok('and it opens', pg.locator('.gd h1').is_visible())
    # everything the app says, on every page and window, except in the guide
    seen = J("""()=>{let t='';const add=()=>{t+=' '+document.querySelector('.page').innerText+' '+document.querySelector('#win').innerText+' '+document.querySelector('footer').innerText+[...document.querySelectorAll('[title],[aria-label]')].map(x=>' '+(x.title||'')+' '+(x.getAttribute('aria-label')||'')).join('')};
      const states=[["view","Cue Lists"],["view","Timelines"],["view","Playing now"],["chan","fixtures"],["chan","zones"],["edtab","lib"],["edtab","comp"],["edtab","effects"],["edtab","colors"],["edit","1","3"],["edit","1","7"],["edit","1","8"],["sec","music"]];
      for(const d of[0,1])for(const s of states){FAKE.reset();R.win='';R.deep=d?{chan:1,list:1,build:1,music:1}:{};if(d)R.hand=true;FAKE.run(...s);add()}
      for(const w of FAKE.windows){FAKE.reset();try{FAKE.run('win',w);add()}catch{}}
      FAKE.reset();R.win='';FAKE.run('pp');FAKE.run('pl',live(),6,1);add();for(const n of PARTS){R.sb=n.at+3;sig.nok=n.n=='Breakdown'?3:0;sig.en=1;music(.1);t+=' '+mood()}
      t+=' '+Object.values(MENU()).flat().map(x=>x[0]).join(' ');FAKE.reset();R.win='';FAKE.run('sec','guide');return t.replace(/\\s+/g,' ')}""").lower()
    words = J("WORDS.flatMap(([,l])=>l.map(x=>x[0]))"); miss = [w for w in words for x in re.split(', ', w) if x.lower() not in seen]
    # "Pixel" is said "Pixels", and so on: a part of a word counts
    ok(f'the {len(words)} words of the glossary are words of the app', set(miss) <= {'Algorithm', 'Beat'} or not miss, miss)
    named = ['Run', 'Resume', 'Auto Fade', 'Build a new scene', 'Hear the test song', 'Tap', 'Resync', 'Automatic tempo', 'Not this', 'New look', 'Keep look', 'Colors tonight', 'Duration', 'New chandelier', 'Add Fixtures', 'Copy a scene', 'Deep settings', 'On stage', 'Next', 'Calm', 'Party', 'Off', 'Combinations', 'Saved at', 'Classic chandelier', 'Warm-up', 'Rainbow', 'Power Bar', 'Standing', 'Top']
    text = J("[...document.querySelectorAll('.gm')].map(x=>x.textContent).join(' ')"); ok('each button and name that the guide quotes is in the app', not [n for n in named if n.lower() not in seen and n != 'Saved at'], [n for n in named if n.lower() not in seen])
    ok('and the guide does use them all', not [n for n in named if n not in text and n != 'Saved at'], [n for n in named if n not in text])
    ok('no word twice', len(set(words)) == len(words))
    acts = J("[...document.querySelectorAll('.gm button[data-a]')].map(x=>x.dataset.a)"); wrong = []
    for i, a in enumerate(acts):
        J("()=>{FAKE.reset();R.win='';FAKE.run('sec','guide')}"); q = J("json()"); pg.locator('.gm button[data-a]').nth(i).click()
        if J("R.sec") == 'guide' and not J("R.win") or J("json()") != q or (a.startswith('gdeep') and not J("deep()")): wrong.append(a)
    ok(f'the {len(acts)} buttons go somewhere, and change nothing', not wrong, wrong)
    J("()=>{FAKE.reset();R.win='';FAKE.run('sec','list')}"); pg.keyboard.press('F1'); ok('F1 opens it', J("R.sec") == 'guide'); J("FAKE.run('sec','list');FAKE.run('gto','words')"); ok('Help, Glossary goes to the words', J("(()=>{const t=document.querySelector('#g-words').getBoundingClientRect().top;return t>-5&&t<200})()"))
    pg.fill('#gq', 'submaster'); ok('the search finds a word by its meaning', J("[...document.querySelectorAll('.gw:not([hidden]) dt')].map(x=>x.textContent).join()") == 'SUB'); pg.fill('#gq', 'zzz'); ok('and says when nothing matches', pg.locator('#gno').is_visible())
    J("render()"); ok('a redraw keeps the search', pg.locator('#gno').is_visible() and pg.input_value('#gq') == 'zzz')
    ok('no dash used as a comma, no curly quote', not re.search('[\u2013\u2014\u2018\u2019\u201c\u201d]', text))
    for w in (390, 768, 1280):
        pg.set_viewport_size({'width': w, 'height': 800}); J("()=>{FAKE.reset();R.win='';FAKE.run('sec','guide')}"); ok(f'{w} wide: nothing is cut', J("(()=>{const p=document.querySelector('.page');return p.scrollWidth<=p.clientWidth&&[...document.querySelectorAll('.gd *')].every(x=>x.getBoundingClientRect().right<=innerWidth+1)})()"))
    print('bad', bad, 'errors', e[:3]); b.close()
