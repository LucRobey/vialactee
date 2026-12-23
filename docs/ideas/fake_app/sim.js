'use strict';
/* Simulated light. Three pictures: Deck A, Deck B, Output. */
const rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),mix=(a,b,k)=>a.map((x,i)=>x+(b[i]-x)*k),sc=(a,k)=>a.map(x=>x*k),hash=n=>{const s=Math.sin(n*91.7)*4375.5;return s-Math.floor(s)};
const grad=(p,u)=>{u=((u%1)+1)%1*p.length;const i=u|0;return mix(p[i],p[(i+1)%p.length],u-i)};
const shade=(f,p,s,u,X,Y,T)=>{const b=T%1,k=Math.exp(-4*b),n=Math.floor(T),lvl=.45+.4*k+.12*Math.sin(T*1.7+s);
 switch(f.f){
 case'field':return sc(grad(p,u*.6+X*.4+T*.06),.75+.2*k);
 case'bar':return f.room?(u<lvl?grad(p,u*.7):[8,8,10]):(Math.abs(u-.5)*2<lvl?grad(p,Math.abs(u-.5)*1.4):[8,8,10]);
 case'wave':{const r=Math.hypot(X-.55,Y-.5),d=Math.abs(r-b*.8);return sc(grad(p,n*.25),Math.max(.05,1-d*9)*(1-b*.5))}
 case'head':{const h=(T*.25+s*.13)%1,d=(h-u+1)%1;return sc(grad(p,s*.25+n*.1),Math.max(.04,1-d*5))}
 case'sparkle':{const q=hash(Math.floor(u*24)+s*50+n*7);return q>.72?sc(p[(q*40|0)%4],1-b*.6):sc(p[2],.1)}
 default:return sc(p[(n+s)%4],(n+s)%2?k:.06)}};

let PTS=[],psig='',ptIdx={};
const patchSig=p=>p.map(f=>[f.id,f.px,f.ang,f.x,f.y,f.type,f.rev]).join();
const ptsOf=patch=>patch.flatMap((f,s)=>f.type!='WS2812 strip'
  ?[{id:f.id,s,u:.5,x:+f.x,y:+f.y,X:f.x/435,Y:f.y/245,big:true}]
  :range(Math.ceil(f.px/5),i=>{const v=i*5/f.px,u=f.rev?1-v:v,a=f.ang*Math.PI/180,x=+f.x+i*5*Math.cos(a),y=+f.y-i*5*Math.sin(a);return{id:f.id,s,u,x,y,X:x/435,Y:y/245}}));
const points=()=>{
 const s0=patchSig(D.patch);
 if(s0==psig)return;
 psig=s0;PTS=ptsOf(D.patch);
 ptIdx={};PTS.forEach((q,i)=>{ptIdx[q.id]??=i});
 R.frame=R.hold=null;R.dframe={}};
const palRGB=n=>{if(!n||n=='Follow the music')n=D.moods[(R.phase/64|0)%4].a;return(D.pals.find(p=>p.n==n)||D.pals[0]).c.map(rgb)};
const FILT={Red:c=>[c[0],0,0],Green:c=>[0,c[1],0],Blue:c=>[0,0,c[2]],Amber:c=>[c[0],c[1]*.6,0],'Black and white':c=>{const v=Math.max(...c);return[v,v,v]},Invert:c=>c.map(v=>255-v)};

const picture=d=>{
 const p=deckPl(d);R.dframe??={};
 if(!p||R.dbo[d])return PTS.map(()=>[0,0,0]);
 if(R.dfrz[d]&&R.dframe[d])return R.dframe[d];
 const fl=FILT[R.flt[d]],v=placePx(p,R.phase*p.speed*val('speedmaster',1),d!='E'&&clOf(d));
 return R.dframe[d]=v.map(c=>{c=sc(c,d=='E'?1:p.sub/255);return fl?fl(c):c})};
