/* Cue Lists: the buttons that run one, always in the bottom line, and the page that writes them.
   The list runs in the engine: closing this page changes nothing. */
import {act, now, say} from '../link.js';
import {make, parts} from '../make.js';
import {fadeChoice} from './decks.js';

/* a cue keeps the id of its scene, never its name: a scene can be renamed */
const scenesOf = engine => engine?.scenes ?? (engine?.places ?? []).map(name => ({id: `place:${name}`, name}));

/* ---- time: "10" is ten minutes, "0:30" thirty seconds, "30 s" too ---- */
export function readTime(text) {
  text = text.trim().toLowerCase();
  if (!text) return 0;
  let found = text.match(/^(\d+(?:[.,]\d+)?) *(?:m|min|minutes?)?$/);
  if (found) return Math.round(+found[1].replace(',', '.') * 60);
  if ((found = text.match(/^(\d+(?:[.,]\d+)?) *(?:s|sec|seconds?)$/))) return +found[1].replace(',', '.');
  return /^\d+(:[0-5]?\d){1,2}$/.test(text) ? text.split(':').reduce((sum, part) => sum * 60 + +part, 0) : null;
}
export function showTime(seconds) {
  const whole = Math.ceil(seconds), two = n => String(n).padStart(2, '0');
  const hours = Math.floor(whole / 3600), minutes = Math.floor(whole / 60) % 60;
  return `${hours ? hours + ':' : ''}${two(minutes)}:${two(whole % 60)}`;
}

/* ---- the lists, read again when another screen changed them ---- */
let lists = [], known = -1, reading = false;
const watchers = new Set();
const tell = () => watchers.forEach(f => f());
async function follow({engine}) {
  if (!engine || engine.desk.cues.changes === known || reading) return;
  reading = true;
  const answer = await act('cue_lists');
  reading = false;
  if (answer.applied) { lists = answer.lists; known = answer.changes; tell() }
}

const runText = cues => cues.running ? '❚❚ Pause' : cues.paused ? '▶ Resume' : '▶ Run';
const press = () => {
  const cues = now.engine?.desk.cues;
  if (cues) act(cues.running ? 'cue_pause' : 'cue_run');
};

/** In the bottom line, on every page: Run, Pause or Resume, and Go while a cue waits. */
export function openCueBar(box) {
  const told = make('span', {className: 'psd', hidden: true});
  const go = make('button', {className: 'wait', textContent: 'Waiting: Go ▶', hidden: true, onclick: () => act('cue_go')});
  const run = make('button', {textContent: '▶ Run', onclick: press});
  box.replaceChildren(told, go, run);
  return ({engine}) => {
    const cues = engine?.desk.cues;
    run.disabled = !cues;
    told.hidden = !cues?.paused;
    go.hidden = !cues?.waits;
    if (!cues) return;
    told.textContent = cues.number ? `Cue List paused at cue ${cues.number}` : 'Cue List paused';
    run.textContent = runText(cues);
    run.classList.toggle('pri', cues.paused);
  };
}

/** In the middle of the Scene List: where the evening is. */
const PANEL = `
<div class="r"><select class="g" data-id="lists" aria-label="Cue List"></select><button data-id="edit">Edit cues</button></div>
<div class="r"><button class="g big" data-id="run"></button></div>
<div class="r"><button class="g" data-id="back">◀ Back</button><button class="g" data-id="go">Go ▶</button></div>
<div class="bar"><i data-id="done"></i></div>
<p data-id="where" class="num"></p><p class="warn" data-id="note" hidden></p>`;

