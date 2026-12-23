'use strict';
/* The test song: one minute of invented music, so that the Music Analyser can be heard and seen together.
   The notes are a list. The sound and the signals of the page both come from that list, so they cannot drift apart. */
const SBPM=126,PARTS=[['Intro',4],['Groove',8],['Voice',8],['Breakdown',4],['Build-up',4],['Drop',8]].reduce((a,[n,b])=>[...a,{n,at:a.length?a.at(-1).at+a.at(-1).len:0,len:b*4}],[]),SLEN=PARTS.reduce((a,p)=>a+p.len,0),partAt=b=>PARTS.findLast(p=>b>=p.at)||PARTS[0];
/* [beat, who, strength, length in beats, note] */
const NOTES=(()=>{const o=[],ch=[[45,57,60,64],[41,57,60,65],[48,55,60,64],[43,55,59,62]],tune=[0,3,2,1,3,2,1,2],sung=[[0,1.5,69],[2,1,72],[3.5,2,71],[6,1.5,67]];
 for(let b=0;b<SLEN;b++){const p=partAt(b),n=p.n,i=b-p.at,c=ch[(b/4|0)%4],bar1=b%4==0,drums=/Groove|Voice|Drop/.test(n),full=n=='Drop';
  if(drums){o.push([b,'kick',1,.5]);if(b%2)o.push([b,'snare',.8,.3]);o.push([b+.5,'hat',.6,.2]);if(full)[.25,.75].forEach(x=>o.push([b+x,'hat',.35,.1]));[.5,.75].forEach(x=>o.push([b+x,'bass',full?1:.8,.24,c[0]-12]))}
  if(n=='Build-up'){const k=i<8?1:i<12?2:4;for(let j=0;j<k;j++)o.push([b+j/k,'snare',.35+.6*i/16,.2]);if(i<12)o.push([b,'kick',.7,.5]);if(!i)o.push([b,'rise',1,16])}
  if(bar1&&n!='Drop')c.slice(1).forEach(x=>o.push([b,'pad',n=='Groove'?.5:.8,3.9,x]));
  if(/Groove|Drop/.test(n))[0,.5].forEach((x,j)=>o.push([b+x,'lead',full?.9:.5,.4,c[1+tune[(b*2+j)%8]%3]+12]));
  if(/Voice|Breakdown/.test(n)&&i%8==0)sung.forEach(([x,l,m])=>o.push([b+x,'voice',.9,l,m]))}
 return o.sort((a,b)=>a[0]-b[0])})();
const WHO={kick:'drums',snare:'drums',hat:'drums',bass:'bass',voice:'voice',pad:'melody',lead:'melody',rise:'melody'},DROPS={kick:3.2,snare:5,hat:9,bass:1.6,lead:2.2};
/* what a perfect analyser would report at one beat of the song: a hit jumps then falls, a held note stays */
const songAt=s=>{const o={drums:0,bass:0,voice:0,melody:0,hat:0,kick:false},p=partAt(s);for(const[b,w,v,l]of NOTES){if(b>s)break;const d=s-b;if(d>(w=='rise'?16:4))continue;let x=w=='rise'?.75*d/16:DROPS[w]?v*Math.exp(-DROPS[w]*d):d<l+.3?v*Math.min(1,d*6)*Math.min(1,(l+.3-d)*3)*(.88+.12*Math.sin(s*9)):0;const k=WHO[w];o[k]=Math.max(o[k],x);if(w=='hat')o.hat=Math.max(o.hat,x);if(w=='kick'&&d<.15)o.kick=true}
 const i=(s-p.at)/p.len,e={Intro:.35,Groove:.62,Voice:.7,Breakdown:.4,'Build-up':.45+.4*i,Drop:.95}[p.n];return{...o,loud:e*(.72+.28*Math.max(o.drums,o.voice*.5)),energy:e,tension:p.n=='Build-up'?i:0}};
