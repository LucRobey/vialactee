/* What the pages of the Scene Builder share: the book they show, the drafts, and the small pieces of a page.
   Every text goes through textContent, because names are written by a person. */
import {act, read} from '../link.js';

/** el('button.mini', {onclick}, 'text', child): an element. `key` keeps the focus when its box is filled again. */
export function el(what, props = {}, ...children) {
  const [tag, ...classes] = what.split('.'), e = document.createElement(tag || 'div');
  if (classes.length) e.className = classes.join(' ');
  for (const [name, value] of Object.entries(props)) {
    if (value === undefined || value === null) continue;
    if (name === 'key') e.dataset.key = value;
    else if (name in e && name !== 'list') e[name] = value;
    else e.setAttribute(name, value);
  }
  e.append(...children.flat().filter(c => c !== null && c !== undefined && c !== false && c !== ''));
  return e;
}
export function fill(box, ...children) {
  const key = box.contains(document.activeElement) ? document.activeElement.dataset.key : null;
  box.replaceChildren(...children.flat().filter(Boolean));
  if (key) box.querySelector(`[data-key="${CSS.escape(key)}"]`)?.focus({preventScroll: true});
}
export const button = (text, onclick, props = {}, kind = '') => el('button' + kind, {type: 'button', onclick, key: text, ...props}, text);
export const row = (...children) => el('div.r.wrap', {}, ...children);
export const dim = text => el('span.dim', {}, text);
export const panel = (title, right, ...children) =>
  [el('header', {}, el('h3', {}, title), right ? dim(right) : null), ...children];
export const check = (text, checked, onchange, props = {}) =>
  el('label.ck', {}, el('input', {type: 'checkbox', checked, key: text, onchange: e => onchange(e.target.checked), ...props}), text);
/** options: [value, text] or [value, text, group] */
export function select(options, value, onchange, props = {}) {
  const e = el('select', {onchange: () => onchange(e.value), ...props});
  let group = null;
  for (const [v, text, inside] of options) {
    if (inside && group?.label !== inside) e.append(group = el('optgroup', {label: inside}));
    (inside ? group : e).append(el('option', {value: v}, text));
  }
  if (value !== undefined && !options.some(o => o[0] === value)) e.append(el('option', {value}, 'Gone: choose another'));
  e.value = value;
  return e;
}
/** `moving` follows the finger; `done` is called when it is released. */
export function slider(text, {min, max, step = 1, value, show = v => String(v), moving = () => {}, done = () => {}, title}) {
  const out = el('output', {}, show(value));
  const input = el('input', {type: 'range', min, max, step, value, key: text, 'aria-label': text,
    oninput: () => { out.textContent = show(+input.value); input.setAttribute('aria-valuetext', out.textContent); moving(+input.value) },
    onchange: () => done(+input.value)});
  input.value = value;
  input.setAttribute('aria-valuetext', out.textContent);
  return el('label.f', {title}, el('span', {}, text), input, out);
}
/** A step that cannot be taken back asks for a second press. */
export function twice(text, again, action, props = {}) {
  let timer;
  const e = button(text, () => {
    if (e.dataset.sure) { clearTimeout(timer); delete e.dataset.sure; return action() }
    e.dataset.sure = 1; e.textContent = again; e.classList.add('wait');
    timer = setTimeout(() => { delete e.dataset.sure; e.textContent = text; e.classList.remove('wait') }, 4000);
  }, props);
  return e;
}
export const swatch = colors => el('span.sw', {'aria-hidden': 'true'}, colors.map(c => {
  const i = el('i'); i.style.background = c; return i;
}));

/* ---- the book: everything saved, and what the chandelier offers ---- */
export let book = null;
let places = null;      // where each strip is, for the small drawings

