/* The LED output (light_guard/patch_desk.py): the controller and the LEDs, whether the controller answers, and
   the light sent to each output. A choice is a draft until Save. Light Guard checks it, and says why not. */
import {now, post, read, readBytes, say} from '../link.js';
import {make, parts} from '../make.js';
import {openCheck} from './devices_check.js';
import {sign} from './devices.js';

const LOOK_EVERY = 2000, LIGHT_EVERY = 100, SEARCH_WAIT = 9000;
const WORDS = ['No contact with Light Guard. Press again.', 'Not saved. The light still goes to '];

const HTML = `
<h2>LED output</h2><p class="now" data-id="now">…</p><p class="sg" data-id="says" role="status"></p>
<div class="outs" data-id="outs"></div>
<div data-id="form" hidden><h3>Where the light goes</h3>
  <label class="f"><span>Controller</span><select data-id="controller"></select></label>
  <label class="f"><span>LEDs</span><select data-id="led"></select></label>
  <div class="r"><button data-id="search">Search for controllers</button><button data-id="check">Check the lamps</button></div>
  <div class="found" data-id="found"></div>
  <div class="save" data-id="save" hidden><p data-id="unsaved"></p><p class="warn" data-id="wrong" role="alert"></p>
    <div class="r"><button class="pri" data-id="checkfirst">Check the lamps, then save</button><button data-id="keep">Save</button><button data-id="cancel">Cancel</button></div></div>
  <details data-id="deep"><summary>Deep settings</summary>
    <label class="f" data-id="address"><span>Address</span><input data-id="ip" inputmode="decimal" autocomplete="off" spellcheck="false"></label>
    <p class="dim" data-id="help"></p>
    <div data-id="lamps"></div>
    <label class="f"><span>Color order</span><select data-id="order"></select></label>
    <label class="f"><span>Universes</span><select data-id="numbering"><option value="1">Automatic, the first one is 1</option>
      <option value="0">Automatic, the first one is 0</option><option value="own">I choose</option></select></label>
    <div data-id="universes"></div>
    <div data-id="ownbox"><h3>To choose on the controller's own page</h3>
      <p class="dim">Open the address of the controller in a browser. The app cannot do it for you.</p><ul data-id="own"></ul></div>
    <div class="sc"><table><thead><tr><th>Output</th><th>LEDs</th><th>Universes</th><th data-id="ownhead">On its own page</th></tr></thead><tbody data-id="table"></tbody></table></div>
  </details></div>
<div data-id="busy" hidden><h3>Check the lamps</h3><p>The lamps are being checked on another screen.</p><div class="r"><button data-id="end">Stop the check</button></div></div>
<div data-id="test" hidden></div>`;

const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const orders = letters => letters.length === 1 ? [letters]
  : [...letters].flatMap(one => orders(letters.replace(one, '')).map(rest => one + rest));
/* What is not a number is refused by Light Guard, with a clear sentence. */
const whole = text => /^\d+$/.test(text.trim()) ? +text : -1;

/** One wish for the patch. Always an answer, with why_not when it is not done. */
async function patchDo(wish, wait) {
  try { return await post('/patch/do', wish, wait) } catch { return {why_not: WORDS[0]} }
}

