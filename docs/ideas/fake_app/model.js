'use strict';
/* State, controls and actions of the fake app. Nothing here talks to the engine. */
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const range=(n,f=i=>i)=>Array.from({length:n},(_,i)=>f(i)),clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const FX=FXRAW.map(([n,l,f,room,e],i)=>({n,l,f,room:!!room,e,xmas:i>=29,flash:f=='flash',c:l=='level'||l=='spectrum'?'S2L':'M2L'}));
const fxOf=n=>FX.find(x=>x.n==n),STRIP=FX.filter(x=>!x.room).map(x=>x.n),ROOM=FX.filter(x=>x.room&&!x.xmas).map(x=>x.n),XMAS=FX.filter(x=>x.xmas).map(x=>x.n);
const FADES=['smooth_cosine_crossfade','wipe_left_to_right','silk_wipe','iris_open','box_wipe','spiral','ember_dissolve','fade_to_black','flash_cut','explosion','supernova','gravity_drop'].map(s=>s.replace(/_/g,' '));
const CHOOSE='The engine chooses',VIEWS=['Layers','Colors','Groups','Cue Lists','Timelines'];
const TYPES={'WS2812 strip':3,'RGB PAR':3,'RGBW PAR':6,'Dimmer':1};
const ACTS=['Go','Back','Play/Pause','New look','Autopilot','Blackout','Freeze','Master','Tap','Strobe','Storage Place on Deck A','Storage Place on Deck B','Cue List > Play'];
const EVENTS=['Drop','Section change','Kick','Snare','Beat 1 of the bar','Build-up starts','Silence','Storage Place change','Tempo, all the time'];

/* example setup */
const Ly=(g,fx,allow)=>({g,fx,allow:allow||(g=='Whole room'?[...ROOM]:[...STRIP]),sub:255,mix:'Normal',mute:false,solo:false,p:{},now:null});
const Pl=(n,pal,layers)=>({n,pal,layers,sub:255,speed:1,every:80,max:3,part:true,emin:0,emax:1,noflash:false,fades:[]});
const Cue=(n,pl,dur='',ft=CHOOSE,t=2,st=1)=>({n,dur,st,pl,ft,t});
const Z=['Pillars','Top bars','Rungs'];
const SEG=[['v4',173,'v',431,204,1],['h32',48,'h',383,85,1],['h31',48,'h',383,171,1],['h30',47,'h',383,1,1],['v3',173,'v',383,245,1],['h20',91,'h',292,16,1],['h00',205,'h',0,16,1],['v2',173,'v',292,245,2],['h11',87,'h',205,73,2],['h10',86,'h',205,189,2],['v1',173,'v',205,188,2]];
const chandelier=()=>SEG.map(([id,px,dir,x,y,out])=>({id,type:'WS2812 strip',px,dir,x,y,out,uni:0,ch:0,rev:false}));
const PALS=()=>[['Cyberpunk','#00f0ff','#ff0080','#3c00b4','#0064ff'],['Solar Ember','#ff1e00','#ff8c00','#ffd700','#fff0c8'],['Deep Ocean','#00c8b4','#00ff96','#0050c8','#0a1450'],['Ethereal','#b482ff','#82ffc8','#ffb4a0','#dce6ff'],['Neon Acid','#39ff14','#e6ff00','#b400ff','#ff10f0'],['Monochrome Chrome','#ffffff','#b4becd','#464b55','#c8e6ff']].map(([n,...c])=>({n,c}));
const GROUPS=()=>[['Pillars',['v1','v2','v3','v4'],'#22b8e6'],['Top bars',['h00','h20','h30'],'#ff8c00'],['Rungs',['h10','h11','h31','h32'],'#b482ff'],['Whole room',SEG.map(s=>s[0]),'#b4e61e']].map(([n,segs,col])=>({n,segs,col,int:255,out:true,solo:false}));
const example=()=>({name:'Luciole test',
 st:{1:{1:Pl('Opening blue','Deep Ocean',[Ly('Whole room','Mosaic')]),2:Pl('Warm-up','Ethereal',Z.map(g=>Ly(g,'AUTO',['Rainbow','Bary Rainbow','Shining Stars','Proportion Rainbow']))),3:Pl('Friday groove','Solar Ember',[Ly('Pillars','AUTO'),Ly('Top bars','Shining Stars'),Ly('Rungs','AUTO')]),4:Pl('Pillars up','Cyberpunk',[Ly('Pillars','Power Bar'),Ly('Top bars','Chromatic Chaser'),Ly('Rungs','Middle Bar')]),5:Pl('Band intro','Cyberpunk',[Ly('Whole room','Concentric Radial Ripple')]),6:Pl('Peak','Neon Acid',[Ly('Whole room','AUTO',['Monolithic Beat Blast','Flip-Flop','Beat Blast Kick','Horizon Scanning Blade'])]),8:Pl('Free','Follow the music',Z.map(g=>Ly(g,'AUTO')))},
  2:{1:Pl('Christmas','Solar Ember',[Ly('Whole room','AUTO',[...XMAS])]),2:Pl('Snow','Ethereal',[Ly('Whole room','Snow Globe')])}},
 lists:[{n:'Friday night',loop:true,shuffle:false,cues:[Cue('Opening blue',1,'','fade to black'),Cue('Warm-up',2,'45:00'),Cue('Pillars up',4,'','wipe left to right',2.2),Cue('Friday groove',3,'05:00'),Cue('Band intro',5,'','iris open',1.8),Cue('Peak',6,'','flash cut',.8),Cue('Free',8)]},{n:'Christmas evening',loop:true,shuffle:false,cues:[Cue('Christmas',1,'30:00',CHOOSE,2,2),Cue('Snow',2,'10:00','ember dissolve',3,2)]}],
 tls:[{n:'Third song',tempo:126,audio:[{n:'03 Third song.wav',t:0,len:238}],cues:[{st:1,pl:1,t:0,len:30,ft:'fade to black',ftm:2},{st:1,pl:4,t:34,len:56,ft:CHOOSE,ftm:2},{st:1,pl:6,t:92,len:40,ft:'flash cut',ftm:.5},{st:1,pl:3,t:136,len:90,ft:CHOOSE,ftm:2}],marks:[{t:32,n:'Verse'},{t:92,n:'Drop'},{t:134,n:'Break'}]}],
 pals:PALS(),groups:GROUPS(),patch:address(chandelier()),
 moods:[['Calm','Deep Ocean','Ethereal',3],['Groove','Cyberpunk','Monochrome Chrome',3],['Build-up','Solar Ember','Solar Ember',2],['Drop','Neon Acid','Neon Acid',.8]].map(([n,a,b,t])=>({n,a,b,t})),
 dev:[['DiGidot C4','Art-Net node, 4 pixel outputs','2.0.0.10','1 to 9',true],['DMX node','Art-Net node, 2 DMX ports','2.0.0.11','10',true],['Simulator','Built-in preview','this computer','all',true],['ESP32 chandelier','UDP link of today','192.168.0.x','none',false]].map(([n,type,ip,uni,on])=>({n,type,ip,uni,on})),
 rin:[['MIDI CC 7','Pad controller','Master',''],['MIDI note 36','Pad controller','Go',''],['MIDI note 39','Pad controller','Tap',''],['MIDI note 41','Foot pedal','New look',''],['OSC /vialactee/place','Lighting console','Storage Place on Deck B','4']].map(([rx,from,ac,av])=>({on:true,rx,from,ac,av})),
 rout:[['Drop','MIDI note 60, ch 1','Lighting console'],['Section change','OSC /cue/next','Lighting console'],['Beat 1 of the bar','MIDI note 36, ch 1','Media server'],['Storage Place change','MIDI program = place number','Lighting console'],['Tempo, all the time','MIDI clock','Lighting console']].map(([ev,tx,to])=>({on:true,ev,tx,to})),
 o:{}});
