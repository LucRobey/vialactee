/* Talks with Light Guard (the light, the PIN) and, through it, with the engine (scenes, music).
   `now` holds the last answers. Pages read it in their update(), and call wish() or act(). */
const EVERY = 500, LOST_AFTER = 3000, WAIT = 2800;

export const now = {
  guard: null,        // Light Guard: blackout, plain, master, limit, lamps, playing...
  engine: null,       // the engine, or null while it does not answer
  lost: false,        // no contact with Light Guard itself
};

const watchers = new Set();
export const watch = f => { watchers.add(f); return () => watchers.delete(f) };
const tell = () => watchers.forEach(f => f(now));

let heard = performance.now(), clocks = [], order = 0, shown = 0, engineOrder = 0, engineShown = 0;
let onDoor = () => {}, onSay = () => {};
export const listen = (door, say) => { onDoor = door; onSay = say };
export const say = text => onSay(text);

async function call(path, body, wait = WAIT) {
  const options = {signal: AbortSignal.timeout(wait)};
  if (body !== undefined) Object.assign(options, {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)});
  const answer = await fetch(path, options);
  if (answer.status === 401) { onDoor(true); throw new Error('PIN') }
  return answer;
}

/* An older answer that arrives late never wins. */
function takeGuard(value, number) {
  heard = performance.now();
  now.lost = false;
  if (number > shown) { shown = number; now.guard = value }
  tell();
}
function takeEngine(value, number) {
  if (number > engineShown) { engineShown = number; now.engine = value }
  tell();
}

async function lookAtGuard() {
  const start = performance.now(), number = ++order;
  try {
    const answer = await call('/state');
    if (!answer.ok) return;
    const value = await answer.json(), end = performance.now();
    // The fastest answers tell best how the two clocks differ. Used by Tap.
    clocks = [...clocks, [end - start, value.clock - (start + end) / 2000]].slice(-20);
    onDoor(false);
    takeGuard(value, number);
  } catch { /* told below, when it lasts */ }
}
async function lookAtEngine() {
  const number = ++engineOrder;
  try {
    const answer = await call('engine/state');
    takeEngine(answer.ok ? await answer.json() : null, number);
  } catch (error) { if (error.message !== 'PIN') takeEngine(null, number) }
}
const again = (look, time) => look().finally(() => setTimeout(again, time, look, time));

export function start() {
  again(lookAtGuard, EVERY);
  again(lookAtEngine, EVERY);
  setInterval(() => {
    if (!now.lost && performance.now() - heard > LOST_AFTER) { now.lost = true; now.engine = null; tell() }
  }, 500);
}
export const lookNow = () => Promise.all([lookAtGuard(), lookAtEngine()]);

/** Something Light Guard does itself, such as {blackout: true}. Returns true when it is done. */
export async function wish(what) {
  try {
    const answer = await call('/do', what);
    const {why_not, state} = await answer.json();
    takeGuard(state, ++order);
    say(why_not);
    return !why_not;
  } catch { say('Not done: no contact with Light Guard. Press again.'); return false }
}

/** Something the engine does: an action of the page "app" of core/CommandRouter.py.
    Returns its result, with `applied`. The reason of a refusal is shown at the bottom.
    `quiet`: a page reads something by itself, so the message at the bottom stays. */
export async function act(action, payload = {}, quiet = false) {
  try {
    const answer = await call('engine/do', {action, payload}), value = await answer.json();
    if (value.state) takeEngine(value.state, ++engineOrder);
    const result = value.result ?? value;
    if (!quiet) say(result.applied ? '' : result.message || 'The engine refused.');
    return result;
  } catch { if (!quiet) say('Not done: no contact with Light Guard. Press again.'); return {applied: false} }
}

/** A question to the engine asked again and again: no message at the bottom. Null without an answer. */
export async function ask(action, payload = {}) {
  try {
    const answer = await call('engine/do', {action, payload});
    const {result} = await answer.json();
    return result?.applied ? result : null;
  } catch { return null }
}

/** The moment of a press (event.timeStamp) in the clock of the computer that runs the show. */
export const showClock = moment =>
  moment / 1000 + clocks.reduce((a, b) => a[0] < b[0] ? a : b)[1];

export async function post(path, body, wait) { return (await call(path, body, wait)).json() }
export async function read(path) { return (await call(path)).json() }
export async function readBytes(path) { return new Uint8Array(await (await call(path)).arrayBuffer()) }
export async function enter(pin) {
  const answer = await fetch('/pin', {method: 'POST', body: JSON.stringify({pin}),
    headers: {'Content-Type': 'application/json'}, signal: AbortSignal.timeout(WAIT)});
  return {open: answer.ok, wait: (await answer.json()).wait};
}
