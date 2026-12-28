/* Scene List: what plays, the real light, and the scenes to start. */
import {act, now, showClock, wish} from '../link.js';
import {preview} from '../preview.js';

const HTML = `
<section class="pn" aria-label="Scenes">
  <div class="r"><b class="g nm" data-id="name"></b><button data-id="edit" hidden>Edit</button><button data-id="look" title="The engine draws other effects, from the next beat">New look</button></div>
  <div class="st sim" data-id="list"></div>
  <div class="r"><button data-id="new">+ Build a new scene</button></div>
</section>
<div class="mid">
  <section class="pn" aria-label="Output"><div class="logo">VIALACTÉE</div>
    <div class="pv"><span class="tag">Preview Output</span><canvas data-id="light" role="img" aria-label="The light sent to the lamps"></canvas></div>
    <div class="signs"><span data-id="sound"></span><span data-id="lamps"></span></div></section>
  <section class="pn" aria-label="Tempo"><div class="r"><b>Tempo</b><span class="bpm num" data-id="bpm"></span><span>BPM</span><span class="g"></span><span class="dim" data-id="how"></span></div>
    <div class="r" data-id="taps"><button class="g" id="tap" data-id="tap">Tap</button><button data-id="auto">Automatic tempo</button></div></section>
</div>
<section class="pn" aria-label="Playing now"><h3>Playing now</h3><div class="fxl" data-id="playing"></div></section>`;

export function open(box) {
  box.className = 'scenes';
  box.innerHTML = HTML;
  const at = Object.fromEntries([...box.querySelectorAll('[data-id]')].map(e => [e.dataset.id, e]));
  const stop = preview(at.light);

  at.look.onclick = () => act('new_look');
  at.edit.onclick = () => { location.hash = `builder/${now.engine.scene}` };
  at.new.onclick = () => { location.hash = 'builder/new' };
  at.auto.onclick = () => wish({auto: true});
  /* the moment of the press counts, not the moment the message arrives */
  let taps = Promise.resolve(), count = 0, last = -Infinity;
  const tap = moment => {
    count = moment - last > 2000 ? 1 : count + 1;
    last = moment;
    at.tap.textContent = count < 4 ? `Tap (${4 - count} more)` : 'Tap';
    setTimeout(() => { if (last === moment) at.tap.textContent = 'Tap' }, 2000);
    const when = showClock(moment);
    taps = taps.then(() => wish({tap: when}));
  };
  at.tap.onpointerdown = event => tap(event.timeStamp);
  at.tap.onclick = event => { if (event.detail === 0) tap(event.timeStamp) };       // a keyboard

  const sign = (e, value, yes, no, unknown) => {
    e.textContent = value === true ? yes : value === false ? no : unknown;
    e.className = value === true ? '' : value === false ? 'bad' : 'unknown';
  };
  let names = '', effects = '';

  function update({guard, engine, lost}) {
    if (!guard) return;
    box.classList.toggle('off', guard.blackout || guard.plain || !guard.playing);   // lime = on stage
    sign(at.sound, engine ? engine.sound : null, 'Sound heard', 'No sound', 'Sound unknown');
    sign(at.lamps, lost ? null : guard.lamps, 'Lamps answering', 'Lamps not answering', 'Lamps unknown');
    at.look.disabled = !engine;
    at.bpm.textContent = engine?.sound ? Math.round(engine.bpm) : '–';
    if (!engine) return;
    at.name.textContent = engine.place || 'Room effect';
    at.edit.hidden = !engine.scene?.startsWith('s-');     // the scenes of the app cannot be changed
    if (names !== JSON.stringify(engine.places)) {
      names = JSON.stringify(engine.places);
      at.list.replaceChildren(...engine.places.map(name => {
        const button = document.createElement('button');
        button.textContent = name;
        button.onclick = () => wish({place: name});
        return button;
      }));
    }
    [...at.list.children].forEach((button, i) =>
      button.setAttribute('aria-pressed', engine.places[i] === engine.place));
    at.taps.hidden = !engine.tap;
    at.auto.hidden = !engine.tap?.active;
    at.how.textContent = engine.tap?.active ? 'tapped by you' : '';
    if (effects !== JSON.stringify(engine.playing)) {
      effects = JSON.stringify(engine.playing);
      at.playing.replaceChildren(...engine.playing.map(({effect, strips}) => {
        const line = document.createElement('div'), name = document.createElement('b'), where = document.createElement('span');
        name.textContent = effect;
        where.textContent = engine.playing.length === 1 ? 'on every strip' : `on ${strips.length} ${strips.length === 1 ? 'strip' : 'strips'}`;
        where.className = 'dim';
        line.append(name, where);
        return line;
      }));
    }
  }
  return {update, close: stop};
}