const empty=()=>({name:'New Setup',st:{1:{}},lists:[{n:'Cue List',loop:true,shuffle:false,cues:[]}],tls:[],pals:PALS(),groups:[],patch:[],moods:example().moods,dev:[],rin:[],rout:[],o:{}});
/* 170 RGB pixels per universe, each output starts on a new universe */
function address(p){let uni=1;for(const o of[...new Set(p.map(f=>f.out))].sort((a,b)=>a-b)){let k=0,dm=0;for(const f of p.filter(f=>f.out==o)){if(f.type=='WS2812 strip'){f.uni=uni+(k/170|0);f.ch=k%170*3+1;k+=f.px}else{const n=TYPES[f.type];const base=Math.ceil(k/170);if(dm%512+n>512)dm=(Math.floor(dm/512)+1)*512;f.uni=uni+base+(dm/512|0);f.ch=dm%512+1;dm+=n}}uni+=Math.max(1,Math.ceil(k/170)+Math.ceil(dm/512))}return p}

let D=example(),R;
const freshR=()=>({dk:{A:{st:1,pl:3,tab:0},B:{st:1,pl:5,tab:0}},xf:0,fade:null,list:0,cue:3,play:false,auto:false,bpm:126,phase:0,frz:false,bo:false,hit:'',op:false,view:'Layers',win:'',sel:{},clip:null,prog:.55,ms:255,dfrz:{},dbo:{},flt:{},ident:'',tab:{},tl:{play:false,pos:40,zoom:4,on:-1},act:[],log:[],q:'',lang:'en',theme:'dark',learn:-1,name:{},big:'Output',eff:'Impact Shockwave',uni:1,cell:0,fad:{},snap:{},asm:false});
R=freshR();
const now=()=>new Date().toTimeString().slice(0,8);
const log=(kind,m)=>{R.log.unshift({t:now(),kind,m});R.log.length=Math.min(R.log.length,200)};
let said=0;const say=(m,kind='Info')=>{R.msg=m;said++;log(kind,m)};
const act=(dir,m)=>{R.act.unshift({t:now(),dir,m});R.act.length=Math.min(R.act.length,60)};

/* paths, undo */
const root=()=>({D,R}),get=p=>p.split('.').reduce((o,k)=>o?.[k],root());
const put=(p,v)=>{const a=p.split('.'),k=a.pop();get(a.join('.'))[k]=v};
const val=(k,d)=>D.o[k]===undefined?d:D.o[k];
const json=()=>JSON.stringify(D,(k,v)=>k=='now'?undefined:v);
let last,undo=[],redo=[];
const commit=()=>{const j=json();if(j!=last){undo.push(last);if(undo.length>60)undo.shift();redo=[];last=j}};
const swap=(a,b)=>{if(!a.length)return false;b.push(last);last=a.pop();D=JSON.parse(last);rollAll();return true};
const loadD=d=>{D=d;last=json();undo=[];redo=[];Object.assign(R,{dk:freshR().dk,cue:0,list:0,sel:{},snap:{},xf:0,fade:null,prog:0});rollAll()};

