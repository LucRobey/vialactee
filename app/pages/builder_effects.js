/* Effects: when each one comes up, on a map, and under Deep settings how it moves and the music it follows.
   A setting reaches the lights at once. */
import {act} from '../link.js';
import {preview} from '../preview.js';
import {FOLLOWS, HEARS} from '../effect_music.js';
import {EFFECTS} from '../looks.js';
import {COLUMNS} from '../when.js';
import {book, button, deep, effect, el, fill, row, select, settingsForm, twice} from './builder_parts.js';
import {newScene} from './builder.js';
import {openMap} from './when_map.js';
export {openMap};

const GROUPS = [['strip', 'Strip effects', e => !e.room], ['room', 'Room effects', e => e.room]];
const TECHNO = [['', 'Like other electronic music'], ...COLUMNS.map((text, i) => [String(i - 2), i === 2 ? 'Any music' : `As if it were ${text.toLowerCase()}`])];

/* what an effect does without beat or sound is in the list under Deep settings */
function reactsTo(keys) {
  const names = keys.filter(k => !['nobeat', 'silence', 'trust', 'sync', 'kickp'].includes(k)).map(k => HEARS[k][0]);
  return names.length > 5 ? `${names.slice(0, 4).join(', ')} and ${names.length - 4} more` : names.join(', ') || 'silence only';
}
const trust = score => score === null ? 'not measured' : `${score}, ${score >= 80 ? 'good' : score >= 60 ? 'some errors' : 'not reliable yet'}`;

export function open(box, {rest}) {
  return openMap(box, {
    kind: 'effects', what: 'effect', start: rest[0], groups: GROUPS,
    items: () => book.effects,
    about: one => ({
      text: EFFECTS[one.name] ?? '',
      now: engine => engine?.playing.some(p => p.effect === one.name) ? 'on stage now' : 'not on stage now',
      extra: move => under(one.name, move),
    }),
  });
}

/* ---- under the two settings of an effect ---- */
function under(name, move) {
  const one = effect(name), follows = (FOLLOWS[name] ?? '').split(' ').filter(k => k in HEARS);
  const settings = el('div'), light = el('canvas', {role: 'img', 'aria-label': 'The light sent to the lamps'});
  let stop = () => {}, at = one.when;
  const techno = select(TECHNO, '', value => move({...at, techno: value === '' ? null : +value}), {'aria-label': 'On techno'});
  function form() {
    const {values, settings: list} = effect(name);
    fill(settings, settingsForm(name, values, async (key, value) => {
      const answer = await act('effect_setting', {effect: name, key, value});
      if (answer.applied) effect(name).values[key] = shown[key] = answer.value;
      else form();
    }), list.length ? twice('Factory values', 'Lose your values?', async () => {
      const answer = await act('effect_factory', {effect: name});
      if (answer.applied) { effect(name).values = answer.values; form() }
    }) : null);
    shown = {...values};
  }
  let shown = {};
  const own = book.scenes.filter(s => s.settings[name]).map(s => s.name);
  const inside = el('div.wdeep', {},
    el('label.f', {}, el('span', {}, 'On techno'), techno),
    el('h3', {}, 'How it moves'), el('div.pv', {}, el('span.tag', {}, 'Preview Output'), light), settings,
    own.length ? el('p.dim', {}, `${own.join(', ')}: this scene keeps its own values.`) : '',
    el('h3', {}, 'The music it follows'),
    follows.length ? el('dl.wreads', {}, follows.flatMap(k => [el('dt', {}, HEARS[k][0], el('span.dim', {}, `trust: ${trust(HEARS[k][2])}`)), el('dd', {}, HEARS[k][1])])) : el('p.dim', {}, 'Not measured yet.'),
    follows.length ? el('p.dim', {}, 'Trust: out of 100, on 20 songs, measured on 23 December 2026.') : '');
  const more = button('Deep settings', () => { deep.on = !deep.on; show() }, {'aria-expanded': false});
  function show() {
    inside.hidden = !deep.on;
    more.classList.toggle('on', deep.on);
    more.setAttribute('aria-expanded', deep.on);
    stop();
    stop = deep.on ? preview(light) : () => {};
  }
  form();
  show();
  return {
    content: el('div', {},
      one.broken ? el('p.wt', {}, 'This effect broke. It is left out until the engine starts again.') : '',
      el('p', {}, follows.length ? 'Reacts to: ' : '', follows.length ? el('b', {}, reactsTo(follows)) : '', follows.length ? '. ' : '',
        one.room ? 'Room effect: one picture on everything.' : 'Strip effect: one for each strip.', one.flashes ? ' It flashes.' : ''),
      row(more, button('Make a scene with it', () => newScene({...book.blank, strip_effects: one.room ? {} : {[name]: 'normal'},
        room_effects: one.room ? {[name]: 'normal'} : {}}, name))), inside),
    place(now) { at = now; techno.value = now.techno === null || now.techno === undefined ? '' : String(Math.round(now.techno)) },
    refresh() {          // do not touch a slider in use
      if (effect(name) && JSON.stringify(effect(name).values) !== JSON.stringify(shown) && !settings.contains(document.activeElement)) form();
    },
    close: () => stop(),
  };
}
