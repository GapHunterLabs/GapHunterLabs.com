// Home hero: a grid of modules (the tools a team runs on) where one module is the mark itself: the notched body and
// the orange quarter disc that fills the gap. The idea of the practice in one picture: find the gap, fit the piece.
const { Figure, rr, quarter, notched } = require('../flat.cjs');

module.exports = function hero(id = 'iso-hero') {
  const F = new Figure({ id, w: 640, h: 480 });
  const S = 192, G = 16, x0 = 16, y0 = 40;          // three columns, two rows of 192, one slot of 16 between them
  const at = (c, r) => [x0 + c * (S + G), y0 + r * (S + G)];
  const tiles = [[0, 0, 'soft'], [1, 0, 'faint'], [2, 0, 'soft'], [0, 1, 'faint'], [1, 1, 'soft']];
  for (const [c, r, p] of tiles) F.fill(rr(...at(c, r), S, S, 32), p);
  // the mark, at the scale of a module: body radius 48, notch 96, quarter disc 80 (a slot of 16 between them)
  const [mx, my] = at(2, 1);
  F.fill(notched(mx, my, S, S, 48, 96, 'se'), 'solid');
  F.fill(quarter(mx + S, my + S, 80, 'nw'), 'accent');
  F.fine((g) => {
    // two modules carry a few lines of content
    const [ax, ay] = at(1, 0);
    for (const [i, w] of [[0, 112], [1, 144], [2, 80]]) g.fill(rr(ax + 32, ay + 48 + i * 32, w, 16, 8), 'soft');
    const [bx, by] = at(0, 1);
    g.fill(rr(bx + 32, by + 32, 64, 64, 16), 'soft');
    g.fill(rr(bx + 112, by + 32, 48, 64, 16), 'soft');
    g.fill(rr(bx + 32, by + 112, 128, 48, 16), 'soft');
  });
  return F.svg();
};