/* places and looks */
const place=(st,pl)=>D.st[st]?.[pl],deckPl=d=>place(R.dk[d].st,R.dk[d].pl),other=d=>d=='A'?'B':'A',live=()=>R.xf<.5?'A':'B';
const BLANK=()=>Pl('',D.pals[0].n,[Ly('Whole room','')]);
const own=d=>{const{st,pl}=R.dk[d];D.st[st]??={};return D.st[st][pl]??=BLANK()};
const base=d=>`D.st.${R.dk[d].st}.${R.dk[d].pl}`,lay=d=>{const p=own(d);R.dk[d].tab=clamp(R.dk[d].tab,0,p.layers.length-1);return p.layers[R.dk[d].tab]};
const grp=n=>D.groups.find(g=>g.n==n),isRoom=g=>g=='Whole room';
const usable=(p,l)=>l.allow.filter(n=>{const f=fxOf(n);return f&&f.e>=p.emin&&f.e<=p.emax&&!((p.noflash||val('noflash',false))&&f.flash)});
const roll=(p,l)=>{const u=usable(p,l),a=u.filter(n=>n!=l.now);l.now=a.length?a[Math.random()*a.length|0]:u[0]||null};
const rollPlace=p=>p&&p.layers.forEach(l=>{if(l.fx=='AUTO')roll(p,l)});
const rollAll=()=>Object.values(D.st).forEach(s=>Object.values(s).forEach(rollPlace));
const isAuto=p=>!!p?.layers.some(l=>l.fx=='AUTO');
const list=()=>D.lists[R.list=clamp(R.list,0,D.lists.length-1)],cueNow=()=>list().cues[R.cue];
const secs=s=>{if(!s)return 0;const a=String(s).split(':').map(Number);return a.some(isNaN)?0:a.reduce((x,y)=>x*60+y,0)};
const mmss=s=>`${String(s/60|0).padStart(2,'0')}:${String(Math.floor(s%60)).padStart(2,'0')}`;
/* Operator: changes made to a place are dropped when you leave it */
const leave=d=>{if(R.op&&R.snap[d]){const{key,j}=R.snap[d],[st,pl]=key;if(j){D.st[st][pl]=JSON.parse(j);rollPlace(D.st[st][pl])}else delete D.st[st]?.[pl]}R.snap[d]=null};
const keep=d=>{const{st,pl}=R.dk[d],p=place(st,pl);R.snap[d]=R.op?{key:[st,pl],j:p?JSON.stringify(p):''}:null};
const setDeck=(d,st,pl)=>{leave(d);R.dk[d]={st:+st,pl:+pl,tab:0};keep(d);act('out',`Deck ${d}: Storage ${st}, Place ${pl}`)};
const fadeTo=(to,t=val('ftime',2),k=val('ftype',CHOOSE))=>{const f=deckPl(to?'B':'A')?.fades,pool=f?.length?f:FADES;R.fade={from:R.xf,to,t0:performance.now(),t:Math.max(.01,+t)*1000,k:k==CHOOSE?pool[Math.random()*pool.length|0]:k}};
const call=(st,pl,t,k)=>{const l=live();if(R.dk[l].st==st&&R.dk[l].pl==pl)return;const d=other(l);setDeck(d,st,pl);fadeTo(d=='A'?0:1,t,k)};
const cue=i=>{const c=list().cues,n=c.length;if(!n)return say('This Cue List is empty. Add a cue first.','Warning');if(i>=n&&!list().loop)return R.play=false,say('End of the Cue List.');R.cue=list().shuffle&&i>R.cue&&n>1?(R.cue+1+Math.random()*(n-1)|0)%n:(i+n)%n;R.prog=0;R.auto=false;const q=c[R.cue];call(q.st,q.pl,q.t,q.ft);say(`Cue ${R.cue+1}: ${q.n}`)};
const HIT={Strobe:1,Flash:1,Blinder:1,Colour:1};
const doAct=(ac,av)=>{const i=ac.indexOf('Storage Place on Deck ');if(i==0)setDeck(ac.at(-1),R.dk[ac.at(-1)].st,clamp(+av||1,1,256));else if(ac=='Master'){R.ms=clamp(+av||0,0,255)}else if(ac=='Cue List > Play'){const k=D.lists.findIndex(l=>l.n==av);if(k<0)return say(`No Cue List named "${av}".`,'Warning');R.list=k;R.play=true;cue(0)}else if(ac=='Strobe'){R.hit='Strobe';setTimeout(()=>R.hit='',600)}else({Go:()=>A.go(),Back:()=>A.back(),'Play/Pause':()=>A.pp(),'New look':()=>A.look(live()),Autopilot:()=>A.auto(),Blackout:()=>A.flag('bo'),Freeze:()=>A.flag('frz'),Tap:()=>A.tap()})[ac]();say(`Done: ${ac}${av?' '+av:''}`)};
const fire=ev=>{act('in',`Music event: ${ev}`);D.rout.filter(r=>r.on&&r.ev==ev).forEach(r=>act('out',`${ev}: ${r.tx} to ${r.to}`))};