export async function loadBook() {
  const [answer, strips] = await Promise.all([act('scene_book', {}, true), places ? places : read('strips').catch(() => null)]);
  places = strips;
  if (answer.applied) book = answer;
  return answer.applied;
}
export const OFF = 'Off', REST = 'rest';
export const effect = name => book.effects.find(e => e.name === name);
export const stripEffects = () => book.effects.filter(e => !e.room);
export const groupName = id => id === REST ? 'The rest' : book.groups.find(g => g.id === id)?.name
  ?? (book.strips.some(s => s.id === id) ? `Strip ${id}` : 'A zone that is gone');
/** The strips of each zone, in order: a strip goes to the first zone that wants it. */
export function shareOut(groups) {
  let free = book.strips.map(s => s.id);
  return groups.map(group => {
    const wanted = group === REST ? free : book.groups.find(g => g.id === group)?.strips ?? [group];
    const mine = wanted.filter(i => free.includes(i));
    free = free.filter(i => !mine.includes(i));
    return mine;
  });
}
export const count = (n, one, many = one + 's') => `${n} ${n === 1 ? one : many}`;
export const FORMS = {field: 'Soft fields', bar: 'Bars', wave: 'Waves', head: 'Moving heads', sparkle: 'Sparkles', flash: 'Flashes'};
export const LEADS = {beat: 'the beat', level: 'the level', spectrum: 'the spectrum', transient: 'the hits'};
export const seconds = s => s < 60 ? `${s} s` : `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ''}`;

/** The chandelier in grey, with these strips bright: it shows where, never the light. */
export function drawing(strips) {
  const holder = el('div');
  holder.innerHTML = '<svg></svg>';
  const svg = holder.firstChild, NS = svg.namespaceURI;
  svg.setAttribute('class', 'where');
  svg.setAttribute('aria-hidden', 'true');
  if (!places?.length) return svg;
  const ends = places.map(s => [s.x, s.y, s.x + s.dx * s.lamps, s.y + s.dy * s.lamps]);
  const xs = ends.flatMap(e => [e[0], e[2]]), ys = ends.flatMap(e => [e[1], e[3]]);
  const left = Math.min(...xs), top = Math.min(...ys), wide = Math.max(1, Math.max(...xs) - left), high = Math.max(1, Math.max(...ys) - top);
  const thick = Math.max(wide, high) / 22;
  svg.setAttribute('viewBox', [left - thick, top - thick, wide + 2 * thick, high + 2 * thick].join(' '));
  ends.forEach(([x1, y1, x2, y2], i) => {
    const line = document.createElementNS(NS, 'line');
    Object.entries({x1, y1, x2, y2, 'stroke-width': thick, class: strips.includes(places[i].id) ? 'in' : ''}).forEach(([k, v]) => line.setAttribute(k, v));
    svg.append(line);
  });
  return svg;
}

/* ---- in words ---- */
export function subject(name) {
  if (name === 'party' || name === 'calm') return `any ${name} effect`;
  const [kind, what] = [name.slice(0, name.indexOf(':')), name.slice(name.indexOf(':') + 1)];
  return kind === 'x' ? what : kind === 'form' ? FORMS[what]?.toLowerCase() ?? what : `what follows ${LEADS[what] ?? what}`;
}
export function rule(r) {
  const on = group => group ? ` on ${groupName(group)}` : '';
  const text = r.when === 'next' ? `After ${subject(r.a)}${on(r.a_on)}, ${r.verdict} ${subject(r.b)}${on(r.b_on)}`
    : `${subject(r.a)}${on(r.a_on)} ${r.verdict} with ${subject(r.b)}${on(r.b_on)}`;
  return text[0].toUpperCase() + text.slice(1);
}
export function combination(c) {
  if (c.kind === 'look') return c.parts.map(p => `${groupName(p.group)}: ${p.effect}`).join('. ');
  const all = c.rules.map(rule);
  if (c.twice !== 'yes') all.push(`The same effect on two zones: ${c.twice}`);
  if (c.must) all.push(`Always ${subject(c.must)} in the look`);
  return all.join('. ') || 'No rule yet';
}
export function scene(s) {
  const locked = s.zones.filter(z => z.lock), free = s.zones.filter(z => !z.lock);
  const parts = locked.map(z => `${groupName(z.group)}: ${z.lock}`);
  const strips = Object.keys(s.strip_effects), rooms = Object.keys(s.room_effects);
  if (free.length && strips.length) parts.push(strips.length === 1 ? strips[0] : `${strips.length} strip effects`);
  if (!locked.length && rooms.length) parts.push(rooms.length === 1 ? rooms[0] : `${rooms.length} room effects`);
  if (s.combinations.length) parts.push(count(s.combinations.length, 'combination'));
  return parts.join('. ') || 'No effect yet';
}
/** The effects of a look, each with its zones. */
export function lookLines(parts) {
  const lines = new Map();
  for (const p of parts) lines.set(p.effect, new Set([...lines.get(p.effect) ?? [], p.group]));
  if (lines.size === 1) return [[parts[0].effect, 'on every strip']];
  const shared = group => [...lines.values()].filter(groups => groups.has(group)).length > 1;
  return [...lines].map(([name, groups]) => [name, 'on ' + [...groups].map(g => (shared(g) ? 'part of ' : '') + (g === REST ? 'the rest' : groupName(g))).join(', ')]);
}
export const colorLists = () => [...book.app_colors, ...book.color_lists];

