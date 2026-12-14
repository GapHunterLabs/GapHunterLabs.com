// Flat figure kit: the construction of the site logo, reused as an illustration system.
// The logo is a rounded square whose bottom-right corner is cut by a concave arc, and an orange quarter disc that sits
// in that corner, one module away: two primitives and a slot of constant width. Every figure here is built the same
// way, on a grid of modules: rounded rectangles, quarter discs, curved bands and the notched piece of the logo, in flat
// colors that read --iso-* variables from css/theme.css (so they follow the light and dark themes).
// No gradients, no shadows, no filters, no dependencies: plain strings, written at build time.

const BUDGET = { bytes: 40 * 1024, nodes: 400 };

const f = (n) => {
  const r = Math.round(n * 10) / 10;
  return Object.is(r, -0) ? '0' : String(r);
};

// Quadrant of a quarter disc around its center: the direction it opens towards.
const QUADRANTS = { ne: [1, -1], nw: [-1, -1], se: [1, 1], sw: [-1, 1] };

function check(cond, msg) {
  if (!cond) throw new Error('flat.cjs: ' + msg);
}

function finite(...xs) {
  for (const x of xs) check(Number.isFinite(x), 'not a finite number: ' + x);
}

// Rounded rectangle; r is clamped to half the shorter side.
function rr(x, y, w, h, r = 0) {
  finite(x, y, w, h, r);
  check(w > 0 && h > 0, `empty rectangle ${w}x${h}`);
  check(r >= 0, 'negative radius');
  r = Math.min(r, w / 2, h / 2);
  if (r === 0) return `M${f(x)} ${f(y)}H${f(x + w)}V${f(y + h)}H${f(x)}Z`;
  return `M${f(x + r)} ${f(y)}H${f(x + w - r)}A${f(r)} ${f(r)} 0 0 1 ${f(x + w)} ${f(y + r)}`
    + `V${f(y + h - r)}A${f(r)} ${f(r)} 0 0 1 ${f(x + w - r)} ${f(y + h)}`
    + `H${f(x + r)}A${f(r)} ${f(r)} 0 0 1 ${f(x)} ${f(y + h - r)}`
    + `V${f(y + r)}A${f(r)} ${f(r)} 0 0 1 ${f(x + r)} ${f(y)}Z`;
}

// Quarter disc of radius r around (cx, cy), opening towards quadrant q (the orange piece of the logo is 'nw').
function quarter(cx, cy, r, q) {
  finite(cx, cy, r);
  check(r > 0, 'radius must be positive');
  const d = QUADRANTS[q];
  check(d, 'unknown quadrant ' + q);
  const [sx, sy] = d;
  const sweep = sx * sy > 0 ? 1 : 0;
  return `M${f(cx)} ${f(cy)}H${f(cx + sx * r)}A${f(r)} ${f(r)} 0 0 ${sweep} ${f(cx)} ${f(cy + sy * r)}Z`;
}

// Band: the ring between radii r1 < r2 around (cx, cy), from angle a0 to a1 (degrees, clockwise from +x, screen
// coordinates), at most 180 degrees.
function band(cx, cy, r1, r2, a0, a1) {
  finite(cx, cy, r1, r2, a0, a1);
  check(r1 >= 0 && r2 > r1, `band radii ${r1} and ${r2}`);
  check(a1 > a0 && a1 - a0 <= 180, `band angles ${a0} to ${a1}`);
  const pt = (r, a) => [cx + r * Math.cos(a * Math.PI / 180), cy + r * Math.sin(a * Math.PI / 180)];
  const [x0, y0] = pt(r2, a0), [x1, y1] = pt(r2, a1);
  if (r1 === 0) return `M${f(cx)} ${f(cy)}L${f(x0)} ${f(y0)}A${f(r2)} ${f(r2)} 0 0 1 ${f(x1)} ${f(y1)}Z`;
  const [x2, y2] = pt(r1, a1), [x3, y3] = pt(r1, a0);
  return `M${f(x0)} ${f(y0)}A${f(r2)} ${f(r2)} 0 0 1 ${f(x1)} ${f(y1)}L${f(x2)} ${f(y2)}`
    + `A${f(r1)} ${f(r1)} 0 0 0 ${f(x3)} ${f(y3)}Z`;
}

// The body of the logo: a rounded rectangle whose corner c ('se', 'sw', 'ne', 'nw') is cut by a concave arc of radius
// R centered on that corner. R must leave the straight edges next to the cut (R + r on each side).
function notched(x, y, w, h, r, R, c = 'se') {
  finite(x, y, w, h, r, R);
  check(QUADRANTS[c], 'unknown corner ' + c);
  check(R > 0 && R + r <= w && R + r <= h, `notch ${R} does not fit ${w}x${h} with radius ${r}`);
  // draw the 'se' case in local coordinates, then mirror
  const [mx, my] = c === 'se' ? [1, 1] : c === 'sw' ? [-1, 1] : c === 'ne' ? [1, -1] : [-1, -1];
  const ox = mx > 0 ? x : x + w, oy = my > 0 ? y : y + h;
  const P = (u, v) => `${f(ox + mx * u)} ${f(oy + my * v)}`;
  const flip = mx * my > 0 ? 0 : 1;        // a mirror on one axis reverses every arc's sweep
  const s1 = 1 ^ flip, s0 = 0 ^ flip;
  return `M${P(r, 0)}L${P(w - r, 0)}A${f(r)} ${f(r)} 0 0 ${s1} ${P(w, r)}`
    + `L${P(w, h - R)}A${f(R)} ${f(R)} 0 0 ${s0} ${P(w - R, h)}`
    + `L${P(r, h)}A${f(r)} ${f(r)} 0 0 ${s1} ${P(0, h - r)}`
    + `L${P(0, r)}A${f(r)} ${f(r)} 0 0 ${s1} ${P(r, 0)}Z`;
}