/* controls. A key without a dot lives in the options of the setup. */
const pathOf=k=>k.includes('.')?k:'D.o.'+k,cur=(k,d)=>{const v=get(pathOf(k));return v===undefined?d:v};
const B=(t,a,o='')=>`<button data-a="${esc(a)}" ${o}>${t}</button>`;
const T=(t,k,d=false,o='')=>{const v=!!cur(k,d);return`<button data-t="${esc(k)}" aria-pressed="${v}" class="${v?'on':''}" ${o}>${t}</button>`};
const C=(t,k,d=false)=>`<label class="ck"><input type="checkbox" data-k="${esc(k)}" ${cur(k,d)?'checked':''}>${t}</label>`;
const S=(t,k,a,b,s,d,u='')=>{const v=cur(k,d);return`<label class="f"><span>${t}</span><input type="range" data-k="${esc(k)}" data-u="${u}" min="${a}" max="${b}" step="${s}" value="${v}"><output>${v}${u}</output></label>`};
const Q=(t,k,opts,d,o='')=>{const v=cur(k,d);const h=opts.map(x=>{const[a,b]=Array.isArray(x)?x:[x,x];return`<option value="${esc(a)}" ${a==v?'selected':''}>${esc(b)}</option>`}).join('');const s=`<select data-k="${esc(k)}" ${t?'':`aria-label="${esc(k.split('.').pop())}"`} ${o}>${h}</select>`;return t?`<label class="f"><span>${t}</span>${s}</label>`:s};
const I=(t,k,d='',type='text',o='')=>{const s=`<input type="${type}" data-k="${esc(k)}" value="${esc(cur(k,d))}" ${t?'':`aria-label="${esc(k.split('.').pop())}"`} ${o}>`;return t?`<label class="f"><span>${t}</span>${s}</label>`:s};
const H=t=>`<h3>${t}</h3>`,row=(...x)=>`<div class="r">${x.join('')}</div>`,gap='<span class="g"></span>';
const live_=(k,tag='span',o='')=>`<${tag} data-l="${k}" ${o}></${tag}>`,meter=(t,k)=>`<div class="f"><span>${t}</span><span class="bar"><i data-l="${k}"></i></span></div>`;
const table=(heads,rows,o='')=>`<div class="sc" data-s="${o||heads.join('')}"><table><thead><tr>${heads.map(h=>`<th>${h}</th>`).join('')}</tr></thead><tbody>${rows.join('')||`<tr><td colspan="${heads.length}" class="dim">Nothing here yet. Press Add.</td></tr>`}</tbody></table></div>`;
/* lists that can be edited: Add, Remove, Duplicate, up, down */
const at=p=>{const a=get(p)||[];return a.length?(R.sel[p]=clamp(R.sel[p]??(p==cuesPath()?R.cue:0),0,a.length-1)):-1};
const cuesPath=()=>`D.lists.${R.list}.cues`;
const tools=(p,...more)=>{const i=at(p),n=(get(p)||[]).length,x=i<0?'disabled':'';return row(B('+ Add','add|'+p),B('Remove','rem|'+p,x),B('Duplicate','dup|'+p,x),B('▲','mv|'+p+'|-1',`title="Position Up" ${i<1?'disabled':''}`),B('▼','mv|'+p+'|1',`title="Position Down" ${i<0||i>n-2?'disabled':''}`),...more)};
const pickRow=(p,i,cells,cls='')=>`<tr data-row="${p}|${i}" class="${at(p)==i?'sel':''} ${cls}"><td>${B(i+1,`sel|${p}|${i}`,`title="Select row ${i+1}"`)}</td>${cells.map(c=>`<td>${c}</td>`).join('')}</tr>`;
const uniq=(a,n)=>{let k=1,m=n;while(a.some(x=>x.n==m))m=`${n} ${++k}`;return m};
const NEW=p=>{const a=get(p);if(p=='D.lists')return{n:uniq(a,'Cue List'),loop:true,shuffle:false,cues:[]};if(p=='D.tls')return{n:uniq(a,'Timeline'),tempo:120,audio:[],cues:[],marks:[]};if(p=='D.pals')return{n:uniq(a,'New colors'),c:['#ff0000','#00ff00','#0000ff','#ffffff']};if(p=='D.groups')return{n:uniq(a,'Group'),segs:[],col:'#ffffff',int:255,out:true,solo:false};if(p=='D.dev')return{n:'New device',type:'Art-Net node',ip:'2.0.0.12',uni:'11',on:true};if(p=='D.rin')return{on:true,rx:'press Learn',from:'any',ac:'Go',av:''};if(p=='D.rout')return{on:true,ev:'Drop',tx:'MIDI note 61, ch 1',to:'Lighting console'};if(/cues$/.test(p)&&p.startsWith('D.lists')){const d=live(),q=deckPl(d);return Cue(q?.n||'Place '+R.dk[d].pl,R.dk[d].pl,'',CHOOSE,2,R.dk[d].st)}if(/audio$/.test(p))return{n:`Song ${a.length+1}.wav`,t:Math.round(R.tl.pos),len:180};if(/marks$/.test(p))return{t:Math.round(R.tl.pos),n:'Marker '+(a.length+1)};return{st:1,pl:1,t:Math.round(R.tl.pos),len:20,ft:CHOOSE,ftm:2}};
const LAST={'D.lists':'Cue List','D.pals':'Global Color List'};
const refs=(what,from,to)=>Object.values(D.st).forEach(s=>Object.values(s).forEach(p=>{if(what=='pals'&&p.pal==from)p.pal=to;if(what=='groups')p.layers.forEach(l=>{if(l.g==from)l.g=to})}));

