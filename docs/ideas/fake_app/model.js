'use strict';
/* State, controls and actions of the fake app. Nothing here talks to the engine. */
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const range=(n,f=i=>i)=>Array.from({length:n},(_,i)=>f(i)),clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const FX=FXRAW.map(([n,l,f,room,e],i)=>({n,l,f,room:!!room,e,xmas:i>=29,flash:f=='flash',c:l=='level'||l=='spectrum'?'S2L':'M2L'}));
const fxOf=n=>FX.find(x=>x.n==n),STRIP=FX.filter(x=>!x.room).map(x=>x.n),ROOM=FX.filter(x=>x.room&&!x.xmas).map(x=>x.n),XMAS=FX.filter(x=>x.xmas).map(x=>x.n);
const FADES='smooth cosine crossfade,cosine fade,fade in out,fade to black,breath dip,global change,wipe left to right,wipe right to left,vertical wipe,directional wipe,silk wipe,silk wipe reverse,prism sweep,pendulum sweep,iris open,iris close,box wipe,spiral,ember dissolve,luma melt,zipper merge,collider,fuse detonate,liquid geyser,gravity drop,shatter ice,flash cut,staccato shutter,transformer cut,explosion,supernova,tesla arc,transient blip,weird glitch'.split(',');
const CHOOSE='The engine chooses',SMOOTH=FADES[0],SOFT='Any soft one',VIEWS=['Playing now','Cue Lists','Timelines'];
const TYPES={'WS2812 strip':3,'RGB PAR':3,'RGBW PAR':6,'Dimmer':1};
const ACTS=['Go','Back','Play/Pause','New look','Autopilot','Blackout','Freeze','Master','Tap','Strobe','Storage Place on Deck A','Storage Place on Deck B','Cue List > Play'];
const EVENTS=['Drop','Section change','Kick','Snare','Beat 1 of the bar','Build-up starts','Silence','Storage Place change','Tempo, all the time'];

/* example setup */
const Ly=(g,fx,allow)=>({g,fx,allow:allow||(g=='Whole room'?[...ROOM]:[...STRIP]),sub:255,mix:'Normal',mute:false,solo:false,p:{},now:null});
const Pl=(n,pal,layers)=>({n,pal,layers,sub:255,speed:1,every:80,max:3,part:true,emin:0,emax:1,noflash:false,fades:[]});
const Cue=(n,pl,dur='',ft=SMOOTH,t=2,st=1)=>({n,dur,st,pl,ft,t});
/* One setup is one chandelier: D holds its fixtures, its groups, its scenes and its cues, and nothing of another one.
   A fixture starts at x,y (y grows downward) and runs along its angle: 0 to the right, 90 up. */
const REST='The rest',STD=()=>[...(D?.groups||[]).filter(g=>g.part).map(g=>g.n),REST];/* the parts a new scene starts with */
const SHAPES={
 /* the first one shown: made up, the same on both sides, a double stem, three tiers and hanging tubes. Its bars start at the middle, so a chase opens outward */
 'Classic chandelier':[-1,1].flatMap((d,i)=>[['T',150,0,30],['M',98,0,100],['B',48,0,170]].map(([k,px,x,y])=>[k+(i+1),px,d<0?180:0,218,y,i+1]).concat([['A',80,150,112],['B',80,98,182],['C',75,48,247],['stem',138,9,170]].map(([k,px,x,y],j)=>[j==3?'C'+(i+1):'S'+(d<0?j+1:6-j),px,90,218+d*x,y,i+1]))),
 'Big chandelier':[['v4',173,90,431,204,1],['h32',48,0,383,85,1],['h31',48,0,383,171,1],['h30',47,0,383,1,1],['v3',173,90,383,245,1],['h20',91,0,292,16,1],['h00',205,0,0,16,1],['v2',173,90,292,245,2],['h11',87,0,205,73,2],['h10',86,0,205,189,2],['v1',173,90,205,188,2]],
 'Small chandelier':[['s2',108,90,255,210,1],['s1',49,90,175,210,1],['s3',92,90,335,210,1]],
 'Three frames (example)':[[10,70,110],[150,20,150],[330,90,95]].flatMap(([x,y,w],i)=>[['t',0,x,y],['b',0,x,y+w],['l',90,x,y+w],['r',90,x+w,y+w]].map(([k,a,X,Y])=>[k+(i+1),w,a,X,Y,i+1]))};
const shape=n=>address(SHAPES[n].map(([id,px,ang,x,y,out])=>({id,type:'WS2812 strip',px,ang,x,y,out,uni:0,ch:0,rev:false})));
const endOf=f=>f.type=='WS2812 strip'?[+f.x+f.px*Math.cos(f.ang*Math.PI/180),+f.y-f.px*Math.sin(f.ang*Math.PI/180)]:[+f.x,+f.y];
/* what each fixture is, worked out from positions only: the same rule as tools/try_roles.py. Used to suggest groups, never to change one */
const rolesOf=patch=>{const g=patch.map(f=>{const[a,b]=endOf(f);return{id:f.id,mx:(+f.x+a)/2,my:(+f.y+b)/2,lo:Math.min(f.y,b),hi:Math.max(f.y,b),up:f.type=='WS2812 strip'&&Math.abs(Math.sin(f.ang*Math.PI/180))>.8}}),out={};if(!g.length)return out;
 const xs=g.map(q=>q.mx).sort((a,b)=>a-b),n=xs.length,cut=n%2?xs[n>>1]:(xs[n/2-1]+xs[n/2])/2,top=Math.min(...g.map(q=>q.lo)),low=Math.max(...g.map(q=>q.hi)),st=g.filter(q=>q.up).sort((a,b)=>a.mx-b.mx);
 g.forEach(q=>{const s=out[q.id]=new Set(['all',q.up?'standing':'lying',q.mx<cut?'left':'right']);if(q.up)s.add(q==st[0]||q==st.at(-1)?'outer':'inner');else{const h=(q.my-top)/Math.max(1,low-top);s.add(h<.25?'top':h<.6?'middle':'low')}});return out};