/* one place, without a deck. cl: the colours chosen in the Scene List, which win over those of the scene */
const placePx=(p,T,cl)=>{
 if(p.a)return lookPx(cl&&p.look?{...p.look,pal:cl}:p.look,T);
 const cs=palRGB(cl||p.pal),solo=p.layers.some(l=>l.solo);
 const ls=p.layers.filter(l=>!l.mute&&(!solo||l.solo)).map(l=>({l,f:fxOf(l.fx=='AUTO'?l.now:l.fx),ids:new Set(grp(l.g)?.segs)})).filter(x=>x.f);
 return PTS.map(q=>{
  let c=[0,0,0];
  for(const{l,f,ids}of ls)if(ids.has(q.id)){
   const v=sc(shade(f,cs,q.s,q.u,q.X,q.Y,T),l.sub/255);
   c=l.mix=='Add'?c.map((x,i)=>Math.min(255,x+v[i])):l.mix=='Brightest wins'?c.map((x,i)=>Math.max(x,v[i])):v}
  return c})};
const cross=(k,q,x)=>{
 if(/wipe left|silk/.test(k))return q.X<x*1.02?1:0;
 if(/iris|box|explosion|supernova|spiral|ripple/.test(k))return Math.hypot(q.X-.5,q.Y-.5)<x*.75?1:0;
 if(/gravity|rain|curtain/.test(k))return q.Y<x*1.02?1:0;
 if(/dissolve|sparkle/.test(k))return hash(q.x*3+q.y)<x?1:0;
 if(/flash|cut/.test(k))return x>.5?1:0;
 return x};

const glowed=new WeakMap(),GLOW=document.createElement('canvas'),UNLIT=54;/* how grey an unlit tube is drawn */
/* the box around the fixtures, so that any chandelier fills its picture */
const boxes=new WeakMap(),boxOf=pts=>{let b=boxes.get(pts);if(!b){const X=pts.map(q=>q.x),Y=pts.map(q=>q.y),x=Math.min(...X),y=Math.min(...Y);boxes.set(pts,b={x,y,w:Math.max(60,Math.max(...X)-x),h:Math.max(60,Math.max(...Y)-y)})}return b};
const sizes=new WeakMap();
const fit=c=>{const r=devicePixelRatio||1,w=c.clientWidth,h=c.clientHeight;let z=sizes.get(c);if(!z||z.w!=w||z.h!=h){z={w,h};c.width=w*r;c.height=h*r;sizes.set(c,z)}const g=c.getContext('2d');g.setTransform(r,0,0,r,0,0);g.clearRect(0,0,w,h);return[g,w,h]};
const paint=(c,px,pts=PTS)=>{
 if(!c||!px)return;
 if(!pts.length)return void fit(c);
 const[g,w,h]=fit(c),B=boxOf(pts),big=h>120,top=big?40:10,k=Math.min((w-36)/B.w,(h-top-(big?18:10))/B.h,3),ox=(w-B.w*k)/2-B.x*k,oy=top+(h-top-(big?18:10)-B.h*k)/2-B.y*k,rad=clamp(k*3,1.4,6);
 const dot=(q,col)=>{g.fillStyle=col;g.beginPath();g.arc(ox+q.x*k,oy+q.y*k,q.big?rad*3:rad,0,7);g.fill()},off=[];
 pts.forEach((q,i)=>{const a=px[i]||[0,0,0];Math.max(...a)>UNLIT?dot(q,`rgb(${a.map(v=>clamp(v|0,0,255))})`):off.push(q)});
 /* the glow is the lit tubes drawn very small, then stretched back over themselves. The unlit ones go behind */
 const t=performance.now(),again=t-(glowed.get(c)||-9)<5;/* not twice for one screen frame: a long run without a pause would fill the memory of the browser */
 if(big&&!again&&off.length<pts.length){glowed.set(c,t);const m=GLOW,s=Math.max(3,rad*1.6),W=m.width=Math.ceil(w/s),H=m.height=Math.ceil(h/s),n=m.getContext('2d');n.imageSmoothingQuality='high';n.drawImage(c,0,0,W,H);g.globalCompositeOperation='lighter';g.imageSmoothingQuality='high';g.drawImage(m,0,0,W*s,H*s);g.globalAlpha=.6;g.drawImage(m,-s,-s,W*s+2*s,H*s+2*s);g.globalAlpha=1}
 g.globalCompositeOperation='destination-over';off.forEach(q=>dot(q,`rgb(${UNLIT},${UNLIT+1},${UNLIT+4})`));g.globalCompositeOperation='source-over';
 if(pts==PTS&&val('names',false)){g.fillStyle='#fff';g.font='11px sans-serif';for(const id in ptIdx){const q=PTS[ptIdx[id]];g.fillText(id,Math.min(ox+q.x*k+5,w-22),oy+q.y*k-5)}}};

