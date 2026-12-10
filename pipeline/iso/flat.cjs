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

class Figure {
  // id: the figure id prefix ('iso-<name>'); w, h: the viewBox in units (32 units = one module of the logo).
  constructor({ id, w, h }) {
    check(/^iso-[a-z][a-z0-9-]*$/.test(id), 'bad figure id ' + id);
    finite(w, h);
    check(w > 0 && h > 0, 'empty figure');
    this.id = id; this.w = w; this.h = h; this.parts = [];
  }

  // one shape, filled with a theme paint
  fill(d, name, extra = '') {
    this.parts.push(`<path d="${d}" fill="${paint(name)}"${extra}/>`);
    return this;
  }

  // a set of thin strokes in one path (grids, rules)
  stroke(d, name, width = 1) {
    finite(width);
    this.parts.push(`<path d="${d}" fill="none" stroke="${paint(name)}" stroke-width="${f(width)}" stroke-linecap="round"/>`);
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

module.exports = { Figure, rr, quarter, band, notched, BUDGET, measure, f };