export function openOutput(box) {
  box.innerHTML = HTML;
  const at = parts(box);
  let going = true, lists = null, state = null, draft = null, table = [], asked = 0, strips = [], checking = null;

  /* ---- what is in use ---- */
  function take(next) {
    if (!next || !going) return;
    const changed = !state || !same(state.kept, next.kept) || !same(state.most, next.most), mine = draft && !same(draft, state.kept);
    state = next;
    if (changed) {
      draft = structuredClone(state.kept);
      if (mine && !checking) say('This was changed on another screen.');
      if (!checking) showForm();
    }
    showUse();
  }
  function showUse() {
    if (!state || !lists) return;
    const {kept} = state, all = kept.lamps.reduce((sum, n) => sum + n, 0), led = lists.leds[kept.led].name;
    const what = `${all} ${led.replace('Other, ', '')} ${all === 1 ? 'LED' : 'LEDs'}.`;
    const lamps = now.lost ? null : now.guard?.lamps ?? state.lamps;
    at.now.textContent = lists.controllers[kept.controller].name;
    if (now.lost) sign(at.says, 'idle', 'No answer.', 'No contact with Light Guard.');
    else if (kept.controller === 'simulated') sign(at.says, 'idle', 'Simulated.', `No real lamp receives the light. ${what}`);
    else if (lamps) sign(at.says, 'good', 'Controller answering.', `${what} Address ${kept.controller_ip}.`);
    else if (lamps === false) sign(at.says, 'bad', 'The controller does not answer.', `Look at its network cable and its power. Address ${kept.controller_ip}.`);
    else sign(at.says, 'idle', 'Waiting for the controller.', '');
    at.form.hidden = !!checking || state.trying;
    at.busy.hidden = !!checking || !state.trying;
    at.test.hidden = !checking;
    checking?.warn(state, now);
  }

  /* ---- the choice ---- */
  const field = (name, value, change) => {
    const input = make('input', {value, inputMode: 'numeric', autocomplete: 'off'});
    input.oninput = () => { change(whole(input.value)); look() };
    return make('label', {className: 'f'}, make('span', {textContent: name}), input);
  };
  function showForm() {
    const {controller, led, colour_order: order, universes} = draft, about = lists.controllers[controller];
    at.controller.value = controller;
    at.led.value = led;
    at.ip.value = draft.controller_ip;
    at.address.hidden = controller === 'simulated';
    at.help.textContent = about.help;
    at.help.hidden = !about.help;
    at.order.replaceChildren(...orders(order.length === 4 ? 'RGBW' : 'RGB').map(o => new Option(o, o)));
    at.order.value = order;
    at.numbering.value = universes ? 'own' : draft.numbering;
    const used = draft.lamps.map((_, i) => i).filter(i => state.most[i]);
    at.lamps.replaceChildren(...used.map(i => field(`LEDs, output ${i + 1}`, draft.lamps[i], n => { draft.lamps[i] = n })));
    at.universes.replaceChildren(...(universes ? used : []).map(i => field(`First, output ${i + 1}`, universes[i], n => { universes[i] = n })));
    at.ownbox.hidden = !about.own_page.length;
    at.own.replaceChildren(...about.own_page.map(textContent => make('li', {textContent})));
    look();
  }
  function darkOutputs() {
    const {outputs, name} = lists.controllers[draft.controller], dark = draft.lamps.map((n, i) => !n && state.most[i] && i + 1).filter(Boolean);
    if (!dark.length) return '';
    return ` ${dark.some(o => o > outputs) ? `${name} has ${outputs} ${outputs === 1 ? 'output' : 'outputs'}: the` : 'The'} strips on output ${dark.join(', ')} stay dark.`;
  }
  /** Light Guard checks the draft and says its universes. An old answer never wins over a newer choice. */
  async function look() {
    const mine = ++asked, changed = !same(draft, state.kept);
    at.save.hidden = !changed;
    at.check.hidden = changed || draft.controller === 'simulated';
    at.checkfirst.hidden = draft.controller === 'simulated';
    at.unsaved.textContent = `${WORDS[1]}${lists.controllers[state.kept.controller].name}, with ${lists.leds[state.kept.led].name.replace('Other, ', '')} LEDs.${darkOutputs()}`;
    const answer = await patchDo({action: 'look', patch: draft});
    if (mine !== asked || !going) return;
    at.wrong.textContent = answer.why_not;
    at.keep.disabled = at.checkfirst.disabled = at.check.disabled = !!answer.why_not;
    table = answer.table || [];
    const adds = lists.controllers[draft.controller].page_adds, span = (a, b) => a === b ? a : `${a} to ${b}`;
    at.ownhead.hidden = !adds;
    at.table.replaceChildren(...table.map(row => make('tr', {}, ...[row.output, row.lamps, span(row.first, row.last),
      ...(adds ? [span(row.first + adds, row.last + adds)] : [])]
      .map(textContent => make('td', {textContent})))));
  }
  /** Another controller, or other LEDs: as many lamps as it takes. */
  function fit() {
    const {outputs} = lists.controllers[draft.controller], most = lists.per_output[draft.controller][draft.led];
    draft.lamps = state.most.map((all, i) => i < outputs ? Math.min(state.kept.lamps[i] || all, most) : 0);
    draft.universes = null;
  }
  function useController(controller, address) {
    const before = draft.controller;
    draft.controller = controller;
    draft.controller_ip = address ?? lists.controllers[controller].address
      ?? (state.kept.controller !== 'simulated' ? state.kept.controller_ip : before === 'simulated' ? '' : draft.controller_ip);
    if (controller !== before) draft.numbering = (controller === state.kept.controller ? state.kept : lists.controllers[controller]).numbering;
    if (same([controller, draft.led], [state.kept.controller, state.kept.led])) {
      Object.assign(draft, structuredClone({lamps: state.kept.lamps, universes: state.kept.universes}));
    } else fit();
    showForm();
    if (!draft.controller_ip) at.deep.open = true;
  }
  at.controller.onchange = () => useController(at.controller.value);
  at.led.onchange = () => {
    draft.led = at.led.value;
    draft.colour_order = draft.led === state.kept.led ? state.kept.colour_order : lists.leds[draft.led].colour_order;
    useController(draft.controller, draft.controller_ip);
  };
  at.order.onchange = () => { draft.colour_order = at.order.value; look() };
  at.ip.oninput = () => { draft.controller_ip = at.ip.value.trim(); look() };
  at.numbering.onchange = () => {
    const own = at.numbering.value === 'own';
    draft.universes = own ? draft.lamps.map((_, i) => table.find(row => row.output === i + 1)?.first ?? 0) : null;
    if (!own) draft.numbering = +at.numbering.value;
    showForm();
  };

  at.search.onclick = async () => {
    at.search.disabled = true;
    at.search.textContent = 'Searching...';
    const {why_not, found = []} = await patchDo({search: true}, SEARCH_WAIT);
    at.search.disabled = false;
    at.search.textContent = 'Search again';
    if (why_not) return say(why_not);
    at.found.replaceChildren(...found.map(one => make('button', {textContent: `${one.name}, ${one.address}`, onclick: () => {
      useController(one.controller || (draft.controller === 'simulated' ? 'other' : draft.controller), one.address);
      at.found.replaceChildren();
      say(same(draft, state.kept) ? `${one.name} is already in use.` : `${one.name} chosen.`);
    }})));
    if (found.length) return;
    at.found.append(make('p', {className: 'warn', textContent: 'No controller answered. Look at its cable and its power, or type its address in Deep settings.'}));
    at.deep.open = true;
  };
  at.keep.onclick = keep;
  at.cancel.onclick = () => { draft = structuredClone(state.kept); at.found.replaceChildren(); showForm() };
  async function keep() {
    const answer = await patchDo({action: 'keep', patch: draft});
    if (answer.why_not) { say(answer.why_not); return false }
    endCheck();
    take(answer.state);
    at.found.replaceChildren();
    showForm();
    say(`Saved. The light goes to: ${lists.controllers[draft.controller].name}.`);
    return true;
  }

  /* ---- the check ---- */
  function endCheck() { checking?.close(); checking = null }
  at.check.onclick = at.checkfirst.onclick = async () => {
    const mine = checking = openCheck(at.test, {draft, lists, table, keep, ask: patchDo,
      take: next => { state = next }, stopped: stopCheck});
    const why_not = await mine.begin();
    if (why_not && checking === mine) { say(why_not); endCheck() }
    showUse();
  };
  async function stopCheck(told) {
    if (!told) {
      const answer = await patchDo({action: 'cancel'});
      if (answer.why_not) return say(answer.why_not);
      state = answer.state;
    }
    endCheck();
    draft = structuredClone(state.kept);
    showForm();
    showUse();
    say(told || 'Nothing was saved. The show is back on the lamps.');
  }
  at.end.onclick = async () => {
    const answer = await patchDo({action: 'cancel'});
    say(answer.why_not || 'Nothing was saved. The show is back on the lamps.');
    take(answer.state);
  };

  /* ---- stay in contact ---- */
  async function beat() {
    if (!going) return;
    try {
      lists ||= await loadLists();
      const mine = checking, next = mine ? (await patchDo({action: 'here'})).state : await read('/patch/state');
      if (!going) return;
      if (next && mine === checking) {
        if (mine?.begun && !next.trying) { state = next; stopCheck('The check stopped. Nothing was saved.') } else take(next);
      }
    } catch { /* told by the line at the top */ }
    setTimeout(beat, LOOK_EVERY);
  }
  async function loadLists() {
    const value = await read('/patch/lists');
    at.controller.replaceChildren(...Object.entries(value.controllers).map(([key, {name}]) => new Option(name, key)));
    at.led.replaceChildren(...Object.entries(value.leds).map(([key, {name}]) => new Option(name, key)));
    return value;
  }

  /* ---- the light sent to each output, as bright as in Preview Output ---- */
  async function light() {
    if (!going) return;
    try {
      if (!document.hidden && state) {
        const bytes = await readBytes('picture');
        if (bytes.length !== 3 * strips.reduce((sum, s) => sum + s.lamps, 0)) strips = await read('strips');
        else drawLight(bytes);
      }
    } catch { at.outs.querySelectorAll('canvas').forEach(c => c.getContext('2d').clearRect(0, 0, c.width, c.height)) }     // never an old light
    setTimeout(light, LIGHT_EVERY);
  }
  function drawLight(bytes) {
    const lamps = state.trying ? state.patch.lamps : state.kept.lamps, rows = state.most.map((all, i) => [i + 1, all, lamps[i]]).filter(([, all]) => all);
    const wanted = JSON.stringify(rows);
    if (at.outs.dataset.rows !== wanted) {
      at.outs.dataset.rows = wanted;
      at.outs.replaceChildren(...rows.map(([output, , n]) => {
        const canvas = make('canvas', {data: {output}});
        canvas.setAttribute('role', 'img');
        canvas.setAttribute('aria-label', `Light sent to output ${output}`);
        return make('div', {}, make('span', {textContent: `Output ${output}`}), canvas,
          make('span', {className: 'num', textContent: n ? `${n} ${n === 1 ? 'LED' : 'LEDs'}` : 'dark'}));
      }));
    }
    const starts = {}, more = 100 / Math.max(1, now.guard?.limit ?? 100);
    let lamp = 0;
    for (const strip of strips) { starts[strip.output] ??= lamp; lamp += strip.lamps }
    for (const canvas of at.outs.querySelectorAll('canvas')) {
      const output = +canvas.dataset.output, n = lamps[output - 1], sharp = Math.min(2, devicePixelRatio || 1), wide = canvas.clientWidth;
      canvas.width = Math.round(wide * sharp);
      canvas.height = Math.round(canvas.clientHeight * sharp);
      const pen = canvas.getContext('2d'), dots = Math.min(n, Math.floor(wide / 6));
      pen.scale(sharp, sharp);
      for (let i = 0; i < dots; i++) {
        const one = starts[output] + (dots > 1 ? Math.round(i * (n - 1) / (dots - 1)) : 0);      // the first and the last are always there
        const [r, g, b] = [0, 1, 2].map(c => Math.min(255, bytes[one * 3 + c] * more) | 0);
        pen.fillStyle = r + g + b ? `rgb(${r},${g},${b})` : '#1b1d20';
        pen.fillRect(i * 6, canvas.clientHeight / 2 - 2, 4, 4);
      }
    }
  }

  beat();
  light();
  return {
    update: showUse,
    close() {
      going = false;
      if (checking) { endCheck(); patchDo({action: 'cancel'}) }         // another page of the app was opened
    },
  };
}