const KINDS_=[['Standing','standing','#22b8e6'],['Top','top','#ff8c00'],['Middle','middle','#b482ff'],['Low','low','#ff5fa2'],['Lying','lying','#d8a657'],['Left','left','#5fd38d'],['Right','right','#7aa2ff'],['Outer','outer','#e6ff00'],['Inner','inner','#00c8b4']];
const same=(a,b)=>a.length==b.length&&a.every(x=>b.includes(x)),withRole=(patch,k)=>{const r=rolesOf(patch);return patch.map(f=>f.id).filter(id=>r[id].has(k))};
const Gr=(n,segs,col,part=false)=>({n,segs,col,part,int:255,out:true,solo:false}),ROOM_=patch=>({...Gr('Whole room',patch.map(f=>f.id),'#b4e61e'),role:'all'});
/* groups the positions suggest and that no group holds yet */
const suggested=(d=D)=>{const seen=d.groups.map(g=>g.segs);return KINDS_.map(([n,k,col])=>({n,k,col,segs:withRole(d.patch,k)})).filter(s=>s.segs.length&&!seen.some(x=>same(x,s.segs))&&seen.push(s.segs))};
/* the only group that fills itself */
const syncRoom=()=>{const w=D.groups.find(g=>g.role=='all');if(w)w.segs=D.patch.map(f=>f.id)};
const allIds=()=>D.patch.map(f=>f.id);
/* the parts of a scene, in order: each takes its fixtures among those still free, "The rest" takes what is left */
const zonesOf=names=>{const left=new Set(allIds());return names.map(n=>{const segs=(n==REST?[...left]:grp(n)?.segs||(left.has(n)?[n]:[])).filter(id=>left.has(id));segs.forEach(id=>left.delete(id));return{n,segs}})};
const PALS=()=>[['Cyberpunk','#00f0ff','#ff0080','#3c00b4','#0064ff'],['Solar Ember','#ff1e00','#ff8c00','#ffd700','#fff0c8'],['Deep Ocean','#00c8b4','#00ff96','#0050c8','#0a1450'],['Ethereal','#b482ff','#82ffc8','#ffb4a0','#dce6ff'],['Neon Acid','#39ff14','#e6ff00','#b400ff','#ff10f0'],['Monochrome Chrome','#ffffff','#b4becd','#464b55','#c8e6ff']].map(([n,...c])=>({n,c}));
const example=(name='Classic chandelier')=>{const X=exScenes(),patch=shape(name);if(name!='Big chandelier')Object.values(X).forEach(p=>TIED.forEach(n=>delete p.a.room[n]));/* those effects are written for the fixtures of that one */return{name,comps:exComps(),
 st:{1:{1:Pl('Opening blue','Deep Ocean',name=='Big chandelier'?[Ly('Whole room','Mosaic')]:[Ly('Lying','Rainbow'),Ly('Standing','Bary Rainbow')]),2:Pl('Warm-up','Ethereal',['Lying','Standing'].map(g=>Ly(g,'AUTO',['Rainbow','Bary Rainbow','Shining Stars','Proportion Rainbow']))),3:X.groove,4:Pl('Rising bars','Cyberpunk',[Ly('Lying','Middle Bar'),Ly('Top','Chromatic Chaser'),Ly('Standing','Power Bar')]),5:Pl('Band intro','Cyberpunk',[Ly('Whole room','Concentric Radial Ripple')]),6:X.peak,7:X.lines,8:X.free},
  2:{1:X.xmas,2:Pl('Snow','Ethereal',[Ly('Whole room','Snow Globe')])}},
 lists:[{n:'Friday night',loop:true,shuffle:false,cues:[Cue('Opening blue',1,'','fade to black'),Cue('Warm-up',2,'45:00'),Cue('Rising bars',4,'','wipe left to right',2.2),Cue('Friday groove',3,'05:00'),Cue('Band intro',5,'','iris open',1.8),Cue('Peak',6,'','flash cut',.8),Cue('Free',8)]},{n:'Christmas evening',loop:true,shuffle:false,cues:[Cue('Christmas',1,'30:00',CHOOSE,2,2),Cue('Snow',2,'10:00','ember dissolve',3,2)]}],
 tls:[{n:'Third song',tempo:126,audio:[{n:'03 Third song.wav',t:0,len:238}],cues:[{st:1,pl:1,t:0,len:30,ft:'fade to black',ftm:2},{st:1,pl:4,t:34,len:56,ft:CHOOSE,ftm:2},{st:1,pl:6,t:92,len:40,ft:'flash cut',ftm:.5},{st:1,pl:3,t:136,len:90,ft:CHOOSE,ftm:2}],marks:[{t:32,n:'Verse'},{t:92,n:'Drop'},{t:134,n:'Break'}]}],
 pals:PALS(),groups:[...KINDS_.filter(x=>!/Outer|Inner/.test(x[0])).map(([n,k,col])=>Gr(n,withRole(patch,k),col,n=='Standing'||n=='Top')),ROOM_(patch)],patch,
 moods:[['Calm','Deep Ocean','Ethereal',3],['Groove','Cyberpunk','Monochrome Chrome',3],['Build-up','Solar Ember','Solar Ember',2],['Drop','Neon Acid','Neon Acid',.8]].map(([n,a,b,t])=>({n,a,b,t})),
 dev:[['DiGidot C4','Art-Net node, 4 pixel outputs','2.0.0.10','1 to 9',true],['DMX node','Art-Net node, 2 DMX ports','2.0.0.11','10',true],['Simulator','Built-in preview','this computer','all',true],['ESP32 chandelier','UDP link of today','192.168.0.x','none',false]].map(([n,type,ip,uni,on])=>({n,type,ip,uni,on})),
 rin:[['MIDI CC 7','Pad controller','Master',''],['MIDI note 36','Pad controller','Go',''],['MIDI note 39','Pad controller','Tap',''],['MIDI note 41','Foot pedal','New look',''],['OSC /vialactee/place','Lighting console','Storage Place on Deck B','4']].map(([rx,from,ac,av])=>({on:true,rx,from,ac,av})),
 rout:[['Drop','MIDI note 60, ch 1','Lighting console'],['Section change','OSC /cue/next','Lighting console'],['Beat 1 of the bar','MIDI note 36, ch 1','Media server'],['Storage Place change','MIDI program = place number','Lighting console'],['Tempo, all the time','MIDI clock','Lighting console']].map(([ev,tx,to])=>({on:true,ev,tx,to})),
 o:{}}};
const empty=(name='New Setup',patch=[],groups=[])=>({name,comps:[],st:{1:{}},lists:[{n:'Cue List',loop:true,shuffle:false,cues:[]}],tls:[],pals:PALS(),groups:[...groups,ROOM_(patch)],patch,moods:example().moods,dev:[],rin:[],rout:[],o:{}});
/* the smaller examples. Their scenes and groups are their own: nothing is shared with another chandelier */
const exSmall=()=>{const n='Small chandelier',d=empty(n,shape(n),[Gr('Middle strip',['s2'],'#ff8c00',true),Gr('Sides',['s1','s3'],'#22b8e6',true)]),bars=['Power Bar','Middle Bar','Chromatic Chaser','Extending Waves'];
 d.st[1]={1:Sc('Quiet','Ethereal',{every:60},{strip:chances(['Rainbow','Shining Stars','Bary Rainbow']),room:{},shares:{mix:100,room:0,comp:0},parts:['Middle strip','Sides',REST]}),2:Sc('Middle leads','Cyberpunk',{every:40},{strip:chances(bars),room:{},shares:{mix:100,room:0,comp:0},parts:['Middle strip','Sides',REST],locks:{'Middle strip':'Power Bar'}}),3:Pl('Three waves','Deep Ocean',[Ly('Whole room','Concentric Radial Ripple')])};
 d.lists[0]={n:'Evening',loop:true,shuffle:false,cues:[Cue('Quiet',1,'20:00'),Cue('Middle leads',2,'10:00')]};return d};
const exFrames=()=>{const n='Three frames (example)',F=[1,2,3].map(i=>'Frame '+i),d=empty(n,shape(n),F.map((g,i)=>Gr(g,['t','b','l','r'].map(k=>k+(i+1)),['#ff8c00','#22b8e6','#b482ff'][i],true)));
 d.comps=[{n:'Big frame alone',parts:F.map((g,i)=>({g,fx:i==1?'Power Bar':'Shining Stars',rev:false,p:{}}))},RuleSet('Frames always differ',[],'Never')];
 d.st[1]={1:Sc('One effect per frame','Solar Ember',{every:60},{strip:chances(['Rainbow','Middle Bar','Shining Stars','Opposite Sides','Extending Waves']),room:{},shares:{mix:100,room:0,comp:0},parts:[...F,REST],comps:['Frames always differ']}),2:Sc('Big frame leads','Neon Acid',{every:40},{strip:chances(['Power Bar','Chromatic Chaser','Middle Bar','Shining Stars']),room:{},comps:['Big frame alone'],shares:{mix:70,room:0,comp:30},parts:['Frame 2','Frame 1','Frame 3',REST]})};
 d.lists[0]={n:'Evening',loop:true,shuffle:false,cues:[Cue('One effect per frame',1,'20:00'),Cue('Big frame leads',2,'10:00')]};return d};
const SEEDS={'Classic chandelier':()=>example(),'Big chandelier':()=>example('Big chandelier'),'Small chandelier':exSmall,'Three frames (example)':exFrames};
/* 170 RGB pixels per universe, each output starts on a new universe */
function address(p){let uni=1;for(const o of[...new Set(p.map(f=>f.out))].sort((a,b)=>a-b)){let k=0,dm=0;for(const f of p.filter(f=>f.out==o)){if(f.type=='WS2812 strip'){f.uni=uni+(k/170|0);f.ch=k%170*3+1;k+=f.px}else{const n=TYPES[f.type];const base=Math.ceil(k/170);if(dm%512+n>512)dm=(Math.floor(dm/512)+1)*512;f.uni=uni+base+(dm/512|0);f.ch=dm%512+1;dm+=n}}uni+=Math.max(1,Math.ceil(k/170)+Math.ceil(dm/512))}return p}

