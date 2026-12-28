/* The music as a river: each player is a band, as thick as it is loud, born at the heart on the right.
   The heart beats with the music, and its ring counts the bar.
   The news from the engine is about a tenth of a second old. The beat that comes is known before, so the heart
   and the newest line are drawn at its own moment, and the band of the last instant keeps its last value. */
import {showClock} from './link.js';

const LANES = [['voice', 'Voice', '255,95,162'], ['melody', 'Melody', '60,200,245'], ['bass', 'Bass', '255,157,46'], ['drums', 'Drums', '242,243,244']];
const LONG = 7, LONG_SMALL = 4;         // seconds seen
const TOO_LATE = .09;                  // seconds: a beat shown later than this is seen beside the sound
const LETTERS = '"IBM Plex Sans",sans-serif';

/** The beats between the last picture and `now`, from the coming beat that the engine told. Oldest first. */
export function guessed(coming, from, now) {
  if (!coming) return [];
  const beats = [];
  for (let t = coming.at + Math.floor((now - coming.at) / coming.every) * coming.every; t > from && beats.length < 8; t -= coming.every) beats.unshift(t);
  return beats;
}

/** Two answers in a row tell the same beats. In the first seconds of a song the engine changes its mind, and what it
    told is then not shown before it happens. */
export function agree(before, after) {
  if (!before || !after) return false;
  const apart = (after.at - before.at) / after.every;
  return Math.abs(apart - Math.round(apart)) * after.every < .04 && Math.abs(before.every / after.every - 1) < .08;
}

/** The last beat before `now`: {at, bar}. A guessed one counts on from the last one told; bar 0 is not known. */
export function lastBeat(pictures, coming, now) {
  const told = pictures.findLast(p => p.beat);
  const more = guessed(coming, pictures.at(-1)?.t ?? now, now).filter(t => !told || t - told.t > coming.every / 2);
  if (!more.length) return told ? {at: told.t, bar: told.bar} : null;
  return {at: more.at(-1), bar: told?.bar ? (told.bar - 1 + more.length) % 4 + 1 : 0};
}