export function openCuePanel(box, edit) {
  box.innerHTML = PANEL;
  const at = parts(box);
  let looking = null;           // another list than the one that runs
  at.edit.onclick = () => edit(looking ?? now.engine?.desk.cues.list);
  at.back.onclick = () => act('cue_back');
  at.go.onclick = () => act('cue_go');
  at.run.onclick = () => {
    if (looking) { act('cue_run', {list: looking}); looking = null } else press();
  };
  at.lists.onchange = () => {
    looking = at.lists.value === now.engine?.desk.cues.list ? null : at.lists.value;
    update(now);
  };
  const fill = () => {
    at.lists.replaceChildren(...lists.map(list => make('option', {value: list.id, textContent: `Cue List: ${list.name}`})));
    if (!lists.length) at.lists.append(make('option', {textContent: 'No Cue List yet', value: ''}));
    if (!lists.some(list => list.id === looking)) looking = null;
    update(now);
  };

  function update({engine}) {
    follow({engine});
    for (const part of [at.lists, at.edit, at.run, at.back, at.go]) part.disabled = !engine || (part !== at.edit && !lists.length);
    if (!engine) return;
    const {cues} = engine.desk, playing = lists.find(list => list.id === cues.list);
    if (document.activeElement !== at.lists) at.lists.value = looking ?? cues.list ?? '';
    const other = lists.find(list => list.id === looking);
    at.run.textContent = other ? `▶ Run ${other.name}` : cues.cue && !cues.running && !cues.paused ? `▶ Run from cue ${cues.number}` : runText(cues);
    at.run.classList.toggle('pri', !cues.running || !!other);
    at.back.disabled ||= !!other;
    at.go.disabled ||= !!other;
    at.go.classList.toggle('wait', cues.waits && !other);
    const cue = playing?.cues.find(one => one.id === cues.cue);
    at.done.style.width = cue?.duration ? `${100 * (1 - cues.left / cue.duration)}%` : '0';
    at.where.textContent = other ? `${cues.name} ${cues.running ? 'is running. Looking at another list does not stop it.' : cues.paused ? 'is paused.' : 'does not run.'}`
      : !lists.length ? 'Make a Cue List to prepare an evening.'
      : !cues.cue ? 'Nothing moves on until you press Run.'
      : `Cue ${cues.number} of ${cues.count}: ${cues.scene ?? 'its scene was deleted'}. ` + (
        cues.held ? 'The clock waits: the show is hidden.'
        : cues.waits ? 'It stays until you press Go.'
        : cues.left !== null ? `${showTime(cues.left)} left${cues.running ? '' : ', paused'}.`
        : cues.paused ? 'Paused.' : 'Nothing moves on until you press Run.');
    at.note.textContent = cues.note;
    at.note.hidden = !cues.note;
  }
  watchers.add(fill);
  fill();
  return {update, close: () => watchers.delete(fill)};
}

/* ---- writing the lists ---- */
const EDITOR = `
<section class="pn split"><div class="left">
  <div class="r"><button data-id="done" class="g">◀ Back to the decks</button></div>
  <h3>Cue Lists</h3><div data-id="lists"></div>
  <div class="r"><button data-id="add">+ New list</button></div></div>
<div class="right" data-id="right">
  <div class="r"><label class="f g"><span>Name</span><input data-id="name" maxlength="60"></label>
    <label class="ck"><input type="checkbox" data-id="loop"> Loop: start again after the last cue</label>
    <button data-id="remove">Delete this list</button></div>
  <div class="sc"><table><thead><tr><th>#</th><th>Scene</th><th>Duration, min:s</th><th>Fade</th><th>Fade time, s</th><th></th></tr></thead>
    <tbody data-id="rows"></tbody></table></div>
  <div class="r"><button data-id="more" class="pri">+ Add a cue</button></div>
  <p class="dim">A cue without a duration waits until you press Go. 10 is ten minutes, 0:30 is thirty seconds.</p>
</div></section>`;

