/* The editor of one scene. It works on a draft: nothing reaches the lights before Save. */
import {act, say} from '../link.js';
import {preview} from '../preview.js';
import {OFF, REST, book, button, check, colorLists, combination, compare, count, deep, dim, draftOf, drawing, dropDraft, effect, el, fill,
  freeName, go, groupName, isChanged, lookLines, panel, row, seconds, select, setDraft, settingsForm, shareOut, slider, stripEffects,
  swatch, twice} from './builder_parts.js';
import {newLook, newRules} from './builder_combinations.js';

export const hasDepth = true;
const CHANCE = [['rarely', 'Rarely'], ['normal', 'Normal'], ['often', 'Often']];
/* by their place on the map of the page Effects; one that fits any energy is for a party when it is strong by itself */
const START = {
  Everything: () => true, Calm: e => e.when.moment < 0 && !e.flashes, Party: e => e.when.moment > 0 || (!e.when.moment && e.energy >= .7), Nothing: () => false,
};
const STOPS = [5, 10, 15, 20, 30, 40, 60, 80, 100, 120, 180, 240, 300, 450, 600];
const CUTS = ['All together', 'Left and right', 'Inside and outside', 'Each strip alone'];
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const fadeName = name => (name[0].toUpperCase() + name.slice(1)).replaceAll('_', ' ');

