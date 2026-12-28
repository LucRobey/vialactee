/* Music Analyser: what the engine hears, how to help it, and how far to trust it.
   Every value comes from the engine (core/MusicView.py), 8 times a second. Nothing is invented here:
   without the engine, the page says so and shows nothing. */
import {act, ask, showClock, wish} from '../link.js';
import {preview} from '../preview.js';
import {river} from '../river.js';
import {MEASURED, SIGNALS} from '../signals.js';

const EVERY = 125;          // AXIOM-04: at most 10 questions a second
const SHOWN = 0.4;          // seconds: how long an instant event stays in the table
const DEEP = 'vialactee-music-deep';
const INPUTS = {computer: 'What this computer plays', aux: 'Aux input (line in)', usb: 'USB sound input'};
const COLUMNS = ['t', 'voice', 'melody', 'bass', 'drums', 'loudness', 'beat', 'bar', 'kick', 'snare', 'hat', 'drop', 'section_change'];
const LIVE_BEAT = 92;       // research/scoreboard/live_beat.py, on the same songs

const HTML = `
<section class="bx w2 feel"><header><div><h2 data-id="mood"></h2><p data-id="words"></p></div>
  <div class="r"><button data-id="more" aria-expanded="false">Deep settings</button></div></header>
  <div class="pv flow"><canvas data-id="river" role="img" aria-label="Voice, melody, bass and drums flowing from the right, with a line on each beat and a circle that beats with the music"></canvas></div>
  <p class="dim">A question mark means the analyser is often wrong about it today.</p></section>
<section class="bx"><header><h3>The beat</h3><span class="dim">the lines should fall on the drums</span></header>
  <div data-id="taps"><div class="r"><button class="g big tap" data-id="tap">Tap</button><button class="big" data-id="auto">Automatic tempo</button></div></div>
  <p class="dim" data-id="how"></p></section>
<section class="bx"><header><h3>What the lights do with it</h3><span class="dim" data-id="place"></span></header>
  <div class="pv lit"><canvas data-id="light" role="img" aria-label="The light sent to the lamps"></canvas></div></section>
<section class="bx w2"><header><h3>Sound input</h3></header>
  <label class="f"><span>Listen to</span><select data-id="input"></select></label>
  <label class="f" data-id="devices"><span>Device</span><select data-id="device"></select></label>
  <div class="again" data-id="again" hidden><p>To change to this sound, the engine starts again. The lamps show plain light for about 6 seconds.</p>
    <div class="r"><button class="pri" data-id="restart">Change now</button><button data-id="stay">Keep the sound of now</button></div></div>
  <div class="f"><span>Loudness</span><span class="bar"><i data-id="loudness"></i></span></div>
  <p data-id="arrives" role="status"></p></section>
<div class="w2 deep" data-id="deep" hidden>
  <section class="bx"><header><h3>Levels</h3></header>
    <div class="f"><span>Bass</span><span class="bar"><i data-id="band_bass"></i></span></div>
    <div class="f"><span>Mid</span><span class="bar"><i data-id="band_mid"></i></span></div>
    <div class="f"><span>High</span><span class="bar"><i data-id="band_high"></i></span></div></section>
  <section class="bx"><header><h3>Light delay correction</h3></header>
    <label class="f"><span>Earlier by</span><input type="range" data-id="delay" min="0" max="300" step="5"><output data-id="late"></output></label>
    <p class="dim" data-id="delaytext"></p></section>
  <section class="bx w2"><header><h3>How far each signal can be trusted</h3><span class="dim" data-id="measured"></span></header>
    <div class="wide"><table><thead><tr><th>Signal</th><th>Now</th><th>Trust</th><th>Meaning</th></tr></thead><tbody data-id="signals"></tbody></table></div>
    <p class="dim" data-id="empty"></p></section>
</div>`;