/* what one DMX channel carries */
const CHN={'WS2812 strip':['red','green','blue'],'RGB PAR':['red','green','blue'],'RGBW PAR':['dimmer','red','green','blue','white','strobe'],Dimmer:['dimmer']};
const chan=(uni,ch)=>{
 for(const f of D.patch){
  if(!f.uni)continue;
  if(f.type=='WS2812 strip'){const p=(uni-f.uni)*170+Math.floor((ch-1)/3)-(f.ch-1)/3;if(uni>=f.uni&&ch<=510&&p>=0&&p<f.px)return{f,p,c:(ch-1)%3}}
  else if(f.uni==uni&&ch>=f.ch&&ch<f.ch+TYPES[f.type])return{f,p:0,c:ch-f.ch}}
 return null};
const chanVal=(uni,ch)=>{
 const m=uni==+val('faduni',10)&&ch<17?+R.fad[ch]||0:0,h=chan(uni,ch);
 if(!h||!R.frame)return m;
 const a=R.frame[(ptIdx[h.f.id]??0)+Math.floor(h.p/5)]||[0,0,0],n=CHN[h.f.type][h.c],t=Math.max(...a);
 let v={red:a[0],green:a[1],blue:a[2],dimmer:t,white:Math.min(...a),strobe:0}[n];
 if(h.f.type=='RGBW PAR'&&t&&/red|green|blue/.test(n))v=v/t*255;
 return Math.max(m,v|0)};
const paintDmx=c=>{
 if(!c)return;
 const[g,w,h]=fit(c),cw=w/32,ch=h/16;g.font=`${Math.min(11,cw*.42)}px sans-serif`;g.textAlign='center';g.textBaseline='middle';
 for(let i=0;i<512;i++){const x=i%32*cw,y=(i/32|0)*ch,v=chanVal(R.uni,i+1),used=chan(R.uni,i+1),on=R.cell==i+1;
  g.fillStyle=on?'#fff':used||v?`rgb(34,${50+v*.5|0},${62+v*.6|0})`:'#1a1b1d';g.fillRect(x+.5,y+.5,cw-1,ch-1);
  if(val('dmxview','Values')=='Values'&&(used||v)){g.fillStyle=on?'#000':'#fff';g.fillText(v,x+cw/2,y+ch/2)}}};

/* the last 12 seconds of what the analyser hears */
const TR=[];const trace=dt=>{const l=TR.at(-1);TR.push({t:(l?.t||0)+dt,voice:sig.voice,melody:sig.melody,bass:sig.bassl,drums:sig.drums,kick:sig.kick&&!l?.kon,kon:sig.kick,beat:Math.floor(R.phase)!=(l?.n??-1),bar:sig.bar==1,n:Math.floor(R.phase),mark:sig.mark});while(TR.at(-1).t-TR[0].t>10)TR.shift()};
const paintTrace=c=>{if(!c||TR.length<2)return;const[g,w,h]=fit(c),W=w-74,t1=TR.at(-1).t,X=t=>W-(t1-t)/12*W,Y=v=>h-22-v*(h-34);g.font='12px sans-serif';g.textBaseline='middle';
 TR.forEach(q=>{if(q.beat){g.fillStyle=q.bar?'#b4e61e':'#55595e';g.fillRect(X(q.t),q.bar?6:16,q.bar?2:1,h-(q.bar?28:38))}});
 const ys=[];LINES.forEach(([k,n,col])=>{g.strokeStyle=col;g.lineWidth=2;g.beginPath();TR.forEach((q,i)=>g[i?'lineTo':'moveTo'](X(q.t),Y(q[k])));g.stroke();ys.push([Y(TR.at(-1)[k]),n,col])});
 ys.sort((a,b)=>a[0]-b[0]);ys.forEach((q,i)=>{if(i)q[0]=Math.max(q[0],ys[i-1][0]+15)});const over=Math.max(0,ys.at(-1)[0]-(h-28));ys.forEach(([y,n,col])=>{g.fillStyle=col;g.fillText(n,W+8,y-over)});
 g.fillStyle='#a9adb2';for(let s=0;s<=12;s+=3)g.fillText(s?`${s} s ago`:'now',Math.max(2,W-s/12*W-(s?18:24)),h-9)};

