/* Light drawn where the strips are.
   Preview Output is the light really sent to the lamps, 15 times per second. It is shown as bright as the
   brightness limit allows, so that 30 % of the lamps is not a black screen.
   A deck is what the engine prepares there, before the crossfader and Master, at most 10 times per second. */
import {now, read, readBytes} from './link.js';

const MARGIN = 14, LOOK_AGAIN = 3000;     // the strips change on the Chandelier page
let strips = null, looked = 0;

const OUTPUT = {every: 1000 / 15, read: () => readBytes('picture'), more: () => 100 / Math.max(1, now.guard?.limit ?? 100)};

/* both decks come in one answer, shared by the two previews */
let both = null, asked = -Infinity;
const readDecks = () => {
  if (performance.now() - asked > 90) { asked = performance.now(); both = readBytes('engine/pictures') }
  return both;
};
export const deckLight = name => ({
  every: 110, more: () => 1,
  read: async () => {
    const light = await readDecks(), half = light.length / 2;
    return name === 'A' ? light.subarray(0, half) : light.subarray(half);
  },
});

/** Draws in this canvas until the returned function is called.
    `choice` lets a person choose strips there: framed() gives the ids to frame, pick(id) is a press on a strip,
    pick(null) a press beside them. */
export function preview(canvas, source = OUTPUT, choice = null) {
  const pen = canvas.getContext('2d');
  let going = true, seen = null;      // seen: how the strips are placed in the canvas

  async function turn() {
    if (!going) return;
    const start = performance.now();
    try {
      if (!document.hidden && canvas.clientWidth) {
        if (!strips || start - looked > LOOK_AGAIN) { strips = await read('strips'); looked = start }
        const light = await source.read();
        if (light.length === 3 * strips.reduce((sum, s) => sum + s.lamps, 0)) draw(light);
        else strips = null;
      }
    } catch { pen.clearRect(0, 0, canvas.width, canvas.height) }     // never an old light
    setTimeout(turn, Math.max(5, source.every - (performance.now() - start)));
  }

  function draw(light) {
    const sharp = Math.min(2, devicePixelRatio || 1);
    const wide = canvas.clientWidth, high = canvas.clientHeight;
    if (canvas.width !== Math.round(wide * sharp) || canvas.height !== Math.round(high * sharp)) {
      canvas.width = Math.round(wide * sharp); canvas.height = Math.round(high * sharp);
    }
    pen.setTransform(sharp, 0, 0, sharp, 0, 0);
    pen.clearRect(0, 0, wide, high);
    const xs = strips.flatMap(s => [s.x, s.x + s.dx * s.lamps]), ys = strips.flatMap(s => [s.y, s.y + s.dy * s.lamps]);
    const left = Math.min(...xs), top = Math.min(...ys);
    const across = Math.max(1, Math.max(...xs) - left), down = Math.max(1, Math.max(...ys) - top);
    const k = Math.min((wide - 2 * MARGIN) / across, (high - 2 * MARGIN) / down);
    const ox = (wide - across * k) / 2, oy = (high - down * k) / 2, size = Math.max(2.5, k * 1.6);
    seen = {left, top, k, ox, oy};
    const more = source.more();
    let lamp = 0;
    for (const s of strips) for (let i = 0; i < s.lamps; i++, lamp++) {
      const [r, g, b] = [0, 1, 2].map(c => Math.min(255, light[lamp * 3 + c] * more) | 0);
      const x = ox + (s.x + s.dx * i - left) * k, y = oy + (s.y + s.dy * i - top) * k;
      if (r + g + b > 60 && i % 3 === 0) {
        pen.fillStyle = `rgba(${r},${g},${b},.13)`;
        pen.fillRect(x - size * 2, y - size * 2, size * 4, size * 4);
      }
      pen.fillStyle = r + g + b ? `rgb(${r},${g},${b})` : '#1b1d20';
      pen.fillRect(x - size / 2, y - size / 2, size, size);
    }
    if (!choice) return;
    pen.strokeStyle = '#f1f1ee';
    for (const s of strips) if (choice.framed().includes(s.id)) {
      const xs = [s.x, s.x + s.dx * (s.lamps - 1)].map(x => ox + (x - left) * k), ys = [s.y, s.y + s.dy * (s.lamps - 1)].map(y => oy + (y - top) * k);
      const wide = Math.hypot(xs[1] - xs[0], ys[1] - ys[0]);
      pen.save();
      pen.translate(xs[0], ys[0]);
      pen.rotate(Math.atan2(ys[1] - ys[0], xs[1] - xs[0]));
      pen.strokeRect(-7, -7, wide + 14, 14);
      pen.restore();
    }
  }
  if (choice) canvas.onclick = event => {
    if (!seen || !strips) return;
    const x = (event.offsetX - seen.ox) / seen.k + seen.left, y = (event.offsetY - seen.oy) / seen.k + seen.top;
    let best = 22 / seen.k, hit = null;       // a finger
    for (const s of strips) {
      const long = s.dx ** 2 + s.dy ** 2 || 1, i = Math.max(0, Math.min(s.lamps - 1, ((x - s.x) * s.dx + (y - s.y) * s.dy) / long));
      const far = Math.hypot(x - s.x - s.dx * i, y - s.y - s.dy * i);
      if (far < best) { best = far; hit = s.id }
    }
    choice.pick(hit);
  };
  turn();
  return () => { going = false };
}
