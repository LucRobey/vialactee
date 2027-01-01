/* Chandelier: draw the strips, make the zones, go from one chandelier to another.
   The drawing being changed stays here when the page is left, until Save or Cancel changes. */
import {act, now, post, read, say} from '../link.js';
import {bounds, map, swapped, thumbnail, turned} from './chandelier_map.js';

const CHECK_AFTER = 400, MOST_UNDO = 100, OLD_ENGINE = 2000, SAVED_SHOWN = 4000;
const copy = value => JSON.parse(JSON.stringify(value));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const plural = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`;

let saved = null;           // the answer of the engine: id, chandelier, suggested, original, list
let draft = null;           // the drawing on the screen
let undo = [], lastEdit = {};
let checked = {why_not: '', suggested: []};
let tab = 'fixtures', picked = '', zoneId = '';

function el(tag, props = {}, ...inside) {
  const {data, ...rest} = props, e = Object.assign(document.createElement(tag), rest);
  Object.assign(e.dataset, data);
  e.append(...inside.filter(x => x !== null && x !== undefined && x !== false));
  return e;
}
const button = (text, onclick, props = {}) => el('button', {type: 'button', textContent: text, onclick, ...props});

export function open(box) {
  box.className = 'chandelier';
  let limits = null, asking = false, waiting = false, list = false, checking = 0, open = true, failed = 0, since = 0, savedAt = -Infinity;
  const at = {};
  const dirty = () => !!draft && !same(draft, saved.chandelier);
  const strip = () => draft.strips.find(s => s.id === picked);
  const zone = () => draft.zones.find(z => z.id === zoneId);

  /* ---- changes ---- */
  function remember(what) {                    // the same field changed again soon is one step of Undo
    const time = performance.now();
    if (!what || lastEdit.what !== what || time - lastEdit.time > 1500) undo = [...undo, copy(draft)].slice(-MOST_UNDO);
    lastEdit = {what, time};
  }
  function edit(change, what) { remember(what); change(); changed() }
  function changed(panel = true) {
    if (!strip()) picked = draft.strips[0]?.id || '';
    if (!zone()) zoneId = draft.zones[0]?.id || '';
    show(panel);
    clearTimeout(checking);
    checking = setTimeout(check, CHECK_AFTER);
  }
  async function check() {
    if (!open || !draft || !now.engine) return;
    const asked = copy(draft), answer = await act('chandelier_check', asked);
    if (!open || !answer.applied || !same(asked, draft)) return;
    checked = answer;
    showState();
    showSuggested();
  }
  const change = (id, values) => { draft.strips = draft.strips.map(s => s.id === id ? {...s, ...values} : s) };

  /* ---- the engine ---- */
  async function load() {
    if (asking) return;
    asking = true;
    const answer = await act('chandelier');
    asking = false;
    if (!open) return;
    if (!answer.applied) { failed = performance.now(); return }
    const {applied, ...value} = answer, other = saved && saved.id !== value.id, was = draft && !other && dirty();
    const nothingNew = saved && !other && !waiting && same(value.chandelier, saved.chandelier) && same(value.list, saved.list);
    value.revision = now.engine?.revision;
    saved = value;
    waiting = false;
    if (nothingNew && at.save) return showState();      // a field may be in use
    if (!was) {
      draft = copy(value.chandelier);
      checked = {why_not: '', suggested: value.suggested};
      if (other) list = false;
    }
    if (!was || !draft.strips.length) undo = [];
    if (!strip()) picked = draft.strips[0]?.id || '';
    if (!zone()) zoneId = draft.zones[0]?.id || '';
    build();
  }
  async function send(action, payload) {
    const answer = await act(action, payload);
    if (answer.applied && answer.restart) { waiting = true; since = performance.now() }
    return answer.applied;
  }
  async function save() {
    const sent = copy(draft);
    if (!await send('chandelier_save', {id: saved.id, chandelier: sent})) return showState();
    saved = {...saved, chandelier: {...sent, version: sent.version + 1}, revision: undefined};
    if (same({...draft, version: 0}, {...sent, version: 0})) undo = [];
    draft.version = saved.chandelier.version;
    savedAt = performance.now();
    showState();
  }
  function cancel() { draft = copy(saved.chandelier); undo = []; checked = {why_not: '', suggested: saved.suggested}; changed() }

  /* ---- strips ---- */
  function freeName(like = 'strip 1') {
    const stem = like.replace(/\s*\d+$/, ''), gap = /\s\d+$/.test(like) || !/\d$/.test(like) ? ' ' : '';
    const taken = new Set(draft.strips.map(s => s.id.toLowerCase()));
    let n = 1;
    while (taken.has(`${stem}${gap}${n}`.toLowerCase())) n++;
    return `${stem}${gap}${n}`;
  }
  const add = () => edit(() => {
    const [left, , , bottom] = bounds(draft.strips), last = strip() || {lamps: 60, output: 1}, id = freeName();
    const step = draft.strips.length ? Math.max(20, Math.round(last.lamps / 5)) : 0;
    draft.strips.push({id, lamps: last.lamps, x: Math.round(left), y: Math.round(bottom + step), angle: 0, output: last.output});
    picked = id;
  });
  const double = () => edit(() => {
    const from = strip(), id = freeName(from.id), step = Math.max(10, Math.round(from.lamps / 8));
    draft.strips.push({...from, id, x: from.x + step, y: from.y + step});
    picked = id;
  });
  const remove = () => edit(() => {
    draft.strips = draft.strips.filter(s => s.id !== picked);
    draft.zones.forEach(z => { z.strips = z.strips.filter(id => id !== picked) });
  });
  function rename(field) {
    const name = field.value.trim();
    if (name === picked) return;
    if (!name || draft.strips.some(s => s.id.toLowerCase() === name.toLowerCase() && s.id !== picked)) {
      field.value = picked;
      return say(name ? `Another strip is called ${name}.` : 'A strip needs a name.');
    }
    edit(() => {
      change(picked, {id: name});
      draft.zones.forEach(z => { z.strips = z.strips.map(id => id === picked ? name : id) });
      picked = name;
    });
  }
  function earlier(by) {
    const own = draft.strips.filter(s => s.output === strip().output), other = own[own.indexOf(strip()) + by];
    edit(() => {
      const i = draft.strips.indexOf(strip()), j = draft.strips.indexOf(other);
      [draft.strips[i], draft.strips[j]] = [draft.strips[j], draft.strips[i]];
    });
  }
  async function showOnLamps() {
    try { say((await post('show', {strip: picked})).why_not) }
    catch { say('Not done: no contact with Light Guard. Press again.') }
  }

  /* ---- the panels ---- */
  const field = (label, input) => el('label', {className: 'f'}, el('span', {textContent: label}), input);
  function number(label, key, props = {}) {
    const input = el('input', {type: 'number', inputMode: 'numeric', value: strip()[key], ...props});
    input.oninput = () => {
      const value = input.valueAsNumber;
      if (!Number.isFinite(value) || value < +input.min && input.min !== '' || value > +input.max && input.max !== '') return;
      const id = picked;
      remember(key + id);
      change(id, key === 'angle' ? turned(strip(), value) : {[key]: value});
      changed(false);
    };
    input.onchange = () => { input.value = strip()?.[key] ?? '' };
    return field(label, input);
  }

  function fixtures() {
    const one = strip();
    const top = el('div', {className: 'r'}, button('+ Add a strip', add, {className: 'pri'}),
      button('Copy', double, {disabled: !one}), button('Remove', remove, {disabled: draft.strips.length < 2}));
    if (!one) return [top, el('p', {className: 'dim', textContent: 'No strip yet.'})];
    const name = el('input', {value: one.id, maxLength: 20, onchange: () => rename(name)});
    at.lamps = button('Show it on the lamps', showOnLamps, {title: 'This strip alone, for a few seconds. First LED green, last LED red'});
    at.wire = el('span', {className: 'g'});
    at.earlier = button('Earlier', () => earlier(-1));
    at.later = button('Later', () => earlier(1));
    return [top, el('h3', {textContent: 'Selected strip'}), field('Name', name),
      number('LEDs', 'lamps', {min: 1, max: 5000}), number('Angle', 'angle', {min: 0, max: 359, step: 15, title: '0 goes to the right, 90 goes up'}),
      el('div', {className: 'r'}, button('Turn', () => edit(() => change(picked, turned(strip(), strip().angle + 90)))),
        button('Swap the ends', () => edit(() => change(picked, swapped(strip()))), {title: 'The wire comes from the other side'})),
      el('p', {className: 'dim', textContent: 'The white ring is the first LED, where the wire comes in.'}),
      el('h3', {textContent: 'Wire'}), number('Output of the controller', 'output', {min: 1, max: 16}),
      el('div', {className: 'r'}, at.wire, at.earlier, at.later),
      el('div', {className: 'r'}, at.lamps),
      el('details', {open: at.exact, ontoggle: event => { at.exact = event.target.open }}, el('summary', {textContent: 'Exact place'}),
        el('p', {className: 'dim', textContent: 'Of the first LED. 1 is the space between two LEDs.'}),
        number('X, to the right', 'x', {step: 1}), number('Y, down', 'y', {step: 1}))];
  }

  function addZone(values = {}) {
    edit(() => {
      const id = `z${++draft.zones_made}`, names = draft.zones.map(z => z.name.toLowerCase());
      let name = values.name || 'Zone 1', n = 1;
      while (names.includes(name.toLowerCase())) name = `${values.name || 'Zone'} ${++n}`;
      draft.zones.push({id, color: '#22b8e6', start: false, strips: [], ...values, name});
      zoneId = id;
    });
  }
  function zones() {
    const one = zone();
    at.suggested = el('div');
    const lines = el('div', {className: 'zl'}, ...draft.zones.map(z => {
      const dot = el('i', {className: 'dot'});
      dot.style.background = z.color;
      const line = button('', () => { zoneId = z.id; show() }, {className: z === one ? 'li on' : 'li'});
      line.setAttribute('aria-pressed', z === one);
      line.append(el('span', {}, dot, ' ' + z.name), el('span', {className: 'num', textContent: plural(z.strips.length, 'strip')}));
      return line;
    }));
    const top = el('div', {className: 'r'}, button('+ Add a zone', () => addZone(), {className: 'pri'}),
      button('Remove', () => edit(() => { draft.zones = draft.zones.filter(z => z !== zone()) }), {disabled: !one}));
    if (!one) return [top, el('p', {className: 'dim', textContent: 'No zone yet. Take a suggestion, or add one.'}), at.suggested];
    const name = el('input', {value: one.name, maxLength: 40}), color = el('input', {type: 'color', value: one.color});
    name.onchange = () => {
      const text = name.value.trim();
      if (!text || draft.zones.some(z => z !== zone() && z.name.toLowerCase() === text.toLowerCase())) {
        name.value = zone().name;
        return say(text ? `Another zone is called ${text}.` : 'A zone needs a name.');
      }
      if (text !== zone().name) edit(() => { zone().name = text });
    };
    color.oninput = () => { remember('color' + zoneId); zone().color = color.value; changed(false) };
    const start = el('input', {type: 'checkbox', checked: one.start, onchange: () => edit(() => { zone().start = start.checked })});
    return [top, lines, el('h3', {textContent: 'Selected zone'}), field('Name', name), field('Color on the drawing', color),
      el('label', {className: 'ck'}, start, 'New scenes start with this zone'),
      el('p', {className: 'dim', textContent: 'Click a strip on the drawing to put it in this zone or take it out.'}), at.suggested];
  }
  function showSuggested() {
    if (tab !== 'zones' || !at.suggested) return;
    at.suggested.replaceChildren(...checked.suggested.length ? [el('h3', {textContent: 'Suggested, from the positions'}),
      el('div', {className: 'chips'}, ...checked.suggested.map(z => button(`+ ${z.name} (${z.strips.length})`, () => {
        checked.suggested = checked.suggested.filter(s => s !== z);
        addZone(z);
      }, {className: 'mini'})))] : []);
  }

  /* ---- what is always seen ---- */
  function outputs() {
    const lamps = {};
    for (const s of draft.strips) lamps[s.output] = (lamps[s.output] || 0) + s.lamps;
    return Object.entries(lamps).map(([output, count]) => [+output, count]);
  }
  function tooMuch() {
    if (!limits) return '';
    const name = limits.controller, wrong = outputs().find(([output, count]) => output > limits.outputs || count > limits.lamps);
    if (!wrong) return '';
    return wrong[0] > limits.outputs ? `${name} has ${plural(limits.outputs, 'output')}: the strips on output ${wrong[0]} stay dark.`
      : `${name} takes at most ${limits.lamps} LEDs on one output: the last ones of output ${wrong[0]} stay dark.`;
  }
  function showState() {
    if (!at.save) return;
    const engine = !!now.engine && !waiting, changes = dirty();
    const strips = changes && !same(draft.strips, saved.chandelier.strips);
    at.save.disabled = !engine || !changes || !!checked.why_not;
    at.undo.disabled = !undo.length;
    at.cancel.disabled = !changes;
    at.state.className = changes ? 'warn' : 'dim';
    at.state.textContent = waiting ? 'The engine starts again...' : !changes ? performance.now() - savedAt < SAVED_SHOWN ? 'Saved.' : '' : strips
      ? 'Not saved. Saving gives plain light for a few seconds.' : 'Not saved.';
    const text = checked.why_not || tooMuch();
    at.problem.hidden = !text;
    at.problem.replaceChildren(text + ' ', !checked.why_not && text ? el('a', {href: '#devices', textContent: 'Choose the controller'}) : '');
    at.count.textContent = `${plural(draft.strips.length, 'strip')}, ${plural(draft.zones.length, 'zone')}. ` +
      outputs().map(([output, count]) => `Output ${output}: ${plural(count, 'LED')}`).join('. ') + '.';
    if (at.lamps) {
      const wire = draft.strips.filter(s => s.output === strip().output), place = wire.indexOf(strip());
      at.wire.textContent = `Strip ${place + 1} of ${wire.length} on this output`;
      at.earlier.disabled = !place;
      at.later.disabled = place === wire.length - 1;
      at.lamps.disabled = waiting || strips;
      at.lamps.textContent = strips ? 'Show it on the lamps (save first)' : 'Show it on the lamps';
    }
    if (at.original) at.original.hidden = !saved.original || same(saved.original.map(plain), draft.strips.map(plain));
  }
  const plain = ({id, lamps, x, y, angle, output}) => [id, lamps, x, y, angle, output];

  function show(panel = true) {
    if (!at.panel) return;
    at.drawing.draw({strips: draft.strips, zones: draft.zones, zone: zone(), picked, zoning: tab === 'zones'});
    if (panel) {
      at.lamps = null;
      at.panel.replaceChildren(...(tab === 'zones' ? zones() : fixtures()));
      showSuggested();
    }
    showState();
  }

  /* ---- the page ---- */
  function build() {
    for (const key of ['panel', 'save', 'original', 'suggested', 'lamps']) at[key] = null;
    if (!draft) {
      box.replaceChildren(el('section', {className: 'pn later'}, el('h3', {textContent: 'Chandelier'}),
        el('p', {textContent: 'The drawing comes as soon as the engine answers.'})));
      return;
    }
    if (list) return buildList();
    const choose = (key, text) => {
      const one = button(text, () => { tab = key; build() }, {className: tab === key ? 'on' : ''});
      one.setAttribute('aria-pressed', tab === key);
      return one;
    };
    const name = el('input', {value: draft.name, maxLength: 40, onchange: () => {
      if (name.value.trim()) edit(() => { draft.name = name.value.trim() }); else name.value = draft.name;
    }});
    name.setAttribute('aria-label', 'Name of the chandelier');
    at.state = el('span');
    at.state.setAttribute('role', 'status');
    at.undo = button('Undo', () => { draft = {...undo.pop(), version: draft.version}; lastEdit = {}; changed() });
    at.cancel = button('Cancel changes', cancel);
    at.save = button('Save', save, {className: 'pri'});
    at.problem = el('p', {className: 'err'});
    at.count = el('p', {className: 'dim'});
    at.original = button('Back to the drawing that comes with the app', () => edit(() => { draft.strips = copy(saved.original) }), {className: 'mini'});
    at.panel = el('div', {className: 'bx'});
    at.drawing = map({
      pick: id => {
        if (tab !== 'zones') { picked = id; return show() }
        if (!zone()) return say('Add a zone first.');
        const has = zone().strips.includes(id);
        edit(() => { zone().strips = draft.strips.map(s => s.id).filter(s => s === id ? !has : zone().strips.includes(s)) });
      },
      begin: what => remember(what),
      move: (id, x, y) => { change(id, {x, y}); show(false) },
      end: () => changed(),
    });
    box.replaceChildren(el('section', {className: 'pn'},
      el('div', {className: 'edh'}, el('div', {className: 'r'}, choose('fixtures', '1. Fixtures'), choose('zones', '2. Zones'), name,
        button('Another chandelier...', () => { list = true; build() }), el('span', {className: 'g'}), at.state, at.undo, at.cancel, at.save)),
      at.problem, el('div', {className: 'pe chan'}, el('div', {}, at.drawing.svg, at.count, at.original), at.panel)));
    show();
  }

  function buildList() {
    const changes = dirty(), busy = changes || waiting || !now.engine;
    const name = el('input', {maxLength: 40, placeholder: 'Its name'});
    name.setAttribute('aria-label', 'Name of the new chandelier');
    const start = el('select', {}, el('option', {value: '', textContent: 'One strip of 60 LEDs'}),
      el('option', {value: 'example', textContent: 'An example with 14 strips and its zones'}));
    start.setAttribute('aria-label', 'Start from');
    const make = async () => {
      if (!name.value.trim()) { say('Give it a name first.'); return name.focus() }
      if (await send('chandelier_new', {name: name.value, example: start.value === 'example'})) build();
    };
    const cards = saved.list.map(one => {
      const card = el('div', {className: one.open ? 'ch pick' : 'ch'});
      const main = button('', async () => {
        if (one.open) { list = false; return build() }
        if (await send('chandelier_open', {id: one.id})) build();
      }, {disabled: busy && !one.open});
      main.append(thumbnail(one.lines), el('b', {textContent: one.name}), el('span', {className: 'dim',
        textContent: `${plural(one.lines.length, 'strip')}, ${plural(one.lamps, 'LED')}, ${plural(one.zones, 'zone')}`}));
      let sure = false;
      const gone = button('Remove', async () => {
        if (!sure) { sure = true; gone.textContent = 'Remove it, with its scenes'; return }
        if (await act('chandelier_remove', {id: one.id}).then(a => a.applied)) load();
      }, {className: 'mini', disabled: busy});
      card.append(main, el('div', {className: 'r'}, one.open ? el('span', {className: 'lbl', textContent: 'open now'}) : '',
        el('span', {className: 'g'}), one.open || one.comes_with_app ? '' : gone));
      return card;
    });
    box.replaceChildren(el('section', {className: 'pn'},
      el('div', {className: 'r'}, button('Back to the drawing', () => { list = false; build() }), el('span', {className: 'warn', textContent:
        waiting ? 'The engine starts again...' : changes ? 'Save or cancel your changes before you open another one.' : ''})),
      el('p', {className: 'dim', textContent: 'Each chandelier has its own zones and its own scenes. Opening another one gives plain light for a few seconds.'}),
      el('div', {className: 'chs'}, ...cards),
      el('h3', {textContent: 'New chandelier'}), el('div', {className: 'r wrap'}, name, start, button('Create', make, {className: 'pri', disabled: busy}))));
  }

  /* ---- twice a second ---- */
  let hadEngine = !!now.engine;
  function update({engine}) {
    if (waiting && !engine) since = -Infinity;
    const old = waiting && performance.now() - since < OLD_ENGINE;      // the one that is about to stop
    if (engine && !old && (!saved || saved.id !== engine.chandelier || saved.revision !== engine.revision)
        && !asking && performance.now() - failed > 2000) load();
    if (!!engine !== hadEngine && draft) {
      hadEngine = !!engine;
      if (engine) read('limits').then(value => { limits = value; showState() }).catch(() => {});
      if (list) build();
    }
    if (draft) showState();
  }
  read('limits').then(value => { limits = value; if (draft) showState() }).catch(() => {});
  if (saved?.id !== now.engine?.chandelier && now.engine) { saved = draft = null }
  build();
  return {update, close: () => { open = false; clearTimeout(checking) }};
}