/* a new place: what the page is filled with */
const free=st=>range(256,i=>i+1).filter(i=>!place(st,i));
const npNew=(st,pl)=>({st:+st||R.dk[other(live())].st,pl:+pl||free(+st||R.dk[other(live())].st)[0],n:'',kind:'auto',where:'One layer per group',pal:D.pals[0].n,set:'All',every:80,fx:{}});
const npGroups=q=>{const g=D.groups.filter(g=>!isRoom(g.n)).map(g=>g.n);return q.where=='Whole room'||!g.length?['Whole room']:g};
const npPool=(g,set)=>{const a=FX.filter(x=>isRoom(g)?(set=='Christmas'?x.xmas:x.room&&!x.xmas):!x.room),b=a.filter(x=>set=='Calm'?x.e<.55:set=='Party'?x.e>=.7:set=='No flash'?!x.flash:true);return(b.length?b:a).map(x=>x.n)};
const npFx=(q,g,i)=>{const pool=FX.filter(x=>isRoom(g)?x.room:!x.room).map(x=>x.n),v=q.fx[i];if(v=='AUTO'&&q.kind=='mixed')return v;return pool.includes(v)?v:q.kind=='mixed'&&i==0?'AUTO':isRoom(g)?'Mosaic':['Power Bar','Shining Stars','Middle Bar'][i%3]};

