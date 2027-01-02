/* The small moving pictures of the effects and of the transitions (app/films, written by tools/make_films.py).
   They show what each one looks like with a song of the app. They are not the light of now. */
import {EFFECTS, POINTS, TRANSITIONS} from './films/films.js';

const KINDS = {effects: EFFECTS, transitions: TRANSITIONS};
const EVERY = 75, DARK = [24, 25, 28];
const WIDE = Math.max(...POINTS.map(p => p[0])), HIGH = Math.max(...POINTS.map(p => p[1]));
const pictures = {};

function picture(kind) {
  return pictures[kind] ??= new Promise((done, failed) => {
    const image = new Image();
    image.onload = () => {
      const canvas = Object.assign(document.createElement('canvas'), {width: image.width, height: image.height});
      const pen = canvas.getContext('2d', {willReadFrequently: true});
      pen.drawImage(image, 0, 0);
      done(pen.getImageData(0, 0, image.width, image.height).data);
    };
    image.onerror = failed;
    image.src = `films/${kind}.png`;
  });
}

/** Plays every canvas[data-film] of a box, until the function that it gives back is called. */
export function play(box, kind) {
  const {frames, names} = KINDS[kind], still = matchMedia('(prefers-reduced-motion: reduce)');
  let light = null, frame = 24, closed = false;
  function paint(canvas) {
    const ratio = Math.min(2, devicePixelRatio || 1), wide = canvas.clientWidth, high = canvas.clientHeight;
    if (!wide || !high) return;
    if (canvas.width !== Math.round(wide * ratio)) { canvas.width = Math.round(wide * ratio); canvas.height = Math.round(high * ratio) }
    const pen = canvas.getContext('2d'), edge = wide > 150 ? 26 : 5, one = Math.min((wide - edge) / WIDE, (high - edge) / HIGH);
    const left = (wide - WIDE * one) / 2, top = (high - HIGH * one) / 2, size = Math.max(1.6, 6.2 * one);
    const row = names.indexOf(canvas.dataset.film) * frames + frame % frames;
    pen.setTransform(ratio, 0, 0, ratio, 0, 0);
    pen.clearRect(0, 0, wide, high);
    POINTS.forEach(([x, y], i) => {
      const at = (row * POINTS.length + i) * 4;
      pen.fillStyle = `rgb(${DARK.map((dark, c) => Math.max(dark, row < 0 ? 0 : light[at + c])).join()})`;
      pen.fillRect(left + x * one - size / 2, top + y * one - size / 2, size, size);
    });
  }
  const all = () => { if (light) box.querySelectorAll('canvas[data-film]').forEach(paint) };
  picture(kind).then(value => { light = value; if (!closed) all() }, () => {});      // without them, the names stay
  const timer = setInterval(() => { if (!document.hidden && !still.matches) { frame++; all() } }, EVERY);
  return {all, close() { closed = true; clearInterval(timer) }};
}
