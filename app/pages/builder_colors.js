/* Colors: the lists of four colors that scenes draw from. */
import {act, say} from '../link.js';
import {book, button, compare, count, dim, draftOf, dropDraft, el, fill, freeName, isChanged, row, setDraft, swatch, twice} from './builder_parts.js';

const NEW = 'l-new';

export function open(box, {redraw, reload}) {
  function mine(id) {
    const saved = book.color_lists.find(c => c.id === id), c = draftOf(id) ?? structuredClone(saved);
    const scenes = book.scenes.filter(s => s.colors.includes(id)).length;
    const shown = el('div'), state = el('span.wt');
    const changed = () => { compare(id, c, saved); marks() };
    const marks = () => {
      const dirty = !saved || isChanged(id);
      save.disabled = !dirty;
      state.textContent = dirty ? 'not saved yet' : '';
      fill(shown, swatch(c.colors));
    };
    const save = button('Save', async () => {
      const answer = await act('color_list_save', {item: c});
      if (!answer.applied) return;
      say(answer.warning || 'Saved.');
      dropDraft(id);
      reload();
    }, {'aria-label': `Save ${c.name}`}, '.pri');
    const e = el('div.ch.own', {}, shown,
      el('input', {value: c.name, maxLength: 60, 'aria-label': 'Name of the color list', key: 'n' + id, oninput: ev => { c.name = ev.target.value; changed() }}),
      el('div.r', {}, c.colors.map((color, i) => el('input.g', {type: 'color', value: color, 'aria-label': `Color ${i + 1}`, key: id + i,
        oninput: ev => { c.colors[i] = ev.target.value; changed() }}))),
      row(saved ? el('span.lbl', {}, scenes ? `used by ${count(scenes, 'scene')}` : 'not used yet') : null, state, el('span.g'),
        saved ? twice('Delete', scenes ? 'Take it out of these scenes too?' : 'Delete for good?', async () => {
          if ((await act('color_list_delete', {id})).applied) { dropDraft(id); reload() }
        }, {'aria-label': `Delete ${c.name}`}) : button('Throw it away', () => { dropDraft(NEW); redraw() }), save));
    marks();
    return e;
  }
  const add = (name, colors) => { setDraft(NEW, {id: '', version: 0, name: freeName(name, book.color_lists), colors: [...colors]}); redraw() };
  box.append(
    row(button('+ New color list', () => add('New colors', ['#ff0000', '#ffaa00', '#00aaff', '#ffffff']), {disabled: !!draftOf(NEW)}, '.pri'),
      dim('A scene picks the lists it may use. Without a list, the music decides.')),
    el('div.chs', {}, draftOf(NEW) ? mine(NEW) : null, book.color_lists.map(c => mine(c.id))),
    el('h3', {}, 'They come with the app'),
    el('div.chs', {}, book.app_colors.map(c => el('div.ch.own', {}, swatch(c.colors), row(el('b', {}, c.name), el('span.g'),
      button('Copy', () => add(`${c.name} copy`, c.colors), {'aria-label': `Copy ${c.name}`, disabled: !!draftOf(NEW)}))))));
  return {};
}
