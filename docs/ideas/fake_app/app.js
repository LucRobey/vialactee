'use strict';
/* Feature list, drawing, events, start. */
/* page, how to open it, then features: name and state. t = the engine does it today, n = to build, l = proposed for later */
const FEATS=[
['Everyday and deep settings','sec|list',{'Each page opens with everyday settings only':'n','Deep settings behind one button':'n','A warning when a hidden setting still acts':'n','SUB, Speed and colors for tonight':'n'}],
['Chandeliers','win|Open Setup',{'One setup is one chandelier, with its own scenes':'n','Choose the chandelier when the app opens':'n','Name the zones of each chandelier':'n','Zones suggested from the positions':'n','Copy a simple scene from another chandelier':'n'}],
['Scene Editor','edit',{'Accept or refuse each effect':'t','Chance of each effect':'n','Accept an effect on some zones only':'n','Quick filters: energy, flashing, what it follows':'n','Lock an effect on a zone':'t','Combination rules inside a look':'t','Combination rules from one look to the next':'n','Every look must contain an effect':'n','How each zone is cut':'t','Share of mixes, room effects and saved looks':'n','A page of combinations, saved once and picked by any scene':'n','Changes of look, on a beat or a bar':'n','Several color lists per scene':'n','Transitions allowed per scene':'n','Try 200 changes before it plays':'n','Fix on this look':'n'}],
['Combinations','edcomp',{'Saved looks, one effect per zone or per fixture':'n','Save what is on stage':'n','Own values per saved look':'n','Rules shared by several scenes':'n','Copy for one scene only':'n'}],
['Decks A and B','view|Playing now',{'Storage grid, 256 places in 256 Storages':'n','Start a Storage Place by name':'t','See a deck before it goes on stage':'n','New look':'t','Keep look, as a new place':'n','Description':'n','Copy, paste, swap, clear a place':'n','SUB and Speed of a place':'n','Color Filter, Freeze and Blackout per deck':'n'}],
['Output and crossfader','view|Playing now',{'Preview Output, in the app':'n','Crossfader by hand':'n','Auto Fade, with fade types':'t','Choice of the fade type and its time':'n','Programmer and Operator':'n'}],
['Tempo','view|Playing now',{'Tempo shown':'t','Tap, half, double, resync':'n','Back to the automatic tempo':'n'}],
['Cue transport','view|Playing now',{'Go, Back, Play/Pause':'n','Autopilot':'t','Master':'t','Audio Input Level':'t','AGC, automatic gain':'n','Freeze the output':'n','Blackout':'n','Strobe, Flash, Blinder, Color, while held':'n','Plain light':'n','No flashing':'n'}],
['Layers','edit|1|4',{'One effect per zone':'t','AUTO, with ticked effects':'t','Not this':'n','Room effects in a layer':'t','Several layers on the same fixtures, Mix Mode':'n','SUB, Mute and Solo per layer':'n','Settings of an effect':'t','Own settings per layer':'n','Color List per place':'n'}],
['Storage Place settings','win|Storage Place|A',{'How often the look changes':'t','Different effects at once':'t','Those settings per place':'n','Energy range and no flashing':'n','Fades allowed':'n','Fine settings of the choice':'t'}],
['Cue Lists','view|Cue Lists',{'Several lists, reorder, duplicate':'n','End by Go or by duration':'n','Loop and Shuffle':'n','Runs only when you press Run':'n','Pauses when someone takes the lights, with Resume':'n','The next deck shows the coming cue':'n'}],
['Colors','edtab|colors',{'Six color lists':'t','Make and edit color lists':'n','Colors that follow the music':'t','Edit which colors go with which music':'n'}],
['Zones','chan|zones',{'Zones of fixtures':'t','Make a zone by clicking on the drawing':'n','Intensity, output and solo per zone':'n'}],
['Timelines','view|Timelines',{'Audio, markers and cue segments':'l','Analyse a song before the show':'l','Follow or send time code':'l'}],
['Fixtures','chan|fixtures',{'Chandelier geometry':'t','Move, add and remove fixtures':'n','PAR and dimmer lamps':'n','Automatic addresses':'n','Identify':'n','Import and export a fixture list':'l'}],
['Device Manager','win|Device Manager',{'ESP32 link':'t','Art-Net output, several universes':'n','sACN output':'l','Search the network':'n','Gamma, dithering, power limit':'n','DMX, OSC and MIDI input':'l'}],
['Music Analyser','sec|music',{'Live analysis':'t','See the last seconds':'n','How far each signal can be trusted':'n','See who plays: voice, melody, bass, drums':'n','A test song to hear':'n','Choice of the audio input':'n','Tempo from MIDI clock or Ableton Link':'l','Delay correction':'n'}],
['Remote Control','win|Remote Control',{'MIDI and OSC sent on music events':'n','Controllers and pedals':'l','Learn':'l','Control from a phone':'t'}],
['Backup System','win|Backup System',{'Restart buttons':'t','Restart by itself after a crash':'n','Replace an effect that fails':'n','Second computer':'l'}],
['Options','win|Options',{'Startup choices':'n','Light and dark theme':'n','English and French':'n','Size of the grid and previews':'n'}],
['Setup files','win|Open Setup',{'New, open, save, save as':'n','Saved every minute':'n','Import and export parts':'l','Undo and redo':'n'}],
['Effects','win|Effects',{'Library of the 44 effects':'t','Search':'n','Settings per effect':'t','Leave an effect out of AUTO everywhere':'t','Preview of one effect':'n'}],
['Music Signals','win|Music Signals',{'Values of every signal, live':'n'}],
['Touch','win|Touch',{'Simple page for a tablet or a phone':'n'}],
['Test tools','win|DMX Watcher',{'DMX Watcher':'n','DMX Fader Tool':'n','Trigger Board':'n','MIDI Watcher':'n','Task Watcher':'t','Logfile, in the app':'n'}]];
const ST={t:'today',n:'to build',l:'later'};
let REV={};try{REV=JSON.parse(localStorage.fakeReview||'{}')}catch{}
const revText=()=>{const g={Keep:[],Later:[],Drop:[]};FEATS.forEach(([p,,f])=>Object.keys(f).forEach(k=>{const v=REV[p+': '+k];if(g[v])g[v].push(p+': '+k)}));return Object.entries(g).map(([k,v])=>`${k}: ${v.length?v.join('; ')+'.':'nothing.'}`).join('\n')+(REV.note?`\nMissing: ${REV.note}`:'')};
const featureList=()=>{const n=FEATS.reduce((a,f)=>a+Object.keys(f[2]).length,0);return`<p>${FEATS.length} areas, ${n} features. Choose Keep, Later or Drop where you have an opinion, then copy your answers and paste them in the thread.</p>
<div class="sc tall" data-s="feat"><table><thead><tr><th>Area</th><th>Feature</th><th>State</th><th>Your choice</th></tr></thead><tbody>${FEATS.map(([p,a,f])=>Object.entries(f).map(([k,s],i)=>`<tr><td>${i?'':B(p,a,'title="Open it"')}</td><td>${k}</td><td><span class="stt ${s}">${ST[s]}</span></td><td><select data-rev="${esc(p+': '+k)}" aria-label="${esc(k)}">${['','Keep','Later','Drop'].map(o=>`<option value="${o}" ${(REV[p+': '+k]||'')==o?'selected':''}>${o||'—'}</option>`).join('')}</select></td></tr>`).join('')).join('')}</tbody></table>
${H('Left out of the fake app, though MADRIX has them')}<p>Matrix Generator, merged in the Chandelier page. Setup Register. Chaser. Macros and the MAS script effects. SCE Color. Scheduling and clock times, removed on 22 December. DVI output and capture. Recording and Record Editing. 3D preview. Audio Output level. German and Spanish. Say so if you want one of them.</p></div>
<label class="f"><span>What is missing?</span><input data-rev="note" value="${esc(REV.note||'')}"></label>${row(B('Copy my answers','copyrev','class="on"'))}${R.rev?`<textarea readonly rows="5" aria-label="Your answers">${esc(revText())}</textarea>`:''}`};