/* any darkness has a reason, and the bottom line says it with the button that ends it */
const darkWhy=()=>{const d=live(),p=deckPl(d),lit=D.patch.some(f=>{const gs=D.groups.filter(g=>!isRoom(g.n)&&g.segs.includes(f.id)),w=grp('Whole room');return(!D.groups.some(g=>g.solo)||D.groups.some(g=>g.solo&&g.segs.includes(f.id)))&&gs.every(g=>g.out&&g.int>0)&&(!w||(w.out&&w.int>0))});
 if(R.bo)return{t:'Blackout'};if(val('outmode','Show')=='Off')return{t:'Output is Off',a:'outshow',b:'Output on'};if(+R.ms==0)return{t:'Master is at 0',a:'msfull',b:'Master at full'};if(R.dbo[d])return{t:`Blackout on Deck ${d}`,a:'dflag|dbo|'+d,b:'Release it'};if(!D.patch.length||val('outmode','Show')=='Plain light')return null;if(!lit)return{t:'Every zone is off',a:'allgroups',b:'Zones at full'};
 if(!allPlaces().length||R.fade||R.frz)return null;const why=whyNot(p);if(why)return{t:`${p?.n||'This place'}: ${why}`};return+p.sub==0?{t:'SUB of this scene is at 0',a:'subfull|'+d,b:'SUB at full'}:null};

/* fake music and fake health, shown by elements with data-l */
const sig={};
const ease=(k,v,dt,s)=>sig[k]=(sig[k]??v)+(v-(sig[k]??v))*Math.min(1,dt/s);
const music=dt=>{const a=songAt(R.sb||0),g=val('agc',true)?1:val('gain',45)/45,m=x=>clamp(x*g,0,1),low=m(a.loud)*100<+val('sil',3),z=x=>low?0:m(x);
 Object.assign(sig,{quiet:low,loud:z(a.loud),drums:z(a.drums),bassl:z(a.bass),voice:z(a.voice),melody:z(a.melody),bass:z(Math.max(a.drums*(a.kick?1:.6),a.bass*.8)),mid:z(Math.max(a.voice,a.melody*.8)),high:z(Math.max(a.hat,a.tension*.7)),kick:a.kick&&!low,bar:1+(R.phase|0)%4,tension:a.tension,part:partAt(R.sb||0).n});
 /* who plays: it takes a moment to be sure that somebody has started or stopped */
 for(const k of['drums','bassl','voice','melody'])ease('_'+k,sig[k]>.07?1:0,dt,k=='voice'?.5:.35);sig.nok=sig.kick?0:(sig.nok??99)+dt;ease('en',low?0:a.energy,dt,.25);
 const w=mood();sig.mark=w!=sig.was?w:'';sig.was=w};
