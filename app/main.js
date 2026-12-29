/* The frame of the app: the PIN, the pages, and the bottom line that never moves.
   A page is a file in `pages` that exports open(box): it fills the box and may return
   {update(now), close()}. update is called at each new answer, and must not redraw a field in use. */
import {enter, listen, lookNow, now, start, watch, wish} from './link.js';
import * as chandelier from './pages/chandelier.js';
import * as scenes from './pages/scenes.js';
import * as live from './pages/live.js';
import * as builder from './pages/builder.js';
import * as music from './pages/music.js';
import * as devices from './pages/devices.js';
import * as guide from './pages/guide.js';
import {openCueBar} from './pages/cues.js';

const $ = id => document.getElementById(id);
const PAGES = {
  chandelier: ['Chandelier', '', chandelier],
  scenes: ['Scene List', 'run the night', scenes],
  live: ['Live', 'play by hand', live],
  builder: ['Scene Builder', 'make the scenes', builder],
  music: ['Music Analyser', 'what it hears', music],
  devices: ['Device Manager', 'sound in, light out', devices],
  guide: ['Guide', 'words and ideas', guide],
};
const showCues = openCueBar($('cues'));
let page = null, sliding = 0, sayTimer;

/* ---- pages ---- */
const asked = () => location.hash.slice(1).split('/')[0];        // what follows a slash is for the page itself
const chosen = () => asked() in PAGES ? asked() : 'scenes';
function openPage() {
  page?.close?.();
  $('here').replaceChildren();
  $('here').className = '';
  page = PAGES[chosen()][2].open($('here')) || {};
  for (const button of $('bar').children) {
    const on = button.dataset.page === chosen();
    button.classList.toggle('on', on);
    button.setAttribute('aria-current', on ? 'page' : 'false');
    if (on) button.scrollIntoView({block: 'nearest', inline: 'center'});        // on a phone the bar is wider than the screen
  }
  page.update?.(now);
}
$('bar').append(...Object.entries(PAGES).map(([key, [title, about]]) => {
  const button = document.createElement('button');
  button.className = 'sec';
  button.dataset.page = key;
  button.innerHTML = `<b>${title}</b> <span>${about}</span>`;
  button.onclick = () => { location.hash = key };
  return button;
}));
addEventListener('hashchange', () => { if (!$('desk').hidden) openPage() });

/* ---- the bottom line ---- */
const playing = engine => engine.place || (engine.live.on ? 'By hand' : 'Room effect');
export function onStage({guard, engine}) {
  if (guard.blackout) return ['', 'Blackout: the lights are off'];
  if (guard.master === 0) return ['', 'Master is at 0: the lights are off'];
  if (guard.checking) return ['', 'Lamp check'];
  if (guard.plain) return ['', 'Plain light'];
  if (!guard.playing) return ['', 'Plain light: the show is not playing'];
  if (engine?.calm) return ['On stage: ', `${playing(engine)}, waiting for music`];
  return ['On stage: ', engine ? playing(engine) : 'the show'];
}
function trouble({guard, engine, lost}) {
  if (lost) return 'No contact with Light Guard. Look at the Wi-Fi, then at the Light Guard window.';
  if (guard.gave_up) return 'The engine stopped too often, so Light Guard does not start it again by itself. Master and Blackout still work.';
  if (!engine) return 'The engine does not answer. If it stopped, Light Guard starts it again. Master and Blackout still work.';
  if (guard.lamps === false && !guard.simulated) return 'The controller does not answer. Look at its network cable and its power.';
  return '';
}
function update() {
  const {guard, lost} = now;
  if (!guard) return;
  const [before, name] = onStage(now), dark = guard.blackout || guard.master === 0, text = trouble(now);
  document.body.classList.toggle('lost', lost);
  document.body.classList.toggle('dark', dark);
  $('stage').replaceChildren(before, Object.assign(document.createElement('b'), {textContent: name}));
  if ($('trouble').textContent !== text) $('trouble').textContent = text;     // read aloud once
  $('trouble').hidden = !text;
  $('again').hidden = lost || !guard.gave_up;
  $('plainoff').hidden = !guard.plain;
  $('blackout').setAttribute('aria-pressed', guard.blackout);
  $('blackout').classList.toggle('red', guard.blackout);
  $('master').max = guard.limit;
  if (performance.now() > sliding) $('master').value = guard.master;
  $('percent').textContent = $('master').value + '%';
  showCues(now);
  page?.update?.(now);
}
$('blackout').onclick = () => wish({blackout: !now.guard.blackout});
$('again').onclick = () => wish({restart: true});
$('plainoff').onclick = () => wish({plain: false});

/* Master: one message at a time, and always the last value */
let sending = false, wanted = null;
$('master').oninput = async () => {
  sliding = performance.now() + 1500;
  wanted = +$('master').value;
  $('percent').textContent = wanted + '%';
  if (sending) return;
  sending = true;
  while (wanted !== null) { const value = wanted; wanted = null; await wish({master: value}) }
  sending = false;
};

/* ---- the PIN ---- */
function door(closed) {
  if ($('door').hidden !== closed && $('desk').hidden === closed) return;        // already so
  $('door').hidden = !closed;
  $('desk').hidden = $('foot').hidden = closed;
  if (closed) { page?.close?.(); page = null; $('pin').focus() } else openPage();
}
$('door').querySelector('form').onsubmit = async event => {
  event.preventDefault();
  $('refused').textContent = '';
  try {
    const {open, wait} = await enter($('pin').value);
    $('pin').value = '';
    if (open) await lookNow();
    else $('refused').textContent = wait ? `Too many wrong PINs. Try again in ${wait} s.` : 'Wrong PIN.';
  } catch { $('refused').textContent = 'No contact with Light Guard.' }
};

listen(door, text => {
  $('msg').textContent = text;
  clearTimeout(sayTimer);
  sayTimer = setTimeout(() => { $('msg').textContent = '' }, 6000);
});
watch(update);
start();