/* drawing */
const mark=e=>e?.id=='msf'?'#msf':e&&['a','k','t','n','fx','al','pf','rev','name','lock','cut','ed','part','cl','cla','cs'].map(k=>e.dataset?.[k]!==undefined?`[data-${k}="${CSS.escape(e.dataset[k])}"]`:'').find(Boolean);
let busy=false;
const render=()=>{if(busy)return;busy=true;try{draw()}finally{busy=false}};
const draw=()=>{
 const keepF=mark(document.activeElement);if(document.activeElement?.matches('input,textarea'))document.activeElement.blur();/* saves a half-typed value first */
 const sc=Object.fromEntries($$('[data-s]').map(e=>[e.dataset.s,[e.scrollTop,e.scrollLeft]])),wb=$('.win .wc')?.scrollTop;
 document.documentElement.classList.toggle('light',R.theme=='light');document.documentElement.lang=R.lang;
 const st=$('#app').style;st.setProperty('--ph',val('ph',190)+'px');st.setProperty('--gc',val('grid','8'));st.setProperty('--gr',val('rows',4));
 if(R.op&&R.sec=='build')R.sec='list';syncRoom();syncRun();$('#menus').innerHTML=nav();$('#bar').innerHTML=barEl();$('#show').innerHTML=showEl();const dk=darkWhy();document.body.classList.toggle('dark',!!dk);document.body.classList.toggle('froz',!dk&&!!frozen());
 const pg=$('.page'),same=R.shown==R.sec;(R.py??={})[R.shown]=pg.scrollTop;R.shown=R.sec;
 $('#app').className=R.sec;$('#list').hidden=R.sec!='list';$('#sec').hidden=R.sec=='list';$('#sec').innerHTML=R.sec=='chan'?chanPage():R.sec=='build'?scenePage():R.sec=='music'?musicPage():R.sec=='guide'?guidePage():'';if(R.sec=='guide')findWord();
 for(const id of['dA','out','dB','low'])$('#'+id).innerHTML='';
 if(R.sec=='list'){$('#dA').innerHTML=deckEl('A');$('#out').innerHTML=outEl();$('#dB').innerHTML=deckEl('B');
 const v=R.view,[l,r]=V[v]().split('<!--mid-->');
 $('#low').className=(r?'low sym':'low')+(r&&!deep()?' ez':'');$('#low').innerHTML=`<div class="one">${l}</div><div class="mid">${midEl()}</div>${r?`<div class="one">${r}</div>`:''}`}
 /* a page that gets shorter while it is scrolled to its end would jump under the pointer: keep the room it had */
 const ap=$('#app'),key=[R.sec,R.view,R.edtab,R.cbo,deep(),D.name].join(),want=R.py[R.sec]||0;ap.style.paddingBottom='';pg.scrollTop=want;
 if(R.key==key&&want-pg.scrollTop>1){ap.style.paddingBottom=10+want-pg.scrollTop+'px';pg.scrollTop=want}R.key=key;
 $('#win').hidden=!R.win;$('#app').inert=!!R.win;
 $('#win').innerHTML=R.win?`<div class="win ${/^(New Setup|Save Setup As|Import|Export|About|Add Fixtures|Keyboard|Remove)/.test(R.win)?'small':''}" role="dialog" aria-modal="true" aria-label="${R.win}"><header><b>${R.win}</b>${B('Close','close','title="Esc"')}</header><div class="wc">${W[R.win](...(R.warg||[]))}</div></div>`:'';
 $('#msg').textContent=R.msg||'Ready. The lights, the music and the devices are simulated.';$('#cnt').textContent=savedEl();
 $('#pop').innerHTML=R.pop?(R.popt?`<b class="pt">${esc(R.popt)}</b>`:'')+R.pop.map(([t,a,on])=>B(t,a,on?'class="on"':'')).join(''):'';$('#pop').hidden=!R.pop;if(R.pop&&R.at){const w=250,h=R.pop.length*34+12;$('#pop').style.left=clamp(R.at[0],4,innerWidth-w)+'px';$('#pop').style.top=clamp(R.at[1],4,Math.max(4,innerHeight-h))+'px'}
 $$('[data-n]').forEach(e=>{if(R.name[e.dataset.n]!==undefined)e.value=R.name[e.dataset.n]});
 if(R.lang=='fr')translate();
 $$('[data-s]').forEach(e=>{const s=sc[e.dataset.s];if(s){e.scrollTop=s[0];e.scrollLeft=s[1]}});if(wb&&$('.win .wc'))$('.win .wc').scrollTop=wb;
 if(R.scroll){R.scroll();R.scroll=null}
 if(R.pop)$('#pop button')?.focus();else{const f=keepF&&$(keepF);if(f&&(!R.win||f.closest('#win')))f.focus({preventScroll:true});else if(R.win)$('.win header button').focus()}
 tick=0};
