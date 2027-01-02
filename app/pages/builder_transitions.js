/* Transitions: when each one comes up between two looks. The others play only when a scene or the desk names them. */
import {TRANSITIONS} from '../looks.js';
import {book, el} from './builder_parts.js';
import {openMap} from './when_map.js';
export {openMap};

const title = name => { const text = name.replaceAll('_', ' '); return text[0].toUpperCase() + text.slice(1) };

export const open = (box, {rest}) => openMap(box, {
  kind: 'transitions', what: 'transition', start: rest[0], title,
  items: () => book.transitions.filter(t => t.when),
  about: t => ({
    text: TRANSITIONS[t.name] ?? '',
    extra: () => t.sharp ? {content: el('p.dim', {}, 'It is sharp: a scene with “No flash” never uses it, and neither does a change of a few strips.')} : null,
  }),
});