/* the sound. It is drawn once into memory, then played in a loop: its clock then says exactly what is heard */
const SND={on:false,ctx:null,buf:null};
/* each different note is drawn once, alone, then added wherever the list asks for it. Drawing the whole song in one go took far too long */
const drawNote=async([,w,,l,m])=>{const R_=32000,sp=60/SBPM,b=0,v=1,c=new OfflineAudioContext(1,Math.ceil((l*sp+.75)*R_),R_),out=c.destination;const nb=c.createBuffer(1,R_*8,R_),nd=nb.getChannelData(0);let z=7;for(let i=0;i<nd.length;i++){z=z*16807%2147483647;nd[i]=z/1073741824-1}
 const hz=m=>440*2**((m-69)/12),env=(t,v,a,l,r)=>{const g=c.createGain();g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(v,t+a);g.gain.setValueAtTime(v,t+Math.max(a,l));g.gain.exponentialRampToValueAtTime(.0005,t+Math.max(a,l)+r);g.connect(out);return g},osc=(ty,f,t,e,to)=>{const o=c.createOscillator();o.type=ty;o.frequency.value=f;o.connect(to);o.start(t);o.stop(e);return o},filt=(ty,f,q,to)=>{const o=c.createBiquadFilter();o.type=ty;o.frequency.value=f;o.Q.value=q;o.connect(to);return o},noise=(t,l,to)=>{const o=c.createBufferSource();o.buffer=nb;o.connect(to);o.start(t,t%4,l)};
 {const t=.02,d=l*sp;
  if(w=='kick'){const g=env(t,.9*v,.002,.03,.28),o=osc('sine',150,t,t+.4,g);o.frequency.setValueAtTime(150,t);o.frequency.exponentialRampToValueAtTime(46,t+.09)}
  if(w=='snare'){noise(t,.25,filt('bandpass',1900,.6,env(t,.42*v,.001,.02,.15)));osc('triangle',190,t,t+.15,env(t,.2*v,.001,.02,.08))}
  if(w=='hat')noise(t,.1,filt('highpass',7500,.7,env(t,.22*v,.001,.01,.05)));
  if(w=='bass')osc('sawtooth',hz(m+12),t,t+d+.1,filt('lowpass',420,5,env(t,.34*v,.006,d*.7,.07)));
  if(w=='lead')osc('square',hz(m),t,t+d+.2,filt('lowpass',2400,2,env(t,.075*v,.004,d*.3,.16)));
  if(w=='pad')[-5,5].forEach(x=>{osc('sawtooth',hz(m),t,t+d+.4,filt('lowpass',950,.6,env(t,.05*v,.25,d-.2,.35))).detune.value=x});
  if(w=='voice'){const g=env(t,.5*v,.06,d-.05,.18);[[730,9,1],[1150,10,.6],[2700,12,.25]].forEach(([f,q,a])=>{const k=c.createGain();k.gain.value=a;k.connect(g);const o=osc('sawtooth',hz(m-12),t,t+d+.3,filt('bandpass',f,q,k)),lg=c.createGain();lg.gain.value=4;lg.connect(o.frequency);osc('sine',5.3,t,t+d+.3,lg)})}
  if(w=='rise'){const g=c.createGain();g.gain.setValueAtTime(.001,t);g.gain.exponentialRampToValueAtTime(.2,t+d);g.gain.setValueAtTime(0,t+d);g.connect(out);const f=filt('bandpass',400,1.5,g);f.frequency.setValueAtTime(400,t);f.frequency.exponentialRampToValueAtTime(7000,t+d);const o=c.createBufferSource();o.buffer=nb;o.loop=true;o.connect(f);o.start(t);o.stop(t+d)}}
 return(await c.startRendering()).getChannelData(0)};
const drawSong=async()=>{const R_=32000,sp=60/SBPM,N=Math.round(SLEN*sp*R_),x=new Float32Array(N),key=n=>[n[1],n[3],n[4]].join(),bank={};await Promise.all([...new Map(NOTES.map(n=>[key(n),n]))].map(async([k,n])=>bank[k]=await drawNote(n)));
 for(const n of NOTES){const s=bank[key(n)],a=Math.round((n[0]*sp-.02)*R_);for(let i=0;i<s.length;i++)x[(a+i+N)%N]+=s[i]*n[2]}/* what rings at the end goes on at the start: no gap in the loop */
 for(let i=0;i<N;i++)x[i]=Math.tanh(x[i]*1.1)*.95;const o=new AudioBuffer({length:N,sampleRate:R_,numberOfChannels:1});o.copyToChannel(x,0);return o};
const songStop=()=>{SND.on=false;try{SND.src?.stop()}catch{}SND.src=null};
const songPlay=async()=>{const C_=window.AudioContext;if(!C_||!window.OfflineAudioContext)return false;SND.ctx??=new C_();SND.ctx.resume();SND.want=true;SND.buf??=await drawSong();if(!SND.want)return true;if(SND.ctx.state!='running')await Promise.race([SND.ctx.resume(),new Promise(r=>setTimeout(r,800))]);if(SND.ctx.state!='running')return false;
 songStop();SND.vol??=(()=>{const g=SND.ctx.createGain();g.connect(SND.ctx.destination);return g})();const s=SND.src=SND.ctx.createBufferSource();s.buffer=SND.buf;s.loop=true;s.connect(SND.vol);const at_=R.sb*60/SBPM;s.start(0,at_);SND.t0=SND.ctx.currentTime-at_;SND.on=true;return true};
/* the place in the song, in beats. With the sound on, it is what leaves the speakers now */
const songMove=dt=>{if(SND.on){SND.vol.gain.value=(+val('vol',70)/100)**2;R.sb=Math.max(0,(SND.ctx.currentTime-SND.t0-(SND.ctx.outputLatency||0))*SBPM/60)%SLEN}else R.sb=((R.sb||0)+dt*SBPM/60)%SLEN;
 /* the analyser counts by itself, and pulls its count onto the beat it hears. A tempo set by hand is left alone */
 if(!R.hand){const e=R.sb-R.phase;R.phase+=(e-Math.round(e))*Math.min(1,dt*5)}};
