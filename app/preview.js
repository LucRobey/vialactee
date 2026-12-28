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

/** Draws in this canvas until the returned function is called. */
export function preview(canvas, source = OUTPUT) {
  const pen = canvas.getContext('2d');
  let going = true;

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
  }
  turn();
  return () => { going = false };
}