/* a redraw between pointer down and click would swallow the click */
let down=false,late=false;
const redraw=()=>{if(down)late=true;else render()};
/* the lights change by themselves: never redraw a field while someone types in it or opens it */
let wait=false,opened=false;
const typing=()=>{const e=document.activeElement;return e?.matches('textarea,input:not([type=range],[type=checkbox])')||(opened&&e?.tagName=='SELECT')};
const background=()=>{if(typing())wait=true;else redraw()};
document.addEventListener('focusout',()=>{opened=false;if(wait){wait=false;setTimeout(redraw,0)}});
addEventListener('pointerdown',e=>{down=true;opened=e.target.tagName=='SELECT'},true);
['pointerup','pointercancel'].forEach(t=>addEventListener(t,()=>{down=false;setTimeout(()=>{if(late){late=false;render()}},0)},true));

let drag=null,moved=false;
document.addEventListener('click',e=>{
 if(moved){moved=false;return}
 const t=e.target.closest('[data-a],[data-t],[data-row]'),had=R.pop;R.pop=null;R.popt='';
 if(e.target.id=='win')return A.close(),render();
 if(e.target.id=='cD'){const b=e.target.getBoundingClientRect();R.cell=1+((e.clientX-b.left)/b.width*32|0)+32*((e.clientY-b.top)/b.height*16|0);say(`Channel ${R.cell} of universe ${R.uni}`);return render()}
 if(!t||t.disabled){if(had)render();return}
 const D0=t.dataset;
 if(D0.t){const v=t.getAttribute('aria-pressed')!='true';put(pathOf(D0.t),v);say(`${t.textContent}: ${v?'on':'off'}`)}
 else if(D0.a){R.at=[e.clientX,e.clientY];const[a,...x]=D0.a.split('|');if(a=='pop')return had&&render();if(EDITS.test(a)&&!/^cnew/.test(a)||(a=='cnew'&&x[1]))asScene();A[a](...x);if(t.closest('.menu'))document.activeElement.blur()}
 else{if(e.target.closest('input,select,label'))return;A.sel(...D0.row.split('|'))}
 commit();render()});
