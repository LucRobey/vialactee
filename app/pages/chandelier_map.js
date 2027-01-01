/* The drawing of the Chandelier page. 1 is the space between two LEDs, and y grows downward.
   A strip is {id, lamps, x, y, angle, output}: x and y are its first LED, on the side where the wire comes. */
const SVG = 'http://www.w3.org/2000/svg';
const round = value => Math.round(value * 100) / 100;

export function shape(tag, attributes, ...inside) {
  const e = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attributes)) e.setAttribute(name, value);
  e.append(...inside);
  return e;
}

const way = ({angle}) => [Math.cos(angle * Math.PI / 180), -Math.sin(angle * Math.PI / 180)];
/** x and y of the first LED, then of the last one. */
export function ends(strip) {
  const [dx, dy] = way(strip), far = strip.lamps - 1;
  return [strip.x, strip.y, strip.x + dx * far, strip.y + dy * far];
}
/** The same strip, turned around its middle. */
export function turned(strip, angle) {
  const [a, b, c, d] = ends(strip), next = {...strip, angle: (angle % 360 + 360) % 360};
  const [dx, dy] = way(next), half = (strip.lamps - 1) / 2;
  return {...next, x: round((a + c) / 2 - dx * half), y: round((b + d) / 2 - dy * half)};
}
/** The same LEDs at the same places, with the wire coming from the other side. */
export function swapped(strip) {
  const [, , c, d] = ends(strip);
  return {...strip, x: round(c), y: round(d), angle: (strip.angle + 180) % 360};
}

export function bounds(strips) {
  const all = strips.map(ends), xs = all.flatMap(e => [e[0], e[2]]), ys = all.flatMap(e => [e[1], e[3]]);
  return strips.length ? [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] : [0, 0, 60, 0];
}
function view(strips) {
  const [a, b, c, d] = bounds(strips), across = Math.max(c - a, 100), down = Math.max(d - b, 55);
  const wide = Math.max(across, down * 1.7) * 1.2, high = Math.max(down, across / 1.7) * 1.25;
  return [(a + c - wide) / 2, (b + d - high) / 2, wide, high];
}

/** A small picture of a chandelier, from the lines of the list. */
export function thumbnail(lines) {
  const xs = lines.flatMap(l => [l[0], l[2]]), ys = lines.flatMap(l => [l[1], l[3]]);
  const a = Math.min(...xs), b = Math.min(...ys), wide = Math.max(60, Math.max(...xs) - a), high = Math.max(40, Math.max(...ys) - b);
  const left = (a + Math.max(...xs) - wide) / 2, top = (b + Math.max(...ys) - high) / 2;
  return shape('svg', {viewBox: [left - 6, top - 6, wide + 12, high + 12].join(' '), 'aria-hidden': true},
    ...lines.map(([x1, y1, x2, y2]) => shape('line', {x1, y1, x2, y2, class: 'thin'})));
}

