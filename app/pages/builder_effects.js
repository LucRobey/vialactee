/* Effects: the settings of each effect, and below them the music it follows. A setting reaches the lights at once. */
import {act} from '../link.js';
import {preview} from '../preview.js';
import {FOLLOWS, HEARS} from '../effect_music.js';
import {book, button, dim, effect, el, fill, go, row, select, settingsForm, twice} from './builder_parts.js';
import {newScene} from './builder.js';

const KINDS = [['all', 'All'], ['strip', 'Strip'], ['room', 'Room']];
let search = '', kind = 'all';

const trust = score => score === null ? dim('not measured')
  : el('span.tru', {}, el('span.bar', {}, Object.assign(el('i' + (score >= 80 ? '' : score >= 60 ? '.mid' : '.bad')), {style: `width:${score}%`})),
    el('b', {}, String(score)), el(score >= 60 ? 'span.dim' : 'span.warn', {}, score >= 80 ? 'good' : score >= 60 ? 'some errors' : 'not reliable yet'));
/* the short list: what an effect does without beat or sound is in the table */
function reactsTo(keys) {
  const names = keys.filter(k => !['nobeat', 'silence', 'trust', 'sync', 'kickp'].includes(k)).map(k => HEARS[k][0]);
  return names.length > 5 ? `${names.slice(0, 4).join(', ')} and ${names.length - 4} more` : names.join(', ') || 'silence only';
}

export function open(box, {rest, reload}) {
  const one = effect(rest[0]) ?? book.effects[0], list = el('div.list.sc'), playing = el('span');
  function names() {
    const found = book.effects.filter(e => e.name.toLowerCase().includes(search.toLowerCase()) && (kind === 'all' || (kind === 'room') === e.room));
    fill(list, found.map(e => button(e.name, () => go(`effects/${encodeURIComponent(e.name)}`), {'aria-current': e === one ? 'true' : null}, '.li' + (e === one ? '.on' : ''))),
      found.length ? null : el('p.dim', {}, 'No effect has this name.'));
  }
  const settings = el('div');
  function form() {
    fill(settings, settingsForm(one.name, one.values, async (key, value) => {
      const answer = await act('effect_setting', {effect: one.name, key, value});
      if (answer.applied) one.values[key] = answer.value;
      else form();
    }), one.settings.length ? twice('Factory values', 'Lose your values?', async () => {
      const answer = await act('effect_factory', {effect: one.name});
      if (answer.applied) { one.values = answer.values; form() }
    }) : null);
  }
  const follows = (FOLLOWS[one.name] ?? '').split(' ').filter(k => k in HEARS), light = el('canvas', {role: 'img', 'aria-label': 'The light sent to the lamps'});
  const own = book.scenes.filter(s => s.settings[one.name]).map(s => s.name);
  box.append(el('div.pe.eff', {},
    el('div', {}, el('div.r', {}, el('input.g', {type: 'search', value: search, placeholder: 'Search an effect', 'aria-label': 'Search an effect',
      oninput: e => { search = e.target.value; names() }}), select(KINDS, kind, v => { kind = v; names() }, {'aria-label': 'Kind of effect'})), list),
    el('div', {}, el('div.pv', {}, el('span.tag', {}, 'Preview Output'), light),
      el('div.r.wrap', {}, el('b.nm', {}, one.name), playing),
      one.broken ? el('p.wt', {}, `This effect broke. It is left out until the engine starts again.`) : '',
      el('p', {}, follows.length ? 'Reacts to: ' : '', follows.length ? el('b', {}, reactsTo(follows)) : '', follows.length ? '. ' : '',
        one.room ? 'Room effect: one picture on everything.' : 'Strip effect: one for each strip.', one.flashes ? ' It flashes.' : ''),
      row(button('Make a scene with it', () => newScene({...book.blank, strip_effects: one.room ? {} : {[one.name]: 'normal'},
        room_effects: one.room ? {[one.name]: 'normal'} : {}}, one.name))),
      el('h3', {}, 'Settings'), settings,
      own.length ? el('p.dim', {}, `${own.join(', ')}: this scene keeps its own values.`) : '',
      el('h3', {}, 'The music it follows'),
      follows.length ? el('div.sc', {}, el('table.reads', {}, el('thead', {}, el('tr', {}, ['Variable', 'What it says', 'Trust'].map(t => el('th', {scope: 'col'}, t)))),
        el('tbody', {}, follows.map(k => el('tr', {}, el('td', {}, el('b', {}, HEARS[k][0])), el('td', {}, HEARS[k][1]), el('td', {}, trust(HEARS[k][2]))))))) : el('p.dim', {}, 'Not measured yet.'),
      follows.length ? el('p.dim', {}, 'Trust: out of 100, on 20 songs, measured on 23 December 2026.') : '')));
  names();
  form();
  list.querySelector('.on')?.scrollIntoView({block: 'nearest'});
  const stop = preview(light);
  return {
    update({engine}) {
      const on = engine?.playing.some(p => p.effect === one.name);
      playing.className = on ? 'live_' : 'dim';
      playing.textContent = on ? 'on stage now' : 'not on stage now';
    },
    refresh() {          // another screen changed something: do not touch a slider in use
      const again = effect(one.name);
      if (again && JSON.stringify(again.values) !== JSON.stringify(one.values) && !settings.contains(document.activeElement)) { one.values = again.values; form() }
    },
    close: stop,
  };
}