let D,R;
const freshR=()=>({dk:{A:{st:1,pl:3,tab:0},B:{st:1,pl:5,tab:0}},xf:0,fade:null,list:0,cue:0,beg:false,cl:{},clAll:'',play:false,auto:false,bpm:126,phase:0,sb:0,frz:false,bo:false,trial:{},gs:{},rl:0,paused:null,nx:null,frzn:{},hand:false,hit:'',op:false,sec:'list',deep:{},edtab:'lib',view:'Playing now',win:'',sel:{},clip:null,prog:.55,ms:255,dfrz:{},dbo:{},flt:{},ident:'',tab:{},tl:{play:false,pos:40,zoom:4,on:-1},act:[],log:[],q:'',lang:'en',theme:'dark',learn:-1,name:{},big:'Output',eff:'Impact Shockwave',uni:1,cell:0,fad:{},snap:{},asm:false,qf:{lo:0,hi:1,flash:true}});
R=freshR();
const now=()=>new Date().toTimeString().slice(0,8);
const log=(kind,m)=>{R.log.unshift({t:now(),kind,m});R.log.length=Math.min(R.log.length,200)};
let said=0;const say=(m,kind='Info')=>{R.msg=m;said++;log(kind,m)};
const act=(dir,m)=>{R.act.unshift({t:now(),dir,m});R.act.length=Math.min(R.act.length,60)};

/* paths, undo */
const root=()=>({D,R}),get=p=>p.split('.').reduce((o,k)=>o?.[k],root());
const put=(p,v)=>{const a=p.split('.'),k=a.pop();a.reduce((o,x)=>o[x]??={},root())[k]=v};
const val=(k,d)=>D.o[k]===undefined?d:D.o[k];
const bare=o=>JSON.stringify(o,(k,v)=>k=='now'||k=='look'||k=='hist'?undefined:v),json=()=>bare(D);
let last,undo=[],redo=[];
const commit=()=>{syncRoom();const j=json();if(j!=last){undo.push(last);if(undo.length>60)undo.shift();redo=[];last=j;reload_()}};
const swap=(a,b)=>{if(!a.length)return false;b.push(last);last=a.pop();const old=D,ln=D.lists[R.list]?.n,rn=runs().n,q=JSON.stringify(cueNow()),at_=(n,d)=>{const i=D.lists.findIndex(l=>l.n==n);return i<0?clamp(d,0,D.lists.length-1):i};D=JSON.parse(last);/* the file keeps its name */D.name=old.name;last=json();syncRoom();sameLooks(old);
 R.list=at_(ln,R.list);R.rl=at_(rn,R.rl);if(JSON.stringify(cueNow())!=q){const i=runs().cues.findIndex(c=>JSON.stringify(c)==q);if(i>=0)R.cue=i}reload_();return true};
/* Undo changes what it undoes, and nothing else: a scene it did not touch keeps the look it shows */
const sameLooks=old=>{const cx=d=>JSON.stringify([d.patch,d.groups,d.comps,d.pals.map(p=>p.n)]),ok=cx(old)==cx(D);Object.entries(D.st).forEach(([s,o])=>Object.entries(o).forEach(([i,q])=>{const p=old.st[s]?.[i];if(ok&&p&&bare(p)==bare(q)){if(p.look)q.look=p.look;if(p.hist)q.hist=p.hist;q.layers.forEach((l,k)=>l.now=p.layers[k].now)}else rollPlace(q)}))};
/* the setups. LIB keeps what was changed since the page opened, Save Setup keeps it in this browser */
let LIB={},GONE=new Set();
const names=()=>[...new Set([...Object.keys(SEEDS).filter(n=>!GONE.has(n)),...Object.keys(stored()),...Object.keys(LIB),D.name])];
/* a setup saved by an older version of this page */
const norm=d=>{d.comps??=[];/* rules written inside a scene become a combination that the scene picks */Object.values(d.st).forEach(o=>Object.values(o).forEach(p=>{const a=p.a;if(!a?.rules)return;if(a.rules.length||a.must||(a.twice||'Yes')!='Yes'){const c=RuleSet(uniq(d.comps,`Rules of ${p.n||'a scene'}`),a.rules,a.twice||'Yes',a.must||'');d.comps.push(c);a.comps.push(c.n)}delete a.rules;delete a.twice;delete a.must}));d.patch.forEach(f=>f.ang??=f.dir=='v'?90:0);delete d.rooms;delete d.room;d.groups.forEach(g=>{if(isRoom(g.n))g.role='all';else{if(g.role=='standing'||g.role=='top')g.part=true;delete g.role}delete g.fix;delete g.id});Object.values(d.st).forEach(o=>Object.values(o).forEach(p=>delete p.cl));return d};
const lib=n=>n==D.name?D:norm(LIB[n]?JSON.parse(LIB[n]):stored()[n]||(SEEDS[n]||empty)());
const stash=()=>{LIB[D.name]=json();autosave()};
/* what this browser holds of each setup, to know if there is something to save. The last setup opened comes back first */
let SAVED={};
const unsaved=()=>last!=SAVED[D.name],autosave=()=>{if(val('autosave',true)&&unsaved())store(D.name)},remember=()=>{try{localStorage.fakeLast=D.name}catch{}};
const lastOne=()=>{let n;try{n=localStorage.fakeLast}catch{}const s=stored(),k=n&&(s[n]||SEEDS[n])?n:Object.keys(SEEDS)[0];return s[k]||SEEDS[k]()};
const loadD=d=>{const dark=R.bo||!!D&&(!!R.dbo[live()]||val('outmode','Show')=='Off');D=norm(d);allPlaces().forEach(([,,p])=>{if(p.a)p.a.parts??=STD()});syncRoom();last=json();SAVED[D.name]??=last;undo=[];redo=[];
 const pl=Object.keys(D.st[1]||{}).map(Number),a=pl.includes(3)&&pl.includes(5)?3:pl[0]||1,b=pl.includes(5)?5:pl.find(x=>x!=a)||a%256+1,f=freshR();
 Object.assign(R,{dk:{A:{...f.dk.A,pl:a},B:{...f.dk.B,pl:b}},cue:0,beg:false,cl:{},clAll:'',list:0,rl:0,paused:null,nx:null,pre:false,prek:'',trial:{},gs:{},sel:{},snap:{},xf:0,fade:null,prog:0,play:false,auto:false,bo:dark,frz:false,dfrz:{},dbo:{},flt:{},ident:'',gshow:'',cbo:false,cbs:false,ed:null,test:null,tl:f.tl});rollAll()};