export function river(canvas) {
  const pen = canvas.getContext('2d');
  const still = matchMedia('(prefers-reduced-motion:reduce)').matches;
  let pictures = [], marks = [], coming = null, answered = null, sure = {}, bpm = 0, heard = false, loud = 0, going = true;

  /* The same beat, first guessed then told, is one beat. One that is told too late keeps its line in the river, but the
     heart does not beat for it: that would be next to the beat that is heard. */
  let number = 0, latest = -Infinity, struck = -Infinity;
  const strike = ({at}, now) => {
    if (at - latest <= (coming?.every ?? .5) / 2 && at >= latest - 2) return;
    latest = at;
    if (now - at < TOO_LATE) { number++; struck = at }
  };

  function draw() {
    if (!going) return;
    requestAnimationFrame(draw);
    const wide = canvas.clientWidth, high = canvas.clientHeight, sharp = Math.min(2, devicePixelRatio || 1);
    if (!wide) return;
    if (canvas.width !== Math.round(wide * sharp) || canvas.height !== Math.round(high * sharp)) {
      canvas.width = Math.round(wide * sharp);
      canvas.height = Math.round(high * sharp);
    }
    pen.setTransform(sharp, 0, 0, sharp, 0, 0);
    pen.clearRect(0, 0, wide, high);
    paint(wide, high, showClock(performance.now()));
  }

  function paint(w, h, now) {
    const small = w < 600, size = small ? 96 : Math.min(h * .86, w * .24), cx = w - size / 2 - 10, cy = h / 2;
    const x0 = small ? 8 : 86, x1 = w - size - 26, span = small ? LONG_SMALL : LONG, top = 26, lane = (h - top - 8) / 4;
    const X = t => x1 - (now - t) / span * (x1 - x0), font = (n, bold) => { pen.font = `${bold || 400} ${n}px ${LETTERS}` };
    const seen = pictures.filter(p => now - p.t <= span), newest = pictures.at(-1);
    pen.textBaseline = 'middle';
    const glow = pen.createRadialGradient(cx, cy, 0, cx, cy, w * .7);
    glow.addColorStop(0, `rgba(255,170,90,${.05 + .2 * loud * loud})`);
    glow.addColorStop(1, 'rgba(255,170,90,0)');
    pen.fillStyle = glow;
    pen.fillRect(0, 0, w, h);

    const line = (t, first) => {
      pen.fillStyle = first ? 'rgba(255,255,255,.42)' : 'rgba(255,255,255,.13)';
      pen.fillRect(X(t) - (first ? 1 : .5), top, first ? 2 : 1, h - top - 6);
    };
    for (const p of seen) if (p.beat) line(p.t, p.bar === 1);
    const beat = lastBeat(pictures, coming, now);
    if (heard && beat) strike(beat, now);
    canvas.dataset.beat = heard && beat ? number : '';
    if (beat && newest && beat.at > newest.t) line(beat.at, beat.bar === 1);

    LANES.forEach(([who, name, colour], i) => {
      const y = top + lane * (i + .5), half = p => 1 + p[who] * lane * .43;
      if (seen.length) {
        const fill = pen.createLinearGradient(x0, 0, x1, 0);
        fill.addColorStop(0, `rgba(${colour},0)`);
        fill.addColorStop(.35, `rgba(${colour},.35)`);
        fill.addColorStop(1, `rgba(${colour},.95)`);
        pen.fillStyle = fill;
        pen.beginPath();
        seen.forEach((p, j) => pen[j ? 'lineTo' : 'moveTo'](X(p.t), y - half(p)));
        pen.lineTo(x1, y - half(newest));
        pen.lineTo(x1, y + half(newest));
        for (let j = seen.length - 1; j >= 0; j--) pen.lineTo(X(seen[j].t), y + half(seen[j]));
        pen.fill();
      }
      const here = sure[who] > .45;
      pen.fillStyle = here ? `rgb(${colour})` : '#8b8f95';
      pen.textAlign = 'left';
      font(small ? 12 : 14, here || small ? 600 : 400);
      if (small) pen.fillText(name, x0, y - lane * .36); else pen.fillText(name, 12, y);
    });

    /* each kick leaves a ball in the drums */
    for (const p of seen) if (p.kick) {
      const age = (now - p.t) / span;
      pen.fillStyle = `rgba(255,255,255,${1 - age * .85})`;
      pen.beginPath();
      pen.arc(X(p.t), top + lane * 3.5, Math.min(lane * .34, (x1 - x0) / span * .17) * (1 + .8 * Math.exp(-age * span * 9)), 0, 7);
      pen.fill();
    }
    let free = -99;
    font(13, 600);
    pen.fillStyle = '#f1f1ee';
    for (const {t, text} of marks) {
      const x = X(t);
      if (x <= free || x < x0) continue;
      pen.fillText(text, x + 5, 12);
      pen.fillRect(x, 4, 2, top - 8);
      free = x + pen.measureText(text).width + 14;
    }

    /* the heart */
    const jump = heard && beat && !still ? Math.exp(-(now - struck) * 7) : 0;
    const r = size * (.2 + .1 * loud + .09 * jump), warm = pen.createRadialGradient(cx, cy, r * .2, cx, cy, r * 1.35);
    warm.addColorStop(0, `rgba(255,${200 - 90 * loud | 0},${150 - 110 * loud | 0},1)`);
    warm.addColorStop(.72, `rgba(255,${170 - 90 * loud | 0},${110 - 90 * loud | 0},.9)`);
    warm.addColorStop(1, 'rgba(255,120,60,0)');
    pen.fillStyle = heard ? warm : '#2b2e33';
    pen.beginPath();
    pen.arc(cx, cy, r * 1.35, 0, 7);
    pen.fill();
    for (let i = 0; i < 4; i++) {
      const me = heard && beat?.bar === i + 1;
      pen.beginPath();
      pen.arc(cx, cy, size * .44, -Math.PI / 2 + i * Math.PI / 2 + .09, -Math.PI / 2 + (i + 1) * Math.PI / 2 - .09);
      pen.lineWidth = me ? small ? 6 : 10 : small ? 3 : 4;
      pen.strokeStyle = me ? '#fff' : 'rgba(255,255,255,.22)';
      pen.stroke();
    }
    pen.textAlign = 'center';
    pen.fillStyle = heard ? '#17110c' : '#a6a9ae';
    font(small ? 17 : Math.max(18, size * .12), 600);
    pen.fillText(heard && bpm ? bpm.toFixed(small ? 0 : 1) : '–', cx, cy - (small ? 4 : 6));
    font(small ? 9 : 12, 600);
    pen.fillText('BPM', cx, cy + (small ? 10 : size * .075));
  }

  requestAnimationFrame(draw);
  return {
    add(more, {next_beat, signals, heard: sound}, who, mark) {
      const now = showClock(performance.now());
      pictures = [...pictures, ...more].filter(p => now - p.t < LONG + 1);
      if (mark) marks.push({t: more.at(-1)?.t ?? now, text: mark});
      marks = marks.filter(m => now - m.t < LONG + 1);
      coming = agree(answered, next_beat) ? next_beat : null;
      answered = next_beat;
      sure = who;
      bpm = signals.bpm;
      heard = sound;
      loud = heard ? loud + ((signals.loudness ?? 0) - loud) * .25 : 0;
    },
    clear() { pictures = []; marks = []; coming = answered = null; heard = false; loud = 0; sure = {} },
    close() { going = false },
  };
}
