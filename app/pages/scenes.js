/* Scene List: Deck A, the light that is sent, Deck B, and the Cue Lists. On a phone the scenes come once,
   and a tap brings one on stage. */
import {act, now, showClock, wish} from '../link.js';
import {parts} from '../make.js';
import {preview} from '../preview.js';
import {inWords} from '../when.js';
import {openCueEditor, openCuePanel} from './cues.js';
import {openDeck, openFader} from './decks.js';
import {sceneButtons} from './scene_buttons.js';

const HTML = `
<section class="pn deck" data-id="A" aria-label="Deck A"></section>
<div class="mid">
  <section class="pn" aria-label="Output"><div class="logo">VIALACTÉE</div>
    <div class="pv"><span class="tag">Preview Output</span><canvas data-id="light" role="img" aria-label="The light sent to the lamps"></canvas></div>
    <div data-id="fader"></div>
    <div class="signs"><a href="#devices" data-id="sound"></a><a href="#devices" data-id="lamps"></a></div>
    <p class="hears">Hears: <b data-id="hears"></b></p></section>
  <section class="pn" aria-label="Cue List" data-id="cues"></section>
  <section class="pn touch" aria-label="Scenes"><div class="r"><b class="g nm" data-id="name"></b><button data-id="edit" hidden>Edit</button><button data-id="look">New look</button></div>
    <div class="st sim" data-id="list"></div>
    <div class="r"><button data-id="new">+ Build a new scene</button></div></section>
  <section class="pn" aria-label="Tempo"><div class="r"><b>Tempo</b><span class="bpm num" data-id="bpm"></span><span>BPM</span><span class="g"></span><span class="dim" data-id="how"></span></div>
    <div class="r" data-id="taps"><button class="g" id="tap" data-id="tap">Tap</button><button data-id="auto">Automatic tempo</button></div></section>
</div>
<section class="pn deck" data-id="B" aria-label="Deck B"></section>`;

export function open(box) {
  let view;
  function show(next) {
    view?.close();
    box.className = next === decks ? 'scenes' : '';
    view = next();
    view.update(now);
  }
  const decks = () => openDecks(box, list => show(() => openCueEditor(box, list, () => show(decks))));
  show(decks);
  return {update: state => view.update(state), close: () => view.close()};
}

function openDecks(box, edit) {
  box.innerHTML = HTML;
  const at = parts(box), stop = preview(at.light);
  const others = [openDeck(at.A, 'A'), openFader(at.fader), openCuePanel(at.cues, edit), openDeck(at.B, 'B')];
  const show = sceneButtons(at.list, scene => wish({place: scene}));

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

  function update(state) {
    const {guard, engine, lost} = state;
    if (!guard) return;
    others.forEach(part => part.update(state));
    box.classList.toggle('off', guard.blackout || guard.plain || !guard.playing);   // lime = on stage
    sign(at.sound, engine ? engine.sound : null, 'Sound heard', 'No sound', 'Sound unknown');
    if (guard.simulated && !lost) sign(at.lamps, null, '', '', 'Simulated lamps');
    else sign(at.lamps, lost ? null : guard.lamps, 'Lamps answering', 'Lamps not answering', 'Lamps unknown');
    at.look.disabled = !engine || engine.live.on;
    at.hears.textContent = engine ? inWords(engine.hears) : 'not known';
    at.bpm.textContent = engine?.sound ? Math.round(engine.bpm) : '–';
    if (!engine) return;
    at.name.textContent = engine.place || (engine.live.on ? 'By hand' : 'Room effect');
    show(engine.places, engine.place);
    at.edit.hidden = !engine.scene?.startsWith('s-');     // the scenes of the app cannot be changed
    at.taps.hidden = !engine.tap;
    at.auto.hidden = !engine.tap?.active;
    at.how.textContent = engine.tap?.active ? 'tapped by you' : '';
  }
  return {update, close: () => { stop(); others.forEach(part => part.close()) }};
}
