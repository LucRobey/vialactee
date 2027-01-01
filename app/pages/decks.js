/* Deck A, Deck B, and the crossfader between them. Used by the Scene List. */
import {act} from '../link.js';
import {lastValue, make, parts} from '../make.js';
import {preview, deckLight} from '../preview.js';
import {sceneButtons} from './scene_buttons.js';

/* Every day: four choices. Another one, asked for elsewhere, is shown by its name. */
export const FADES = [['smooth', 'Smooth'], ['soft', 'Any soft one'], ['any', 'Any, sharp ones too'], ['cut', 'Cut']];
export function fadeChoice(select, value) {
  if (![...select.options].some(option => option.value === value)) {
    const known = FADES.some(([key]) => key === value) ? FADES : [...FADES, [value, value.replaceAll('_', ' ')]];
    select.replaceChildren(...known.map(([key, text]) => make('option', {value: key, textContent: text})));
  }
  if (document.activeElement !== select) select.value = value;
}

const DECK = name => `
<div class="pv"><span class="tag">Deck ${name} <i data-id="badge"></i></span>
  <canvas data-id="light" role="img" aria-label="The light prepared on Deck ${name}"></canvas></div>
<div class="r"><b class="g nm" data-id="scene"></b><button data-id="edit" hidden>Edit</button><button data-id="look">New look</button></div>
<div class="st sim" data-id="list" aria-label="Scenes for Deck ${name}"></div>
<h3>Playing on Deck ${name}</h3><div class="fxl" data-id="playing"></div>`;

export function openDeck(box, name) {
  box.innerHTML = DECK(name);
  const at = parts(box), stop = preview(at.light, deckLight(name));
  const show = sceneButtons(at.list, scene => act('deck_load', {deck: name, scene}));
  at.look.onclick = () => act('deck_new_look', {deck: name});
  let playing = '', id = '';
  at.edit.onclick = () => { location.hash = `builder/${id}` };

  function update({engine}) {
    at.look.disabled = !engine || engine.desk.decks[name].by_hand;
    for (const button of at.list.children) button.disabled = !engine;
    if (!engine) return;
    const {desk} = engine, deck = desk.decks[name], live = desk.live === name;
    box.classList.toggle('live', live);
    at.badge.textContent = live ? 'On stage' : 'Next';
    at.badge.className = live ? 'live' : '';
    at.look.title = live ? 'The engine draws other effects, from the next beat' : 'The engine draws other effects here. No lamp changes';
    at.scene.textContent = deck.scene || (deck.by_hand ? 'By hand' : 'Room effect');
    id = engine.scenes.find(scene => scene.name === deck.scene)?.id ?? '';
    at.edit.hidden = !id.startsWith('s-');       // the scenes of the app cannot be changed
    show(engine.places, deck.scene, desk.decks[name === 'A' ? 'B' : 'A'].scene);
    if (playing !== JSON.stringify(deck.playing)) {
      playing = JSON.stringify(deck.playing);
      at.playing.replaceChildren(...deck.playing.map(({effect, strips}) => make('div', {}, make('b', {textContent: effect}),
        make('span', {className: 'dim', textContent: deck.playing.length === 1 ? 'on every strip' : `on ${strips} ${strips === 1 ? 'strip' : 'strips'}`}))));
    }
  }
  return {update, close: stop};
}

const FADER = `
<div class="r"><button data-id="left" title="Fade to Deck A" aria-label="Fade to Deck A">◀ A</button>
  <input class="g" type="range" min="0" max="1" step="0.005" data-id="fader" aria-label="Crossfader, from Deck A to Deck B">
  <button data-id="right" title="Fade to Deck B" aria-label="Fade to Deck B">B ▶</button></div>
<div class="r"><button class="g pri" data-id="auto" title="Bring the other deck on stage">Auto Fade</button></div>
<div class="r"><select class="g" data-id="kind" title="How the other deck comes in" aria-label="Fade type"></select>
  <span>in</span><input type="number" min="0" max="60" step="0.1" data-id="time" aria-label="Fade time, in seconds"><span>s</span></div>`;

export function openFader(box) {
  box.innerHTML = FADER;
  const at = parts(box), send = lastValue(position => act('deck_position', {position}));
  let sliding = 0;
  at.fader.oninput = () => { sliding = performance.now() + 1000; send(+at.fader.value) };
  at.left.onclick = () => act('deck_fade', {deck: 'A'});
  at.right.onclick = () => act('deck_fade', {deck: 'B'});
  at.auto.onclick = () => act('deck_fade');
  at.kind.onchange = () => act('desk_set', {fade: at.kind.value});
  at.time.onchange = () => { if (at.time.value !== '') act('desk_set', {time: +at.time.value}) };

  return {update({engine}) {
    for (const part of Object.values(at)) part.disabled = !engine;
    if (!engine) return;
    const {desk} = engine;
    if (performance.now() > sliding) at.fader.value = desk.position;
    fadeChoice(at.kind, desk.fade);
    at.time.disabled = desk.fade === 'cut';
    if (document.activeElement !== at.time) at.time.value = desk.time;
    at.auto.textContent = `Auto Fade to Deck ${desk.live === 'A' ? 'B' : 'A'}`;
  }, close() {}};
}