/* ---- drafts: what is changed and not saved yet. They survive another page and a reload ---- */
const KEPT = 'vialactee-drafts';
const drafts = new Map(Object.entries(JSON.parse(sessionStorage.getItem(KEPT) || '{}')));
const keep = () => sessionStorage.setItem(KEPT, JSON.stringify(Object.fromEntries(drafts)));
export const draftOf = key => drafts.get(key);
export const setDraft = (key, item) => { drafts.set(key, item); keep(); return item };
export const dropDraft = key => { drafts.delete(key); keep() };
export const isChanged = key => drafts.has(key);
/** After each change of an item: it is a draft while it differs from what is saved. */
export function compare(key, item, saved) {
  if (saved && JSON.stringify(item) === JSON.stringify(saved)) { if (drafts.has(key)) dropDraft(key) } else setDraft(key, item);
}

export const go = where => { location.hash = where ? `builder/${where}` : 'builder' };
export const deep = {
  get on() { return localStorage.getItem('vialactee-deep') === '1' },
  set on(value) { localStorage.setItem('vialactee-deep', value ? '1' : '0') },
};
/** A name that no other item has: "Friday copy", "Friday copy 2". */
export function freeName(name, items) {
  const used = new Set(items.map(i => i.name.toLowerCase()));
  if (!used.has(name.toLowerCase())) return name;
  for (let n = 2; ; n++) if (!used.has(`${name} ${n}`.toLowerCase())) return `${name} ${n}`;
}

/** The settings of one effect. `change(key, value)` is called with each new value, one at a time and always the last. */
export function settingsForm(name, values, change) {
  const {settings} = effect(name);
  if (!settings.length) return [el('p.dim', {}, 'This effect has no setting.')];
  return settings.map(s => {
    const value = values[s.key] ?? s.default;
    let waiting = null, busy = false;
    const send = async v => {
      waiting = [v];
      if (busy) return;
      busy = true;
      while (waiting) { const [next] = waiting; waiting = null; await change(s.key, next) }
      busy = false;
    };
    if (s.valueType === 'boolean') return check(s.label, value, send);
    if (s.options) return el('label.f', {}, el('span', {}, s.label), select(s.options.map((o, i) => [String(i), o.label ?? String(o.value)]),
      String(s.options.findIndex(o => o.value === value)), i => send(s.options[i].value), {key: s.key}));
    if (s.min === undefined || s.max === undefined) return el('label.f', {}, el('span', {}, s.label),
      el('input', {value, key: s.key, type: s.valueType === 'number' ? 'number' : 'text', step: 'any',
        onchange: e => send(s.valueType === 'number' ? +e.target.value : e.target.value)}));
    return slider(s.label, {min: s.min, max: s.max, step: s.step ?? (s.integer ? 1 : 'any'), value,
      show: v => String(+(+v).toFixed(2)), moving: send});
  });
}