document.addEventListener('contextmenu',e=>{const t=e.target.closest('[data-a^="pl|"]');if(!t||!deep())return;e.preventDefault();const[,d,n,s]=t.dataset.a.split('|');R.at=[e.clientX,e.clientY];A.more(d,s||gst(d),n);render()});
const typed=e=>e.type=='checkbox'?e.checked:e.type=='number'||e.type=='range'?+e.value:e.value;
document.addEventListener('input',e=>{const t=e.target;
 if(t.id=='xf'){const w=live(),d=+t.value>R.xf?'B':'A',why=d!=w&&whyNot(deckPl(d));if(why){t.value=R.xf;say(`Deck ${d} cannot go on stage: ${why}.`,'Warning');$('#msg').textContent=R.msg;return}R.fade=null;R.xf=+t.value;if(w!=live()){const h=takeOver(live());say(`Deck ${live()} is on stage.${h}`);redraw()}if(R.pre&&(R.xf==0||R.xf==1)){preload();redraw()}return}
 if(t.type=='range'&&t.dataset.k){if(inScene(t.dataset.k))asScene();put(pathOf(t.dataset.k),+t.value);const o=t.parentElement.querySelector('output');if(o)o.textContent=t.value+(t.dataset.u||'');if(t.dataset.k=='R.ms')$$('[data-k="R.ms"]').forEach(q=>{if(q!=t){q.value=t.value;const z=q.parentElement.querySelector('output');if(z)z.textContent=t.value}})}});
