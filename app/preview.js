/* Preview Output: the light really sent to the lamps, 15 times per second, drawn where the strips are.
   It is shown as bright as the brightness limit allows, so that 30 % of the lamps is not a black screen. */
import {now, read, readBytes} from './link.js';

const EVERY = 1000 / 15, MARGIN = 14, LOOK_AGAIN = 3000;     // the strips change on the Chandelier page
let strips = null, looked = 0;

/** Draws in this canvas until the returned function is called. */
export function preview(canvas) {
  const pen = canvas.getContext('2d');
  let going = true;

  async function turn() {
    if (!going) return;
    const start = performance.now();
    try {
      if (!document.hidden && canvas.clientWidth) {
        if (!strips || start - looked > LOOK_AGAIN) { strips = await read('strips'); looked = start }
        const light = await readBytes('picture');
        if (light.length === 3 * strips.reduce((sum, s) => sum + s.lamps, 0)) draw(light);
        else strips = null;
      }
    } catch { pen.clearRect(0, 0, canvas.width, canvas.height) }     // never an old light
    setTimeout(turn, Math.max(5, EVERY - (performance.now() - start)));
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
    const more = 100 / Math.max(1, now.guard?.limit ?? 100);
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