/** `on` has: pick(id), and for the first tab begin(), move(id, x, y), end(). */
export function map(on) {
  const svg = shape('svg', {class: 'map', role: 'group', 'aria-label': 'The strips, seen from the front'});
  let shown = {strips: []}, box = [0, 0, 1, 1], drag = null;

  /* one pixel of the screen, in the units of the drawing: lines and names have the same size on a phone */
  const pixel = () => Math.max(box[2] / (svg.clientWidth || 800), box[3] / (svg.clientHeight || 450));
  function draw(what = shown) {
    shown = what;
    const {strips, zones, zone, picked, zoning} = shown;
    if (!drag) box = view(strips);
    const u = pixel(), focused = document.activeElement?.closest?.('.fix')?.dataset.id;
    svg.setAttribute('viewBox', box.map(round).join(' '));
    svg.classList.toggle('zn', zoning);
    const wires = [], rings = [];
    if (!zoning) {          // the way of the wire, on the output of the selected strip
      const output = strips.find(s => s.id === picked)?.output, line = strips.filter(s => s.output === output);
      line.slice(1).forEach((strip, i) => {
        const [, , x1, y1] = ends(line[i]), [x2, y2] = ends(strip);
        wires.push(shape('line', {x1, y1, x2, y2, class: 'wire', 'stroke-width': 1.2 * u, 'stroke-dasharray': `${3 * u} ${5 * u}`}));
      });
    }
    svg.replaceChildren(...wires, ...strips.map(strip => {
      const [x1, y1, x2, y2] = ends(strip), dot = strip.lamps === 1 ? .01 : 0, lying = Math.abs(x2 - x1) >= Math.abs(y2 - y1);
      const inZone = zone?.strips.includes(strip.id), of = zones.find(z => z.strips.includes(strip.id));
      const color = zoning ? inZone ? zone.color : '#5a5e63' : of?.color || '#a6a9ae';
      const at = {x1, y1, x2: x2 + dot, y2, 'stroke-linecap': 'round'};
      const name = shape('text', {x: (x1 + x2) / 2 + (lying ? 0 : 12 * u), y: (y1 + y2) / 2 - (lying ? 13 * u : 0),
        'text-anchor': lying ? 'middle' : 'start', style: `font-size:${14 * u}px`, class: !zoning && strip.id === picked ? 'on' : ''}, strip.id);
      rings.push(shape('circle', {cx: x1, cy: y1, r: 6 * u, class: 'first', 'stroke-width': 2.5 * u}), name);
      return shape('g', {class: `fix ${!zoning && strip.id === picked ? 'on' : ''}`, 'data-id': strip.id, tabindex: 0, role: 'button',
        'aria-pressed': zoning ? !!inZone : strip.id === picked, 'aria-label': `Strip ${strip.id}`},
      shape('line', {...at, class: 'grab', 'stroke-width': 36 * u}), shape('line', {...at, class: 'hal', 'stroke-width': 18 * u}),
      shape('line', {...at, stroke: color, 'stroke-width': 9 * u}));
    }));
    svg.append(...rings);        // above all the strips, and not in the way of a finger
    if (focused) [...svg.querySelectorAll('.fix')].find(g => g.dataset.id === focused)?.focus();
  }

  const place = event => {
    const {a, d, e, f} = svg.getScreenCTM();
    return [(event.clientX - e) / a, (event.clientY - f) / d];
  };
  /* an end that comes near the end of another strip goes exactly in line with it */
  function snap(strip, x, y) {
    const near = 8 * pixel(), others = shown.strips.filter(s => s.id !== strip.id).map(ends);
    const mine = ends({...strip, x, y});
    const pull = (own, theirs) => {
      const gaps = own.flatMap(v => theirs.map(t => t - v)).sort((a, b) => Math.abs(a) - Math.abs(b));
      return gaps.length && Math.abs(gaps[0]) < near ? gaps[0] : null;
    };
    const dx = pull([mine[0], mine[2]], others.flatMap(e => [e[0], e[2]])), dy = pull([mine[1], mine[3]], others.flatMap(e => [e[1], e[3]]));
    return [dx === null ? Math.round(x) : round(x + dx), dy === null ? Math.round(y) : round(y + dy)];
  }

  svg.onpointerdown = event => {
    const id = event.target.closest('.fix')?.dataset.id;
    if (!id || event.button) return;
    on.pick(id);
    if (shown.zoning) return;
    const strip = shown.strips.find(s => s.id === id), [x, y] = place(event);
    drag = {id, dx: strip.x - x, dy: strip.y - y, from: [event.clientX, event.clientY], moved: false};
    svg.setPointerCapture(event.pointerId);
  };
  svg.onpointermove = event => {
    if (!drag) return;
    if (!drag.moved) {      // a click is never a move
      if (Math.hypot(event.clientX - drag.from[0], event.clientY - drag.from[1]) < 4) return;
      drag.moved = true;
      on.begin();
    }
    const strip = shown.strips.find(s => s.id === drag.id), [x, y] = place(event);
    on.move(drag.id, ...snap(strip, x + drag.dx, y + drag.dy));
  };
  svg.onpointerup = svg.onpointercancel = () => {
    const moved = drag?.moved;
    drag = null;
    if (moved) { draw(); on.end() }
  };
  svg.onkeydown = event => {
    const id = event.target.closest('.fix')?.dataset.id, step = event.shiftKey ? 10 : 1;
    const arrow = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]}[event.key];
    if (!id || !(arrow && !shown.zoning || event.key === 'Enter' || event.key === ' ')) return;
    event.preventDefault();
    if (!arrow) return on.pick(id);
    if (shown.picked !== id) on.pick(id);
    const strip = shown.strips.find(s => s.id === id);
    on.begin('keys ' + id);
    on.move(id, round(strip.x + arrow[0] * step), round(strip.y + arrow[1] * step));
    on.end();
  };
  new ResizeObserver(() => { if (!drag) draw() }).observe(svg);
  return {svg, draw};
}