export function open(box, {where, redraw, reload}) {
  const saved = () => book.scenes.find(s => s.id === where);
  if (where !== 'new' && !saved() && !draftOf(where)) {
    box.append(el('p', {}, 'This scene was deleted.'), button('All scenes', () => go('')));
    return {};
  }
  const s = draftOf(where) ?? structuredClone(saved()) ?? setDraft(where, {...structuredClone(book.blank), name: freeName('New scene', [...book.scenes, ...book.app_places])});
  const opened = structuredClone(saved());
  const at = Object.fromEntries(['head', 'zones', 'start', 'combos', 'strip', 'room', 'colors', 'time', 'also', 'fades', 'fine', 'values', 'side', 'tried']
    .map(k => [k, el(k === 'head' ? 'div' : 'section.bx')]));
  at.tried = el('div');
  let alive = true, timer, onStage = null, roomPart = roomShare();

  /* every change goes through here: which boxes to draw again */
  function changed(...boxes) {
    compare(where, s, opened);
    for (const name of [...boxes, 'also']) DRAW[name]();
    marks();
    clearTimeout(timer);
    timer = setTimeout(tryIt, 500);
  }

  /* ---- the line at the top ---- */
  const name = el('input', {value: s.name, maxLength: 60, 'aria-label': 'Name of the scene', oninput: () => { s.name = name.value; changed() }});
  const save = button('Save', () => keep(), {}, '.pri');
  const play = button('Put it on stage', putOnStage);
  const undo = twice('Undo my changes', 'Undo them all?', () => { dropDraft(where); redraw() });
  const state = el('span.wt');
  function marks() {
    const dirty = where === 'new' || isChanged(where);
    save.disabled = !dirty;
    undo.hidden = !dirty || where === 'new';
    state.textContent = dirty ? 'not saved yet' : '';
    play.hidden = onStage === where;
    play.textContent = dirty ? 'Save and put on stage' : 'Put it on stage';
  }
  async function keep() {
    save.disabled = play.disabled = true;
    const sent = JSON.stringify(s), answer = await act('scene_save', {item: s});
    play.disabled = false;
    marks();
    if (!answer.applied) return null;
    say(answer.warning || (onStage === answer.item.id ? 'Saved. The lights follow.' : 'Saved.'));
    dropDraft(where);
    if (JSON.stringify(s) !== sent) setDraft(answer.item.id, Object.assign(s, {id: answer.item.id, version: answer.item.version}));  // changed again meanwhile
    if (where === 'new' && alive) { book.scenes.push(answer.item); go(answer.item.id) }
    await reload();
    return answer.item;
  }
  async function putOnStage() {
    const id = where === 'new' || isChanged(where) ? (await keep())?.id : where;
    if (id && (await act('scene_play', {id})).applied) say('It comes on stage with the next beat.');
  }

  /* what the engine leaves out by itself: core/SceneDraw.py */
  const keptOut = e => !e ? '' : s.no_flash && e.flashes ? 'kept out by No flash'
    : s.colors.length && e.tags.includes('color:own-hue') ? 'kept out by the color list' : '';
  const lockOf = z => keptOut(effect(z.lock)) ? null : z.lock;

  /* ---- its parts ---- */
  const zoneIds = () => s.zones.map(z => z.group);
  const DRAW = {
    zones() {
      const strips = shareOut(zoneIds()), locks = [['', 'The algorithm chooses'], [OFF, 'Off: no light'],
        ...stripEffects().map(e => [e.name, e.name, 'Always this effect'])];
      const free = book.groups.filter(g => !zoneIds().includes(g.id));
      const move = (i, by) => { const [z] = s.zones.splice(i, 1); s.zones.splice(i + by, 0, z); changed('zones', 'strip') };
      fill(at.zones, panel('Zones and locks', s.zones.every(lockOf) ? 'every zone is locked' : 'the algorithm chooses the rest'),
        s.zones.map((z, i) => {
          const last = z.group === REST, title = groupName(z.group);
          return el('div.zone', {}, drawing(strips[i]),
            last ? el('b', {}, title) : select([[z.group, title], ...free.map(g => [g.id, g.name])], z.group,
              group => { z.group = group; forgetZones(); changed('zones', 'strip') }, {key: 'zone' + i, 'aria-label': `Zone ${i + 1}`}),
            el('span.dim', {}, count(strips[i].length, 'strip')),
            select(locks, z.lock ?? '', lock => { z.lock = lock || null; changed('zones', 'strip', 'room', 'values') }, {key: 'lock' + i, 'aria-label': `Effect of ${title}`}),
            last ? el('span') : button('▲', () => move(i, -1), {disabled: i === 0, 'aria-label': `${title} chooses its strips earlier`, key: 'up' + z.group}, '.mini'),
            last ? el('span') : button('✕', () => { s.zones.splice(i, 1); forgetZones(); changed('zones', 'strip') }, {'aria-label': `Take ${title} away`, key: 'x' + i}, '.mini'),
            keptOut(effect(z.lock)) ? el('p.wt.out', {}, `${z.lock} is ${keptOut(effect(z.lock))}: the algorithm chooses here.`) : null,
            deep.on && !lockOf(z) && strips[i].length > 1 ? cut(z, title) : null);
        }),
        free.length ? row(select([['', '+ Add a zone'], ...free.map(g => [g.id, g.name])], '', group => {
          s.zones.splice(-1, 0, {group, lock: null, cut: [...book.usual.cut]}); changed('zones', 'strip');
        }, {key: 'addzone', 'aria-label': 'Add a zone'})) : null,
        el('p.dim', {}, 'Each zone takes its strips in this order. The rest takes what is left, so no strip is forgotten.'));
    },
    start() {
      fill(at.start, panel('Start from', 'it ticks the lists below'),
        row(...Object.entries(START).map(([title, keeps]) => button(title, () => {
          for (const [key, room] of [['strip_effects', false], ['room_effects', true]])
            s[key] = Object.fromEntries(book.effects.filter(e => e.room === room && keeps(e)).map(e => [e.name, 'normal']));
          s.refused = {};
          if (title === 'Calm') s.no_flash = true;
          changed('start', 'zones', 'strip', 'room', 'fades', 'values');
        }))),
        row(button(`${s.no_flash ? '✓ ' : ''}No flash`, () => { s.no_flash = !s.no_flash; changed('start', 'zones', 'strip', 'room', 'fades') },
          {'aria-pressed': s.no_flash, key: 'noflash'}, s.no_flash ? '.on' : '')),
        el('p.dim', {}, 'No flash works with every start: no flashing effect, no sharp transition.'));
    },
    combos() {
      const pick = c => {
        const on = s.combinations.includes(c.id);
        s.combinations = on ? s.combinations.filter(i => i !== c.id) : [...s.combinations, c.id];
        if (c.kind === 'look' && !on && !s.shares.saved) setShares(25);
        changed('combos');
      };
      const cards = kind => book.combinations.filter(c => c.kind === kind).map(c => {
        const on = s.combinations.includes(c.id);
        return el('div.cb' + (on ? '.pick' : ''), {}, el('button', {type: 'button', key: c.id, 'aria-pressed': on, onclick: () => pick(c)},
          el('b', {}, (on ? '✓ ' : '') + c.name), dim(combination(c))), button('Edit', () => go(c.id), {'aria-label': `Edit ${c.name}`, key: 'edit' + c.id}, '.mini'));
      });
      const looks = cards('look'), rules = cards('rules');
      const picksLook = book.combinations.some(c => c.kind === 'look' && s.combinations.includes(c.id));
      fill(at.combos, panel('Combinations', looks.length + rules.length ? `${s.combinations.length} of ${looks.length + rules.length} picked` : ''),
        el('div.r.cbh', {}, el('h3', {}, 'Saved looks'), el('span.dim.g', {}, 'One effect on each zone, always together.'), button('+ New saved look', () => newLook(where))),
        looks.length ? el('div.cbs', {}, looks) : null,
        picksLook ? slider('How often a whole saved look plays', {min: 0, max: 100, step: 5, value: savedShare(), show: v => `${v} %`,
          moving: v => { setShares(v); changed() }}) : null,
        el('div.r.cbh', {}, el('h3', {}, 'Rules'), el('span.dim.g', {}, 'What goes together, and what never does.'), button('+ New rules', () => newRules(where))),
        rules.length ? el('div.cbs', {}, rules) : null);
    },
    strip: () => effectList(at.strip, 'strip_effects', 'Strip effects', 'One for each zone', false),
    room: () => effectList(at.room, 'room_effects', 'Room effects', 'One picture on everything', true),
    colors() {
      const these = s.colors.length > 0;
      const toggle = id => { s.colors = s.colors.includes(id) ? s.colors.filter(i => i !== id) : [...s.colors, id]; changed('colors', 'zones', 'strip', 'room') };
      fill(at.colors, panel('Colors', ''),
        row(button('The music decides', () => { s.colors = []; changed('colors', 'zones', 'strip', 'room') }, {'aria-pressed': !these}, these ? '' : '.on'),
          dim(these ? `${count(s.colors.length, 'list')} picked` : 'or pick lists')),
        el('div.pals', {}, colorLists().map(c => el('button' + (s.colors.includes(c.id) ? '.pick' : ''),
          {type: 'button', key: c.id, 'aria-pressed': s.colors.includes(c.id), onclick: () => toggle(c.id)}, c.name, swatch(c.colors)))),
        these ? el('p.dim', {}, 'Effects with their own colors stay out.') : null,
        row(button('Make a color list', () => go('colors'))));
    },
    time() {
      const stops = [...new Set([...STOPS, s.every])].sort((a, b) => a - b);
      fill(at.time, panel('Changes of look', ''),
        slider('Time between changes', {min: 0, max: stops.length - 1, value: stops.indexOf(s.every), show: i => seconds(stops[i]),
          moving: i => { s.every = stops[i]; changed() }}),
        deep.on ? [
          check('Also at a drop', s.on_drop, v => { s.on_drop = v; changed() }),
          check('Also when the song changes part', s.on_section, v => { s.on_section = v; changed() }),
          el('p.dim', {}, 'The app does not recognize drops and song parts well yet.'),
          slider('Different effects at once, at most', {min: 1, max: 8, value: s.max_effects, moving: v => { s.max_effects = v; changed() }}),
          slider('Changes of one zone only', {min: 0, max: 100, step: 5, value: s.one_zone, show: v => `${v} %`, moving: v => { s.one_zone = v; changed() }}),
          slider('Room effects, against strip effects', {min: 0, max: 100, step: 5, value: Math.round(roomPart * 100), show: v => `${v} %`,
            moving: v => { roomPart = v / 100; setShares(savedShare()); changed() }}),
        ] : null);
    },
    also() {
      const b = book.blank, hidden = [];
      const refused = Object.keys(s.refused).length;
      if (refused) hidden.push(`${count(refused, 'effect')} kept off a zone`);
      if (s.fades.length) hidden.push(count(s.fades.length, 'transition') + ' only');
      if (s.on_drop || s.on_section) hidden.push('changes with the music');
      if (Object.keys(s.settings).length) hidden.push(`own settings for ${count(Object.keys(s.settings).length, 'effect')}`);
      const numbers = ['max_effects', 'one_zone', 'lead', 'memory', 'repeat', 'free'].filter(k => s[k] !== b[k]).length
        + s.zones.filter(z => !z.lock && !same(z.cut, book.usual.cut)).length + (Math.abs(roomPart - .4) > .01 ? 1 : 0);
      if (numbers) hidden.push(count(numbers, 'fine setting'));
      at.also.hidden = deep.on || !hidden.length;
      fill(at.also, panel('Also at work', 'deep settings'), el('p', {}, hidden.join(', ') + '.'), button('Show them', () => { deep.on = true; redraw() }));
    },
    fades() {
      at.fades.hidden = !deep.on;
      if (!deep.on) return;
      /* no list: those of the page Transitions, which come up by themselves */
      const all = book.transitions, usual = all.filter(f => f.when).map(f => f.name), now = s.fades.length ? s.fades : usual;
      const may = f => now.includes(f.name) && !(s.no_flash && f.sharp);
      const set = names => { s.fades = same([...names].sort(), [...usual].sort()) ? [] : names; changed('fades') };
      fill(at.fades, panel('Transitions it may use', `${all.filter(may).length} of ${all.length}${s.no_flash ? ', No flash is on' : ''}`),
        row(button('The usual ones', () => set(usual), {}, '.mini'), button('All', () => set(all.map(f => f.name)), {}, '.mini'), button('Only soft ones', () => set(all.filter(f => !f.sharp).map(f => f.name)), {}, '.mini')),
        el('div.chips', {}, all.map(f => button(fadeName(f.name), () => {
          const next = now.includes(f.name) ? now.filter(n => n !== f.name) : [...now, f.name];
          if (next.length) set(next); else say('One transition must stay.');
        }, {'aria-pressed': may(f), disabled: s.no_flash && f.sharp}, may(f) ? '.mini.pick' : '.mini'))));
    },
    fine() {
      at.fine.hidden = !deep.on;
      if (!deep.on) return;
      const one = (key, text, title, show) => {
        const [min, max, , whole] = book.numbers[key];
        return slider(text, {min, max, step: whole ? 1 : .05, value: s[key], show, title, moving: v => { s[key] = v; changed() }});
      };
      fill(at.fine, panel('How it draws', ''),
        one('lead', 'Weight of the music', 'High: each effect plays mostly with the style and the energy that suit it, as on the page Effects. 0: the music does not count.'),
        one('repeat', 'Avoid what just played', 'High: an effect that just played seldom comes back.'),
        one('memory', 'Looks it remembers', 'A look comes back after at least this many others, when there are enough.'),
        one('free', 'Draws that ignore Rarely and Often in rules', 'Never and Always are always obeyed.', v => `${v} %`),
        button('Usual values', () => { for (const k of ['lead', 'repeat', 'memory', 'free']) s[k] = book.blank[k]; changed('fine') }, {}, '.mini'));
    },
    values() {
      at.values.hidden = !deep.on;
      if (!deep.on) return;
      const locked = s.zones.map(z => z.lock).filter(l => l && l !== OFF);
      const names = [...new Set([...locked, ...Object.keys(s.strip_effects), ...Object.keys(s.room_effects)])].filter(n => effect(n)?.settings.length);
      if (!names.includes(shown)) shown = names[0];
      if (!shown) return fill(at.values, panel('Effect settings in this scene', ''), el('p.dim', {}, 'No effect of this scene has settings.'));
      const own = s.settings[shown];
      fill(at.values, panel('Effect settings in this scene', own ? 'its own values' : 'as on the page Effects'),
        select(names.map(n => [n, (s.settings[n] ? '✓ ' : '') + n]), shown, n => { shown = n; DRAW.values() }, {key: 'ownof', 'aria-label': 'Effect'}),
        settingsForm(shown, {...effect(shown).values, ...own}, (key, value) => {
          s.settings[shown] = {...s.settings[shown], [key]: value};
          if (!own) { changed('values') } else changed();
        }),
        own ? button('Use the values of the page Effects', () => { delete s.settings[shown]; changed('values') }) : null);
    },
  };
  let shown = null;

  function cut(z, title) {
    return el('div.cuts', {}, dim('Cut it'), CUTS.map((text, i) => el('label', {}, text,
      select([0, 1, 2, 3, 4, 5].map(n => [String(n), n ? String(n) : 'never']), String(z.cut[i]), v => {
        const next = z.cut.with(i, +v);
        if (!next.some(Boolean)) { say('One way of cutting must stay.'); return DRAW.zones() }
        z.cut = next; changed('zones');
      }, {key: `cut${title}${i}`}))));
  }
  function forgetZones() {        // a refusal on a zone that this scene no longer has
    const ids = zoneIds();
    s.refused = Object.fromEntries(Object.entries(s.refused).map(([e, zones]) => [e, zones.filter(z => ids.includes(z))]).filter(([, zones]) => zones.length));
  }

  function effectList(target, key, title, about, room) {
    const every = book.effects.filter(e => e.room === room), chosen = s[key];
    const locked = room && s.zones.some(lockOf);
    const set = (name, chance) => {
      if (chance) chosen[name] = chance; else { delete chosen[name]; delete s.refused[name] }
      changed(room ? 'room' : 'strip', 'values');
    };
    fill(target, panel(title, `${every.filter(e => e.name in chosen).length} of ${every.length}`), el('p.dim', {}, `${about}.`),
      locked ? el('p.wt', {}, 'They do not play while a zone is locked.') : null,
      row(button('All', () => { for (const e of every) chosen[e.name] ??= 'normal'; changed(room ? 'room' : 'strip', 'values') }, {'aria-label': `All ${title}`}, '.mini'),
        button('None', () => { for (const e of every) { delete chosen[e.name]; delete s.refused[e.name] } changed(room ? 'room' : 'strip', 'values'); }, {'aria-label': `No ${title}`}, '.mini')),
      every.map(e => {
        const on = e.name in chosen, out = e.broken ? 'broken: left out until the restart' : on ? keptOut(e) : '';
        return el('div.fx' + (on && !out ? '' : '.off'), {},
          el('label.ck', {}, el('input', {type: 'checkbox', checked: on, key: 'on' + e.name, onchange: ev => set(e.name, ev.target.checked ? 'normal' : '')}),
            el('span', {}, e.name, ' ', e.flashes ? el('i.fl', {}, 'flashes') : null, out ? el('i.fl.wt', {}, out) : null)),
          on ? select(CHANCE, chosen[e.name], v => set(e.name, v), {key: 'chance' + e.name, 'aria-label': `Chance of ${e.name}`}) : null,
          on && deep.on && !room && s.zones.length > 1 ? el('div.offs', {}, s.zones.filter(z => !lockOf(z)).map(z => {
            const no = s.refused[e.name]?.includes(z.group);
            return button(groupName(z.group), () => {
              const zones = s.refused[e.name] ?? [];
              s.refused[e.name] = no ? zones.filter(g => g !== z.group) : [...zones, z.group];
              if (!s.refused[e.name].length) delete s.refused[e.name];
              changed('strip');
            }, {key: e.name + z.group, 'aria-pressed': !no, 'aria-label': `${e.name} on ${groupName(z.group)}`, title: no ? 'Refused here' : 'Allowed here'}, no ? '.mini.mut' : '.mini.pick');
          })) : null);
      }));
  }

  /* the three shares are kept as percents that make 100 */
  function roomShare() { const {mix, room} = s.shares; return mix + room ? room / (mix + room) : .4 }
  function savedShare() { const {mix, room, saved: v} = s.shares; return mix + room + v ? Math.round(v / (mix + room + v) * 100) : 0 }
  function setShares(percent) {
    const room = Math.round((100 - percent) * roomPart);
    s.shares = {mix: 100 - percent - room, room, saved: percent};
  }

  /* ---- the light, and what the scene would do ---- */
  const light = el('canvas', {role: 'img', 'aria-label': 'The light sent to the lamps'});
  const stage = el('p'), playing = el('div.lk');
  const again = button('New look', () => act('new_look')), copy = button('Save this look as a combination', () => fromStage(where));
  at.side.className = 'eds';
  at.side.append(el('div.pv', {}, el('span.tag', {}, 'Preview Output'), light), stage, playing, row(again, copy), at.tried);
  async function tryIt() {
    const sent = JSON.stringify(s), answer = await act('scene_try', {scene: s}, true);
    if (!alive || sent !== JSON.stringify(s)) return;
    if (!answer.applied) return fill(at.tried, el('h3', {}, 'What it would do'), el('p.wt', {}, answer.message || 'The engine does not answer.'));
    if (answer.problem) return fill(at.tried, el('h3', {}, 'What it would do'), el('p.wt', {role: 'status'}, `It cannot play: ${answer.problem}`));
    const come = Object.entries(answer.effects).sort((a, b) => b[1] - a[1]).filter(([n]) => n !== OFF);
    const never = [...Object.keys(s.strip_effects), ...s.zones.some(lockOf) ? [] : Object.keys(s.room_effects)].filter(n => !(n in answer.effects) && effect(n) && !keptOut(effect(n)));
    fill(at.tried, el('h3', {}, 'What it would do'),
      el('p.dim', {}, `${answer.drawn} changes drawn with these settings: ${count(answer.different, 'different look')}.`),
      el('div.often', {}, come.slice(0, deep.on ? 40 : 6).map(([n, times]) => el('div.f', {}, el('span', {}, n),
        bar(times / answer.drawn), el('output', {}, `${Math.round(times / answer.drawn * 100)} %`)))),
      never.length && never.length < 9 && !s.zones.every(lockOf) ? el('p.dim', {}, `Never came out: ${never.join(', ')}.`) : null,
      el('h3', {}, 'Some of these looks'),
      answer.looks.slice(0, 4).map(l => el('p.look', {}, l.name ? el('b', {}, `${l.name}: `) : null,
        lookLines(l.parts).map(([n, on]) => `${n} ${on}`).join('. '))));
  }
  const bar = part => { const i = el('i'); i.style.width = `${part * 100}%`; return el('span.bar', {}, i) };

  /* ---- the page ---- */
  at.head.className = 'r wrap edh';
  at.head.append(button('◀ All scenes', () => go('')), name, state, el('span.g'), undo,
    where === 'new' ? twice('Throw it away', 'Throw it away?', () => { dropDraft('new'); go('') }) : '', play, save);
  at.strip.classList.add('tallbox');
  at.room.classList.add('tallbox');
  at.combos.classList.add('w3');
  box.append(at.head, el('div.ed', {}, el('div.edm', {}, el('div.stack2.w2', {}, at.zones), el('div.stack2', {}, at.start), at.combos,
    at.strip, at.room, el('div.stack2', {}, at.colors, at.time, at.also, at.fine), el('div.stack2.w3', {}, at.fades, at.values)), at.side));
  for (const draw of Object.values(DRAW)) draw();
  marks();
  tryIt();
  const stop = preview(light);
  if (where === 'new') name.select();
  return {
    update({engine}) {
      if (onStage !== (engine?.scene ?? null)) { onStage = engine?.scene ?? null; marks() }
      const here = onStage === where;
      const text = !engine ? 'The engine does not answer. Your changes are kept here.' : here ? 'This scene is on stage. A change comes on when you press Save.'
        : `On stage now: ${engine.place || 'a room effect'}. Your changes do not touch the lights.`;
      if (stage.textContent !== text) stage.textContent = text;
      again.disabled = !engine || !here;
      copy.disabled = !engine;
      const lines = here ? JSON.stringify(engine.playing) : '';
      if (playing.dataset.lines !== lines) {
        playing.dataset.lines = lines;
        fill(playing, here ? engine.playing.map(({effect: n, strips}) => el('div', {}, el('span.dim', {}, count(strips.length, 'strip')), el('b', {}, n))) : []);
      }
    },
    refresh() {          // the book changed: another screen, or a combination made from here
      if (!isChanged(where)) return redraw();
      for (const key of ['zones', 'combos', 'colors']) DRAW[key]();
      marks();
    },
    close() { alive = false; clearTimeout(timer); stop() },
  };
}

/** The look that is on stage now becomes a new saved look. */
export async function fromStage(back) {
  const answer = await act('look_now');
  if (!answer.applied) return;
  if (answer.kind === 'room') return say('A room effect fills everything. Only strip effects can be a saved look.');
  newLook(back, answer.parts);
}
