/* The audio input (core/SoundInput.py): what is in use, whether music arrives, and the other choices. */
import {act, ask, say, showClock} from '../link.js';
import {make, parts} from '../make.js';
import {COLUMNS, INPUTS, arrival, inputName} from '../sound.js';
import {sign} from './devices.js';

const EVERY = 125;          // AXIOM-04: at most 10 questions a second
const SHOWN = 10;           // seconds of loudness in the picture
const LATE = 0.3;           // it is drawn a little late, so that it moves evenly
const ABOUT = {computer: 'Spotify, a browser, any player', aux: 'A cable in the line-in socket', usb: 'A mixer or a sound card on a USB cable'};
const NO_LIBRARY = 'Not possible on this computer: PyAudioWPatch is not installed';
const FOUND = {computer: 'The one Windows uses', aux: 'Found by itself', usb: 'Found by itself'};

const HTML = `
<h2>Audio input</h2><p class="now" data-id="now">…</p><p class="sg" data-id="says" role="status"></p>
<div class="meter"><canvas data-id="wave" role="img" aria-label="Loudness of the last seconds"></canvas></div>
<h3>Where the music comes from</h3><div class="pickl" data-id="inputs" role="group" aria-label="Where the music comes from"></div>
<div class="save" data-id="again" hidden><p>To change to this sound, the engine starts again. The lamps show plain light for about 6 seconds.</p>
  <div class="r"><button class="pri" data-id="restart">Change now</button><button data-id="stay">Keep the sound of now</button></div></div>
<label class="f" data-id="devices"><span>Device</span><select data-id="device"></select></label>`;

export function openInput(box) {
  box.innerHTML = HTML;
  const at = parts(box), pen = at.wave.getContext('2d');
  let going = true, run = null, number = 0, input = null, asked = null, drawn = '', lost = 0, loud = [];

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
    if (heard.run !== run) loud = [];           // the engine started again
    ({run, number} = heard);
    lost = 0;
    const [t, level] = [COLUMNS.indexOf('t'), COLUMNS.indexOf('loudness')];
    loud.push(...heard.pictures.map(values => [values[t], heard.heard ? values[level] ?? 0 : 0]));
    input = heard.input;
    at.now.textContent = input ? inputName(input) : 'Not known';
    sign(at.says, ...arrival(heard));
    showChoices();
  }
  function nothing() {
    lost ||= performance.now();
    if (performance.now() - lost < 1000) return;         // one late answer is not a problem
    [run, input, loud] = [null, null, []];
    at.now.textContent = 'Not known';
    sign(at.says, ...arrival(null));
    showChoices();
  }

  function showChoices() {
    const wanted = JSON.stringify([input && [input.input, input.start, input.computer, input.live, input.name, input.names], asked]);
    if (wanted === drawn) return;
    drawn = wanted;
    const held = document.activeElement?.dataset.input;
    const kinds = {...INPUTS, ...(input?.start ? {started: input.start} : {})};
    at.inputs.replaceChildren(...Object.entries(kinds).map(([kind, name]) => {
      const absent = kind === 'computer' && input && !input.computer, on = (asked || input?.input) === kind;
      const button = make('button', {disabled: !input || absent, className: on ? 'on' : '', data: {input: kind}, onclick: () => pick(kind)},
        make('b', {textContent: name}), make('span', {textContent: absent ? NO_LIBRARY : ABOUT[kind] || 'What the program was started with'}));
      button.setAttribute('aria-pressed', on);
      return button;
    }));
    if (held) at.inputs.querySelector(`[data-input=${held}]`)?.focus();
    at.again.hidden = !asked;
    at.devices.hidden = !input?.live || !!asked;
    if (at.devices.hidden || document.activeElement === at.device) return;
    const names = input.name && !input.names.includes(input.name) ? [input.name, ...input.names] : input.names;
    at.device.replaceChildren(...['', ...names].map(name => new Option(name.replace(' [Loopback]', '') || FOUND[input.input], name)));
    at.device.value = input.name;
  }
  function pick(kind) {
    asked = kind !== input.input && (!input.live || kind === 'started') ? kind : null;      // the engine must start again for it
    if (asked || kind === input.input) showChoices();
    else choose(kind);
  }
  async function choose(kind, name = '') {
    const done = await act('choose_sound_input', {input: kind, name});
    asked = null;
    drawn = '';
    if (done.applied) say(`The app listens to: ${name.replace(' [Loopback]', '') || INPUTS[kind] || input?.start}.`);
  }
  at.restart.onclick = () => choose(asked);
  at.stay.onclick = () => { asked = null; showChoices() };
  at.device.onchange = () => { at.device.blur(); choose(input.input, at.device.value) };

  /* The loudness moves from right to left. Old on the left, now on the right. */
  function draw() {
    if (!going) return;
    const sharp = Math.min(2, devicePixelRatio || 1), wide = at.wave.clientWidth, high = at.wave.clientHeight;
    if (at.wave.width !== Math.round(wide * sharp)) at.wave.width = Math.round(wide * sharp);
    if (at.wave.height !== Math.round(high * sharp)) at.wave.height = Math.round(high * sharp);
    pen.setTransform(sharp, 0, 0, sharp, 0, 0);
    pen.clearRect(0, 0, wide, high);
    pen.fillStyle = '#f1f1ee';
    if (loud.length) {
      const end = showClock(performance.now()) - LATE, step = SHOWN / Math.max(1, Math.floor(wide / 5)), bars = new Map();
      loud = loud.filter(([t]) => t > end - SHOWN - 1);
      for (const [t, level] of loud) if (t <= end) bars.set(Math.floor(t / step), Math.max(bars.get(Math.floor(t / step)) || 0, level));
      for (const [bar, level] of bars) {
        const x = wide - (end - bar * step) / SHOWN * wide, tall = Math.max(2, Math.min(1, level) * (high - 20));
        pen.globalAlpha = Math.max(0, Math.min(1, .35 + .65 * x / wide));
        pen.fillRect(x, (high - tall) / 2, 3, tall);
      }
      pen.globalAlpha = 1;
    }
    requestAnimationFrame(draw);
  }
  turn();
  draw();
  return {close() { going = false }};
}
