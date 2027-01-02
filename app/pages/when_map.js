/* The map of the pages Effects and Transitions: each one sits in the music where it comes up most.
   A change is saved at once, and the next look already counts with it (core/WhenBook.py). */
import {act, ask, now} from '../link.js';
import {play} from '../film.js';
import {COLUMNS, MOMENTS, ROWS, boxOf, hole, same, sentence} from '../when.js';
import {button, dim, el, fill} from './builder_parts.js';

const MUSICS = [['rock and roll', 'Rock'], ['pop', 'Pop or other'], ['electro', 'Electronic']];
const ENERGIES = [[-1, 'Calm'], [0, 'Normal'], [1, 'Strong']];
const SWITCHED_OFF = 'The style and the energy of the music do not count now: they were switched off in the test window, with the key S.';
const trying = {on: false, style: 'electro', moment: 1};
const past = {effects: [], transitions: []};         // what Undo takes back, until the page is loaded again
export const share = part => part < .01 ? 'under 1 %' : `${Math.round(100 * part)} %`;

/** `kind`: effects or transitions. `items()`: [{name, when}] of the book. `groups`: [[key, words, test]] when they are in
    two maps. `about(item)`: {text, now(engine), more}, `more` being what is under the two settings. */
export function openMap(box, {kind, what, items, groups = [], start, about, title = name => name}) {
  const coming = new Map();            // places that the engine has not confirmed yet
  const place = item => coming.get(item.name) ?? item.when;
  const find = name => items().find(item => item.name === name);
  let one = (find(start) ?? items()[0]).name, side = groups.find(([, , test]) => test(find(one))), shares = null, asked = 0, more = null;
  const shown = () => items().filter(item => !side || side[2](item));

  /* ---- the map ---- */
  const thumbs = new Map(), cells = new Map(), grid = el('div.wgrid', {}, el('span'), COLUMNS.map(text => el('span.wcol', {}, text)));
  for (const [moment, text] of ROWS) grid.append(el('span.wrow', {}, text), ...COLUMNS.map((_, i) => {
    const cell = el('div.wcell');
    cell.dataset.cell = `${i - 2},${moment}`;
    cells.set(cell.dataset.cell, cell);
    return cell;
  }));
  const thumb = name => {
    if (!thumbs.has(name)) {
      const film = el('canvas', {'aria-hidden': 'true'}), part = el('b.wpc');
      film.dataset.film = name;
      const e = el('button.wth', {type: 'button', onclick: () => { choose(name); if (stacked()) panel.scrollIntoView({block: 'start', behavior: 'smooth'}) },
        onpointerdown: event => drag(event, name)}, film, title(name), part);
      thumbs.set(name, {e, film, part});
    }
    return thumbs.get(name);
  };
  const stacked = () => panel.offsetTop > map.offsetTop + 50;
  function layout() {
    const mine = shown(), places = mine.map(place), focus = document.activeElement, top = shares && Math.max(...mine.map(item => shares[item.name] ?? 0));
    for (const [key, cell] of cells) {
      const [x, y] = key.split(',').map(Number), here = mine.filter(item => boxOf(place(item)) === key);
      const empty = here.length ? '' : hole(x, y, places, what);
      cell.replaceChildren(...here.map(item => {
        const {e, film, part} = thumb(item.name), value = shares?.[item.name];
        e.classList.toggle('sel', item.name === one);
        e.setAttribute('aria-pressed', item.name === one);
        e.title = about(item).text;
        film.style.opacity = value === undefined ? 1 : .3 + .7 * Math.sqrt(value / top);
        part.textContent = value === undefined ? '' : share(value);
        return e;
      }), ...(empty ? [el('span.dim', {}, empty)] : []));
    }
    if (focus !== document.activeElement && grid.contains(focus)) focus.focus({preventScroll: true});
    films.all();
  }

  /* ---- drag with the mouse or a pen; a finger scrolls, and uses the two settings ---- */
  const ghost = el('div.wghost', {'aria-hidden': 'true', hidden: true});
  let stopDrag = () => {};
  function drag(down, name) {
    if (down.pointerType === 'touch' || down.button) return;
    let on = false;
    const under = event => document.elementFromPoint(event.clientX, event.clientY)?.closest('[data-cell]');
    const mark = cell => cells.forEach(c => c.classList.toggle('over', c === cell));
    const move = event => {
      if (!on && Math.hypot(event.clientX - down.clientX, event.clientY - down.clientY) < 6) return;
      on = true;
      ghost.textContent = title(name);
      ghost.hidden = false;
      ghost.style.transform = `translate(${event.clientX + 10}px,${event.clientY + 10}px)`;
      mark(under(event));
    };
    const end = event => {
      stopDrag();
      const cell = on && event.type === 'pointerup' ? under(event) : null;
      if (!cell) return;
      const [style, moment] = cell.dataset.cell.split(',').map(Number);
      choose(name);
      moveTo(name, {...place(find(name)), style, moment});
    };
    stopDrag = () => {
      removeEventListener('pointermove', move);
      for (const type of ['pointerup', 'pointercancel']) removeEventListener(type, end);
      ghost.hidden = true;
      mark(null);
      stopDrag = () => {};
    };
    addEventListener('pointermove', move);
    for (const type of ['pointerup', 'pointercancel']) addEventListener(type, end);
  }

  /* ---- a change ---- */
  async function moveTo(name, next, back = false) {
    const before = place(find(name));
    if (same(before, next)) return;
    if (!back) past[kind].push({name, before});
    coming.set(name, next);
    show();
    const answer = await act('when_set', {kind, name, place: next});
    if (answer.applied) find(name).when = answer.place;
    else if (!back) past[kind].pop();
    if (coming.get(name) === next) coming.delete(name);
    if (closed) return;
    show();
    count();
  }
  const undo = button('Undo', () => {
    const {name, before} = past[kind].pop();
    if (!find(name)) return show();
    choose(name);
    return moveTo(name, before, true);
  });

  /* ---- what would come up ---- */
  const music = el('div.wtry');
  const choices = (list, key) => list.map(([value, text]) => button(text, () => { trying[key] = value; tryIt() },
    {'aria-pressed': trying[key] === value}, trying[key] === value ? '.on' : ''));
  const tries = button('What would come up?', () => { trying.on = !trying.on; tryIt() }, {'aria-expanded': false});
  function tryIt() {
    tries.classList.toggle('on', trying.on);
    tries.setAttribute('aria-expanded', trying.on);
    music.hidden = !trying.on;
    fill(music, el('span', {}, 'With'), choices(MUSICS, 'style'), el('span', {}, 'and'), choices(ENERGIES, 'moment'), dim('The bright ones come up most.'));
    if (trying.on) count(); else { shares = null; layout() }
  }
  async function count() {
    if (!trying.on) return;
    const number = ++asked, answer = await ask('when_chances', {style: trying.style, moment: trying.moment});
    if (closed || number !== asked || !trying.on) return;
    shares = answer?.[kind] ?? null;
    layout();
  }

  /* ---- the one chosen ---- */
  const panel = el('section.pn.wone', {'aria-label': 'The one chosen'});
  const style = el('input', {type: 'range', min: -2, max: 2, step: 1, 'aria-label': 'Style of the music', oninput: () => moveTo(one, {...place(find(one)), style: +style.value})});
  const moments = el('div.wmom', {role: 'group', 'aria-label': 'Energy of the moment'}), says = el('p'), state = el('span');
  function choose(name) {
    if (name === one && panel.childElementCount) return;
    one = name;
    history.replaceState(null, '', `#builder/${kind}/${encodeURIComponent(name)}`);
    openOne();
    show();
  }
  function openOne() {
    const item = find(one), {text, extra} = about(item), film = el('canvas', {role: 'img', 'aria-label': `What ${title(one)} looks like`});
    film.dataset.film = one;
    more?.close?.();
    more = extra?.(next => moveTo(one, next)) ?? null;
    fill(panel, el('div.pv.wfilm', {}, film), el('div.r.wrap', {}, el('b.nm', {}, title(one)), state), el('p.dim', {}, text),
      el('div.wwhen', {}, el('h3', {}, 'When it comes up'), el('span', {}, 'Style of the music'), style,
        el('div.wends', {'aria-hidden': 'true'}, el('span', {}, 'Rock'), el('span', {}, 'Any'), el('span', {}, 'Electronic')),
        el('span', {}, 'Energy of the moment'), moments, says), more?.content ?? null);
    style.setAttribute('aria-valuetext', '');
    update(now);
  }
  function showOne() {
    const at = place(find(one));
    style.value = at.style;
    style.setAttribute('aria-valuetext', COLUMNS[Math.round(at.style) + 2]);
    fill(moments, MOMENTS.map(([value, text]) => button(text, () => moveTo(one, {...place(find(one)), moment: value}), {'aria-pressed': value === at.moment}, value === at.moment ? '.on' : '')));
    says.textContent = sentence(at);
    more?.place?.(at);
  }

  /* ---- the page ---- */
  const sides = el('div.wsides');
  function show() {
    fill(sides, groups.map(group => button(`${group[1]} (${items().filter(group[2]).length})`, () => {
      side = group;
      choose(shown()[0].name);
    }, {'aria-pressed': group === side}, group === side ? '.on' : '')));
    undo.hidden = !past[kind].length;
    layout();
    showOne();
  }
  const off = el('p.wt', {hidden: true}, SWITCHED_OFF);
  const map = el('section.pn.wmap', {'aria-label': 'Map'}, el('div.r.wrap', {}, groups.length ? sides : null,
    dim(groups.length ? 'Each one sits where it comes up most.' : 'The same map, for the changes between two looks.'), el('span.g'), undo, tries), music, off,
  el('div.wscroll', {}, grid),
  el('p.dim', {}, 'Drag one to another box, or choose it and use its two settings. The middle box fits any music. Everything can still come up at any time, only more or less often.'));
  let closed = false;
  box.append(el('div.wpage', {}, map, panel), ghost);
  const films = play(box, kind);
  function update({engine}) {
    off.hidden = engine?.hears?.counts !== false;
    const text = about(find(one)).now?.(engine) ?? '';
    state.className = text.startsWith('on') ? 'live_' : 'dim';
    state.textContent = text;
    more?.update?.({engine});
  }
  openOne();
  show();
  tryIt();
  return {
    update,
    refresh() {         // another screen changed something
      if (!find(one)) one = items()[0].name;
      show();
      more?.refresh?.();
      count();
    },
    close() { closed = true; stopDrag(); films.close(); more?.close?.() },
  };
}