/* places and looks */
const place=(st,pl)=>D.st[st]?.[pl],/* a deck may try one effect: no scene is touched */deckPl=d=>R.trial[d]||place(R.dk[d].st,R.dk[d].pl),on=(d,st,pl)=>!R.trial[d]&&R.dk[d].st==st&&R.dk[d].pl==pl,gst=d=>R.gs[d]||R.dk[d].st,other=d=>d=='A'?'B':'A',live=()=>R.xf<.5?'A':'B';
const BLANK=()=>Pl('',D.pals[0].n,[Ly('Whole room','')]);
const own=d=>{const{st,pl}=R.dk[d];D.st[st]??={};return D.st[st][pl]??=BLANK()};
const base=d=>`D.st.${R.dk[d].st}.${R.dk[d].pl}`,lay=d=>{const p=own(d);R.dk[d].tab=clamp(R.dk[d].tab,0,p.layers.length-1);return p.layers[R.dk[d].tab]};
const grp=n=>D.groups.find(g=>g.n==n),isRoom=g=>g=='Whole room';
/* "The algorithm may choose it", on the Effects page. A lock, a saved look or a list of one effect was chosen by hand, so it stays */
const mayPick=n=>val('auto_'+n,true)!==false;
const usable=(p,l)=>l.allow.filter(n=>{const f=fxOf(n);return f&&f.e>=p.emin&&f.e<=p.emax&&!(quiet(p)&&f.flash)&&(l.allow.length<2||mayPick(n))});
const roll=(p,l)=>{const u=usable(p,l),a=u.filter(n=>n!=l.now);l.now=a.length?a[Math.random()*a.length|0]:u[0]||null};
const rollPlace=p=>p?.a?rollScene(p):p&&p.layers.forEach(l=>{if(l.fx=='AUTO')roll(p,l)});
const rollAll=()=>Object.values(D.st).forEach(s=>Object.values(s).forEach(rollPlace));
const isAuto=p=>p?.a?sceneLabel(p).startsWith('automatic'):!!p?.layers.some(l=>l.fx=='AUTO');
const list=()=>D.lists[R.list=clamp(R.list,0,D.lists.length-1)],/* the Cue List that runs may be another one than the list you look at */runs=()=>D.lists[R.rl=clamp(R.rl,0,D.lists.length-1)],cueNow=()=>runs().cues[R.cue],busy_=()=>R.play||R.auto||!!R.paused;
/* nothing runs: the list you look at is the one Run will play */
const syncRun=()=>{if(!busy_()&&R.rl!=R.list){R.rl=R.list;R.cue=0;R.beg=false;R.prog=0;R.nx=null}};
/* why a scene would leave the room dark, or nothing when it lights */
const OFF='Off',whyNot=p=>{if(!p)return'it is empty';if(!D.patch.length)return'';if(!p.a)return p.layers.some(l=>!l.mute&&fxOf(l.fx=='AUTO'?l.now:l.fx)&&grp(l.g)?.segs.length)?'':'it has no effect';if(sceneLabel(p)=='nothing allowed')return'no effect is allowed in it';if(!p.look&&!rollScene(p))return'no look can obey its choices';return p.look.parts.some(x=>fxOf(x.fx)&&x.ids.length)?'':'every zone is off'};
/* a person takes the lights while the Cue List runs: it pauses, and Resume brings it back */
const pausedSays=()=>R.paused.auto?'Autopilot paused':`Cue List paused at cue ${R.cue+1}`;
const hold=()=>{if(!R.play&&!R.auto)return'';R.paused=R.auto?{auto:true}:{};R.play=R.auto=R.pre=false;return` ${pausedSays()}. Press Resume to go back to it.`};
/* the first cue that can light, from i on */
const seek=(i,dir=1)=>{const l=runs(),n=l.cues.length,skip=[];for(let k=0;k<n;k++,i+=dir){if((i>=n||i<0)&&!l.loop)return{i:-1,skip};const j=(i%n+n)%n,c=l.cues[j];if(!whyNot(place(c.st,c.pl)))return{i:j,skip};skip.push(j)}return{i:-1,skip,none:true}};
const nextCue=()=>{const l=runs(),n=l.cues.length;if(!l.shuffle||n<2||(!l.loop&&R.cue+1>=n))return seek(R.cue+1);if(R.nx===null||R.nx==R.cue||R.nx>=n)R.nx=(R.cue+1+Math.random()*(n-1)|0)%n;return seek(R.nx)};
/* the Next deck shows the scene of the coming cue */
const deckKey=d=>[d,R.dk[d].st,R.dk[d].pl,!!R.trial[d]].join();
const preload=()=>{R.pre=false;if(!R.beg||R.auto)return;const s=nextCue(),c=runs().cues[s.i],d=other(live());if(!c||on(live(),c.st,c.pl))return;if(!on(d,c.st,c.pl))setDeck(d,c.st,c.pl);R.prek=deckKey(d)};
const reload_=()=>{if(R.play&&!R.auto&&!R.fade&&R.prek==deckKey(other(live())))preload()};
/* the other deck comes in by hand. It holds the coming cue: that cue has started. Anything else pauses the list */
const takeOver=d=>{if(R.play&&!R.auto){const s=nextCue(),c=runs().cues[s.i];if(c&&on(d,c.st,c.pl)){R.cue=s.i;R.prog=0;R.nx=null;R.pre=true;return` Cue ${s.i+1}.`}}return hold()};
/* the Cue List runs, but its cue has no duration: only Go moves on */
const waits=()=>R.play&&!R.auto&&!!cueNow()&&!secs(cueNow().dur);
/* frozen or black: no look and no cue changes behind it, so the same picture comes back */
const held=()=>R.frz||R.bo||!!R.dfrz[live()]||!!R.dbo[live()];
/* "10" is ten minutes, "0:30" thirty seconds, "30 s" too. Returns null when it cannot be read */
const readDur=v=>{v=String(v).trim().toLowerCase();if(!v)return'';let m;if(m=v.match(/^(\d+(?:[.,]\d+)?) *(m|min|minutes?)?$/))return mmss(Math.round(+m[1].replace(',','.')*60));if(m=v.match(/^(\d+) *(s|sec|seconds?)$/))return mmss(+m[1]);return/^\d+(:[0-5]?\d){1,2}$/.test(v)?mmss(secs(v)):null};
const secs=s=>{if(!s)return 0;const a=String(s).split(':').map(Number);return a.some(isNaN)?0:a.reduce((x,y)=>x*60+y,0)};
const mmss=s=>`${String(s/60|0).padStart(2,'0')}:${String(Math.floor(s%60)).padStart(2,'0')}`;
/* Operator: changes made to a place are dropped when you leave it */
const leave=d=>{if(R.op&&R.snap[d]){const{key,j}=R.snap[d],[st,pl]=key;if(j){D.st[st][pl]=JSON.parse(j);rollPlace(D.st[st][pl])}else delete D.st[st]?.[pl]}R.snap[d]=null};
const keep=d=>{const{st,pl}=R.dk[d],p=place(st,pl);R.snap[d]=R.op?{key:[st,pl],j:p?JSON.stringify(p):''}:null};
const setDeck=(d,st,pl)=>{leave(d);delete R.trial[d];delete R.gs[d];R.dk[d]={st:+st,pl:+pl,tab:0};keep(d);act('out',`Deck ${d}: Storage ${st}, Place ${pl}`)};
/* no flash, for this scene or for the whole setup: flashing effects and sharp transitions stay out */
const quiet=p=>!!p?.noflash||val('noflash',false),fadesOf=p=>{const f=p?.fades?.length?p.fades:FADES;return quiet(p)?f.filter(x=>!SHARP.test(x)):f};
const fadeTo=(to,t=val('ftime',2),k=val('ftype',SMOOTH))=>{const p=deckPl(to?'B':'A');let pool=fadesOf(p);if(k==SOFT)pool=pool.filter(x=>!SHARP.test(x));if(k==CHOOSE||k==SOFT)k=pool[Math.random()*pool.length|0]||SMOOTH;if(quiet(p)&&SHARP.test(k))k=SMOOTH;if(k=='flash cut')t=0;/* Cut is at once */R.fade={from:R.xf,to,t0:performance.now(),t:Math.max(.01,+t)*1000,k}};
const call=(st,pl,t,k)=>{const l=live(),to=l=='A'?0:1;if(on(l,st,pl)){if(R.fade&&R.fade.to!=to)fadeTo(to,t,k);else if(!R.fade&&R.pre)preload();return}const d=other(l);if(!on(d,st,pl))setDeck(d,st,pl);/* a look prepared there goes on stage as it is */fadeTo(1-to,t,k)};
const cue=(i,exact)=>{const l=runs(),n=l.cues.length;if(!n)return say('This Cue List is empty. Add a cue first.','Warning');if(i<0&&!l.loop)return say('This is the first cue.','Warning');
 const s=!exact&&R.beg&&i==R.cue+1?nextCue():seek(i,i<R.cue&&!exact?-1:1),why=s.skip.map(j=>{const c=l.cues[j],p=place(c.st,c.pl);return`Cue ${j+1} skipped: ${p?`"${p.n}" would be dark, ${whyNot(p)}`:'its scene was deleted'}. `}).join('');
 if(s.i<0){R.play=false;R.paused=null;return say(s.none?'No cue of this list can light anything. '+why:why+'End of the Cue List.',why?'Warning':'Info')}
 R.cue=s.i;R.nx=null;R.prog=0;R.auto=false;R.beg=R.pre=true;const q=l.cues[s.i];call(q.st,q.pl,q.t,q.ft);say(`${why}Cue ${R.cue+1}: ${q.n}${R.frz?'. It shows when Freeze is released.':''}`,why?'Warning':'Info')};
