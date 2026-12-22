'use strict';
/* Samples for a choice, not part of the app: the working Scene List in two artistic directions (owner, 2026-12-22). */
const DIRS={now:['Today','The app as it is.'],obs:['Observatoire','An instrument that observes one constellation: your chandelier. Amber means on stage, and nothing else.'],gel:['Gélatine','A stage bench with tape and colour gels. You know a scene by its colours before its name.']};
let dir=DIRS[location.hash.slice(1)]?location.hash.slice(1):'obs';
/* the colours a scene may show. A scene that follows the music has no fixed colours */
const inks=(p,cl)=>{const n=cl?[cl]:p?.a?(p.a.palmode=='these'?p.a.pals:[]):p?.pal&&p.pal!='Follow the music'?[p.pal]:[];return n.flatMap(x=>D.pals.find(q=>q.n==x)?.c||[])};
const gelStrip=(p,cl)=>{const c=inks(p,cl);return`<span class="gels ${c.length?'':'free'}" title="${c.length?'Its colours':'The music chooses the colours'}">${(c.length?c:['','','','']).map(x=>`<i ${x?`style="background:${x}"`:''}></i>`).join('')}</span>`};
const dress=()=>{
 const l=live();for(const d of['A','B']){const s=$('#d'+d);s.dataset.live=l==d?1:'';const nm=s.querySelector('.nm');if(nm&&!nm.closest('.r').nextElementSibling?.matches('.gels'))nm.closest('.r').insertAdjacentHTML('afterend',gelStrip(deckPl(d),clOf(d)));
  s.querySelectorAll('.st.sim button').forEach(b=>{if(b.querySelector('.gels'))return;const[,,i,st]=b.dataset.a.split('|');b.insertAdjacentHTML('beforeend',gelStrip(place(st,i)))})}
 const g=$('.logo');if(g&&!g.querySelector('svg'))g.insertAdjacentHTML('afterbegin',chSvg(D));
 const w=$('#show .nowp');if(w&&!w.querySelector('svg'))w.insertAdjacentHTML('afterbegin',chSvg(D))};
const bar=()=>{$('#dirs').innerHTML=Object.entries(DIRS).map(([k,[n]])=>`<button data-dir="${k}" aria-pressed="${k==dir}">${n}</button>`).join('')+`<span>${DIRS[dir][1]} Only this page was designed; the others borrow its colours.</span>`};
const wear=k=>{dir=k;document.documentElement.dataset.dir=k;UNLIT.v=k=='now'?22:k=='obs'?58:50;D.o.ph=k=='now'?190:240;history.replaceState(null,'','#'+k);bar();render()};
const ob=new MutationObserver(()=>{if(dir=='now')return;ob.disconnect();dress();watch()}),watch=()=>['#list','#show'].forEach(q=>ob.observe($(q),{childList:true,subtree:true}));
$('#dirs').addEventListener('click',e=>{const b=e.target.closest('[data-dir]');if(b){wear(b.dataset.dir);$(`[data-dir=${dir}]`).focus()}});
R.win='';watch();wear(dir);