const PAINTS = new Set(['solid', 'soft', 'faint', 'line', 'ink', 'accent', 'accent-2']);
const paint = (name) => {
  check(PAINTS.has(name), 'unknown paint ' + name);
  return `var(--iso-${name})`;
};

// Page header figures share one frame (css/shell.css, .page-figure: 4:3) and one safe area inside it: every piece of a
// hero figure stays inside SAFE, so all of them keep the same margin to the frame and the same visual size.
const HERO = { w: 640, h: 480 };
const SAFE = { x: 64, y: 48, w: 512, h: 384 };

class Figure {
  // id: the figure id prefix ('iso-<name>'); w, h: the viewBox in units (32 units = one module of the logo).
  // grid: draw the module grid, faint, under the pieces (the internal order of a hero figure).
  constructor({ id, w, h, grid = false }) {
    check(/^iso-[a-z][a-z0-9-]*$/.test(id), 'bad figure id ' + id);
    finite(w, h);
    check(w > 0 && h > 0, 'empty figure');
    this.id = id; this.w = w; this.h = h; this.parts = [];
    if (grid) {
      let d = '';
      for (let x = 32; x < w; x += 32) d += `M${x} 0V${h}`;
      for (let y = 32; y < h; y += 32) d += `M0 ${y}H${w}`;
      this.stroke(d, 'line', 1);
    }
  }

  // shapes drawn in their own coordinates, placed with a translate and a uniform scale
  group(tx, ty, k, fn) {
    finite(tx, ty, k);
    check(k > 0, 'scale must be positive');
    const before = this.parts.length;
    fn(this);
    const added = this.parts.splice(before);
    this.parts.push(`<g transform="translate(${f(tx)} ${f(ty)}) scale(${+k.toFixed(4)})">${added.join('')}</g>`);
    return this;
  }

  // one shape, filled with a theme paint
  fill(d, name, extra = '') {
    this.parts.push(`<path d="${d}" fill="${paint(name)}"${extra}/>`);
    return this;
  }

  // a set of thin strokes in one path (grids, rules)
  stroke(d, name, width = 1, dash = 0) {
    finite(width, dash);
    const da = dash > 0 ? ` stroke-dasharray="${f(dash)} ${f(dash)}"` : '';
    this.parts.push(`<path d="${d}" fill="none" stroke="${paint(name)}" stroke-width="${f(width)}" stroke-linecap="round"${da}/>`);
    return this;
  }

  // shapes that only add detail: hidden on small phones (css/shell.css, .iso-fine)
  fine(fn) {
    const before = this.parts.length;
    fn(this);
    const added = this.parts.splice(before);
    if (added.length) this.parts.push(`<g class="iso-fine">${added.join('')}</g>`);
    return this;
  }

  svg() {
    return `<svg class="iso-figure" viewBox="0 0 ${f(this.w)} ${f(this.h)}" width="${f(this.w)}" height="${f(this.h)}"`
      + ` aria-hidden="true" focusable="false" id="${this.id}-root">${this.parts.join('')}</svg>`;
  }
}

function measure(svg) {
  return { bytes: Buffer.byteLength(svg), nodes: (svg.match(/<(?!\/)[a-zA-Z]/g) || []).length,
           blurFilters: (svg.match(/feGaussianBlur/g) || []).length };
}

// a full disc (two half bands)
function disc(cx, cy, r) {
  return band(cx, cy, 0, r, 0, 180) + band(cx, cy, 0, r, 180, 360);
}

// a ring (two half bands)
function ring(cx, cy, r1, r2) {
  return band(cx, cy, r1, r2, 0, 180) + band(cx, cy, r1, r2, 180, 360);
}

// a polygon through the given points
function poly(...pts) {
  check(pts.length >= 3, 'a polygon needs 3 points');
  for (const p of pts) finite(...p);
  return 'M' + pts.map(([x, y]) => `${f(x)} ${f(y)}`).join('L') + 'Z';
}

// a hero figure: the 640 x 480 frame with the module grid; draw(F) puts the pieces inside SAFE
function hero(id, draw) {
  const F = new Figure({ id, w: HERO.w, h: HERO.h, grid: true });
  draw(F);
  return F.svg();
}

// a hero figure whose drawing covers box = [x, y, w, h] in its own units: scaled to fit the safe area and centered in it
function fitHero(id, box, draw) {
  check(Array.isArray(box) && box.length === 4, 'box must be [x, y, w, h]');
  const [bx, by, bw, bh] = box;
  finite(bx, by, bw, bh);
  check(bw > 0 && bh > 0, 'empty box');
  return hero(id, (F) => {
    const k = Math.min(SAFE.w / bw, SAFE.h / bh);
    F.group(SAFE.x + (SAFE.w - bw * k) / 2 - bx * k, SAFE.y + (SAFE.h - bh * k) / 2 - by * k, k, draw);
  });
}

// a thumbnail (drawn at 256 x 256, its pieces inside box) shown as a hero figure
function thumbAsHero(id, draw, box) {
  return fitHero(id, box, draw);
}

module.exports = { Figure, rr, quarter, band, notched, disc, ring, poly, hero, fitHero, thumbAsHero, HERO, SAFE, BUDGET,
  measure, f };