document.addEventListener('change',e=>{const t=e.target,d=t.dataset;
 opened=false;if(d.n!==undefined){R.name[d.n]=t.value;return}
 if(t.type=='number'&&t.value===''){return redraw()}
 if(t.type=='number'){if(t.min!==''&&+t.value<+t.min)t.value=t.min;if(t.max!==''&&+t.value>+t.max)t.value=t.max}
 if(d.rev!==undefined){REV[d.rev]=t.value;try{localStorage.fakeReview=JSON.stringify(REV)}catch{}say(`${d.rev}: ${t.value||'no choice'}`);return redraw()}
 if(d.cl){setPal(d.cl,t.value);say(`Colors tonight${R.clAll?', every scene':`, ${deckPl(d.cl).n}`}: ${t.value||'as the scene says'}`)}
 if(d.cla){const c=clOf(d.cla);R.clAll='';setPal(d.cla,c,t.checked);say(t.checked?`${c} on every scene, for tonight.`:`${c} on ${deckPl(d.cla).n} only, for tonight.`)}
 if(d.cs){const[s,n]=t.value.split('|').map(Number),c=get(d.cs);if(n)Object.assign(c,{st:s,pl:n,n:place(s,n).n});say(`Cue: ${c.n}`)}
 if(d.name){own(d.name).n=t.value;say(`Description: ${t.value}`)}
 if(d.fx){const l=lay(d.fx);l.fx=t.value;l.p={};if(l.fx=='AUTO')roll(own(d.fx),l);say(`Deck ${d.fx}, ${l.g}: ${l.fx||'no effect'}`)}
 if(d.al){const[k,n]=d.al.split('|'),l=lay(k);l.allow=t.checked?[...l.allow,n]:l.allow.filter(x=>x!=n);if(!l.allow.includes(l.now))roll(own(k),l);say(`${n}: ${t.checked?'allowed':'not allowed'}`)}
 if(d.pf){const[k,n]=d.pf.split('|'),p=own(k);p.fades=t.checked?[...p.fades,n]:p.fades.filter(x=>x!=n);say(`${n}: ${t.checked?'allowed':'not allowed'}`)}
 if(d.k){let v=typed(t);const k=pathOf(d.k),old=get(k),m=k.match(/^D\.(pals|groups|comps)\.(\d+)\.n$/);
  if(m&&m[1]=='groups'&&(isRoom(old)||isRoom(v)||v==REST||v=='anywhere')){say('"Whole room" and "The rest" are kept names.','Warning');return redraw()}
  if(m&&(!v||D[m[1]].some((x,i)=>i!=m[2]&&x.n==v))){say('This name is empty or already used.','Warning');return redraw()}
  if(/^D\.patch\.\d+\.id$/.test(k)){if(!v||D.patch.some(f=>f.id==v)){say('This name is empty or already used.','Warning');return redraw()}D.groups.forEach(g=>{g.segs=g.segs.map(s=>s==old?v:s);});renameIn('groups',old,v)}
  const g=k.match(/^D\.st\.(\d+)\.(\d+)\.layers\.(\d+)\.g$/);
  if(g){const p=place(g[1],g[2]),l=p.layers[g[3]];if(isRoom(v)!=isRoom(l.g)){l.fx='AUTO';l.allow=isRoom(v)?[...ROOM]:[...STRIP]}l.g=v;roll(p,l)}
  if(/^D\.(lists|tls)\.\d+\.n$/.test(k)&&(!v||get(k.replace(/\.\d+\.n$/,'')).some(x=>x.n==v&&v!=old))){say('This name is empty or already used.','Warning');return redraw()}
  if(k=='D.name'){v=v.trim();if(!v||names().some(n=>n!=old&&n==v)){say('This name is empty or already used.','Warning');return redraw()}const s=stored(),had_=!!s[old];if(had_){delete s[old];try{localStorage.fakeSetups=JSON.stringify(s)}catch{}}delete LIB[old];GONE.add(old);D.name=v;SAVED[v]='';delete SAVED[old];last=json();if(had_||val('autosave',true))store(v);remember()}
  else if(k=='R.list'){R.list=+v;if(busy_()&&R.rl!=+v){say(`${list().n} is shown. ${runs().n} goes on.`);return redraw()}}
  else if(/\.dur$/.test(k)){const x=readDur(v);if(x===null){say('Write a duration as minutes:seconds, for example 5:00 or 0:30.','Warning');return redraw()}put(k,v=x)}
  else if(!g)put(k,v);
  if(k=='D.o.noflash')noFlashNow();
  if(m)refs(m[1],old,v);
  if(/^D\.patch\.\d+\.(px|out|type)$/.test(k)){const mv=readdress();if(mv){say(mv.trim(),'Warning');commit();return redraw()}}
  if(/^D\.st\..*\.(emin|emax|noflash)$/.test(k))rollPlace(get(k.split('.').slice(0,4).join('.')));
  say(`${t.closest('label')?.innerText.split('\n')[0].trim()||t.title||t.getAttribute('aria-label')||'Value'}: ${v===true?'on':v===false?'off':v===''&&/\.dur$/.test(k)?'until Go':v}`)}
 commit();redraw()});