const make = (kind, text, name) => {
  const element = document.createElement(kind);
  if (text !== undefined) element.textContent = text;
  if (name) element.className = name;
  return element;
};
const put = (element, text) => { if (element.textContent !== text) element.textContent = text };
const plainName = name => name.replaceAll('_', ' ');
const width = (element, value) => { element.style.width = `${Math.round(100 * Math.min(1, value || 0))}%` };

/** As the table shows it. `null` is a value the engine does not have. */
export function written(value, kind, fresh) {
  if (kind === 'event') return fresh ? 'now' : '·';
  if (value === null || value === undefined) return '–';
  if (typeof value === 'boolean') return value ? 'yes' : 'no';
  return typeof value === 'number' ? Number.isInteger(value) ? String(value) : value.toFixed(2) : value;
}

function trust(score) {
  if (score === null) return make('span', 'not measured', 'dim');
  const box = make('span', undefined, 'tru'), bar = make('span', undefined, 'bar'), fill = make('i', undefined, score >= 80 ? '' : score >= 60 ? 'mid' : 'bad');
  fill.style.width = `${score}%`;
  bar.append(fill);
  box.append(bar, make('b', String(score), 'num'), make('span', score >= 80 ? 'good' : score >= 60 ? 'some errors' : 'not reliable yet', score < 60 ? 'warn' : 'dim'));
  return box;
}

/* Who plays, in words. Each needs a moment to be believed, so that the words do not flicker. */
function listener() {
  const sure = {voice: 0, melody: 0, bass: 0, drums: 0};
  let loud = 0, mood = '', wished = '', since = 0, before = 0;
  return {
    sure,
    hear({signals: s, heard}, moment) {
      const ease = (old, value, time) => old + (value - old) * Math.min(1, Math.max(0, moment - before) / time);
      const playing = {voice: s.vocal_present, melody: (s.other_level ?? 0) > .35, bass: s.bass_present, drums: s.drums_present};
      for (const who in sure) sure[who] = heard ? ease(sure[who], playing[who] ? 1 : 0, .5) : 0;
      loud = heard ? ease(loud, s.loudness ?? 0, 1.5) : 0;
      before = moment;
      const next = !heard ? 'Silence' : s.buildup ? 'Build-up?' : s.breakdown ? 'Breakdown'
        : sure.drums < .45 ? 'Calm' : loud > .78 ? 'Full power' : 'Groove';
      if (next !== wished) { wished = next; since = moment }
      const told = !mood || mood === 'Silence' || !heard ? 0 : 1;           // seconds it must last to be believed
      if (next === mood || moment - since < told) return '';
      mood = next;
      return mood;
    },
    get mood() { return mood },
    words() {
      if (mood === 'Silence') return 'No sound. Nothing is playing, or the input is too low.';
      const who = [['drums', 'drums'], ['bass', 'bass'], ['voice', 'a voice'], ['melody', 'a melody']].filter(([k]) => sure[k] > .45).map(x => x[1]);
      const list = who.length > 1 ? `${who.slice(0, -1).join(', ')} and ${who.at(-1)}` : who[0] || 'almost nothing';
      return `You hear ${list}. ${loud > .75 ? 'Loud and full.' : loud > .55 ? 'Steady and warm.' : 'Soft and calm.'}`;
    },
  };
}