const here_=k=>sig['_'+k]>.45;
/* the state of the music in one or two words. A question mark: the analyser hears this badly today */
const mood=()=>sig.quiet?'Silence':sig.tension>0?'Build-up?':sig.nok>1.1?sig.nok<30?'Breakdown':'Calm':sig.nok>.3&&sig.was?sig.was:sig.en>.8?'Full power':'Groove';
const wordsOf=()=>{if(sig.quiet)return'Nothing is playing, or the input is too low.';const w=[['drums','drums'],['bassl','bass'],['voice','a voice'],['melody','a melody']].filter(([k])=>here_(k)).map(x=>x[1]),l=w.length>1?w.slice(0,-1).join(', ')+' and '+w.at(-1):w[0]||'almost nothing';return`You hear ${l}. ${sig.en>.8?'Loud and full.':sig.en>.55?'Steady and warm.':'Soft and calm.'}`};
const LIVE={mood:()=>sig.was,words:wordsOf,bpm:()=>R.bpm.toFixed(1),bar:()=>`beat ${sig.bar} of 4`,loud:()=>sig.loud*100,bass:()=>sig.bass*100,mid:()=>sig.mid*100,high:()=>sig.high*100,
 cue:()=>!R.auto&&secs(cueNow()?.dur)?R.prog*100:0,left:()=>{const s=secs(cueNow()?.dur);return R.auto||!cueNow()?'':held()?'The clock waits: the picture is held.':s?mmss(s*(1-R.prog))+' left':''},
 clock:()=>now(),tlpos:()=>mmss(R.tl.pos),fps:()=>(+val('fps',30)-.1*Math.random()).toFixed(1),ms:()=>(11.2+Math.random()).toFixed(1)+' ms',cpu:()=>(30+Math.random()*4|0)+' %',mem:()=>'412 MB',temp:()=>(51+Math.random()*2).toFixed(0)+' °C',
 tcin:()=>val('tcsrc','Off')=='Off'?'no signal':now()+':'+String(Math.random()*25|0).padStart(2,'0'),
 next:()=>held()?'Held: the look will not change':isAuto(deckPl(live()))?`New look within ${Math.max(0,(deckPl(live()).every-(R.nl||0))|0)} s`:'One look, nothing changes by itself',
 cell:()=>{if(!R.cell)return'Click a channel.';const h=chan(R.uni,R.cell);return`Channel ${R.cell}: value ${chanVal(R.uni,R.cell)}. ${h?`Fixture ${h.f.id}, pixel ${h.p}, ${CHN[h.f.type][h.c]}.`:'No fixture.'}`},
 sigv:n=>{const s=SIGNALS.find(x=>x[0]==n);if(s[2]=='empty')return'—';
  const v={bpm:R.bpm.toFixed(1),beat:sig.kick?'beat':'·',kick:sig.kick?'kick':'·',bar_position:sig.bar,loudness:sig.loud.toFixed(2),band_bass:sig.bass.toFixed(2),band_mid:sig.mid.toFixed(2),band_high:sig.high.toFixed(2),kick_level:sig.bass.toFixed(2),drums_level:sig.drums.toFixed(2),bass_level:sig.bassl.toFixed(2),other_level:sig.melody.toFixed(2),vocal_present:here_('voice')?'yes':'no',kick_present:sig.nok<1.1?'yes':'no',breakdown:sig.was=='Breakdown'?'yes':'no',silence:sig.quiet?'yes':'no',buildup:sig.tension>.1?'yes':'no'}[n];
  return v??(s[1]=='value'?(.4+.1*Math.sin(R.phase/3)).toFixed(2):s[1]=='event'?'·':'no')}};