/* these MADRIX windows are pages of a section here */
const PAGE={'User Manual':['sec','guide'],'Patch Editor':['chan','fixtures'],'Scene Editor':['sec','build'],Effects:['edtab','effects'],'Audio Performance':['sec','music'],'Music Signals':['sec','music']};
const HIT={Strobe:1,Flash:1,Blinder:1,Color:1};
const doAct=(ac,av)=>{const i=ac.indexOf('Storage Place on Deck ');if(i==0)return A.pl(ac.at(-1),clamp(+av||1,1,256),R.dk[ac.at(-1)].st);else if(ac=='Master'){R.ms=clamp(+av||0,0,255)}else if(ac=='Cue List > Play'){const k=D.lists.findIndex(l=>l.n==av);if(k<0)return say(`No Cue List named "${av}".`,'Warning');A.runlist(k)}else if(ac=='Strobe'){R.hit='Strobe';setTimeout(()=>R.hit='',600)}else({Go:()=>A.go(),Back:()=>A.back(),'Play/Pause':()=>A.pp(),'New look':()=>deckPl(live())?.onped===false?0:A.look(live()),Autopilot:()=>A.auto(),Blackout:()=>A.flag('bo'),Freeze:()=>A.flag('frz'),Tap:()=>A.tap()})[ac]();say(`Done: ${ac}${av?' '+av:''}`)};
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
const NEW=p=>{const a=get(p);if(p=='D.lists')return{n:uniq(a,'Cue List'),loop:true,shuffle:false,cues:[]};if(p=='D.tls')return{n:uniq(a,'Timeline'),tempo:120,audio:[],cues:[],marks:[]};if(p=='D.pals')return{n:uniq(a,'New colors'),c:['#ff0000','#00ff00','#0000ff','#ffffff']};if(p=='D.groups')return Gr(uniq(a,'Group'),[],'#ffffff');if(p=='D.comps')return{n:uniq(a,'Saved look'),parts:STD().map((g,i)=>({g,fx:STRIP[i%STRIP.length],rev:false,p:{}}))};if(/rules$/.test(p))return{on:true,a:'x:'+STRIP[0],ata:'anywhere',v:'Never',b:'x:'+STRIP[1],atb:'anywhere',when:'same'};if(p=='D.dev')return{n:'New device',type:'Art-Net node',ip:'2.0.0.12',uni:'11',on:true};if(p=='D.rin')return{on:true,rx:'press Learn',from:'any',ac:'Go',av:''};if(p=='D.rout')return{on:true,ev:'Drop',tx:'MIDI note 61, ch 1',to:'Lighting console'};if(/cues$/.test(p)&&p.startsWith('D.lists')){const d=live(),q=deckPl(d);return Cue(q?.n||'Place '+R.dk[d].pl,R.dk[d].pl,'',SMOOTH,2,R.dk[d].st)}if(/audio$/.test(p))return{n:`Song ${a.length+1}.wav`,t:Math.round(R.tl.pos),len:180};if(/marks$/.test(p))return{t:Math.round(R.tl.pos),n:'Marker '+(a.length+1)};return{st:1,pl:1,t:Math.round(R.tl.pos),len:20,ft:CHOOSE,ftm:2}};
const LAST={'D.lists':'Cue List','D.pals':'Global Color List'};
const refs=(what,from,to)=>{renameIn(what,from,to);Object.values(D.st).forEach(s=>Object.values(s).forEach(p=>{if(what=='pals'&&p.pal==from)p.pal=to;if(what=='groups')p.layers.forEach(l=>{if(l.g==from)l.g=to})}))};

const free=st=>range(256,i=>i+1).filter(i=>!place(st,i)&&!['A','B'].some(d=>R.dk[d].st==st&&R.dk[d].pl==i));/* never the empty place that is on a deck */

