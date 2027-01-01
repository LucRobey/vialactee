/* When it comes up, in words. A place on the map is {style: -2 rock .. 2 electronic, moment: -1 calm, 0 any, 1 strong,
   techno: null, or another style for techno alone}. The engine draws with it: transitions/when.py. */
export const COLUMNS = ['Mostly rock', 'More rock', 'Any music', 'More electronic', 'Mostly electronic'];
export const ROWS = [[1, 'Strong'], [0, 'Any energy'], [-1, 'Calm']];
export const MOMENTS = [[-1, 'Calm'], [0, 'Any'], [1, 'Strong']];
/* what the engine hears: [its word, ours, the side of the map] */
const HEARD = {'rock and roll': ['Rock', -1, 'rock'], electro: ['Electronic', 1, 'electronic music'], techno: ['Electronic', 1, 'electronic music'],
  pop: ['Pop', 0, ''], other: ['Another style', 0, '']};
const STYLES = ['mostly with rock', 'more with rock', '', 'more with electronic music', 'mostly with electronic music'];
const WHEN = ['in calm moments', '', 'in strong moments'];
const ENERGY = ['calm', 'normal', 'strong'];
const step = (value, most) => Math.max(-most, Math.min(most, Math.round(value)));
const capital = text => text[0].toUpperCase() + text.slice(1);

/** "mostly with rock, in calm moments" */
export function reason({style, moment}) {
  const music = STYLES[step(style, 2) + 2], when = WHEN[step(moment, 1) + 1];
  return music && when ? `${music}, ${when}` : music || (when ? `more ${when}` : 'with any music');
}
export function sentence(place) {
  const first = place.style || place.moment ? `${capital(reason(place))}.` : 'Fits any music.';
  if (place.techno === null || place.techno === undefined) return first;
  return `${first} On techno: ${STYLES[step(place.techno, 2) + 2].replace('electronic music', 'it') || 'like any music'}.`;
}
/** "Electronic, strong". `hears`: from the engine, null in a silence. */
export function inWords(hears) {
  if (!hears) return 'no music now';
  const style = HEARD[hears.style]?.[0] ?? 'Style not known yet';
  return hears.moment === null ? style : `${style}, ${hears.moment === 0 ? 'normal energy' : ENERGY[hears.moment + 1]}`;
}

/** What a person can ask about an effect that plays now: [button, what it says after, the new place]. */
export function adjustments(place, hears) {
  const [, side = 0, music = ''] = HEARD[hears?.style] ?? [], moment = hears?.moment ?? 0, when = WHEN[moment + 1];
  const own = hears?.style === 'techno' && place.techno !== null && place.techno !== undefined ? 'techno' : 'style';
  const moved = (a, b) => ({...place, [own]: step(place[own] + a * side, 2), moment: step(place.moment + b * moment, 1)});
  const list = [];
  if (side) list.push([`Less with ${music}`, `less with ${music} from now on`, moved(-1, 0)]);
  if (moment) list.push([`Less ${when}`, `less ${when} from now on`, moved(0, -1)]);
  if (side || moment) list.push(['More with this music', 'more with music like this from now on', moved(1, 1)]);
  return list;
}
export const same = (a, b) => a.style === b.style && a.moment === b.moment && (a.techno ?? null) === (b.techno ?? null);

/** What to write in a corner of the map that has nothing near it. */
export function hole(x, y, places, what) {
  if (!y || Math.abs(x) !== 2 || places.some(p => step(p.moment, 1) === y && p.style * x > 0)) return '';
  return `No ${y > 0 ? 'strong' : 'calm'} ${what} for ${x < 0 ? 'rock' : 'electronic music'} yet`;
}
export const boxOf = place => `${step(place.style, 2)},${step(place.moment, 1)}`;
