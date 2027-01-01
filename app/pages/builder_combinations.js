/* Combinations: the saved looks and the rules that scenes pick, and their editor. */
import {act, say} from '../link.js';
import {fromStage} from './builder_scene.js';
import {FORMS, LEADS, OFF, REST, book, button, combination, compare, count, dim, draftOf, drawing, dropDraft, effect, el, fill, freeName, go,
  groupName, isChanged, panel, row, rule as ruleInWords, select, setDraft, shareOut, stripEffects, twice} from './builder_parts.js';

const NEW = 'c-new';
let back = '';          // the scene that asked for a new combination: it picks it, and we go back there

function start(where, item) {
  back = where || '';
  setDraft(NEW, {id: '', version: 0, ...item, name: freeName(item.name, book.combinations)});
  go(NEW);
}
/** `parts` of a look on stage, or of nothing yet. */
export function newLook(where, parts) {
  const groups = parts ? parts.map(({group, effect: name}) => ({group, effect: name}))
    : [...book.groups.filter(g => g.first).map(g => g.id), REST].map(group => ({group, effect: stripEffects()[0].name}));
  const once = new Map(groups.map(p => [p.group, p]));
  // A zone that was cut in several effects is kept strip by strip.
  const cut = parts?.filter(p => parts.some(o => o !== p && o.group === p.group && o.effect !== p.effect)) ?? [];
  const kept = [...once.values()].filter(p => !cut.some(c => c.group === p.group));
  const single = cut.flatMap(p => p.strips.map(group => ({group, effect: p.effect})));
  start(where, {kind: 'look', name: 'New saved look', parts: [...single, ...kept].sort((a, b) => (a.group === REST) - (b.group === REST))});
}
export const newRules = where => start(where, {kind: 'rules', name: 'New rules', rules: [], twice: 'yes', must: ''});
const usedBy = id => book.scenes.filter(s => s.combinations.includes(id)).map(s => s.name);

export function open(box, {redraw, reload}) {
  const card = c => {
    const scenes = usedBy(c.id);
    return el('div.ch', {}, el('button', {type: 'button', key: c.id, onclick: () => { back = ''; go(c.id) }}, el('b', {}, c.name), dim(combination(c))),
      row(el('span.lbl', {title: scenes.join(', ')}, scenes.length ? `used by ${count(scenes.length, 'scene')}` : 'not used yet'),
        isChanged(c.id) ? el('span.wt', {}, 'not saved yet') : null, el('span.g'),
        twice('Delete', scenes.length ? 'Take it out of these scenes too?' : 'Delete for good?', async () => {
          if ((await act('combination_delete', {id: c.id})).applied) { dropDraft(c.id); reload() }
        }, {'aria-label': `Delete ${c.name}`})));
  };
  const part = (kind, title, about) => {
    const items = book.combinations.filter(c => c.kind === kind);
    return [el('h3', {}, title, ' ', dim(about)), items.length ? el('div.chs', {}, items.map(card)) : el('p.dim', {}, 'None yet.')];
  };
  const unsaved = draftOf(NEW);
  box.append(
    row(button('+ New saved look', () => newLook(''), {}, '.pri'), button('+ New rules', () => newRules(''), {}, '.pri'),
      button('Save what is on stage', () => fromStage('')), dim('Scenes pick from these. Every scene that uses one follows its changes.')),
    unsaved ? row(el('span.wt', {}, `${unsaved.name} is not saved yet.`), button('Go on with it', () => go(NEW)),
      twice('Throw it away', 'Throw it away?', () => { dropDraft(NEW); redraw() })) : '',
    ...part('look', 'Saved looks', 'One effect on each zone, always together.'),
    ...part('rules', 'Rules', 'What goes together, and what never does.'));
}