const HEARD=126;/* the tempo the simulated analyser finds */
/* an address on a real lamp is set by hand: say which ones move */
const addrs=()=>Object.fromEntries(D.patch.map(f=>[f.id,f.uni+'.'+f.ch])),movedSay=(o,add=[])=>{const m=D.patch.filter(f=>!add.includes(f)&&o[f.id]&&o[f.id]!=f.uni+'.'+f.ch).map(f=>f.id);return m.length?` The address moved for: ${m.join(', ')}.`:''};
const readdress=(add=[])=>{if(!val('autoaddr',true))return'';const o=addrs();address(D.patch);return movedSay(o,add)};
/* everything that names a color list or a zone */
/* a zone or a fixture that is gone is named nowhere any more */
const forget=n=>{D.comps.forEach(c=>c.rules?c.rules=c.rules.filter(r=>r.ata!=n&&r.atb!=n):c.parts=c.parts.filter(x=>x.g!=n));allPlaces().forEach(([,,q])=>{if(q.a)return dropPart(q.a,n);if(q.layers.some(l=>l.g==n)){q.layers=q.layers.filter(l=>l.g!=n);if(!q.layers.length)q.layers=[Ly('Whole room','')]}})};
const usersOf=(p,n)=>p=='D.pals'?[...allPlaces().map(x=>x[2]).filter(q=>q.a?q.a.palmode=='these'&&q.a.pals.includes(n):q.pal==n).map(q=>q.n||'no name'),...D.moods.filter(m=>m.a==n||m.b==n).map(m=>`music "${m.n}"`)]:p=='D.groups'?[...allPlaces().map(x=>x[2]).filter(q=>q.a?q.a.parts.includes(n):q.layers.some(l=>l.g==n)).map(q=>q.n||'no name'),...D.comps.filter(c=>c.rules?c.rules.some(r=>r.ata==n||r.atb==n):c.parts.some(x=>x.g==n)).map(c=>`combination "${c.n}"`)]:[];
const A={
 say:m=>say(m),win:(w,...a)=>{if(PAGE[w])return A[PAGE[w][0]](PAGE[w][1]);R.win=w;R.warg=a;R.name={}},close:()=>{R.win='';R.learn=-1},view:v=>{if(v=='Colors')return A.edtab('colors');if(v=='Groups')return A.chan('zones');R.view=v;R.win='';R.sec='list';R.op=false},sec:s=>{if(R.op&&s=='build')return say('Scenes are made in Programmer. Press Operator to switch.','Warning');R.sec=s;R.win='';if(s=='build')R.edtab='lib'},
 chan:t=>{R.tab.chan=t;R.sec='chan';R.win=''},
 /* each page has its own switch: everyday settings, or all of them */
 deep:()=>{const on=R.deep[R.sec]=!R.deep[R.sec];say(on?'All settings of this page are shown.':'Only the everyday settings are shown. Nothing was changed.')},
pop:()=>{},
 undo:()=>say(swap(undo,redo)?'Undone.':'Nothing to undo.'),redo:()=>say(swap(redo,undo)?'Done again.':'Nothing to redo.'),
 sel:(p,i)=>{R.sel[p]=+i;if(p=='D.lists')R.list=+i},
 add:p=>{const a=get(p),i=at(p)+1,cu=cueNow();a.splice(i,0,NEW(p));R.sel[p]=i;if(a.includes(cu))R.cue=a.indexOf(cu);if(p=='D.lists'){if(i<=R.rl)R.rl++;A.sel(p,i)}say('Added.')},
 dup:p=>{const a=get(p),i=at(p),cu=cueNow(),c=JSON.parse(JSON.stringify(a[i]));if(LAST[p]||p=='D.groups'||p=='D.comps')c.n=uniq(a,c.n);if(p=='D.groups'){delete c.role;c.part=false}a.splice(i+1,0,c);R.sel[p]=i+1;if(a.includes(cu))R.cue=a.indexOf(cu);if(p=='D.lists'){if(i<R.rl)R.rl++;A.sel(p,i+1)}say('Duplicated.')},
 rem:(p,sure)=>{const a=get(p),i=at(p),cu=cueNow(),own_=a.includes(cu),n=a[i].n;if(p=='D.groups'&&a[i].role)return say('"Whole room" always stays.','Warning');if(LAST[p]&&a.length<2)return say(`A setup keeps at least one ${LAST[p]}.`,'Warning');if(p=='D.lists'&&i==R.rl&&busy_())return say('This Cue List is running. Run another one first.','Warning');
  const u=usersOf(p,n);if(u.length&&!sure){R.win='Remove';R.warg=[p];R.repl=a.find(x=>x!=a[i]).n;return}
  if(p=='D.groups')forget(n)
  const to=p=='D.pals'?(a.some(x=>x.n==R.repl&&x.n!=n)?R.repl:a.find(x=>x!=a[i]).n):'';a.splice(i,1);if(own_)R.cue=Math.max(0,a.includes(cu)?a.indexOf(cu):Math.min(R.cue,a.length-1));if(p=='D.lists'){if(i<R.rl)R.rl--;R.list=R.sel[p]=R.rl}if(p=='D.pals')refs('pals',n,to);
  if(p=='D.groups')allPlaces().forEach(([,,q])=>{if(u.includes(q.n))rollPlace(q)});if(sure)R.win='';say(`Removed${n?` "${n}"`:''}.${u.length?` Changed: ${u.join(', ')}.${to?` They use "${to}" now.`:''}`:''} Undo brings it back.`)},
 mv:(p,k)=>{const a=get(p),i=at(p),j=i+ +k,cu=cueNow(),li=list(),rl=runs();[a[i],a[j]]=[a[j],a[i]];R.sel[p]=j;if(a.includes(cu))R.cue=a.indexOf(cu);if(p=='D.lists'){R.list=a.indexOf(li);R.rl=a.indexOf(rl)}say('Moved.')},
 clear:p=>{const a=get(p);const cu=cueNow(),own_=a.includes(cu);a.length=0;if(own_){R.cue=0;R.beg=R.play=false;R.paused=null}say('Cleared. Undo brings it back.')},
 /* decks */
 pl:(d,n,st=gst(d))=>{const o=other(d),p=place(st,n),t=p?.n||'Storage Place '+n;if(live()!=d){if(on(o,st,n))return say(`${t} is already on Deck ${o}.`,'Warning');setDeck(d,st,n);return say(`Deck ${d}: Storage Place ${n}${p?.n?', '+p.n:''}`)}
  /* the deck on stage: the lights change at once, so only a scene that lights may come */
  if(on(d,st,n)){delete R.gs[d];return say(`${t} is on stage already.`)}const why=whyNot(p);if(why)return say(`${t} cannot go on stage: ${why}. The lights stay as they are.`,'Warning');
  const h=hold();if(on(o,st,n))fadeTo(o=='A'?0:1,0,'flash cut');else setDeck(d,st,n);say(`On stage: ${t}.${h}`)},
 home:d=>{delete R.gs[d];R.scroll=()=>$(`[data-a="pl|${d}|${R.dk[d].pl}"]`)?.scrollIntoView({block:'nearest'});say(`Deck ${d}: back to Storage Place ${R.dk[d].pl}`)},
 look:d=>{const p=deckPl(d);if(!isAuto(p))return say('This place is fixed, so it has only one look.','Warning');rollPlace(p);if(d==live())R.nl=0;if(p.a)return say('New look: '+(p.look?p.look.name||[...new Set(p.look.parts.map(x=>x.fx))].join(', '):'none obeys the scene'));say('New look: '+p.layers.map(l=>(l.fx=='AUTO'?l.now:l.fx)||'nothing').join(', '))},
 keepLook:d=>{const p=deckPl(d);if(!p)return say('This place is empty.','Warning');const s=D.st[R.dk[d].st]??={},n=free(R.dk[d].st)[0];if(!n)return say('This Storage is full.','Warning');const c=JSON.parse(JSON.stringify(p));c.n=uniq(allPlaces().map(x=>x[2]),(p.n||'Look')+' look');/* what is seen, tonight's colors included */const pal=palSeen(clOf(d)||palOf(p));if(c.a)fixLook(c,pal);else c.pal=pal;c.layers.forEach((l,i)=>{if(l.fx=='AUTO')l.fx=p.layers[i].now||''});s[n]=c;say(`Look kept as Storage Place ${n}, "${c.n}", with the colors ${pal}.${R.flt[d]?' The Color Filter is not part of it.':''}`)},
 notThis:d=>{if(deckPl(d)?.a)return A.lknot(d,0);const p=own(d),l=lay(d);if(l.fx!='AUTO'||!l.now)return say('Only an AUTO layer can refuse an effect.','Warning');if(l.allow.length<2)return say('One effect must stay allowed.','Warning');const n=l.now;l.allow=l.allow.filter(x=>x!=n);roll(p,l);say(`${n} will not come back on this layer. Now ${l.now||'nothing'}.`)},
 cueAdd:d=>{if(R.trial[d])return say('Press Keep look first: a cue needs a Storage Place.','Warning');const p=deckPl(d),i=R.dk[d];list().cues.push(Cue(p?.n||'Place '+i.pl,i.pl,'',val('ftype',SMOOTH),+val('ftime',2),i.st));say(`Added at the end of ${list().n}.`)},
 dflag:(k,d)=>{R[k][d]=!R[k][d];if(k=='dfrz')R.frzn[d]=deckPl(d)?.n;say(`Deck ${d}: ${k=='dfrz'?'Freeze':'Blackout'} ${R[k][d]?'on':'off'}`)},
 flt:d=>pop(['None','Red','Green','Blue','Amber','Black and white','Invert'].map(f=>[f,`setflt|${d}|${f}`,R.flt[d]==f||(!R.flt[d]&&f=='None')])),setflt:(d,f)=>{R.flt[d]=f=='None'?'':f;say(`Deck ${d}: color filter ${f}`)},
 /* the menu of a deck, or of the Storage Place that was right-clicked. It acts on that place, and opening it changes nothing */
 more:(d,st=R.dk[d].st,pl=R.dk[d].pl)=>{const p=place(st,pl),own_=on(d,st,pl),k=`|${st}|${pl}`;R.popt=`${pl} ${p?.n||'empty'}`;pop([...(own_?[]:[[`Put on Deck ${d}${d==live()?', on stage now':''}`,`pl|${d}|${pl}|${st}`]]),!p?['Create a scene here...',`np|${d}|${pl}|${st}`]:own_&&!p.a?['Storage Place settings...',`win|Storage Place|${d}`]:['Edit this scene...','edit'+k],['Copy',`pc|${d}|copy`+k],['Paste',`pc|${d}|paste`+k],...(own_?[['Swap with the other deck',`pc|${d}|swap`+k]]:[]),['Clear',`pc|${d}|clear`+k],['Import Storage Place...','win|Import'],['Export Storage Place...','win|Export']])},
 pc:(d,k,st=R.dk[d].st,pl=R.dk[d].pl)=>{const s=D.st[st]??={},l=live();if(k=='copy'){if(!s[pl])return say('This place is empty.','Warning');R.clip=JSON.stringify(s[pl]);say(`Copied Storage Place ${pl}, "${s[pl].n}".`)}if(k=='paste'){if(!R.clip)return say('Nothing was copied yet.','Warning');s[pl]=JSON.parse(R.clip);rollPlace(s[pl]);say(`Pasted on Storage Place ${pl}.`)}if(k=='clear')return s[pl]?A.sdel(st,pl):say('This place is empty.','Warning');if(k=='swap'){const o=R.dk[other(d)],t=D.st[o.st]??={},x=s[pl],y=t[o.pl],why=whyNot(d==l?y:x);if(why)return say(`Not swapped: the stage would go dark, ${why}.`,'Warning');y?s[pl]=y:delete s[pl];x?t[o.pl]=x:delete t[o.pl];say(`Swapped places ${pl} and ${o.pl}.`)}},
 /* layers */
 tab:(d,i)=>{R.dk[d].tab=+i},
 ladd:d=>{const p=own(d);if(p.layers.length>7)return say('A place holds up to 8 layers here.','Warning');const used=p.layers.map(l=>l.g),g=D.groups.find(g=>!isRoom(g.n)&&!used.includes(g.n))?.n||'Whole room';p.layers.push(Ly(g,''));R.dk[d].tab=p.layers.length-1;say('Layer added.')},
 lrem:d=>{const p=own(d);if(p.layers.length<2)return say('A place keeps at least one layer.','Warning');p.layers.splice(R.dk[d].tab,1);say('Layer removed.')},
 lmv:(d,k)=>{const l=own(d).layers,i=R.dk[d].tab,j=i+ +k;if(j<0||j>=l.length)return;[l[i],l[j]]=[l[j],l[i]];R.dk[d].tab=j;say('Layer moved. The last tab is drawn on top.')},
 ldef:d=>{const l=lay(d);Object.assign(l,{sub:255,mix:'Normal',mute:false,solo:false,p:{}});say('Layer back to its default values.')},
 ltick:(d,k)=>{const l=lay(d),pool=FX.filter(x=>isRoom(l.g)?x.room:!x.room);const p=own(d);if(k=='noflash')l.allow=l.allow.filter(n=>!fxOf(n).flash);else l.allow=pool.filter(x=>k=='all'||(k=='none'?false:k=='calm'?x.e<=.55&&!x.flash:x.e>=.7)).map(x=>x.n);if(k!='none')p.noflash=k=='calm'||k=='noflash';if(!l.allow.includes(l.now))roll(own(d),l);say(`${l.allow.length} effects allowed.`)},
 /* crossfader, cue list, master */
 fade:k=>{const to=k=='auto'?(live()=='A'?1:0):+k,d=to?'B':'A',why=whyNot(deckPl(d));if(why)return say(`Deck ${d} cannot go on stage: ${why}.`,'Warning');const h=d==live()?'':takeOver(d);fadeTo(to);say(`Fade to Deck ${d}: ${R.fade.k=='flash cut'?'Cut':R.fade.k}.${h}`)},
 go:()=>{syncRun();cue(R.beg?R.cue+1:R.cue)},back:()=>{syncRun();cue(R.cue-1)},goto:i=>{R.rl=R.list;R.paused=null;R.play=true;cue(+i,true)},
 runlist:i=>{R.list=R.rl=+i;R.paused=null;R.beg=false;R.play=true;cue(0,true)},
 pp:()=>{syncRun();if(R.paused?.auto){R.paused=null;return A.auto()}if(R.auto){R.auto=false;R.play=true}else R.play=!R.play;if(!R.play){R.paused={};return say(`${pausedSays()}.`)}R.paused=null;const q=cueNow();if(!q){R.play=false;return say('This Cue List is empty. Add a cue first.','Warning')}
  if(!R.beg||whyNot(place(q.st,q.pl)))cue(R.cue,true);else{R.pre=true;call(q.st,q.pl,q.t,q.ft)}if(R.play&&cueNow()==q)say(waits()?`Cue ${R.cue+1}: ${q.n}. It stays until you press Go.`:`Running from cue ${R.cue+1}: ${q.n}.`)},
 auto:()=>{R.auto=!R.auto;R.paused=null;if(R.auto){const u=Object.entries(D.st[1]||{}).filter(([,p])=>isAuto(p)&&!whyNot(p)),e=u.find(([,p])=>p.n=='Free')||u[0];if(!e){R.auto=false;return say('Autopilot needs an automatic scene.','Warning')}call(1,+e[0],2,val('ftype',SMOOTH))}say(R.auto?'Autopilot on. The algorithm runs the Free place.':'Autopilot off.')},
 /* one effect on a deck, without any scene */
 efftry:()=>{const d=other(live()),f=fxOf(R.eff);R.trial[d]=Pl(f.n,'Follow the music',[Ly('Whole room',f.n)]);say(`${f.n} is ready on Deck ${d}, in the Scene List. No scene was changed. Press Auto Fade there to see it on stage.`)},
 untry:d=>{const why=d==live()&&whyNot(place(R.dk[d].st,R.dk[d].pl));if(why)return say(`It stays: the scene under it cannot go on stage, ${why}.`,'Warning');delete R.trial[d];say(`Deck ${d}: back to ${deckPl(d)?.n||'its Storage Place'}.`)},
 outshow:()=>{D.o.outmode='Show';say('Output: Show.')},msfull:()=>{R.ms=255;say('Master at full.')},subfull:d=>{deckPl(d).sub=255;say('Brightness of this scene at full.')},
 flag:k=>{R[k]=!R[k];if(k=='frz')R.frzn.all=deckPl(live())?.n;say(`${{bo:'Blackout',frz:'Freeze'}[k]} ${R[k]?'on':'off'}`)},
 mode:()=>{['A','B'].forEach(leave);R.op=!R.op;['A','B'].forEach(keep);say(R.op?'Operator: changes to a place are dropped when you leave it.':'Programmer: changes are kept.')},
 bpm:k=>{R.hand=true;R.bpm=clamp(R.bpm*k,30,300);say(`Tempo ${R.bpm.toFixed(1)}`)},autobpm:()=>{R.hand=false;R.taps=[];R.bpm=HEARD;say(`Automatic tempo: ${R.bpm.toFixed(1)}, as the analyser hears it.`)},resync:()=>{R.phase=0;say('This is beat 1.')},
 tap:()=>{const n=performance.now();R.taps=(R.taps||[]).filter(t=>n-t<3000).concat(n);if(R.taps.length>2){R.hand=true;R.bpm=clamp(60000*(R.taps.length-1)/(n-R.taps[0]),30,300);say(`Tempo ${R.bpm.toFixed(1)}`)}else say(`Tap ${3-R.taps.length} more.`)},
 allgroups:()=>{D.groups.forEach(g=>Object.assign(g,{int:255,out:true,solo:false}));say('All groups at full.')},
 gseg:(i,id)=>{const g=D.groups[i];if(g.role)return say('"Whole room" always holds every fixture.','Warning');g.segs=g.segs.includes(id)?g.segs.filter(x=>x!=id):[...g.segs,id];say(`${g.n}: ${g.segs.length} fixtures`)},
 gsug:k=>{const s=suggested().filter(x=>k=='all'||x.k==k);s.forEach(x=>{const used=D.groups.filter(g=>g.part).flatMap(g=>g.segs);D.groups.splice(-1,0,Gr(uniq(D.groups,x.n),x.segs,x.col,!x.segs.some(id=>used.includes(id))))});say(s.length==1?`Group "${s[0].n}" made: ${s[0].segs.length} fixtures. Rename it as you like.`:`${s.length} groups made. Rename them as you like.`)},
 mood:n=>{const m=D.moods[n],d=live();setPal(d,m.a);say(`${m.n}: ${m.a} on Deck ${d}`)},
 clreset:()=>{R.cl={};R.clAll='';say('Every scene has its own colors again.')},
 /* files */
 menuSave:()=>say(store(D.name)?`Setup "${D.name}" saved in this browser.`:NOSAVE,R.nosave?'Warning':'Info'),
 newSetup:()=>{const n=($('[data-n=setup]')?.value||'').trim()||'New chandelier',all=names().map(n=>({n}));if($('[data-n=setup]')&&all.some(x=>x.n==n))return say('This name is already used.','Warning');stash();loadD(empty(uniq(all,n)));SAVED[D.name]='';remember();A.chan('fixtures');R.name={};say(`"${D.name}" is open. Add its fixtures, then its zones.`)},
 openSetup:n=>{if(!names().includes(n))return say(`"${n}" is not in this browser.`,'Warning');if(n!=D.name){stash();const j=!LIB[n];loadD(lib(n));D.name=n;last=json();if(j)SAVED[n]=last;remember()}R.win=innerWidth<760?'Touch':'';say(`${n} is open. Only its scenes are shown, and the Cue List waits for Run.${R.bo?' Blackout is still on.':''}`)},
 delSetup:n=>{if(n==D.name)return say('This chandelier is open. Open another one first.','Warning');const s=stored();delete s[n];delete LIB[n];delete SAVED[n];try{localStorage.fakeSetups=JSON.stringify(s)}catch{}say(SEEDS[n]?`"${n}" is the example again.`:`"${n}" deleted from this browser.`)},
 saveAs:()=>{const n=($('[data-n=setup]')?.value||'').trim();if(!n||names().includes(n))return say('Give a name that is not used yet.','Warning');stash();D.name=n;last=json();const ok=store(n);remember();R.win='';say(ok?`Setup saved as "${n}".`:NOSAVE,ok?'Info':'Warning')},
 theme:t=>{R.theme=t;say(`Theme: ${t}`)},lang:l=>{R.lang=l;say(l=='fr'?'Langue : français, pour les noms principaux.':'Language: English')},full:()=>{(document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen?.())?.catch?.(()=>{});say('Full Screen. Press Esc to leave it.')},
 big:k=>{R.big=k;R.win='Preview'},
 /* patch */
 fx1:()=>{const g=n=>$(`[data-n=${n}]`)?.value,type=g('ftype'),k=clamp(+g('fcount')||1,1,60);const ns=type=='WS2812 strip'?'strip':'par';for(let i=0;i<k;i++){let n=1;while(D.patch.some(f=>f.id==ns+n))n++;D.patch.push({id:ns+n,type,px:type=='WS2812 strip'?clamp(+g('fpx')||60,1,600):1,ang:+g('fdir')||0,x:20+(i*45)%400,y:225-(i*45/400|0)*20,out:clamp(+g('fout')||3,1,8),uni:0,ch:0,rev:false})}const mv=readdress(D.patch.slice(-k));R.sel['D.patch']=D.patch.length-1;A.chan('fixtures');say(`${k} fixture${k>1?'s':''} added.${mv}`,mv?'Warning':'Info')},
 frem:()=>{const f=D.patch[at('D.patch')];D.patch.splice(at('D.patch'),1);D.groups.forEach(g=>g.segs=g.segs.filter(s=>s!=f.id));const u=usersOf('D.groups',f.id);forget(f.id);allPlaces().forEach(([,,q])=>{if(u.includes(q.n))rollPlace(q)});say(`${f.id} removed.${u.length?` Changed: ${u.join(', ')}.`:''} The addresses of the others did not move.`)},
 faddr:()=>{const o=addrs();address(D.patch);say('Addresses written again: 170 pixels per universe, each output on a new universe.'+movedSay(o))},
 room:()=>{D.patch=shape(D.name);D.groups.forEach(g=>g.segs=g.segs.filter(id=>D.patch.some(f=>f.id==id)));syncRoom();R.sel['D.patch']=0;say(`${D.name}: ${D.patch.length} fixtures.`)},
 gshow:n=>{R.gshow=R.gshow==n?'':n},
 ident:id=>{R.ident=R.ident==id?'':id;R.identLeft=5;say(!R.ident?'Identify off.':darkWhy()?`${id} stays dark: ${darkWhy().t}.`:`${id} blinks for 5 seconds.`,R.ident&&darkWhy()?'Warning':'Info')},
 /* devices, remote */
 search:()=>{const n=D.dev.some(d=>d.ip=='2.0.0.21');if(!n)D.dev.push({n:'Found node',type:'Art-Net node, 8 outputs',ip:'2.0.0.21',uni:'not set',on:false});say(n?'No new device answered.':'One new device answered: 2.0.0.21')},
 devtest:i=>say(`${D.dev[i].n}: ${D.dev[i].on?'answered in 0.4 ms':'does not answer'}`,D.dev[i].on?'Info':'Warning'),
 rtest:(p,i)=>{const r=get(p)[i];if(p=='D.rout'){act('out',`${r.ev}: ${r.tx} to ${r.to}`);say(`Sent once: ${r.tx} to ${r.to}`)}else{act('in',`${r.rx} from ${r.from}: ${r.ac}`);doAct(r.ac,r.av)}},
 learn:i=>{R.learn=R.learn==+i?-1:+i;say(R.learn<0?'Learn cancelled.':'Waiting for a message. Press "Send a fake pad press".')},
 pad:()=>{const m='MIDI note '+(40+Math.random()*40|0);act('in',`${m} from Pad controller`);if(R.learn>=0&&D.rin[R.learn]){Object.assign(D.rin[R.learn],{rx:m,from:'Pad controller'});R.learn=-1;say(`Learned: ${m}`)}else{const r=D.rin.find(r=>r.on&&r.rx==m);r?doAct(r.ac,r.av):say(`${m} received. No rule uses it.`)}},
 clearact:()=>{R.act=[];say('Activity cleared.')},
 sound:()=>{if(SND.on||SND.busy){SND.want=false;songStop();SND.busy=false;return say('Sound off. The picture goes on in silence.')}SND.busy=true;say('Preparing the song...');songPlay().then(ok=>{SND.busy=false;say(ok?'Sound on. The page and the lights follow this song.':'This browser refuses to play sound here.',ok?'Info':'Warning');render()})},
 part:n=>{const p=PARTS.find(x=>x.n==n);R.sb=p.at;if(!R.hand)R.phase+=((p.at-R.phase)%4+4)%4;if(SND.on)songPlay();say(`The song goes to: ${n}.`)},
 evt:e=>{fire(e);if(e=='Drop'){R.hit='Flash';setTimeout(()=>R.hit='',250)}const q=deckPl(live());if(!held()&&((e=='Drop'&&q?.ondrop)||(e=='Section change'&&q?.onsec)))rollPlace(q);if(e=='Beat 1 of the bar')R.phase=0;say(`Trigger sent: ${e}`)},
 restart:w=>say(`${w} restarted. The lights kept their last picture for 2 seconds.`),
 /* tools */
 wtab:(w,t)=>{R.tab[w]=t},eff:n=>{R.eff=n},
 effdef:()=>{Object.keys(D.o).filter(k=>k.startsWith('eff_'+R.eff+'_')).forEach(k=>delete D.o[k]);say(`${R.eff}: factory values.`)},
 uni:k=>{R.uni=clamp(R.uni+ +k,1,64);R.cell=0},cell:()=>{},fad0:k=>{for(let i=1;i<17;i++)R.fad[i]=+k;say(`16 faders at ${k}.`)},
 logc:()=>{R.log=[];R.msg='Logfile cleared.'},pal:n=>{setPal(live(),n);say(`${n} on Deck ${live()}`)},
 /* timelines */
 tlp:()=>{R.tl.play=!R.tl.play;R.tl.on=-1;say(R.tl.play?'Timeline playing.':'Timeline paused.')},tls:()=>{Object.assign(R.tl,{play:false,pos:0,on:-1});say('Timeline stopped.')},
 zoom:k=>{R.tl.zoom=clamp(R.tl.zoom*k,1,16);say(`Zoom ${R.tl.zoom} pixels per second`)},
 tlsel:(k,i)=>{R.tab.tl=k;R.sel[`D.tls.${at('D.tls')}.${k}`]=+i},
 analyse:()=>{const t=D.tls[at('D.tls')];const e=Math.max(60,...t.audio.map(a=>a.t+a.len));t.tempo=126;t.marks=['Intro','Verse','Build-up','Drop','Break','Drop 2','Outro'].map((n,i)=>({n,t:Math.round(e*i/7)}));say('Analysed: 126.0 BPM, 7 sections. Example values.')},
 marks2cues:()=>{const t=D.tls[at('D.tls')],pl=Object.keys(D.st[1]||{}).map(Number);if(!t.marks.length||!pl.length)return say('This needs markers and at least one Storage Place.','Warning');const m=[...t.marks].sort((a,b)=>a.t-b.t);t.cues=m.map((x,i)=>({st:1,pl:pl[i%pl.length],t:x.t,len:(m[i+1]?.t??x.t+30)-x.t,ft:CHOOSE,ftm:2}));say(`${t.cues.length} cue segments made from markers.`)},
 touchfade:(st,n)=>{const p=place(st,n),why=whyNot(p);if(why)return say(`${p?.n||'Place '+n} cannot go on stage: ${why}.`,'Warning');const h=on(live(),st,n)?'':hold();call(+st,+n,val('ftime',2),val('ftype',SMOOTH));say(`${p.n||'Place '+n} is coming in.${h}`)},
 copyrev:()=>{const m=revText();navigator.clipboard?.writeText(m).then(()=>{},()=>{});R.rev=true;say('Your answers are copied. They are also shown under the list.')}
};
const stored=()=>{try{return JSON.parse(localStorage.fakeSetups||'{}')}catch{return{}}},store=n=>{try{const s=stored(),j=json();s[n]=JSON.parse(j);localStorage.fakeSetups=JSON.stringify(s);SAVED[n]=j;R.savedAt=now().slice(0,5);R.nosave=false;return true}catch{R.nosave=true;return false}};
const NOSAVE='This browser refuses to keep files for this page.';
const pop=items=>{R.pop=items};
