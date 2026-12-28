/* The scenes as buttons, in the order of the Scene List. Used by the two decks and by the phone. */
import {make} from '../make.js';

/** Returns show(scenes, chosen, other): `chosen` is the one of this deck, `other` the one of the other deck. */
export function sceneButtons(box, pick) {
  let names = '';
  return (scenes, chosen, other = null) => {
    if (names !== JSON.stringify(scenes)) {
      names = JSON.stringify(scenes);
      box.replaceChildren(...scenes.map(name => make('button', {textContent: name, onclick: () => pick(name)})));
    }
    [...box.children].forEach((button, i) => {
      button.setAttribute('aria-pressed', scenes[i] === chosen);
      button.classList.toggle('other', scenes[i] === other && scenes[i] !== chosen);
    });
  };
}