let tlast=performance.now(),tick=0;
const slow=matchMedia('(prefers-reduced-motion:reduce)').matches;
const step=t=>{
 const dt=clamp((t-tlast)/1000,0,.1);tlast=t;points();if(!slow||SND.on){R.phase+=dt*R.bpm/60;songMove(dt)}music(dt);trace(dt);
 let again=false;
 if(R.fade){const f=R.fade,k=clamp((t-f.t0)/f.t,0,1),w=live();R.xf=f.from+(f.to-f.from)*k;const e=$('#xf');if(e)e.value=R.xf;if(k==1){R.fade=null;again=true;if(R.pre)preload()}if(w!=live())again=true}
 /* a scene that arrives has its whole time in front of it: the look prepared for it stays */
 const key=deckKey(live());if(R.lk!=key){R.lk=key;R.nl=0}
 if(R.ident&&(R.identLeft-=dt)<=0){R.ident='';again=true}
 const p=deckPl(live()),h=held();if(!h)R.nl=(R.nl||0)+dt;
 const every={'Beat 1 of the bar':4,'Every 8 bars':32,'Every 16 bars':64}[p?.on1]||1,onBeat=slow||Math.floor(R.phase/every)!=Math.floor((R.phase-dt*R.bpm/60)/every);
 if(!h&&isAuto(p)&&R.nl>p.every&&(!p.a||onBeat)){R.nl=0;if(p.a)rollScene(p);const a=p.layers.filter(l=>l.fx=='AUTO');p.part&&a.length>1?roll(p,a[Math.random()*a.length|0]):rollPlace(p);again=true}
 const cs=secs(cueNow()?.dur);
 if(!h&&R.play&&!R.auto&&cs){R.prog+=dt/cs;if(R.prog>=1){cue(R.cue+1);again=true}}
 if(R.tl.play&&D.tls.length){R.tl.pos+=dt;const L=D.tls[at('D.tls')],i=L.cues.findIndex(c=>R.tl.pos>=c.t&&R.tl.pos<+c.t+ +c.len);if(i>=0&&i!=R.tl.on){R.tl.on=i;const c=L.cues[i],why=whyNot(place(+c.st,+c.pl));if(why)say(`Timeline: Storage Place ${c.pl} skipped, ${why}.`,'Warning');else{hold();call(+c.st,+c.pl,c.ftm,c.ft)}again=true}const h=$('#head');if(h)h.style.left=R.tl.pos*R.tl.zoom+'px'}
 const a=picture('A'),b=picture('B');
 {/* Freeze holds the picture. Master, zones and Blackout still act on it */
  const k=R.fade?.k||'',rev=R.fade&&R.fade.to<R.fade.from,solo=D.groups.some(g=>g.solo),blink=(t/80|0)%2,quiet=val('noflash',false),om=val('outmode','Show'),w=grp('Whole room'),lvl={};
  D.patch.forEach(f=>{const gs=D.groups.filter(g=>!isRoom(g.n)&&g.segs.includes(f.id));lvl[f.id]=solo&&!D.groups.some(g=>g.solo&&g.segs.includes(f.id))?0:(gs.length?Math.min(...gs.map(g=>g.out?g.int:0)):255)/255*(w?(w.out?w.int/255:0):1)});
  /* with the test song on, the light breathes with it, so that eye and ear agree */const feel=SND.on?.3+.7*sig.en:1,dark=R.bo||om=='Off'||!!R.dbo[live()];if(!R.frz||!R.hold)R.hold=PTS.map((q,i)=>mix(a[i],b[i],rev?1-cross(k,q,1-R.xf):cross(k,q,R.xf)));
  R.frame=PTS.map((q,i)=>{
   let c=R.hold[i];
   if(om=='Plain light')c=[255,214,170];
   if(R.hit&&!quiet)c=R.hit=='Strobe'?(blink?[255,255,255]:[0,0,0]):R.hit=='Color'?rgb(val('hitcol','#ff0080')):R.hit=='Blinder'?[255,240,210]:[255,255,255];
   c=sc(c,R.bo||om=='Off'?0:R.ms/255*lvl[q.id]*feel);
   return R.ident==q.id?((t/250|0)%2&&!dark?sc([255,255,255],R.ms/255):[0,0,0]):c})}
 paint($('#cA'),a);paint($('#cB'),b);paint($('#cO'),R.frame);paint($('#cBig'),R.big=='Output'?R.frame:R.big=='Deck A'?a:b);
 if($('#cE')){const f=fxOf(R.eff),cs2=palRGB(palOf(deckPl(live()),clOf(live())));paint($('#cE'),PTS.map(q=>shade(f,cs2,q.s,q.u,q.X,q.Y,R.phase)))}
 paintScene(t-tick>90);paintFlow($('#cM'));
 if(t-tick>90){tick=t;$$('[data-l]').forEach(e=>{const[k,x]=e.dataset.l.split('|'),v=LIVE[k](x);if(e.tagName=='I')e.style.width=v+'%';else if(e.textContent!=v)e.textContent=v});paintDmx($('#cD'))}
 if(again)background()};