/* drag in the Timeline and on the Chandelier page */
document.addEventListener('pointerdown',e=>{
 const h=e.target.closest('[data-hit]');if(h){R.hit=h.dataset.hit;h.classList.add('on');say(`${R.hit}${val('noflash',false)?', blocked by No flashing':''}`);$('#msg').textContent=R.msg;return}
 const r=e.target.closest('#ruler');if(r){R.tl.pos=Math.max(0,(e.clientX-r.getBoundingClientRect().left)/R.tl.zoom);R.tl.on=-1;$('#head').style.left=R.tl.pos*R.tl.zoom+'px';return}
 const t=e.target.closest('[data-drag]');if(!t)return;const o=get(t.dataset.drag),m=$('#map'),k=t.dataset.xy?1/m.getScreenCTM().a:1/R.tl.zoom;drag={t,o,k,x:e.clientX,y:e.clientY,x0:t.dataset.xy?+o.x:+o.t,y0:+o.y}});
addEventListener('pointermove',e=>{if(!drag)return;const dx=(e.clientX-drag.x)*drag.k,dy=(e.clientY-drag.y)*drag.k;if(!moved&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<4)return;moved=true;if(drag.t.dataset.xy){drag.o.x=Math.round(drag.x0+dx);drag.o.y=Math.round(drag.y0+dy);drag.t.setAttribute('transform',`translate(${drag.o.x-drag.x0} ${drag.o.y-drag.y0})`)}else{drag.o.t=Math.max(0,Math.round((drag.x0+dx)*10)/10);drag.t.style.left=drag.o.t*R.tl.zoom+'px'}});
addEventListener('pointerup',()=>{if(R.hit&&$('[data-hit].on')){R.hit='';$$('[data-hit]').forEach(b=>b.classList.remove('on'))}if(drag){const{t,o}=drag;drag=null;if(moved){const[a,...x]=(t.dataset.a||'').split('|');A[a]?.(...x);say(t.dataset.xy?`${o.id} moved. It is the selected fixture.`:'Moved.');commit();setTimeout(()=>{moved=false;render()},0)}}});
const KEYS={F1:'win|User Manual',F3:'chan|fixtures',F4:'win|Device Manager',F7:'view|Cue Lists',F8:'win|Touch',F10:'view|Timelines',F11:'full'};
document.addEventListener('keydown',e=>{
 const inText=/INPUT|SELECT|TEXTAREA/.test(e.target.tagName),h=e.target.closest?.('[data-hit]');
 if(h&&e.key=='Enter'){e.preventDefault();if(!e.repeat){R.hit=h.dataset.hit;h.classList.add('on');say(R.hit);$('#msg').textContent=R.msg}return}
 if(e.key=='Enter'&&e.target.matches?.('g[data-a]')){e.preventDefault();e.target.dispatchEvent(new MouseEvent('click',{bubbles:true}));return}
 if(e.key=='Enter'&&e.target.type=='checkbox')return e.preventDefault(),e.target.click();
 if(e.key=='Enter'&&e.target.tagName=='INPUT')return e.target.blur();
 let a=KEYS[e.key];if(e.key=='Escape'){if(R.pop){R.pop=null;return render()}if(R.win)a='close'}
 if((e.ctrlKey||e.metaKey)&&!e.shiftKey){const k=e.key.toLowerCase();if(k=='s')a='menuSave';if(!inText&&k=='z')a='undo';if(!inText&&k=='y')a='redo'}
 if(e.key.toLowerCase()=='n'&&!inText&&!R.win&&!e.ctrlKey&&!e.metaKey&&!e.altKey)a='np';
 if(e.key.toLowerCase()=='e'&&!inText&&!R.win&&!e.ctrlKey&&!e.metaKey&&!e.altKey)a='sec|build';
 if(/^[12345]$/.test(e.key)&&!inText&&!R.win&&!e.ctrlKey&&!e.metaKey&&!e.altKey)a='sec|'+['chan','list','build','music','guide'][e.key-1];
 /* Space is Go, and never presses the last button again */
 if(e.key==' '&&!(inText&&!e.target.matches('[type=range],[type=checkbox]'))){e.preventDefault();if(e.repeat||(R.win&&R.win!='Touch'))return;a='go'}
 if(!a)return;e.preventDefault();const[n,...x]=a.split('|');A[n](...x);commit();render()});
document.addEventListener('keyup',e=>{if(e.key==' '&&e.target.matches?.('button,[type=range],[type=checkbox]'))e.preventDefault();if(R.hit&&$('[data-hit].on')){R.hit='';$$('[data-hit]').forEach(b=>b.classList.remove('on'))}});

/* used by the click-through check */
window.FAKE={first:'Classic chandelier',windows:Object.keys(W),views:VIEWS,sections:['chan','list','build','music','guide'],run:(a,...x)=>{A[a](...x);commit();render()},reset:()=>{SND.want=false;songStop();LIB={};SAVED={};GONE=new Set();try{delete localStorage.fakeSetups;delete localStorage.fakeLast}catch{}R=freshR();psig='';loadD(SEEDS[FAKE.first]());said=0;render()},get R(){return R},get D(){return D}};
loadD(lastOne());{const o=val('openat','Ask which chandelier');if(o=='Ask which chandelier')R.win='Open Setup';/* first: which chandelier? */else if(names().includes(o)&&o!=D.name)A.openSetup(o)}
setInterval(()=>{autosave();$('#cnt').textContent=savedEl()},60000);addEventListener('pagehide',autosave);
render();
const loop=t=>{step(t);requestAnimationFrame(loop)};requestAnimationFrame(loop);
