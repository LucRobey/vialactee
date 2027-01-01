/* The check of the lamps: a person says what they see, and the app finds the colour order and the number of LEDs.
   Each step is first put on the lamps, then on the screen. Nothing is saved before the last answer. */
import {make, parts} from '../make.js';
import {say} from '../link.js';

const NAMES = {R: 'Red', G: 'Green', B: 'Blue', W: 'White'};
const HTML = `
<h3 data-id="step"></h3><div class="look" data-id="question"></div><p class="warn" data-id="warning" role="alert"></p>
<div class="steps" data-id="colors"></div>
<div data-id="ends"><div class="number"><button data-id="less" aria-label="One LED less">−</button>
  <input data-id="count" inputmode="numeric" aria-label="Number of LEDs"><button data-id="more" aria-label="One LED more">+</button></div>
  <button class="pri big" data-id="right"></button></div>
<div class="r"><button data-id="trouble"></button><button data-id="stop">Stop the check</button></div>
<div data-id="helpers" hidden><ul data-id="hints"></ul>
  <div class="r"><button data-id="numbering">Try the other universe numbers</button><button data-id="again">Start the check again</button></div></div>`;

/** `draft` is changed by the answers. keep() saves it, stopped() ends the check. */
export function openCheck(box, {draft, lists, table, keep, ask, take, stopped}) {
  box.innerHTML = HTML;
  const at = parts(box), outputs = () => draft.lamps.map((n, i) => n ? i : -1).filter(i => i >= 0);
  let color, order, seen, output, firsts, busy = false, typing, counting = Promise.resolve(), open = true;
  const me = {begun: false, begin, warn, close() { open = false; clearTimeout(typing); box.replaceChildren() }};
  const onPage = row => row.first + lists.controllers[draft.controller].page_adds;
  const firstsOf = rows => JSON.stringify(rows.map(row => row.first));

  function begin() {
    [color, order, seen, output, firsts] = [0, draft.colour_order, '', undefined, firstsOf(table)];
    return show();
  }
  /** Returns why not, or "". */
  async function show() {
    const colors = output === undefined;
    const answer = await ask({action: 'try', patch: draft, show: colors ? order[color] : output});
    if (!open) return '';
    if (answer.why_not) { say(answer.why_not); return answer.why_not }
    me.begun = true;
    take(answer.state);
    table = answer.state.table;
    at.colors.hidden = !colors;
    at.ends.hidden = colors;
    at.helpers.hidden = true;
    if (colors) {
      at.step.textContent = `Color ${color + 1} of ${order.length}`;
      question('Look at the lamps. What color do you see?');
      at.colors.replaceChildren(...'RGBW'.split('').filter(l => order.includes(l)).map(l => make('button', {textContent: NAMES[l], onclick: () => answered(l)})));
      at.trouble.textContent = 'Nothing, or several colors';
    } else {
      const all = outputs(), lamps = draft.lamps[output];
      at.step.textContent = `Output ${output + 1}`;
      question(lamps === 1 ? 'Only the first LED is on, in green.' : 'The first LED is green and the last one is red. All the others are off.',
        'No red one? Press −. LEDs left after the red one? Press +.', moved());
      if (document.activeElement !== at.count) at.count.value = lamps;
      at.right.textContent = all.indexOf(output) < all.length - 1 ? 'Yes, next output' : 'Yes, save';
      at.trouble.textContent = 'I see something else';
    }
    return '';
  }
  const question = (...lines) => at.question.replaceChildren(...lines.filter(Boolean).map(textContent => make('p', {textContent})));
  /** Another number of LEDs can move the universes of the next output. */
  const moved = () => firstsOf(table) === firsts ? ''
    : `Change the universes on the controller's own page: ${table.map(row => `output ${row.output} starts at ${onPage(row)}`).join(', ')}.`;

  function warn({lamps}, {guard, lost}) {
    const text = lost ? 'No contact with Light Guard.' : guard?.blackout ? 'Blackout is on: press it again, at the bottom.'
      : guard?.master === 0 ? 'Master is at 0: raise it, at the bottom.'
      : (guard?.lamps ?? lamps) === false ? 'The controller does not answer. Look at its cable, its power and its address.' : '';
    if (at.warning.textContent !== text) at.warning.textContent = text;
  }

  async function answered(letter) {
    if (busy) return;               // two quick presses are not two answers
    busy = true;
    try {
      seen += letter;
      color++;
      if (color === order.length) {
        const answer = await ask({action: 'colours', patch: draft, seen});
        if (!open) return;
        if (answer.why_not) { await begin(); say(answer.why_not); return }
        draft.colour_order = answer.patch.colour_order;
        output = outputs()[0];
      }
      if (await show()) { color--; seen = seen.slice(0, -1); if (output !== undefined) { output = undefined; draft.colour_order = order } }
    } finally { busy = false }
  }
  at.right.onclick = async () => {
    if (busy) return;
    busy = true;
    try {
      clearTimeout(typing);
      if (whole(at.count.value) > 0) await setCount(whole(at.count.value));
      await counting;
      const all = outputs(), next = all[all.indexOf(output) + 1], before = output;
      if (next === undefined) { await keep(); return }
      output = next;
      if (await show()) output = before;
    } finally { busy = false }
  };
  const whole = text => /^\d+$/.test(text.trim()) ? +text : 0;
  async function setCount(value) {
    const before = draft.lamps[output];
    if (!open || value === before) return;
    draft.lamps[output] = value;
    at.count.value = value;
    if (await show()) { draft.lamps[output] = before; at.count.value = before }
  }
  const count = change => { counting = counting.then(() => setCount(change())) };
  at.less.onclick = () => count(() => Math.max(1, draft.lamps[output] - 1));
  at.more.onclick = () => count(() => draft.lamps[output] + 1);
  at.count.oninput = () => {
    clearTimeout(typing);
    typing = setTimeout(() => { if (whole(at.count.value) > 0) count(() => whole(at.count.value)) }, 700);
  };

  at.trouble.onclick = () => {
    const white = draft.colour_order.length === 4;
    const row = table.find(one => one.output === output + 1);
    at.hints.replaceChildren(...[row && `Nothing on this output: on the controller's own page, its first universe must be ${onPage(row)}.`,
      'Nothing: look at the power of the LEDs and at the cable between them and the controller.',
      `Several colors at once: look at the LED type, here and on the controller's own page. You chose ${lists.leds[draft.led].name}, ${white ? 'with' : 'without'} a white LED.`,
      'Light in the wrong place: some controllers count their universes from 0 and others from 1.'].filter(Boolean).map(textContent => make('li', {textContent})));
    at.numbering.hidden = !!draft.universes;
    at.helpers.hidden = !at.helpers.hidden;
  };
  at.numbering.onclick = async () => {
    draft.numbering = 1 - draft.numbering;
    if (await show()) { draft.numbering = 1 - draft.numbering; return }
    firsts = firstsOf(table);           // only our numbers changed
    await show();
    say(`The first universe is now ${draft.numbering}.`);
  };
  at.again.onclick = begin;
  at.stop.onclick = () => stopped();
  return me;
}