/* ---- one of them ---- */
function editor_(box, {where, reload, redraw}) {
  const saved = () => book.combinations.find(c => c.id === where);
  const leave = () => { const to = back; back = ''; go(to || 'combinations') };
  if (!saved() && !draftOf(where)) {
    box.append(el('p', {}, 'This combination was deleted.'), button('All combinations', () => go('combinations')));
    return {};
  }
  const opened = structuredClone(saved()), c = draftOf(where) ?? structuredClone(opened), isNew = where === NEW;
  const name = el('input', {value: c.name, maxLength: 60, 'aria-label': 'Name of the combination', oninput: () => { c.name = name.value; changed(false) }});
  const save = button('Save', async () => {
    save.disabled = true;
    const answer = await act('combination_save', {item: c});
    if (!answer.applied) return marks();
    say(answer.warning || 'Saved.');
    dropDraft(where);
    const scene = back && (draftOf(back) ?? structuredClone(book.scenes.find(s => s.id === back)));
    if (isNew && scene && !scene.combinations.includes(answer.item.id)) {
      scene.combinations.push(answer.item.id);
      if (c.kind === 'look' && !scene.shares.saved) scene.shares = {mix: Math.round(scene.shares.mix * .75), room: Math.round(scene.shares.room * .75), saved: 25};
      setDraft(back, scene);
    }
    leave();
    reload();
  }, {}, '.pri');
  const state = el('span.wt'), work = el('section.bx');
  const marks = () => { const dirty = isNew || isChanged(where); save.disabled = !dirty; state.textContent = dirty ? 'not saved yet' : '' };
  const changed = (again = true) => { compare(where, c, opened); if (again) (c.kind === 'look' ? look : rules)(); marks() };

  function look() {
    const groups = c.parts.map(p => p.group), strips = shareOut(groups), covered = strips.flat().length;
    const all = [...book.groups.map(g => [g.id, g.name]), ...book.strips.map(s => [s.id, groupName(s.id), 'One strip']), [REST, 'The rest']];
    const effects = [...stripEffects().map(e => [e.name, e.name]), [OFF, 'Off: no light']];
    const free = all.filter(([id]) => !groups.includes(id));
    fill(work, panel('One effect on each zone', ''),
      c.parts.map((p, i) => el('div.zone', {}, drawing(strips[i]),
        select([...all.filter(([id]) => id === p.group), ...free], p.group, group => { p.group = group; changed() }, {key: 'g' + i, 'aria-label': `Zone ${i + 1}`}),
        el('span.dim', {}, count(strips[i].length, 'strip')),
        select(effects, p.effect, v => { p.effect = v; changed() }, {key: 'e' + i, 'aria-label': `Effect of ${groupName(p.group)}`}),
        button('▲', () => { const [one] = c.parts.splice(i, 1); c.parts.splice(i - 1, 0, one); changed() },
          {disabled: i === 0 || p.group === REST, key: 'up' + p.group, 'aria-label': `${groupName(p.group)} chooses its strips earlier`}, '.mini'),
        button('✕', () => { c.parts.splice(i, 1); changed() }, {key: 'x' + i, 'aria-label': `Take ${groupName(p.group)} away`}, '.mini'))),
      row(select([['', '+ Add a zone'], ...free], '', group => {
        const last = c.parts.at(-1)?.group === REST && group !== REST;
        c.parts.splice(last ? -1 : c.parts.length, 0, {group, effect: stripEffects()[0].name}); changed();
      }, {key: 'add', 'aria-label': 'Add a zone'})),
      covered < book.strips.length ? el('p.wt', {}, `${count(book.strips.length - covered, 'strip')} in no zone: no light there.`)
        : el('p.dim', {}, 'Each zone takes its strips in this order.'));
  }

  function rules() {
    const tags = kind => new Set(stripEffects().concat(book.effects.filter(e => e.room)).flatMap(e => e.tags).filter(t => t.startsWith(kind)));
    const what = [['party', 'Any party effect', 'A kind'], ['calm', 'Any calm effect', 'A kind'],
      ...[...tags('form:')].map(t => [t, FORMS[t.slice(5)] ?? t.slice(5), 'A kind']),
      ...[...tags('lead:')].map(t => [t, `What follows ${LEADS[t.slice(5)] ?? t.slice(5)}`, 'A kind']),
      ...stripEffects().map(e => ['x:' + e.name, e.name, 'A strip effect']),
      ...book.effects.filter(e => e.room).map(e => ['x:' + e.name, e.name, 'A room effect'])];
    const on = [['', 'anywhere'], ...book.groups.map(g => [g.id, 'on ' + g.name])];
    fill(work, panel('What goes together', ''),
      c.rules.map((r, i) => el('div.rul_', {},
        el('p', {}, ruleInWords(r)),
        el('div.ruls', {}, ...[
          select([['same', 'In one look'], ['next', 'From one look to the next']], r.when, v => { r.when = v; changed() }, {key: 'w' + i, 'aria-label': 'When'}),
          select(what, r.a, v => { r.a = v; changed() }, {key: 'a' + i, 'aria-label': 'First effect'}),
          select(on, r.a_on, v => { r.a_on = v; changed() }, {key: 'ao' + i, 'aria-label': 'Where the first one is'}),
          select([['never', 'never with'], ['rarely', 'rarely with'], ['often', 'often with'], ['always', 'always with']].map(([v, t]) => [v, r.when === 'next' ? v + ' then' : t]),
            r.verdict, v => { r.verdict = v; changed() }, {key: 'v' + i, 'aria-label': 'Rule'}),
          select(what, r.b, v => { r.b = v; changed() }, {key: 'b' + i, 'aria-label': 'Second effect'}),
          select(on, r.b_on, v => { r.b_on = v; changed() }, {key: 'bo' + i, 'aria-label': 'Where the second one is'}),
          button('✕', () => { c.rules.splice(i, 1); changed() }, {key: 'x' + i, 'aria-label': `Take away: ${ruleInWords(r)}`}, '.mini')]))),
      row(button('+ Add a rule', () => { c.rules.push({a: 'party', a_on: '', verdict: 'never', b: 'form:wave', b_on: '', when: 'same'}); changed() })),
      el('label.f', {}, el('span', {}, 'The same effect on two zones'), select([['yes', 'as it comes'], ['rarely', 'rarely'], ['never', 'never']], c.twice,
        v => { c.twice = v; changed() }, {key: 'twice'})),
      el('label.f', {}, el('span', {}, 'Every look has at least one'), select([['', 'no matter what'], ...what], c.must, v => { c.must = v; changed() }, {key: 'must'})),
      el('p.dim', {}, 'A party effect is one for strong moments, a calm effect one for calm moments, as you set them on the page Effects.'));
  }

  const scenes = isNew ? [] : usedBy(where);
  box.append(el('div.r.wrap.edh', {}, button(back ? '◀ Back to the scene' : '◀ All combinations', leave), name, state, el('span.g'),
    isNew ? twice('Throw it away', 'Throw it away?', () => { dropDraft(where); leave() }) : button('Duplicate', () => start('', {...structuredClone(c), id: '', version: 0, name: `${c.name} copy`})),
    save), scenes.length ? el('p.dim', {}, `Used by ${scenes.join(', ')}.`) : '', work);
  (c.kind === 'look' ? look : rules)();
  marks();
  if (isNew) name.select();
  return {
    refresh: redraw,
  };
}
export const editor = {open: editor_};