const A={
 say:m=>say(m),win:(w,...a)=>{R.win=w;R.warg=a;R.name={}},close:()=>{R.win='';R.learn=-1},view:v=>{R.view=v;R.win='';R.op=false},pop:()=>{},
 undo:()=>say(swap(undo,redo)?'Undone.':'Nothing to undo.'),redo:()=>say(swap(redo,undo)?'Done again.':'Nothing to redo.'),
 sel:(p,i)=>{R.sel[p]=+i;if(p=='D.lists'&&R.list!=+i){R.list=+i;R.cue=0;R.prog=0;R.play=false}},
 add:p=>{const a=get(p),i=at(p)+1,cu=cueNow();a.splice(i,0,NEW(p));R.sel[p]=i;if(p==cuesPath()&&cu)R.cue=a.indexOf(cu);if(p=='D.lists')A.sel(p,i);say('Added.')},
 dup:p=>{const a=get(p),i=at(p),cu=cueNow(),c=JSON.parse(JSON.stringify(a[i]));if(LAST[p]||p=='D.groups')c.n=uniq(a,c.n);a.splice(i+1,0,c);R.sel[p]=i+1;if(p==cuesPath())R.cue=a.indexOf(cu);if(p=='D.lists')A.sel(p,i+1);say('Duplicated.')},
 rem:p=>{const a=get(p),i=at(p),cu=cueNow();if(p=='D.groups'&&isRoom(a[i].n))return say('"Whole room" stays: room effects need it.','Warning');if(LAST[p]&&a.length<2)return say(`A setup keeps at least one ${LAST[p]}.`,'Warning');const[x]=a.splice(i,1);if(p==cuesPath())R.cue=Math.max(0,a.includes(cu)?a.indexOf(cu):Math.min(R.cue,a.length-1));if(p=='D.lists'){R.list=0;R.cue=0;R.sel[p]=0}if(p=='D.pals')refs('pals',x.n,a[0].n);say('Removed. Undo brings it back.')},
 mv:(p,k)=>{const a=get(p),i=at(p),j=i+ +k,cu=cueNow(),li=list();[a[i],a[j]]=[a[j],a[i]];R.sel[p]=j;if(p==cuesPath())R.cue=a.indexOf(cu);if(p=='D.lists')R.list=a.indexOf(li);say('Moved.')},
 clear:p=>{const a=get(p);a.length=0;if(p==cuesPath())R.cue=0;say('Cleared. Undo brings it back.')},
 /* decks */
 pl:(d,n)=>{const o=other(d);if(R.dk[o].st==R.dk[d].st&&R.dk[o].pl==+n)return say(`Place ${n} is already on Deck ${o}.`,'Warning');setDeck(d,R.dk[d].st,n);if(live()==d){R.play=false;R.auto=false}say(`Deck ${d}: Storage Place ${n}${deckPl(d)?.n?', '+deckPl(d).n:''}`)},
 home:d=>{const e=$(`[data-a="pl|${d}|${R.dk[d].pl}"]`);R.scroll=()=>$(`[data-a="pl|${d}|${R.dk[d].pl}"]`)?.scrollIntoView({block:'nearest'});say(`Deck ${d}: back to Storage Place ${R.dk[d].pl}`)},
 look:d=>{const p=deckPl(d);if(!isAuto(p))return say('This place has no AUTO layer, so it has only one look.','Warning');rollPlace(p);R.nl=0;say('New look: '+p.layers.map(l=>(l.fx=='AUTO'?l.now:l.fx)||'nothing').join(', '))},
 keepLook:d=>{const p=deckPl(d);if(!p)return say('This place is empty.','Warning');const s=D.st[R.dk[d].st];let n=1;while(s[n])n++;const c=JSON.parse(JSON.stringify(p));c.n=(p.n||'Look')+' look';c.layers.forEach((l,i)=>{if(l.fx=='AUTO')l.fx=p.layers[i].now||''});s[n]=c;say(`Look kept as Storage Place ${n}, "${c.n}".`)},
 notThis:d=>{const p=own(d),l=lay(d);if(l.fx!='AUTO'||!l.now)return say('Only an AUTO layer can refuse an effect.','Warning');if(l.allow.length<2)return say('One effect must stay allowed.','Warning');const n=l.now;l.allow=l.allow.filter(x=>x!=n);roll(p,l);say(`${n} will not come back on this layer. Now ${l.now||'nothing'}.`)},
 cueAdd:d=>{const p=deckPl(d),i=R.dk[d];list().cues.push(Cue(p?.n||'Place '+i.pl,i.pl,'',val('ftype',CHOOSE),+val('ftime',2),i.st));say(`Added at the end of ${list().n}.`)},
 dflag:(k,d)=>{R[k][d]=!R[k][d];say(`Deck ${d}: ${k=='dfrz'?'Freeze':'Blackout'} ${R[k][d]?'on':'off'}`)},
 flt:d=>pop(['None','Red','Green','Blue','Amber','Black and white','Invert'].map(f=>[f,`setflt|${d}|${f}`,R.flt[d]==f||(!R.flt[d]&&f=='None')])),setflt:(d,f)=>{R.flt[d]=f=='None'?'':f;say(`Deck ${d}: color filter ${f}`)},
 more:d=>pop([['Storage Place settings...',`win|Storage Place|${d}`],['Copy',`pc|${d}|copy`],['Paste',`pc|${d}|paste`],['Swap with the other deck',`pc|${d}|swap`],['Clear',`pc|${d}|clear`],['Import Storage Place...','win|Import'],['Export Storage Place...','win|Export']]),
 pc:(d,k)=>{const{st,pl}=R.dk[d],s=D.st[st]??={};if(k=='copy'){if(!s[pl])return say('This place is empty.','Warning');R.clip=JSON.stringify(s[pl]);say(`Copied Storage Place ${pl}.`)}if(k=='paste'){if(!R.clip)return say('Nothing was copied yet.','Warning');s[pl]=JSON.parse(R.clip);rollPlace(s[pl]);say(`Pasted on Storage Place ${pl}.`)}if(k=='clear'){delete s[pl];say(`Storage Place ${pl} cleared. Undo brings it back.`)}if(k=='swap'){const o=R.dk[other(d)],t=D.st[o.st]??={},x=s[pl],y=t[o.pl];y?s[pl]=y:delete s[pl];x?t[o.pl]=x:delete t[o.pl];say(`Swapped places ${pl} and ${o.pl}.`)}},
 /* the page that makes a Storage Place */
 np:(d,pl)=>{R.np=npNew(d&&R.dk[d].st,pl);R.win='New Storage Place';R.warg=[]},
 npk:k=>{R.np.kind=k},
 npmake:()=>{const q=R.np,s=D.st[q.st]??={};if(s[q.pl])return say(`Place ${q.pl} is already used.`,'Warning');
  const gs=npGroups(q),l=gs.map((g,i)=>{const pool=npPool(g,q.set),fx=q.kind=='auto'?'AUTO':npFx(q,g,i);return Ly(g,fx,pool)});
  const p=Pl(q.n.trim()||'Place '+q.pl,q.pal,l);p.every=+q.every;rollPlace(p);s[q.pl]=p;const d=other(live());setDeck(d,q.st,q.pl);R.np=null;R.win='';R.view='Layers';say(`Storage Place ${q.pl}, "${p.n}", is ready on Deck ${d}. Press Auto Fade to put it on stage.`)},
 /* layers */
 tab:(d,i)=>{R.dk[d].tab=+i},
 ladd:d=>{const p=own(d);if(p.layers.length>7)return say('A place holds up to 8 layers here.','Warning');const used=p.layers.map(l=>l.g),g=D.groups.find(g=>!isRoom(g.n)&&!used.includes(g.n))?.n||'Whole room';p.layers.push(Ly(g,''));R.dk[d].tab=p.layers.length-1;say('Layer added.')},
 lrem:d=>{const p=own(d);if(p.layers.length<2)return say('A place keeps at least one layer.','Warning');p.layers.splice(R.dk[d].tab,1);say('Layer removed.')},
 lmv:(d,k)=>{const l=own(d).layers,i=R.dk[d].tab,j=i+ +k;if(j<0||j>=l.length)return;[l[i],l[j]]=[l[j],l[i]];R.dk[d].tab=j;say('Layer moved. The last tab is drawn on top.')},
 ldef:d=>{const l=lay(d);Object.assign(l,{sub:255,mix:'Normal',mute:false,solo:false,p:{}});say('Layer back to its default values.')},
 ltick:(d,k)=>{const l=lay(d),pool=FX.filter(x=>isRoom(l.g)?x.room:!x.room);l.allow=pool.filter(x=>k=='all'||(k=='none'?false:k=='calm'?x.e<.55:k=='party'?x.e>=.7:!x.flash)).map(x=>x.n);if(!l.allow.includes(l.now))roll(own(d),l);say(`${l.allow.length} effects allowed.`)},
 /* crossfader, cue list, master */
 fade:k=>{fadeTo(k=='auto'?(live()=='A'?1:0):+k);say(`Fade to Deck ${R.fade.to?'B':'A'}: ${R.fade.k}`)},
 go:()=>cue(R.cue+1),back:()=>cue(R.cue-1),goto:i=>{cue(+i);R.play=true},pp:()=>{if(R.auto){R.auto=false;R.play=true}else R.play=!R.play;const q=cueNow();if(R.play&&!q){R.play=false;return say('This Cue List is empty. Add a cue first.','Warning')}if(R.play)call(q.st,q.pl,q.t,q.ft);say(R.play?'Running.':'Paused.')},
 auto:()=>{R.auto=!R.auto;if(R.auto){const e=Object.entries(D.st[1]||{}).find(([,p])=>p.n=='Free')||Object.entries(D.st[1]||{}).find(([,p])=>isAuto(p));if(!e){R.auto=false;return say('Autopilot needs a place with an AUTO layer.','Warning')}call(1,+e[0],2,CHOOSE)}say(R.auto?'Autopilot on. The algorithm runs the Free place.':'Autopilot off.')},
 flag:k=>{R[k]=!R[k];say(`${{bo:'Blackout',frz:'Freeze'}[k]} ${R[k]?'on':'off'}`)},
 mode:()=>{['A','B'].forEach(leave);R.op=!R.op;['A','B'].forEach(keep);say(R.op?'Operator: changes to a place are dropped when you leave it.':'Programmer: changes are kept.')},
 bpm:k=>{R.bpm=clamp(R.bpm*k,30,300);say(`Tempo ${R.bpm.toFixed(1)}`)},resync:()=>{R.phase=0;say('This is beat 1.')},
 tap:()=>{const n=performance.now();R.taps=(R.taps||[]).filter(t=>n-t<3000).concat(n);if(R.taps.length>2){R.bpm=clamp(60000*(R.taps.length-1)/(n-R.taps[0]),30,300);say(`Tempo ${R.bpm.toFixed(1)}`)}else say(`Tap ${3-R.taps.length} more.`)},
 allgroups:()=>{D.groups.forEach(g=>Object.assign(g,{int:255,out:true,solo:false}));say('All groups at full.')},
 gseg:(i,id)=>{const g=D.groups[i];g.segs=g.segs.includes(id)?g.segs.filter(x=>x!=id):[...g.segs,id];say(`${g.n}: ${g.segs.length} fixtures`)},
 mood:n=>{const m=D.moods[n],d=live();own(d).pal=m.a;say(`${m.n}: ${m.a} on Deck ${d}`)},
 /* files */
 menuSave:()=>{store(D.name);say(`Setup "${D.name}" saved in this browser.`)},
 newSetup:()=>{loadD(empty());R.win='';say('New Setup. File > Open Setup brings the example back.')},
 openSetup:n=>{const s=stored()[n];loadD(n=='Luciole test'&&!s?example():s||example());if(!s)D.name=n;last=json();R.win='';say(`Setup "${n}" opened.`)},
 delSetup:n=>{const s=stored();delete s[n];try{localStorage.fakeSetups=JSON.stringify(s)}catch{}say(`"${n}" deleted from this browser.`)},
 saveAs:()=>{const n=($('[data-n=setup]')?.value||'').trim();if(!n)return say('Give the setup a name.','Warning');D.name=n;store(n);R.win='';say(`Setup saved as "${n}".`)},
 theme:t=>{R.theme=t;say(`Theme: ${t}`)},lang:l=>{R.lang=l;say(l=='fr'?'Langue : français, pour les noms principaux.':'Language: English')},full:()=>{(document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.())?.catch?.(()=>{});say('Full Screen. Press Esc to leave it.')},
 big:k=>{R.big=k;R.win='Preview'},
 /* patch */
 fx1:()=>{const g=n=>$(`[data-n=${n}]`)?.value,type=g('ftype'),k=clamp(+g('fcount')||1,1,60);const ns=type=='WS2812 strip'?'strip':'par';for(let i=0;i<k;i++){let n=1;while(D.patch.some(f=>f.id==ns+n))n++;D.patch.push({id:ns+n,type,px:type=='WS2812 strip'?clamp(+g('fpx')||60,1,600):1,dir:g('fdir')||'h',x:20+(i*45)%400,y:225-(i*45/400|0)*20,out:clamp(+g('fout')||3,1,8),uni:0,ch:0,rev:false})}if(val('autoaddr',true))address(D.patch);R.sel['D.patch']=D.patch.length-1;R.win='Patch Editor';say(`${k} fixture${k>1?'s':''} added.`)},
 frem:()=>{const f=D.patch[at('D.patch')];D.patch.splice(at('D.patch'),1);D.groups.forEach(g=>g.segs=g.segs.filter(s=>s!=f.id));if(val('autoaddr',true))address(D.patch);say(`${f.id} removed.`)},
 faddr:()=>{address(D.patch);say('Addresses written again: 170 pixels per universe, each output on a new universe.')},
 room:()=>{D.patch=address(chandelier());D.groups=GROUPS();say('Chandelier with 11 fixtures and 4 groups.')},
 ident:id=>{R.ident=R.ident==id?'':id;say(R.ident?`${id} blinks on the Preview Output.`:'Identify off.')},
 fgroup:()=>{const f=D.patch[at('D.patch')];D.groups.push({n:uniq(D.groups,'Group'),segs:f?[f.id]:[],col:'#ffffff',int:255,out:true,solo:false});R.sel['D.groups']=D.groups.length-1;A.view('Groups');say('Group created. Tick its fixtures.')},
 /* devices, remote */
 search:()=>{const n=D.dev.some(d=>d.ip=='2.0.0.21');if(!n)D.dev.push({n:'Found node',type:'Art-Net node, 8 outputs',ip:'2.0.0.21',uni:'not set',on:false});say(n?'No new device answered.':'One new device answered: 2.0.0.21')},
 devtest:i=>say(`${D.dev[i].n}: ${D.dev[i].on?'answered in 0.4 ms':'does not answer'}`,D.dev[i].on?'Info':'Warning'),
 rtest:(p,i)=>{const r=get(p)[i];if(p=='D.rout'){act('out',`${r.ev}: ${r.tx} to ${r.to}`);say(`Sent once: ${r.tx} to ${r.to}`)}else{act('in',`${r.rx} from ${r.from}: ${r.ac}`);doAct(r.ac,r.av)}},
 learn:i=>{R.learn=R.learn==+i?-1:+i;say(R.learn<0?'Learn cancelled.':'Waiting for a message. Press "Send a fake pad press".')},
 pad:()=>{const m='MIDI note '+(40+Math.random()*40|0);act('in',`${m} from Pad controller`);if(R.learn>=0&&D.rin[R.learn]){Object.assign(D.rin[R.learn],{rx:m,from:'Pad controller'});R.learn=-1;say(`Learned: ${m}`)}else{const r=D.rin.find(r=>r.on&&r.rx==m);r?doAct(r.ac,r.av):say(`${m} received. No rule uses it.`)}},
 clearact:()=>{R.act=[];say('Activity cleared.')},
 evt:e=>{fire(e);if(e=='Drop'){R.hit='Flash';setTimeout(()=>R.hit='',250)}const q=deckPl(live());if((e=='Drop'&&q?.ondrop)||(e=='Section change'&&q?.onsec))rollPlace(q);if(e=='Beat 1 of the bar')R.phase=0;say(`Trigger sent: ${e}`)},
 restart:w=>say(`${w} restarted. The lights kept their last picture for 2 seconds.`),
 /* tools */
 wtab:(w,t)=>{R.tab[w]=t},eff:n=>{R.eff=n},effto:d=>{const f=fxOf(R.eff),l=lay(d);if(f.room){own(d).layers=[Object.assign(l,{g:'Whole room',fx:f.n})];R.dk[d].tab=0}else{if(isRoom(l.g)){l.g=D.groups.find(g=>!isRoom(g.n))?.n||l.g}l.fx=f.n}say(`${f.n} on Deck ${d}, ${lay(d).g}.`)},
 effdef:()=>{Object.keys(D.o).filter(k=>k.startsWith('eff_'+R.eff+'_')).forEach(k=>delete D.o[k]);say(`${R.eff}: factory values.`)},
 uni:k=>{R.uni=clamp(R.uni+ +k,1,64);R.cell=0},cell:()=>{},fad0:k=>{for(let i=1;i<17;i++)R.fad[i]=+k;say(`16 faders at ${k}.`)},
 logc:()=>{R.log=[];R.msg='Logfile cleared.'},pal:n=>{own(live()).pal=n;say(`${n} on Deck ${live()}`)},
 /* timelines */
 tlp:()=>{R.tl.play=!R.tl.play;R.tl.on=-1;say(R.tl.play?'Timeline playing.':'Timeline paused.')},tls:()=>{Object.assign(R.tl,{play:false,pos:0,on:-1});say('Timeline stopped.')},
 zoom:k=>{R.tl.zoom=clamp(R.tl.zoom*k,1,16);say(`Zoom ${R.tl.zoom} pixels per second`)},
 tlsel:(k,i)=>{R.tab.tl=k;R.sel[`D.tls.${at('D.tls')}.${k}`]=+i},
 analyse:()=>{const t=D.tls[at('D.tls')];const e=Math.max(60,...t.audio.map(a=>a.t+a.len));t.tempo=126;t.marks=['Intro','Verse','Build-up','Drop','Break','Drop 2','Outro'].map((n,i)=>({n,t:Math.round(e*i/7)}));say('Analysed: 126.0 BPM, 7 sections. Example values.')},
 marks2cues:()=>{const t=D.tls[at('D.tls')],pl=Object.keys(D.st[1]||{}).map(Number);if(!t.marks.length||!pl.length)return say('This needs markers and at least one Storage Place.','Warning');const m=[...t.marks].sort((a,b)=>a.t-b.t);t.cues=m.map((x,i)=>({st:1,pl:pl[i%pl.length],t:x.t,len:(m[i+1]?.t??x.t+30)-x.t,ft:CHOOSE,ftm:2}));say(`${t.cues.length} cue segments made from markers.`)},
 touchfade:(d,n)=>{call(R.dk[d].st,+n,val('ftime',2),val('ftype',CHOOSE));R.play=false;R.auto=false;say(`${deckPl(other(live()))?.n||'Place '+n} is coming in.`)},
 copyrev:()=>{const m=revText();navigator.clipboard?.writeText(m).then(()=>{},()=>{});R.rev=true;say('Your answers are copied. They are also shown under the list.')}
};
const stored=()=>{try{return JSON.parse(localStorage.fakeSetups||'{}')}catch{return{}}},store=n=>{try{const s=stored();s[n]=JSON.parse(json());localStorage.fakeSetups=JSON.stringify(s)}catch{say('This browser refuses to keep files for this page.','Warning')}};
const pop=items=>{R.pop=items};
