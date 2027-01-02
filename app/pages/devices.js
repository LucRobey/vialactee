/* Sound and lamps: where the music comes from, where the light goes, and whether both work.
   The two halves know nothing of each other. The right one also works while the engine is stopped. */
import {make} from '../make.js';
import {openInput} from './devices_input.js';
import {openOutput} from './devices_output.js';

export function open(box) {
  box.className = 'dev';
  const left = make('section', {className: 'pn', ariaLabel: 'Audio input'}), right = make('section', {className: 'pn', ariaLabel: 'LED output'});
  box.append(left, right);
  const halves = [openInput(left), openOutput(right)];
  return {
    update: state => halves.forEach(half => half.update?.(state)),
    close: () => halves.forEach(half => half.close()),
  };
}

/** One line that says if it works: `kind` is good, bad or idle. */
export function sign(line, kind, short, more) {
  const text = `${short} ${more}`.trim();
  line.className = `sg ${kind}`;
  if (line.textContent.trim() !== text) line.replaceChildren(make('b', {textContent: short}), ` ${more}`);      // read aloud once
}