export function open(box) {
  box.className = 'mus';
  box.innerHTML = HTML;
  const at = Object.fromEntries([...box.querySelectorAll('[data-id]')].map(e => [e.dataset.id, e]));
  const stopLight = preview(at.light), flow = river(at.river);
  let ears = listener(), going = true, run = null, number = 0, input = null, silentSince = 0, dragged = 0, last = {};

  /* ---- the table ---- */
  const cells = {};
  for (const [name, kind, meaning, score] of SIGNALS.filter(s => s[4]).sort((a, b) => (b[3] ?? -1) - (a[3] ?? -1))) {
    const row = make('tr'), title = make('td'), value = make('td', '–', 'num'), how = make('td');
    title.append(make('b', plainName(name)));
    value.dataset.signal = name;
    how.append(trust(score));
    row.append(title, value, how, make('td', meaning));
    at.signals.append(row);
    cells[name] = [value, kind];
  }
  at.empty.textContent = `Not heard yet: ${SIGNALS.filter(s => !s[4]).map(s => plainName(s[0])).join(', ')}.`;
  const [year, month, day] = MEASURED.date.split('-').map(Number);
  at.measured.textContent = `measured on ${MEASURED.songs} songs, ${day} ${new Date(year, month - 1).toLocaleString('en', {month: 'long'})}, 100 is perfect, with the music known 5 seconds ahead. With a live input, the beat scores ${LIVE_BEAT}, bar position does not work, and the other signals are not measured.`;

  let deep = false;
  const showDeep = value => {
    deep = value;
    at.deep.hidden = !value;
    at.more.setAttribute('aria-expanded', value);
    at.more.classList.toggle('on', value);
  };
  try { showDeep(localStorage.getItem(DEEP) === '1') } catch { /* a private window */ }
  at.more.onclick = () => {
    showDeep(!deep);
    try { localStorage.setItem(DEEP, deep ? '1' : '0') } catch { /* a private window */ }
  };

  /* ---- what is heard ---- */
  async function turn() {
    if (!going) return;
    const start = performance.now();
    if (!document.hidden) {
      const heard = await ask('music_heard', {run, number});
      if (!going) return;
      if (heard) hear(heard); else nothing();
    }
    setTimeout(turn, Math.max(20, EVERY - (performance.now() - start)));
  }
  function hear(heard) {
    if (heard.run !== run) { flow.clear(); ears = listener(); last = {} }      // the engine started again
    ({run, number} = heard);
    silentSince = 0;
    const pictures = heard.pictures.map(values => Object.fromEntries(values.map((v, i) => [COLUMNS[i], v])));
    /* with a live input the engine cannot count the bar yet: it always answers 1. Shown as not known */
    if (heard.input?.live) for (const picture of pictures) picture.bar = 0;
    const moment = showClock(performance.now());
    for (const picture of pictures) for (const [name] of Object.entries(cells)) if (picture[name]) last[name] = picture.t;
    const mark = ears.hear(heard, moment);
    flow.add(pictures, heard, ears.sure, mark);
    put(at.mood, ears.mood);
    put(at.words, ears.words());
    for (const name of ['loudness', 'band_bass', 'band_mid', 'band_high']) width(at[name], heard.signals[name]);
    if (deep) {
      for (const [name, [cell, kind]] of Object.entries(cells)) put(cell, written(heard.signals[name], kind, moment - last[name] < SHOWN));
      at.signals.dataset.number = heard.number;
    }
    showInput(heard.input, heard.heard);
  }
  function nothing() {
    silentSince ||= performance.now();
    if (performance.now() - silentSince < 1000) return;         // one late answer is not a problem
    flow.clear();
    run = null;
    put(at.mood, 'No answer');
    put(at.words, 'The engine does not answer. What it hears is not known.');
    for (const name of ['loudness', 'band_bass', 'band_mid', 'band_high']) width(at[name], 0);
    for (const [cell] of Object.values(cells)) put(cell, '–');
    put(at.arrives, '');
    at.input.disabled = at.device.disabled = at.delay.disabled = true;
  }

  /* ---- the sound input ---- */
  let choices = '', devices = '', asked = null;
  function showInput(value, heard) {
    input = value;
    at.input.disabled = at.device.disabled = !value;
    if (!value) { put(at.arrives, heard ? 'Sound arrives.' : 'No sound.'); return }
    const wanted = JSON.stringify([value.start, value.computer]);
    if (choices !== wanted) {
      choices = wanted;
      at.input.replaceChildren(...Object.entries({...INPUTS, ...(value.start ? {started: value.start} : {})}).map(([key, text]) => {
        const absent = key === 'computer' && !value.computer;
        const option = make('option', absent ? `${text} (PyAudioWPatch is not installed)` : text);
        option.value = key;
        option.disabled = absent;
        return option;
      }));
    }
    if (!asked && document.activeElement !== at.input) at.input.value = value.input;
    at.devices.hidden = !value.live || !!asked;
    const names = value.name && !value.names.includes(value.name) ? [value.name, ...value.names] : value.names;
    if (devices !== JSON.stringify(names)) {
      devices = JSON.stringify(names);
      at.device.replaceChildren(...['', ...names].map(name => {
        const option = make('option', name.replace(' [Loopback]', '') || (value.input === 'computer' ? 'The one Windows uses' : 'Found by itself'));
        option.value = name;
        return option;
      }));
    }
    if (document.activeElement !== at.device) at.device.value = value.name;
    const absent = value.stream === 'disconnected', opening = value.stream === 'starting';
    put(at.arrives, absent ? 'This input is not found, or it stopped. Plug it in, or choose another one. It is tried again every second.'
      : opening ? 'Opening the input.'
      : heard ? 'Sound arrives.' : 'No sound. The input is open, but nothing is playing or the level is too low.');
    at.arrives.className = absent || (!heard && !opening) ? 'problem' : 'dim';
    at.delay.disabled = !value.live;
    if (performance.now() > dragged) {
      at.delay.value = Math.round((value.delay ?? 0) * 1000);
      put(at.late, value.live ? `${at.delay.value} ms` : '');
    }
    put(at.delaytext, value.live ? 'If the beat comes after the drums you hear, move it to the right until both fall together. It is kept for this input.'
      : 'Only for a live input. This sound is played later by the app, which already knows the beats.');
  }
  const forget = () => {
    asked = null;
    at.again.hidden = true;
    if (input) at.input.value = input.input;
  };
  const choose = async (kind, name = '') => {
    await act('choose_sound_input', {input: kind, name});
    at.input.blur();
    at.device.blur();
    forget();
  };
  at.input.onchange = () => {
    const kind = at.input.value;
    if (!input || kind === input.input) return forget();
    if (input.live && kind !== 'started') return void choose(kind);
    asked = kind;
    at.again.hidden = false;
    at.devices.hidden = true;
  };
  at.restart.onclick = () => { if (asked) choose(asked) };
  at.stay.onclick = forget;
  at.device.onchange = () => choose(input.input, at.device.value);
  at.delay.oninput = () => { dragged = performance.now() + 1500; put(at.late, `${at.delay.value} ms`) };
  at.delay.onchange = () => act('set_sound_delay', {seconds: at.delay.value / 1000});

  /* ---- Tap: the moment of the press counts, not the moment the message arrives ---- */
  let taps = Promise.resolve(), count = 0, pressed = -Infinity;
  const tap = moment => {
    count = moment - pressed > 2000 ? 1 : count + 1;
    pressed = moment;
    put(at.tap, count < 4 ? `Tap (${4 - count} more)` : 'Tap');
    setTimeout(() => { if (pressed === moment) put(at.tap, 'Tap') }, 2000);
    const when = showClock(moment);
    taps = taps.then(() => wish({tap: when}));
  };
  at.tap.onpointerdown = event => tap(event.timeStamp);
  at.tap.onclick = event => { if (event.detail === 0) tap(event.timeStamp) };       // a keyboard
  at.auto.onclick = () => wish({auto: true});

  function update({engine}) {
    put(at.place, engine ? engine.calm ? 'waiting for music' : engine.place || 'Room effect' : '');
    at.taps.hidden = !engine?.tap;
    at.auto.hidden = !engine?.tap?.active;
    put(at.how, !engine ? '' : !engine.tap ? 'The tempo is found by itself, 5 seconds before you hear the music.'
      : engine.tap.active ? 'The tempo is tapped by you. Automatic tempo gives it back to the analyser.'
      : 'The tempo is found by itself. If the lines miss the drums, tap along with the music, 4 times or more.');
  }
  turn();
  return {update, close() { going = false; stopLight(); flow.close() }};
}
