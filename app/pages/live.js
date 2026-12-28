/* Live: the light played by hand, on the deck on stage. Choose where, then what: it stays until Back to the show.
   What is chosen here is kept by the engine (core/ByHand.py); only `where` belongs to this screen. */
import {act, now} from '../link.js';
import {make, parts} from '../make.js';
import {preview} from '../preview.js';

const HTML = `
<section class="pn" aria-label="Where"><div class="pv"><span class="tag">Preview Output</span>
    <canvas data-id="light" role="img" aria-label="The light sent to the lamps. Press a strip to choose it"></canvas></div>
  <div class="chips" data-id="zones" role="group" aria-label="Where"></div>
  <div class="r hand"><b class="g" data-id="told"></b><button data-id="hold">Hold this look</button>
    <button data-id="back" class="pri" hidden>Back to the show</button></div></section>
<section class="pn" aria-label="What"><h3>Effect <span class="dim" data-id="where"></span></h3><div class="fx" data-id="effects"></div>
  <div data-id="roomPart"><h3>Room effect <span class="dim">one picture over everything</span></h3><div class="fx" data-id="room"></div></div>
  <h3>Colors <span class="dim">everywhere</span></h3><div class="fx colors" data-id="colors"></div>
  <p class="dim" data-id="own" role="status"></p></section>`;

const ALL = {id: '', name: 'Everything'};
let where = ALL.id;         // kept when the page is left and opened again

export function open(box) {
  box.innerHTML = HTML;
  box.className = 'livepage';
  const at = parts(box);
  let book = null, known = '', reading = false, open = true;

  /* the zones drawn on the Chandelier page; without any, the ones that the app finds by itself (their id has a colon) */
  const drawn = () => book.groups.filter(g => !g.id.includes(':'));
  const zones = () => book ? [{...ALL, strips: book.strips.map(s => s.id)}, ...(drawn().length ? drawn() : book.groups)] : [];
  const strip = () => book?.strips.find(s => s.id === where);
  const chosen = () => zones().find(z => z.id === where) ?? {id: where, name: `Strip ${where}`, strips: strip() ? [where] : []};
  const stop = preview(at.light, undefined, {
    framed: () => where === ALL.id ? [] : chosen().strips,
    pick: id => { where = id === null || id === where ? ALL.id : id; draw() },
  });

  /* The effects, the zones and the colors change on other pages, and an effect may break. */
  async function follow(engine) {
    const version = JSON.stringify([engine.revision, engine.chandelier, Object.keys(engine.broken)]);
    if (version === known || reading) return;
    reading = true;
    const answer = await act('scene_book', {}, true);
    reading = false;
    if (!answer.applied || !open) return;
    known = version;
    book = answer;
    if (!chosen().strips.length) where = ALL.id;
    draw();
  }

  const press = (text, does, data) => make('button', {textContent: text, onclick: does, data});
  function draw() {
    if (!book) return;
    const list = strip() ? [...zones(), chosen()] : zones();
    at.zones.replaceChildren(...list.map(zone => {
      const button = press(zone.name, () => { where = zone.id; draw() }, {zone: zone.id});
      button.setAttribute('aria-pressed', zone.id === where);
      button.classList.toggle('on', zone.id === where);
      return button;
    }));
    at.where.textContent = where === ALL.id ? 'everywhere' : `on ${chosen().name}`;
    at.roomPart.hidden = where !== ALL.id;
    const effects = room => book.effects.filter(e => e.room === room).map(({name, broken}) => {
      const button = press(name, () => act('live_effect', {effect: name, strips: chosen().strips}), {effect: name});
      if (broken) Object.assign(button, {disabled: true, title: 'It broke, and is left out until the engine starts again'});
      return button;
    });
    at.effects.replaceChildren(...effects(false));
    at.room.replaceChildren(...effects(true));
    at.colors.replaceChildren(...[{id: '', name: 'Automatic: the music chooses', colors: ['var(--bl)']}, ...book.color_lists, ...book.app_colors].map(one => {
      const button = press('', () => act('live_colors', {colors: one.id}), {colors: one.id});
      const colors = one.colors.map(color => { const i = make('i'); i.style.background = color; return i });
      button.append(make('span', {className: 'sw'}, ...colors), one.name);
      return button;
    }));
    show(now);
  }

  function show({guard, engine}) {
    box.classList.toggle('off', !guard || guard.blackout || guard.plain || !guard.playing);      // lime = on stage
    at.hold.disabled = at.back.disabled = !engine;
    if (!engine) { at.told.textContent = 'The engine does not answer.'; return }
    const {on, color} = engine.live, mine = new Set(chosen().strips);
    at.told.textContent = on ? 'By hand. It stays until you go back.' : engine.place || 'Room effect';
    at.hold.hidden = on;
    at.back.hidden = !on;
    const plays = new Set(engine.playing.filter(p => p.strips.some(id => mine.has(id))).map(p => p.effect));
    for (const button of [...at.effects.children, ...at.room.children]) button.setAttribute('aria-pressed', plays.has(button.dataset.effect));
    const own = engine.playing.map(p => p.effect).filter(name => book?.effects.find(e => e.name === name)?.tags.includes('color:own-hue'));
    const text = own.length ? `The colors above do not change ${own.join(', ')}: ${own.length > 1 ? 'they have their' : 'it has its'} own.` : '';
    if (at.own.textContent !== text) at.own.textContent = text;        // read aloud once
    for (const button of at.colors.children) button.setAttribute('aria-pressed', button.dataset.colors === color);
  }

  at.hold.onclick = () => act('live_hold');
  at.back.onclick = () => act('live_back');
  return {
    update(state) { if (state.engine) follow(state.engine); show(state) },
    close() { open = false; stop() },
  };
}
