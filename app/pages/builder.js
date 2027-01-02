/* Create: the scenes with their combinations, the effects, the transitions and the colors.
   #builder is the list of scenes. #builder/new and #builder/<id> open the editor of a scene or a combination. */
import {act, now} from '../link.js';
import * as combinations from './builder_combinations.js';
import * as colors from './builder_colors.js';
import * as effects from './builder_effects.js';
import * as transitions from './builder_transitions.js';
import * as editor from './builder_scene.js';
import {book, button, count, deep, dim, draftOf, dropDraft, el, fill, freeName, go, isChanged, loadBook, row, scene as inWords,
  setDraft, swatch, twice, colorLists} from './builder_parts.js';

const LISTS = {'': 'Scenes', combinations: 'Combinations'};       // the two lists of the page Scenes

function tabPage(where) {
  if (where === 'new' || where.startsWith('s-')) return editor;
  if (where.startsWith('c-')) return combinations.editor;
  return {combinations, effects, transitions, colors}[where] ?? {open: list};
}

export function open(box) {
  const [, where = '', ...rest] = location.hash.slice(1).split('/').map(decodeURIComponent);
  const page = tabPage(where);
  let inside = null, closed = false, loading = false;
  const body = el('div');
  const depth = button('Deep settings', () => { deep.on = !deep.on; draw() }, {}, '.deep');
  const lists = where in LISTS ? Object.entries(LISTS).map(([key, title]) =>
    button(title, () => go(key), {'aria-current': key === where ? 'page' : null}, key === where ? '.on' : '')) : [];
  box.className = 'builder';
  box.append(el(page.openMap ? 'section' : 'section.pn', {'aria-label': 'Create'},
    lists.length || page.hasDepth ? el('div.r.tabline', {}, ...lists, el('span.g'), depth) : null, body));

  function draw() {
    if (closed) return;
    depth.classList.toggle('on', deep.on);
    depth.setAttribute('aria-pressed', deep.on);
    depth.hidden = !page.hasDepth;
    inside?.close?.();
    body.replaceChildren();
    inside = page.open(body, {where, rest, redraw: draw, reload}) || {};
    inside.update?.(now);
  }
  async function reload() {
    if (loading) return;
    loading = true;
    const had = book?.revision, good = await loadBook();
    loading = false;
    if (closed) return;
    if (good) { if (had !== book.revision || !inside) (inside?.refresh ?? draw)() }
    else if (!book) fill(body, el('p', {}, 'The scenes cannot be read now: the engine does not answer.'), button('Try again', reload));
  }
  function update(state) {
    // Another screen saved something, or the engine came back.
    if (state.engine && !loading && book?.revision !== state.engine.revision) reload();
    inside?.update?.(state);
  }
  if (book) draw();
  reload();
  return {update, close() { closed = true; inside?.close?.() }};
}

/* ---- the list of scenes ---- */
export function newScene(shape, name) {
  setDraft('new', {...structuredClone(shape), id: '', version: 0, name: freeName(name, [...book.scenes, ...book.app_places])});
  go('new');
}

function list(box, {redraw, reload}) {
  const cards = new Map();
  const card = s => {
    const locked = s.zones.filter(z => z.lock).length;
    const kind = locked === s.zones.length ? 'fixed' : locked ? `automatic, ${locked} locked` : 'automatic';
    const lists = colorLists().filter(c => s.colors.includes(c.id));
    const stage = el('span.live_', {hidden: true}, 'on stage');
    const remove = twice('Delete', 'Delete for good?', async () => {
      if ((await act('scene_delete', {id: s.id})).applied) { dropDraft(s.id); reload() }
    }, {'aria-label': `Delete ${s.name}`}, '.mini');
    remove.className = 'mini';
    const e = el('div.ch', {}, el('button', {type: 'button', key: s.id, onclick: () => go(s.id)}, el('b', {}, s.name), dim(inWords(s)),
      lists.length ? el('span.sws', {}, lists.slice(0, 4).map(c => swatch(c.colors))) : null),
    row(el('span.lbl', {}, kind), stage, isChanged(s.id) ? el('span.wt', {}, 'not saved yet') : null, el('span.g'),
      button('Duplicate', () => newScene(draftOf(s.id) ?? s, `${s.name} copy`), {'aria-label': `Duplicate ${s.name}`}, '.mini'), remove));
    cards.set(s.id, {e, stage, remove});
    return e;
  };
  const unsaved = draftOf('new');
  box.append(
    row(button('+ Build a new scene', () => unsaved ? go('new') : newScene(book.blank, 'New scene'), {}, '.pri.big'),
      dim(book.scenes.length ? `${count(book.scenes.length, 'scene')}. Click one to change it.` : 'You have no scene of your own yet.')),
    unsaved ? row(el('span.wt', {}, `${unsaved.name} is not saved yet.`), button('Go on with it', () => go('new')),
      twice('Throw it away', 'Throw it away?', () => { dropDraft('new'); redraw() })) : '',
    el('div.chs', {}, book.scenes.map(card)),
    el('h3', {}, 'They come with the app'),
    el('p.dim', {}, 'They cannot be changed. Copy one to start from it.'),
    el('div.chips', {}, book.app_places.filter(p => p.copy).map(p => button(`Copy ${p.name}`, () => newScene(p.copy, p.copy.name)))));
  return {
    update({engine}) {
      for (const [id, {e, stage, remove}] of cards) {
        const on = engine?.scene === id;
        e.classList.toggle('pick', on);
        stage.hidden = !on;
        remove.hidden = on;
      }
    },
  };
}