export function openCueEditor(box, chosen, done) {
  box.innerHTML = EDITOR;
  const at = parts(box);
  let id = chosen, saving = Promise.resolve(), drawn = '', removing = 0;
  const list = () => lists.find(one => one.id === id) ?? lists[0];

  /* every change is kept at once, one after the other */
  function change(edit) {
    const wanted = list()?.id;
    saving = saving.then(async () => {
      const before = lists.find(one => one.id === wanted);
      if (!before) return;
      const next = structuredClone(before);
      if (edit(next) === false) return;
      await keep(next);
    });
    return saving;
  }
  async function keep(next) {
    const answer = await act('cue_list_save', {list: next});
    if (answer.applied) {
      const i = lists.findIndex(one => one.id === answer.list.id);
      if (i < 0) lists.push(answer.list); else lists[i] = answer.list;
    } else known = -1;                   // read again what is really kept
    drawn = '';
    tell();
    return answer;
  }
  const cueAt = (next, cue) => next.cues.findIndex(one => one.id === cue);

  at.done.onclick = done;
  at.add.onclick = async () => {
    let name = 'Cue List', n = 1;
    while (lists.some(one => one.name === name)) name = `Cue List ${++n}`;
    const answer = await keep({name, loop: true, cues: []});
    if (answer.applied) { id = answer.list.id; draw(); at.name.select() }
  };
  at.name.onchange = () => change(next => { next.name = at.name.value });
  at.loop.onchange = () => change(next => { next.loop = at.loop.checked });
  at.remove.onclick = async () => {
    if (performance.now() - removing > 4000) {
      removing = performance.now();
      at.remove.textContent = 'Press again to delete';
      setTimeout(() => { at.remove.textContent = 'Delete this list' }, 4000);
      return;
    }
    removing = 0;
    at.remove.textContent = 'Delete this list';
    if ((await act('cue_list_delete', {list: list().id})).applied) { known = -1; follow(now) }
  };
  at.more.onclick = () => change(next => {
    const last = next.cues.at(-1), scenes = scenesOf(now.engine);
    if (!last && !scenes.length) return false;
    next.cues.push({scene: last?.scene ?? (scenes.find(one => one.name === now.engine.place) ?? scenes[0]).id, duration: 0, fade: last?.fade ?? 'smooth', time: last?.time ?? 2});
  });

  function row(cue, i, all) {
    const scenes = scenesOf(now.engine), there = scenes.some(one => one.id === cue.scene);
    const scene = make('select', {ariaLabel: `Cue ${i + 1}: scene`}, ...(there ? [] : [make('option', {value: '', textContent: 'Deleted scene: skipped'})]),
      ...scenes.map(one => make('option', {textContent: one.name, value: one.id})));
    scene.value = there ? cue.scene : '';
    scene.onchange = () => { if (scene.value) change(next => { next.cues[cueAt(next, cue.id)].scene = scene.value }) };
    const duration = make('input', {value: cue.duration ? showTime(cue.duration) : '', placeholder: 'until Go', size: 7, ariaLabel: `Cue ${i + 1}: duration`});
    duration.onchange = () => {
      const seconds = readTime(duration.value);
      if (seconds === null) { say('Write minutes and seconds, such as 10:00, or leave it empty.'); duration.value = cue.duration ? showTime(cue.duration) : ''; return }
      change(next => { next.cues[cueAt(next, cue.id)].duration = seconds });
    };
    const time = make('input', {type: 'number', min: 0, max: 60, step: 0.1, value: cue.time, disabled: cue.fade === 'cut', ariaLabel: `Cue ${i + 1}: fade time in seconds`});
    time.onchange = () => { if (time.value !== '') change(next => { next.cues[cueAt(next, cue.id)].time = +time.value }) };
    const fade = make('select', {ariaLabel: `Cue ${i + 1}: fade`});
    fadeChoice(fade, cue.fade);
    fade.onchange = () => change(next => { next.cues[cueAt(next, cue.id)].fade = fade.value });
    const move = step => () => change(next => {
      const from = cueAt(next, cue.id), to = from + step;
      if (from < 0 || !next.cues[to]) return false;
      next.cues.splice(to, 0, ...next.cues.splice(from, 1));
    });
    const tool = (textContent, title, onclick, disabled = false) => make('button', {className: 'mini', textContent, title, ariaLabel: `${title}, cue ${i + 1}`, onclick, disabled});
    return make('tr', {data: {cue: cue.id}}, ...[
      String(i + 1), scene, duration, fade, time,
      make('span', {className: 'tools'},
        tool('▶', 'Run from here', () => act('cue_run', {list: list().id, cue: cue.id})),
        tool('▲', 'Move up', move(-1), i === 0), tool('▼', 'Move down', move(1), i === all.length - 1),
        tool('⧉', 'Duplicate', () => change(next => { const n = cueAt(next, cue.id); next.cues.splice(n + 1, 0, {...next.cues[n], id: null}) })),
        tool('✕', 'Remove', () => change(next => { next.cues = next.cues.filter(one => one.id !== cue.id) }))),
    ].map((content, column) => make('td', {data: {label: ['', 'Scene', 'Duration', 'Fade', 'Time, s', ''][column]}}, content)));
  }

  function draw() {
    const one = list(), key = JSON.stringify([one, lists.map(other => [other.id, other.name]), scenesOf(now.engine)]);
    if (key === drawn) return;
    drawn = key;
    /* the field in use keeps its place when the table is drawn again */
    const field = document.activeElement?.closest?.('tr') && [document.activeElement.closest('tr').dataset.cue, document.activeElement.closest('td').cellIndex, document.activeElement.title];
    at.lists.replaceChildren(...lists.map(other => {
      const button = make('button', {className: 'li', textContent: other.name, onclick: () => { id = other.id; draw() }});
      button.classList.toggle('on', other === one);
      return button;
    }));
    at.right.hidden = !one;
    if (!one) return;
    id = one.id;
    if (document.activeElement !== at.name) at.name.value = one.name;
    at.loop.checked = one.loop;
    at.rows.replaceChildren(...one.cues.map(row));
    if (field) {
      const cell = at.rows.querySelector(`[data-cue="${CSS.escape(field[0])}"]`)?.cells[field[1]];
      (field[2] ? cell?.querySelector(`[title="${field[2]}"]`) : cell?.querySelector('input, select'))?.focus();
    }
    update(now);
  }
  function update({engine}) {
    follow({engine});
    const cues = engine?.desk.cues, typing = at.rows.contains(document.activeElement) && document.activeElement.matches('input');
    if (engine && !typing) { const before = drawn; if (JSON.stringify([list(), lists.map(other => [other.id, other.name]), scenesOf(engine)]) !== before) return draw() }
    for (const line of at.rows.children) line.classList.toggle('cur', !!cues && cues.list === id && line.dataset.cue === cues.cue);
  }
  watchers.add(draw);
  draw();
  return {update, close: () => watchers.delete(draw)};
}
